"""audio_ext: the user's extensions, called safely (`import audio_ext as ax`; recipes reach them as a Sound's).

An extension is one Python file in <playground>/extensions (or a folder <name>/ with extension.py in it, for
files it needs beside it), found when the server starts (extensions.py scans the folder; nothing to plug).
Its variables say what it is, its run(x, sr, ...) does it:

    CONTRACT    = 1                       required: the contract it follows (this module's CONTRACT)
    DESCRIPTION = "vowel nuclei, by formant stability"   required: one line, what the model reads
    SLOT        = "measure"               required: "segment" | "measure" | "process"
    REPLACES    = "formants"              optional: a job of the core (JOBS) it always does instead (run does it),
                = {"vowels": "probabilities"}  or {job: function}: each function does a job, run stays the
                                          extension's own offered call (one model, several answers)
    OFFERED     = False                   optional: also a call the model may make (default: True unless REPLACES)
    PARAMS      = {"min_ms": (40, 20, 400, "shortest vowel kept")}   default, low, high, what: clamped here
    MEASURES    = {"clarity": ("", 0, 1)} a "measure" extension's own measures: unit, low, high
    CHANNELS    = "any"                   a "process": "any" (all channels at once), "mono" (each alone),
                                          "pairs" (stereo pairs, audio_core.by_pairs)
    LENGTH      = "same"                  a "process": "same" (as long as what it got) or "free"
    REQUIRES    = ["parselmouth"]         modules it imports: missing, it is not used ("needs ...")
    ISOLATE     = False                   True: run in a process of its own (a real time limit; heavy models)
    TIMEOUT_S   = 60                      a call longer than this is a failure (ISOLATE), or ends the worker
    ENABLED     = True                    False: kept in the folder, not used

    def run(x, sr, min_ms=40): ...        x float32 (frames, channels), sr Hz; the parameters by name

What run gives, by slot (checked here; anything else is a failure):

    segment   a list of {"start_ms", "end_ms" (optional), "label" (optional text), "confidence" (optional 0..1)}
    measure   {name: number or None} (its MEASURES, or the job's names), or None: nothing to measure
    process   samples (frames, channels) at sr: a Sound is made of them

The jobs of the core an extension may take over (REPLACES), each with what it gets and gives:

    formants  measure: the first JOB_INPUT ms of a sound, mono at 16 kHz -> {"f1", "f2", "f0"} in Hz (f0 may be
              None), or None (no vowel: a noise, a hit, a whisper). audio_classes "by": "formants" reads it.
    onsets    segment: a sound -> where its attacks begin (each segment's start_ms); the core's at.onsets_ms
              (engines, mosaic, space, cut) reads it. run may take refractory_ms (the core's argument).
    vowels    measure: as formants (the first JOB_INPUT ms, mono at 16 kHz) -> {"a", "e", "i", "o", "u"}, each
              vowel's probability (made to sum to 1), or None (no vowel). A trained classifier: audio_classes
              "by": "formants" takes the vowel from it (class, class_<vowel>, class_clarity) instead of from
              the formants and the built-in table; the formants (formant_f1, formant_f2) are still read.

Nothing an extension does can stop a run: an error, a wrong answer or a call past its time is a failure, and
the core's own code does the job instead (an offered call: the sound unchanged, no segments, no measures),
said once in the run's warnings. After FAILS_OFF failures the extension is off for the rest of the run. A
worker that ends during an extension's call (a crash, a hang past its time) leaves a mark: the extension is
then QUARANTINED until its file changes or the extensions are scanned again (rescan_extensions).

Every run's warnings say which extension did a core job ("formants: done by the extension vowelseg").
The setting extension_use (settings.py) gives a job back to the core for one instance: formants core.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import sys
import threading
import time
from collections import OrderedDict
from typing import Any, Callable, Dict, List, Optional, Sequence

import numpy as np

CONTRACT = 1
SLOTS = ("segment", "measure", "process")
JOBS = {   # the core's jobs an extension may take over: its slot, and what it gives (extensions.py reads this)
    "formants": {"slot": "measure", "gives": ["f1", "f2", "f0"]},
    "onsets": {"slot": "segment", "gives": []},
    "vowels": {"slot": "measure", "gives": ["a", "e", "i", "o", "u"]},
}
CHANNEL_MODES = ("any", "mono", "pairs")
LENGTHS = ("same", "free")
VARIABLES = ("CONTRACT", "DESCRIPTION", "SLOT", "REPLACES", "OFFERED", "PARAMS", "MEASURES", "CHANNELS", "LENGTH",
             "REQUIRES", "ISOLATE", "TIMEOUT_S", "ENABLED")
TEST_VERSION = 1          # what the self-test checks: a new one tests every extension again
FAILS_OFF = 2             # failures in one run before an extension is off for the rest of it
TIMEOUT_S = 60.0          # a call's time limit, unless the extension says another
JOB_INPUT = {"formants": {"rate": 16000.0, "ms": 3000.0},   # what a job's extension gets
             "vowels": {"rate": 16000.0, "ms": 3000.0}}
MEASURE_LONGEST_MS = 30000.0   # an offered measure reads at most so much of a unit
MAX_SEGMENTS = 100000
MAX_PEAK = 1000.0         # a process whose samples go past this exploded: a failure
FORMANT_RANGE = {"f1": (100.0, 1500.0), "f2": (300.0, 4500.0), "f0": (30.0, 2500.0)}
CACHE_DIR = os.path.join(os.path.expanduser("~/Library/Caches/bach-mcp"), "extensions")
QUARANTINE = os.path.join(CACHE_DIR, "quarantine.json")
CACHE = 20000             # offered measures kept per unit

CORE = object()           # replaced(): the core does this job itself


class ExtensionFault(Exception):
    """An extension's answer the contract does not allow (or its error): the core does the job instead."""


# ── State: what the server found, what this run did ── #

_entries: Dict[str, Dict[str, Any]] = {}     # name -> the scan's entry (extensions.py), the ready ones
_use: Dict[str, str] = {}                    # job -> "core" or an extension's name (the extension_use setting)
_modules: Dict[str, tuple] = {}              # name -> (sha, module)
_failures: Dict[str, int] = {}
_notes: List[str] = []
_did: "OrderedDict[str, str]" = OrderedDict()   # job -> the extension that did it, this run
_measure_names: Dict[str, tuple] = {}        # "<extension>_<measure>" -> (extension, measure)
_cache: "OrderedDict[tuple, Dict[str, Any]]" = OrderedDict()
_inside = threading.local()                  # the jobs being done now (an extension calling the core's own)
_pools: Dict[str, Any] = {}                  # ISOLATE: name -> its process pool
_lock = threading.RLock()
_checked_marks = [False]
_testing = [False]           # the self-test's process: no marks, no watchdog (extensions.py times it)


def configure(entries: Optional[Sequence[Dict[str, Any]]], use: Optional[Dict[str, str]] = None) -> None:
    """The extensions the server found ready (scope["extensions"]) and the instance's extension_use. Called
    at every request: a new run's failures and notes start empty; modules stay loaded while their file does."""
    with _lock:
        if not _checked_marks[0]:
            _checked_marks[0] = True
            _quarantine_left_marks()
        quarantined = _read_json(QUARANTINE)
        given = {}
        for e in entries or []:
            if isinstance(e, dict) and e.get("name") and e.get("sha") not in quarantined:
                given[str(e["name"])] = dict(e)
        for name in list(_modules):
            if name not in given or given[name].get("sha") != _modules[name][0]:
                _modules.pop(name, None)
        _entries.clear()
        _entries.update(given)
        _use.clear()
        _use.update({str(k): str(v) for k, v in (use or {}).items()})
        _measure_names.clear()
        for name, e in _entries.items():
            if e.get("slot") == "measure" and e.get("offered"):
                for m in (e.get("measures") or {}):
                    _measure_names[f"{name}_{m}"] = (name, m)
        _failures.clear()
        _notes.clear()
        _did.clear()


def offered(name: str) -> Optional[Dict[str, Any]]:
    """The entry of an extension the model may call by that name (s.<name>), or None."""
    e = _entries.get(name)
    return e if e is not None and e.get("offered") else None


def quarantined(name: str) -> Optional[str]:
    """Why the extension of that name is quarantined ("<why> (<when>)"), or None when it is not."""
    for entry in _read_json(QUARANTINE).values():
        if isinstance(entry, dict) and entry.get("name") == name:
            return f"{entry.get('why') or 'quarantined'} ({entry.get('at') or '?'})"
    return None


def names() -> List[str]:
    """Every extension ready in this run, by name."""
    return sorted(_entries)


def is_measure(key: str) -> bool:
    """Whether key is an offered extension's measure ("<extension>_<measure>"): a unit computes it when asked."""
    return key in _measure_names


def _jobs(entry: Dict[str, Any]) -> Dict[str, str]:
    """{job: function} of an entry (REPLACES "formants" is {"formants": "run"})."""
    if entry.get("jobs"):
        return entry["jobs"]
    return {entry["replaces"]: "run"} if entry.get("replaces") else {}


def _job_entry(entry: Dict[str, Any], job: str) -> Dict[str, Any]:
    """The entry as the job's call: the job's slot and checks, its function and that function's arguments."""
    fn = _jobs(entry)[job]
    if fn == "run" and entry.get("replaces") == job:
        return entry
    return {**entry, "slot": JOBS[job]["slot"], "replaces": job, "fn": fn, "params": {}, "measures": {},
            "channels": "any", "length": "same", "run_args": (entry.get("fn_args") or {}).get(fn, [])}


def taking(job: str) -> Optional[str]:
    """The extension doing the core's job in this run, or None (the core's own code)."""
    if _use.get(job) == "core":
        return None
    if _use.get(job) and _use[job] in _entries and job in _jobs(_entries[_use[job]]):
        name = _use[job]
    else:
        name = next((n for n, e in _entries.items() if job in _jobs(e)), None)
    if name is None or _failures.get(name, 0) >= FAILS_OFF:
        return None
    return name


def notes() -> List[str]:
    """This run's lines about extensions: which did a core job, which failed and what was done instead."""
    with _lock:
        out = [f"{job}: done by the extension {name}" for job, name in _did.items()]
        out += [f"{j}: the core's own (extension_use {j} core)" for j in JOBS
                if _use.get(j) == "core" and any(j in _jobs(e) for e in _entries.values())]
        return out + list(_notes)


# ── Calls ── #

def replaced(job: str, x, sr: float, **core_args) -> Any:
    """The job done by its extension: what the contract allows it to give (a "measure" job: a dict or None; a
    "segment" job: the segments), or CORE when the core does it itself (no extension for it, extension_use
    core, a failure, or this job asked again from inside its own extension)."""
    name = taking(job)
    if name is None:
        return CORE
    inside = getattr(_inside, "jobs", None)
    if inside is None:
        inside = _inside.jobs = set()
    if job in inside:
        return CORE
    entry = _job_entry(_entries[name], job)
    inside.add(job)
    try:
        args = {k: v for k, v in core_args.items() if _takes(entry, k)}
        got = _call(entry, x, sr, _params(entry, args, strict=False))
    except ExtensionFault as exc:
        _failed(name, str(exc), f"the core's own {job}")
        return CORE
    finally:
        inside.discard(job)
    with _lock:
        _did.setdefault(job, name)
    return got


def call(name: str, x, sr: float, **params) -> Any:
    """An offered extension called by the model (s.<name>(...)): its answer checked; on a failure what stands
    in for it (process: x unchanged; segment: []; measure: None) and a note. A parameter it does not have is
    the recipe's mistake: a TypeError naming its parameters."""
    entry = offered(name)
    if entry is None:
        raise AttributeError(f"no extension {name} (the extensions: {', '.join(names()) or 'none'})")
    p = _params(entry, params, strict=True)
    if _failures.get(name, 0) >= FAILS_OFF:
        return _stand_in(entry, x)
    try:
        return _call(entry, x, sr, p)
    except ExtensionFault as exc:
        _failed(name, str(exc), _stand_in_words(entry))
        return _stand_in(entry, x)


def unit_measure(unit: Any, key: str) -> Optional[float]:
    """An offered measure of a database unit (unit[key] asks for it): measured on its first
    MEASURE_LONGEST_MS, kept per unit and extension."""
    name, m = _measure_names[key]
    entry = _entries[name]
    mark = (getattr(getattr(unit, "corpus", None), "path", None), getattr(unit, "id", id(unit)), name, entry.get("sha"))
    with _lock:
        if mark in _cache:
            _cache.move_to_end(mark)
            return _cache[mark].get(m)
    got: Optional[Dict[str, Any]] = None
    if _failures.get(name, 0) < FAILS_OFF:
        try:
            sr = 48000.0
            y = unit.samples(sr) if not hasattr(unit, "start_ms") else _first(unit, sr)
            got = _call(entry, y, sr, _params(entry, {}, strict=False))
        except ExtensionFault as exc:
            _failed(name, str(exc), "the unit has no value for its measures")
        except Exception as exc:  # noqa: BLE001 - an unreadable file: no value
            _note(f"extension {name}: {key} not measured ({type(exc).__name__}: {exc})")
    with _lock:
        _cache[mark] = got or {}
        while len(_cache) > CACHE:
            _cache.popitem(last=False)
    return (got or {}).get(m)


def _first(unit: Any, sr: float) -> np.ndarray:
    if float(unit.end_ms) - float(unit.start_ms) <= MEASURE_LONGEST_MS or getattr(unit, "level", None) == "layer":
        return np.asarray(unit.samples(sr))[:int(sr * MEASURE_LONGEST_MS / 1000.0)]
    import audio_corpus
    return audio_corpus.read_span(unit.path, unit.start_ms, unit.start_ms + MEASURE_LONGEST_MS, sr)


# ── What an extension is made of ── #

FOLDER_FILE = "extension.py"   # a folder extension: <name>/extension.py, everything it needs beside it
FINGERPRINT_SKIPS = ("data", "__pycache__")   # a folder's data/ (what it was trained on) is not part of it
FINGERPRINT_BIG = 16 * 1024 * 1024            # a file bigger than this (a model) counts by its size and time


def fingerprint(path: str) -> str:
    """The extension's identity (sha256): its file; for a folder extension every file of its folder (its
    model, its tables, its own modules; not data/, hidden files or __pycache__), small ones by content, big
    ones by size and modification time. A new model is a changed extension: tested again, quarantine lifted."""
    if os.path.basename(path) != FOLDER_FILE:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    root = os.path.dirname(path)
    h = hashlib.sha256()
    for here, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in FINGERPRINT_SKIPS)
        for name in sorted(files):
            if name.startswith(".") or name.endswith(".pyc"):
                continue
            full = os.path.join(here, name)
            h.update(os.path.relpath(full, root).replace(os.sep, "/").encode("utf-8") + b"\0")
            st = os.stat(full)
            if st.st_size > FINGERPRINT_BIG:
                h.update(f"{st.st_size}:{st.st_mtime_ns}".encode("ascii"))
            else:
                with open(full, "rb") as f:
                    h.update(f.read())
    return h.hexdigest()


# ── Inside a call ── #

def _takes(entry: Dict[str, Any], arg: str) -> bool:
    args = entry.get("run_args") or []
    return arg in args or "**" in args


def _params(entry: Dict[str, Any], given: Dict[str, Any], strict: bool) -> Dict[str, Any]:
    """The parameters run gets: its PARAMS' defaults, the given ones clamped to their range."""
    spec = entry.get("params") or {}
    out: Dict[str, Any] = {k: v[0] for k, v in spec.items()}
    for k, v in given.items():
        if k not in spec and not _takes(entry, k):
            if strict:
                raise TypeError(f"{entry['name']}() takes no argument {k!r}; its arguments: "
                                f"{', '.join(spec) or 'none'}")
            continue
        if k in spec and isinstance(v, (int, float)) and not isinstance(v, bool):
            low, high = spec[k][1], spec[k][2]
            if isinstance(low, (int, float)) and v < low:
                v = low
            if isinstance(high, (int, float)) and v > high:
                v = high
        out[k] = v
    return out


def _module(entry: Dict[str, Any]):
    name, sha = entry["name"], entry.get("sha")
    with _lock:
        kept = _modules.get(name)
        if kept is not None and kept[0] == sha:
            return kept[1]
    path = entry["path"]
    try:
        now = fingerprint(path)
    except OSError as exc:
        raise ExtensionFault(f"its files cannot be read ({exc.strerror})") from None
    if sha and now != sha:
        raise ExtensionFault("its files changed since the extensions were scanned: rescan_extensions to use it again")
    folder = os.path.dirname(path)
    try:
        spec = importlib.util.spec_from_file_location(f"bachmcp_extension_{name}", path)
        module = importlib.util.module_from_spec(spec)
        added = folder not in sys.path
        if added:
            sys.path.insert(0, folder)   # a folder extension's own modules
        try:
            spec.loader.exec_module(module)
        finally:
            if added and folder in sys.path:
                sys.path.remove(folder)
    except Exception as exc:  # noqa: BLE001 - its import failed: a failure, never the run's
        raise ExtensionFault(f"it does not load ({type(exc).__name__}: {exc})") from None
    if not callable(getattr(module, "run", None)):
        raise ExtensionFault("it has no run(x, sr, ...)")
    with _lock:
        _modules[name] = (sha, module)
    return module


def _samples(x) -> np.ndarray:
    y = np.asarray(getattr(x, "samples", x), dtype=np.float32)
    if y.ndim == 1:
        y = y[:, None]
    if y.ndim != 2:
        raise ExtensionFault("given samples that are not (frames, channels)")
    return np.ascontiguousarray(y)


def _call(entry: Dict[str, Any], x, sr: float, params: Dict[str, Any]) -> Any:
    """run(x, sr, **params) as its slot and channels say, its answer checked."""
    y = _samples(x)
    sr = float(getattr(x, "sr", sr))
    slot = entry.get("slot")
    mode = entry.get("channels") or "any"
    if slot == "process" and mode == "mono" and y.shape[1] > 1:
        parts = [_checked(entry, _run(entry, np.ascontiguousarray(y[:, c:c + 1]), sr, params), y[:, c:c + 1], sr)
                 for c in range(y.shape[1])]
        n = max(len(p) for p in parts)
        out = np.zeros((n, y.shape[1]), dtype=np.float32)
        for c, p in enumerate(parts):
            out[:len(p), c] = p[:, 0] if p.shape[1] else 0.0
        return out
    if slot == "process" and mode == "pairs" and y.shape[1] > 2:
        import audio_core as ac
        return _checked(entry, ac.by_pairs(lambda part, rate: _checked(entry, _run(entry, part, rate, params), part, rate))(y, sr), y, sr)
    return _checked(entry, _run(entry, y, sr, params), y, sr)


def _run(entry: Dict[str, Any], y: np.ndarray, sr: float, params: Dict[str, Any]) -> Any:
    limit = float(entry.get("timeout_s") or TIMEOUT_S)
    if entry.get("isolate"):
        return _isolated(entry, y, sr, params, limit)
    fn = getattr(_module(entry), entry.get("fn") or "run")
    if _testing[0]:
        try:
            return fn(y.copy(), sr, **params)
        except Exception as exc:  # noqa: BLE001
            raise ExtensionFault(_said(exc)) from None
    mark = _mark(entry)
    done = threading.Event()
    watch = threading.Thread(target=_watchdog, args=(entry, limit, done), daemon=True)
    watch.start()
    try:
        return fn(y.copy(), sr, **params)
    except ExtensionFault:
        raise
    except Exception as exc:  # noqa: BLE001 - its error is a failure, never the run's
        raise ExtensionFault(_said(exc)) from None
    finally:
        done.set()
        _unmark(mark)


def _said(exc: BaseException) -> str:
    tb = exc.__traceback__
    line = None
    while tb is not None:
        if tb.tb_frame.f_code.co_filename.endswith(".py") and "bachmcp_extension" in tb.tb_frame.f_globals.get("__name__", ""):
            line = tb.tb_lineno
        tb = tb.tb_next
    return f"{type(exc).__name__}: {exc}" + (f" (its line {line})" if line else "")


def _watchdog(entry: Dict[str, Any], limit: float, done: threading.Event) -> None:
    """A call in this process past its time: nothing can stop it but the worker's end. The mark it leaves
    quarantines the extension (the next worker skips it) and the run is answered by the runner as failed."""
    if done.wait(limit):
        return
    _quarantine(entry, f"a call ran past its {limit:g} s (TIMEOUT_S)")
    print(f"audio_ext: the extension {entry['name']} ran past {limit:g} s: the worker ends; it is quarantined "
          "until its file changes or rescan_extensions", file=sys.stderr, flush=True)
    os._exit(70)


def _child_run(path: str, name: str, y: np.ndarray, sr: float, params: Dict[str, Any], fn: str = "run") -> Any:
    """ISOLATE: run in the pool's own process."""
    folder = os.path.dirname(path)
    if folder not in sys.path:
        sys.path.insert(0, folder)
    spec = importlib.util.spec_from_file_location(f"bachmcp_extension_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, fn)(y, sr, **params)


def _isolated(entry: Dict[str, Any], y: np.ndarray, sr: float, params: Dict[str, Any], limit: float) -> Any:
    import concurrent.futures
    import multiprocessing
    name = entry["name"]
    _module(entry)   # its file still the scanned one
    pool = _pools.get(name)
    if pool is None:
        pool = _pools[name] = concurrent.futures.ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn"))
    future = pool.submit(_child_run, entry["path"], name, y, sr, params, entry.get("fn") or "run")
    try:
        return future.result(timeout=limit)
    except concurrent.futures.TimeoutError:
        _end_pool(name)
        raise ExtensionFault(f"past its {limit:g} s (TIMEOUT_S)") from None
    except concurrent.futures.process.BrokenProcessPool:
        _end_pool(name)
        raise ExtensionFault("its process ended (a crash)") from None
    except Exception as exc:  # noqa: BLE001
        raise ExtensionFault(f"{type(exc).__name__}: {exc}") from None


def _end_pool(name: str) -> None:
    pool = _pools.pop(name, None)
    if pool is None:
        return
    for p in list(getattr(pool, "_processes", {}).values()):
        try:
            p.kill()
        except Exception:  # noqa: BLE001
            pass
    pool.shutdown(wait=False, cancel_futures=True)


# ── What the contract allows ── #

def _checked(entry: Dict[str, Any], got: Any, y: np.ndarray, sr: float) -> Any:
    slot = entry.get("slot")
    if slot == "segment":
        return checked_segments(got, 1000.0 * len(y) / sr)
    if slot == "measure":
        wanted = JOBS[entry["replaces"]]["gives"] if entry.get("replaces") else list(entry.get("measures") or {})
        got = checked_measure(got, wanted)
        if got is not None and entry.get("replaces") == "formants":
            got = checked_formants(got)
        if got is not None and entry.get("replaces") == "vowels":
            got = checked_vowels(got)
        return got
    if slot == "process":
        return checked_samples(got, y, sr, entry.get("length") or "same")
    raise ExtensionFault(f"its SLOT {slot!r} is none of {', '.join(SLOTS)}")


def _number(v: Any) -> bool:
    return isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool) and math.isfinite(float(v))


def checked_segments(got: Any, length_ms: float) -> List[Dict[str, Any]]:
    """The segments, sorted, as the contract has them, with the extension's own plain fields (2026-12-13: the
    vowelizer's "five" was dropped here, its plan placed nothing); an ExtensionFault saying what is wrong."""
    if isinstance(got, np.ndarray):
        got = got.tolist()
    if not isinstance(got, (list, tuple)):
        raise ExtensionFault(f"a segment extension gives a list of segments, not {type(got).__name__}")
    if len(got) > MAX_SEGMENTS:
        raise ExtensionFault(f"{len(got)} segments: more than {MAX_SEGMENTS}")
    out = []
    for k, s in enumerate(got):
        if not isinstance(s, dict) or "start_ms" not in s:
            raise ExtensionFault(f"segment {k} is not a dict with start_ms")
        start = s["start_ms"]
        if not _number(start) or not -1.0 <= float(start) <= length_ms + 1.0:
            raise ExtensionFault(f"segment {k}: start_ms {start!r} is not inside the sound (0..{length_ms:.0f})")
        seg: Dict[str, Any] = {"start_ms": float(min(max(float(start), 0.0), length_ms))}
        if s.get("end_ms") is not None:
            end = s["end_ms"]
            if not _number(end) or float(end) < seg["start_ms"] or float(end) > length_ms + 1.0:
                raise ExtensionFault(f"segment {k}: end_ms {end!r} is before its start or past the sound")
            seg["end_ms"] = float(min(float(end), length_ms))
        if s.get("label") is not None:
            seg["label"] = str(s["label"])
        if s.get("confidence") is not None:
            c = s["confidence"]
            if not _number(c) or not 0.0 <= float(c) <= 1.0:
                raise ExtensionFault(f"segment {k}: confidence {c!r} is not 0..1")
            seg["confidence"] = float(c)
        for key, value in s.items():   # the extension's own fields (the vowelizer's "five"): kept when plain values
            if key not in seg and key not in ("start_ms", "end_ms", "label", "confidence", "sound") \
                    and (value is None or isinstance(value, (str, bool, int, float))):
                seg[str(key)] = value
        out.append(seg)
    return sorted(out, key=lambda s: s["start_ms"])


def checked_measure(got: Any, wanted: Sequence[str]) -> Optional[Dict[str, Optional[float]]]:
    """{name: number or None} for the wanted names (missing ones None, others left out), or None."""
    if got is None:
        return None
    if not isinstance(got, dict):
        raise ExtensionFault(f"a measure extension gives a dict of measures or None, not {type(got).__name__}")
    out: Dict[str, Optional[float]] = {}
    for name in wanted:
        v = got.get(name)
        if v is not None and not _number(v):
            raise ExtensionFault(f"its measure {name} is {v!r}, not a finite number or None")
        out[name] = None if v is None else float(v)
    return out


def checked_formants(got: Dict[str, Optional[float]]) -> Optional[Dict[str, Optional[float]]]:
    """A formants answer in its ranges, F2 above F1; None when F1 or F2 is missing (no vowel)."""
    if got.get("f1") is None or got.get("f2") is None:
        return None
    for k, (lo, hi) in FORMANT_RANGE.items():
        v = got.get(k)
        if v is not None and not lo <= v <= hi:
            raise ExtensionFault(f"formants: {k} {v:g} Hz is outside {lo:g}..{hi:g}")
    if got["f2"] <= got["f1"]:
        raise ExtensionFault(f"formants: f2 ({got['f2']:g}) is not above f1 ({got['f1']:g})")
    return got


def checked_vowels(got: Dict[str, Optional[float]]) -> Optional[Dict[str, float]]:
    """A vowels answer: each row's share 0..1 of the sound's vowel, None when none is above 0 (no vowel). Shares
    adding to less than 1 are kept as they are: the rest is other vowels, none of the rows (an English cup or
    cat is not an a); more than 1 is made to sum to 1."""
    for k, v in got.items():
        if v is not None and not 0.0 <= v <= 1.0:
            raise ExtensionFault(f"vowels: {k} is {v:g}, not a probability 0..1")
    total = sum(v or 0.0 for v in got.values())
    if total <= 0.0:
        return None
    scale = total if total > 1.0 + 1e-6 else 1.0
    return {k: (v or 0.0) / scale for k, v in got.items()}


def checked_samples(got: Any, y: np.ndarray, sr: float, length: str = "same") -> np.ndarray:
    """A process's samples as (frames, channels) float32: finite, not exploded, as long as declared."""
    got = getattr(got, "samples", got)
    try:
        out = np.asarray(got, dtype=np.float32)
    except (TypeError, ValueError):
        raise ExtensionFault(f"a process extension gives samples, not {type(got).__name__}") from None
    if out.ndim == 1:
        out = out[:, None]
    if out.ndim != 2 or out.shape[1] < 1:
        raise ExtensionFault(f"samples of shape {out.shape}, not (frames, channels)")
    if out.shape[1] != y.shape[1]:
        if out.shape[1] == 1:
            out = np.repeat(out, y.shape[1], axis=1)
        else:
            raise ExtensionFault(f"{out.shape[1]} channels back from {y.shape[1]} (CHANNELS \"mono\" or \"pairs\" "
                                 "has them given one or two at a time)")
    if not np.all(np.isfinite(out)):
        raise ExtensionFault("samples that are not finite (NaN or inf)")
    if len(out) and float(np.max(np.abs(out))) > MAX_PEAK:
        raise ExtensionFault(f"samples past {MAX_PEAK:g} (it exploded)")
    if length == "same" and abs(len(out) - len(y)) > max(1, int(0.001 * sr)):
        raise ExtensionFault(f"{len(out)} frames back from {len(y)} (LENGTH \"same\"; \"free\" lets it change)")
    if length == "same":
        out = out[:len(y)] if len(out) >= len(y) else np.concatenate([out, np.zeros((len(y) - len(out), out.shape[1]), np.float32)])
    if length == "free" and not len(out):
        raise ExtensionFault("no samples back")
    return np.ascontiguousarray(out)


def _stand_in(entry: Dict[str, Any], x) -> Any:
    slot = entry.get("slot")
    if slot == "process":
        return _samples(x)
    if slot == "segment":
        return []
    return None


def _stand_in_words(entry: Dict[str, Any]) -> str:
    return {"process": "the sound left unchanged", "segment": "no segments", "measure": "no measures"}.get(
        entry.get("slot"), "nothing")


def _note(text: str) -> None:
    with _lock:
        if text not in _notes:
            _notes.append(text)


def _failed(name: str, why: str, instead: str) -> None:
    with _lock:
        _failures[name] = _failures.get(name, 0) + 1
        off = _failures[name] >= FAILS_OFF
    _note(f"extension {name} failed: {why}; instead {instead}" + ("; off for the rest of this run" if off else ""))
    print(f"audio_ext: extension {name} failed: {why}", file=sys.stderr, flush=True)


# ── Marks and quarantine (shared by every process, by file hash) ── #

def _read_json(path: str) -> Dict[str, Any]:
    try:
        with open(path, encoding="utf-8") as f:
            got = json.load(f)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_json(path: str, value: Dict[str, Any]) -> None:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(value, f, indent=1, sort_keys=True)
        os.replace(tmp, path)
    except OSError:
        pass


def _quarantine(entry: Dict[str, Any], why: str) -> None:
    record = _read_json(QUARANTINE)
    record[str(entry.get("sha"))] = {"name": entry.get("name"), "path": entry.get("path"), "why": why,
                                     "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    _write_json(QUARANTINE, record)


def _mark_path(pid: int, thread: Optional[int] = None) -> str:
    """running-<pid>-<thread>.json: one per call running (a worker runs auditions in threads at once)."""
    return os.path.join(CACHE_DIR, f"running-{pid}-{threading.get_ident() if thread is None else thread}.json")


def _mark(entry: Dict[str, Any]) -> Optional[str]:
    """A call about to run here: a file saying so, gone when it returns (left by a worker that ended in it)."""
    path = _mark_path(os.getpid())
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"name": entry.get("name"), "sha": entry.get("sha"), "path": entry.get("path")}, f)
        return path
    except OSError:
        return None


def _unmark(path: Optional[str]) -> None:
    if path:
        try:
            os.remove(path)
        except OSError:
            pass


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except OSError:
        return True


def _quarantine_left_marks() -> None:
    """The marks of workers that ended inside a call: their extensions quarantined."""
    try:
        files = [f for f in os.listdir(CACHE_DIR) if f.startswith("running-") and f.endswith(".json")]
    except OSError:
        return
    for f in files:
        try:
            pid = int(f[len("running-"):-len(".json")].split("-")[0])
        except ValueError:
            continue
        if pid == os.getpid() or _alive(pid):
            continue
        left = _read_json(os.path.join(CACHE_DIR, f))
        if left.get("sha"):
            _quarantine(left, "a worker ended during one of its calls (a crash, or stopped inside it)")
        _unmark(os.path.join(CACHE_DIR, f))


# ── The self-test (extensions.py runs it in a process of its own) ── #

def test_sound(sr: float = 48000.0) -> np.ndarray:
    """1.5 s of stereo: a voiced vowel-like tone (220 Hz, an "a"'s formants), then a click and noise."""
    rng = np.random.default_rng(7)
    t = np.arange(int(sr * 1.0)) / sr
    tone = np.zeros_like(t)
    for k in range(1, 40):
        f = 220.0 * k
        if f > sr / 2.2:
            break
        weight = sum(1.0 / (1.0 + ((f - c) / bw) ** 2) for c, bw in ((750.0, 90.0), (1250.0, 110.0), (2600.0, 160.0)))
        tone += weight * np.sin(2 * np.pi * f * t) / k ** 0.5
    tone *= np.minimum(1.0, np.minimum(t, t[-1] - t) / 0.03) * 0.3 / max(1e-9, np.max(np.abs(tone)))
    rest = np.zeros(int(sr * 0.5))
    rest[int(sr * 0.1)] = 0.8
    rest[int(sr * 0.2):int(sr * 0.4)] = 0.1 * rng.standard_normal(int(sr * 0.2))
    mono = np.concatenate([tone, rest]).astype(np.float32)
    return np.stack([mono, mono * 0.9], axis=1)


def self_test(entry: Dict[str, Any]) -> Dict[str, Any]:
    """The extension on the test sound, its answer checked as in a run: {"ok", "error"?, "ms"}; its offered
    call and each job it does ({job: function}), every one."""
    calls = [entry] if entry.get("offered") or entry.get("replaces") else []
    calls += [_job_entry(entry, j) for j, fn in _jobs(entry).items() if not (fn == "run" and entry.get("replaces") == j)]
    results = [(c.get("replaces") if c is not entry else "run", _test_one(c)) for c in calls or [entry]]
    bad = [(what, r) for what, r in results if not r.get("ok")]
    if bad:
        what, r = bad[0]
        return {"ok": False, "error": r["error"] if len(results) == 1 else f"{what}: {r['error']}"}
    return {"ok": True, "ms": round(sum(r["ms"] for _, r in results), 1),
            "gave": "; ".join(r["gave"] if len(results) == 1 else f"{w}: {r['gave']}" for w, r in results)}


def _test_one(entry: Dict[str, Any]) -> Dict[str, Any]:
    sr = 48000.0
    y = test_sound(sr)
    start = time.perf_counter()
    try:
        if entry.get("replaces") in JOB_INPUT:
            job = JOB_INPUT[entry["replaces"]]
            import soxr
            y = soxr.resample(y.mean(axis=1), sr, job["rate"], quality="HQ").astype(np.float32)[:, None]
            y, sr = y[:int(job["rate"] * job["ms"] / 1000.0)], job["rate"]
        params = _params(entry, {}, strict=False)
        _testing[0] = True
        got = _call({**entry, "isolate": False}, y, sr, params)   # in this process: the test's own is timed
        return {"ok": True, "ms": round((time.perf_counter() - start) * 1000.0, 1),
                "gave": _gave(got)}
    except ExtensionFault as exc:
        return {"ok": False, "error": str(exc)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": _said(exc)}


def _gave(got: Any) -> str:
    if isinstance(got, np.ndarray):
        return f"{got.shape[0]} frames, {got.shape[1]} channels"
    if isinstance(got, list):
        return f"{len(got)} segments"
    return json.dumps(got) if got is not None else "None"


__all__ = ["CONTRACT", "SLOTS", "JOBS", "CORE", "ExtensionFault", "configure", "offered", "names", "is_measure",
           "taking", "notes", "replaced", "call", "unit_measure", "checked_segments", "checked_measure",
           "checked_samples", "self_test", "test_sound"]


if __name__ == "__main__":   # python audio_ext.py --test '<entry as JSON>': one JSON line out
    if len(sys.argv) == 3 and sys.argv[1] == "--test":
        here = os.path.dirname(os.path.abspath(__file__))
        if here not in sys.path:
            sys.path.insert(0, here)
        answer_to = sys.stdout
        sys.stdout = sys.stderr   # what the extension prints is not the answer
        made = self_test(json.loads(sys.argv[2]))
        answer_to.write(json.dumps(made) + "\n")
        answer_to.flush()
    else:
        print("usage: audio_ext.py --test '<entry as JSON>'", file=sys.stderr)
        sys.exit(2)
