"""overview: a quick look at one rendered option, for the chat page. No model, no LLM: numpy on the
samples the worker already has, and the manifest / events the canvas already keeps.

    build(master, layers, sr, canvas=None, ...) -> a JSON-able dict

        {"sr", "duration_ms", "channels", "gain_db"? ,
         "master": {"wave", "spec", "curves"},
         "layers": [{"path", "text", "gain_db", "pan", "master", "wave", "spec", "curves", "peak_db", "share"}],
         "events": [{"layer", "kind": "sound" | "event", "at_ms", "duration_ms", "gain_db", "pan", "label",
                     "fx": [...], "sources": [{"path", "role", "unit"}], ...}],
         "files": [{"path", "name", "origin", "roles", "layers", "placed"}] }

    wave   [[min, max], ...] per slice, WAVE_POINTS slices over the whole length
    spec   {"bins", "frames", "fmin", "fmax", "db_range", "data": base64 of bins x frames uint8, low pitch row 0}
    curves {"t": step in ms, "loudness_db": [...], "centroid_hz": [...], "flatness": [...]}

Cheap on purpose: a mono mix-down, one short-time Fourier transform per sound (8192 samples, the
rule for anything heard, only for the picture), a mel-like filter bank of SPEC_BINS rows.
write(path, data) / read(path): the file the hub serves (utilities/scratch.py folder).
"""

from __future__ import annotations

import base64
import json
import os
from typing import Any, Dict, List, Optional

import numpy as np

WAVE_POINTS = 1200      # slices of the waveform
SPEC_BINS = 96          # rows of the spectrogram (log frequency)
SPEC_FRAMES = 360       # columns of it, at most
SPEC_FMIN, SPEC_FMAX = 40.0, 16000.0
SPEC_RANGE_DB = 80.0    # what the picture shows under its loudest cell
FFT = 4096              # for the picture; the window is as long as the slice needs
CURVE_STEP_MS = 100.0   # one value of a curve per this
MAX_EVENTS = 800        # events listed in all; the most is kept by chance-free thinning (every n-th)
FLOOR_DB = -90.0


def _mono(y: np.ndarray) -> np.ndarray:
    y = np.asarray(y, dtype=np.float32)
    if y.ndim == 1:
        return y
    return y.mean(axis=1) if y.shape[1] else np.zeros(len(y), np.float32)


def _db(x: float) -> float:
    return float(20.0 * np.log10(max(float(x), 1e-9)))


def wave(y: np.ndarray, points: int = WAVE_POINTS) -> List[List[float]]:
    """[min, max] over `points` slices of y (as many as it has samples when shorter)."""
    y = _mono(y)
    n = len(y)
    if n == 0:
        return []
    points = max(1, min(points, n))
    edges = np.linspace(0, n, points + 1).astype(int)
    out = []
    for a, b in zip(edges[:-1], edges[1:]):
        part = y[a:max(b, a + 1)]
        out.append([round(float(part.min()), 4), round(float(part.max()), 4)])
    return out


def _filterbank(sr: float, nfft: int, bins: int) -> np.ndarray:
    """bins triangular filters, log-spaced between SPEC_FMIN and the lower of SPEC_FMAX and Nyquist."""
    top = min(SPEC_FMAX, sr / 2.0 * 0.98)
    centres = np.geomspace(SPEC_FMIN, top, bins + 2)
    freqs = np.linspace(0.0, sr / 2.0, nfft // 2 + 1)
    bank = np.zeros((bins, len(freqs)), np.float32)
    for i in range(bins):
        lo, mid, hi = centres[i], centres[i + 1], centres[i + 2]
        up = (freqs - lo) / max(mid - lo, 1e-9)
        down = (hi - freqs) / max(hi - mid, 1e-9)
        bank[i] = np.clip(np.minimum(up, down), 0.0, None)
    return bank


def _frames(y: np.ndarray, nfft: int, count: int) -> np.ndarray:
    """count windows of nfft samples (Hann) spread over y, padded by its ends: (count, nfft/2+1) magnitudes."""
    n = len(y)
    pad = np.concatenate([np.zeros(nfft // 2, np.float32), y, np.zeros(nfft // 2, np.float32)])
    centres = np.linspace(0, max(n - 1, 0), count).astype(int)
    window = np.hanning(nfft).astype(np.float32)
    out = np.empty((count, nfft // 2 + 1), np.float32)
    for k, c in enumerate(centres):
        out[k] = np.abs(np.fft.rfft(pad[c:c + nfft] * window))
    return out


def analyse(y: np.ndarray, sr: float, ref: float = 0.0) -> Dict[str, Any]:
    """One sound: its spectrogram, its curves, and its peak. ref: the loudest cell of the whole picture
    (so every layer's spectrogram is on the same scale as the mix's), 0 = this sound's own."""
    y = _mono(y)
    n = len(y)
    out: Dict[str, Any] = {"wave": wave(y), "peak_db": round(_db(float(np.max(np.abs(y))) if n else 0.0), 1)}
    if n < 64:
        return {**out, "spec": None, "curves": None, "_power": 0.0, "_max": 0.0}
    nfft = FFT
    seconds = n / sr
    frames = int(np.clip(round(seconds * 1000.0 / 40.0), 24, SPEC_FRAMES))   # about one column per 40 ms
    mag = _frames(y, nfft, frames)
    bank = _filterbank(sr, nfft, SPEC_BINS)
    power = (mag ** 2) @ bank.T                                   # (frames, bins)
    out["_max"] = float(power.max())
    out["_power"] = float(np.mean(y.astype(np.float64) ** 2))
    out["_spec_power"] = power
    # curves: every CURVE_STEP_MS: the RMS loudness (dB), the spectral centroid (Hz), the flatness (0..1)
    steps = max(2, int(round(seconds * 1000.0 / CURVE_STEP_MS)))
    cm = _frames(y, 2048, steps)
    freqs = np.linspace(0.0, sr / 2.0, cm.shape[1])
    p = cm ** 2 + 1e-12
    centroid = (p * freqs).sum(axis=1) / p.sum(axis=1)
    flat = np.exp(np.mean(np.log(p[:, 1:]), axis=1)) / np.mean(p[:, 1:], axis=1)
    edges = np.linspace(0, n, steps + 1).astype(int)
    loud = [max(FLOOR_DB, _db(float(np.sqrt(np.mean(y[a:max(b, a + 1)].astype(np.float64) ** 2))))) for a, b in zip(edges[:-1], edges[1:])]
    silent = np.array(loud) < FLOOR_DB + 1.0
    out["curves"] = {"t": round(seconds * 1000.0 / steps, 2), "loudness_db": [round(v, 1) for v in loud],
                     "centroid_hz": [None if s else int(round(float(c))) for c, s in zip(centroid, silent)],
                     "flatness": [None if s else round(float(f), 3) for f, s in zip(flat, silent)]}
    out["spec"] = {"bins": SPEC_BINS, "frames": frames, "fmin": SPEC_FMIN, "fmax": round(min(SPEC_FMAX, sr / 2 * 0.98)),
                   "db_range": SPEC_RANGE_DB}
    return out


def _paint(one: Dict[str, Any], ref: float) -> None:
    """The spectrogram of one analysis as bytes (base64), against ref (the loudest cell of the picture)."""
    power = one.pop("_spec_power", None)
    if power is None or one.get("spec") is None:
        return
    ref = ref or float(power.max()) or 1.0
    db = 10.0 * np.log10(np.maximum(power, 1e-20) / ref)
    img = np.clip((db + SPEC_RANGE_DB) / SPEC_RANGE_DB, 0.0, 1.0)             # (frames, bins), 0..1
    data = np.round(img.T * 255.0).astype(np.uint8)                          # row 0 = the lowest bin
    one["spec"]["data"] = base64.b64encode(data.tobytes()).decode("ascii")


def _plain(v: Any) -> Any:
    """A JSON-able copy: numpy numbers as numbers, arrays as lists, anything else as its text, deep ones cut."""
    if isinstance(v, (str, bool)) or v is None:
        return v
    if isinstance(v, (int, float)):
        return None if isinstance(v, float) and not np.isfinite(v) else v
    if isinstance(v, np.generic):
        return _plain(v.item())
    if isinstance(v, np.ndarray):
        return _plain(v.tolist()) if v.size <= 16 else f"array {list(v.shape)}"
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in list(v.items())[:24]}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in list(v)[:24]]
    return str(v)[:80]


def _sources(entry: Dict[str, Any]) -> List[Dict[str, Any]]:
    out = []
    for s in entry.get("sources") or []:
        if not isinstance(s, dict):
            continue
        row = {k: _plain(s[k]) for k in ("path", "role", "unit", "level", "start_ms", "end_ms") if s.get(k) is not None}
        if row not in out:
            out.append(row)
    return out[:8]


def _ops(entry: Dict[str, Any]) -> List[Dict[str, Any]]:
    """What was done to a placed sound (its history), as {op, args} with plain args."""
    out = []
    for h in entry.get("history") or []:
        if isinstance(h, dict):
            out.append({"op": str(h.get("op", "?")), **({"args": _plain(h["args"])} if h.get("args") else {})})
    return out[:12]


EVENT_KEYS = ("at_ms", "duration_ms", "gain_db", "pan", "depth", "send", "cents", "az", "el", "distance", "spread")


def events_of(canvas: Any) -> List[Dict[str, Any]]:
    """Every placement of a canvas and its layers: a plain placed sound is one entry; a play() (many events
    of a voice) is one entry per event, each with its fx chain, its own gain and place, from the stream."""
    out: List[Dict[str, Any]] = []
    streamed = {id(s["entry"]): s for s in getattr(canvas, "streams", [])}
    parts = [canvas] + list(canvas.all_layers())
    for part in parts:
        streamed.update({id(s["entry"]): s for s in getattr(part, "streams", [])})
    for entry in canvas.placed:
        layer = entry.get("layer", "")
        stream = streamed.get(id(entry))
        if stream is None:
            out.append({"layer": layer, "kind": "sound", "at_ms": entry.get("at_ms"), "duration_ms": entry.get("duration_ms"),
                        "gain_db": entry.get("gain_db"), "pan": _plain(entry.get("pan")), "label": entry.get("label", ""),
                        "ops": _ops(entry), "sources": _sources(entry), **({"space": entry["space"]} if entry.get("space") else {})})
            continue
        base = float(entry.get("at_ms") or 0.0)
        voice = stream.get("voice")
        for e in stream["events"]:
            fx = e.get("fx")
            try:
                chain = list(voice._names(fx)) if voice is not None else []
            except Exception:   # noqa: BLE001 — a name the voice no longer knows: shown as it is
                chain = [str(fx)] if fx else []
            row = {"layer": layer, "kind": "event", "label": entry.get("label", ""), "fx": chain}
            for k in EVENT_KEYS:
                if e.get(k) is not None:
                    row[k] = _plain(e[k])
            if "at_ms" in row:
                row["at_ms"] = round(float(row["at_ms"]) + base, 2)
            for k in ("file", "path", "sound", "source", "unit", "name"):
                if isinstance(e.get(k), (str, int)):
                    row[k] = _plain(e[k])
            out.append(row)
    out.sort(key=lambda r: (r.get("at_ms") or 0.0))
    if len(out) > MAX_EVENTS:
        step = len(out) / MAX_EVENTS
        out = [out[int(i * step)] for i in range(MAX_EVENTS)]
    return out


def files_of(manifest: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The files in use (worker.in_use's rows, reduced): name, origin, roles, layers, how many times placed."""
    if not manifest:
        return []
    out = []
    for f in manifest.get("files") or []:
        out.append({"path": f.get("path"), "name": f.get("name"), "origin": f.get("origin"), "database": f.get("database"),
                    "roles": f.get("roles") or [], "layers": f.get("layers") or [], "placed": f.get("placed", 0)})
    return out


def build(master: np.ndarray, layers: Dict[str, np.ndarray], sr: float, *, canvas: Any = None,
          in_use: Optional[Dict[str, Any]] = None, option: int = 1, name: str = "") -> Dict[str, Any]:
    """The overview of one option. master: the mix as heard; layers: {path: each alone, as processed}."""
    mix = analyse(master, sr)
    ones = {path: analyse(y, sr) for path, y in layers.items()}
    ref = max([mix.get("_max", 0.0)] + [o.get("_max", 0.0) for o in ones.values()])   # one scale for every picture
    for one in [mix] + list(ones.values()):
        _paint(one, ref)
    whole = sum(o.get("_power", 0.0) for o in ones.values()) or 1.0
    info = {}
    if canvas is not None:
        info = {lay.path: {"text": lay.text, "gain_db": round(lay.gain_db, 2), "pan": _plain(lay.pan),
                           "master": list(lay.mastered), "sounds": lay.sounds_placed(),
                           "files": lay.files_placed()} for lay in canvas.all_layers()}
    rows = []
    for path, one in ones.items():
        rows.append({"path": path, **info.get(path, {}), "share": round(one.get("_power", 0.0) / whole, 3),
                     **{k: one.get(k) for k in ("wave", "spec", "curves", "peak_db")}})
    return {"name": name, "option": option, "sr": sr, "duration_ms": round(len(master) * 1000.0 / sr, 1),
            "channels": int(master.shape[1]) if master.ndim > 1 else 1,
            "master": {k: mix.get(k) for k in ("wave", "spec", "curves", "peak_db")},
            "layers": rows,
            "events": events_of(canvas) if canvas is not None else [],
            "files": files_of(in_use),
            "master_fx": list(canvas.mastered) if canvas is not None else []}


# ── The file the hub serves ─────────────────────────────────────────────── #

def path_of(folder: str, name: str, option: int) -> str:
    return os.path.join(folder, "overview", f"{name}.{int(option)}.json")


def write(path: str, data: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp = path + ".part"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))
    os.replace(temp, path)


def read(path: str) -> Optional[Dict[str, Any]]:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def making(folder: str, name: str, option: Optional[int], left: List[int]) -> None:
    """<name>.making beside the overviews while the runner makes them: the option in hand and those left
    (the page says so instead of "none yet"); option None removes it."""
    path = os.path.join(folder, "overview", f"{name}.making")
    if option is None:
        try:
            os.remove(path)
        except OSError:
            pass
        return
    write(path, {"option": int(option), "left": [int(k) for k in left]})


def making_now(folder: str, name: str) -> Optional[Dict[str, Any]]:
    return read(os.path.join(folder, "overview", f"{name}.making"))


def clear(folder: str, name: str) -> None:
    """The overviews of an instance, removed: a new batch is about to make them again."""
    there = os.path.join(folder, "overview")
    try:
        for f in os.listdir(there):
            if f.startswith(name + ".") and (f.endswith(".json") or f.endswith(".making")):
                os.remove(os.path.join(there, f))
    except OSError:
        pass


__all__ = ["making", "making_now", "build", "analyse", "wave", "events_of", "files_of", "path_of", "write", "read", "clear"]
