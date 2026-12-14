"""extensions.py: the user's extensions, found in <playground>/extensions when the server starts.

Nothing is plugged: every file there is an extension, read (not run) for its variables, then tested once
on a test sound in a process of its own (library/audio_ext.py --test). The contract, the variables and what
run gives are audio_ext's docstring; <playground>/extensions/_template.py is a working one to copy.

    <playground>/extensions/<name>.py             an extension named <name>
    <playground>/extensions/<name>/extension.py   the same, self-contained: everything it needs beside it
                                                  (a trained model, tables, its own modules; its folder is
                                                  on the import path while it loads). The whole folder is
                                                  the extension (audio_ext.fingerprint): a new model is a
                                                  changed extension, tested again
    <playground>/extensions/<name>/data/          what it was trained on, if kept: not part of it
    <playground>/extensions/<name>/train.py       how its model was made (a convention: never run by the core)
    a name starting with _ or .                   not an extension (the template, notes, drafts)

An extension is READY when its variables keep the contract, the modules it REQUIRES are there, its self-test
passes, no other ready one REPLACES the same job (two that do: neither, the core's own stays) and it is not
quarantined (audio_ext: a worker ended inside its call). Only ready ones reach the worker (scope
"extensions"), the model's lines (offered ones, with the instance's settings when its extensions setting
is 1: settings.prompt_block) and the measures check (offered measures).

The scan runs at set_playground (the hub and every Max runner, each its own process: the self-tests are
shared through ~/Library/Caches/bach-mcp/extensions/tests.json by file hash, so a file is tested once), and
again on rescan_extensions (which also lifts the quarantines). A file changed after the scan is used again
only after a rescan (its hash no longer the scanned one).
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import subprocess
import sys
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
LIBRARY = os.path.join(HERE, "library")
AUDIO_EXT = os.path.join(LIBRARY, "audio_ext.py")
FOLDER = "extensions"
FOLDER_FILE = "extension.py"
CACHE_DIR = os.path.join(os.path.expanduser("~/Library/Caches/bach-mcp"), "extensions")
TESTS = os.path.join(CACHE_DIR, "tests.json")
QUARANTINE = os.path.join(CACHE_DIR, "quarantine.json")
TEST_TIMEOUT_S = 60.0
WAIT_S = 180.0   # a run waits so long at most for a scan in progress
CORE_MODULES = ("audio_core", "audio_treat", "audio_engines", "audio_plugins", "audio_compose", "audio_corpus",
                "audio_reference", "audio_space", "audio_ext")


def _literal(name: str):
    """A constant of audio_ext.py, read from its source (the contract's one place)."""
    with open(AUDIO_EXT, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


CONTRACT = _literal("CONTRACT")
SLOTS = tuple(_literal("SLOTS"))
JOBS = dict(_literal("JOBS"))
CHANNEL_MODES = tuple(_literal("CHANNEL_MODES"))
LENGTHS = tuple(_literal("LENGTHS"))
VARIABLES = tuple(_literal("VARIABLES"))
TEST_VERSION = _literal("TEST_VERSION")


class Scan:
    """What one scan found: each extension's entry (with its "status": "ready" or why not)."""

    def __init__(self, playground: str, found: List[Dict[str, Any]]) -> None:
        self.playground, self.found, self.at = playground, found, time.time()

    @property
    def ready(self) -> List[Dict[str, Any]]:
        return [e for e in self.found if e.get("status") == "ready"]

    def for_worker(self) -> List[Dict[str, Any]]:
        """The ready entries as the worker takes them (audio_ext.configure)."""
        keep = ("name", "path", "sha", "slot", "description", "replaces", "jobs", "fn_args", "offered", "params",
                "measures", "channels", "length", "isolate", "timeout_s", "run_args")
        return [{k: e.get(k) for k in keep} for e in self.ready]

    def offered(self) -> List[Dict[str, Any]]:
        return [e for e in self.ready if e.get("offered")]

    def measure_names(self) -> List[str]:
        return [f"{e['name']}_{m}" for e in self.offered() if e.get("slot") == "measure" for m in (e.get("measures") or {})]

    def report(self) -> List[str]:
        """One line per extension, for the console."""
        out = []
        for e in self.found:
            if e.get("status") == "ready":
                what = f"replaces {', '.join(e['jobs'])}" if e.get("jobs") else ""
                if e.get("offered"):
                    what += (", " if what else "") + f"offered as s.{e['name']}()"
                out.append(f"extension {e['name']}: ready ({e['slot']}{', ' + what if what else ''})")
            else:
                out.append(f"extension {e.get('name') or e.get('path')}: not used: {e.get('status')}")
        return out


# ── Reading one file ── #

def _files(folder: str) -> List[Tuple[str, str]]:
    """(name, path) of every extension in the folder."""
    out = []
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    for n in names:
        if n.startswith(("_", ".")):
            continue
        path = os.path.join(folder, n)
        if os.path.isfile(path) and n.endswith(".py"):
            out.append((n[:-3], path))
        elif os.path.isdir(path) and os.path.isfile(os.path.join(path, FOLDER_FILE)):
            out.append((n, os.path.join(path, FOLDER_FILE)))
    return out


_ax_module: List[Any] = []


def _sha(path: str) -> str:
    """audio_ext.fingerprint: the file, or a folder extension's whole folder (its model too)."""
    if not _ax_module:
        spec = importlib.util.spec_from_file_location("_bachmcp_audio_ext_scan", AUDIO_EXT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _ax_module.append(module)
    return _ax_module[0].fingerprint(path)


_names_cache: Dict[str, frozenset] = {}


def core_names() -> frozenset:
    """Every name a recipe already has on a Sound or a library module: an extension may not take one."""
    if "names" in _names_cache:
        return _names_cache["names"]
    names = set()
    for module in CORE_MODULES:
        try:
            with open(os.path.join(LIBRARY, module + ".py"), encoding="utf-8") as f:
                tree = ast.parse(f.read())
        except (OSError, SyntaxError):
            continue
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and not node.name.startswith("_"):
                names.add(node.name)
            if isinstance(node, ast.ClassDef) and node.name == "Sound":
                names.update(n.name for n in node.body if isinstance(n, ast.FunctionDef))
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in ("__all__", "AP_VERBS")
                                                    for t in node.targets):
                try:
                    names.update(str(v) for v in ast.literal_eval(node.value))
                except ValueError:
                    pass
    names.update(JOBS)
    _names_cache["names"] = frozenset(names)
    return _names_cache["names"]


def read(name: str, path: str) -> Dict[str, Any]:
    """The extension's entry from its source (nothing run): its variables, run's arguments, and "status"
    ("checked" when the contract is kept, else why not)."""
    entry: Dict[str, Any] = {"name": name, "path": path}
    try:
        entry["sha"] = _sha(path)
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
    except (OSError, UnicodeDecodeError) as exc:
        return {**entry, "status": f"cannot be read ({exc})"}
    except SyntaxError as exc:
        return {**entry, "status": f"SyntaxError line {exc.lineno}: {exc.msg}"}
    values: Dict[str, Any] = {}
    run = None
    defs: Dict[str, ast.FunctionDef] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id in VARIABLES:
                    try:
                        values[t.id] = ast.literal_eval(node.value)
                    except ValueError:
                        return {**entry, "status": f"{t.id} (line {node.lineno}) is not a plain value (numbers, "
                                                   "text, lists, dicts: nothing computed)"}
        elif isinstance(node, ast.FunctionDef):
            defs[node.name] = node
            if node.name == "run":
                run = node
    why = _broken(name, values, run, defs)
    if why:
        return {**entry, "status": why}
    slot = values["SLOT"]
    replaces = values.get("REPLACES")
    def args_of(fn: ast.FunctionDef) -> List[str]:
        return [a.arg for a in fn.args.args + fn.args.kwonlyargs][2:] + (["**"] if fn.args.kwarg else [])

    jobs = {replaces: "run"} if isinstance(replaces, str) else dict(replaces or {})
    entry.update({
        "description": " ".join(str(values["DESCRIPTION"]).split()), "slot": slot,
        "replaces": replaces if isinstance(replaces, str) else None, "jobs": jobs,
        "fn_args": {fn: args_of(defs[fn]) for fn in set(jobs.values())},
        "offered": bool(values.get("OFFERED", not isinstance(replaces, str))),
        "params": {k: list(v) + [""] * (4 - len(v)) for k, v in (values.get("PARAMS") or {}).items()},
        "measures": {k: list(v) for k, v in (values.get("MEASURES") or {}).items()},
        "channels": values.get("CHANNELS", "any"), "length": values.get("LENGTH", "same"),
        "requires": list(values.get("REQUIRES") or []), "isolate": bool(values.get("ISOLATE", False)),
        "timeout_s": float(values.get("TIMEOUT_S", 60.0)), "enabled": bool(values.get("ENABLED", True)),
        "run_args": args_of(run), "status": "checked",
    })
    if not entry["enabled"]:
        entry["status"] = "ENABLED = False"
    return entry


def _broken(name: str, v: Dict[str, Any], run: Optional[ast.FunctionDef],
            defs: Optional[Dict[str, ast.FunctionDef]] = None) -> Optional[str]:
    """Why the variables break the contract, None when they keep it."""
    if not name.isidentifier() or name != name.lower():
        return "its name (the file's) is not a lowercase Python name (letters, digits, _)"
    if name in core_names():
        return f"its name {name!r} is the core's already (a Sound's or the library's): rename the file"
    if v.get("CONTRACT") != CONTRACT:
        return f"CONTRACT is {v.get('CONTRACT')!r}: this core keeps contract {CONTRACT}"
    if not isinstance(v.get("DESCRIPTION"), str) or not v["DESCRIPTION"].strip():
        return "DESCRIPTION is missing: one line saying what it does"
    if v.get("SLOT") not in SLOTS:
        return f"SLOT is {v.get('SLOT')!r}: one of {', '.join(SLOTS)}"
    if run is None:
        return "it has no run(x, sr, ...) at the top of the file"
    if len(run.args.args) < 2:
        return "run takes x and sr first: def run(x, sr, ...)"
    replaces = v.get("REPLACES")
    if isinstance(replaces, str):
        if replaces not in JOBS:
            return f"REPLACES {replaces!r}: the core's jobs are {', '.join(JOBS)}"
        if JOBS[replaces]["slot"] != v["SLOT"]:
            return f"REPLACES {replaces!r} is a {JOBS[replaces]['slot']} job: its SLOT is {JOBS[replaces]['slot']!r}"
    elif isinstance(replaces, dict):   # {job: function}: run stays the offered call, each function does a job
        for job, fn in replaces.items():
            if job not in JOBS:
                return f"REPLACES {job!r}: the core's jobs are {', '.join(JOBS)}"
            node = (defs or {}).get(fn) if isinstance(fn, str) else None
            if node is None:
                return f"REPLACES {job!r}: {fn!r} is no function at the top of the file"
            if len(node.args.args) < 2:
                return f"REPLACES {job!r}: {fn} takes x and sr first: def {fn}(x, sr, ...)"
    elif replaces is not None:
        return "REPLACES is a job (\"formants\") or {job: function} ({\"vowels\": \"probabilities\"})"
    for key, kind in (("OFFERED", bool), ("ISOLATE", bool), ("ENABLED", bool)):
        if key in v and not isinstance(v[key], kind):
            return f"{key} is True or False"
    if "TIMEOUT_S" in v and not (isinstance(v["TIMEOUT_S"], (int, float)) and 0 < v["TIMEOUT_S"] <= 3600):
        return "TIMEOUT_S is a number of seconds (0..3600)"
    if "REQUIRES" in v and not (isinstance(v["REQUIRES"], (list, tuple)) and all(isinstance(r, str) for r in v["REQUIRES"])):
        return "REQUIRES is a list of module names"
    if v.get("CHANNELS", "any") not in CHANNEL_MODES:
        return f"CHANNELS is one of {', '.join(CHANNEL_MODES)}"
    if v.get("LENGTH", "same") not in LENGTHS:
        return f"LENGTH is one of {', '.join(LENGTHS)}"
    params = v.get("PARAMS") or {}
    if not isinstance(params, dict):
        return "PARAMS is {name: (default, low, high, what)}"
    run_args = {a.arg for a in run.args.args[2:] + run.args.kwonlyargs}
    for k, p in params.items():
        if not isinstance(k, str) or not k.isidentifier():
            return f"PARAMS: {k!r} is not a Python name"
        if not isinstance(p, (list, tuple)) or not 1 <= len(p) <= 4:
            return f"PARAMS {k}: (default, low, high, what)"
        if len(p) >= 3 and all(isinstance(b, (int, float)) for b in p[1:3]) and p[1] > p[2]:
            return f"PARAMS {k}: low {p[1]} is above high {p[2]}"
        if k not in run_args and not run.args.kwarg:
            return f"PARAMS {k}: run has no argument {k}"
    measures = v.get("MEASURES") or {}
    if v["SLOT"] == "measure" and not isinstance(replaces, str):
        if not isinstance(measures, dict) or not measures:
            return "MEASURES is {name: (unit, low, high)}: the measures it gives"
        for k, m in measures.items():
            if not isinstance(k, str) or not k.isidentifier():
                return f"MEASURES: {k!r} is not a Python name"
            if not isinstance(m, (list, tuple)) or len(m) != 3 or not isinstance(m[0], str):
                return f"MEASURES {k}: (unit, low, high)"
    if replaces is None and v.get("OFFERED") is False:
        return "OFFERED = False and no REPLACES: nothing would use it"
    return None


# ── The scan ── #

def _missing(requires: List[str]) -> List[str]:
    out = []
    for r in requires:
        try:
            if importlib.util.find_spec(r) is None:
                out.append(r)
        except (ImportError, ValueError):
            out.append(r)
    return out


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


def _test_key(entry: Dict[str, Any]) -> str:
    return f"{entry['sha']}:{CONTRACT}:{TEST_VERSION}:{entry['name']}"


def _self_test(entry: Dict[str, Any], python: str) -> Dict[str, Any]:
    """The extension on the test sound, in a process of its own (its time limited)."""
    limit = min(TEST_TIMEOUT_S, float(entry.get("timeout_s") or TEST_TIMEOUT_S)) + 15.0   # its imports too
    keep = ("name", "path", "sha", "slot", "replaces", "jobs", "fn_args", "offered", "params", "measures",
            "channels", "length", "isolate", "run_args")
    try:
        done = subprocess.run([python, AUDIO_EXT, "--test", json.dumps({k: entry.get(k) for k in keep})],
                              capture_output=True, text=True, timeout=limit, cwd=LIBRARY)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"its self-test took more than {limit:g} s"}
    except OSError as exc:
        return {"ok": False, "error": f"its self-test could not start ({exc})"}
    lines = [l for l in done.stdout.splitlines() if l.strip().startswith("{")]
    if not lines:
        tail = (done.stderr or "").strip().splitlines()[-1:] or ["no answer"]
        return {"ok": False, "error": f"its self-test ended without an answer ({tail[0]})"}
    try:
        return json.loads(lines[-1])
    except ValueError:
        return {"ok": False, "error": "its self-test answered no JSON"}


def scan(playground: str, test: bool = True, python: Optional[str] = None) -> Scan:
    """Every extension of the playground, each with its status (ready or why not)."""
    playground = os.path.abspath(playground) if playground else playground   # the self-test runs elsewhere
    folder = os.path.join(playground, FOLDER) if playground else ""
    found = [read(name, path) for name, path in _files(folder)] if folder else []
    quarantined = _read_json(QUARANTINE)
    for e in found:
        if e.get("status") != "checked":
            continue
        q = quarantined.get(e["sha"])
        if q:
            e["status"] = f"quarantined: {q.get('why')} ({q.get('at')}); change its file or rescan_extensions"
            continue
        missing = _missing(e["requires"])
        if missing:
            e["status"] = f"needs {', '.join(missing)} (pip install it into the package's Python)"
    jobs: Dict[str, List[str]] = {}
    for e in found:
        if e.get("status") == "checked":
            for job in e.get("jobs") or {}:
                jobs.setdefault(job, []).append(e["name"])
    for job, names in jobs.items():
        if len(names) > 1:
            for e in found:
                if e.get("name") in names:
                    e["status"] = (f"{', '.join(names)} all replace {job}: none is used, the core's own stays "
                                   "(set ENABLED = False in all but one)")
    if test:
        _test_all([e for e in found if e.get("status") == "checked"], python or sys.executable)
    for e in found:
        if e.get("status") == "checked":
            e["status"] = "ready" if not test else e.get("status")
    return Scan(playground, found)


def _test_all(entries: List[Dict[str, Any]], python: str) -> None:
    """Each entry's self-test, from the shared record when its file was tested already."""
    lock_path = os.path.join(CACHE_DIR, "tests.lock")
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        lock = open(lock_path, "w")
    except OSError:
        lock = None
    try:
        if lock is not None:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)   # one process tests a file; the others read its result
        record = _read_json(TESTS)
        changed = False
        for e in entries:
            key = _test_key(e)
            got = record.get(key)
            if got is not None and "changed since the extensions were scanned" in str(got.get("error") or ""):
                got = None   # files changed while it was tested: the scan's fault, never the extension's: again
            if got is None:
                got = _self_test(e, python)
                if "changed since the extensions were scanned" not in str(got.get("error") or ""):
                    record[key] = {**got, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
                    changed = True
            e["test"] = got
            e["status"] = "ready" if got.get("ok") else f"its self-test failed: {got.get('error')}"
        if changed:
            live = {_test_key(e) for e in entries}
            # the record keeps every file's last result, the oldest dropped past 500
            items = sorted(record.items(), key=lambda kv: (kv[0] in live, str(kv[1].get("at"))))
            _write_json(TESTS, dict(items[-500:]))
    finally:
        if lock is not None:
            lock.close()


# ── This process's scan ── #

_scans: Dict[str, Scan] = {}
_running: Dict[str, threading.Thread] = {}
_lock = threading.Lock()
_latest: List[Optional[Scan]] = [None]


def start(playground: str, then=None, python: Optional[str] = None) -> None:
    """The scan of the playground, in the background (set_playground): then(scan) when it is done."""
    if not playground:
        return

    def work():
        try:
            made = scan(playground, python=python)
        except Exception as exc:  # noqa: BLE001 - never a failed start for the extensions
            made = Scan(playground, [{"name": "(scan)", "status": f"the scan failed: {type(exc).__name__}: {exc}"}])
        with _lock:
            _scans[playground] = made
            _latest[0] = made
            _running.pop(playground, None)
        if then is not None:
            try:
                then(made)
            except Exception:  # noqa: BLE001
                pass

    with _lock:
        if playground in _running:
            return
        t = threading.Thread(target=work, name="extensions-scan", daemon=True)
        _running[playground] = t
    t.start()


def rescan(playground: str, then=None, python: Optional[str] = None) -> None:
    """Scan again (rescan_extensions): the quarantines of the playground's extensions lifted first."""
    if not playground:
        return
    q = _read_json(QUARANTINE)
    folder = os.path.join(playground, FOLDER)
    kept = {sha: v for sha, v in q.items() if not str(v.get("path") or "").startswith(folder + os.sep)}
    if kept != q:
        _write_json(QUARANTINE, kept)
    with _lock:
        _scans.pop(playground, None)
    start(playground, then, python)


def current(playground: str, wait: bool = True) -> Scan:
    """The playground's scan: the one made at set_playground (waited for while it runs), else made now."""
    if not playground:
        return Scan("", [])
    with _lock:
        made, running = _scans.get(playground), _running.get(playground)
    if made is None and running is not None and wait:
        running.join(WAIT_S)
        with _lock:
            made = _scans.get(playground)
    if made is None and running is None:
        start(playground)
        return current(playground, wait) if wait else Scan(playground, [])
    return made or Scan(playground, [])


def latest() -> Optional[Scan]:
    """The last scan this process made (the skill's sheet reads it), or None."""
    return _latest[0]


def for_worker(playground: str) -> List[Dict[str, Any]]:
    try:
        return current(playground).for_worker()
    except Exception:  # noqa: BLE001 - never a run lost for the extensions
        return []


JOB_WAYS = {   # how the model reaches each core job an extension may do (sheet_lines)
    "formants": 'the formants (a role\'s "classes" by "formants": formant_f1, formant_f2)',
    "vowels": 'the vowel of each unit (a role\'s "classes" by "formants": class_a .. class_u, class, class_clarity)',
    "onsets": "the onsets (at.onsets_ms, every cut at onsets)",
}


def sheet_lines(made: Optional[Scan] = None) -> List[str]:
    """The model's lines for the offered extensions (settings.prompt_block, extensions 1), [] when there are none."""
    made = made or latest()
    quarantined = _read_json(QUARANTINE)   # read now: a run may have quarantined one since the scan
    offered = [e for e in (made.offered() if made else []) if e.get("sha") not in quarantined]
    missing = [(e.get("name") or os.path.basename(str(e.get("path") or "")),
                "quarantined: " + str(quarantined[e["sha"]].get("why") or "") if e.get("sha") in quarantined
                else str(e.get("status") or ""))
               for e in (made.found if made else []) if e.get("status") != "ready" or e.get("sha") in quarantined]
    missing = [(n, why) for n, why in missing if n and n != "(scan)" and not n.startswith("_")]
    out: List[str] = []
    if missing:   # 2026-12-13: a prompt named the vowelizer, quarantined, and the model was never told
        out.append("**the user's extensions not available now** (each is off until the user changes its file or "
                   "rescans the extensions): " + "; ".join(f"{n} ({why})" for n, why in missing)
                   + ". If the prompt asks for one of them, the core's own ways do that job: say so plainly in "
                     "your answer, naming the extension and why it was not used.")
    inside = [e for e in (made.ready if made else []) if e.get("jobs") and e.get("sha") not in quarantined]
    if inside:   # what the user's extensions do inside the core: the model reaches it by the core's own way
        out.append("**the user's extensions inside the core** (they do these jobs in place of the core's code; you "
                   "use them by the core's way, nothing else to call): " + "; ".join(
                       f"{e['name']}: " + ", ".join(JOB_WAYS.get(j, j) for j in e["jobs"]) for e in inside))
    if not offered:
        return out
    out += ["**the user's extensions**: made by the user for exactly what each line says. When one does what you need, "
           "call it rather than building the same from the library. A Sound's method (the Sound is x); a failure "
           "gives the sound back unchanged (no segments, no measures) and the run's warnings say so. One you call is "
           "called by EVERY plan (each its own way: its own settings, its own place in the chain); a plan without it "
           "is refused:"]
    for e in offered:
        args = ", ".join(f"{k}={p[0]!r}" + (f" ({p[1]}..{p[2]})" if isinstance(p[1], (int, float)) and
                                             isinstance(p[2], (int, float)) else "")
                         for k, p in (e.get("params") or {}).items())
        gives = {"process": "a Sound", "segment": "[{start_ms, end_ms, label, confidence, sound, and its own fields the line names}]",
                 "measure": "{" + ", ".join(e.get("measures") or {}) + "}"}[e["slot"]]
        out.append(f"  s.{e['name']}({args}) -> {gives}: {e['description']}")
        if e["slot"] == "measure":
            names = ", ".join(f"{e['name']}_{m} ({u[0] or 'no unit'} {u[1]}..{u[2]})" for m, u in e["measures"].items())
            out.append(f"    also measures of any unit (where, rank, unit[\"...\"]): {names}")
    return out


__all__ = ["FOLDER", "Scan", "scan", "read", "start", "rescan", "current", "latest", "for_worker", "sheet_lines",
           "core_names"]
