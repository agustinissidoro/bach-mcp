"""
plugins.py
----------
The user's own plugins (AU and VST3), found, tested and described for the model, automatically.

    scan(playground)            every plugin installed on this computer probed once (again only when
                                its file changes), each in a subprocess of its own with a time limit:
                                a plugin that crashes or hangs is marked, never takes anything down
    ensure_scan(playground)     the same in a background thread, at most one at a time
    startup(playground, mode)   at the server's start: "once" (only when there is no catalogue: once per
                                installation), "start" (look again each start), "off"
    <playground>/plugins/<name>.json   one file per plugin {"name", "use": true|false, "job", "description",
                                "params", "presets"}: what the model reads (edit it: the prompt and ap
                                follow); "use": false turns it off. Written after each
                                scan (new plugins on); false: never used, the library does its job
    prompt_block(text, playground)   what the model is told: for each job the plugin to prefer, in
                                full (its main parameters and what moving them does, measured), and
                                the plugins the prompt's words call for

A probe (python -m bach_mcp.audio_processing.plugins probe <path> <out.json>):
  - loads it, notes its kind (instruments and plugins that do nothing to sound are not offered);
  - its parameters (name, range or valid values, default);
  - tests on a test sound: the output is finite and not silent, it changes the sound, it gives the
    same sound twice (same instance, and loaded afresh), how fast it runs, how long its tail is;
  - its job (eq, compress, limit, saturate, reverb, delay, modulation, pitch, filter, stereo, lofi,
    gate, spatial, other): from its name, maker, category and parameter names;
  - the channel counts it takes whole (CHANNEL_COUNTS, each in its own process: a crash is a no), as
    "channels": [1, 2, 6, 8 ...]; on more channels than it takes, a worker runs it a pair at a time;
  - its main parameters (at most MAIN_PARAMS, the musical ones), each rendered at both ends and
    measured against the defaults: what is heard when it moves (level, brightness, tail, width,
    density). Choices named style, mode, character, type or algorithm: each value measured alike.

Only plugins that pass every test and give the same sound twice are offered (the same values must
give the same sound back). The catalogue is <playground>/plugins/.scan.json; curated profiles
(plugin_profiles.py) add a guide written by hand for known plugins and rank them first.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

SR = 48000
PROBE_SECONDS = 120.0          # a plugin's probe (load, tests, measures) never takes longer
MAIN_PARAMS = 10
CHOICES_MEASURED = 30          # a style list longer than this: only its first values measured
SILENT_DB = -80.0
MIN_REALTIME = 1.0             # slower than real time: not offered (a recipe renders it many times)
SAME_DB = -60.0                # two renders this close (max difference against the peak): the same sound
CHANGE_DB = 0.5                # a plugin whose defaults change the sound less than this does nothing by default
CATALOGUE = os.path.join("plugins", ".scan.json")   # the scan's own record (hidden): the folder shows only the plugins
VERSION = 2                    # a probe of another version is done again
# the channel counts a plugin is tried with, each in a process of its own (2026-12-08: Pro-Q 4 takes 1 and 2
# and crashes the whole process at 4); a worker runs a plugin on more channels only as many as it took here
CHANNEL_COUNTS = (1, 2, 4, 6, 8, 12, 16)
CHANNEL_SECONDS = 30.0

JOBS = ("eq", "compress", "limit", "saturate", "reverb", "delay", "modulation", "pitch", "filter",
        "stereo", "lofi", "gate", "spatial", "other")
# words of a plugin's name, maker, category or parameters -> its job (the first that matches wins)
JOB_WORDS = [
    ("spatial", r"ambi|binaur|sparta|compass|hodirac|cropac|hades|asaf|controlgris|6dof|beamform|\biem\b|decoder|encoder|rotator"),
    ("limit", r"limit|maximi[sz]er|pro-l|clipper|clip\b"),
    ("compress", r"compress|\bcomp\b|1176|la-?2a|la-?3a|la-2|vari-?mu|opto|\bfet|bus comp|pro-c|dynamics|api.?2500|ssl.*bus|squash|glue|dyn\b|mb\b|multiband|pro-mb|compactor"),
    ("gate", r"gate|transient|de-?ess|pro-ds|pro-g\b|expander"),
    ("stereo", r"imager|stereo\b|width|haas|mid.?side"),
    ("eq", r"\beq\b|equali[sz]|pro-q|pultec|massive.passive|channel.strip|3-band|tilt|meq|hlf"),
    ("reverb", r"reverb|verb\b|\broom\b|hall|plate|chamber|emt|lexicon|supermassive|pro-r|lair|space(?!.?mod)|224|pure.plate|capitol"),
    ("delay", r"delay|echo|timeless|freqecho|galaxy|tape.echo|dual delay"),
    ("modulation", r"chorus|phaser|flang|ensemble|spacemodulator|brigade|doubler|vibrato|tremolo|ring.?mod|frequency.shifter|trance.gate"),
    ("pitch", r"pitch|melodyne|tape.stop|harmoni[sz]|shifter|stretch"),
    ("filter", r"filter|volcano|ladder|comb|formant|resonat|wah|simplon|micro\b|one\b"),
    ("saturate", r"satur|tube|tape|drive|distort|trash|saturn|decapitator|preamp|amp\b|exciter|density|\bshaper|warmth|fetish|oxide|studer|ampex|transformer|phase.distortion"),
    ("lofi", r"bitcrush|lo-?fi|vinyl|crush|resampl|degrad|poortec|oddity"),
]
SKIP_PARAM = re.compile(r"bypass|midi|^internal$|pitch_bend|channel_pressure|xlfo|^lfo|_lfo|xy_|_step_|meter|analy[sz]er|"
                        r"display|show_|^ui|gui|preset|reserved|latency|side_chain|sidechain|solo|audition|"
                        r"num_active|_used$|_enabled$|_speakers$|_placement$|oversampl|dither|noise_shaping|"
                        r"host_|receive|lock|link|^band_([2-9]|\d\d)_|_band_([2-9]|\d\d)_|_sync$|note$|envelope_\d|"
                        r"spectrum|freeze|_pan$|^output_pan|invert|loudness_|true_peak|recording|reset|clear", re.I)
MUSICAL = re.compile(r"mix|wet|dry|drive|threshold|ratio|attack|release|decay|size|time|feedback|freq|gain|"
                     r"\bq\b|_q$|tone|width|predelay|pre_delay|damp|style|mode|character|amount|depth|rate|"
                     r"space|distance|bright|color|colour|knee|range|density|cutoff|resonance|shape|type|"
                     r"algorithm|pitch|semitone|cents|bits|level|input|output|warmth|saturation", re.I)
CHOICE_WORDS = re.compile(r"style|mode|character|type|algorithm|model|shape", re.I)

_scan_lock = threading.Lock()
_scan_thread: Optional[threading.Thread] = None
_progress: Dict[str, Any] = {}


# ── Where plugins are ────────────────────────────────────────────────────── #

def plugin_dirs() -> List[str]:
    home = os.path.expanduser("~")
    if sys.platform == "darwin":
        return ["/Library/Audio/Plug-Ins/Components", os.path.join(home, "Library/Audio/Plug-Ins/Components"),
                "/Library/Audio/Plug-Ins/VST3", os.path.join(home, "Library/Audio/Plug-Ins/VST3")]
    if sys.platform.startswith("win"):
        common = os.environ.get("COMMONPROGRAMFILES", r"C:\Program Files\Common Files")
        return [os.path.join(common, "VST3"), os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Common", "VST3")]
    return [os.path.join(home, ".vst3"), "/usr/lib/vst3", "/usr/local/lib/vst3"]


def plugin_files(dirs: Optional[List[str]] = None) -> List[str]:
    """Every .vst3 and .component under the plugin folders (a VST3 and an AU of the same plugin: the
    VST3 is kept, the AU only when there is no VST3 of that name)."""
    found: Dict[str, str] = {}
    for folder in dirs or plugin_dirs():
        if not os.path.isdir(folder):
            continue
        for root, subdirs, files in os.walk(folder):
            for name in list(subdirs) + files:
                if name.endswith((".vst3", ".component")):
                    path = os.path.join(root, name)
                    stem = os.path.splitext(name)[0].lower()
                    if name.endswith(".vst3") or stem not in found:
                        found[stem] = path
            subdirs[:] = [d for d in subdirs if not d.endswith((".vst3", ".component"))]
    return sorted(found.values(), key=lambda p: os.path.basename(p).lower())


# ── The test sound and its measures ──────────────────────────────────────── #

def test_sound(sr: int = SR) -> Tuple[np.ndarray, int]:
    """1.5 s: hits of noise, a bright tone with harmonics, a chord; then 1.5 s of silence for the
    tail. Stereo, a little different on each side. (samples (frames, 2), where the input ends)."""
    rng = np.random.default_rng(7)
    n, end = int(sr * 3.0), int(sr * 1.5)
    t = np.arange(end) / sr
    y = np.zeros((n, 2))
    for k, start in enumerate(np.arange(0, 0.75, 0.125)):
        i, m = int(start * sr), int(0.12 * sr)
        y[i:i + m, :] += rng.standard_normal((m, 2)) * np.exp(-np.arange(m) / (0.02 * sr))[:, None] * (0.5 if k % 2 else 0.25)
    tone = sum(np.sin(2 * np.pi * 220 * h * t) / h for h in range(1, 12)) * 0.12
    chord = sum(np.sin(2 * np.pi * f * t) for f in (330, 415, 494, 660)) * 0.06
    y[:end, 0] += np.where(t >= 0.75, tone + chord, 0)
    y[:end, 1] += np.where(t >= 0.75, tone * 0.9 + chord * 1.1, 0)
    return y.astype(np.float32), end


def features(y: np.ndarray, sr: int, end: int) -> Dict[str, float]:
    """The measures a move is described by: level, brightness, tail, width, density."""
    y = np.asarray(y, np.float64)
    if y.ndim == 1:
        y = y[:, None]
    mono = y.mean(axis=1)
    body = mono[:end]
    rms = float(np.sqrt(np.mean(body ** 2))) + 1e-12
    peak = float(np.max(np.abs(body))) + 1e-12
    spec = np.abs(np.fft.rfft(body * np.hanning(len(body)))) ** 2
    f = np.fft.rfftfreq(len(body), 1 / sr)
    centroid = float((spec * f).sum() / max(spec.sum(), 1e-20))
    after = mono[end:]
    tail = 0.0
    if after.size:
        env = np.abs(after)
        loud = np.nonzero(env > peak * 10 ** (-60 / 20))[0]
        tail = float(loud[-1] / sr * 1000.0) if loud.size else 0.0
    width = -60.0
    if y.shape[1] >= 2:
        mid = np.mean(((y[:, 0] + y[:, 1]) / 2) ** 2)
        side = np.mean(((y[:, 0] - y[:, 1]) / 2) ** 2)
        width = float(np.clip(10 * np.log10((side + 1e-12) / (mid + 1e-12)), -60, 20))
    return {"level_db": 20 * np.log10(rms), "centroid_hz": centroid, "tail_ms": tail, "width_db": width,
            "crest_db": 20 * np.log10(peak / rms)}


def heard(a: Dict[str, float], b: Dict[str, float]) -> str:
    """What changes from a to b, in words ("" when nothing does)."""
    out = []
    d = b["level_db"] - a["level_db"]
    if abs(d) >= 1.5:
        out.append(f"{abs(d):.0f} dB {'louder' if d > 0 else 'quieter'}")
    if a["centroid_hz"] > 0 and b["centroid_hz"] > 0:
        r = b["centroid_hz"] / a["centroid_hz"]
        if r >= 1.15 or r <= 1 / 1.15:
            out.append(f"{'brighter' if r > 1 else 'darker'} ({a['centroid_hz'] / 1000:.1f} -> {b['centroid_hz'] / 1000:.1f} kHz)")
    t = b["tail_ms"] - a["tail_ms"]
    if abs(t) >= 150:
        out.append(f"tail {a['tail_ms'] / 1000:.1f} -> {b['tail_ms'] / 1000:.1f} s")
    w = b["width_db"] - a["width_db"]
    if abs(w) >= 3:
        out.append("wider" if w > 0 else "narrower")
    c = b["crest_db"] - a["crest_db"]
    if abs(c) >= 1.5:
        out.append(f"{'denser, peaks pressed' if c < 0 else 'more dynamic, peaks freer'} (crest {a['crest_db']:.0f} -> {b['crest_db']:.0f} dB)")
    return ", ".join(out)


# ── One probe (in its own process) ───────────────────────────────────────── #

def _load(path: str, name: Optional[str] = None):
    import pedalboard
    return pedalboard.load_plugin(path, plugin_name=name) if name else pedalboard.load_plugin(path)


def _param_info(p) -> Dict[str, Any]:
    info: Dict[str, Any] = {"default": str(p.string_value) if hasattr(p, "string_value") else None}
    valid = getattr(p, "valid_values", None)
    if valid and len(valid) <= 400:
        info["values"] = [str(v) for v in valid]
    lo, hi = getattr(p, "min_value", None), getattr(p, "max_value", None)
    if isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and np.isfinite(lo) and np.isfinite(hi) and hi > lo:
        info["range"] = [float(lo), float(hi)]
    if getattr(p, "label", None):
        info["unit"] = str(p.label)
    return info


NAME_FIRST = ("spatial", "limit", "gate", "reverb", "delay", "stereo", "lofi")
CATEGORY_JOBS = [   # the plugin's own category (VST3 "Fx|Dynamics", AU types) -> its job, before any guess
    ("spatial", r"spatial|surround|ambison"), ("limit", r"limit"), ("compress", r"dynamics|compressor"),
    ("eq", r"\beq\b|equali"), ("saturate", r"distort|saturat"), ("reverb", r"reverb"), ("delay", r"delay"),
    ("modulation", r"modulation"), ("pitch", r"pitch"), ("filter", r"filter"), ("other", r"analy[sz]er|tools|restoration"),
]


def guess_job(name: str, maker: str, category: str, params: List[str]) -> str:
    """Its job: from its name's words first when they are clear (a limiter is filed as dynamics),
    then its category, then its parameters. Never from the maker (FabFilter is not a filter)."""
    low = name.lower()
    for job, rx in JOB_WORDS:   # words of the name that leave no doubt win over the plugin's own category
        if job in NAME_FIRST and re.search(rx, low):
            return job
    cat = category.lower().replace("fx|", "").replace("fx", "")
    for job, rx in CATEGORY_JOBS:
        if cat and re.search(rx, cat):
            return job
    for job, rx in JOB_WORDS:
        if re.search(rx, low):
            return job
    joined = " ".join(params).lower()
    if "threshold" in joined and "ratio" in joined:
        return "compress"
    if re.search(r"band_\d+_frequency", joined):
        return "eq"
    if "decay" in joined or "room_size" in joined:
        return "reverb"
    if "feedback" in joined and ("delay" in joined or "time" in joined):
        return "delay"
    if "drive" in joined:
        return "saturate"
    return "other"


def main_params(params: Dict[str, Dict[str, Any]]) -> List[str]:
    """The musical parameters, at most MAIN_PARAMS: named as a musician would turn them, a range or
    few values, none of the plumbing (bypass, meters, LFO steps, bands past the first ...)."""
    keep = []
    for k, info in params.items():
        if SKIP_PARAM.search(k):
            continue
        values = info.get("values")
        if not info.get("range") and not (values and 1 < len(values) <= 400):
            continue
        keep.append(k)
    keep.sort(key=lambda k: (0 if MUSICAL.search(k) else 1, 0 if k.startswith("band_1_") else 0, list(params).index(k)))
    return keep[:MAIN_PARAMS]


_raw_for: Dict[tuple, float] = {}   # (plugin, parameter, value) -> the raw value pedalboard found for it


def _set(plugin, key: str, value: Any) -> None:
    """A value in the plugin's own terms: a number into its range, a word among its values (any case),
    a number for a parameter of worded values (\"4.00:1\") the nearest of them. The raw value a value
    came to is kept and set directly the next time: pedalboard finds it by reading the parameter's text
    over its range at every set (2026-12-08: 2 sets took 4.3 s of a 28 s run), the plugin left the same."""
    try:
        known = (id(plugin), key, type(value).__name__, repr(value))
        hash(known)
    except Exception:  # noqa: BLE001
        known = None
    if known is not None and known in _raw_for:
        plugin.parameters[key].raw_value = _raw_for[known]
        return
    _set_found(plugin, key, value)
    if known is not None:
        try:
            _raw_for[known] = float(plugin.parameters[key].raw_value)
        except Exception:  # noqa: BLE001
            pass


def _set_found(plugin, key: str, value: Any) -> None:
    p = plugin.parameters[key]
    valid = getattr(p, "valid_values", None)
    if valid and all(isinstance(v, bool) for v in valid):   # a switch
        setattr(plugin, key, value if isinstance(value, bool) else
                (str(value).lower() in ("true", "1", "on", "yes") if isinstance(value, str) else float(value) >= 0.5))
        return
    if valid and not isinstance(value, bool):
        words = [str(v) for v in valid]
        if isinstance(value, str):
            low = [w.lower() for w in words]
            if value.lower() in low:
                setattr(plugin, key, valid[low.index(value.lower())])
                return
        numbers = [_number(w) for w in words]
        if isinstance(value, (int, float)) and any(n is not None for n in numbers) and not isinstance(valid[0], (int, float, bool)):
            best = min((i for i, n in enumerate(numbers) if n is not None), key=lambda i: abs(numbers[i] - float(value)))
            setattr(plugin, key, valid[best])
            return
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        lo, hi = getattr(p, "min_value", None), getattr(p, "max_value", None)
        if isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and np.isfinite(lo) and np.isfinite(hi):
            value = float(np.clip(value, lo, hi))
    setattr(plugin, key, value)


def _number(word: str) -> Optional[float]:
    m = re.search(r"-?\d+(\.\d+)?", word)
    return float(m.group()) if m else None


def _render(plugin, x: np.ndarray, sr: int) -> np.ndarray:
    return np.asarray(plugin(x.T.copy(), float(sr)), np.float32).T


def _diff_db(a: np.ndarray, b: np.ndarray) -> float:
    """How far apart two renders are (dB of the largest difference against the peak), whole dB, -100 at
    most: below that it is numerical noise, and a stored number must not flicker between scans."""
    n = min(len(a), len(b))
    top = float(np.max(np.abs(a[:n]))) + 1e-12
    return float(max(-100.0, round(20 * np.log10(float(np.max(np.abs(a[:n] - b[:n]))) / top + 1e-12))))


def probe(path: str, name: Optional[str] = None) -> Dict[str, Any]:
    """Everything about one plugin (run in its own process: see the module's docstring)."""
    started = time.perf_counter()
    entry: Dict[str, Any] = {"path": path, "version": VERSION, "mtime": _mtime(path)}
    plugin = _load(path, name)
    entry["name"] = str(getattr(plugin, "name", "") or name or os.path.splitext(os.path.basename(path))[0])
    entry["maker"] = str(getattr(plugin, "manufacturer_name", "") or "")
    entry["category"] = str(getattr(plugin, "category", "") or "")
    if getattr(plugin, "is_instrument", False):
        entry.update(kind="instrument", offered=False, why="an instrument, not an effect")
        return entry
    params = {k: _param_info(v) for k, v in plugin.parameters.items()}
    entry["param_count"] = len(params)
    entry["job"] = guess_job(entry["name"], entry["maker"], entry["category"], list(params))
    x, end = test_sound()
    began = time.perf_counter()
    y = _render(plugin, x, SR)
    entry["realtime"] = round(len(x) / SR / max(time.perf_counter() - began, 1e-6), 1)
    if not np.all(np.isfinite(y)):
        entry.update(offered=False, why="its output is not finite (NaN or infinite)")
        return entry
    if 20 * np.log10(float(np.sqrt(np.mean(y.astype(np.float64) ** 2))) + 1e-12) < SILENT_DB:
        entry.update(offered=False, why="silent on the test sound (a licence, a missing input, a meter)")
        return entry
    entry["changes_db"] = round(_diff_db(x, y[:len(x)]) if y.shape == x.shape else 0.0, 1)
    again = _render(plugin, x, SR)
    fresh = _render(_load(path, name), x, SR)
    entry["same_instance_db"] = round(_diff_db(y, again), 1)
    entry["fresh_db"] = round(_diff_db(y, fresh), 1)
    entry["fresh_load"] = entry["same_instance_db"] > SAME_DB >= entry["fresh_db"]   # the same sound only loaded afresh
    entry["reproducible"] = entry["fresh_db"] <= SAME_DB
    base = features(y, SR, end)
    entry["base"] = {k: round(v, 1) for k, v in base.items()}
    entry["latency"] = int(getattr(plugin, "reported_latency_samples", 0) or 0)
    from bach_mcp.audio_processing import plugin_profiles
    prof = plugin_profiles.profile(entry["name"]) or {}
    main = [k for k in prof.get("params", []) if k in params] or main_params(params)
    entry["params"] = {k: params[k] for k in main}
    moves: Dict[str, Any] = {}

    def switched_on(p):
        """A plugin whose first band is off by default (an EQ is flat until a band is used): that band on."""
        for k in ("band_1_used", "band_1_enabled"):
            if k in p.parameters:
                try:
                    _set(p, k, "Used" if k.endswith("used") else True)
                except Exception:  # noqa: BLE001
                    pass
        return p
    switched_on(plugin)

    def prepared():
        """The plugin as each move starts from: loaded afresh, or reset with its main parameters at their defaults."""
        if entry["fresh_load"]:
            return switched_on(_load(path, name))
        plugin.reset()
        for k2, raw in raw_defaults.items():   # exactly as loaded
            plugin.parameters[k2].raw_value = raw
        return plugin
    raw_defaults = {k: plugin.parameters[k].raw_value for k in main}
    reference = features(_render(prepared(), x, SR), SR, end)
    for key in main:   # every main parameter, always: nothing here depends on time or load
        info = params[key]
        tries: List[Tuple[str, Any]] = []
        if info.get("range"):
            lo, hi = info["range"]
            tries = [("low", lo), ("high", hi)]
        elif info.get("values") and CHOICE_WORDS.search(key):
            tries = [(v, v) for v in info["values"][:CHOICES_MEASURED]]
        elif info.get("values") and all(_number(v) is not None for v in info["values"][:3]):
            tries = [("low", info["values"][0]), ("high", info["values"][-1])]
        said = {}
        for label, value in tries:
            p = prepared()
            try:
                _set(p, key, value)
                z = _render(p, x, SR)
            except Exception as exc:  # noqa: BLE001
                said[label] = f"fails ({type(exc).__name__})"
                continue
            if not np.all(np.isfinite(z)):
                said[label] = "not finite"
                continue
            said[label] = features(z, SR, end)
        if said:
            moves[key] = said
    entry["moves"] = {k: {label: (heard(reference, f) or "about the same") if isinstance(f, dict) else f
                          for label, f in v.items()} for k, v in moves.items()}
    entry["kind"] = "effect"
    if not entry["reproducible"]:
        entry.update(offered=False, why=f"not the same sound twice ({entry['fresh_db']:.0f} dB apart even loaded afresh): "
                                        "the same values must give the same sound")
    elif entry["job"] == "spatial":
        entry.update(offered=False, why="a multichannel / spatial tool")
    elif not any(v != "about the same" and not str(v).startswith(("fails", "not finite"))
                 for m in entry["moves"].values() for v in m.values()):
        entry.update(offered=False, why="does nothing to the sound (a meter or analyser)")
    else:
        entry["offered"] = True
    entry["probe_seconds"] = round(time.perf_counter() - started, 1)
    return entry


def _mtime(path: str) -> float:
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0.0


# ── The scan (many probes, each in a subprocess) ─────────────────────────── #

def catalogue_path(playground: str) -> str:
    return os.path.join(playground, CATALOGUE)


def read_catalogue(playground: str) -> Dict[str, Any]:
    path = catalogue_path(playground)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) and isinstance(data.get("plugins"), dict) else {"plugins": {}}
    except (OSError, ValueError):
        return {"plugins": {}}


def _write_catalogue(playground: str, data: Dict[str, Any]) -> None:
    path = catalogue_path(playground)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.replace(path + ".tmp", path)


def _names_in(path: str) -> List[str]:
    """The plugins inside one file (a bundle may hold several)."""
    out = _run([sys.executable, "-m", "bach_mcp.audio_processing.plugins", "names", path], 60.0)
    return out if isinstance(out, list) and out else [""]


def _run(argv: List[str], timeout: float) -> Any:
    import tempfile
    fd, out = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    try:
        env = dict(os.environ)
        here = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        env["PYTHONPATH"] = here + os.pathsep + env.get("PYTHONPATH", "")
        subprocess.run(argv + [out], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout, env=env)
        with open(out, encoding="utf-8") as f:
            return json.load(f)
    except subprocess.TimeoutExpired:
        return {"error": f"took longer than {timeout:.0f} s"}
    except (OSError, ValueError):
        return {"error": "crashed while loading or processing"}
    finally:
        try:
            os.remove(out)
        except OSError:
            pass


def channels_one(path: str, name: Optional[str], count: int) -> Dict[str, Any]:
    """Whether the plugin takes `count` channels whole: the same count back, finite, none silent."""
    plugin = _load(path, name)
    rng = np.random.default_rng(count)
    x = (0.1 * rng.standard_normal((SR // 4, count))).astype(np.float32)
    plugin.reset()
    y = _render(plugin, x, SR)
    if y.ndim != 2 or y.shape[1] != count:
        return {"ok": False, "why": f"gave {y.shape[1] if y.ndim == 2 else 1} channels"}
    if not np.all(np.isfinite(y)):
        return {"ok": False, "why": "not finite"}
    quiet = np.sqrt((y.astype(np.float64) ** 2).mean(axis=0)) < 1e-6
    if quiet.any():
        return {"ok": False, "why": f"{int(quiet.sum())} channels silent"}
    return {"ok": True}


def channel_counts(path: str, name: str = "") -> List[int]:
    """The CHANNEL_COUNTS the plugin takes whole, each tried in its own process."""
    out = []
    for count in CHANNEL_COUNTS:
        got = _run([sys.executable, "-m", "bach_mcp.audio_processing.plugins", "channels", path, name or "-",
                    str(count)], CHANNEL_SECONDS)
        if isinstance(got, dict) and got.get("ok"):
            out.append(count)
    return out


def scan(playground: str, force: bool = False, dirs: Optional[List[str]] = None,
         progress: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Every plugin probed (a file changed, or not yet probed, or force); the catalogue saved after
    each one, so a scan cut short keeps what it did."""
    data = read_catalogue(playground)
    plugins: Dict[str, Any] = data["plugins"]
    files = plugin_files(dirs)
    todo = [p for p in files if force or not any(e.get("path") == p and e.get("mtime") == _mtime(p)
                                                 and e.get("version") == VERSION for e in plugins.values())]
    # offered plugins probed before channels were tried: only their channels now, not a whole probe again
    counts_todo = [k for k, e in plugins.items() if e.get("offered") and "channels" not in e and e.get("path") in files
                   and e.get("path") not in todo]
    if progress is not None:
        progress.update(total=len(todo) + len(counts_todo), done=0, running=True)
    for key in counts_todo:
        e = plugins[key]
        e["channels"] = channel_counts(e["path"], e.get("name") if "::" in key else "")
        _write_catalogue(playground, data)
        if progress is not None:
            progress["done"] = progress.get("done", 0) + 1
    for path in todo:
        for name in _names_in(path):
            key = f"{path}::{name}" if name else path
            got = _run([sys.executable, "-m", "bach_mcp.audio_processing.plugins", "probe", path, name or "-"], PROBE_SECONDS)
            if not isinstance(got, dict) or "error" in got:
                got = {"path": path, "name": name or os.path.splitext(os.path.basename(path))[0], "version": VERSION,
                       "mtime": _mtime(path), "offered": False,
                       "why": (got or {}).get("error", "no answer") if isinstance(got, dict) else "no answer"}
            if got.get("offered"):
                got["channels"] = channel_counts(path, name)
            plugins[key] = got
            data["scanned"] = time.strftime("%Y-%m-%d %H:%M")
            _write_catalogue(playground, data)
        if progress is not None:
            progress["done"] = progress.get("done", 0) + 1
    gone = [k for k, e in plugins.items() if e.get("path") not in files]
    for k in gone:
        del plugins[k]
    if gone or not (todo or counts_todo):
        _write_catalogue(playground, data)
    if progress is not None:
        progress["running"] = False
    return data


def ensure_scan(playground: str) -> Dict[str, Any]:
    """A scan started in the background unless one runs; what is known so far: {"running", "done", "total"}."""
    global _scan_thread
    if not playground:
        return {}
    with _scan_lock:
        if _scan_thread is None or not _scan_thread.is_alive():
            _progress.clear()
            _scan_thread = threading.Thread(target=_scan_quietly, args=(playground,), daemon=True, name="plugin-scan")
            _scan_thread.start()
    return dict(_progress)


def _scan_quietly(playground: str) -> None:
    try:
        scan(playground, progress=_progress)
        write_config(playground)
    except Exception as exc:  # noqa: BLE001 — a scan never takes the hub down
        _progress.update(running=False, error=f"{type(exc).__name__}: {exc}")


def ensure_catalogue(playground: str) -> Dict[str, Any]:
    """The scan once per installation: started in the background only when there is no catalogue yet, or
    when its offered plugins were never tried on more channels (only that is done then)."""
    if playground and not os.path.isfile(catalogue_path(playground)):
        return ensure_scan(playground)
    if playground and any(e.get("offered") and "channels" not in e
                          for e in read_catalogue(playground)["plugins"].values()):
        return ensure_scan(playground)
    return dict(_progress)


def startup(playground: str, mode: str = "once") -> Dict[str, Any]:
    """At the server's start ([audio] plugin_scan): "once" scans only when no catalogue exists (a new
    installation), "start" looks again at every start (only new or changed plugins are probed), "off"
    never (python py/main.py plugins scan does it by hand). the plugins' files are brought up to date."""
    mode = (os.environ.get("BACHMCP_PLUGIN_SCAN") or mode or "once").lower()   # the variable: tests set "off"
    if not playground or mode == "off":
        return {}
    if mode == "start":
        return ensure_scan(playground)
    got = ensure_catalogue(playground)
    if os.path.isfile(catalogue_path(playground)):
        write_config(playground)
    return got


def scan_progress() -> Dict[str, Any]:
    return dict(_progress)


# ── <playground>/plugins/<name>.json: one file per plugin, the user's ───── #

PACKAGE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
FIELDS = ("name", "use", "job", "description", "params", "presets")
_config_cache: Dict[str, Tuple[Any, Dict[str, Dict[str, Any]]]] = {}


def config_path(playground: str) -> str:
    """The folder of the plugins' files (the scan's hidden .scan.json is there too)."""
    return os.path.join(playground, os.path.dirname(CATALOGUE))


def plugin_file(playground: str, name: str) -> str:
    """<playground>/plugins/<its name>.json (characters a file name cannot hold made "-")."""
    safe = re.sub(r'[\\/:*?"<>|]', "-", name).strip(" .") or "plugin"
    return os.path.join(config_path(playground), safe + ".json")


def _plugin_files(playground: str) -> List[str]:
    folder = config_path(playground)
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    skip = os.path.basename(CATALOGUE)
    return sorted(os.path.join(folder, n) for n in names if n.endswith(".json") and n != skip and not n.startswith("."))


def _config_key(playground: str) -> Tuple:
    out = []
    for path in _plugin_files(playground):
        try:
            out.append((path, os.path.getmtime(path)))
        except OSError:
            pass
    return tuple(out)


def read_config(playground: str) -> Dict[str, Dict[str, Any]]:
    """{plugin name: {"use", "job", "description", "params", "presets"}}, one file each in
    <playground>/plugins ({} when there are none). The name is the file's "name", else its file name."""
    key = _config_key(playground)
    cached = _config_cache.get(playground)
    if cached is None or cached[0] != key:
        out: Dict[str, Dict[str, Any]] = {}
        for path, _ in key:
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
            except (OSError, ValueError):
                continue
            if isinstance(data, bool):
                data = {"use": data}
            if isinstance(data, dict):
                out[str(data.get("name") or os.path.splitext(os.path.basename(path))[0])] = data
        cached = (key, out)
        _config_cache[playground] = cached
    return {k: dict(v) for k, v in cached[1].items()}


def enabled_in_config(name: str, playground: str) -> Optional[bool]:
    """Its "use" in its file; None: no file (a plugin found since: on)."""
    entry = read_config(playground).get(name)
    return None if entry is None else bool(entry.get("use", True))


def profile_for(name: str, playground: str, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """What the model is told about a plugin and what its short names mean: its file's job,
    description, params and presets (the user may edit them: the prompt and ap follow), over the
    profile written in plugin_profiles.py (its fixed values, amount, rank stay from there)."""
    from bach_mcp.audio_processing import plugin_profiles
    out = dict(plugin_profiles.profile(name) or {})
    j = (config if config is not None else read_config(playground)).get(name) or {}
    if isinstance(j.get("job"), str) and j["job"]:
        out["job"] = j["job"]
    if isinstance(j.get("description"), str):
        out["what"] = j["description"]
    if isinstance(j.get("params"), dict):   # {what the model writes: what it reads}; the plugin's own name
        written = out.get("params") or {}     # from plugin_profiles.py, else the key is the plugin's own name
        out["params"] = {str(k).lower(): ((written.get(str(k).lower()) or (str(k),))[0],
                                          str(v.get("about", "")) if isinstance(v, dict) else str(v))
                         for k, v in j["params"].items()}
    if isinstance(j.get("presets"), dict):
        out["presets"] = {str(k): v for k, v in j["presets"].items() if isinstance(v, dict)}
    return out


def _config_entry(e: Dict[str, Any], prof: Dict[str, Any]) -> Dict[str, Any]:
    """A new plugin's file: from its profile, else from the scan (its first few parameters)."""
    if prof.get("params"):
        params = {k: about for k, (real, about) in prof["params"].items()}
    else:   # no profile: its first few parameters, by their own names
        params = {key: _range_text(info) for key, info in list((e.get("params") or {}).items())[:SHOWN_PARAMS]}
    out = {"use": True, "job": prof.get("job") or e.get("job", "other"), "description": prof.get("what", ""),
           "params": params}
    if prof.get("presets"):
        out["presets"] = prof["presets"]
    return out


def _range_text(info: Dict[str, Any]) -> str:
    if "range" in info:
        what = f'{info["range"][0]:g}..{info["range"][1]:g}' + (f' {info["unit"]}' if info.get("unit") else "")
    elif info.get("values"):
        vals = info["values"]
        what = " | ".join(vals[:8]) + (f" ... ({len(vals)})" if len(vals) > 8 else "")
    else:
        what = ""
    return what + (f" (default {info['default']})" if info.get("default") else "")


def write_config(playground: str) -> Dict[str, Dict[str, Any]]:
    """A file for every plugin that works here (the scan offers it), and only for those:
    <playground>/plugins/<name>.json = {"name", "use": true, "job", "description", "params": {the name
    the model writes: what it reads}, "presets"}, exactly what the model is shown of it ("use" is the
    switch). What is in a file is never overwritten (the user's edits are what the model reads); a new
    plugin, or a field missing, is filled from its profile or the scan. The file of a plugin that no
    longer works (gone, its licence lapsed, failing the scan) is removed."""
    from bach_mcp.audio_processing import plugin_profiles
    have = read_config(playground)
    out = {k: dict(v) for k, v in have.items()}
    os.makedirs(config_path(playground), exist_ok=True)
    for e in _offered_all(playground):
        made = dict(name=e["name"], **_config_entry(e, dict(plugin_profiles.profile(e["name"]) or {})))
        entry = dict(out.get(e["name"]) or {})
        for k, v in made.items():
            entry.setdefault(k, v)
        entry = {k: entry[k] for k in FIELDS if k in entry} | {k: v for k, v in entry.items() if k not in FIELDS}
        out[e["name"]] = entry
        if entry != have.get(e["name"]):
            path = plugin_file(playground, e["name"])
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(entry, f, indent=2, ensure_ascii=False)
                f.write("\n")
            os.replace(path + ".tmp", path)
    if not read_catalogue(playground)["plugins"]:   # no scan to judge by (missing, unreadable): remove nothing
        return out
    working = {plugin_file(playground, e["name"]) for e in _offered_all(playground)}
    for path in _plugin_files(playground):
        if path not in working:
            os.remove(path)
            out = {k: v for k, v in out.items() if plugin_file(playground, k) != path}
    return out


# ── What the model is told ───────────────────────────────────────────────── #

JOB_OF_SCAN = {"reverb": "space", "delay": "echo", "modulation": "modulate"}   # the scan's words -> the verbs'
_offered_cache: Dict[str, Tuple[Any, List[Dict[str, Any]]]] = {}


def _offered_all(playground: str) -> List[Dict[str, Any]]:
    """Every plugin the scan offers (the plugins' files not applied), one per name, best first within each job:
    a profile first (by its rank), then the ones that change more. Nothing timed: the same catalogue,
    the same choice."""
    from bach_mcp.audio_processing import plugin_profiles
    path = catalogue_path(playground)
    try:
        key = (os.path.getmtime(path), _config_key(playground))
    except OSError:
        return []
    config = read_config(playground)
    cached = _offered_cache.get(path)
    if cached and cached[0] == key:
        return cached[1]
    by_name: Dict[str, Dict[str, Any]] = {}
    for k, e in sorted(read_catalogue(playground)["plugins"].items()):
        if not e.get("offered") or float(e.get("realtime", 99)) < MIN_REALTIME:
            continue
        job = guess_job(e.get("name", ""), e.get("maker", ""), e.get("category", ""), list(e.get("params") or {}))
        e = dict(e, key=k, job=JOB_OF_SCAN.get(job, job),
                 changes=len([v for m in (e.get("moves") or {}).values() for v in m.values() if v != "about the same"]))
        prof = profile_for(e["name"], playground, config)
        if prof:
            e["job"] = prof.get("job") or e["job"]
            e["profile"] = prof
        e["profiled"] = bool((prof or {}).get("what"))   # described (by hand, or by the user in its file)
        old = by_name.get(e["name"])   # an AU and a VST3 of one plugin: the VST3, the one not loaded afresh
        if old is None or (old.get("fresh_load"), not old["path"].endswith(".vst3")) > (e.get("fresh_load"), not e["path"].endswith(".vst3")):
            by_name[e["name"]] = e
    order = list(JOBS_SHOWN)
    out = sorted(by_name.values(), key=lambda e: (order.index(e["job"]) if e["job"] in order else len(order),
                                                  -(e.get("profile") or {}).get("rank", 1 if e["profiled"] else 0),
                                                  -float(e.get("changes", 0) or 0),
                                                  e.get("name", "").lower()))
    _offered_cache[path] = (key, out)
    return out


JOBS_SHOWN = ("saturate", "compress", "eq", "limit", "space", "echo", "modulate", "filter", "crush", "lofi",
              "gate", "deess", "transient", "stereo", "pitch", "other")


def offered(playground: str) -> List[Dict[str, Any]]:
    """The plugins the model may use: offered by the scan and not switched off in its file."""
    config = read_config(playground)
    return [e for e in _offered_all(playground) if (config.get(e["name"]) or {}).get("use", True)]


def preferred(playground: str) -> Dict[str, Dict[str, Any]]:
    """For each job, the plugin to use."""
    out: Dict[str, Dict[str, Any]] = {}
    for e in offered(playground):
        if e.get("job") not in out and e.get("job") not in ("other", "spatial"):
            out[e["job"]] = e
    return out


SHOWN_PARAMS = 4   # a plugin without a profile: this many of its parameters


def describe(e: Dict[str, Any], full: bool = True) -> str:
    """One plugin for the model: what it is for, its few parameters (short names), its presets."""
    name = e["name"]
    prof = e.get("profile") or {}
    head = f'- **{name}** ({e.get("job")})' + (f': {prof["what"]}' if prof.get("what") else "")
    if not full:
        return head
    rows = [head]
    if prof.get("params"):
        for short, (real, what) in prof["params"].items():
            rows.append(f"    {short}: {what}")
        if prof.get("presets"):
            rows.append("    presets: " + "; ".join(f"{k} {json.dumps(v)}" for k, v in prof["presets"].items()))
        return "\n".join(rows)
    params = e.get("params") or {}
    for key in list(params)[:SHOWN_PARAMS]:
        info = params[key]
        if "range" in info:
            what = f'{info["range"][0]:g}..{info["range"][1]:g}' + (f' {info["unit"]}' if info.get("unit") else "")
        elif info.get("values"):
            vals = info["values"]
            what = " | ".join(vals[:8]) + (f" ... ({len(vals)})" if len(vals) > 8 else "")
        else:
            what = ""
        rows.append(f"    {key}: {what}" + (f" (default {info['default']})" if info.get("default") else ""))
    return "\n".join(rows)


def _words(text: str) -> set:
    return set(re.findall(r"[a-z][a-z0-9\-]+", text.lower()))


def prompt_block(text: str, playground: str) -> str:
    """The plugins part of a prompt (allow_vst 1): the job verbs with which plugin does each here,
    the profiled plugins in full, the others the prompt names, the rest by name. Before any scan:
    that they are being scanned (the library does the work meanwhile)."""
    from bach_mcp.audio_processing.plugin_profiles import CHARACTERS
    progress = ensure_catalogue(playground)
    every = offered(playground)
    if not every:
        state = (f" ({progress.get('done', 0)} of {progress.get('total', '?')} probed so far)" if progress.get("running") else "")
        return ("[Your plugins, allow_vst 1] Your plugins are being scanned" + state + "; none usable yet. The ap "
                "verbs work anyway (the library does each job) and switch to the plugins once they are scanned.")
    best = preferred(playground)
    rows = ["[Your plugins, allow_vst 1: the user's own plugins, tested on this computer, PREFERRED for their jobs. "
            "Use the ap verbs; each picks the plugin for its character (or the library when none fits):"]
    for job, chars in CHARACTERS.items():
        by = {c: _who(every, job, c) for c in chars}
        rows.append(f"  ap.{job}: " + ", ".join(f"{c} ({by[c]})" for c in chars))
    for job in ("eq", "limit", "crush"):
        rows.append(f"  ap.{job}: {best[job]['name'] if job in best else 'library'}")
    rows.append("You change nothing in the code: s.saturate(\"tape\") runs the plugin listed for saturate's tape; "
                "'library' there means the library does it. ae.finish uses the preferred EQ and compressor itself; the "
                "limiter ends every result after your code. A moving amount (a curve) is always the library's: plugins "
                "cannot move, so decide per verb: a fixed character -> the plugin; a sweep, a growing drive, a room that "
                "comes and goes -> a curve, the library. Every other call (grains, morph, resonator ...) is always the "
                "library's. s.use(name, preset=..., <short name>=...) for one plugin's own sound, and for the jobs no verb "
                "has (filter, lofi, transient, stereo, pitch, gate, deess); a preset and one or two values beat many "
                "values. The answer's Effects: line says which plugin or the library did each one:]")
    words = _words(text)
    asked = [e for e in every if _asked(e, words)][:MOST_IN_FULL]   # in full: what the prompt calls for
    rows += [describe(e) for e in asked]
    profiled = [e for e in every if e.get("profiled") and e not in asked]
    if profiled:
        rows.append("Also here (ap.params(name) gives one in full):")
        rows += [describe(e, full=False) for e in profiled]
    rest = [e for e in every if not e.get("profiled") and e not in asked]
    if rest:
        rows.append("And, without a profile: " + "; ".join(f'{e["name"]} ({e.get("job")})' for e in rest))
    return "\n".join(rows)


MOST_IN_FULL = 6
NAME_NOISE = {"khs", "uadx", "pro", "neutron", "ozone", "filter", "reverb", "the", "a"}
JOB_HINTS = {
    "eq": ("eq", "equalise", "equalize", "bright", "dark", "mud", "muddy", "boost", "cut", "tone"),
    "compress": ("compress", "compression", "compressed", "glue", "punch", "punchy", "squash", "pressure", "dense", "dynamics"),
    "limit": ("limit", "loud", "louder", "loudness", "master"),
    "saturate": ("saturate", "saturation", "saturated", "distort", "distortion", "distorted", "drive", "driven", "warm",
                 "tape", "tube", "grit", "gritty", "crunch", "fuzz", "broken", "dirty"),
    "space": ("reverb", "room", "hall", "space", "plate", "ambience", "wash", "cathedral", "cloud", "huge", "distant"),
    "echo": ("delay", "echo", "echoes", "repeat", "repeats", "dub", "slapback"),
    "modulate": ("chorus", "phaser", "flanger", "modulation", "modulated", "wobble", "ensemble", "doubler", "ring", "swirl"),
    "filter": ("filter", "filtered", "sweep", "resonant", "lowpass", "highpass", "formant", "wah", "scream"),
    "crush": ("bitcrush", "crush", "crushed", "digital", "aliasing"),
    "lofi": ("lofi", "lo-fi", "vinyl", "degrade", "degraded", "worn", "old", "cassette"),
    "gate": ("gate", "gated", "noise"),
    "deess": ("sibilance", "hiss", "harsh", "de-ess"),
    "transient": ("transient", "attack", "snappy", "sustain"),
    "stereo": ("wide", "wider", "width", "stereo", "narrow"),
    "pitch": ("pitch", "transpose", "octave", "detune"),
}


def _asked(e: Dict[str, Any], words: set) -> bool:
    """The prompt calls for this plugin: by its name, or by its job's words when it has a profile."""
    if (_words(e["name"]) - NAME_NOISE) & words:
        return True
    return bool(e.get("profiled")) and bool(set(JOB_HINTS.get(e.get("job", ""), ())) & words)


def _who(every: List[Dict[str, Any]], job: str, character: str) -> str:
    if job == "space" and character == "room":
        return "library"
    for e in every:
        if e.get("job") == job and character in ((e.get("profile") or {}).get("presets") or {}):
            return e["name"]
    return "library"


# ── Command line: python -m bach_mcp.audio_processing.plugins ... ─────────── #

def main(argv: List[str]) -> int:
    if len(argv) >= 3 and argv[0] == "names":
        path, out = argv[1], argv[2]
        try:
            import pedalboard
            cls = pedalboard.AudioUnitPlugin if path.endswith(".component") else pedalboard.VST3Plugin
            names = list(cls.get_plugin_names_for_file(path))
        except Exception:  # noqa: BLE001
            names = []
        with open(out, "w", encoding="utf-8") as f:
            json.dump(names, f)
        return 0
    if len(argv) >= 4 and argv[0] == "probe":
        path, name, out = argv[1], argv[2], argv[3]
        try:
            got = probe(path, None if name == "-" else name)
        except Exception as exc:  # noqa: BLE001
            got = {"path": path, "name": name, "version": VERSION, "mtime": _mtime(path), "offered": False,
                   "why": f"fails to load or run ({type(exc).__name__}: {str(exc)[:200]})"}
        with open(out, "w", encoding="utf-8") as f:
            json.dump(got, f)
        return 0
    if len(argv) >= 5 and argv[0] == "channels":
        path, name, count, out = argv[1], argv[2], int(argv[3]), argv[4]
        try:
            got = channels_one(path, None if name == "-" else name, count)
        except Exception as exc:  # noqa: BLE001
            got = {"ok": False, "why": f"{type(exc).__name__}: {str(exc)[:160]}"}
        with open(out, "w", encoding="utf-8") as f:
            json.dump(got, f)
        return 0
    if argv and argv[0] == "scan":
        playground = argv[1] if len(argv) > 1 else os.environ.get("BACHMCP_PLAYGROUND", "")
        progress: Dict[str, Any] = {}
        data = scan(playground, force="--force" in argv, progress=progress)
        config = write_config(playground)
        good = _offered_all(playground)
        print(f"{len(data['plugins'])} plugins, {len(good)} offered -> {catalogue_path(playground)}")
        print(f"{sum(1 for e in good if (config.get(e['name']) or {}).get('use', True))} on, one file each in {config_path(playground)}")
        return 0
    if argv and argv[0] == "list":
        playground = argv[1] if len(argv) > 1 else os.environ.get("BACHMCP_PLAYGROUND", "")
        config = read_config(playground)
        for e in _offered_all(playground):
            on = (config.get(e["name"]) or {}).get("use", True)
            print(f'{"on " if on else "off"}  {e["job"]:10} {e["name"]}' + ("  [described]" if e.get("profiled") else ""))
        return 0
    print("usage: plugins scan <playground> [--force] | list <playground> | probe <path> <name|-> <out.json> | "
          "names <path> <out.json> | channels <path> <name|-> <count> <out.json>")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
