"""database_core: bachmcp.database's analysis from Python, through the core the package ships inside
externals/bachmcp.database.mxo (no Max, no sources). The same analysis and the same .db files as the
object: what Python adds, [bachmcp.database] and audio_corpus read.

    from bach_mcp.audio_processing import database_core
    database_core.add(db, [path, ...])        # analysed into db (built first when there is none)
    database_core.reanalyse(db, minutes=60)   # the stale parts, for an hour at most (the rest stays stale)
    database_core.remove(db, [path, ...])
    database_core.call({"op": "info", "db": db})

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
        lines = [l for l in ran.stdout.splitlines() if l.startswith("{")]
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


__all__ = ["call", "add", "reanalyse", "remove", "embed", "CoreError", "CORE"]


if __name__ == "__main__":   # the child of call(isolated=True): one request on stdin, its answer on stdout
    try:
        print(json.dumps(call(json.loads(sys.stdin.read()))))
    except CoreError as exc:
        print(json.dumps({"error": str(exc)}))

