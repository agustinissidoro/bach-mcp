"""The worker: runs the code of a buffer instance, outside the hub's own process.

    python worker.py                         serve: one JSON request per line on stdin, one
                                             JSON answer per line on stdout (runner.py)
    python worker.py --check <file.py> [--params <file.json>] [--materials <file.json>]
                                             run the file on a test sound at its declared values
                                             and at the edges of its sliders (with the material
                                             roles given, else its .json's); one JSON line out

The code is a Python file that defines `process(x, sr, p)`: x the samples, float32 of shape
(frames, channels); sr the sampling rate; p the parameters by name. It returns the samples,
any length and any number of channels, or (samples, sr) to change the rate; or an
audio_compose Canvas or Sound, which also say what they are made of: the database units
and what was done to them. That manifest is written next to the file (<name>.manifest.json).
A file that reads the sound database (audio_corpus) makes sound from nothing: it runs with
an empty source too.

A request:  {"run": {"file": ..., "spec": {params}, "values": {...}, "source": <shm>, "target": <pshm> or <shm>}}
            The source is a bachmcp.shmbuffer~; the target is always a bachmcp.pshmbuffer~: one run
            writes <target>.1 and leaves exactly one memory. With "variations": N (> 1), the file
            runs N times with p["variation"] = 1 .. N, each into <target>.<n> (the set made, or
            resized to N); answers the first one's frames, the ms of all, and "variations": N.
            Optional "pins": {role: [unit ids]}, the units chosen for the recipe's material roles
            ("materials" of its .json, or of the request): audio_compose.material gives them first.
            With "member": n (a point of the space, runner.py), into <target>.<n> only, the other
            members kept ("fresh": the set left with that one; "size": n, the set cut to n members
            after it); the answer adds "member", "materials" ({role: [unit ids]} the roles gave) and
            "in_use" (in_use: its files, where each comes from, its layers: the panel's tabs)
            An option of a batch (runner.py: a run makes `variations` options): "option": k of
            "options": N, "variety": 0..1, "variation": p["variation"] for it, "base": the first
            option's (audio_compose.set_batch: each option's material its own); "manifest": false
            leaves <name>.manifest.json as the first option wrote it

A request:  {"candidates": {"file": ..., "role": ..., "parent": <unit id or null>, "scope": ...}}
An answer:  {"ok": true, "role": ..., "parent": {unit, name, level ...} or null, "show": {channel: descriptor},
             "units": [{"unit", "name", "path", "level", "start_ms", "end_ms", "similarity", "at", "values"}]}
An answer:  {"ok": true, "ms": ..., "frames": ..., "channels": ..., "sr": ..., "warnings": [...]}
            {"ok": false, "error": ..., "line": ...}

A request:  {"load": {"file": ...}}     the file executed (its imports, what it loads at the top), no
            sound processed: a run after it starts at once; answers {"ok": true} or the error
            with its line. It drops a listen's result not yet committed, unless "keep_listen": true
            (commit's own load). {"forget": {}} drops it too (a commit refused in the runner)

A request:  {"masks": {"scope": <the instance's, with its masks>}}   the [Masks] block of a prompt:
An answer:  {"ok": true, "text": <each mask described, its shape, the length>}   ("" with no masks)

A request:  {"describe": {"shm": <shm>, "title": ..., "goal": <the prompt>, "models": {"tagger": <path>, "clap": <path>}}}
An answer:  {"ok": true, "text": <analysis.describe, with the labels and CLAP lines>, "features": {...},
             "similarity": <CLAP, sound to goal, or null>}       (no such memory: "text" says so)

A request:  {"listen": <as run, with "goal" and "models">}   the listen test: the code on the real
            source, kept here and NOT written to the target; answers as run, with "text" (the
            result described), "changes" (source -> result) and "before"/"similarity" (CLAP),
            and, when the code takes material roles, "materials_check" (material_check: options with
            materials far apart, how far apart the results are). With "check": true, the file is
            first run on the test sound at its declared values and the ends of its sliders (check),
            here, with the instance's databases: "checked" says how many runs; a failure there
            answers "stage": "check". "batch_options": N, the options a run makes: the material
            check renders options 2 .. of that batch, and they are kept with the result; without
            roles, option 2 is rendered (at "batch_variety") and kept, and "options_check" says when
            it is the same sound as option 1 (options_check). "seed": the recipe's own seed (none:
            its .json's), with p's seed and variation the run's chances (start_chances). Each
            quality is rendered at both ends, measured light, while the test stays within
            LISTEN_BUDGET_SECONDS (quality_ends); the ones left are named.
            {"commit": {"target": <pshm>, "file": <recipe>, "options": N, "variety": v}}
                        what the last listen made, into <target>.1, and the options it rendered into
                        .2 .., when they are the batch's (the same variety); "members": one answer each.
                        Refused ("stale") when the file is not the code that was listened to.

A request:  {"references": {"names": [...], "scope": ...}}   the prompt's REFERENCES block: each
            buffer_reference (audio_reference) in a few lines, analysed first where it changed
An answer:  {"ok": true, "text": ...}

A description is kept for each memory and serial: the same sound is analysed once; only its
CLAP similarity to a new goal is computed again (from the kept embedding).

The worker stays alive between runs, so imports and models loaded at the top of a file are loaded
once; a file is executed again only when it changed on disk. Whatever the code prints goes to
stderr: stdout carries the answers only.
"""

from __future__ import annotations

import importlib.util
import json
import re
import os
import sys
import threading
import time
import traceback
import warnings
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
LIBRARY = os.path.abspath(os.path.join(HERE, "library"))
sys.path.insert(0, LIBRARY)                                         # import audio_core
sys.path.insert(1, os.path.abspath(os.path.join(HERE, "..", "..")))  # bach_mcp

import numpy as np  # noqa: E402

from bach_mcp.utilities.shmbuffer import NoShmBuffer, PShmBuffer, ShmBuffer, is_plain  # noqa: E402

MAX_CHANNELS = 64
CHANNELS = [2]   # every result's channels: the instance's channels setting (set_scope)
TEST_SR = 48000.0
TEST_MS = 2000

_loaded: Dict[str, Tuple[Tuple[int, int], Callable[..., Any]]] = {}
_described: Dict[str, Tuple[int, Dict[str, Any]]] = {}  # shm -> (serial, what describe found)
_models: Dict[str, Any] = {}                             # path -> a loaded Tagger or Clap, or the error
DOWNLOAD_HINT = "python py/main.py download {name} --use"


class ProcessError(Exception):
    def __init__(self, message: str, line: Optional[int] = None):
        super().__init__(message)
        self.line = line


def load(path: str) -> Callable[..., Any]:
    """The file's process function, executed again only when the file changed."""
    stat = os.stat(path)
    key = (stat.st_mtime_ns, stat.st_size)
    cached = _loaded.get(path)
    if cached and cached[0] == key:
        return cached[1]
    spec = importlib.util.spec_from_file_location(f"bachmcp_process_{len(_loaded)}_{int(time.time() * 1e6)}", path)
    module = importlib.util.module_from_spec(spec)
    writes, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # no __pycache__ beside recipes
    try:
        spec.loader.exec_module(module)
    except Exception as exc:  # noqa: BLE001 — the model's code, any error
        raise _error(exc, path, "while loading the file") from None
    finally:
        sys.dont_write_bytecode = writes
    fn = getattr(module, "process", None)
    if not callable(fn):
        fn = plan_dispatch(module)
    if fn is None:
        raise ProcessError("the file defines no function process(x, sr, p), and no plan_<name>(x, sr, p) for its plans")
    _loaded[path] = (key, fn)
    return fn


def plan_dispatch(module: Any) -> Optional[Callable[..., Any]]:
    """A file of plans with no process: the function of p["plan"] (recipe_spec.plan_function, "bell morph"
    -> plan_bell_morph) called for it. None when the file has no plan_ function."""
    from bach_mcp.audio_processing import recipe_spec
    made = {n: f for n, f in vars(module).items() if n.startswith("plan_") and callable(f)}
    if not made:
        return None

    def process(x, sr, p):
        plan = p.get("plan")
        if plan is None:
            raise ProcessError(f"the file makes plans ({', '.join(sorted(made))}) but no plan is chosen: the recipe "
                               "needs its plans")
        fn = made.get(recipe_spec.plan_function(plan))
        if fn is None:
            raise ProcessError(f"plan {plan!r} has no function {recipe_spec.plan_function(plan)}(x, sr, p) "
                               f"(the file has: {', '.join(sorted(made))})")
        return fn(x, sr, p)
    return process


def _error(exc: BaseException, path: str, when: str = "") -> ProcessError:
    """The exception as the model can fix it: its type, its message and the line of the file."""
    line = None
    if isinstance(exc, SyntaxError) and exc.filename == path:
        line = exc.lineno
    frames = traceback.extract_tb(exc.__traceback__)
    own = -1
    for k, frame in enumerate(frames):
        if os.path.abspath(frame.filename) == os.path.abspath(path):
            line, own = frame.lineno, k
    # raised inside a library call the recipe made: say which, so the model knows it is no line of its own
    # (2026-12-06: "TypeError: 'NoneType' object is not iterable" at a play line, from inside play itself)
    inside = frames[-1] if frames and 0 <= own < len(frames) - 1 and not isinstance(exc, KeyboardInterrupt) \
        and os.path.dirname(os.path.abspath(frames[-1].filename)) == LIBRARY else None
    text = f"{type(exc).__name__}: {exc}" + (f" ({when})" if when else "") + (
        f" (raised inside the library, in {os.path.basename(inside.filename)} {inside.name}, called at line {line})"
        if inside else "")
    return ProcessError(text, line)


def parameters(spec: Dict[str, Any], values: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """p: every declared parameter at its value, set ones overriding the declared starting value.
    A menu set by index (the panel's way) gets the option itself."""
    p: Dict[str, Any] = {}
    for name, decl in (spec or {}).items():
        decl = decl if isinstance(decl, dict) else {"value": decl}
        value = (values or {}).get(name, decl.get("value"))
        options = decl.get("options")
        if options and isinstance(value, (int, float)) and not isinstance(value, bool) and value not in options:
            index = int(value)
            if 0 <= index < len(options):
                value = options[index]
        if decl.get("type") == "toggle":
            value = bool(value)
        p[name] = value
    return p


_made: Dict[str, Any] = {}   # the manifest of the last result that had one


def uses_corpus(path: str) -> bool:
    """Whether the file reads the sound database (or a reference): it then makes sound with no source at all."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        return ("audio_corpus" in text or ".material(" in text   # audio_compose.material reads it too
                or "audio_reference" in text)                    # a reference is sound from elsewhere too
    except OSError:
        return False


_result: Dict[str, Any] = {}   # the last run's Canvas or Sound, as process returned it


def output(result: Any, sr: float, length_ms: Optional[float] = None) -> Tuple[np.ndarray, float, List[str]]:
    """What process returned as (frames, channels) float32 and its rate, with warnings. length_ms (the run's
    length, RUN_LENGTH): a Canvas is rendered that long, other samples cut (faded) or filled with silence to it.
    Raises ProcessError when it is not samples."""
    _made.clear()
    _result.clear()
    warnings = []
    if type(result).__name__ in ("Canvas", "Sound") and type(result).__module__ == "audio_compose":
        _result["made"] = result   # the listen test measures a Canvas's layers
        import audio_compose
        if isinstance(result, audio_compose.Canvas):
            result.auto_finish = True   # a recipe's mix ends with ae.finish, once, unless a master made it
            if length_ms is not None and result.length_ms != length_ms:
                if result.length_ms is not None:
                    warnings.append(f"the canvas was made {result.length_ms:g} ms long; the run lasts {length_ms:g} ms "
                                    f"({_length_why()}): rendered that long")
                result.length_ms = float(length_ms)
        samples = result.render() if isinstance(result, audio_compose.Canvas) else result.samples
        engines = sys.modules.get("audio_engines")
        if not isinstance(result, audio_compose.Canvas) and engines is not None and engines.FINISHED[0] == _finish_mark[0]:
            samples = engines.finish(samples, result.sr, **engines.MIX_FINISH)   # a Sound's end, as a mix's
        if isinstance(result, audio_compose.Canvas) and not result.placed:
            raise ProcessError("process returned a canvas with nothing placed on it")
        _made.update(audio_compose.manifest_of(result) or {})
        result = (samples, result.sr)
    if isinstance(result, tuple) and len(result) == 2 and np.isscalar(result[1]):
        result, sr = result
        sr = float(sr)
        if not sr > 0:
            raise ProcessError(f"process returned a sampling rate of {sr}")
    if result is None:
        raise ProcessError("process returned None: return the samples")
    try:
        y = np.asarray(result, dtype=np.float32)
    except (TypeError, ValueError) as exc:
        raise ProcessError(f"process returned {type(result).__name__}, not samples ({exc})") from None
    if y.ndim == 1:
        y = y[:, None]
    if y.ndim != 2:
        raise ProcessError(f"process returned an array of shape {y.shape}: return (frames, channels) or (frames,)")
    if y.shape[1] > MAX_CHANNELS and y.shape[0] <= MAX_CHANNELS:
        raise ProcessError(f"process returned shape {y.shape}: channels last, (frames, channels); transpose it")
    if y.shape[1] > MAX_CHANNELS:
        raise ProcessError(f"process returned {y.shape[1]} channels (at most {MAX_CHANNELS})")
    if y.shape[0] == 0:
        raise ProcessError("process returned no frames")
    if not np.all(np.isfinite(y)):
        raise ProcessError("process returned NaN or infinite samples")
    if length_ms is not None:
        y = _fit_length(y, sr, length_ms)
    if y.shape[1] != CHANNELS[0]:   # the channels setting: always that many
        if y.shape[1] > 1:
            warnings.append(f"process returned {y.shape[1]} channels, made {CHANNELS[0]} (the channels setting: "
                            + ("summed" if CHANNELS[0] == 1 else "the last dropped" if y.shape[1] > CHANNELS[0]
                               else "cycled") + ")")
        y = (np.mean(y, axis=1, keepdims=True) if CHANNELS[0] == 1
             else y[:, [k % y.shape[1] for k in range(CHANNELS[0])]]).astype(np.float32)
    peak = float(np.max(np.abs(y)))
    if peak == 0:
        warnings.append("the result is silent")
    elif peak > 1.0:
        warnings.append(f"the result peaks at {20 * np.log10(peak):+.1f} dBFS: it clips when played")
    if peak > 0:
        warnings += level_falls(y, sr) + level_buried(y, sr)
    return y, sr, warnings


def _length_why() -> str:
    return "the length_ms setting" if RUN_LENGTH_SAID[0] else "the masks' length"


RUN_LENGTH_SAID = [False]   # the run's length came from the length_ms setting (else from the masks)


def _fit_length(y: np.ndarray, sr: float, length_ms: float) -> np.ndarray:
    """y exactly length_ms long: cut with a fade out (a tenth of it, at most 1 s), or silence after it."""
    total = max(1, int(round(float(length_ms) * sr / 1000.0)))
    if len(y) > total:
        y = y[:total].copy()
        n = max(1, min(int(total * 0.1), int(sr)))
        y[-n:] *= np.linspace(1.0, 0.0, n, dtype=np.float32)[:, None]
    elif len(y) < total:
        y = np.pad(y, ((0, total - len(y)), (0, 0)))
    return y


BURIED_DB = 24.0      # this far under the loudest second ...
BURIED_SHARE = 0.5    # ... for this share of the length: the result is mostly not heard


def level_buried(y: np.ndarray, sr: float) -> List[str]:
    """The result loud for a moment and far quieter for most of its length (a hit, then what follows it
    20-40 dB under: at the output loudness it is hardly heard). Measured on the result alone: its level
    in 1 s windows (every 0.5 s) against its loudest window; the last second (its own end) left out. Said
    when more than BURIED_SHARE of it sits BURIED_DB under, with where that starts."""
    mono = np.mean(y, axis=1) if y.ndim == 2 else y
    win, hop = int(sr), max(1, int(sr // 2))
    if mono.shape[0] < 4 * win:
        return []
    starts = np.arange(0, mono.shape[0] - win - win + 1, hop)   # the last second left out
    level = np.array([10 * np.log10(np.mean(mono[a:a + win].astype(np.float64) ** 2) + 1e-12) for a in starts])
    loudest = float(level.max())
    under = level < loudest - BURIED_DB
    share = float(np.mean(under))
    if share <= BURIED_SHARE:
        return []
    first = int(np.argmax(under))
    at, top = starts[first] / sr, starts[int(np.argmax(level))] / sr
    return [f"{LEVEL_NOTE}{share:.0%} of the result sits more than {BURIED_DB:.0f} dB under its loudest second "
            f"({top:.1f} s), from {at:.1f} s on (median {loudest - float(np.median(level[under])):.0f} dB under): "
            "after the loud moment it is hardly heard"]


LEVEL_NOTE = "level: "   # what every level note starts with: send_buffer_process refuses a recipe on them
FALL_DB = 20.0        # a fall this deep ...
FALL_MS = 150.0       # ... this fast, from near the loud level, is heard as a cut
HOLE_MS = 400.0       # and the level stays down at least this long after it
FALL_MAX = 3          # more falls than this are the music's own rhythm: nothing said


def level_falls(y: np.ndarray, sr: float) -> List[str]:
    """The sudden falls of the result's level: a ring cut, a layer ending before the next arrives. The result
    alone is measured (its short-term level, 50 ms windows), nothing compared with a source. A fall counts when it
    starts within 12 dB of the loud level (the 90th percentile), drops FALL_DB within FALL_MS, stays down
    HOLE_MS, and is not in the last second (the sound's own end). Up to FALL_MAX falls are said; more are the
    music's rhythm (hits with silence between), so none is."""
    hop = max(1, int(sr * 0.025))
    win = 2 * hop
    mono = np.mean(y, axis=1) if y.ndim == 2 else y
    if mono.shape[0] < sr * 2:
        return []
    n = 1 + (mono.shape[0] - win) // hop
    frames = np.lib.stride_tricks.as_strided(mono, shape=(n, win), strides=(mono.strides[0] * hop, mono.strides[0]))
    level = 10 * np.log10(np.mean(frames.astype(np.float64) ** 2, axis=1) + 1e-12)
    loud = float(np.percentile(level, 90))
    reach, hold = max(1, int(round(FALL_MS / 25))), max(1, int(round(HOLE_MS / 25)))
    end = n - int(round(1000 / 25))
    falls, i = [], 0
    while i < end - reach - hold:
        before = level[i]
        if before >= loud - 12:
            after = level[i + reach:i + reach + hold]
            if before - float(np.max(after)) >= FALL_DB:
                step = i + int(np.argmin(np.diff(level[i:i + reach + 1])))   # the steepest moment of the fall
                falls.append(((step + 1) * 25.0 / 1000, before - float(np.median(after)),
                              _hole_ms(level, i + reach, before - FALL_DB)))
                i += reach + hold
                continue
        i += 1
    falls = [f for f in falls if not _painted_silence(f[0] * 1000.0, f[2])]
    if not falls or len(falls) > FALL_MAX:
        return []
    return [f"{LEVEL_NOTE}the level falls {db:.0f} dB in {FALL_MS:.0f} ms at {at:.2f} s and stays down {hole / 1000:.1f} s: "
            "heard as a cut (a ring cut short, a layer that stops before the next arrives)" for at, db, hole in falls]


def _painted_silence(at_ms: float, hole_ms: float) -> bool:
    """Whether the user's masks are all out over the hole: the silence is theirs, not a cut."""
    try:
        import audio_mask
        return audio_mask.all_out(at_ms, at_ms + max(hole_ms, 50.0))
    except Exception:  # noqa: BLE001 - no masks module or none set: nothing is theirs
        return False


def _hole_ms(level: np.ndarray, start: int, under: float) -> float:
    """How long the level stays under `under` from frame `start`, in ms."""
    j = start
    while j < level.shape[0] and level[j] < under:
        j += 1
    return (j - start) * 25.0


def start_chances(p: Dict[str, Any]) -> None:
    """Every run takes its chances afresh from p's seed and variation and the recipe's seed
    (set_seed): audio_core's generator (audio_compose.rng(p), granulate, freeze, a random search)
    and, for code that uses them anyway, numpy's and Python's own. Nothing of an earlier run leaks
    into the next: the same values give the same sound, another variation another one."""
    import random
    import audio_core
    audio_core.start_chances(p)
    key = audio_core.seeds(p) + [abs(int(p.get("variation", 1) or 0))]
    state = int(np.random.SeedSequence(key).generate_state(1)[0])
    np.random.seed(state)
    random.seed(state)


_finish_mark = [0]   # audio_engines.FINISHED when process was called: a Sound it returns unfinished is finished


def _resident_bytes() -> int:
    """The worker's memory in use now (resident), 0 when it cannot be read."""
    try:
        if sys.platform == "darwin":
            import ctypes
            if "lib" not in _proc:
                _proc["lib"] = ctypes.CDLL("/usr/lib/libproc.dylib")
            buf = (ctypes.c_uint64 * 12)()   # proc_taskinfo: virtual size, resident size, ...
            if _proc["lib"].proc_pidinfo(os.getpid(), 4, ctypes.c_uint64(0), buf, ctypes.sizeof(buf)) > 0:
                return int(buf[1])
            return 0
        with open("/proc/self/statm") as f:
            return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE")
    except Exception:  # noqa: BLE001 — no reading: no watch
        return 0


_proc: Dict[str, Any] = {}
# a recipe running; the memory it reached when stopped (0: not stopped); the most resident memory since the
# last request began (what the runner budgets its workers by); the limit the runner gave (0: memory_limit's own)
_memory = {"running": False, "over": 0, "peak": 0, "limit": 0, "stopped": False}


def memory_limit() -> int:
    """The memory a worker may use while a recipe runs: the runner's share for it (request "memory_limit_gb":
    all workers together within one budget), else BACHMCP_WORKER_MEMORY_GB, else 40% of the computer's."""
    if _memory["limit"] > 0:
        return int(_memory["limit"])
    try:
        return int(float(os.environ["BACHMCP_WORKER_MEMORY_GB"]) * 2 ** 30)
    except (KeyError, ValueError):
        pass
    try:
        return int(os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") * 0.4)
    except (ValueError, OSError):
        return 0


def give_back_memory() -> None:
    """Freed memory returned to the system. The allocator keeps what numpy and the plugins free for itself, so
    a worker used to stay at its highest point for good (2026-12-08: 1.6 GB resident after one 62 s STFT was
    freed, 0.07 GB after this; several workers each holding their peak made ~90 GB)."""
    import gc
    gc.collect()
    _relieve()


def _relieve() -> None:
    """The allocator's free pages returned to the system (safe from any thread)."""
    try:
        import ctypes
        if sys.platform == "darwin":
            if "system" not in _proc:
                _proc["system"] = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
            _proc["system"].malloc_zone_pressure_relief(None, ctypes.c_size_t(0))
        elif sys.platform.startswith("linux"):
            ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:  # noqa: BLE001 — nothing to give back with: the memory stays with the worker
        pass


def _watch_memory(limit: int, every: float = 0.2) -> None:
    """While a recipe runs, its memory: past limit, the recipe is stopped where it is (KeyboardInterrupt in the
    main thread, which call turns into an error naming its line) instead of growing until the system kills the
    worker (2026-12-06: a chain of 40 effects on every event grew for 8 minutes, then 'the worker ended')."""
    import _thread
    while True:
        time.sleep(every)
        used = _resident_bytes()
        _memory["peak"] = max(_memory["peak"], used)
        if _memory["running"] and not _memory["over"]:
            limit = memory_limit()
            if used > limit:   # what is only freed, not in use, first
                _relieve()
                used = _resident_bytes()
            if used > limit:
                _memory["over"] = used
                _memory["stopped"] = True   # this request: a failure it answers is the memory's (the runner may retry)
                _thread.interrupt_main()


def start_memory_watch() -> None:
    limit = memory_limit()
    if limit > 0 and _resident_bytes() > 0:
        import threading
        threading.Thread(target=_watch_memory, args=(limit,), name="bach-memory", daemon=True).start()


def _take_memory_limit(request: Any) -> None:
    """The runner's share of the memory budget for this worker, when the request carries one."""
    try:
        gb = float((request or {}).get("memory_limit_gb") or 0)
    except (TypeError, ValueError, AttributeError):
        gb = 0.0
    if gb > 0:
        _memory["limit"] = int(gb * 2 ** 30)


def _too_much_memory(exc: BaseException, path: str) -> ProcessError:
    line = _error(exc, path).line if path else None
    gb = _memory["over"] / 2 ** 30
    return ProcessError(f"stopped: the recipe used {gb:.1f} GB of memory and was still growing (limit "
                        f"{memory_limit() / 2 ** 30:.1f} GB)" + (f", at line {line}" if line else "") +
                        ". Something makes sounds without end: a chain applied many times (an fx list read as one "
                        "chain for every event, a treatment inside a loop), a stretch or slow-down repeated, or "
                        "many long sounds kept at once", line)


def call(fn: Callable[..., Any], path: str, x: np.ndarray, sr: float, p: Dict[str, Any]) -> Any:
    _memory["running"], _memory["over"] = True, 0
    try:
        return _call(fn, path, x, sr, p)
    except KeyboardInterrupt as exc:
        if not _memory["over"]:
            raise
        raise _too_much_memory(exc, path) from None
    finally:
        _memory["running"] = False
        give_back_memory()   # what the recipe freed, back before the next option or measure


def _call(fn: Callable[..., Any], path: str, x: np.ndarray, sr: float, p: Dict[str, Any]) -> Any:
    start_chances(p)
    if "audio_engines" in sys.modules:
        _finish_mark[0] = sys.modules["audio_engines"].FINISHED[0]
    if "audio_compose" in sys.modules:   # each run takes its roles' units from the first again
        sys.modules["audio_compose"].start_run()
    try:
        return fn(x, int(round(sr)), dict(p))   # a whole number: int(n * k) + sr stays a valid index
    except ProcessError:
        raise
    except Exception as exc:  # noqa: BLE001 — the model's code, any error
        raise _error(exc, path) from None


def _source(source: str, target: str) -> Tuple[np.ndarray, float]:
    """The samples of the source memory and its rate; no memory (or one without a rate): no frames,
    at the test rate. Never the rate of what the target holds: a result at another rate would
    otherwise stick to every later run without a source (target is kept for the callers)."""
    try:
        src = ShmBuffer(source)
        x, sr = src.read(), src.sr
        src.close()
    except NoShmBuffer:
        x, sr = np.zeros((0, 1), dtype=np.float32), 0.0
    return x, sr or TEST_SR


def _base(request: Dict[str, Any]) -> int:
    """The variation of a batch's first option: the declared or set "variation" (0 included, as
    runner._variation reads it), else 1."""
    try:
        return int(float(parameters(request.get("spec"), request.get("values")).get("variation", 1)))
    except (TypeError, ValueError):
        return 1


def roles_taken(manifest: Optional[Dict[str, Any]]) -> Dict[str, List[Any]]:
    """{role: [unit keys]} of the run just made, in the order audio_compose.material gave them (what
    pins must repeat); without material calls recorded, the manifest's order (roles_used)."""
    mod = sys.modules.get("audio_compose")
    found = mod.taken() if mod is not None and hasattr(mod, "taken") else {}
    return {k: list(v) for k, v in found.items() if v} or roles_used(manifest or {})


def _recipe_json(file: str) -> Dict[str, Any]:
    """The recipe's .json (<recipes>/<name>.json, also for its draft), {} when there is none."""
    path = _manifest_path(file)[:-len(".manifest.json")] + ".json"
    try:
        with open(path, encoding="utf-8") as f:
            found = json.load(f)
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def warm(request: Dict[str, Any]) -> Dict[str, Any]:
    """A helper gets ready while option 1 renders on the instance's own worker (runner._explore, a cold batch:
    a patch reopened): the instance's databases opened, the words model and each database's tagger loaded, so
    that its first option starts at once when option 1 is done. Nothing rendered, nothing said."""
    set_scope(request)
    import audio_compose  # noqa: F401 - the library, loaded
    import audio_corpus
    from bach_mcp.audio_processing import mirror
    for c in audio_corpus.corpora():
        try:
            c._words("a sound")   # the words model (CLAP's text side)
            name = (c.analysis() or {}).get("tagger")
            if name and name != "none":
                mirror._model("tagger", name, [])
        except Exception:  # noqa: BLE001 - not ready here: the option makes it ready itself
            continue
    return {"ok": True}


def unit_places(request: Dict[str, Any]) -> Dict[str, Any]:
    """Where each of the recipe's chosen units ("units" of its material roles) is: {"ok", "places": {role: {key:
    place}}} (audio_corpus.place_of), what the runner keeps in the recipe's .json ("unit_places") so that a
    recipe reloads when ids change or the preview cache lets a file go. The places known ("places") are kept;
    a new key is placed by the last render's manifest (what that render really played), else by the database
    now (the keys of a recipe just made are the databases' now). A key found nowhere has none (said, not an
    error: chosen_units then plays the others)."""
    set_scope(request)
    import audio_corpus
    roles = _recipe_json(request["file"]).get("materials") or {}
    known = request.get("places") or {}
    try:
        with open(_manifest_path(request["file"]), encoding="utf-8") as f:
            manifest = json.load(f)
    except (OSError, ValueError):
        manifest = {}
    played = {str(src.get("unit")): src for p in (manifest.get("placed") or []) for src in (p.get("sources") or [])
              if isinstance(src, dict) and src.get("unit") is not None and src.get("path")}
    places: Dict[str, Dict[str, Any]] = {}
    unplaced: List[str] = []
    for role, spec in roles.items():
        keys = [str(k) for k in (spec.get("units") or [])] if isinstance(spec, dict) else []
        if not keys:
            continue
        mine = {}
        for k in keys:
            place = (known.get(role) or {}).get(k)
            if not place and k in played:
                src = played[k]
                place = {"path": src["path"], "level": src.get("level") or "file",
                         "start_ms": round(float(src.get("start_ms") or 0.0), 3), "end_ms": round(float(src.get("end_ms") or 0.0), 3)}
                stem = os.path.splitext(os.path.basename(src["path"]))[0]
                if stem.isdigit() and os.path.basename(os.path.dirname(src["path"])) == "previews":
                    place["freesound"] = int(stem)
            if not place:
                try:
                    import audio_compose
                    place = audio_corpus.place_of(audio_corpus.unit(audio_compose.unit_key(k)))
                except Exception:  # noqa: BLE001 - not in the databases now: no place
                    place = None
            if place:
                mine[k] = place
            else:
                unplaced.append(f"{role} {k}")
        places[role] = mine
    return {"ok": True, "places": places, "unplaced": unplaced}


def set_materials(request: Dict[str, Any]) -> None:
    """The recipe's material roles (the request's, else its .json's) and the units chosen for them,
    for audio_compose.material."""
    roles = request.get("materials")
    if roles is None:
        roles = _recipe_json(request["file"]).get("materials") or {}
    layers = request.get("layers")
    if layers is None:
        layers = _recipe_json(request["file"]).get("layers") or {}
    if roles or layers or "audio_compose" in sys.modules:
        import audio_compose
        places = _recipe_json(request["file"]).get("unit_places") if request.get("file") else None
        audio_compose.set_materials(roles, request.get("pins"), places if isinstance(places, dict) else None)
        audio_compose.set_layers(layers)


def set_batch(request: Dict[str, Any]) -> None:
    """The option of a batch the request is (audio_compose.set_batch); none: a single run."""
    if "audio_compose" in sys.modules or request.get("options"):
        import audio_compose
        audio_compose.set_batch(int(request.get("option") or 1), int(request.get("options") or 1),
                                float(request.get("variety", 1.0)), request.get("base"), request.get("kept"))


def set_seed(request: Dict[str, Any]) -> None:
    """The recipe's own seed (the request's "seed", else its .json's; none: 0), for its chances."""
    import audio_core
    seed = request.get("seed")
    if seed is None:
        seed = _recipe_json(request["file"]).get("seed", 0)
    try:
        audio_core.set_recipe_seed(seed)
    except (TypeError, ValueError):
        audio_core.set_recipe_seed(0)


def set_scope(request: Dict[str, Any]) -> None:
    """The instance's soundfile_sources (which databases, which folders of them), when the request says them."""
    if "scope" in request:
        import audio_corpus
        audio_corpus.set_scope(request["scope"])
        try:
            CHANNELS[0] = min(MAX_CHANNELS, max(1, int((request["scope"] or {}).get("channels") or 2)))
        except (TypeError, ValueError):
            CHANNELS[0] = 2
        if "audio_compose" in sys.modules or CHANNELS[0] != 2:   # a Canvas made with no count takes it
            import audio_compose
            audio_compose.CHANNELS[0] = CHANNELS[0]
        try:
            limit = float((request["scope"] or {}).get("placed_limit", 600.0))
        except (TypeError, ValueError):
            limit = 600.0
        if "audio_compose" in sys.modules or limit != 600.0:   # placed_time_limit: seconds placed per option
            import audio_compose
            audio_compose.PLACED_LIMIT[0] = max(0.0, limit)
        try:   # material_repeat / repeat_consecutive: -1 the model's, else enforced on every role
            import audio_sources
            audio_sources.set_enforced((request["scope"] or {}).get("repeat"), (request["scope"] or {}).get("consecutive"))
        except ImportError:
            pass
        if "audio_space" in sys.modules:   # a layout a recipe set is its own run's
            sys.modules["audio_space"].set_layout(None)
        if "audio_compose" in sys.modules or (request["scope"] or {}).get("become") is False:
            import audio_compose
            audio_compose.set_become((request["scope"] or {}).get("become", True))
        import audio_plugins   # the user's own plugins: only with allow_vst 1
        audio_plugins.configure(bool((request["scope"] or {}).get("allow_vst")), audio_corpus._playground_folder())
        import audio_treat   # every stretch and pitch shift: the instance's rubber_band_model
        audio_treat.set_rubber_band((request["scope"] or {}).get("rubber_band"))
        import audio_ext   # the user's extensions the server found ready, and the instance's extension_use
        audio_ext.configure((request["scope"] or {}).get("extensions"), (request["scope"] or {}).get("extension_use"))
        masks = (request["scope"] or {}).get("masks")
        if masks or "audio_mask" in sys.modules:   # the user's masks: ac.mask("<name>")
            import audio_mask
            try:
                audio_mask.set_masks(masks)
            except audio_mask.MaskError as exc:   # a wrong mask stops the run: it is the user's contract
                audio_mask.set_masks(None)
                raise ProcessError(f"{exc} (the instance's masks: [bachmcp.shmdict], or its recipe's .json)") from None
        RUN_LENGTH[0] = run_length(request["scope"] or {})


RUN_LENGTH: List[Optional[float]] = [None]   # this run's length in ms (run_length), None: the recipe's


def run_length(scope: Dict[str, Any]) -> Optional[float]:
    """How long every result of the run lasts, in ms: the length_ms setting when set (above 0), else the
    longest of the instance's masks, else None (the recipe decides)."""
    try:
        said = float(scope.get("length_ms") or 0.0)
    except (TypeError, ValueError):
        said = 0.0
    RUN_LENGTH_SAID[0] = said > 0
    if said > 0:
        return said
    if scope.get("masks") and "audio_mask" in sys.modules:
        span = sys.modules["audio_mask"].length_ms()
        return span if span and span > 0 else None
    return None


def _output_lufs() -> Optional[float]:
    """The loudness every result ends at (ae.level: the limiter presses at most 6 dB to reach it, no peak
    over -1 dBFS): -16 LUFS; the environment's BACH_MCP_OUTPUT_LUFS another number, or "off" (the result
    as the recipe made it, options then brought to option 1's loudness)."""
    said = os.environ.get("BACH_MCP_OUTPUT_LUFS", "").strip().lower()
    if said in ("off", "none", "0"):
        return None
    try:
        return float(said) if said else OUTPUT_LUFS
    except ValueError:
        return OUTPUT_LUFS


OUTPUT_LUFS = -16.0


def master_level(y: np.ndarray, sr: float) -> Tuple[np.ndarray, Optional[Dict[str, float]]]:
    """y at _output_lufs (ae.level), and what was done ({"lufs": before, "to": after}), or None (off, silent)."""
    lufs = _output_lufs()
    if lufs is None or not len(y) or not np.any(y):
        return y, None
    import audio_engines
    import audio_treat
    before = audio_treat.loudness(y, sr)
    if not np.isfinite(before) or before < -90.0:
        return y, None
    out = audio_engines.level(y, sr, lufs)
    return out, {"lufs": round(float(before), 1), "to": round(float(audio_treat.loudness(out, sr)), 1)}


LEVEL_PEAK_DB = -1.0   # options brought to option 1's loudness never peak over this
LEVEL_MOST_DB = 24.0   # ... nor move by more than this
_levels: Dict[tuple, float] = {}   # a batch's option 1 loudness, by (target, recipe, base)


def _batch_key(request: Dict[str, Any]) -> tuple:
    return (request.get("target"), os.path.basename(str(request.get("file") or "")), int(request.get("base") or 0))


def _member_one(target: Optional[str]) -> Optional[Tuple[np.ndarray, float]]:
    """What <target>.1 holds (option 1 of the batch, once written), or what a plain target holds, or None."""
    if not target:
        return None
    try:
        if is_plain(target):
            plain = ShmBuffer(target)
            y, rate = plain.read(), plain.sr
            plain.close()
            return (y, rate) if len(y) else None
        poly = PShmBuffer(target)
        if not len(poly):
            return None
        member = ShmBuffer(poly.member(1))
        y, rate = member.read(), member.sr
        member.close()
        return (y, rate) if len(y) else None
    except Exception:  # noqa: BLE001 — no memory to read: not matched
        return None


def level_match(y: np.ndarray, sr: float, request: Dict[str, Any],
                reference: Optional[Tuple[np.ndarray, float]] = None) -> Tuple[np.ndarray, Optional[float]]:
    """An option of a batch at option 1's loudness, so that options are heard against each other at the same
    level (louder sounds better): option 1 is kept as the recipe made it and remembered; option k is brought
    to it (reference: option 1's samples and rate; else the one remembered, else what <target>.1 holds), its
    peak never over LEVEL_PEAK_DB. (y, the gain in dB, or None when nothing was done)."""
    option, options = int(request.get("option") or 1), int(request.get("options") or 1)
    if options <= 1 or request.get("no_level") or os.environ.get("BACH_MCP_LEVEL_MATCH", "1") == "0":
        # 0: options as the recipe made them; no_level: an explored version, brought to level when placed
        return y, None
    import audio_treat
    key = _batch_key(request)
    if option == 1:
        if len(y):
            _levels[key] = audio_treat.loudness(y, sr)
            if len(_levels) > 64:
                _levels.pop(next(iter(_levels)))
        return y, None
    if reference is None and key not in _levels:
        reference = _member_one(request.get("target"))
    want = audio_treat.loudness(reference[0], reference[1]) if reference is not None else _levels.get(key)
    if want is None or not np.isfinite(want) or not len(y):
        return y, None
    have = audio_treat.loudness(y, sr)
    peak = float(np.max(np.abs(y)))
    if not np.isfinite(have) or have < -90.0 or peak <= 0:
        return y, None
    gain = float(np.clip(want - have, -LEVEL_MOST_DB, LEVEL_MOST_DB))
    gain = min(gain, LEVEL_PEAK_DB - 20.0 * np.log10(peak))
    if abs(gain) < 0.1:
        return y, None
    return (y * np.float32(10.0 ** (gain / 20.0))).astype(np.float32), round(gain, 2)


def option_values(request: Dict[str, Any], path: str, p: Dict[str, Any], option: int) -> Dict[str, Any]:
    """What option `option` (2 ..) of a run sets over the panel's values: the recipe's spread, then a quality
    point of its own and its plan (recipe_spec.option_values). The request's spread, qualities and plans (the
    listen test's), else the recipe's .json."""
    from bach_mcp.audio_processing import recipe_spec
    import audio_core
    about = None

    def recipe() -> Dict[str, Any]:
        nonlocal about
        if about is None:
            about = _recipe_json(path)
        return about

    spec = request.get("spec") or {}
    options = int(request.get("options") or 0)
    seeds = audio_core.seeds(p)
    out: Dict[str, Any] = {}
    spread = request["spread"] if "spread" in request else recipe().get("spread")
    if spread:
        out.update(recipe_spec.spread_values(spread, spec, p, option, seeds, options))
    qualities = request["qualities"] if "qualities" in request else recipe().get("qualities")
    plans = request["plans"] if "plans" in request else recipe().get("plans")
    if qualities and plans:   # the listen test's qualities hold the panel plan's own too: only the shared ones here
        own = {q for plan in plans if isinstance(plan, dict)
               for q, v in (plan.get("qualities") or {}).items() if isinstance(v, dict)}
        qualities = {q: v for q, v in qualities.items() if q not in own}
    try:
        qualities = recipe_spec.qualities_of({"qualities": qualities}, spec) if qualities else {}
    except recipe_spec.SpecError:
        qualities = {}
    plans = [q for q in plans or [] if isinstance(q, dict) and q.get("name")]
    out.update(recipe_spec.option_values(qualities, plans, spec, {**p, **out}, option, seeds, options))
    return out


REPEAT_MOST = 6     # a layer's sound heard this often or more ...
REPEAT_OVER = 3.0   # ... and this many times its layer's average: one sound stands out, heard as the same one


def repeat_notes(repeats: Optional[Dict[str, Dict[str, int]]]) -> List[str]:
    """A warning for each layer where one sound comes back far more than the others (a voice's label or
    source with too few sounds: every event that names it plays the same one)."""
    out = []
    for layer, r in (repeats or {}).items():
        events, sounds, most = int(r.get("events") or 0), int(r.get("sounds") or 0), int(r.get("most") or 0)
        if sounds and most >= REPEAT_MOST and most >= REPEAT_OVER * events / sounds:
            out.append(f"repeats: {layer}: one sound comes back {most} times in {events} events ({sounds} sounds, "
                       f"~{events / sounds:.1f} each): a label or source of its voice with too few sounds; "
                       "give it more (a wider search, classes \"each\") or fewer events that name it")
    return out


_last_values: Dict[str, Any] = {}   # the parameters the last _process ran with (its plan among them)


def _process(request: Dict[str, Any], x: np.ndarray, sr: float,
             variation: Optional[int] = None,
             reference: Optional[Tuple[np.ndarray, float]] = None) -> Tuple[np.ndarray, float, List[str], float]:
    """The file's process on x: (result, its rate, warnings, ms it took), at the output loudness
    (master_level); with that off, an option of a batch comes at option 1's loudness (level_match;
    reference: option 1's samples and rate when known)."""
    path = request["file"]
    set_scope(request)
    if request.get("originals") or "audio_corpus" in sys.modules:   # write: Freesound originals, not previews
        import audio_corpus
        audio_corpus.set_originals(request.get("originals"))
    set_materials(request)
    set_batch(request)
    set_seed(request)
    fn = load(path)
    start = time.perf_counter()
    p = parameters(request.get("spec"), request.get("values"))
    if request.get("variation") is not None:
        p["variation"] = int(request["variation"])
    if variation is not None:
        p["variation"] = variation
    option = int(request.get("option") or 1)
    if option > 1 and not request.get("no_spread"):   # options differ by more than material: plan, qualities, spread
        held = set(request.get("held") or [])   # what the user moved on the panel: every option keeps it
        p.update({k: v for k, v in option_values(request, path, p, option).items() if k not in held})
    if RUN_LENGTH[0] is not None:   # a fixed length (length_ms setting, or the masks'): the code reads it here
        p["length_ms"] = RUN_LENGTH[0]
    _last_values.clear()   # what this run runs with, also when it fails (a failing plan is named by it)
    _last_values.update(p)
    try:   # the panel's repetition / consecutivity dials: every role's sources moved by them (0.5: as written)
        import audio_sources
        audio_sources.set_dials(p.get("repetition"), p.get("consecutivity"))
    except ImportError:
        pass
    y, out_sr, warnings = output(call(fn, path, x, sr, p), sr, RUN_LENGTH[0])
    if "audio_compose" in sys.modules:   # the instance's use: what it could not place
        warnings += sys.modules["audio_compose"].placed_notes()
        warnings += sys.modules["audio_compose"].sources_notes(_made)   # each role's "sources": asked, placed, widened
        warnings += sys.modules["audio_compose"].measure_notes()   # order_by, tune_to ...: units without the value
    warnings += repeat_notes(_made.get("repeats"))
    if "audio_ext" in sys.modules:   # which extension did a core job, which failed and what stood in for it
        warnings += sys.modules["audio_ext"].notes()
    y, leveled = master_level(y, out_sr)   # every result at one loudness, the limiter once: options alike
    if leveled is not None and _made:
        _made["output_level"] = leveled
    if leveled is None:
        y, gain = level_match(y, out_sr, request, reference)
        if gain is not None and _made:
            _made["level_matched_db"] = gain   # brought to option 1's loudness
    millis = (time.perf_counter() - start) * 1000.0
    if len(x) == 0 and not uses_corpus(path):
        warnings.insert(0, f"no sound in {request['source']}: the code got 0 frames")
    if _made:
        _made["values"] = p
    return y, out_sr, warnings, millis


def _manifest_path(file: str) -> str:
    """<recipes>/<name>.manifest.json for <name>.py, or for its draft (in the scratch folder)."""
    from bach_mcp.utilities import scratch
    return os.path.splitext(scratch.final(file))[0] + ".manifest.json"


def _keep_manifest(file: str, manifest: Dict[str, Any]) -> None:
    """What the result now in the target is made of, next to the file (none: the old one goes)."""
    path = _manifest_path(file)
    try:
        if manifest:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(manifest, f, indent=1, default=str)
        elif os.path.exists(path):
            os.remove(path)
    except OSError:
        pass


MADE_OF_NAMES = 10   # the files the answer names (by role), at most


def _made_of(manifest: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """{"sounds", "units", "files", "names"}: how many, and the files by name ("<role>: <folder/file>", or
    the file alone when it was taken by find), so that the model reads which sounds went in."""
    if not manifest:
        return None
    units = {s.get("unit") for p in manifest.get("placed", []) for s in p.get("sources", []) if s.get("unit") is not None}
    names: List[str] = []
    for p in manifest.get("placed", []):
        for s in p.get("sources", []):
            if not s.get("path"):
                continue
            short = "/".join([q for q in str(s["path"]).replace("\\", "/").split("/") if q][-2:])
            said = f'{s["role"]}: "{short}"' if s.get("role") else f'"{short}"'
            if said not in names:
                names.append(said)
    credits: List[str] = []   # each Freesound sound's author and license, from search.db: no request
    for path in manifest.get("files", []):
        if "freesound" not in str(path):
            continue
        try:
            import audio_corpus
            info = audio_corpus.freesound_info(path)
        except Exception:  # noqa: BLE001 - a credit line is never worth a failed run
            info = {}
        if info:
            credits.append(f'"{info.get("name")}" by {info.get("username")} ({info.get("license")}, freesound {info.get("id")})')
    return {"sounds": len(manifest.get("placed", [])), "units": len(units), "files": len(manifest.get("files", [])),
            "names": names[:MADE_OF_NAMES], "more": max(0, len(names) - MADE_OF_NAMES), "credits": credits,
            **({"repeats": manifest["repeats"]} if manifest.get("repeats") else {})}


IN_USE_UNITS = 12   # the units of one file the panel lists, at most


def in_use(manifest: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """What one option is made of, for the panel's files and layers tabs: {"files": [{"path", "name",
    "folder", "origin", "database", "freesound", "roles", "layers", "placed", "units", "more_units"}],
    "layers": the manifest's layers, "values": the parameters it ran with}. origin: "freesound" (a Freesound preview or original: who made it,
    its license and page in "freesound"), "database" (a unit of a database: its name in "database") or
    "file" (a sound file read as it is). {"files": [], "layers": {}} when the result says nothing."""
    if not manifest:
        return {"files": [], "layers": {}}
    primary = ""
    files: Dict[str, Dict[str, Any]] = {}
    for placed in manifest.get("placed", []) or []:
        for s in placed.get("sources", []) or []:
            path = s.get("path")
            if not path:
                continue
            f = files.get(path)
            if f is None:
                f = files[path] = {"path": path, "name": os.path.basename(path), "folder": os.path.dirname(path),
                                   "origin": "file", "database": "", "roles": [], "layers": [], "placed": 0,
                                   "units": [], "more_units": 0}
            f["placed"] += 1
            for key, value in (("roles", s.get("role")), ("layers", placed.get("layer"))):
                if value and value not in f[key]:
                    f[key].append(value)
            unit = s.get("unit")
            if unit is None:
                continue
            if isinstance(unit, str) and ":" in unit:
                db = unit.rpartition(":")[0]
            else:
                if not primary:
                    try:
                        import audio_corpus
                        primary = os.path.splitext(os.path.basename(audio_corpus._primary_path()))[0] or "database"
                    except Exception:  # noqa: BLE001 — no database to name: said as such
                        primary = "database"
                db = primary
            f["origin"], f["database"] = "database", f["database"] or db
            said = {"unit": unit, "level": s.get("level", ""), "start_ms": round(float(s.get("start_ms") or 0)),
                    "end_ms": round(float(s.get("end_ms") or 0))}
            try:   # what bachmcp.database.render~ takes: the unit's id in its database file
                import audio_corpus
                found = audio_corpus.unit(unit)
                said["id"], said["database_path"] = int(found.id), str(found.corpus.path)
            except Exception:  # noqa: BLE001 — a unit the database no longer knows: heard as its file part
                pass
            if said in f["units"]:
                continue
            if len(f["units"]) < IN_USE_UNITS:
                f["units"].append(said)
            else:
                f["more_units"] += 1
    for f in files.values():
        if "freesound" not in f["path"]:
            continue
        try:
            import audio_corpus
            info = audio_corpus.freesound_info(f["path"])
        except Exception:  # noqa: BLE001 — Freesound's store unreadable: the path still says it
            info = {}
        if info or f["database"] == "freesound":
            f["origin"], f["freesound"] = "freesound", info
    ran = {k: v for k, v in (manifest.get("values") or {}).items() if isinstance(v, (int, float, str, bool))}
    return {"files": list(files.values()), "layers": dict(manifest.get("layers") or {}),
            **({"values": ran} if ran else {})}   # what this option ran with: its plan, quality point, spread


def _ran(y: np.ndarray, sr: float, warnings: List[str], millis: float, manifest: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return {"ok": True, "ms": round(millis), "frames": int(y.shape[0]), "channels": int(y.shape[1]),
            "sr": sr, "warnings": warnings, **({"made_of": _made_of(manifest)} if manifest else {})}


def _write_plain(target: str, y: np.ndarray, sr: float) -> None:
    """A result into the target when it is a bachmcp.shmbuffer~: it holds one sound (runner.py makes
    one option for it)."""
    plain = ShmBuffer(target)
    plain.write(y, sr=sr)
    plain.close()


def _write(target: str, results: List[Tuple[np.ndarray, float]]) -> None:
    """Each result into <target>.<n> of the pshmbuffer <target>, which ends with exactly that many
    (one run: <target>.1). A bachmcp.shmbuffer~ under the name: the first result into it."""
    if is_plain(target):
        _write_plain(target, *results[0])
        return
    try:
        poly = PShmBuffer(target)
    except NoShmBuffer:
        poly = PShmBuffer.create(target)
    told = False   # the Max object hears the index once per change: told already, no second touch
    while len(poly) > len(results):
        poly.pop()
        told = True
    for n, (y, sr) in enumerate(results, 1):
        if n > len(poly):
            poly.append(y, sr=sr)
            told = True
        else:
            _rewrite(poly, n, y, sr)
            told = False
    if not told:
        poly.touch()


def _rewrite(poly: PShmBuffer, n: int, y: np.ndarray, sr: float) -> None:
    """New samples into member n without telling the index (poly[n].write would, and the caller then
    touches it again: Max wrote each member twice, "python written" twice)."""
    member = ShmBuffer(poly.member(n))
    member.write(y, sr=sr)
    member.close()


def run_variations(request: Dict[str, Any]) -> Dict[str, Any]:
    count = int(request["variations"])
    x, sr = _source(request["source"], request["target"])
    results, warnings, total = [], [], 0.0
    for n in range(1, count + 1):
        option = {**request, "option": n, "options": count, "base": 1}
        y, out_sr, said, millis = _process(option, x, sr, variation=n, reference=results[0] if results else None)
        results.append((y, out_sr))
        warnings += [f"variation {n}: {w}" for w in said]
        total += millis
    _write(request["target"], results)
    _keep_manifest(request["file"], dict(_made))
    y, out_sr = results[0]
    return {**_ran(y, out_sr, warnings, total, dict(_made)), "variations": count}


def roles_used(manifest: Dict[str, Any]) -> Dict[str, List[Any]]:
    """{role: [unit keys]}: the units each material role gave (audio_compose.material), in order."""
    used: Dict[str, List[int]] = {}
    for placed in (manifest or {}).get("placed", []):
        for s in placed.get("sources", []):
            if s.get("role") and s.get("unit") not in used.setdefault(s["role"], []):
                used[s["role"]].append(s["unit"])
    return used


def _write_member(target: str, n: int, y: np.ndarray, sr: float, size: int = 0) -> None:
    """One result into <target>.<n> of the pshmbuffer, which grows to n members if it has fewer; with
    size, members past it are dropped (a batch of size options: runner.py). A bachmcp.shmbuffer~ under
    the name: into it, whichever n."""
    if is_plain(target):
        _write_plain(target, y, sr)
        return
    try:
        poly = PShmBuffer(target)
    except NoShmBuffer:
        poly = PShmBuffer.create(target)
    while len(poly) < n - 1:   # members are numbered without gaps
        poly.append(np.zeros((1, y.shape[1]), dtype=np.float32), sr=sr)
    told = False
    if n > len(poly):
        poly.append(y, sr=sr)   # tells the index
        told = True
    else:
        _rewrite(poly, n, y, sr)
    while size and len(poly) > max(size, n):
        poly.pop()              # tells the index
        told = True
    if not told:
        poly.touch()


def run(request: Dict[str, Any]) -> Dict[str, Any]:
    """One run: the source memory through the file's process, into <target>.1. With "member": n,
    into <target>.<n>, the others kept (with "fresh": the set left with that one only); the answer
    then also says which units each material role gave ("materials")."""
    member = int(request.get("member") or 0)
    if int(request.get("variations") or 1) > 1 and not member:
        return run_variations(request)
    x, sr = _source(request["source"], request["target"])
    y, out_sr, warnings, millis = _process(request, x, sr)
    if member and not request.get("fresh"):
        _write_member(request["target"], member, y, out_sr, int(request.get("size") or 0))
    else:
        _write(request["target"], [(y, out_sr)])
    if request.get("manifest", True):
        _keep_manifest(request["file"], dict(_made))
    answer = _ran(y, out_sr, warnings, millis, dict(_made))
    if member:
        answer.update(member=member, materials=roles_taken(_made), files=list(_made.get("files") or []),
                      in_use=in_use(_made))
    return answer


# ── Exploring: many versions rendered, a few kept (runner.py, the setting explore) ── #
#
# The runner asks its workers (several processes, in parallel) to render versions of a batch into this
# pool, not into the target: each answers a fingerprint (fingerprint()). It then chooses the options to
# keep (explore.choose) and asks the worker that holds each to place it into a member of the target
# (brought to option 1's loudness there). pool_clear drops what is left.

_pool: Dict[str, Dict[int, Dict[str, Any]]] = {}   # batch token -> option -> the version, kept until placed
FINGER_BANDS = 24
FINGER_STEPS = 16


def fingerprint(y: np.ndarray, sr: float, goal: str = "", models: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """What tells versions apart, cheaply: {"silent", "desc": [numbers], "clap": [unit embedding] or None,
    "match": CLAP cosine to the goal or None}. desc: the spectrum's shape (FINGER_BANDS mel bands, mean
    log energy less its mean), the loudness contour (FINGER_STEPS steps, dB under its loudest / 60), how
    dense (onsets a second), how noisy (flatness), how bright (log centroid), how wide (side over mid) and
    how much of it sounds."""
    import librosa
    y = np.asarray(y, dtype=np.float32)
    if y.ndim == 1:
        y = y[:, None]
    if not len(y) or not np.any(y) or float(np.max(np.abs(y))) < 1e-5:
        return {"silent": True, "desc": None, "clap": None, "match": None}
    mono = y.mean(axis=1)
    rate = float(sr)
    if rate > 24000 and len(mono) > 4096:   # half the rate is plenty for these numbers
        mono, rate = librosa.resample(mono, orig_sr=rate, target_sr=22050.0), 22050.0
    if len(mono) < 4096:   # a very short sound: padded, the numbers still made
        mono = np.pad(mono, (0, 4096 - len(mono)))
    mel = librosa.feature.melspectrogram(y=mono, sr=rate, n_fft=2048, hop_length=512, n_mels=FINGER_BANDS)
    logmel = np.log10(mel + 1e-10)
    shape = logmel.mean(axis=1)
    shape = shape - shape.mean()
    rms = librosa.feature.rms(y=mono, frame_length=2048, hop_length=512)[0]
    db = 20.0 * np.log10(rms + 1e-9)
    db = np.clip(db - db.max(), -60.0, 0.0) / 60.0
    steps = np.array([seg.mean() if len(seg) else -1.0 for seg in np.array_split(db, FINGER_STEPS)])
    seconds = len(mono) / rate
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        onsets = librosa.onset.onset_detect(y=mono, sr=rate, hop_length=512)
    flat = float(np.mean(librosa.feature.spectral_flatness(S=mel)))
    centroid = float(np.mean(librosa.feature.spectral_centroid(y=mono, sr=rate, n_fft=2048, hop_length=512)))
    if y.shape[1] >= 2:
        mid, side = (y[:, 0] + y[:, 1]) / 2, (y[:, 0] - y[:, 1]) / 2
        width = float(np.sqrt(np.mean(side ** 2)) / (np.sqrt(np.mean(mid ** 2)) + 1e-9))
    else:
        width = 0.0
    active = float(np.mean(db > -40.0 / 60.0))
    desc = list(map(float, shape)) + list(map(float, steps)) + [
        float(np.log1p(len(onsets) / max(seconds, 1e-3))), flat, float(np.log2(max(centroid, 20.0))),
        min(width, 2.0), active]
    out: Dict[str, Any] = {"silent": False, "desc": desc, "clap": None, "match": None}
    if models and models.get("clap"):
        found = _clap_embedding(y, sr, models)
        if not isinstance(found, str):
            clap, e = found
            out["clap"] = [float(v) for v in e]
            if goal.strip():
                out["match"] = float(e @ np.asarray(clap.embed_text(goal.strip()[:300]), dtype=np.float64))
    return out


def explore(request: Dict[str, Any]) -> Dict[str, Any]:
    """One version of a batch into the pool (request "token"), not into the target, at no level match:
    answers its fingerprint, the units its roles gave and what run answers (no member written)."""
    x, sr = _source(request["source"], request["target"])
    import audio_compose
    shared = request.get("shared")
    if shared and os.path.isfile(shared):   # what the instance's own worker tried for option 1: not tried again
        stamp = os.stat(shared).st_mtime_ns
        if _shared_in.get(shared) != stamp:
            audio_compose.share_in(shared)
            _shared_in[shared] = stamp
    before = audio_compose.AUDITION_WORKERS, audio_compose.AUDITION_SECONDS
    audio_compose.AUDITION_WORKERS = 1   # the versions already run in parallel processes: one thread each
    if shared:
        audio_compose.AUDITION_SECONDS = 0.0   # only what was tried already: a helper does not audition again
    try:
        y, out_sr, warnings_, millis = _process({**request, "no_level": True}, x, sr)
    finally:
        audio_compose.AUDITION_WORKERS, audio_compose.AUDITION_SECONDS = before
    manifest = dict(_made)
    token, option = str(request["token"]), int(request.get("option") or 1)
    _pool.setdefault(token, {})[option] = {"y": y, "sr": out_sr, "warnings": warnings_, "ms": millis,
                                           "manifest": manifest}
    for old in [t for t in _pool if t != token]:   # one batch's pool at a time
        del _pool[old]
    answer = _ran(y, out_sr, warnings_, millis, manifest)
    try:
        found = fingerprint(y, out_sr, request.get("goal") or "", request.get("models")) \
            if request.get("fingerprint", True) else None
    except Exception as exc:  # noqa: BLE001 - a version is never lost for its fingerprint
        found = {"silent": False, "desc": None, "clap": None, "match": None, "error": _why(exc)}
    answer.update(option=option, materials=roles_taken(manifest), files=list(manifest.get("files") or []),
                  fingerprint=found, silent=_silent(y), plan=_last_values.get("plan"))
    return answer


def place(request: Dict[str, Any]) -> Dict[str, Any]:
    """A version of the pool ("token", "option") into <target>.<member> (the set cut to "size"), brought
    to option 1's loudness (what <target>.1 holds); answers as run does for a member."""
    kept = (_pool.get(str(request["token"])) or {}).get(int(request["option"]))
    if kept is None:
        return {"ok": False, "error": f"version {request['option']} is not in this worker's pool"}
    member, size = int(request["member"]), int(request.get("size") or 0)
    y, gain = kept["y"], None
    if member > 1 and _output_lufs() is None:   # else at the output loudness already (master_level)
        y, gain = level_match(y, kept["sr"], {"option": member, "options": max(size, member),
                                              "target": request["target"]}, _member_one(request["target"]))
    _write_member(request["target"], member, y, kept["sr"], size)
    manifest = dict(kept["manifest"])
    if gain is not None:
        manifest["level_matched_db"] = gain
    answer = _ran(y, kept["sr"], kept["warnings"], kept["ms"], manifest)
    answer.update(member=member, materials=roles_taken(manifest), files=list(manifest.get("files") or []),
                  in_use=in_use(manifest))
    return answer


_shared_in: Dict[str, int] = {}   # share files loaded, by their date


def share_out(request: Dict[str, Any]) -> Dict[str, Any]:
    """This worker's tried candidates and chosen ways into request["path"] (audio_compose.share_out), for
    the helpers of an explored run."""
    if "audio_compose" not in sys.modules:
        return {"ok": True, "shared": 0}
    import audio_compose
    return {"ok": True, "shared": audio_compose.share_out(request["path"])}


def pool_clear(request: Dict[str, Any]) -> Dict[str, Any]:
    _pool.clear()
    return {"ok": True}


def member_fingerprint(request: Dict[str, Any]) -> Dict[str, Any]:
    """The fingerprint of what <target>.1 holds (option 1, written by a run or a commit)."""
    found = _member_one(request.get("target"))
    if found is None:
        return {"ok": False, "error": "nothing in the target's first member"}
    return {"ok": True, "fingerprint": fingerprint(found[0], found[1], request.get("goal") or "", request.get("models"))}


def candidates(request: Dict[str, Any]) -> Dict[str, Any]:
    """A material role's candidates as points of its space (recipe_spec.placed: each channel 0..1 and the
    descriptors), with their files: {"file", "role", "parent": unit id or none, "scope"}. With a
    parent, the units directly inside that unit (a level down) instead of the role's search."""
    import audio_compose
    import audio_corpus
    from bach_mcp.audio_processing import recipe_spec
    if "scope" in request:
        audio_corpus.set_scope(request["scope"])
    set_materials(request)
    role = str(request["role"])
    try:
        spec = audio_compose._role(role)
    except KeyError as exc:
        return {"ok": False, "error": str(exc.args[0])}
    try:
        columns = {k for c in audio_corpus.corpora(spec.get("from")) for k in c.columns}
    except audio_corpus.CorpusError as exc:
        return {"ok": False, "error": str(exc)}
    show = recipe_spec.show_of(spec, columns)
    fields = list(dict.fromkeys(show.values()))
    parent = request.get("parent")
    about = None
    if parent:
        unit = audio_corpus.unit(audio_compose.unit_key(parent))
        units = unit.children(fields=fields)
        if any(u.level != "grid" for u in units):   # the grid's slices only when nothing else is inside
            units = [u for u in units if u.level != "grid"]
        about = {"unit": unit.key, "name": unit.name, "level": unit.level, "start_ms": round(unit.start_ms),
                 "end_ms": round(unit.end_ms)}
    elif request.get("free"):   # the panel's use only tab: every sound the role could take, whatever was chosen
        with audio_corpus.only_paths(None):
            units = audio_compose.candidates(role, fields=fields, own_only=False)
    else:
        units = audio_compose.candidates(role, fields=fields)
    return {"ok": True, "role": role, "parent": about, "show": show, "units": recipe_spec.placed(units, show)}


LOOK_SHOWN = 12   # a look shows each role's first so many candidates
LOOK_MEASURES = ("pitched", "pitch", "pitch_std", "centroid_mean", "attack_ms", "sustain_ms", "lufs",
                 "roughness_mean", "onset_density")   # every candidate's, with what the role's where/rank name


def look(request: Dict[str, Any]) -> Dict[str, Any]:
    """The model's look before it composes (send_buffer_process with the materials alone): each role's first
    LOOK_SHOWN candidates as the run would find them (Freesound searched before, by the runner), with their
    measures, their closeness to the words and which other candidate each sounds closest to (CLAP's sound
    space), so the model chooses what goes together. {"file", "materials", "roles": [names], "scope"}."""
    import audio_compose
    import audio_corpus
    if "scope" in request:
        audio_corpus.set_scope(request["scope"])
    set_materials({"file": request.get("file") or "", "materials": request.get("materials") or {}, "layers": {}})
    out: Dict[str, Any] = {}
    for role in request.get("roles") or list((request.get("materials") or {}).keys()):
        try:
            spec = audio_compose._role(role)
            columns = {k for c in audio_corpus.corpora(spec.get("from")) for k in c.columns}
            made = audio_compose.class_keys(spec)   # the role's class measures: made after its search
            keys = [k for k in dict.fromkeys(list(LOOK_MEASURES) + audio_compose.role_measures(spec)) if k in columns]
            keys = list(dict.fromkeys(keys + [k for k in made if k in ("class", "class_clarity")]
                                      + [k for k in audio_compose.role_measures(spec) if k in made]))
            found = audio_compose.candidates(role, fields=[k for k in keys if k not in made])
        except (audio_corpus.CorpusError, KeyError, ValueError) as exc:
            out[role] = {"error": str(exc.args[0] if exc.args else exc)}
            continue
        shown = found[:LOOK_SHOWN]
        near: List[Optional[tuple]] = [None] * len(shown)
        try:
            vectors = audio_corpus.own_vectors(shown)
            have = [i for i, u in enumerate(shown) if vectors.get(u.key) is not None]
            if len(have) > 1:
                m = np.stack([np.asarray(vectors[shown[i].key], dtype=np.float64) for i in have])
                m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)
                cos = m @ m.T
                np.fill_diagonal(cos, -2.0)
                for row, i in enumerate(have):
                    j = int(np.argmax(cos[row]))
                    near[i] = (have[j] + 1, round(float(cos[row, j]), 2))
        except Exception:  # noqa: BLE001 - no embedding: without the neighbours
            pass
        units = []
        for i, u in enumerate(shown):
            values = {k: (round(float(u.values[k]), 3) if isinstance(u.values.get(k), (int, float))
                          else u.values[k] if isinstance(u.values.get(k), str) else None) for k in keys}
            units.append({"key": u.key, "about": audio_compose.describe_unit(u),
                          "match": None if u.similarity is None else round(float(u.similarity), 3),
                          "values": values, "near": near[i], "flags": audio_compose.flagged(u)})
        out[role] = {"found": len(found), "units": units, "measures": keys,
                     "files": len({str(getattr(u, "path", u.key)) for u in found})}
        if spec.get("classes"):
            out[role]["classes"] = audio_compose.class_examples(role, spec, found)
        said = audio_compose.unwanted_count(found, spec)
        if said:
            out[role]["unwanted"] = said
        damaged = audio_compose.sanity_count(found, spec)
        if damaged:
            out[role]["sanity"] = damaged
        heard = audio_compose.heard_said(role)
        if heard:
            out[role]["heard"] = heard
    return {"ok": True, "roles": out}


def solo(request: Dict[str, Any]) -> Dict[str, Any]:
    """One layer of an option alone, as it is processed (its chain, its level, what it sends, the
    canvas's own chain), for the panel to play: the option's run again (its request, its units
    pinned), its canvas rendered with every other layer muted, into the bachmcp.pshmbuffer~
    request["solo_target"] (its only member). The target is not touched. {"ok", "ms"}; a result
    that is not a canvas with that layer: {"ok": False, "error"}."""
    import audio_compose
    layer = str(request["layer"])
    x, sr = _source(request["source"], request["target"])
    _process(request, x, sr)
    made = _result.get("made")
    if not isinstance(made, audio_compose.Canvas):
        return {"ok": False, "error": "this recipe returns no canvas: its layers cannot be heard alone"}
    paths = [lay.path for lay in made.all_layers()]
    if layer not in paths:
        return {"ok": False, "error": f"no layer {layer} in this option (it has: {', '.join(paths) or 'none'})"}
    mute = [p for p in paths if p != layer and not layer.startswith(p + "/") and not p.startswith(layer + "/")]
    y = made.render(mute=mute)
    leveled = _made.get("output_level")
    if leveled and len(y):   # as loud as it is in the mix: the gain the whole result got at its end
        y = y * np.float32(10.0 ** ((leveled["to"] - leveled["lufs"]) / 20.0))
        peak = float(np.max(np.abs(y)))
        if peak > 10.0 ** (LEVEL_PEAK_DB / 20.0):
            y = y * np.float32(10.0 ** (LEVEL_PEAK_DB / 20.0) / peak)
    _write(request["solo_target"], [(y, float(made.sr))])
    return {"ok": True, "ms": round(len(y) * 1000.0 / made.sr)}


def overview(request: Dict[str, Any]) -> Dict[str, Any]:
    """The chat page's quick look at an option (overview.py): the option's run again (its request, its units
    pinned), the mix as heard and each layer alone as processed, analysed and written as JSON to
    request["out_path"]. A result that is not a canvas has its mix only. {"ok", "ms"}."""
    import audio_compose
    from bach_mcp.audio_processing import overview as ov
    t0 = time.perf_counter()
    x, sr = _source(request["source"], request["target"])
    heard, heard_sr, _, _ = _process(request, x, sr)
    made = _result.get("made")
    layers: Dict[str, np.ndarray] = {}
    canvas = None
    if isinstance(made, audio_compose.Canvas):
        canvas = made
        paths = [lay.path for lay in made.all_layers()]
        for layer in paths:
            mute = [p for p in paths if p != layer and not layer.startswith(p + "/") and not p.startswith(layer + "/")]
            y = _as_mixed(made.render(mute=mute))
            if not _silent(y):
                layers[layer] = y
    data = ov.build(np.asarray(heard), layers, float(heard_sr), canvas=canvas, in_use=in_use(dict(_made)),
                    option=int(request.get("option") or request.get("member") or 1), name=str(request.get("name") or ""))
    ov.write(str(request["out_path"]), data)
    return {"ok": True, "ms": round((time.perf_counter() - t0) * 1000.0)}


def _as_mixed(y: np.ndarray) -> np.ndarray:
    """y as loud as it is in the mix: the gain the whole result got at its end (the option's loudness)."""
    leveled = _made.get("output_level")
    if leveled and len(y):
        y = y * np.float32(10.0 ** ((leveled["to"] - leveled["lufs"]) / 20.0))
        peak = float(np.max(np.abs(y)))
        if peak > 10.0 ** (LEVEL_PEAK_DB / 20.0):
            y = y * np.float32(10.0 ** (LEVEL_PEAK_DB / 20.0) / peak)
    return y


def export(request: Dict[str, Any]) -> Dict[str, Any]:
    """An option written to <request["out_dir"]> as wav files: the option's run again (its request, its
    units pinned). request["stem"]: the files' name; "per_layer": one file per layer (each alone, as it is
    processed) instead of the whole; "dry": no fx (no chain on a layer or the canvas, no buses, no
    finish; the layers' level and side stay). A result that is not a canvas can be written whole only.
    {"ok", "files": [paths]}."""
    import audio_compose
    import soundfile
    x, sr = _source(request["source"], request["target"])
    dry = bool(request.get("dry"))
    stem, out_dir = str(request["stem"]), str(request["out_dir"])
    os.makedirs(out_dir, exist_ok=True)
    audio_compose.DRY[0] = dry
    try:
        heard, heard_sr, _, _ = _process(request, x, sr)
        made = _result.get("made")
        jobs: List[Tuple[str, np.ndarray, float]] = []
        if request.get("per_layer"):
            if not isinstance(made, audio_compose.Canvas):
                return {"ok": False, "error": "this recipe returns no canvas: it has no layers to write"}
            paths = [lay.path for lay in made.all_layers()]
            for layer in paths:
                mute = [p for p in paths if p != layer and not layer.startswith(p + "/") and not p.startswith(layer + "/")]
                y = made.render(mute=mute)
                jobs.append((f"{stem}.{layer.replace('/', '-')}", y if dry else _as_mixed(y), float(made.sr)))
        elif dry and isinstance(made, audio_compose.Canvas):
            jobs.append((stem, made.render(), float(made.sr)))
        else:   # as it is heard
            jobs.append((stem, heard, float(heard_sr)))
    finally:
        audio_compose.DRY[0] = False
    files = []
    for name, y, rate in jobs:
        if _silent(y):
            continue
        path = os.path.join(out_dir, name + (".dry" if dry else "") + ".wav")
        soundfile.write(path, np.clip(y, -1.0, 1.0), int(round(rate)), subtype="FLOAT")
        files.append(path)
    if not files:
        return {"ok": False, "error": "nothing to write: every result was silent"}
    return {"ok": True, "files": files}


_pending: Dict[str, Any] = {}  # what the last listen made, until commit writes it


def _text(path: str) -> Optional[str]:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


SILENT_DB = -70.0   # a render whose peak stays under this is silent: refused


def _silent(y: np.ndarray) -> bool:
    return not len(y) or not np.all(np.isfinite(y)) or float(np.max(np.abs(y))) < 10.0 ** (SILENT_DB / 20.0)


def timings_line(timings: Dict[str, float]) -> str:
    """"Times: check 4.1 s, option 1 3.0 s, ..." for the answer."""
    return "Times: " + ", ".join(f"{k} {v:.1f} s" for k, v in timings.items())


def _failed_options(failed: List[Tuple[Optional[int], str]], stage: str) -> Dict[str, Any]:
    """Every option that failed or was silent, in one refusal: one resend fixes them all."""
    if len(failed) == 1:
        return {"ok": False, "line": failed[0][0], "stage": stage, "error": failed[0][1]}
    listed = "; ".join(f"{i}) " + (f"line {line}: " if line else "") + what for i, (line, what) in enumerate(failed, 1))
    return {"ok": False, "line": None, "stage": "options",
            "error": f"{len(failed)} options fail, every one rendered: {listed}"}


def _quick_listen(request: Dict[str, Any], x: np.ndarray, sr: float, started: float, timings: Dict[str, float],
                  checked: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """The listen test with listen 0 (the default): only what the model can still fix. Option 1 and
    every other option of the batch (each its plan) rendered once, as a run renders them, and kept for
    commit (Max plays exactly these); a plan that fails or is silent is refused ({"ok": False}), with
    the times each step took. Nothing is measured or described: after OK the recipe is final for this
    prompt, so measures could only become words."""
    failed: List[Tuple[Optional[int], str]] = []   # (line, what): every option that fails, said together
    # options_elsewhere: the runner renders options 2 .. on its helper workers at the same time (runner
    # _listen_at_once): here only the test sound and option 1
    batch = 1 if request.get("options_elsewhere") else int(request.get("batch_options") or 0)

    def named(k: int, plan: Any) -> str:
        return f"option {k}" + (f" (plan {plan!r})" if plan else "")

    t = time.perf_counter()
    y = None
    try:
        y, out_sr, warnings, millis = _process(request, x, sr)
    except ProcessError as exc:
        failed.append((exc.line, f"{named(1, _last_values.get('plan'))} fails: {exc}"))
    timings["option 1"] = time.perf_counter() - t
    if y is None:   # the other options still run: what fails in them comes back in this same answer
        for k in range(2, batch + 1):
            option = {**request, "option": k, "options": batch, "variety": float(request.get("batch_variety", 1.0)),
                      "base": _base(request), "variation": _base(request) + k - 1}
            try:
                yk = _process(option, x, sr)[0]
                if _silent(yk):
                    failed.append((None, f"{named(k, _last_values.get('plan'))} is silent on the real sound: nothing "
                                         "placed is heard. Fix what makes it silent"))
            except ProcessError as exc:
                failed.append((exc.line, f"{named(k, _last_values.get('plan'))} fails: {exc}"))
        return _failed_options(failed, "listen")
    manifest, taken = dict(_made), roles_taken(_made)
    plan_now = (manifest.get("values") or _last_values).get("plan")
    if _silent(y):
        failed.append((None, f"{named(1, plan_now)} is silent on the real sound: nothing placed is heard. "
                             "Fix what makes it silent"))
    _pending.update(y=y, sr=out_sr, warnings=warnings, ms=millis, manifest=manifest, materials=taken,
                    file=request["file"], code=_text(request["file"]))
    ran = _ran(y, out_sr, warnings, millis, manifest)
    if checked:
        ran["checked"] = checked
    try:   # which files the roles took: the answer says what the sound is made of
        mod = sys.modules.get("audio_compose")
        said = mod.selection_line() if mod is not None and hasattr(mod, "selection_line") else ""
        if said:
            ran["selection_line"] = said
    except Exception:  # noqa: BLE001 — words only
        pass
    variety = float(request.get("batch_variety", 1.0))
    plans_named = [plan_now]
    if batch >= 2:
        base = _base(request)
        made: List[Dict[str, Any]] = []
        for k in range(2, batch + 1):
            t = time.perf_counter()
            option = {**request, "option": k, "options": batch, "variety": variety, "base": base, "variation": base + k - 1}
            try:
                yk, srk, said, ms_k = _process(option, x, sr, reference=(y, out_sr))
            except ProcessError as exc:
                failed.append((exc.line, f"{named(k, _last_values.get('plan'))} fails: {exc}"))
                continue
            plan_k = _last_values.get("plan")
            if _silent(yk):
                failed.append((None, f"{named(k, plan_k)} is silent on the real sound: nothing placed is heard. "
                                     "Fix what makes it silent"))
                continue
            made.append({"y": yk, "sr": srk, "warnings": said, "ms": ms_k, "manifest": dict(_made),
                         "materials": roles_taken(_made)})
            plans_named.append(plan_k)
            timings[f"option {k}"] = time.perf_counter() - t
        _pending.update(options=made, variety=variety)
    if failed:
        _pending.clear()
        return _failed_options(failed, "options")
    timings["all"] = time.perf_counter() - started
    rendered = (", ".join(f"{k} {p}" for k, p in enumerate(plans_named, 1)) if any(plans_named)
                else f"{len(plans_named)} option" + ("s" if len(plans_named) > 1 else ""))
    ran["text"] = (f"Rendered on the real sound, every option once (Max plays these): {rendered}. "
                   f"Not measured (listen 0): the user listens. {timings_line(timings)}.")
    ran.update(features={}, similarity=None, before={"features": {}, "similarity": None}, changes=[], qualities=[],
               quick=True, timings={k: round(v, 2) for k, v in timings.items()})
    return _with_option_notes(ran)


def _with_option_notes(ran: Dict[str, Any]) -> Dict[str, Any]:
    """The answer with the notes of options 2 .. (those the batch rendered here, kept for commit) after option
    1's: a note of one option is as much the recipe's as option 1's (each takes other material)."""
    notes = [f"option {k}: {w}" for k, made in enumerate(_pending.get("options") or [], 2)
             for w in made.get("warnings") or []]
    if notes:
        ran["warnings"] = list(ran.get("warnings") or []) + notes
    return ran


def listen(request: Dict[str, Any]) -> Dict[str, Any]:
    """The listen test: the file's process on the real source, kept here (the target is not
    touched, Max hears nothing), described and compared with the source. commit puts what it
    made into the target, so that it is never rendered a second time."""
    from bach_mcp.audio_processing import analysis
    _pending.clear()
    started = time.perf_counter()
    full = bool(request.get("full_listen"))
    timings: Dict[str, float] = {}
    checked = None
    # A recipe that composes from the database renders its whole length whatever the source: on the test sound
    # its check was 3 full renders one after another (declared values, every slider low, every slider high)
    # before option 1 rendered the declared values again (2026-12-08: about 15 min a send, three sends timed
    # out). His call: no check renders for it; the run's options are its check (they run the code at points
    # spread over the sliders and every failure comes back together).
    if request.get("check") and uses_corpus(request["file"]):
        checked = {"ok": True, "runs": 0, "skipped": "database", "warnings": []}
    elif request.get("check"):   # the test sound first, here: the instance's databases, no second process
        set_scope(request)
        try:
            # every plan on the test sound too, unless the runner's helpers render each plan on the real sound
            # at the same time (options_elsewhere): a recipe that composes from the database renders its whole
            # length on the test sound as well (2026-12-05: 7 runs, 135 s, one after another, before option 1)
            checked = check(request["file"], request.get("spec") or {}, request.get("materials"), request.get("seed"),
                            plans=not request.get("options_elsewhere"))
        except ProcessError as exc:
            return {"ok": False, "error": str(exc), "line": exc.line, "stage": "check"}
        timings["check"] = time.perf_counter() - started
    x, sr = _source(request["source"], request["target"])
    if len(x) == 0 and not uses_corpus(request["file"]):
        return {"ok": True, "skipped": f"no sound in {request['source']} yet",
                **({"checked": checked} if checked else {})}
    if not full:
        return _quick_listen(request, x, sr, started, timings, checked)
    from bach_mcp.audio_processing import effect_audit
    with effect_audit.recording(request["file"]) as recorded:   # every effect the file calls, with its line
        y, out_sr, warnings, millis = _process(request, x, sr)
    sites = list(recorded.sites)
    manifest, taken = dict(_made), roles_taken(_made)
    _pending.update(y=y, sr=out_sr, warnings=warnings, ms=millis, manifest=manifest, materials=taken,
                    file=request["file"], code=_text(request["file"]))
    models, goal = request.get("models") or {}, request.get("goal") or ""
    ran = _ran(y, out_sr, warnings, millis, manifest)
    if checked:
        ran["checked"] = checked
    made = _result.get("made")
    try:   # how each role's units were chosen (before the other measures run the code again)
        mod = sys.modules.get("audio_compose")
        said = mod.selection_line() if mod is not None and hasattr(mod, "selection_line") else ""
        if said:
            ran["selection_line"] = said
    except Exception as exc:  # noqa: BLE001
        ran["selection_line"] = f"Selection: not said ({_why(exc)})."
    try:   # each layer alone (before the other measures run the code again)
        from bach_mcp.audio_processing import layers as layer_report
        declared = request.get("layers")
        if declared is None:
            declared = _recipe_json(request["file"]).get("layers") or {}
        ran["layers_line"] = layer_report.report(made, y, out_sr, declared)["line"]
    except Exception as exc:  # noqa: BLE001
        ran["layers_line"] = f"Layers: not measured (the measure failed: {_why(exc)})."
    # The code ran: from here on a failure is the measures', said as not measured, never a refusal.
    found = None
    plans = request["plans"] if "plans" in request else _recipe_json(request["file"]).get("plans")
    if request.get("check_materials", True) and not plans:   # with plans the options differ by construction
        try:
            found = material_check(request, x, sr, y, out_sr, manifest, used=taken)
        except Exception as exc:  # noqa: BLE001
            found = {"error": _why(exc), "line": f"Materials: not measured (the measure failed: {_why(exc)})."}
    variety = float(request.get("batch_variety", 1.0))
    same_variety = variety == 1.0   # the material check renders at variety 1: the batch's own options only then
    if found:
        ran["materials_check"] = {k: v for k, v in found.items() if k != "made"}
        if found.get("made") and same_variety:   # options 2 .. of the batch, made already: commit writes them as they are
            _pending.update(options=found["made"], variety=1.0)
    table = None
    if plans and request.get("check_options", True):   # every plan's option rendered and measured side by side
        try:
            table = plans_check(request, x, sr, y, out_sr, manifest, started)
        except Exception as exc:  # noqa: BLE001
            table = {"line": f"Options: not measured (the measure failed: {_why(exc)})."}
        if table and table.get("failed"):   # a plan that fails is fixed before OK: after it nothing can change
            return {"ok": False, "stage": "options", "error": table.get("error") or table["line"].splitlines()[-1]}
        if table:
            ran["options_table"] = table["line"]
            if table.get("made"):   # options 2 .. of the batch, made already: commit writes them as they are
                _pending.update(options=table["made"], variety=variety)
    if not (found and "error" in found and "option" in found) and not (table and table.get("failed")):
        made_options = (found or {}).get("made") if same_variety else None
        if table and table.get("made"):
            made_options = table["made"]
        try:
            said = options_check(request, x, sr, y, made_options, out_sr)
        except Exception as exc:  # noqa: BLE001
            said = f"Options: not measured (the measure failed: {_why(exc)})."
        if said:
            ran["options_check"] = said
    if sites and request.get("audit_effects", True):
        try:   # each effect switched off once; half of the time left at most, the quality ends keep the rest
            left = started + LISTEN_BUDGET_SECONDS - time.perf_counter()

            def without(key: str):
                with effect_audit.switched_off(request["file"], key):
                    off, off_sr, _, _ = _process(request, x, sr)
                return off, off_sr
            said = effect_audit.audit(request["file"], sites, without, y, out_sr,
                                      deadline=time.perf_counter() + max(0.0, left / 2.0),
                                      per_render=millis / 1000.0 + MEASURE_SECONDS)
        except Exception as exc:  # noqa: BLE001
            said = f"Effects: not measured (the measure failed: {_why(exc)})."
        if said:
            ran["effects_line"] = said
    ends: List[str] = []
    if request.get("qualities"):
        try:
            ends = quality_ends(request, x, sr, started=started, done=(y, out_sr, millis))
        except Exception as exc:  # noqa: BLE001
            ends = [f"qualities: not measured (the measure failed: {_why(exc)})"]
    try:  # the listen's text: the result described (a failure is the analysis's, and never refuses the file)
        before = ({"features": {}, "similarity": None} if len(x) == 0 else
                  describe({"shm": request["source"], "title": "SOURCE", "goal": goal, "models": models}))
        after = _with_goal(_analyse(y, out_sr, "RESULT (not yet in Max)", models), goal, models)
        negative = str((request.get("scope") or {}).get("negative") or "")
        if negative:
            said = negative_line(negative_match(y, out_sr, negative, models),
                                 effects_heard(y, out_sr, negative, models))
            if said:
                after["text"] += "\n" + said
        if (request.get("scope") or {}).get("reference"):
            after["text"] += "\n" + style_line(y, out_sr)
        changes = analysis.compare(before["features"], after["features"]) if before["features"] else []
    except Exception as exc:  # noqa: BLE001
        why = _why(exc)
        return {**_with_option_notes(ran), "text": f"RESULT (not yet in Max): not described, the analysis failed ({why}); "
                               "the code itself ran", "features": {}, "similarity": None,
                "before": {"features": {}, "similarity": None}, "changes": [], "qualities": ends}
    return {**_with_option_notes(ran), "text": after["text"], "features": after["features"], "similarity": after["similarity"],
            "before": {"features": before["features"], "similarity": before["similarity"]}, "changes": changes,
            "qualities": ends}


def _why(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {str(exc).splitlines()[0][:160] if str(exc) else ''}"


CHECK_OPTIONS = 4   # the material check: so many options, the listen's own result the first


def material_line(found: Dict[str, Any]) -> str:
    """The material check said in words: how far apart the materials and the results are."""
    if "skipped" in found:
        return f"Materials: not checked ({found['skipped']})."
    if "error" in found:
        return f"Materials: option {found['option']} of {found['options']} fails ({found['error']})."
    m, r, kept = found["materials"], found["results"], found["kept"]
    words = ("every material comes out alike" if kept < 0.35 else "the material is heard through the processing"
             if kept > 0.7 else "the material is partly heard")
    return (f"Materials: the same code with {found['options']} materials far apart ({m:.2f} apart; any two files "
            f"of the database are about 1): the results are {r:.2f} apart, {kept:.0%} of the difference "
            f"between the materials is heard: {words}.")


def material_check(request: Dict[str, Any], x: np.ndarray, sr: float, y: np.ndarray, out_sr: float,
                   manifest: Dict[str, Any], options: int = CHECK_OPTIONS,
                   used: Optional[Dict[str, List[Any]]] = None) -> Optional[Dict[str, Any]]:
    """When the code took material roles: the same code as options 2 .. `options` of a batch at variety 1
    (each its own units, far apart; y is the first), and how far apart their materials are (their files'
    CLAP embeddings) against how far apart the results are (the results' embeddings): "kept" is the
    share of the difference between the materials that the processing leaves. None: no roles taken.
    With request["batch_options"] (the options a run makes, 2 or more) they are that batch's options 2 ..
    (at most `options`), exactly as a run at variety 1 renders them: "made" keeps them for commit.
    used: the roles' units of y (roles_taken), else the manifest's."""
    used = used or roles_used(manifest)
    if not used:
        return None
    import audio_corpus
    try:
        corpus = audio_corpus.corpus()
        corpus.clap()
    except Exception as exc:  # noqa: BLE001 — no database CLAP: no check
        found = {"skipped": str(exc).splitlines()[0][:160]}
        return {**found, "line": material_line(found)}
    base = _base(request)
    batch = int(request.get("batch_options") or 0)
    size = batch if batch >= 2 else options               # the batch the options belong to
    made, kept = [(y, out_sr, used)], []
    for k in range(2, min(options, size) + 1):
        option = {**request, "option": k, "options": size, "variety": 1.0, "base": base, "variation": base + k - 1}
        try:
            yk, srk, said, millis = _process(option, x, sr, reference=(y, out_sr))
        except ProcessError as exc:
            found = {"option": k, "options": size, "error": str(exc)}
            return {**found, "line": material_line(found)}
        roles = roles_taken(_made)
        made.append((yk, srk, roles))
        kept.append({"y": yk, "sr": srk, "warnings": said, "ms": millis, "manifest": dict(_made), "materials": roles})
    found = apart_of(made, corpus)
    return {**found, "line": material_line(found), **({"made": kept} if batch >= 2 else {})}


OPTIONS_SHARE = 0.5   # with plans, the listen test renders the other options within this share of its budget


def plans_check(request: Dict[str, Any], x: np.ndarray, sr: float, y: np.ndarray, out_sr: float,
                manifest: Dict[str, Any], started: Optional[float] = None) -> Optional[Dict[str, Any]]:
    """With plans: options 2 .. of the batch (request["batch_options"]), each its own plan, rendered as a
    run renders them (y is option 1) and measured side by side (options_table). "made" keeps them for
    commit, so Max gets exactly these; those past the time (OPTIONS_SHARE of the listen budget) are
    left to the run. "failed": an option whose code fails (its row says so). None: a run of one."""
    batch = int(request.get("batch_options") or 0)
    if batch < 2:
        return None
    from bach_mcp.audio_processing import options_table
    base = _base(request)
    variety = float(request.get("batch_variety", 1.0))
    deadline = (started if started is not None else time.perf_counter()) + LISTEN_BUDGET_SECONDS * OPTIONS_SHARE
    rows = [(1, (manifest.get("values") or _last_values).get("plan"), options_table.measure(y, out_sr))]
    made: List[Dict[str, Any]] = []
    for k in range(2, batch + 1):
        if time.perf_counter() > deadline:
            return {"made": made, "line": options_table.line(rows, skipped=batch - k + 1)}
        option = {**request, "option": k, "options": batch, "variety": variety, "base": base, "variation": base + k - 1}
        try:
            yk, srk, said, millis = _process(option, x, sr, reference=(y, out_sr))
        except ProcessError as exc:
            plan_k = _last_values.get("plan")
            return {"made": made, "failed": True, "line": options_table.line(rows),
                    "error": f"option {k}" + (f" (plan {plan_k!r})" if plan_k else "") + f" fails: {exc}"}
        made.append({"y": yk, "sr": srk, "warnings": said, "ms": millis, "manifest": dict(_made),
                     "materials": roles_taken(_made)})
        rows.append((k, _last_values.get("plan"), options_table.measure(yk, srk)))
    return {"made": made, "line": options_table.line(rows)}


def options_line(first: np.ndarray, second: np.ndarray, variation: int, apart: Optional[float] = None) -> str:
    """Option 2 of a run against option 1: said when they are the same sound (or nearly): every option
    of the run would then be that sound; else, with apart, how far apart they sound (CLAP, the
    database's scale)."""
    if first.shape == second.shape and np.array_equal(first, second):
        how = "came out identical to option 1"
    else:
        n, c = min(len(first), len(second)), min(first.shape[1], second.shape[1])
        if n == 0 or abs(len(first) - len(second)) > 0.02 * max(len(first), len(second)):
            return ""
        a, b = first[:n, :c].astype(np.float64), second[:n, :c].astype(np.float64)
        level = float(np.sqrt(np.mean(a ** 2)))
        rest = float(np.sqrt(np.mean((a - b) ** 2)))
        if level <= 1e-9 or rest > level * 10 ** (-40 / 20):
            if apart is None:
                return ""
            from bach_mcp.audio_processing.analysis import clap_scale
            return (f'Options: option 2 (p["variation"] = {variation}) is {apart:.2f} apart from option 1 in CLAP '
                    f"(for scale: {clap_scale()}).")
        how = f"is nearly option 1 (the difference {20 * np.log10(max(rest, 1e-12) / level):.0f} dB under the sound)"
    return (f'Options: option 2 (p["variation"] = {variation}) {how}: nothing in the code changes with the '
            "variation, so every option of a run is one sound. Take the chances from audio_compose.rng(p) (where "
            "things fall, which unit, how much), or the sounds by material role, so that each option is another answer.")


def options_check(request: Dict[str, Any], x: np.ndarray, sr: float, y: np.ndarray,
                  made: Optional[List[Dict[str, Any]]] = None, rate: Optional[float] = None) -> str:
    """Whether the options of a run differ (request["batch_options"] of them, 2 or more): option 2 against
    the listen's own result (y, at `rate`; None: sr), as the runner renders it, and how far apart they
    sound (CLAP). made: options 2 .. the material check rendered already (its own line says how far
    apart they are); else option 2 is rendered here and kept for commit (at the batch's variety)."""
    batch = int(request.get("batch_options") or 0)
    if batch < 2:
        return ""
    base = _base(request)
    if made:   # the material check's option 2, rendered at the batch's variety (listen passes it only then)
        second, sr2 = made[0]["y"], made[0]["sr"]
        return options_line(y, second, base + 1)
    variety = float(request.get("batch_variety", 1.0))
    option = {**request, "option": 2, "options": batch, "variety": variety, "base": base, "variation": base + 1}
    try:
        second, sr2, said, millis = _process(option, x, sr, reference=(y, rate or sr))
    except ProcessError as exc:
        return f'Options: option 2 (p["variation"] = {base + 1}) fails: {exc}.'
    _pending.update(options=[{"y": second, "sr": sr2, "warnings": said, "ms": millis, "manifest": dict(_made),
                              "materials": roles_taken(_made)}], variety=variety)
    return options_line(y, second, base + 1)


def apart_of(made: List[Tuple[np.ndarray, float, Dict[str, List[int]]]], corpus: Any) -> Dict[str, Any]:
    """Results and the units their roles gave ([(y, sr, {role: [unit ids]}), ...]): how far apart their
    materials are (the mean of their files' CLAP embeddings) and how far apart the results are (their
    own embeddings, centred as the files'); "kept": results / materials. "skipped" when there is
    nothing to compare."""
    import audio_corpus
    units = {}
    for _, _, roles in made:
        for ids in roles.values():
            for k in ids:
                if k not in units:
                    units[k] = audio_corpus.unit(k)
    files = [sorted({(units[k].corpus.path, units[k].file) for ids in roles.values() for k in ids}) for _, _, roles in made]
    vectors = audio_corpus.unit_vectors(list(units.values()), corpus)
    materials = []
    for fs in files:
        vs = [vectors[f] for f in fs if f in vectors]
        v = np.mean(vs, axis=0) if vs else None
        materials.append(None if v is None else v / max(float(np.linalg.norm(v)), 1e-12))
    m = audio_corpus.apart(materials)
    if not np.isfinite(m) or m <= 1e-6:
        return {"skipped": "the options took the same material (a role with one match, or units chosen)"}
    results = [corpus.centred(corpus.sound_embedding(y, sr)) for y, sr, _ in made]
    r = audio_corpus.apart(results)
    return {"options": len(made), "materials": round(m, 3), "results": round(r, 3), "kept": round(r / m, 3),
            "units": [roles for _, _, roles in made]}


ENDS = (("length", "ms", 0.1, "{:.0f} ms", True), ("level", "rms_db", 1.5, "{:.1f} dB", False),
        ("peak", "peak_db", 1.5, "{:.1f} dBFS", False), ("brightness", "centroid_hz", 0.12, "{:.0f} Hz", True),
        ("rolloff", "rolloff_hz", 0.15, "{:.0f} Hz", True), ("noise", "flatness", 0.04, "{:.2f}", False),
        ("sustained", "harmonic_share", 0.08, "{:.0%}", False), ("stereo correlation", "correlation", 0.1, "{:.2f}", False))


def ends_line(name: str, quality: Dict[str, Any], low: Dict[str, Any], high: Dict[str, Any],
              over_time: str = "", apart: Optional[float] = None) -> str:
    """What the measures do from a quality's 0 to its 1, only what moves enough to be heard; where in
    time the two ends differ (over_time: analysis.differ_over_time); how far apart they sound as a
    whole (apart: CLAP, centred as the database's files: about 1 for any two of them; the answer says
    the scale, analysis.clap_scale). "It may not be heard" when no number moves and no stretch of time
    differs. CLAP gives a verdict only when it passed the calibration (analysis.thresholds()
    ["ends_apart"]; on 2026-11-29 it did not: it moves for noise too faint to hear and hardly for a
    pitch step), else it is a number beside the rest. Both ends are renders of the test itself, never
    the source."""
    words = quality.get("ends") or ["0", "1"]
    head = f"{name} ({words[0]} -> {words[1]}): "
    if low.get("silent") or high.get("silent"):
        return head + f"silent at {'0' if low.get('silent') else '1'}"
    moved = []
    for label, key, least, fmt, relative in ENDS:
        a, b = low.get(key), high.get(key)
        if a is None or b is None:
            continue
        change = abs(b - a) / max(abs(a), 1e-9) if relative else abs(b - a)
        if change >= least:
            moved.append(f"{label} {fmt.format(a)} -> {fmt.format(b)}")
    onsets = len(low.get("onsets_ms") or []), len(high.get("onsets_ms") or [])
    if abs(onsets[0] - onsets[1]) >= max(2, 0.3 * max(onsets)):
        moved.append(f"onsets {onsets[0]} -> {onsets[1]}")
    if over_time:
        moved.append(f"over time: {over_time}")
    clap = "" if apart is None else f"the ends {apart:.2f} apart in CLAP"
    if moved:
        return head + "; ".join(moved + ([clap] if clap else []))
    if clap:
        from bach_mcp.audio_processing.analysis import thresholds
        limit = thresholds().get("ends_apart")
        if limit is not None and apart >= limit:
            return head + f"no number moves, but {clap}: heard, in its character"
    return head + "nothing measured moves: it may not be heard" + (f" ({clap})" if clap else "")


def _clap_space() -> Any:
    """The database's CLAP and its space (audio_corpus: embeddings centred as its files'), or None:
    no database, or one without CLAP."""
    try:
        import audio_corpus
        corpus = audio_corpus.corpus()
        corpus.clap()
        return corpus
    except Exception:  # noqa: BLE001 — without it, no CLAP distances
        return None


def clap_apart(corpus: Any, a: Tuple[np.ndarray, float], b: Tuple[np.ndarray, float]) -> Optional[float]:
    """How far apart two sounds are in the database's CLAP space: 0 the same, about 1 for any two of
    its files; None when it cannot say."""
    if corpus is None or not len(a[0]) or not len(b[0]):
        return None
    try:
        va, vb = (corpus.centred(corpus.sound_embedding(y, rate)) for y, rate in (a, b))
    except Exception:  # noqa: BLE001
        return None
    return max(0.0, float(1.0 - float(va @ vb)))


def _pitch_steps(y: np.ndarray, sr: float, models: Dict[str, str]) -> Optional[Dict[str, Any]]:
    """The pitch model's steps of y (for the motion's pitch row), or None."""
    if not models.get("pitch") or not len(y):
        return None
    pitch = _model("pitch", models["pitch"], models.get("pitch_name", ""))
    return None if isinstance(pitch, str) else pitch.describe(y, sr)


LISTEN_BUDGET_SECONDS = 120.0   # the quality ends are rendered while the listen test stays within this
MEASURE_SECONDS = 0.5           # what measuring one end takes, before one has been measured


def quality_ends(request: Dict[str, Any], x: np.ndarray, sr: float, most: int = 8, started: Optional[float] = None,
                 done: Optional[Tuple[np.ndarray, float, float]] = None) -> List[str]:
    """Each quality (request["qualities"], at most `most`) rendered at 0 and at 1, the others where
    they start: one line each (ends_line), with where in time the ends differ (no CLAP: the measures say
    whether the quality does something); measured light (analysis.features(light=True)).
    The ends are all overhead (nothing of them reaches the target), so they keep to a budget: a
    quality's ends are rendered only while the listen test, begun at `started` (time.perf_counter),
    is expected to stay within LISTEN_BUDGET_SECONDS; the qualities left are named in a last line.
    done: (y, its rate, ms) of the listen's own render: an end at exactly its parameters is that
    render, not rendered again."""
    from bach_mcp.audio_processing import analysis, recipe_spec
    qualities, spec = request["qualities"], request.get("spec") or {}
    models = request.get("models") or {}
    deadline = (time.perf_counter() if started is None else started) + LISTEN_BUDGET_SECONDS
    own = parameters(spec, request.get("values"))
    per_end = (float(done[2]) / 1000.0 if done else 0.0) + MEASURE_SECONDS
    out, left = [], []
    for name in list(qualities)[:most]:
        if time.perf_counter() + 2 * per_end > deadline:
            left.append(name)
            continue
        found, motions = [], []
        for end in (0.0, 1.0):
            values = {**(request.get("values") or {}), **recipe_spec.values_at(qualities, spec, {name: end})}
            began = time.perf_counter()
            if done is not None and parameters(spec, values) == own:   # where the listen test rendered already
                y, out_sr = done[0], done[1]
            else:
                try:
                    y, out_sr, _, _ = _process({**request, "values": values}, x, sr)
                except ProcessError as exc:
                    out.append(f"{name}: fails at {end:g} ({exc})")
                    break
            found.append(analysis.features(y, out_sr, light=True))
            motions.append(analysis.motion(y, out_sr, _pitch_steps(y, out_sr, models)))
            per_end = max(per_end, time.perf_counter() - began)
        if len(found) == 2:
            out.append(ends_line(name, qualities[name], *found, over_time=analysis.differ_over_time(*motions)))
    if left:
        out.append(f"not measured, for time (the listen test keeps to {LISTEN_BUDGET_SECONDS:.0f} s; one end takes "
                   f"about {per_end:.1f} s): {', '.join(left)}")
    return out


def commit(request: Dict[str, Any]) -> Dict[str, Any]:
    """What the last listen made, into the target: its result as <target>.1 and, when they are the
    batch's (the same variety), the options it rendered as .2 .. (at most "options" in all); the
    set is left with exactly those. Nothing is rendered. "members": [one answer each, as run gives].
    Refused, and forgotten, when "file" is not the code that was listened to ("stale")."""
    if "y" not in _pending:
        return {"ok": False, "error": "nothing was listened to"}
    file = request.get("file") or _pending["file"]
    if request.get("file") and _text(request["file"]) != _pending.get("code"):
        _pending.clear()
        return {"ok": False, "error": "the recipe is not the code that was listened to", "stale": True}
    made = [{k: _pending[k] for k in ("y", "sr", "warnings", "ms")}
            | {"manifest": _pending.get("manifest") or {}, "materials": _pending.get("materials")}]
    if _pending.get("options") and float(request.get("variety", 1.0)) == float(_pending.get("variety", -1)):
        made += _pending["options"][:max(0, int(request.get("options") or 1) - 1)]
    _write(request["target"], [(m["y"], m["sr"]) for m in made])
    _keep_manifest(file, made[0]["manifest"])
    members = []
    for k, m in enumerate(made, 1):
        answer = _ran(m["y"], m["sr"], m["warnings"], m["ms"], m["manifest"])
        answer.update(member=k, materials=m.get("materials") or roles_used(m["manifest"]),
                      files=list(m["manifest"].get("files") or []), in_use=in_use(m["manifest"]))
        members.append(answer)
    _pending.clear()
    return {"ok": True, "members": members}


def _model(kind: str, path: str, name: str = "") -> Any:
    """The loaded model at path (kept), or a str saying why there is none (name: as [audio] says it)."""
    from bach_mcp.audio_processing import listen as models
    if not models.available(path):
        return f"{name or kind} not downloaded ({DOWNLOAD_HINT.format(name=name or '<name>')})"
    if path not in _models:
        try:
            _models[path] = models.shared(kind, path)
        except Exception as exc:  # noqa: BLE001 — said in the description, never fatal
            _models[path] = f"could not load ({type(exc).__name__}: {str(exc).splitlines()[0][:160]})"
    return _models[path]


def _analyse(x: np.ndarray, sr: float, title: str, models: Dict[str, str]) -> Dict[str, Any]:
    """analysis.describe with the tagger's line, the features, and CLAP's embedding (or None)."""
    from bach_mcp.audio_processing import analysis
    extra: List[str] = []
    embedding = None
    if models.get("tagger") and len(x):
        tagger = _model("tagger", models["tagger"], models.get("tagger_name", ""))
        if isinstance(tagger, str):
            extra.append(f"is (AudioSet) {tagger}")
        else:
            tags = tagger.tags(x, sr)
            extra.append("is (AudioSet) " + (", ".join(f"{label} {score:.2f}" for label, score in tags) or "nothing it knows"))
    if models.get("clap") and len(x):
        clap = _model("clap", models["clap"], models.get("clap_name", ""))
        if isinstance(clap, str):
            extra.append(f"prompt match (CLAP) {clap}")
        else:
            embedding = clap.embed(x, sr)
    heard = None
    if models.get("pitch") and len(x):
        pitch = _model("pitch", models["pitch"], models.get("pitch_name", ""))
        if isinstance(pitch, str):
            extra.append(f"pitch (PENN) {pitch}")
        else:
            heard = pitch.describe(x, sr)
            where = "none: no step of it has a clear pitch" if heard["pitch"] is None else (
                f"{heard['pitch']:.0f} midicents (the median; C5 = 6000), {heard['pitched']:.2f} of it pitched")
            extra.append(f"pitch (PENN) {where}; periodicity {heard['periodicity']:.2f} (a clean tone 0.58, noise 0)")
    found = analysis.features(x, sr)
    return {"title": title, "text": analysis.describe(x, sr, title, extra, found, pitch=heard), "features": found,
            "embedding": embedding}


# Every measure here hears the result ALONE (his rule, 2026-11-28: one that needs the source to compare
# with is not useful) and catches at least half of what it names (his 50% rule).
EFFECT_WORDS = {   # the negative terms that name an effect the probe hears from the sound alone
    "reverb": {"reverb", "reverbs", "reverberation", "reverberant", "reverberated", "hall", "room", "convolution", "wet"},
    "delay": {"delay", "delays", "delayed", "echo", "echoes", "repeats", "repeat"},
    "granular": {"granular", "grain", "grains", "granulated", "granulate", "granulation"},
    "filter": {"filter", "filtered", "filtering", "lowpass", "highpass", "muffled"},
    "reverse": {"reverse", "reversed", "backwards", "backward"},
}
# Effects nothing hears from the sound alone well enough (under 50% caught at 5% false, 2026-11-28): named
# "not measured", never guessed at. distortion 37-45%, stretch 25-33%, pitch 17-27%, chorus 31%, compression 19%.
UNMEASURED_WORDS = {"distortion", "distorted", "distort", "saturation", "saturated", "overdrive", "overdriven", "fuzz",
                    "crush", "crushed", "bitcrush", "bitcrushed", "clipping", "clipped",
                    "pitch", "pitched", "transpose", "transposed", "transposition", "pitchshift", "pitchshifted",
                    "detune", "detuned", "stretch", "stretched", "stretching", "timestretch", "slowed", "sped",
                    "chorus", "choruses", "compression", "compressed", "compressor", "compress", "squashed", "pumping",
                    "flanger", "flanging", "flanged", "phaser", "phasing", "phased", "tremolo", "vibrato", "wah",
                    "autotune", "autotuned", "ringmod", "eq", "equalizer", "equalised", "equalized", "limiter", "limited"}
EFFECT_PROBE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "effect_probe.json")
_effect_probe: Dict[str, Any] = {}


def _words(term: str) -> set:
    words = set(re.findall(r"[a-z]+", term.lower()))
    return words | {w[:-1] for w in words if w.endswith("s")}


def _clap_embedding(y: np.ndarray, sr: float, models: Dict[str, str]) -> Any:
    """(clap, the result's unit CLAP embedding), or a str saying why there is none."""
    clap = _model("clap", models["clap"], models.get("clap_name", "")) if models.get("clap") else "no CLAP"
    if isinstance(clap, str):
        return clap
    e = clap.embed(y, sr) if len(y) else None
    if e is None:
        return "no sound"
    return clap, np.asarray(e, dtype=np.float64)


def negative_match(y: np.ndarray, sr: float, negative: str, models: Dict[str, str]) -> Optional[Dict[str, tuple]]:
    """{term: (None, text)} for the negative terms that are not effects (music, a dog barking): CLAP's
    contrast of "a sound with <term>" and "a sound" in the result, a rough value with no verdict (no
    threshold measured). None: no such term, no CLAP or no sound."""
    from bach_mcp.audio_processing.settings import negative_terms
    terms = [t for t in negative_terms(negative) if t not in effect_terms(negative)]
    if not terms:
        return None
    found = _clap_embedding(y, sr, models)
    if isinstance(found, str):
        return None
    clap, e = found
    e = e / max(float(np.linalg.norm(e)), 1e-12)
    return {t: (None, f"[CLAP, rough, no verdict] {float(e @ clap.embed_text(f'a sound with {t[:200]}') - e @ clap.embed_text('a sound')):.2f}")
            for t in terms}


def effect_terms(negative: str) -> Dict[str, str]:
    """{term: the effect it names, or "" for an effect nothing measures} for the negative terms that
    name an effect."""
    from bach_mcp.audio_processing.settings import negative_terms
    out = {}
    for t in negative_terms(negative):
        words = _words(t)
        k = next((k for k, ws in EFFECT_WORDS.items() if words & ws), None)
        if k:
            out[t] = k
        elif words & UNMEASURED_WORDS:
            out[t] = ""
    return out


def effects_heard(y: np.ndarray, sr: float, negative: str, models: Dict[str, str]) -> Optional[Dict[str, tuple]]:
    """{term: (said, text)} for every negative term that names an effect: by the probe on the result
    alone (effect_match), else "not measured" (nothing hears it, or no CLAP / probe for it)."""
    named = effect_terms(negative)
    if not named or not len(y):
        return None
    out, why = effect_match(y, sr, negative, models)
    for t, k in named.items():
        if t not in out:
            out[t] = (False, "[not measured: no measure hears it reliably from the sound alone]" if not k else
                      f"[not measured: {why}]")
    return out


def effect_match(y: np.ndarray, sr: float, negative: str, models: Dict[str, str]) -> Tuple[Dict[str, tuple], str]:
    """({term: (said, text)}, why none) for the negative terms that name an effect the probe has
    (effect_probe.json: reverb, delay, granular, filtering, reverse): how likely the result has it, by a
    logistic regression on the result's CLAP embedding alone (utilities/train_effect_probe.py), said
    from the effect's threshold (where 5% of the other versions say yes)."""
    named = {t: k for t, k in effect_terms(negative).items() if k}
    if not named:
        return {}, ""
    if not _effect_probe:
        try:
            with open(EFFECT_PROBE, encoding="utf-8") as f:
                _effect_probe.update(json.load(f))
        except (OSError, ValueError):
            return {}, "no effect probe (python py/bach_mcp/utilities/train_effect_probe.py)"
    if models.get("clap_name") and _effect_probe.get("model") != models["clap_name"]:
        return {}, f"the effect probe belongs to {_effect_probe.get('model')}, not {models['clap_name']}: train it again"
    found = _clap_embedding(y, sr, models)
    if isinstance(found, str):
        return {}, found
    e = found[1]
    out = {}
    for t, k in named.items():
        c = _effect_probe.get("classes", {}).get(k)
        if c:
            p = float(1.0 / (1.0 + np.exp(-(e @ np.asarray(c["w"]) + c["b"]))))
            th = float(c.get("threshold", 0.5))
            out[t] = (p >= th, f"[{k} heard, probability] {p:.2f} (said from {th:.2f})")
    return out, "the effect probe does not have it"


def style_line(y: np.ndarray, sr: float) -> str:
    """The listen test's Style line: the result against the instance's style_reference (audio_style)."""
    import audio_style
    try:
        reference = audio_style.reference()
        return "Style: no reference." if reference is None else reference.measure([(y, sr)])["line"]
    except Exception as exc:  # noqa: BLE001 — said, never fatal
        return f"Style: not measured ({type(exc).__name__}: {str(exc).splitlines()[0][:200] if str(exc) else ''})."


def negative_line(terms: Optional[Dict[str, tuple]], effects: Optional[Dict[str, tuple]] = None) -> str:
    """The listen's line on the negative prompt, the result heard alone: each effect term by the probe
    (effects: effect_match / effects_heard, (said, text)), each other term's rough CLAP value (terms:
    negative_match, no verdict)."""
    effects = effects or {}
    if not terms and not effects:
        return ""
    parts, heard = [], []
    for t, (said, text) in {**(terms or {}), **effects}.items():
        parts.append(f"{t} {text}")
        if said:
            heard.append(t)
    verdict = (f"the result has {', '.join(heard)}, which the user does not want (in the material or the processing)" if heard
               else "none of it heard where a measure hears it" if any(not tx.startswith("[not measured") for _, tx in effects.values())
               else "nothing here is measured")
    return "negative prompt (what the user does not want, in the result alone): " + ", ".join(parts) + f": {verdict}"


def _with_goal(found: Dict[str, Any], goal: str, models: Dict[str, str]) -> Dict[str, Any]:
    """The description with CLAP's match to the goal added before the spectrogram."""
    text, similarity = found["text"], None
    goal = (goal or "").strip()
    if goal and found["embedding"] is not None:
        clap = _model("clap", models.get("clap", ""))
        if not isinstance(clap, str):
            similarity = float(found["embedding"] @ clap.embed_text(goal[:300]))
            lines = text.split("\n")
            at = next((k for k, row in enumerate(lines) if row.startswith("spectrogram:")), len(lines))
            lines.insert(at, f"prompt match (CLAP) {similarity:.2f}: how close the sound is to the words of the prompt "
                             "(cosine, -1..1; compare before and after, not with other sounds)")
            text = "\n".join(lines)
    return {"ok": True, "text": text, "features": found["features"], "similarity": similarity}


def describe(request: Dict[str, Any]) -> Dict[str, Any]:
    """The description of the sound in a memory (see the module's docstring)."""
    shm, title = request["shm"], request.get("title", "SOUND")
    models = request.get("models") or {}
    try:
        buf = ShmBuffer(shm)
        serial = buf.serial
        x, sr = buf.read(), buf.sr
        buf.close()
    except NoShmBuffer:
        return {"ok": True, "text": f"{title}: no sound (no bachmcp.shmbuffer~ named {shm})", "features": {}, "similarity": None}
    kept = _described.get(shm)
    if kept is None or kept[0] != serial or kept[1]["title"] != f"{title} ({shm})":
        kept = (serial, _analyse(x, sr, f"{title} ({shm})", models))
        _described[shm] = kept
    return _with_goal(kept[1], request.get("goal") or "", models)


def references(request: Dict[str, Any]) -> Dict[str, Any]:
    """The REFERENCES block of a prompt: each buffer_reference named, in a few lines (audio_reference.summaries);
    a reference analysed for the first time, or changed, is analysed now (only what changed)."""
    set_scope(request)
    import audio_reference
    return {"ok": True, "text": audio_reference.summaries(request.get("names"))}


def masks(request: Dict[str, Any]) -> Dict[str, Any]:
    """The [Masks] block of a prompt: the instance's masks (its scope's) described, not their values, and
    the length they give the result; a wrong one said, so the model can tell the user. "" with none."""
    if not (request.get("scope") or {}).get("masks"):
        return {"ok": True, "text": ""}
    try:
        set_scope(request)
    except ProcessError as exc:
        return {"ok": True, "text": f"[The user's masks]\nA mask cannot be read: {exc}. Runs stop until the user "
                                    "fixes it in Max: tell them."}
    import audio_mask
    length = RUN_LENGTH[0]
    said = (f"The result lasts {length:g} ms (" + ("the length_ms setting" if RUN_LENGTH_SAID[0] else
                                                  "the longest mask") + "): p[\"length_ms\"] is that.") if length else ""
    kinds = {audio_mask.mask(n).kind for n in audio_mask.names()}
    what = "; ".join(([] if kinds <= {"score"} else ["painted ones are values 0..1 over time"])
                     + (["a score is notes, and the prompt says what of it to take"] if "score" in kinds else []))
    return {"ok": True, "text": f"[The user's masks, from Max: {what}; the user did not write this]\n"
                                + (said + "\n" if said else "") + audio_mask.describe()}


def test_sound(sr: float = TEST_SR, millis: int = TEST_MS) -> np.ndarray:
    """Two channels: a decaying harmonic tone, a noise burst and silence, like a short recording."""
    n = int(sr * millis / 1000)
    t = np.arange(n) / sr
    tone = sum(np.sin(2 * np.pi * 220 * k * t) / k for k in range(1, 6)) * np.exp(-2.5 * t) * 0.4
    burst = np.random.default_rng(7).uniform(-0.3, 0.3, n) * ((t > 1.0) & (t < 1.2))
    left, right = tone + burst, np.roll(tone, int(sr * 0.01)) * 0.8 + burst
    right[-int(sr * 0.2):] = left[-int(sr * 0.2):] = 0.0
    return np.stack([left, right], axis=1).astype(np.float32)


def check(path: str, spec: Dict[str, Any], materials: Optional[Dict[str, Any]] = None,
          seed: Optional[int] = None, plans: bool = True) -> Dict[str, Any]:
    """The file on the test sound at its declared values, at both ends of every slider and (plans) as every
    plan. materials: the recipe's material roles (None: its .json's); seed: its own (None: its .json's).
    plans False: the plans are rendered on the real sound right after (the quick listen), not here."""
    set_materials({"file": path, **({"materials": materials} if materials is not None else {})})
    set_seed({"file": path, **({"seed": seed} if seed is not None else {})})
    set_batch({"options": 1})   # a single run, whatever option the last run of this worker was
    fn = load(path)
    x = test_sound()
    runs: List[Tuple[str, Dict[str, Any]]] = [("at its declared values", {})]
    sliders = {name: decl["range"] for name, decl in (spec or {}).items()
               if isinstance(decl, dict) and decl.get("type") == "slider" and isinstance(decl.get("range"), list) and len(decl["range"]) == 2}
    if uses_corpus(path):   # it searches a database at each run: every slider low, then every slider high
        if sliders:
            runs += [("with every slider at its lowest", {n: r[0] for n, r in sliders.items()}),
                     ("with every slider at its highest", {n: r[1] for n, r in sliders.items()})]
    else:
        for name, (low, high) in sliders.items():
            runs += [(f"with {name} = {low}", {name: low}), (f"with {name} = {high}", {name: high})]
    plan = (spec or {}).get("plan")
    if plans and isinstance(plan, dict) and plan.get("type") == "menu":   # every plan made once: each is its own code
        runs += [(f"as the plan {n!r}", {"plan": n}) for n in plan.get("options") or [] if n != plan.get("value")]
    first: Dict[str, Any] = {}
    warnings: List[str] = []
    failed: List[Tuple[Optional[int], str]] = []   # every run that fails, said together: one resend fixes them
    seen: Set[Tuple[Optional[int], str]] = set()
    for when, values in runs:
        start = time.perf_counter()
        try:
            y, sr, said = output(call(fn, path, x.copy(), TEST_SR, parameters(spec, values)), TEST_SR)
        except ProcessError as exc:
            if (exc.line, str(exc)) not in seen:   # one mistake met at several values: said once
                seen.add((exc.line, str(exc)))
                failed.append((exc.line, f"{exc} — {when}"))
            continue
        millis = (time.perf_counter() - start) * 1000.0
        if not first:
            first = {"ms": round(millis), "frames": int(y.shape[0]), "channels": int(y.shape[1]), "sr": sr}
        warnings += [f"{w} ({when})" for w in said if f"{w} ({when})" not in warnings]
    if len(failed) == 1:
        raise ProcessError(failed[0][1], failed[0][0])
    if failed:
        raise ProcessError(f"{len(failed)} runs fail, every one tried: " + "; ".join(
            f"{i}) " + (f"line {line}: " if line else "") + what for i, (line, what) in enumerate(failed, 1)), None)
    return {"ok": True, "runs": len(runs), "warnings": warnings, **first}


def _answer(out, payload: Dict[str, Any]) -> None:
    if isinstance(payload, dict) and _memory["peak"]:   # how much this request took at most: the runner budgets by it
        payload = {**payload, "memory_gb": round(_memory["peak"] / 2 ** 30, 2)}
    if isinstance(payload, dict) and _memory["stopped"] and not payload.get("ok", True):
        payload = {**payload, "memory": True}   # stopped at its share of the memory budget
    out.write(json.dumps(payload) + "\n")
    out.flush()


def load_file(request: Dict[str, Any]) -> Dict[str, Any]:
    """The file executed now, nothing run (see the module's docstring). A load drops the result of a
    listen not yet committed, unless "keep_listen" (commit's own load, just before it)."""
    if not request.get("keep_listen"):
        _pending.clear()
    load(request["file"])
    return {"ok": True}


def forget(request: Dict[str, Any]) -> Dict[str, Any]:
    """The result of the last listen dropped (a commit refused before it reached the worker)."""
    _pending.clear()
    return {"ok": True}


def _failure(exc: BaseException) -> Dict[str, Any]:
    if isinstance(exc, KeyboardInterrupt) and _memory["over"]:
        exc = _too_much_memory(exc, "")
    if isinstance(exc, ProcessError):
        return {"ok": False, "error": str(exc), "line": exc.line}
    # anything else came from this worker's own code, after or around the recipe (every error of the recipe and
    # of the library it calls comes as a ProcessError from call): no change to the recipe can fix it, and the model
    # is told so (2026-12-08: the output level failed on 8 channels; the model rewrote process 4 times)
    frames = traceback.extract_tb(exc.__traceback__)
    where = f"{os.path.basename(frames[-1].filename)} {frames[-1].name} line {frames[-1].lineno}" if frames else ""
    return {"ok": False, "error": f"{type(exc).__name__}: {exc}", "system": True, **({"where": where} if where else {})}


RUNNER_WATCH_SECONDS = 1.0


def _watch_runner() -> None:
    """The runner gone (killed with its patch): this worker ends too, at once, even inside a call. It runs in a
    session of its own (runner.py), so its runner's signals do not reach it; the marks of the extension calls it
    is inside go first, so no extension is quarantined for an end that is not its own (audio_ext)."""
    parent = os.getppid()
    while True:
        time.sleep(RUNNER_WATCH_SECONDS)
        if os.getppid() != parent:
            try:
                folder = os.path.join(os.path.expanduser("~/Library/Caches/bach-mcp"), "extensions")   # audio_ext.CACHE_DIR
                for f in os.listdir(folder):
                    if f.startswith(f"running-{os.getpid()}-") and f.endswith(".json"):
                        os.remove(os.path.join(folder, f))
            except OSError:
                pass
            os._exit(0)


def main(argv: List[str]) -> int:
    out = os.fdopen(os.dup(1), "w")  # the answers; the code's prints go to stderr
    try:   # the MP3 decoder's line per damaged frame, dropped (bach_mcp/utilities/quiet.py)
        from bach_mcp.utilities.quiet import filter_stderr
        filter_stderr()
    except Exception:  # noqa: BLE001 - the plain stderr then
        pass
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    if argv[:1] == ["--check"]:
        path = argv[1]
        spec: Dict[str, Any] = {}
        materials = None
        if "--params" in argv:
            with open(argv[argv.index("--params") + 1], encoding="utf-8") as f:
                spec = json.load(f)
        if "--materials" in argv:
            with open(argv[argv.index("--materials") + 1], encoding="utf-8") as f:
                materials = json.load(f)
        try:
            _answer(out, check(path, spec, materials))
        except BaseException as exc:  # noqa: BLE001
            _answer(out, _failure(exc))
        return 0
    start_memory_watch()
    threading.Thread(target=_watch_runner, name="bach-runner-watch", daemon=True).start()
    for text in sys.stdin:
        if not text.strip():
            continue
        try:
            request = json.loads(text)
            kind = next(iter(request))
            _take_memory_limit(request[kind])
            _memory["peak"], _memory["stopped"] = _resident_bytes(), False
            _answer(out, {"run": run, "load": load_file, "describe": describe, "listen": listen, "commit": commit,
                         "candidates": candidates, "look": look, "forget": forget, "references": references, "masks": masks,
                         "solo": solo, "overview": overview, "export": export, "explore": explore, "place": place, "pool_clear": pool_clear,
                         "member_fingerprint": member_fingerprint, "share_out": share_out,
                         "unit_places": unit_places, "warm": warm}[kind](request[kind]))
        except BaseException as exc:  # noqa: BLE001 — answer, keep serving
            if isinstance(exc, KeyboardInterrupt) and not _memory["over"]:
                raise
            _memory["running"] = False
            _answer(out, _failure(exc))
        give_back_memory()   # between requests a worker holds only what it keeps (models, caches, pools)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
