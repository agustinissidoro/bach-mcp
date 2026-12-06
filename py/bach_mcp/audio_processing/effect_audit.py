"""The effect audit of the listen test: what each effect of a recipe does to its result.

While the listen test renders, every effect the recipe calls itself (not the ones a treatment or an
engine calls inside) is recorded with its line in the file: a *site*. ae.finish's steps that are
on are sites of their own (finish.glue, finish.bright ...). Then the recipe is rendered again with
one site switched off at a time (its input given back unchanged, at the shape its result would
have had), and the two results are compared: how much the sound changes in level, colour and
time, and its tail. An effect that changes almost nothing is named so that it is cut or set so it
is heard.

The order in which the effects ran is checked against the rules of a chain (dynamics before the
space, nothing after ae.finish, no stacked filters or rooms, no room near full wet): those notes
come from the recording alone.

This compares two renders of the same code, never the result with its source: it judges the code,
not the sound.
"""
from __future__ import annotations

import contextlib
import functools
import inspect
import sys
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

# the effects audited: what a recipe passes a sound through (not what makes or cuts a sound)
EFFECTS = {
    "audio_treat": ("filter", "band", "compress", "distort", "crush", "reverb", "room", "distance", "delay",
                    "widen", "width", "tremolo", "ring", "transients", "spectral_gate", "dereverb", "fx",
                    "match_spectrum", "imprint", "convolve"),
    "audio_engines": ("finish",),
    "audio_plugins": ("use", "saturate", "compress", "eq", "limit", "space", "echo", "modulate", "crush"),
}
SPACE = ("reverb", "room", "distance", "delay", "convolve")
DYNAMICS = ("compress", "distort", "crush", "transients")
UNAUDITED = ("finish", "finish.clean")   # finish: its steps are the sites; its cleaning is a safety, kept
MOST_SITES = 8          # sites switched off, in the order they ran; the others are named
BANDS = 48              # the colour compared in this many bands, 40 Hz .. 16 kHz
FRAME_MS = 46.0
FLOOR_DB = 60.0         # what is this far under the loudest moment is not compared
NOTHING_DB = 1.0        # under this: removing it changes almost nothing
CLEAR_DB = 3.0          # from this: clearly heard
WIDTH_DB = 3.0          # the side against the middle changing this much: heard as width
WET_HIGH = 0.5          # a room or reverb over this is mostly the room

_state = threading.local()


def _get(name: str, default: Any) -> Any:
    return getattr(_state, name, default)


def _line(path: Optional[str]) -> Optional[int]:
    """The recipe's line that made the current call."""
    frame = sys._getframe(2)
    while frame is not None:
        if path and frame.f_code.co_filename == path:
            return frame.f_lineno
        frame = frame.f_back
    return None


def _print(value: Any) -> Optional[tuple]:
    """A fingerprint of a sound (its shape and a few of its values): what lets the chain rules tell that
    one effect got what another made (the same sound), not only that it ran later."""
    value = getattr(value, "samples", value)
    if not isinstance(value, np.ndarray) or not value.size:
        return None
    flat = value.reshape(-1)
    return (value.shape, round(float(np.abs(flat[::max(1, flat.size // 64)]).sum()), 5))


def _as_input(fn: Callable, args: tuple, kwargs: dict) -> Optional[np.ndarray]:
    raw = args[0] if args else kwargs.get("x")
    raw = getattr(raw, "samples", raw)   # a Sound (ap's verbs take one): its samples
    try:
        import audio_core as ac
        return np.ascontiguousarray(ac.as_frames(raw), dtype=np.float32)
    except Exception:  # noqa: BLE001 — not samples: not bypassed
        return None


def _shaped(x: np.ndarray, like: Any) -> Any:
    """x at the shape of the result it stands for: its channels, its length (silence after); a Sound
    when the result is one."""
    if hasattr(like, "samples") and hasattr(like, "_made"):
        return like._made(_shaped(x, like.samples), "switched off", {}, [])
    if not isinstance(like, np.ndarray) or like.ndim != 2:
        return like
    n, c = like.shape
    y = x if x.shape[1] == c else (np.repeat(x.mean(axis=1, keepdims=True), c, axis=1) if c > 1 else
                                   x.mean(axis=1, keepdims=True))
    y = y[:n] if len(y) >= n else np.pad(y, ((0, n - len(y)), (0, 0)))
    return y.astype(like.dtype, copy=False)


def _arguments(fn: Callable, args: tuple, kwargs: dict) -> Dict[str, Any]:
    try:
        bound = inspect.signature(fn).bind(*args, **kwargs)
    except TypeError:
        return {}
    out = {}
    for k, v in bound.arguments.items():
        if k in ("wet", "threshold_db", "kind", "ratio", "drive_db", "hz", "space", "glue", "drive", "plugin") and \
                (isinstance(v, (int, float, str)) and not isinstance(v, bool)):
            out[k] = v
    return out


def _wrap(module: str, name: str, fn: Callable) -> Callable:
    @functools.wraps(fn)
    def audited(*args, **kwargs):
        depth = _get("depth", 0)
        if depth or _get("mode", None) is None:
            _state.depth = depth + 1
            try:
                return fn(*args, **kwargs)
            finally:
                _state.depth = depth
        counts = _state.counts
        counts[name] = counts.get(name, 0) + 1
        key = f"{name}#{counts[name]}"
        site = None
        if _state.mode == "record":
            site = {"key": key, "name": name, "module": module, "line": _line(_state.path),
                    "args": _arguments(fn, args, kwargs), "order": len(_state.sites),
                    "in": _print(args[0] if args else kwargs.get("x"))}
            _state.sites.append(site)
        _state.current = key
        _state.depth = 1
        try:
            result = fn(*args, **kwargs)   # run even when switched off: the chances drawn stay the same
        finally:
            _state.depth = 0
            _state.current = None
        if site is not None:
            site["out"] = _print(result)
        if _state.mode == "bypass" and key in _state.off:
            given = _as_input(fn, args, kwargs)
            if given is not None:
                return _shaped(given, result)
        return result
    audited.__audited__ = True
    return audited


def stage(step: str) -> bool:
    """Called by ae.finish before each step it runs: False when that step is switched off. Records
    the step as a site of its own (finish.<step> of that finish call)."""
    if _get("mode", None) is None or _get("current", None) is None:
        return True
    key = f"finish.{step}@{_state.current}"
    if _state.mode == "record":
        parent = next((s for s in reversed(_state.sites) if s["key"] == _state.current), None)
        _state.sites.append({"key": key, "name": f"finish.{step}", "line": parent["line"] if parent else None,
                             "args": {}, "order": len(_state.sites), "stage": True})
        return True
    return key not in _state.off


def _install() -> None:
    import importlib
    for module, names in EFFECTS.items():
        mod = importlib.import_module(module)
        for name in names:
            fn = getattr(mod, name, None)
            if callable(fn) and not getattr(fn, "__audited__", False):
                setattr(mod, name, _wrap(module, name, fn))
        if module == "audio_engines":
            mod.AUDIT_STAGE = stage


@contextlib.contextmanager
def _mode(mode: str, path: Optional[str], off: frozenset = frozenset()):
    _install()
    _state.mode, _state.path, _state.off = mode, path, off
    _state.counts, _state.depth, _state.current = {}, 0, None
    if mode == "record":
        _state.sites = []
    try:
        yield _state
    finally:
        _state.mode = None


def recording(path: str):
    """with recording(path) as st: ... — st.sites afterwards: every effect the file called."""
    return _mode("record", path)


def switched_off(path: str, key: str):
    return _mode("bypass", path, frozenset([key]))


# ── Measures ─────────────────────────────────────────────────────────────── #

def _bands(y: np.ndarray, sr: float) -> np.ndarray:
    """(frames, BANDS) levels in dB of y's mono, 40 Hz .. 16 kHz, log-spaced bands."""
    mono = y.mean(axis=1).astype(np.float64) if y.ndim == 2 else np.asarray(y, np.float64)
    n = 1 << int(np.ceil(np.log2(max(64, sr * FRAME_MS / 1000.0))))
    hop = n // 2
    if len(mono) < n:
        mono = np.pad(mono, (0, n - len(mono)))
    count = 1 + (len(mono) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(count)[:, None]
    power = np.abs(np.fft.rfft(mono[idx] * np.hanning(n), axis=1)) ** 2
    f = np.fft.rfftfreq(n, 1.0 / sr)
    edges = np.geomspace(40.0, min(16000.0, sr * 0.45), BANDS + 1)
    which = np.digitize(f, edges) - 1
    out = np.zeros((count, BANDS))
    for b in range(BANDS):
        sel = which == b
        out[:, b] = power[:, sel].sum(axis=1) if sel.any() else 0.0
    return 10.0 * np.log10(out + 1e-20)


def difference(a: np.ndarray, b: np.ndarray, sr: float) -> Dict[str, Any]:
    """How far apart two renders sound: level (LUFS), change (dB: mean band-level difference over
    time once the level is set aside), and each one's reverberation (ms or None)."""
    import audio_core as ac
    import audio_treat as at
    n = max(len(a), len(b))
    pad = lambda y: np.pad(y, ((0, n - len(y)), (0, 0))) if len(y) < n else y   # noqa: E731
    A, B = _bands(pad(a), sr), _bands(pad(b), sr)
    top = max(A.max(), B.max())
    floor = top - FLOOR_DB
    A, B = np.maximum(A, floor), np.maximum(B, floor)
    level = at.loudness(a, sr) - at.loudness(b, sr)
    level = 0.0 if not np.isfinite(level) else float(level)
    weight = (np.maximum(A, B) - floor) ** 2   # the loud moments and bands count most, as they are heard
    change = float((np.abs(A - B - level) * weight).sum() / weight.sum()) if weight.sum() > 0 else 0.0
    return {"level_db": level, "change_db": change, "width_db": _width_db(pad(a)) - _width_db(pad(b)),
            "tail": (ac.reverberation_ms(a, sr), ac.reverberation_ms(b, sr))}


def _width_db(y: np.ndarray) -> float:
    """The side against the middle, in dB (-60: one channel, or both the same)."""
    if y.ndim != 2 or y.shape[1] < 2:
        return -60.0
    mid = float(np.mean(((y[:, 0] + y[:, 1]) / 2.0) ** 2))
    side = float(np.mean(((y[:, 0] - y[:, 1]) / 2.0) ** 2))
    return float(np.clip(10.0 * np.log10((side + 1e-12) / (mid + 1e-12)), -60.0, 20.0))


def _where(site: Dict[str, Any]) -> str:
    name = site["name"]
    if name == "use" and site.get("args", {}).get("plugin"):   # a plugin by its own name
        name = f"ap.use({site['args']['plugin']})"
    return f"{name} (line {site['line']})" if site.get("line") else name


def verdict(site: Dict[str, Any], d: Dict[str, Any]) -> str:
    change, level = d["change_db"], d["level_db"]
    with_, without = d["tail"]
    tail = ""
    if with_ and (not without or abs(with_ - without) > 0.3 * max(with_, without or 0)):
        tail = f", tail {with_ / 1000:.1f} s with it, {(without or 0) / 1000:.1f} s without"
    loud = f", {level:+.1f} dB louder with it" if abs(level) >= 2.0 else ""
    wide = f", {d['width_db']:+.0f} dB wider with it" if abs(d.get("width_db", 0.0)) >= WIDTH_DB else ""
    if change < NOTHING_DB and abs(level) < 2.0 and not tail and not wide:
        return (f"{_where(site)}: almost nothing ({change:.1f} dB): cut it, or set it so it is heard "
                f"(it costs time and adds nothing)")
    word = "clear" if change >= CLEAR_DB else "slight"
    return f"{_where(site)}: {word} ({change:.1f} dB{loud}{tail}{wide})"


def chain_notes(sites: List[Dict[str, Any]]) -> List[str]:
    """The rules of a chain, from the order in which the effects ran."""
    notes: List[str] = []
    calls = [s for s in sites if not s.get("stage")]
    seen_space: Optional[Dict[str, Any]] = None
    after: Dict[tuple, Dict[str, Any]] = {}   # what came out of an ae.finish, or of an effect on that: -> the finish
    last_of: Dict[Tuple[str, Any], Dict[str, Any]] = {}
    jobs: List[str] = []
    for s in calls:
        name, args = s["name"], s["args"]
        job = None
        if name == "use" and args.get("plugin"):   # a plugin: by its job
            from bach_mcp.audio_processing import plugin_profiles, plugins as scanned
            prof = plugin_profiles.profile(str(args["plugin"])) or {}
            guess = scanned.guess_job(str(args["plugin"]), "", "", [])
            job = prof.get("job") or scanned.JOB_OF_SCAN.get(guess, guess)
        elif s.get("module") == "audio_plugins":   # a job verb (ap.saturate, ap.space ...)
            job = name
        if job:
            name = {"compress": "compress", "limit": "compress", "saturate": "distort", "space": "room",
                    "echo": "delay", "crush": "crush", "eq": "filter"}.get(job, name)
        jobs.append(name)
        finished = after.get(s.get("in")) if s.get("in") is not None else None
        if finished is not None and name != "finish":
            notes.append(f"{_where(s)} gets what ae.{_where(finished)} made: finish is the last step of a "
                         "sound; put this before it")
        if s.get("out") is not None:
            if name == "finish":
                after[s["out"]] = s
            elif finished is not None:
                after[s["out"]] = finished
        if name in DYNAMICS and seen_space is not None:
            notes.append(f"{_where(s)} runs after {_where(seen_space)}: if it is the same sound, the {name} "
                         "pumps or grinds the tail. Dynamics and drive come before the space (ae.finish orders them)")
        if name in ("reverb", "room") and isinstance(args.get("wet"), (int, float)) and args["wet"] > WET_HIGH:
            notes.append(f"{_where(s)} wet {args['wet']:g}: the room drowns the sound. Up to {WET_HIGH:g}; a layer "
                         "that is only room goes under the dry one, quieter")
        kind = (args.get("kind") or ("eq" if job == "eq" else None)) if name == "filter" else None
        group = (name, kind) if name in ("filter", "reverb", "room") else None
        if group and group in last_of:
            what = f"a second {kind} filter" if kind else f"a second {name}"
            notes.append(f"{_where(s)}: {what} after {_where(last_of[group])}: if it is the same sound, one is "
                         "enough (set the first one); stacked, they dull or wash it out")
        if group:
            last_of[group] = s
        if name in SPACE:
            seen_space = s
    if "finish" not in jobs and any(j in DYNAMICS + ("reverb", "room") for j in jobs):
        notes.append("no ae.finish: the end of the chain was written by hand; ae.finish does it in the right "
                     "order, measured on the sound")
    return notes[:6]


def audit(path: str, sites: List[Dict[str, Any]], render: Callable[[str], Tuple[np.ndarray, float]],
          y: np.ndarray, sr: float, deadline: float, per_render: float) -> str:
    """The effects line: each site (at most MOST_SITES) switched off once, while time allows."""
    if not sites:
        return ""
    said, left = [], []
    for site in [s for s in sites if s["name"] not in UNAUDITED]:
        if len(said) >= MOST_SITES or time.perf_counter() + per_render > deadline:
            left.append(_where(site))
            continue
        began = time.perf_counter()
        try:
            off, off_sr = render(site["key"])
        except Exception as exc:  # noqa: BLE001
            said.append(f"{_where(site)}: not measured (without it the code fails: {type(exc).__name__})")
            continue
        per_render = max(per_render, time.perf_counter() - began)
        if off_sr != sr:
            said.append(f"{_where(site)}: not measured (another rate without it)")
            continue
        said.append(verdict(site, difference(y, off, sr)))
    notes = chain_notes(sites)
    text = "Effects (each switched off once, the rest as it is): " + " · ".join(said)
    if left:
        text += f" · not measured, for time: {', '.join(left)}"
    if notes:
        text += "\nChain: " + " · ".join(notes)
    return text
