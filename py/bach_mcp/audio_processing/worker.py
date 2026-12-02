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

A request:  {"run": {"file": ..., "spec": {params}, "values": {...}, "source": <shm>, "target": <pshm>}}
            The source is a bachmcp.shmbuffer~; the target is always a bachmcp.pshmbuffer~: one run
            writes <target>.1 and leaves exactly one memory. With "variations": N (> 1), the file
            runs N times with p["variation"] = 1 .. N, each into <target>.<n> (the set made, or
            resized to N); answers the first one's frames, the ms of all, and "variations": N.
            Optional "pins": {role: [unit ids]}, the units chosen for the recipe's material roles
            ("materials" of its .json, or of the request): audio_compose.material gives them first.
            With "member": n (a point of the space, runner.py), into <target>.<n> only, the other
            members kept ("fresh": the set left with that one; "size": n, the set cut to n members
            after it); the answer adds "member" and "materials" ({role: [unit ids]} the roles gave)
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
import time
import traceback
from typing import Any, Callable, Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "library"))                  # import audio_core
sys.path.insert(1, os.path.abspath(os.path.join(HERE, "..", "..")))  # bach_mcp

import numpy as np  # noqa: E402

from bach_mcp.utilities.shmbuffer import NoShmBuffer, PShmBuffer, ShmBuffer  # noqa: E402

MAX_CHANNELS = 64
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
    try:
        spec.loader.exec_module(module)
    except Exception as exc:  # noqa: BLE001 — the model's code, any error
        raise _error(exc, path, "while loading the file") from None
    fn = getattr(module, "process", None)
    if not callable(fn):
        raise ProcessError("the file defines no function process(x, sr, p)")
    _loaded[path] = (key, fn)
    return fn


def _error(exc: BaseException, path: str, when: str = "") -> ProcessError:
    """The exception as the model can fix it: its type, its message and the line of the file."""
    line = None
    if isinstance(exc, SyntaxError) and exc.filename == path:
        line = exc.lineno
    for frame in traceback.extract_tb(exc.__traceback__):
        if os.path.abspath(frame.filename) == os.path.abspath(path):
            line = frame.lineno
    text = f"{type(exc).__name__}: {exc}" + (f" ({when})" if when else "")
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


def output(result: Any, sr: float) -> Tuple[np.ndarray, float, List[str]]:
    """What process returned as (frames, channels) float32 and its rate, with warnings.
    Raises ProcessError when it is not samples."""
    _made.clear()
    _result.clear()
    if type(result).__name__ in ("Canvas", "Sound") and type(result).__module__ == "audio_compose":
        _result["made"] = result   # the listen test measures a Canvas's layers
        import audio_compose
        samples = result.render() if isinstance(result, audio_compose.Canvas) else result.samples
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
    warnings = []
    peak = float(np.max(np.abs(y)))
    if peak == 0:
        warnings.append("the result is silent")
    elif peak > 1.0:
        warnings.append(f"the result peaks at {20 * np.log10(peak):+.1f} dBFS: it clips when played")
    return y, sr, warnings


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


def call(fn: Callable[..., Any], path: str, x: np.ndarray, sr: float, p: Dict[str, Any]) -> Any:
    start_chances(p)
    if "audio_compose" in sys.modules:   # each run takes its roles' units from the first again
        sys.modules["audio_compose"].start_run()
    try:
        return fn(x, sr, dict(p))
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
    """The recipe's .json (<recipes>/<name>.json, also for its draft in .history), {} when there is none."""
    path = _manifest_path(file)[:-len(".manifest.json")] + ".json"
    try:
        with open(path, encoding="utf-8") as f:
            found = json.load(f)
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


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
        audio_compose.set_materials(roles, request.get("pins"))
        audio_compose.set_layers(layers)


def set_batch(request: Dict[str, Any]) -> None:
    """The option of a batch the request is (audio_compose.set_batch); none: a single run."""
    if "audio_compose" in sys.modules or request.get("options"):
        import audio_compose
        audio_compose.set_batch(int(request.get("option") or 1), int(request.get("options") or 1),
                                float(request.get("variety", 1.0)), request.get("base"))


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
        if "audio_compose" in sys.modules or (request["scope"] or {}).get("become") is False:
            import audio_compose
            audio_compose.set_become((request["scope"] or {}).get("become", True))


def _process(request: Dict[str, Any], x: np.ndarray, sr: float,
             variation: Optional[int] = None) -> Tuple[np.ndarray, float, List[str], float]:
    """The file's process on x: (result, its rate, warnings, ms it took)."""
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
    if option > 1 and not request.get("no_spread"):   # the recipe's spread: options differ by more than material
        spread = request.get("spread")
        if spread is None:
            spread = _recipe_json(path).get("spread") or {}
        if spread:
            from bach_mcp.audio_processing import space
            import audio_core
            p.update(space.spread_values(spread, request.get("spec") or {}, p, option, audio_core.seeds(p)))
    y, out_sr, warnings = output(call(fn, path, x, sr, p), sr)
    millis = (time.perf_counter() - start) * 1000.0
    if len(x) == 0 and not uses_corpus(path):
        warnings.insert(0, f"no sound in {request['source']}: the code got 0 frames")
    if _made:
        _made["values"] = p
    return y, out_sr, warnings, millis


def _manifest_path(file: str) -> str:
    """<recipes>/<name>.manifest.json for <name>.py, or for its draft in .history."""
    folder, base = os.path.split(os.path.abspath(file))
    if base.startswith(".") and base.endswith(".draft.py"):
        folder, base = os.path.dirname(folder), base[1:-len(".draft.py")] + ".py"
    return os.path.join(folder, os.path.splitext(base)[0] + ".manifest.json")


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


def _made_of(manifest: Dict[str, Any]) -> Optional[Dict[str, int]]:
    if not manifest:
        return None
    units = {s.get("unit") for p in manifest.get("placed", []) for s in p.get("sources", []) if s.get("unit") is not None}
    return {"sounds": len(manifest.get("placed", [])), "units": len(units), "files": len(manifest.get("files", []))}


def _ran(y: np.ndarray, sr: float, warnings: List[str], millis: float, manifest: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return {"ok": True, "ms": round(millis), "frames": int(y.shape[0]), "channels": int(y.shape[1]),
            "sr": sr, "warnings": warnings, **({"made_of": _made_of(manifest)} if manifest else {})}


def _write(target: str, results: List[Tuple[np.ndarray, float]]) -> None:
    """Each result into <target>.<n> of the pshmbuffer <target>, which ends with exactly that many
    (one run: <target>.1). Whatever else holds the name (an old plain shmbuffer) is replaced."""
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
        y, out_sr, said, millis = _process(option, x, sr, variation=n)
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
    size, members past it are dropped (a batch of size options: runner.py)."""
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
        answer.update(member=member, materials=roles_taken(_made), files=list(_made.get("files") or []))
    return answer


def candidates(request: Dict[str, Any]) -> Dict[str, Any]:
    """A material role's candidates as points of its space (space.placed: each channel 0..1 and the
    descriptors), with their files: {"file", "role", "parent": unit id or none, "scope"}. With a
    parent, the units directly inside that unit (a level down) instead of the role's search."""
    import audio_compose
    import audio_corpus
    from bach_mcp.audio_processing import space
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
    show = space.show_of(spec, columns)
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
    else:
        units = audio_compose.candidates(role, fields=fields)
    return {"ok": True, "role": role, "parent": about, "show": show, "units": space.placed(units, show)}


_pending: Dict[str, Any] = {}  # what the last listen made, until commit writes it


def _text(path: str) -> Optional[str]:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def listen(request: Dict[str, Any]) -> Dict[str, Any]:
    """The listen test: the file's process on the real source, kept here (the target is not
    touched, Max hears nothing), described and compared with the source. commit puts what it
    made into the target, so that it is never rendered a second time."""
    from bach_mcp.audio_processing import analysis
    _pending.clear()
    started = time.perf_counter()
    checked = None
    if request.get("check"):   # the test sound first, here: the instance's databases, no second process
        set_scope(request)
        try:
            checked = check(request["file"], request.get("spec") or {}, request.get("materials"), request.get("seed"))
        except ProcessError as exc:
            return {"ok": False, "error": str(exc), "line": exc.line, "stage": "check"}
    x, sr = _source(request["source"], request["target"])
    if len(x) == 0 and not uses_corpus(request["file"]):
        return {"ok": True, "skipped": f"no sound in {request['source']} yet",
                **({"checked": checked} if checked else {})}
    y, out_sr, warnings, millis = _process(request, x, sr)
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
    if request.get("check_materials", True):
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
    if not (found and "error" in found and "option" in found):   # an option that fails: its own line says so
        try:
            said = options_check(request, x, sr, y, (found or {}).get("made") if same_variety else None, out_sr)
        except Exception as exc:  # noqa: BLE001
            said = f"Options: not measured (the measure failed: {_why(exc)})."
        if said:
            ran["options_check"] = said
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
        return {**ran, "text": f"RESULT (not yet in Max): not described, the analysis failed ({why}); "
                               "the code itself ran", "features": {}, "similarity": None,
                "before": {"features": {}, "similarity": None}, "changes": [], "qualities": ends}
    return {**ran, "text": after["text"], "features": after["features"], "similarity": after["similarity"],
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
            yk, srk, said, millis = _process(option, x, sr)
        except ProcessError as exc:
            found = {"option": k, "options": size, "error": str(exc)}
            return {**found, "line": material_line(found)}
        roles = roles_taken(_made)
        made.append((yk, srk, roles))
        kept.append({"y": yk, "sr": srk, "warnings": said, "ms": millis, "manifest": dict(_made), "materials": roles})
    found = apart_of(made, corpus)
    return {**found, "line": material_line(found), **({"made": kept} if batch >= 2 else {})}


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
        return options_line(y, second, base + 1, clap_apart(_clap_space(), (y, rate or sr), (second, sr2)))
    variety = float(request.get("batch_variety", 1.0))
    option = {**request, "option": 2, "options": batch, "variety": variety, "base": base, "variation": base + 1}
    try:
        second, sr2, said, millis = _process(option, x, sr)
    except ProcessError as exc:
        return f'Options: option 2 (p["variation"] = {base + 1}) fails: {exc}.'
    _pending.update(options=[{"y": second, "sr": sr2, "warnings": said, "ms": millis, "manifest": dict(_made),
                              "materials": roles_taken(_made)}], variety=variety)
    return options_line(y, second, base + 1, clap_apart(_clap_space(), (y, rate or sr), (second, sr2)))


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
    they start: one line each (ends_line), with where in time the ends differ and how far apart they
    sound (CLAP, when the database has it); measured light (analysis.features(light=True)).
    The ends are all overhead (nothing of them reaches the target), so they keep to a budget: a
    quality's ends are rendered only while the listen test, begun at `started` (time.perf_counter),
    is expected to stay within LISTEN_BUDGET_SECONDS; the qualities left are named in a last line.
    done: (y, its rate, ms) of the listen's own render: an end at exactly its parameters is that
    render, not rendered again."""
    from bach_mcp.audio_processing import analysis, space
    qualities, spec = request["qualities"], request.get("spec") or {}
    models = request.get("models") or {}
    corpus = _clap_space()
    deadline = (time.perf_counter() if started is None else started) + LISTEN_BUDGET_SECONDS
    own = parameters(spec, request.get("values"))
    per_end = (float(done[2]) / 1000.0 if done else 0.0) + MEASURE_SECONDS
    out, left = [], []
    for name in list(qualities)[:most]:
        if time.perf_counter() + 2 * per_end > deadline:
            left.append(name)
            continue
        found, motions, sounds = [], [], []
        for end in (0.0, 1.0):
            values = {**(request.get("values") or {}), **space.values_at(qualities, spec, {name: end})}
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
            sounds.append((y, out_sr))
            per_end = max(per_end, time.perf_counter() - began)
        if len(found) == 2:
            out.append(ends_line(name, qualities[name], *found, over_time=analysis.differ_over_time(*motions),
                                 apart=clap_apart(corpus, *sounds)))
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
                      files=list(m["manifest"].get("files") or []))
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
            _models[path] = {"tagger": models.Tagger, "clap": models.Clap, "pitch": models.Pitch, "fx": models.Fx}[kind](path)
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
          seed: Optional[int] = None) -> Dict[str, Any]:
    """The file on the test sound at its declared values and at both ends of every slider.
    materials: the recipe's material roles (None: its .json's); seed: its own (None: its .json's)."""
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
    first: Dict[str, Any] = {}
    warnings: List[str] = []
    for when, values in runs:
        start = time.perf_counter()
        try:
            y, sr, said = output(call(fn, path, x.copy(), TEST_SR, parameters(spec, values)), TEST_SR)
        except ProcessError as exc:
            raise ProcessError(f"{exc} — {when}", exc.line) from None
        millis = (time.perf_counter() - start) * 1000.0
        if not first:
            first = {"ms": round(millis), "frames": int(y.shape[0]), "channels": int(y.shape[1]), "sr": sr}
        warnings += [f"{w} ({when})" for w in said if f"{w} ({when})" not in warnings]
    return {"ok": True, "runs": len(runs), "warnings": warnings, **first}


def _answer(out, payload: Dict[str, Any]) -> None:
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
    if isinstance(exc, ProcessError):
        return {"ok": False, "error": str(exc), "line": exc.line}
    return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def main(argv: List[str]) -> int:
    out = os.fdopen(os.dup(1), "w")  # the answers; the code's prints go to stderr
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
    for text in sys.stdin:
        if not text.strip():
            continue
        try:
            request = json.loads(text)
            kind = next(iter(request))
            _answer(out, {"run": run, "load": load_file, "describe": describe, "listen": listen, "commit": commit,
                         "candidates": candidates, "forget": forget, "references": references}[kind](request[kind]))
        except BaseException as exc:  # noqa: BLE001 — answer, keep serving
            if isinstance(exc, KeyboardInterrupt):
                raise
            _answer(out, _failure(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
