"""audio_plugins: the user's own plugins (`import audio_plugins as ap`), with the library as their
replacement. Every call works on every computer: when a plugin cannot be used (allow_vst 0, switched
off in its file in <playground>/plugins, not installed, not passing the scan's tests) the library does the
same job (audio_treat, the engines), and ap.report() says which ran.

THE JOB VERBS: say what you want as a sound designer would, the plugin is chosen for you.

    ap.saturate(x, sr, "tape", amount=0.4, mix=1.0)       warm | tape | crunch | broken | fold | rectify
    ap.compress(x, sr, "glue", amount=0.4)                glue | punch | squash | gentle | smooth
    ap.eq(x, sr, [{"shape": "Low Cut", "frequency": 80}, {"shape": "Bell", "frequency": 400, "gain": -3}])
    ap.limit(x, sr, ceiling_db=-1.0, gain_db=0.0)
    ap.space(x, sr, "plate", size=0.5, wet=0.25)          room | hall | plate | cloud | dark | broken
    ap.echo(x, sr, "tape", ms=375, feedback=0.4, wet=0.3) tape | dub | clean
    ap.modulate(x, sr, "chorus", rate_hz=None, depth=0.5, wet=0.5)  chorus | ensemble | flanger | phaser | ring | tremolo
    ap.crush(x, sr, bits=8, rate_hz=None, wet=1.0)

amount, size, depth: 0..1, from barely to a lot (each verb says what it turns). wet: 0..1.
x is samples, or a Sound (ap.saturate(s, sr, "tape") or ap.saturate(s, "tape")): a Sound comes back,
its sources kept.

AMOUNTS THAT MOVE: saturate's amount and mix, space's wet, echo's ms, feedback and wet, modulate's
rate_hz, depth and wet (ring, tremolo), crush's bits, rate_hz and wet, and an eq band's frequency, gain
and q may be curves (ac.curve, ac.lfo, ac.drift, ac.follow, or breakpoints [[0, a], [1, b]]). A plugin's
setting cannot move, so a moving amount is always the library's (ap.report() says so).

ONE PLUGIN BY NAME, when its own sound is the point:

    ap.use(x, sr, "Saturn 2", preset="tape", drive=35)    a preset of its profile, then any short name
    ap.use(x, sr, "Pro-Q 4", bands=[{...}])
    ap.params("Volcano 3")         its parameters (the few that matter first), as text
    ap.available("space")          the plugins usable here (for a job)

A parameter is its short name in the prompt (drive) or the plugin's own (band_1_drive), any case; a
number goes into its range, a word must be one of its values (any case), a number for a parameter
of worded values ("4.00:1") takes the nearest. The result is stereo; with a tail (space, echo) longer
than x by the tail, trimmed where it falls silent.
"""
from __future__ import annotations

import contextlib
import os
from typing import Any, Dict, List, Optional

import numpy as np

import audio_core as ac

ALLOWED = False                # allow_vst of the instance (the worker sets it with each request)
PLAYGROUND = ""                # where plugins/ is: the plugins' files and the scan (the worker sets it)
MAX_TAIL_MS = 8000.0
TAIL_JOBS = ("space", "echo", "modulate")
TAIL_FLOOR_DB = -80.0          # a tail is trimmed where it falls this far under the peak
_loaded: Dict[str, Any] = {}
_notes: List[str] = []
_broken: set = set()           # plugins that did not load in this process: not tried again, the library instead


class PluginError(RuntimeError):
    pass


class LoadError(PluginError):
    """The plugin would not load or run here (moved, its licence gone ...): its job goes to the library."""



def _takes_sounds(fn):
    """The verb on samples (x, sr, ...) or on a Sound (s, sr, ...) or (s, ...): a Sound comes back a
    Sound, its sources kept, the verb in its history."""
    import functools

    @functools.wraps(fn)
    def verb(x, *args, **kwargs):
        if not (hasattr(x, "samples") and hasattr(x, "sr") and hasattr(x, "_made")):
            return fn(x, *args, **kwargs)
        kwargs.pop("sr", None)
        if args and isinstance(args[0], (int, float, np.integer, np.floating)) and not isinstance(args[0], bool):
            args = args[1:]   # its rate given again: the Sound's own is used
        y = fn(x.samples, x.sr, *args, **kwargs)
        said = {k: v for k, v in kwargs.items() if isinstance(v, (int, float, str)) and not isinstance(v, bool)}
        if args and isinstance(args[0], str):
            said = {"as": args[0], **said}
        return x._made(y, f"ap.{fn.__name__}", said, [])
    return verb


def configure(allowed: bool, playground: str = "") -> None:
    global ALLOWED, PLAYGROUND
    ALLOWED = bool(allowed)
    if playground:
        PLAYGROUND = playground
    _notes.clear()


def _playground() -> str:
    if PLAYGROUND:
        return PLAYGROUND
    here = os.path.dirname(os.path.abspath(__file__))
    return os.environ.get("BACHMCP_PLAYGROUND", "") or os.path.abspath(os.path.join(here, "..", "..", "..", "..", "playground"))


def _note(text: str) -> None:
    if text not in _notes:   # kept for report(), not printed
        _notes.append(text)


def report() -> List[str]:
    """What each call used: which plugin, or which library replacement and why."""
    return list(_notes)


# ── Which plugins can be used ────────────────────────────────────────────── #

def _scanned():
    from bach_mcp.audio_processing import plugins
    return plugins


def _usable() -> List[Dict[str, Any]]:
    """The plugins this call may use: allow_vst 1, offered by the scan, not off in its file."""
    if not ALLOWED:
        return []
    try:
        return [e for e in _scanned().offered(_playground()) if e["name"] not in _broken]
    except Exception:  # noqa: BLE001 — no catalogue, a broken file: the library does the work
        return []


def available(job: Optional[str] = None) -> List[str]:
    """The plugins usable here (none when allow_vst is 0), for a job or all."""
    return [e["name"] for e in _usable() if job is None or e.get("job") == job]


def _find(name: str) -> Optional[Dict[str, Any]]:
    low = name.lower().strip()
    usable = _usable()
    for e in usable:
        if e["name"].lower() == low:
            return e
    near = [e for e in usable if low in e["name"].lower() or e["name"].lower() in low]
    return near[0] if len(near) == 1 else None


def _why_not(name: str) -> str:
    if not ALLOWED:
        return "plugins are off for this instance (allow_vst 0)"
    plugins = _scanned()
    try:
        if plugins.enabled_in_config(name, _playground()) is False:
            return f"switched off in {_scanned().plugin_file(_playground(), name)}"
    except Exception:  # noqa: BLE001
        pass
    for e in _scanned().read_catalogue(_playground())["plugins"].values():
        if str(e.get("name", "")).lower() == name.lower().strip() and not e.get("offered"):
            return f"not offered: {e.get('why', 'it did not pass the scan')}"
    return "not installed on this computer"


def _scanned_job(name: str) -> Optional[str]:
    """The job of a plugin the scan knows but does not offer (Pro-R 2: not the same sound twice)."""
    try:
        plugins = _scanned()
        for e in plugins.read_catalogue(_playground())["plugins"].values():
            if str(e.get("name", "")).lower() == name.lower().strip():
                job = plugins.guess_job(e["name"], e.get("maker", ""), e.get("category", ""), list(e.get("params") or {}))
                return plugins.JOB_OF_SCAN.get(job, job)
    except Exception:  # noqa: BLE001
        pass
    return None


def preferred(job: str, character: Optional[str] = None) -> Optional[str]:
    """The plugin to use for a job (and a character of it: a preset of its profile), or None."""
    e = _preferred_entry(job, character)
    return e["name"] if e else None


def _preferred_entry(job: str, character: Optional[str]) -> Optional[Dict[str, Any]]:
    from bach_mcp.audio_processing import plugin_profiles
    best = None
    for e in _usable():   # offered() is already best first within each job
        if e.get("job") != job:
            continue
        prof = e.get("profile") or {}
        if character is None:
            return e
        if character in (prof.get("presets") or {}):
            return e
    return best


# ── One plugin ───────────────────────────────────────────────────────────── #

@contextlib.contextmanager
def _quiet():
    """What native code writes to stdout and stderr (file descriptors 1 and 2) goes nowhere meanwhile;
    the worker's own answers are on stdout, so a plugin's text must never land there."""
    import sys
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except Exception:  # noqa: BLE001
            pass
    kept, null = [], os.open(os.devnull, os.O_WRONLY)
    try:
        for fd in (1, 2):
            kept.append((fd, os.dup(fd)))
            os.dup2(null, fd)
        yield
    finally:
        for fd, old in kept:
            os.dup2(old, fd)
            os.close(old)
        os.close(null)


_exit_quiet = {"on": False}


def _quiet_at_exit() -> None:
    """Once a plugin is loaded: when the process ends, stdout and stderr go nowhere before the plugins
    are unloaded (UAD's print their log then, into Max's console)."""
    if _exit_quiet["on"]:
        return
    _exit_quiet["on"] = True
    import atexit

    def silence():
        import sys
        for stream in (sys.stdout, sys.stderr):
            try:
                stream.flush()
            except Exception:  # noqa: BLE001
                pass
        null = os.open(os.devnull, os.O_WRONLY)
        os.dup2(null, 1)
        os.dup2(null, 2)
    atexit.register(silence)


def _instance(e: Dict[str, Any]):
    """The plugin as loaded, every parameter the last call set back as loaded: ONE instance per plugin and
    worker, for every call of a run, each call setting its own values. Never loaded afresh, even for those
    the scan marks fresh_load (their sound repeats exactly only when loaded afresh): every load of those
    kept ~2 MB that was never given back (measured 2026-12-06: 60 loads of Supermassive +170 MB), and a
    chain per event loads it once per event. His call: one instance, at the cost of an exactly
    repeatable sound for those few."""
    import pedalboard
    key = e.get("key") or f'{e["path"]}::{e["name"]}'
    if key not in _loaded:
        _quiet_at_exit()
        with _quiet():   # some plugins print their own log when loaded or unloaded (UAD's "Timers: ..."): not ours
            try:
                plugin = pedalboard.load_plugin(e["path"], plugin_name=e["name"])
            except Exception:  # noqa: BLE001 — a bundle whose one plugin has no name to give
                plugin = pedalboard.load_plugin(e["path"])
        _loaded[key] = (plugin, {k: p.raw_value for k, p in plugin.parameters.items()}, set())
    plugin, raw, touched = _loaded[key]
    plugin.reset()
    for k in list(touched):   # what the last call set, back as loaded: one call never leaks into the next
        try:               # (only those: restoring all of Saturn's 956 took a second a call)
            plugin.parameters[k].raw_value = raw[k]
        except Exception:  # noqa: BLE001
            pass
    touched.clear()
    return plugin


def _touched(e: Dict[str, Any]) -> set:
    got = _loaded.get(e.get("key") or f'{e["path"]}::{e["name"]}')
    return got[2] if got else set()


def run_width(e: Dict[str, Any], count: int) -> int:
    """How many channels the plugin is run on at once for a sound of `count`: all of them when its scan found
    it takes that many, else a pair (or one at a time for a plugin that takes only 1). A plugin the scan never
    tried on more channels is run by pairs."""
    takes = e.get("channels")
    if count <= 2 or not takes:
        return min(count, 2) if count <= 2 else 2
    if count in takes:
        return count
    return 2 if 2 in takes else 1


def _run(e: Dict[str, Any], x, sr: float, values: Dict[str, Any], tail_ms: Optional[float]) -> np.ndarray:
    from bach_mcp.audio_processing import plugin_profiles
    from bach_mcp.audio_processing.plugins import _set as set_value
    prof = e.get("profile") or {}
    try:
        p = _instance(e)
    except Exception as exc:  # noqa: BLE001
        _broken.add(e["name"])
        raise LoadError(f"{e['name']} did not load ({type(exc).__name__}: {str(exc)[:120]})") from None
    names = {k.lower(): k for k in p.parameters.keys()}
    for k, v in values.items():
        real = names.get(plugin_profiles.real_name(prof, k).lower())
        if real is None:   # a short name renamed in its file: the written profile's still works
            real = names.get(plugin_profiles.real_name(plugin_profiles.profile(e["name"]), k).lower())
        if real is None:
            import difflib
            short = list((prof.get("params") or {}).keys())
            close = difflib.get_close_matches(k.lower(), short + list(names), n=3, cutoff=0.5)
            raise PluginError(f"{e['name']} has no parameter {k!r}" + (f" (did you mean {', '.join(close)}?)" if close else
                              f"; its parameters: {', '.join(short) or ', '.join(list(names)[:20])}"))
        try:
            _touched(e).add(real)
            set_value(p, real, v)
        except Exception as exc:  # noqa: BLE001
            info = (e.get("params") or {}).get(real, {})
            takes = info.get("values") or info.get("range")
            raise PluginError(f"{e['name']}.{k} = {v!r}: {exc}" + (f" (it takes {takes})" if takes else "")) from None
    x = np.ascontiguousarray(ac.as_frames(x), dtype=np.float32)
    count = x.shape[1]
    if tail_ms is None:
        tail_ms = MAX_TAIL_MS if e.get("job") in TAIL_JOBS else float(e.get("base", {}).get("tail_ms", 0.0)) + 50.0
    tail = float(np.clip(tail_ms, 0.0, MAX_TAIL_MS))
    pad = ac.ms(sr, tail) if tail > 0 else 0

    def through(block: np.ndarray) -> np.ndarray:   # channels through the plugin at once, its tail after them
        if hasattr(p, "reset"):
            p.reset()   # each block from silence: no tail of the block before
        padded = np.concatenate([block, np.zeros((pad, block.shape[1]), np.float32)]) if pad else block
        return np.asarray(p(padded.T.copy(), float(sr)), np.float32).reshape(-1, len(padded)).T

    width = run_width(e, count)
    if count <= 2:
        y = through(ac.channels(x, 2))
    elif width == count:   # the plugin takes them all at once (a limiter linked across every speaker)
        y = through(x)
    else:   # a stereo (or mono) plugin on more channels: a group at a time, every channel kept (2026-12-08: 8 came back 2)
        parts = []
        for c in range(0, count, width):
            got = through(ac.channels(x[:, c:c + width], width))
            parts.append(got[:, :min(width, count - c)] if c + width <= count else
                         got.mean(axis=1, keepdims=True).repeat(count - c, axis=1))
        y = np.zeros((max(len(q) for q in parts), count), np.float32)
        for k, q in enumerate(parts):
            y[:len(q), width * k:width * k + q.shape[1]] = q
    if not np.all(np.isfinite(y)):
        raise PluginError(f"{e['name']} gave samples that are not finite with these values")
    if tail > 0 and e.get("job") in TAIL_JOBS:   # a long tail: cut where it falls silent
        y = _trim_tail(y, len(x), sr)
    elif tail > 0:
        y = ac.fade(y, sr, 0.0, min(20.0, tail))
    top = float(np.max(np.abs(y))) if y.size else 0.0
    return (y if top <= 1.0 else y / top * 0.999).astype(np.float32)


def _trim_tail(y: np.ndarray, keep: int, sr: float) -> np.ndarray:
    """Cut where the tail falls TAIL_FLOOR_DB under the peak (never shorter than the sound), a short fade."""
    top = float(np.max(np.abs(y))) if y.size else 0.0
    if top <= 0:
        return y[:keep]
    loud = np.nonzero(np.max(np.abs(y[keep:]), axis=1) > top * 10 ** (TAIL_FLOOR_DB / 20))[0]
    block = ac.ms(sr, 100.0)   # in whole 100 ms: the same call, the same length
    end = keep + (-(-(int(loud[-1]) + 1) // block) * block if loud.size else 0)
    y = y[:min(end, len(y))]
    return ac.fade(y, sr, 0.0, min(50.0, max(1.0, (len(y) - keep) / sr * 1000.0))) if len(y) > keep else y


@_takes_sounds
def use(x, sr: float, plugin: str, preset: Optional[str] = None, tail_ms: Optional[float] = None,
        bands: Optional[List[Dict[str, Any]]] = None, **params) -> np.ndarray:
    """x through one of the user's plugins: its profile's fixed values, then the preset, then params.
    A plugin that cannot be used here: the library does its job (ap.report() says so)."""
    from bach_mcp.audio_processing import plugin_profiles
    e = _find(plugin)
    prof = (e.get("profile") or {}) if e else (_scanned().profile_for(plugin, _playground()) if ALLOWED else
                                                plugin_profiles.profile(plugin) or {})
    if preset is not None and preset not in (prof.get("presets") or {}):
        raise PluginError(f"{plugin}: no preset {preset!r}; its presets: {', '.join(prof.get('presets') or {}) or 'none'}")
    if e is None:
        job = prof.get("job") or _scanned_job(plugin)
        if job is None and ALLOWED and _usable():
            import difflib
            close = difflib.get_close_matches(plugin, available(), n=3, cutoff=0.4)
            raise PluginError(f"no plugin {plugin!r} on this computer" + (f"; did you mean {', '.join(close)}?" if close else
                              "; ap.available() lists them"))
        return _replace(job, x, sr, plugin, preset, params, bands, _why_not(plugin))
    values: Dict[str, Any] = dict(prof.get("fixed") or {})
    values.update((prof.get("presets") or {}).get(preset or "", {}))
    for i, band in enumerate(bands or [], start=1):
        values[f"band_{i}_used"] = "Used"
        values[f"band_{i}_enabled"] = True
        for k, v in band.items():
            values[f"band_{i}_{k}"] = v
    values.update(params)
    try:
        y = _run(e, x, sr, values, tail_ms)
    except LoadError as exc:
        return _replace(prof.get("job") or e.get("job"), x, sr, plugin, preset, params, bands, str(exc))
    _note(f'{e["name"]}' + (f" ({preset})" if preset else ""))
    return y


def params(plugin: str) -> str:
    """A plugin's parameters as text: its profile's few first (what they do), then its own others."""
    from bach_mcp.audio_processing import plugins
    e = _find(plugin)
    if e is None:
        return f"{plugin}: {_why_not(plugin)}"
    rows = [plugins.describe(e)]
    try:
        p = _instance(e)
        rows.append("All its parameters (own names): " + ", ".join(k for k in p.parameters.keys()
                                                                   if not plugins.SKIP_PARAM.search(k)))
    except Exception as exc:  # noqa: BLE001
        rows.append(f"(could not list the others: {type(exc).__name__})")
    return "\n".join(rows)


# ── The job verbs ────────────────────────────────────────────────────────── #

def _amount_values(prof: Dict[str, Any], amount: Optional[float]) -> Dict[str, Any]:
    spec = prof.get("amount")
    if amount is None or not spec or spec[0] == "depth_db":
        return {}
    name, lo, hi = spec
    return {name: lo + (hi - lo) * float(np.clip(amount, 0.0, 1.0))}


def _by_plugin(job: str, character: Optional[str], x, sr, amount: Optional[float], extra: Dict[str, Any]) -> Optional[np.ndarray]:
    """The job by the preferred plugin for this character, or None (the library does it)."""
    from bach_mcp.audio_processing import plugin_profiles
    e = _preferred_entry(job, character)
    if e is None:
        return None
    prof = e.get("profile") or {}
    values = _amount_values(prof, amount)
    short = prof.get("params") or {}
    values.update({k: v for k, v in extra.items() if v is not None and k in short})
    try:
        return use(x, sr, e["name"], preset=character if character in (prof.get("presets") or {}) else None, **values)
    except PluginError as exc:
        _note(f"{job} {character or ''}: {e['name']} failed ({exc}); library used")
        return None


def _check(job: str, character: str) -> None:
    from bach_mcp.audio_processing.plugin_profiles import CHARACTERS
    if character not in CHARACTERS[job]:
        raise PluginError(f"ap.{job}: character {character!r}; one of {', '.join(CHARACTERS[job])}")


def _library(job: str, character: str, why: str) -> None:
    _note(f"{job} {character}: library ({why})")


def _moving(*amounts) -> bool:
    """Any of the amounts is a curve: the job is the library's (a plugin's setting cannot move)."""
    return any(ac.is_curve(a) for a in amounts)


def _unit(amount):
    """An amount 0..1, or its curve (kept as a curve: the library reads it over the sound)."""
    made = ac.as_curve(amount)
    return made if made is not None else float(np.clip(amount, 0.0, 1.0))


MOVING = "a moving amount: plugins cannot move"


@_takes_sounds
def saturate(x, sr: float, character: str = "warm", amount: float = 0.4, mix: float = 1.0) -> np.ndarray:
    """Saturation. amount 0..1: 0.2 colour, 0.4 clearly driven, 0.7+ broken up. Its level is kept.
    amount and mix may be curves (then the library's)."""
    import audio_treat as at
    _check("saturate", character)
    moving = _moving(amount, mix)
    if not moving:
        got = _by_plugin("saturate", character, x, sr, amount, {"mix": None if mix >= 1 else 100.0 * mix})
        if got is not None:
            return at.match_loudness(got, sr, x)
    _library("saturate", character, MOVING if moving else _why_job("saturate"))
    kind = {"warm": "tube", "tape": "soft", "crunch": "hard", "broken": "hard", "fold": "fold", "rectify": "rectify"}[character]
    drive = _unit(amount) * (27.0 if character == "broken" else 21.0) + 3.0
    return at.distort(x, sr, drive_db=drive, kind=kind, tone_hz=9000.0 if character == "tape" else None,
                      mix=_unit(mix))


COMPRESS = {"glue": (2.0, 10.0, 200.0, 1.0), "punch": (4.0, 30.0, 120.0, 1.0), "squash": (10.0, 0.5, 60.0, 0.5),
            "gentle": (1.5, 30.0, 300.0, 1.0), "smooth": (3.0, 15.0, 400.0, 1.0)}   # ratio, attack, release, mix


def _peak_db(x, sr: float) -> float:
    """The level of the sound's loudest moments (50 ms windows), dBFS: thresholds are set from it."""
    y = np.abs(ac.as_frames(x)).max(axis=1) if np.ndim(x) > 1 else np.abs(np.asarray(x, np.float64))
    win = max(1, ac.ms(sr, 50.0))
    n = len(y) // win
    if n < 1:
        return ac.to_db(float(np.sqrt(np.mean(y ** 2))) if y.size else 0.0)
    rms = np.sqrt(np.mean(y[:n * win].reshape(n, win) ** 2, axis=1))
    return ac.to_db(float(np.percentile(rms, 95)))


@_takes_sounds
def compress(x, sr: float, character: str = "glue", amount: float = 0.4) -> np.ndarray:
    """Compression, its threshold FROM THE SOUND: amount 0..1 = 2..18 dB under its loudest moments
    (0.3 a little held, 0.6 clearly pressed, 1 squashed). Its level is kept."""
    import audio_treat as at
    _check("compress", character)
    if _moving(amount):
        raise PluginError("ap.compress: amount is a number (compression set from the sound itself); a level that "
                          "follows another sound: at.duck")
    depth = 2.0 + 16.0 * float(np.clip(amount, 0, 1))
    threshold = _peak_db(x, sr) - depth
    e = _preferred_entry("compress", character)
    if e is not None and "pro-c" in e["name"].lower():
        try:
            return use(x, sr, e["name"], preset=character, threshold=threshold, tail_ms=0)
        except PluginError as exc:
            _note(f"compress {character}: {e['name']} failed ({exc}); library used")
    elif e is not None:
        got = _by_plugin("compress", character, x, sr, amount, {})
        if got is not None:
            return got
    _library("compress", character, _why_job("compress"))
    ratio, attack, release, mix = COMPRESS[character]
    return at.compress(x, sr, threshold_db=threshold, ratio=ratio, attack_ms=attack, release_ms=release, mix=mix)


EQ_SHAPES = {"bell": "peak", "low shelf": "lowshelf", "low cut": "highpass", "high shelf": "highshelf",
             "high cut": "lowpass", "notch": "notch", "band pass": "bandpass", "tilt shelf": "highshelf"}


@_takes_sounds
def eq(x, sr: float, bands: List[Dict[str, Any]]) -> np.ndarray:
    """An equaliser, and every filter: bands=[{"shape": "Bell", "frequency": 300, "gain": -3, "q": 1}, ...];
    shapes Bell, Low Shelf, Low Cut, High Shelf, High Cut, Notch, Band Pass. q 0.7 plain, 2-5 resonant,
    20 ringing. A band's frequency, gain and q may be curves: a sweep, a wah, a resonance that opens
    (then the library's)."""
    import audio_treat as at
    for b in bands:
        if str(b.get("shape", "Bell")).lower() not in EQ_SHAPES or "frequency" not in b:
            raise PluginError(f"ap.eq: each band needs a frequency and a shape of {', '.join(s.title() for s in EQ_SHAPES)}: {b}")
    moving = _moving(*(b.get(k) for b in bands for k in ("frequency", "gain", "q") if b.get(k) is not None))
    e = None if moving else _preferred_entry("eq", None)
    if e is not None and "pro-q" in e["name"].lower():
        try:
            return use(x, sr, e["name"], bands=bands, tail_ms=0)
        except PluginError as exc:
            _note(f"eq: {e['name']} failed ({exc}); library used")
    _library("eq", "", MOVING if moving else _why_job("eq"))
    y = x
    for b in bands:
        kind = EQ_SHAPES[str(b.get("shape", "Bell")).lower()]
        cut = kind in ("highpass", "lowpass")

        def value(key, default):
            v = b.get(key, default)
            return ac.as_curve(v) if ac.is_curve(v) else float(v)
        y = at.filter(y, sr, kind, value("frequency", 1000.0), q=value("q", 0.707 if cut else 1.0),
                      gain_db=value("gain", 0.0), order=4 if cut else 2)
    return y


@_takes_sounds
def limit(x, sr: float, ceiling_db: float = -1.0, gain_db: float = 0.0) -> np.ndarray:
    """A limiter: gain_db into it (louder), no peak over ceiling_db. The last step (ae.finish has one)."""
    import audio_treat as at
    e = _preferred_entry("limit", None)
    if e is not None and "pro-l" in e["name"].lower():
        try:   # Pro-L 2 lowers everything by its output level: given back as gain
            return use(x, sr, e["name"], gain=float(gain_db) + max(0.0, -float(ceiling_db)), ceiling=float(ceiling_db),
                       style="Transparent", tail_ms=0)
        except PluginError as exc:
            _note(f"limit: {e['name']} failed ({exc}); library used")
    _library("limit", "", _why_job("limit"))
    y = (at._f32(x) * 10.0 ** (float(gain_db) / 20.0)).astype(np.float32)
    y = at.compress(y, sr, threshold_db=float(ceiling_db) - 0.5, ratio=30.0, attack_ms=1.0, release_ms=80.0,
                    knee_db=1.0, makeup_db=0.0)
    c = 10.0 ** (float(ceiling_db) / 20.0)
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    return (y if peak <= c else y * c / peak).astype(np.float32)


SPACE = {"room": (0.25, 0.5, 10.0), "hall": (0.9, 0.5, 25.0), "plate": (0.4, 0.2, 15.0), "cloud": (1.0, 0.4, 60.0),
         "dark": (0.8, 0.85, 20.0), "broken": (0.7, 0.6, 30.0)}   # room size, damping, predelay


def _space_all_round(x, sr, character, size, wet, ir):
    """ap.space on more than 2 channels: a room all round (audio_space); the user's plugin for this
    character (allow_vst) and a recorded space (ir) a pair at a time (None: by_pairs does it)."""
    if ir is not None:
        return None
    if character != "room" and not _moving(wet) and _preferred_entry("space", character) is not None:
        return None   # his call 2026-12-08: the user's plugin kept, a pair at a time
    import audio_space as sp
    import audio_treat as at
    _check("space", character)
    _library("space", character, "more than 2 channels: a room all round")
    room_size, damping, predelay = SPACE[character]
    s = float(np.clip(size, 0, 1))
    y = sp.room(x, sr, decay_ms=400.0 + 3600.0 * s, size=room_size, damping=damping, predelay_ms=predelay,
                wet=_unit(wet), n=ac.as_frames(x).shape[1])
    return at.distort(y, sr, drive_db=8.0, kind="soft", mix=0.4) if character == "broken" else y


@_takes_sounds
@ac.all_round(_space_all_round)
@ac.by_pairs
def space(x, sr: float, character: str = "room", size: float = 0.5, wet: float = 0.25, ir=None) -> np.ndarray:
    """A space around x. size 0..1: short to long (the library: 0.4 s .. 4 s). wet 0..1: 0.15-0.3 under
    the sound, 1 the space alone (a layer of its own, quieter); a curve: the space comes and goes. ir: a
    recording of a real space (samples or a Sound, from the database or a reference) instead of a made
    one. room, a moving wet and ir: the library's. More than 2 channels: a room all round, its reflections
    from where the sound is (the library's); the user's plugin for the character, or a recorded space, a
    pair at a time."""
    import audio_treat as at
    _check("space", character)
    s = float(np.clip(size, 0, 1))
    moving = _moving(wet)
    plain = character == "room" or moving or ir is not None
    got = None if plain else _by_plugin("space", character, x, sr, s, {"mix": 100.0 * float(wet)})
    if got is not None:
        return got
    _library("space", character, MOVING if moving else "a recorded space" if ir is not None else
             "a natural room: the library has no colour" if character == "room" else _why_job("space"))
    room_size, damping, predelay = SPACE[character]
    if ir is not None:
        return at.room(x, sr, decay_ms=None if size == 0.5 else 400.0 + 3600.0 * s, predelay_ms=predelay,
                       wet=_unit(wet), ir=getattr(ir, "samples", ir))
    y = at.room(x, sr, decay_ms=400.0 + 3600.0 * s, size=room_size, damping=damping, predelay_ms=predelay, wet=_unit(wet))
    return at.distort(y, sr, drive_db=8.0, kind="soft", mix=0.4) if character == "broken" else y


ECHO_TONE = {"tape": 5000.0, "dub": 2500.0, "clean": None}


@_takes_sounds
@ac.by_pairs
def echo(x, sr: float, character: str = "tape", ms: float = 375.0, feedback: float = 0.4, wet: float = 0.3) -> np.ndarray:
    """Echoes every ms; feedback 0..1 how many (0.3 a few, 0.6 many, 0.9 near endless); wet 0..1. Each
    may be a curve (then the library's): a moving ms bends the pitch in the line (a tape, a flanger)."""
    import audio_treat as at
    _check("echo", character)
    moving = _moving(ms, feedback, wet)
    got = None if moving else _by_plugin("echo", character, x, sr, None, {
        "ms": float(ms), "feedback": float(np.clip(feedback, 0, 1)), "mix": 100.0 * float(wet)})
    if got is not None:
        return got
    _library("echo", character, MOVING if moving else _why_job("echo"))
    number = lambda v: ac.as_curve(v) if ac.is_curve(v) else float(v)
    return at.delay(x, sr, ms=number(ms), feedback=number(feedback), mix=number(wet), tone_hz=ECHO_TONE[character],
                    spread=0.3 if character != "clean" else 0.0)


@_takes_sounds
@ac.by_pairs
def modulate(x, sr: float, character: str = "chorus", rate_hz: Optional[float] = None, depth: float = 0.5,
             wet: float = 0.5) -> np.ndarray:
    """Movement: chorus, ensemble, flanger, phaser, ring (rate_hz = the carrier), tremolo. depth 0..1.
    ring and tremolo: rate_hz, depth and wet may be curves (then the library's); the others take numbers."""
    import audio_treat as at
    _check("modulate", character)
    moving = _moving(rate_hz, depth, wet)
    if moving and character not in ("ring", "tremolo"):
        raise PluginError(f"ap.modulate {character}: its amounts are numbers; moving: \"ring\" or \"tremolo\", or "
                          "echo with ms a curve (5-15 ms, no feedback: a chorus; 1-5 ms with feedback: a flanger)")
    if character != "tremolo" and not moving:
        extra = {"mix": 100.0 * float(wet)}
        if rate_hz is not None:
            extra["freq" if character == "ring" else "rate"] = float(rate_hz)
        got = _by_plugin("modulate", character, x, sr, depth, extra)
        if got is not None:
            return got
    _library("modulate", character, MOVING if moving else _why_job("modulate"))
    number = lambda v, default: default if v is None else ac.as_curve(v) if ac.is_curve(v) else float(v)
    if character == "ring":
        return at.ring(x, sr, carrier=number(rate_hz, 300.0), mix=number(wet, 1.0))
    if character == "tremolo":
        return at.tremolo(x, sr, hz=number(rate_hz, 5.0), depth=_unit(depth))
    d = float(np.clip(depth, 0, 1))
    import pedalboard
    rate = float(rate_hz or {"chorus": 0.6, "ensemble": 0.3, "flanger": 0.2, "phaser": 0.3}[character])
    if character == "phaser":
        fx = pedalboard.Phaser(rate_hz=rate, depth=d, mix=float(wet))
    elif character == "flanger":
        fx = pedalboard.Chorus(rate_hz=rate, depth=d, centre_delay_ms=1.5, feedback=0.6, mix=float(wet))
    else:
        fx = pedalboard.Chorus(rate_hz=rate, depth=d, centre_delay_ms=12.0 if character == "ensemble" else 7.0,
                               feedback=0.0, mix=float(wet))
    return at.fx(ac.channels(ac.as_frames(x), 2), sr, fx)


@_takes_sounds
def crush(x, sr: float, bits: float = 8.0, rate_hz: Optional[float] = None, wet: float = 1.0,
          codec: Optional[str] = None) -> np.ndarray:
    """Bit and rate reduction: digital grit. bits 1..16 (6 clearly crushed), rate_hz the new sample rate.
    Each may be a curve (then the library's): the grit grows, the rate falls. codec "mp3" (a bad
    stream: warbling highs) or "gsm" (a phone line), instead of bits and rate."""
    import audio_treat as at
    if codec is not None:
        import pedalboard
        made = {"mp3": lambda: pedalboard.MP3Compressor(vbr_quality=9.0),
                "gsm": lambda: pedalboard.GSMFullRateCompressor()}
        if codec not in made:
            raise PluginError(f"ap.crush: codec {codec!r}, one of mp3, gsm")
        _note(f"crush {codec}: library")
        y = at.fx(x, sr, made[codec]())
        k = np.clip(ac.values(wet, len(y), sr), 0.0, 1.0)[:, None]
        return (ac.as_frames(np.asarray(x, np.float32))[:len(y)] * (1 - k) + y * k).astype(np.float32)
    moving = _moving(bits, rate_hz, wet)
    e = None if moving else _preferred_entry("crush", None)
    if e is not None:
        extra = {"bits": float(bits), "mix": 100.0 * float(wet)}
        if rate_hz is not None:
            extra["rate"] = float(rate_hz)
        try:
            return use(x, sr, e["name"], **extra)
        except PluginError as exc:
            _note(f"crush: {e['name']} failed ({exc}); library used")
    _library("crush", "", MOVING if moving else _why_job("crush"))
    number = lambda v: v if v is None else ac.as_curve(v) if ac.is_curve(v) else float(v)
    y = at.crush(x, sr, bits=number(bits), rate_hz=number(rate_hz))
    if not ac.is_curve(wet) and float(wet) >= 1:
        return y
    dry = ac.as_frames(np.asarray(x, np.float32))
    k = np.clip(ac.values(wet, len(y), sr), 0.0, 1.0)[:, None]
    return (dry[:len(y)] * (1 - k) + y * k).astype(np.float32)


def _why_job(job: str) -> str:
    if not ALLOWED:
        return "allow_vst 0"
    return f"no plugin for it usable here" + ("" if _usable() else " (none scanned yet)")


def _replace(job: Optional[str], x, sr: float, plugin: str, preset: Optional[str], params: Dict[str, Any],
             bands: Optional[List[Dict[str, Any]]], why: str) -> np.ndarray:
    """ap.use of a plugin that cannot be used: its job by the library, from its preset and the values
    that have a meaning everywhere (mix, ms, feedback ...)."""
    from bach_mcp.audio_processing.plugin_profiles import CHARACTERS
    _note(f"{plugin}: {why}; its job ({job}) done by the replacement below")
    p = {k.lower(): v for k, v in params.items()}

    def num(key, default):
        v = p.get(key)
        return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else default
    wet = num("mix", None)
    wet = None if wet is None else wet / 100.0
    if job == "eq" and bands:
        return eq(x, sr, bands)
    if job == "saturate":
        return saturate(x, sr, preset if preset in CHARACTERS["saturate"] else "warm", 0.4, wet if wet is not None else 1.0)
    if job == "compress":
        return compress(x, sr, preset if preset in CHARACTERS["compress"] else "glue", 0.4)
    if job == "limit":
        return limit(x, sr, num("ceiling", -1.0), num("gain", 0.0))
    if job == "space":
        return space(x, sr, preset if preset in CHARACTERS["space"] else "hall", 0.5, wet if wet is not None else 0.25)
    if job == "echo":
        return echo(x, sr, preset if preset in CHARACTERS["echo"] else "tape", num("ms", 375.0),
                    min(num("feedback", 0.4), 1.0), wet if wet is not None else 0.3)
    if job == "modulate":
        return modulate(x, sr, preset if preset in CHARACTERS["modulate"] else "chorus", num("rate", None), 0.5,
                        wet if wet is not None else 0.5)
    if job == "crush":
        return crush(x, sr, num("bits", 8.0), num("rate", None), wet if wet is not None else 1.0)
    if job == "filter":
        import audio_treat as at
        shape = str(p.get("shape", "Low Pass")).lower().replace(" ", "")
        kind = {"lowpass": "lowpass", "highpass": "highpass", "bandpass": "bandpass", "notch": "notch", "bell": "peak"}.get(shape, "lowpass")
        peak = num("peak", 0.3)
        return at.filter(x, sr, kind, num("freq", 1000.0), q=0.707 + 8.0 * max(0.0, peak))
    if job == "stereo":
        import audio_treat as at
        return at.widen(x, sr, float(np.clip(num("width", 50.0) / 100.0, 0, 1)))
    if job == "transient":
        import audio_treat as at
        return at.transients(x, sr, attack_db=num("attack", 0.0) / 10.0, sustain_db=num("sustain", 0.0) / 10.0)
    if job == "pitch":
        import audio_treat as at
        return at.pitch(x, sr, 100.0 * num("pitch", 0.0))
    if job == "lofi":
        return crush(x, sr, 10.0, 16000.0, 0.6)
    raise PluginError(f"{plugin}: {why}, and the library has no replacement for it here: use audio_treat")


# ── What ae.finish asks of them: a step by a plugin, or None (the library does it) ── #

def finish_step(step: str, y: np.ndarray, sr: float, **amounts) -> Optional[np.ndarray]:
    """One of ae.finish's steps (eq: its tone steps as bands=, in one pass; glue) or ae.level's limit, by
    the preferred plugin of its job, when it is one they know (Pro-Q, Pro-C, Pro-L); None: the library
    does it."""
    job = {"eq": "eq", "clean": "eq", "bright": "eq", "body": "eq", "mud": "eq", "glue": "compress", "limit": "limit"}.get(step)
    name = preferred(job) if job else None
    if not name:
        return None
    got = _finish_by(name, step, y, sr, amounts)
    if got is None or np.ndim(y) != 2 or got.shape[1] == y.shape[1]:
        return got
    return got.mean(axis=1, keepdims=True).astype(np.float32) if y.shape[1] == 1 else got   # finish keeps the channels


def _finish_by(name: str, step: str, y: np.ndarray, sr: float, amounts: Dict[str, Any]) -> Optional[np.ndarray]:
    short = name.lower()
    job = {"clean": "eq", "bright": "eq", "body": "eq", "mud": "eq"}.get(step, step)
    try:
        if step == "eq" and "pro-q" in short:
            return use(y, sr, name, bands=list(amounts["bands"]), tail_ms=0)
        if job == "eq" and "pro-q" in short:
            band = {"clean": {"shape": "Low Cut", "frequency": amounts.get("hz"), "slope": "24 dB/oct"},
                    "bright": {"shape": "High Shelf", "frequency": 5000.0, "gain": amounts.get("db"), "q": 0.7},
                    "body": {"shape": "Low Shelf", "frequency": 180.0, "gain": amounts.get("db"), "q": 0.7},
                    "mud": {"shape": "Bell", "frequency": amounts.get("hz"), "gain": amounts.get("db"), "q": 1.2}}[step]
            return use(y, sr, name, bands=[band], tail_ms=0)
        if step == "glue" and "pro-c" in short:
            return use(y, sr, name, style="Smooth", threshold=amounts["threshold_db"], ratio=amounts["ratio"],
                       attack=10.0, release=150.0, tail_ms=0)
        if step == "limit" and "pro-l" in short:
            ceiling = float(amounts["ceiling_db"])
            return use(y, sr, name, gain=max(0.0, -ceiling), ceiling=ceiling, style="Transparent", tail_ms=0)
    except PluginError as exc:
        _note(f"finish {step}: {name} failed ({exc}); library used")
    return None


__all__ = ["saturate", "compress", "eq", "limit", "space", "echo", "modulate", "crush", "use", "params",
           "available", "preferred", "report"]
