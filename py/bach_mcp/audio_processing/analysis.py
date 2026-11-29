"""
analysis.py
-----------
A sound as text, for a model that cannot hear: what a buffer instance's source is (added to
its prompts by the hub) and what its result became (in send_buffer_process's answer).

    describe(x, sr, title)           the whole description: numbers, the motion, the text spectrogram
    features(x, sr)                  the numbers alone, as a dict (compare() reads two of them)
    motion(x, sr)                    the numbers over time: 12 slices of level, brightness, noise, pitch,
                                     stereo; moves() says in words what moves, wobbles() what goes round
    spectrogram(x, sr)               the text spectrogram alone
    compare(before, after)           one line per thing that changed, before -> after
    differ_over_time(a, b)           where in time two sounds' motions differ (a quality's two ends)

Every measure here hears the sound ALONE (his rule, 2026-11-28: one that needs a "before" to compare
with is not useful). The one claim among them, that something wobbles, is calibrated by his 50% rule
(utilities/calibrate_motion.py -> motion_thresholds.json: about 5% of the database's sounds flagged).

Units as in the score: ms, dB, Hz, and pitches in midicents (6000 = middle C).

The text spectrogram is the sound in time: SLICES columns (equal stretches of the sound) by
BANDS rows (from the air down to the sub), each cell one digit, 0-9, 6 dB a step: 9 is the
loudest cell, 0 is 54 dB or more below it, `.` is silence. A last row, `all`, is the level of
the whole slice. Uses numpy, scipy and librosa; the models that name the sound are in listen.py.
"""

from __future__ import annotations

import json
import os
import warnings
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

SLICES = 24
BANDS: List[Tuple[str, float, float]] = [  # name, low Hz, high Hz; printed from the top down
    ("16k+", 16000, 24000), ("12k", 12000, 16000), ("8k", 8000, 12000), ("6k", 6000, 8000),
    ("4k", 4000, 6000), ("2.5k", 2500, 4000), ("1.5k", 1500, 2500), ("800", 800, 1500),
    ("400", 400, 800), ("200", 200, 400), ("100", 100, 200), ("sub", 20, 100),
]
SUMMARY_BANDS = [("sub", 20, 60), ("low", 60, 250), ("low-mid", 250, 1000), ("mid", 1000, 4000),
                 ("presence", 4000, 8000), ("air", 8000, 24000)]
SILENCE_DB = -70.0
N_FFT, HOP = 2048, 512
MOTION_SLICES = 12
THRESHOLDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "motion_thresholds.json")
DEFAULT_THRESHOLDS: Dict[str, Optional[float]] = {"wobble_level": 0.45, "wobble_brightness": 0.45, "ends_apart": None}
_thresholds: Dict[str, Optional[float]] = {}
_scale: Dict[str, float] = {}


def _calibration() -> Dict[str, Any]:
    try:
        with open(THRESHOLDS, encoding="utf-8") as f:
            found = json.load(f)
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def thresholds() -> Dict[str, Optional[float]]:
    """The calibrated thresholds (motion_thresholds.json), else the defaults. None: a claim that did not
    pass the calibration and is not made (ends_apart: CLAP is then only a number, 2026-11-29: 34% caught)."""
    if not _thresholds:
        found = dict(DEFAULT_THRESHOLDS)
        kept = _calibration().get("thresholds") or {}
        if isinstance(kept, dict):
            found.update({k: None if v is None else float(v) for k, v in kept.items() if k in found})
        _thresholds.update(found)
    return dict(_thresholds)


def clap_scale() -> str:
    """What a CLAP distance means, from the calibration's medians: 'two files of the database about 1;
    a room added 0.22; ...'."""
    if not _scale:
        given = _calibration().get("scale") or {}
        _scale.update({str(k): float(v) for k, v in given.items()} if isinstance(given, dict) else {})
    return "; ".join(["two files of the database about 1"] + [f"{k} {v:.2f}" for k, v in _scale.items()])


def _db(power: np.ndarray | float, floor: float = -120.0) -> np.ndarray | float:
    return np.maximum(10.0 * np.log10(np.maximum(power, 1e-30)), floor)


def _frames(x) -> np.ndarray:
    a = np.asarray(x, dtype=np.float32)
    return a[:, None] if a.ndim == 1 else a


def _mono(x: np.ndarray) -> np.ndarray:
    """The channels' mean, with silence after it up to one analysis window: a sound shorter
    than N_FFT samples (a grain, a click) is analysed like any other."""
    mono = x.mean(axis=1).astype(np.float32)
    return np.pad(mono, (0, N_FFT - len(mono))) if len(mono) < N_FFT else mono


def _power_spectrogram(mono: np.ndarray, sr: float) -> Tuple[np.ndarray, np.ndarray]:
    """|STFT|^2 of the mono signal, (bins, frames), and the frequency of each bin."""
    from scipy.signal import stft
    _, _, z = stft(mono, fs=sr, nperseg=N_FFT, noverlap=N_FFT - HOP, boundary="zeros", padded=True)
    return (np.abs(z) ** 2).astype(np.float64), np.fft.rfftfreq(N_FFT, 1.0 / sr)


def spectrogram(x, sr: float, slices: int = SLICES) -> str:
    """The text spectrogram (see the module's docstring)."""
    x = _frames(x)
    if len(x) == 0:
        return "spectrogram: no sound"
    mono = _mono(x)
    power, freqs = _power_spectrogram(mono, sr)
    edges = np.linspace(0, power.shape[1], slices + 1).astype(int)
    edges[-1] = power.shape[1]
    cells = np.full((len(BANDS), slices), -120.0)
    total = np.full(slices, -120.0)
    for s in range(slices):
        a, b = edges[s], max(edges[s + 1], edges[s] + 1)
        block = power[:, a:b].mean(axis=1)
        total[s] = _db(block.sum())
        for r, (_, low, high) in enumerate(BANDS):
            band = block[(freqs >= low) & (freqs < min(high, sr / 2))]
            cells[r, s] = _db(band.sum()) if band.size else -120.0
    top = cells.max()

    def digit(value: float, loudest: float) -> str:
        if value <= -110 or value < loudest - 80:
            return "."
        return str(int(np.clip(9 + np.floor((value - loudest) / 6.0 + 1e-9), 0, 9)))

    ms_per = len(x) * 1000.0 / sr / slices
    lines = [f"spectrogram: {slices} slices of {ms_per:.0f} ms (left to right), one digit per cell, 6 dB a step; "
             f"9 = the loudest cell, 0 = 54 dB or more below it, . = silence"]
    for r, (name, _, _) in enumerate(BANDS):
        if BANDS[r][1] >= sr / 2:
            continue
        lines.append(f"{name:>5} " + " ".join(digit(v, top) for v in cells[r]))
    lines.append(f"{'all':>5} " + " ".join(digit(v, total.max()) for v in total))
    marks = [f"{int(round(s * ms_per)):d}" for s in range(0, slices, 6)]
    lines.append(f"{'ms':>5} " + "".join(m.ljust(12) for m in marks))
    return "\n".join(lines)


def features(x, sr: float, light: bool = False) -> Dict[str, Any]:
    """The numbers the description is made of. Empty sound: {"frames": 0}. light: only what a
    quality's two ends compare (worker.ends_line): no partials, tail or room time, and the sustained
    share from a coarser split (sustained_share), about 16 times faster; both ends are measured so."""
    x = _frames(x)
    out: Dict[str, Any] = {"frames": int(len(x)), "channels": int(x.shape[1]), "sr": float(sr),
                           "ms": len(x) * 1000.0 / sr if sr else 0.0}
    if len(x) == 0 or not np.any(x):
        out["silent"] = True
        return out
    import librosa

    mono = _mono(x)
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x.astype(np.float64) ** 2)))
    out.update(peak_db=float(_db(peak ** 2)), rms_db=float(_db(rms ** 2)), crest_db=float(_db(peak ** 2) - _db(rms ** 2)))

    frame_rms = librosa.feature.rms(y=mono, frame_length=N_FFT, hop_length=HOP)[0]
    frame_db = _db(frame_rms ** 2)
    loud = np.nonzero(frame_db > max(SILENCE_DB, frame_db.max() - 60))[0]
    to_ms = HOP * 1000.0 / sr
    out["sound_from_ms"] = float(loud[0] * to_ms) if loud.size else 0.0
    out["sound_to_ms"] = float(min((loud[-1] + 1) * to_ms, out["ms"])) if loud.size else 0.0

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        onsets = librosa.onset.onset_detect(y=mono, sr=sr, hop_length=HOP, units="time", backtrack=True)
    out["onsets_ms"] = [float(t * 1000.0) for t in onsets]

    power, freqs = _power_spectrogram(mono, sr)
    spectrum = power.mean(axis=1)
    weights = power.sum(axis=0)
    active = weights > weights.max() * 1e-6
    centroid = (freqs[:, None] * power).sum(axis=0) / np.maximum(weights, 1e-30)
    out["centroid_hz"] = float(np.average(centroid[active], weights=weights[active]))
    out["centroid_range_hz"] = [float(np.percentile(centroid[active], 10)), float(np.percentile(centroid[active], 90))]
    cumulative = np.cumsum(spectrum) / max(spectrum.sum(), 1e-30)
    out["rolloff_hz"] = float(freqs[min(np.searchsorted(cumulative, 0.85), len(freqs) - 1)])
    flat = librosa.feature.spectral_flatness(S=np.sqrt(power[:, active]) if active.any() else np.sqrt(power))[0]
    out["flatness"] = float(np.mean(flat))
    total = max(spectrum.sum(), 1e-30)
    out["bands_db"] = {name: float(_db(spectrum[(freqs >= low) & (freqs < high)].sum() / total))
                       for name, low, high in SUMMARY_BANDS if low < sr / 2}

    if light:
        out["harmonic_share"] = sustained_share(mono)
    else:
        harmonic, percussive = librosa.decompose.hpss(librosa.stft(mono, n_fft=N_FFT, hop_length=HOP))
        h, p = float(np.sum(np.abs(harmonic) ** 2)), float(np.sum(np.abs(percussive) ** 2))
        out["harmonic_share"] = h / max(h + p, 1e-30)
        out["partials"] = _partials(np.mean(np.abs(harmonic) ** 2, axis=1), freqs, sr)
        out["tail_ms"] = _tail(frame_db, to_ms)
        out["reverb_ms"] = _reverberation_ms(x, sr)

    if x.shape[1] >= 2:
        left, right = x[:, 0].astype(np.float64), x[:, 1].astype(np.float64)
        denominator = np.sqrt(np.sum(left ** 2) * np.sum(right ** 2))
        out["correlation"] = float(np.sum(left * right) / denominator) if denominator > 0 else 1.0
        mid, side = (left + right) / 2, (left - right) / 2
        out["side_db"] = float(_db(np.mean(side ** 2)) - _db(np.mean(mid ** 2)))
        out["balance_db"] = float(_db(np.mean(right ** 2)) - _db(np.mean(left ** 2)))
    return out


def sustained_share(mono: np.ndarray) -> float:
    """The share of sustained sound (harmonic / harmonic + percussive), from a coarse split: four bins
    pooled, hop 1024, shorter median kernels. On 40 of the database's sounds (2026-11-29): about 16
    times faster than features', 0.04 lower on average and within 0.09 of it for 90% of them; between
    a sound and a changed version, the same direction 18 times in 20."""
    import librosa
    S = np.abs(librosa.stft(mono, n_fft=N_FFT, hop_length=2 * HOP))
    bins = (S.shape[0] // 4) * 4
    S = S[:bins].reshape(bins // 4, 4, -1).sum(axis=1)
    if S.shape[1] < 2:
        return 0.5
    harmonic, percussive = librosa.decompose.hpss(S, kernel_size=(17, 9), power=2.0)
    h, p = float(np.sum(harmonic ** 2)), float(np.sum(percussive ** 2))
    return h / max(h + p, 1e-30)


def _partials(spectrum: np.ndarray, freqs: np.ndarray, sr: float, count: int = 8) -> List[Tuple[int, float]]:
    """The strongest peaks of the harmonic part: (midicents, dB below the strongest), low to high."""
    from scipy.signal import find_peaks
    usable = (freqs >= 30) & (freqs <= min(8000, sr / 2))
    db = _db(spectrum)
    top = db[usable].max() if usable.any() else -120
    peaks, _ = find_peaks(np.where(usable, db, -200), prominence=10, height=top - 40)
    peaks = sorted(peaks, key=lambda k: -db[k])[:count]
    out = []
    for k in sorted(peaks):
        if 0 < k < len(db) - 1:  # parabolic interpolation of the peak's frequency
            a, b, c = db[k - 1], db[k], db[k + 1]
            shift = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
        else:
            shift = 0.0
        hz = (k + shift) * sr / N_FFT
        if hz > 0:
            out.append((int(round(6900 + 1200 * np.log2(hz / 440.0))), float(db[k] - top)))
    return out


def _tail(frame_db: np.ndarray, to_ms: float) -> Optional[float]:
    """How long the end takes to fall 30 dB from the last strong peak, in ms (None: it does not)."""
    if frame_db.size < 4:
        return None
    strong = np.nonzero(frame_db > frame_db.max() - 12)[0]
    last = strong[-1]
    level = frame_db[last]
    below = np.nonzero(frame_db[last:] < level - 30)[0]
    return float(below[0] * to_ms) if below.size else None


def _reverberation_ms(x: np.ndarray, sr: float) -> Optional[float]:
    """audio_core.reverberation_ms (the code's own library, put on the path when it is not)."""
    try:
        import audio_core
    except ImportError:
        import os
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "library"))
        import audio_core
    return audio_core.reverberation_ms(x, sr)


def _room(ms: Optional[float]) -> str:
    if ms is None:
        return "no decay to measure (continuous, or cut)"
    word = ("dry" if ms < 350 else "a short room or ring" if ms < 900 else "reverberant" if ms < 2000
            else "very reverberant, washed")
    return f"sounds die away 60 dB in about {ms:.0f} ms ({word}: a room, or their own ring)"


def _quality(f: Dict[str, Any]) -> List[str]:
    """A few plain words on what the numbers mean, so they are read the same way every time."""
    words = []
    words.append("bright" if f["centroid_hz"] > 3000 else "dark" if f["centroid_hz"] < 800 else "mid-bright")
    words.append("noisy" if f["flatness"] > 0.3 else "tonal" if f["flatness"] < 0.05 else "mixed tonal/noisy")
    words.append("very dynamic" if f["crest_db"] > 18 else "compressed" if f["crest_db"] < 9 else "dynamic")
    return words


def describe(x, sr: float, title: str, extra: Optional[List[str]] = None,
             f: Optional[Dict[str, Any]] = None, pitch: Optional[Dict[str, Any]] = None) -> str:
    """The description of a sound: a title line, the numbers, the lines in `extra` (what it is,
    from listen.py), the motion, then the text spectrogram. f: its features(x, sr), when already
    computed; pitch: the pitch model's steps (listen.Pitch.describe), for the motion's pitch row."""
    f = features(x, sr) if f is None else f
    head = f"{title}: {f['ms']:.0f} ms, {f['channels']} ch, {f['sr']:g} Hz"
    if f.get("silent"):
        return head + "\nsilent (no sound in it)"
    lines = [head, f"level      peak {f['peak_db']:.1f} dBFS, rms {f['rms_db']:.1f} dB, crest {f['crest_db']:.0f} dB "
             f"({', '.join(_quality(f))})"]
    if f["sound_from_ms"] > 50 or f["ms"] - f["sound_to_ms"] > 50:
        lines.append(f"sound      from {f['sound_from_ms']:.0f} to {f['sound_to_ms']:.0f} ms (silence around it)")
    onsets = f["onsets_ms"]
    if onsets:
        shown = " ".join(f"{t:.0f}" for t in onsets[:16]) + (" ..." if len(onsets) > 16 else "")
        lines.append(f"events     {len(onsets)} onsets, at ms: {shown}")
    else:
        lines.append("events     no clear onsets (continuous)")
    low, high = f["centroid_range_hz"]
    lines.append(f"spectrum   centroid {f['centroid_hz']:.0f} Hz (from {low:.0f} to {high:.0f}), rolloff {f['rolloff_hz']:.0f} Hz, "
                 f"flatness {f['flatness']:.2f}")
    lines.append("bands dB   " + " | ".join(f"{k} {v:.0f}" for k, v in f["bands_db"].items()))
    lines.append(f"material   harmonic {100 * f['harmonic_share']:.0f} % / percussive {100 * (1 - f['harmonic_share']):.0f} %")
    if f["partials"]:
        lines.append("partials   (midicents, dB) " + "  ".join(f"{mc} {db:.0f}" for mc, db in f["partials"]))
    tail = f["tail_ms"]
    lines.append(f"tail       falls 30 dB in {tail:.0f} ms after the last strong peak" if tail is not None
                 else "tail       does not fall 30 dB before the end (it is cut, or rings on)")
    if "reverb_ms" in f:
        lines.append(f"room       {_room(f['reverb_ms'])}")
    if "correlation" in f:
        width = "mono-like" if f["correlation"] > 0.95 else "narrow" if f["correlation"] > 0.7 else "wide" if f["correlation"] > 0.2 else "very wide / out of phase"
        lines.append(f"stereo     correlation {f['correlation']:.2f} ({width}), side {f['side_db']:.0f} dB below mid, "
                     f"right-left {f['balance_db']:+.1f} dB")
    lines += extra or []
    lines += motion_lines(x, sr, pitch)
    lines.append(spectrogram(x, sr))
    return "\n".join(lines)


def compare(before: Dict[str, Any], after: Dict[str, Any]) -> List[str]:
    """What changed, before -> after, one line each (only what both have)."""
    if before.get("silent") or after.get("silent") or not before.get("frames") or not after.get("frames"):
        return [f"duration    {before.get('ms', 0):.0f} -> {after.get('ms', 0):.0f} ms"]
    rows = [("duration", "ms", "{:.0f} ms"), ("level rms", "rms_db", "{:.1f} dB"), ("peak", "peak_db", "{:.1f} dBFS"),
            ("crest", "crest_db", "{:.0f} dB"), ("centroid", "centroid_hz", "{:.0f} Hz"), ("rolloff", "rolloff_hz", "{:.0f} Hz"),
            ("flatness", "flatness", "{:.2f}"), ("harmonic", "harmonic_share", "{:.0%}"), ("correlation", "correlation", "{:.2f}")]
    out = []
    for label, key, fmt in rows:
        if key in before and key in after:
            out.append(f"{label:<12}{fmt.format(before[key])} -> {fmt.format(after[key])}")
    out.append(f"onsets      {len(before['onsets_ms'])} -> {len(after['onsets_ms'])}")
    tails = [f"{t:.0f} ms" if t is not None else "rings on" for t in (before["tail_ms"], after["tail_ms"])]
    out.append(f"tail        {tails[0]} -> {tails[1]}")
    if "reverb_ms" in before and "reverb_ms" in after:
        rooms = [f"{t:.0f} ms" if t is not None else "none" for t in (before["reverb_ms"], after["reverb_ms"])]
        out.append(f"room        {rooms[0]} -> {rooms[1]}")
    return out


# ── Motion: the numbers over time ────────────────────────────────────────── #

def motion(x, sr: float, pitch: Optional[Dict[str, Any]] = None, slices: int = MOTION_SLICES) -> Dict[str, Any]:
    """The sound in `slices` equal stretches. For each: "level" (dB rms), "brightness" (the centroid,
    Hz), "noise" (0 tonal .. 1 noise: the flatness of its spectrum within the band it fills, so a
    filtered noise is still a noise), "pitch" (midicents, the median of the pitch model's pitched
    steps in it: `pitch` as listen.Pitch.describe gives them; None without them), and with two
    channels "balance" (right - left, dB) and "correlation" (1 mono-like .. 0 wide). None where a
    slice is silent (the level: 60 dB below the loudest slice; the rest: 40 dB) or unpitched.
    "at": each slice's middle, s."""
    x = _frames(x)
    if len(x) == 0 or not np.any(x):
        return {"silent": True}
    slices = max(1, int(slices))
    edges = np.linspace(0, len(x), slices + 1).astype(int)
    mono = _mono(x)
    power, freqs = _power_spectrogram(mono, sr)
    cols = np.linspace(0, power.shape[1], slices + 1).astype(int)
    level_all = [float(_db(np.mean(x[edges[i]:max(edges[i + 1], edges[i] + 1)].astype(np.float64) ** 2))) for i in range(slices)]
    loudest = max(level_all)
    out: Dict[str, Any] = {"ms": len(x) * 1000.0 / sr / slices,
                           "at": [float((edges[i] + edges[i + 1]) / 2 / sr) for i in range(slices)],
                           "level": [], "brightness": [], "noise": []}
    sounding = []
    for i in range(slices):
        heard = level_all[i] > max(SILENCE_DB, loudest - 60.0)
        on = level_all[i] > max(SILENCE_DB, loudest - 40.0)    # loud enough for its colour to mean something
        sounding.append(on)
        a, b = cols[i], max(cols[i + 1], cols[i] + 1)
        block = power[:, a:b].mean(axis=1)
        out["level"].append(round(level_all[i], 1) if heard else None)
        out["brightness"].append(float((freqs * block).sum() / max(block.sum(), 1e-30)) if on else None)
        if on:
            filled = np.cumsum(block) / max(block.sum(), 1e-30)
            band = block[(freqs >= 40.0) & (freqs <= max(freqs[min(np.searchsorted(filled, 0.95), len(freqs) - 1)], 200.0))]
            band = np.maximum(band, 1e-30)
            out["noise"].append(float(np.exp(np.mean(np.log(band))) / np.mean(band)) if len(band) else None)
        else:
            out["noise"].append(None)
    if pitch and pitch.get("pitches"):
        steps = np.asarray(pitch["pitches"], dtype=np.float64)
        when = (np.arange(len(steps)) + 0.5) * float(pitch.get("step", 250.0)) / 1000.0
        row = []
        for i in range(slices):
            inside = steps[(when >= edges[i] / sr) & (when < edges[i + 1] / sr)]
            voiced = inside[inside > 0]
            row.append(float(np.median(voiced)) if sounding[i] and len(inside) and len(voiced) * 2 >= len(inside) else None)
        out["pitch"] = row if any(v is not None for v in row) else None
    if x.shape[1] >= 2:
        out["balance"], out["correlation"] = [], []
        for i in range(slices):
            seg = x[edges[i]:max(edges[i + 1], edges[i] + 1)].astype(np.float64)
            left, right = seg[:, 0], seg[:, 1]
            l2, r2 = float(np.sum(left ** 2)), float(np.sum(right ** 2))
            on = sounding[i] and l2 + r2 > 0
            out["balance"].append(float(_db(r2 / len(seg)) - _db(l2 / len(seg))) if on else None)
            out["correlation"].append(float(np.sum(left * right) / np.sqrt(l2 * r2)) if on and l2 > 0 and r2 > 0 else None)
    return out


def _hz(v: float) -> str:
    return f"{v / 1000:.0f}k" if v >= 9950 else f"{v / 1000:.1f}k" if v >= 1000 else f"{v:.0f}"


def _side(v: float) -> str:
    return "C" if abs(v) < 1.0 else f"R{v:.0f}" if v > 0 else f"L{-v:.0f}"


ROWS = (   # key, label in the block, format, how much is a move, read as a ratio, the words for up and down
    ("level", "level dB", lambda v: f"{v:.0f}", 6.0, False, ("level", "rises", "falls"), lambda v: f"{v:.0f} dB"),
    ("brightness", "bright Hz", _hz, np.log(1.5), True, ("brightness", "rises", "falls"), lambda v: f"{_hz(v)} Hz"),
    ("noise", "noise", lambda v: f"{v:.2f}"[1:] if v < 1 else "1.0", 0.15, False, ("noise", "rises", "falls"), lambda v: f"{v:.2f}"),
    ("pitch", "pitch mc", lambda v: f"{v:.0f}", 50.0, False, ("pitch", "rises", "falls"), lambda v: f"{v:.0f} mc"),
    ("balance", "position", _side, 6.0, False, ("position", "goes right", "goes left"), _side),
    ("correlation", "width", lambda v: ".00" if abs(v) < 0.005 else f"{v:.2f}".replace("0.", "."), 0.3, False,
     ("stereo correlation", "rises (narrower)", "falls (wider)"), lambda v: f"{v:.2f}"),
)


def _trend(values: List[Optional[float]], at: List[float], enough: float, ratio: bool, words: tuple, say) -> str:
    """How one row moves, in words; '' when it moves less than `enough` (a ratio's log when `ratio`)."""
    pts = [(t, v) for t, v in zip(at, values) if v is not None and (v > 0 or not ratio)]
    if len(pts) < 3:
        return ""
    t = np.array([p[0] for p in pts])
    v = np.array([p[1] for p in pts])
    w = np.log(v) if ratio else v
    span = float(w.max() - w.min())
    if span < enough:
        return ""
    name, up, down = words
    d = np.diff(w)
    big = d[np.abs(d) > enough / 3]
    if len(big) and int(np.sum(np.diff(np.sign(big)) != 0)) >= 3:
        return f"{name} goes back and forth between {say(v.min())} and {say(v.max())}"
    first, last = float(w[0]), float(w[-1])
    if abs(last - first) >= 0.7 * span:   # mostly one way: where most of it happens
        progress = np.clip((w - first) / (last - first), 0.0, 1.0)
        start, end = float(t[np.argmax(progress >= 0.1)]), float(t[np.argmax(progress >= 0.9)])
        where = ("" if end - start >= 0.6 * (t[-1] - t[0]) else f", most of it at {start:.1f} s" if end - start < 1e-6
                 else f", most of it from {start:.1f} to {end:.1f} s")
        return f"{name} {up if last > first else down} {say(v[0])} -> {say(v[-1])}{where}"
    top, bottom = int(np.argmax(w)), int(np.argmin(w))
    if w[top] - max(first, last) >= w[bottom] and w[top] - max(first, last) >= min(first, last) - w[bottom]:
        return f"{name} {up} to {say(v[top])} at {t[top]:.1f} s, then {down} to {say(v[-1])}"
    return f"{name} {down} to {say(v[bottom])} at {t[bottom]:.1f} s, then {up} to {say(v[-1])}"


def moves(m: Dict[str, Any]) -> List[str]:
    """What moves in a motion, row by row, in words (only what moves enough to be heard)."""
    if m.get("silent"):
        return []
    out = []
    for key, _, _, enough, ratio, words, say in ROWS:
        if m.get(key):
            said = _trend(m[key], m["at"], enough, ratio, words, say)
            if said:
                out.append(said)
    return out


def wobbles(x, sr: float, limits: Optional[Dict[str, float]] = None) -> List[Dict[str, Any]]:
    """What goes round steadily, 0.5 to 20 times a second: the level (a tremolo, a pulse, ducking) and
    the brightness (a filter on an LFO): [{"of", "hz", "depth" (dB, or octaves for brightness, peak to
    peak), "share" (of the motion at that rate), "low", "high" (brightness, Hz)}]. Calibrated: a row is
    claimed only when its share is over the threshold (thresholds())."""
    x = _frames(x)
    if len(x) < sr * 1.0 or not np.any(x):
        return []
    limits = thresholds() if limits is None else limits
    power, freqs = _power_spectrogram(_mono(x), sr)
    rate = sr / HOP
    total = power.sum(axis=0)
    level = _db(total)
    on = level > level.max() - 40.0
    if on.sum() < rate:   # less than a second of sound
        return []
    level = np.maximum(level, level.max() - 40.0)
    centroid = (freqs[:, None] * power).sum(axis=0) / np.maximum(total, 1e-30)
    octaves = np.log2(np.maximum(centroid, 20.0))
    octaves = np.where(on, octaves, np.median(octaves[on]))
    seconds = len(level) / rate
    found = []
    for of, signal, least in (("level", level, 3.0), ("brightness", octaves, 0.25)):
        t = np.arange(len(signal))
        s = signal - np.polyval(np.polyfit(t / len(t), signal, 3), t / len(t))   # the overall shape out
        window = np.hanning(len(s))
        size = 4 * len(s)
        spectrum = np.abs(np.fft.rfft(s * window, size)) ** 2
        f = np.fft.rfftfreq(size, 1.0 / rate)
        band = (f >= max(0.5, 4.0 / seconds)) & (f <= 20.0)               # four cycles at least
        wide = (f >= 0.3) & (f <= 25.0)
        if not band.any() or spectrum[wide].sum() <= 0:
            continue
        k = int(np.flatnonzero(band)[np.argmax(spectrum[band])])
        if k == int(np.flatnonzero(band)[0]) or spectrum[k - 1] >= spectrum[k]:
            continue   # still falling at the slow edge: what is left of the overall shape, not a round
        near = np.abs(f - f[k]) <= rate / len(s) * 1.5                  # the peak, as wide as the window lets it be
        share = float(spectrum[near].sum() / spectrum[wide].sum())
        kept = np.fft.irfft(np.where(near, np.fft.rfft(s * window, size), 0), size)[:len(s)]
        depth = float(2.0 * np.sqrt(2.0) * np.std(kept[len(s) // 8: -len(s) // 8 or None] / np.maximum(window[len(s) // 8: -len(s) // 8 or None], 1e-3)))
        if share >= limits[f"wobble_{of}"] and depth >= least:
            entry = {"of": of, "hz": round(float(f[k]), 2), "depth": round(depth, 2), "share": round(share, 2)}
            if of == "brightness":
                middle = float(np.median(octaves[on]))
                entry.update(low=float(2 ** (middle - depth / 2)), high=float(2 ** (middle + depth / 2)))
            found.append(entry)
    return found


def motion_lines(x, sr: float, pitch: Optional[Dict[str, Any]] = None) -> List[str]:
    """The motion block of a description: the rows, then what moves and what goes round, in words."""
    m = motion(x, sr, pitch)
    if m.get("silent"):
        return []
    lines = [f"motion     {len(m['level'])} slices of {m['ms']:.0f} ms (left to right; . silent, - unpitched)"]
    for key, label, fmt, _, _, _, _ in ROWS:
        row = m.get(key)
        if row:
            empty = "-" if key == "pitch" else "."
            lines.append(f"  {label:<10} " + " ".join(f"{fmt(v) if v is not None else empty:>5}" for v in row))
    said = moves(m)
    for w in wobbles(x, sr):
        said.append(f"level wobbles {w['hz']:.1f} times a second, {w['depth']:.0f} dB deep" if w["of"] == "level" else
                    f"brightness wobbles {w['hz']:.1f} times a second, between {_hz(w['low'])} and {_hz(w['high'])} Hz")
    lines.append("moves      " + ("; ".join(said) if said else "nothing measured moves much over time"))
    return lines


ASPECTS = (   # key, how much is a difference, read as a ratio, the words for more and less
    ("level", 3.0, False, ("louder", "quieter")), ("brightness", np.log(1.25), True, ("brighter", "darker")),
    ("noise", 0.15, False, ("noisier", "more tonal")), ("pitch", 50.0, False, ("higher", "lower")),
    ("balance", 4.0, False, ("further right", "further left")), ("correlation", 0.25, False, ("narrower", "wider")),
)


def differ_over_time(a: Dict[str, Any], b: Dict[str, Any]) -> str:
    """Where in time b's motion differs from a's (slice by slice, each over its own length) and how:
    'the same until 40%, then darker and quieter'; '' when no slice differs."""
    if a.get("silent") or b.get("silent") or len(a.get("level") or []) != len(b.get("level") or []):
        return ""
    count = len(a["level"])
    differs = np.zeros(count, dtype=bool)
    signs: Dict[str, List[float]] = {}
    for key, enough, ratio, _ in ASPECTS:
        ra, rb = a.get(key), b.get(key)
        if not ra or not rb:
            continue
        for i, (va, vb) in enumerate(zip(ra, rb)):
            if va is None or vb is None or (ratio and (va <= 0 or vb <= 0)):
                continue
            d = np.log(vb / va) if ratio else vb - va
            if abs(d) >= enough:
                differs[i] = True
                signs.setdefault(key, [0.0] * count)[i] = float(np.sign(d))
    if not differs.any():
        return ""
    where = np.flatnonzero(differs)
    first, last = int(where[0]), int(where[-1])
    words = []
    for key, _, _, (more, less) in ASPECTS:
        marked = [v for v in signs.get(key, []) if v != 0]
        if len(marked) * 2 >= len(where):
            words.append(more if sum(marked) > 0 else less)
    how = " and ".join(words) or "different"
    pct = lambda i: int(round(100 * i / count))
    if first == 0 and last == count - 1:
        return f"{how} throughout"
    if first == 0:
        return f"{how} until {pct(last + 1)}%, then the same"
    if last == count - 1:
        return f"the same until {pct(first)}%, then {how}"
    return f"{how} from {pct(first)}% to {pct(last + 1)}% only"


__all__ = ["describe", "features", "spectrogram", "compare", "motion", "moves", "wobbles", "motion_lines",
           "differ_over_time", "thresholds", "clap_scale", "sustained_share", "SLICES", "BANDS", "MOTION_SLICES"]
