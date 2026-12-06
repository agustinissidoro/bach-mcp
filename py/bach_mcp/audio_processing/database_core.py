"""database_core: bachmcp.database's analysis from Python, through the core the package ships inside
externals/bachmcp.database.mxo (no Max, no sources). The same analysis and the same .db files as the
object: what Python adds, [bachmcp.database] and audio_corpus read.

    from bach_mcp.audio_processing import database_core
    database_core.add(db, [path, ...])        # analysed into db (built first when there is none)
    database_core.reanalyse(db, minutes=60)   # the stale parts, for an hour at most (the rest stays stale)
    database_core.remove(db, [path, ...])
    database_core.call({"op": "info", "db": db})
    database_core.layers(path, db)            # the core's layers of a sound (to compare with audio_corpus's)

The core loads its ONNX core (CLAP, CED, PENN) from bachmcp.onnxb~.mxo beside it, as in Max. One
writer at a time per .db: SQLite waits (5 s) while [bachmcp.database] writes the same file.

The core brings its own ONNX Runtime (support/libonnxruntime): in a process that also uses Python's
onnxruntime (listen.py: the hub, the MCP server) the two clash ("implemented in both", crashes). So
add, remove and embed run the core in a child Python process by default (isolated=True).
"""

from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import threading
from typing import Any, Dict, List, Optional

from ..config import REPO_ROOT

CORE = os.path.join(REPO_ROOT, "externals", "bachmcp.database.mxo", "Contents", "Frameworks", "libbachmcp.database.dylib")

_lib = None
_lock = threading.Lock()


class CoreError(RuntimeError):
    pass


def _core():
    global _lib
    with _lock:
        if _lib is None:
            if not os.path.isfile(CORE):
                raise CoreError(f"no database core at {CORE}: the package's externals/bachmcp.database.mxo")
            lib = ctypes.CDLL(CORE)
            try:
                lib.bachmcp_database_call.restype = ctypes.c_void_p
                lib.bachmcp_database_call.argtypes = [ctypes.c_char_p]
                lib.bachmcp_database_free.argtypes = [ctypes.c_void_p]
            except AttributeError:
                raise CoreError(f"{CORE} is older than this bachmcp (no bachmcp_database_call): update the package") from None
            _lib = lib
        return _lib


def call(request: Dict[str, Any], isolated: bool = False) -> Dict[str, Any]:
    """One request (see capi.cpp), its JSON answer. Raises CoreError on {"error"}. isolated: in a child
    process (python -m bach_mcp.audio_processing.database_core), away from this one's onnxruntime."""
    if isolated:
        here = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))   # py/
        ran = subprocess.run([sys.executable, "-m", "bach_mcp.audio_processing.database_core"],
                             input=json.dumps(request), capture_output=True, text=True, cwd=here,
                             env={**os.environ, "PYTHONPATH": here + os.pathsep + os.environ.get("PYTHONPATH", "")})
        lines = [l for l in ran.stdout.splitlines() if l.startswith(("{", "["))]
        if not lines:
            raise CoreError(f"the database core's process failed: {(ran.stderr or ran.stdout).strip()[-300:]}")
        answer = json.loads(lines[-1])
        if isinstance(answer, dict) and "error" in answer and len(answer) == 1:
            raise CoreError(answer["error"])
        return answer
    lib = _core()
    pointer = lib.bachmcp_database_call(json.dumps(request).encode("utf-8"))
    if not pointer:
        raise CoreError("the database core answered nothing")
    try:
        answer = json.loads(ctypes.string_at(pointer).decode("utf-8"))
    finally:
        lib.bachmcp_database_free(pointer)
    if isinstance(answer, dict) and "error" in answer and len(answer) == 1:
        raise CoreError(answer["error"])
    return answer


def add(db: str, paths: List[str], recursive: bool = True, settings: Optional[Dict[str, Any]] = None,
        isolated: bool = True) -> Dict[str, Any]:
    """The sounds analysed into db (a new db, with `settings` or the defaults, when there is none): the report."""
    request: Dict[str, Any] = {"op": "add", "db": os.path.abspath(db), "paths": [os.path.abspath(p) for p in paths],
                               "recursive": recursive}
    if settings:
        request["settings"] = settings
    return call(request, isolated)["report"]


def reanalyse(db: str, which: str = "stale", paths: Optional[List[str]] = None, minutes: float = 0, files: int = 0,
              isolated: bool = True) -> Dict[str, Any]:
    """The parts of db's sounds not made with its settings ("stale"), or everything ("all"), of the sounds
    under `paths` (all when none). `minutes` / `files`: the job stops by itself there, the rest is left
    stale for the next call (the report's "left"). The report."""
    request: Dict[str, Any] = {"op": "reanalyse", "db": os.path.abspath(db), "which": which,
                               "paths": [os.path.abspath(p) for p in paths or []]}
    if minutes:
        request["for"] = float(minutes)
    if files:
        request["files"] = int(files)
    return call(request, isolated)["report"]


def remove(db: str, paths: List[str], isolated: bool = True) -> Dict[str, Any]:
    return call({"op": "remove", "db": os.path.abspath(db), "paths": [os.path.abspath(p) for p in paths]}, isolated)["report"]


def embed(text: Optional[str] = None, file: Optional[str] = None, clap: str = "laion-clap-freesound",
          isolated: bool = True) -> List[float]:
    """A CLAP's unit embedding of words or of a sound file (laion-clap-freesound: Freesound's space)."""
    request: Dict[str, Any] = {"op": "embed", "clap": clap}
    if text is not None:
        request["text"] = text
    else:
        request["file"] = os.path.abspath(file or "")
    return call(request, isolated)["embedding"]


def embed_texts(texts: List[str], clap: str = "laion-clap-freesound", isolated: bool = True) -> List[List[float]]:
    """embed for several words at once: one child process (the CLAP loaded once), the embeddings in order."""
    if not texts:
        return []
    answers = call_many([{"op": "embed", "clap": clap, "text": t} for t in texts], isolated)
    return [a["embedding"] for a in answers]


def call_many(requests: List[Dict[str, Any]], isolated: bool = True) -> List[Dict[str, Any]]:
    """Several requests, their answers in order, in ONE child process when isolated (what a request loads,
    a model, is loaded once). Raises CoreError on the first {"error"}."""
    if not isolated:
        return [call(r, False) for r in requests]
    answers = call(requests, True)   # type: ignore[arg-type] - the child answers a list for a list
    if not isinstance(answers, list) or len(answers) != len(requests):
        raise CoreError("the database core's process answered the wrong number of requests")
    for a in answers:
        if isinstance(a, dict) and "error" in a and len(a) == 1:
            raise CoreError(a["error"])
    return answers


def layers(path: str, db: Optional[str] = None, settings: Optional[Dict[str, Any]] = None, gate: bool = False,
           out: Optional[str] = None, isolated: bool = True) -> Dict[str, Any]:
    """The sound at `path` taken apart by bachmcp.database's core, as its level `layer` is (layers.cpp),
    with db's analysis settings (and `settings` over them), at the analysis rate. Not needed to read a
    database (audio_corpus.split_layers does the same in Python); for comparing the two. gate: kept only
    as the database would keep them. Answers {"kept", "why", "rate", "layers": [{"index", "name", "share",
    "file"}]}. The wavs are kept in a cache (by the file, its date and size, and the settings)."""
    import hashlib
    import tempfile
    path = os.path.abspath(path)
    st = os.stat(path)
    fingerprint = ""
    if db:
        import sqlite3
        try:
            # read-write with query_only, not mode=ro: a read-only connection leaves the -wal and -shm
            # files behind (it can't remove them), a read-write one removes them when it is the last
            c = sqlite3.connect(f"file:{os.path.abspath(db)}?mode=rw", uri=True)
            try:
                c.execute("PRAGMA query_only = 1")
                row = c.execute("SELECT value FROM meta WHERE key = 'part_base'").fetchone()
                fingerprint = row[0] if row else ""
            finally:
                c.close()
        except sqlite3.Error:
            pass
    key = hashlib.sha1(json.dumps([path, st.st_size, st.st_mtime, fingerprint, db and os.path.abspath(db),
                                   settings, gate], sort_keys=True).encode()).hexdigest()[:20]
    out = out or os.path.join(tempfile.gettempdir(), "bachmcp-layers", key)
    done = os.path.join(out, "answer.json")
    if os.path.isfile(done):
        try:
            answer = json.load(open(done))
            if all(os.path.isfile(l["file"]) for l in answer.get("layers", [])):
                return answer
        except (OSError, ValueError):
            pass
    os.makedirs(out, exist_ok=True)
    request: Dict[str, Any] = {"op": "layers", "file": path, "out": out, "gate": gate}
    if db:
        request["db"] = os.path.abspath(db)
    if settings:
        request["settings"] = settings
    answer = call(request, isolated)
    with open(done, "w") as f:
        json.dump(answer, f)
    return answer


__all__ = ["call", "add", "reanalyse", "remove", "embed", "layers", "CoreError", "CORE"]


if __name__ == "__main__":   # the child of call(isolated=True): one request on stdin, its answer on stdout
    asked = json.loads(sys.stdin.read())
    if isinstance(asked, list):   # call_many: one answer per request, a failure in its place
        out = []
        for one in asked:
            try:
                out.append(call(one, False))
            except CoreError as exc:
                out.append({"error": str(exc)})
        print(json.dumps(out))
    else:
        try:
            print(json.dumps(call(asked, False)))
        except CoreError as exc:
            print(json.dumps({"error": str(exc)}))

