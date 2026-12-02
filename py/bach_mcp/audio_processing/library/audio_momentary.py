"""audio_momentary: the sounds bachmcp.database holds momentarily beside a database (`import audio_momentary`).

[bachmcp.database] add_momentary analyses files, folders or a buffer~ with a database's own settings and
keeps them in Max's memory, not in the .db. After each change the object copies them, as an SQLite
database with the core's tables, into shared memory; this module reads that copy. They go when the last
bachmcp.database with that database open closes it (forget, close, the patch or Max closing); a crash
leaves the shared memory until the database is opened again in Max, a reboot, or clear().

    import audio_momentary
    audio_momentary.info(db)              # {"generation", "sounds", "size", "data", "path"} or None
    c = audio_momentary.connect(db)       # their database alone (sqlite3, its own ids), or None
    audio_momentary.attach(conn, db)      # into a connection to the .db: units, files and parts then read
                                          # both (temp views), the momentary ones at negative ids, in
                                          # place of a saved sound of the same path; again to refresh
    audio_momentary.detach(conn)
    audio_momentary.clear(db)             # remove what a crash left of a database's (True: there was)
    audio_momentary.clear_all()           # the same for every database in the package's databases folders

audio_corpus.Corpus attaches them by itself, so find(), near and the materials see them as the
database's own sounds; refresh() follows their changes.

The shared memory (momentary.cpp says the same): a header segment "/bmdb.<12 hex>" (FNV-1a 64 of the
database's real path, low 48 bits) of 4096 bytes:
  0 magic b"BMDBMOM1" | 8 sequence (odd while being written) | 16 generation | 24 size | 32 sounds
  | 40 the copy's segment name (32 bytes, NUL-ended) | 72 the database's path (2048 bytes)
integers uint64 little-endian; the copy's segment holds `size` bytes of an SQLite database.
"""

from __future__ import annotations

import mmap
import os
import sqlite3
import struct
import time
from typing import Any, Dict, Iterable, List, Optional

import _posixshmem   # CPython's own shm_open / shm_unlink (multiprocessing.shared_memory uses it)

MAGIC = b"BMDBMOM1"
HEADER_BYTES = 4096
SCHEMA = "momentary"   # the attached database's name


def key(db_path: str) -> str:
    """A database's path as the object knows it: ~ expanded, absolute, symlinks resolved."""
    p = os.path.realpath(os.path.abspath(os.path.expanduser(db_path)))
    return p.rstrip("/") or "/"


def _fnv1a(data: bytes) -> int:
    h = 1469598103934665603
    for b in data:
        h ^= b
        h = (h * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h


def shared_name(db_path: str) -> str:
    """The header segment's name for a database."""
    return "/bmdb." + format(_fnv1a(key(db_path).encode("utf-8")) & 0xFFFFFFFFFFFF, "012x")


def _map(name: str, size: int = 0) -> Optional[mmap.mmap]:
    try:
        fd = _posixshmem.shm_open(name, os.O_RDONLY, 0)
    except OSError:
        return None
    try:
        size = size or os.fstat(fd).st_size
        return mmap.mmap(fd, size, prot=mmap.PROT_READ) if size > 0 else None
    except (OSError, ValueError):
        return None
    finally:
        os.close(fd)


def _header(m: mmap.mmap) -> Optional[Dict[str, Any]]:
    """The header's fields, read whole between two equal even sequences (the object may be writing)."""
    for _ in range(200):
        seq = struct.unpack_from("<Q", m, 8)[0]
        if seq % 2:
            time.sleep(0.001)
            continue
        raw = m[:HEADER_BYTES]
        if struct.unpack_from("<Q", m, 8)[0] != seq:
            continue
        if raw[:8] != MAGIC:
            return None
        generation, size, sounds = struct.unpack_from("<QQQ", raw, 16)
        data = raw[40:72].split(b"\0", 1)[0].decode("utf-8", "replace")
        path = raw[72:72 + 2048].split(b"\0", 1)[0].decode("utf-8", "replace")
        return {"generation": generation, "size": size, "sounds": sounds, "data": data, "path": path}
    return None


def info(db_path: str) -> Optional[Dict[str, Any]]:
    """What the object published for this database: generation (one more at each change), sounds, size
    (bytes), data (the copy's segment), path; None when nothing is (no momentary sounds, or Max closed)."""
    m = _map(shared_name(db_path), HEADER_BYTES)
    if m is None:
        return None
    try:
        return _header(m)
    finally:
        m.close()


def snapshot(db_path: str) -> Optional[tuple]:
    """(generation, the bytes of their database), or None. A copy: Max changing them after doesn't change it."""
    for _ in range(20):   # the copy named may be replaced (and its name removed) between the two reads
        h = info(db_path)
        if not h or not h["size"] or not h["data"]:
            return None
        m = _map(h["data"], h["size"])
        if m is None:
            continue
        try:
            return h["generation"], bytes(m[:h["size"]])
        finally:
            m.close()
    return None


def connect(db_path: str) -> Optional[sqlite3.Connection]:
    """Their database alone, in this process's memory (ids as the object's own: positive), or None."""
    s = snapshot(db_path)
    if s is None:
        return None
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.deserialize(s[1])
    return conn


def _columns(conn: sqlite3.Connection, schema: str, table: str) -> List[tuple]:
    return [(r[1], r[2]) for r in conn.execute(f"PRAGMA {schema}.table_info({table})")]


def _q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _views(conn: sqlite3.Connection) -> None:
    """Temp views units, files, parts of the database and the momentary sounds (as the core's Reader)."""
    in_main = [c for c, _ in _columns(conn, "main", "units")]
    in_mom = {c for c, _ in _columns(conn, SCHEMA, "units")}
    every = in_main + [c for c, _ in _columns(conn, SCHEMA, "units") if c not in set(in_main)]
    negated = {"id", "file", "parent"}
    a = ", ".join(_q(c) if c in in_main else f"NULL AS {_q(c)}" for c in every)
    b = ", ".join(f"NULL AS {_q(c)}" if c not in in_mom else f"-{_q(c)} AS {_q(c)}" if c in negated else _q(c)
                  for c in every)
    fcols = [c for c, _ in _columns(conn, "main", "files")]
    fa = ", ".join(_q(c) for c in fcols)
    fb = ", ".join(f"-{_q(c)} AS {_q(c)}" if c == "id" else _q(c) for c in fcols)
    shadowed = f"(SELECT f.id FROM main.files f JOIN {SCHEMA}.files m ON m.path = f.path)"
    sql = ["DROP VIEW IF EXISTS temp.units", "DROP VIEW IF EXISTS temp.files", "DROP VIEW IF EXISTS temp.parts",
           f"CREATE TEMP VIEW units AS SELECT {a} FROM main.units WHERE file NOT IN {shadowed} "
           f"UNION ALL SELECT {b} FROM {SCHEMA}.units",
           f"CREATE TEMP VIEW files AS SELECT {fa} FROM main.files WHERE id NOT IN {shadowed} "
           f"UNION ALL SELECT {fb} FROM {SCHEMA}.files"]
    if conn.execute("SELECT 1 FROM main.sqlite_master WHERE type = 'table' AND name = 'parts'").fetchone():
        sql.append(f"CREATE TEMP VIEW parts AS SELECT file, part, fingerprint, seconds FROM main.parts WHERE file NOT IN "
                   f"{shadowed} UNION ALL SELECT -file AS file, part, fingerprint, seconds FROM {SCHEMA}.parts")
    _writing(conn, sql)


def _writing(conn: sqlite3.Connection, statements: Iterable[str]) -> None:
    """Temp objects are writes: a connection made read-only by query_only allows them for a moment."""
    only = conn.execute("PRAGMA query_only").fetchone()[0]
    if only:
        conn.execute("PRAGMA query_only = 0")
    try:
        for s in statements:
            conn.execute(s)
    finally:
        if only:
            conn.execute("PRAGMA query_only = 1")


def attached(conn: sqlite3.Connection) -> bool:
    return any(r[1] == SCHEMA for r in conn.execute("PRAGMA database_list"))


def detach(conn: sqlite3.Connection) -> None:
    """The connection back to the database alone."""
    if not attached(conn):
        return
    _writing(conn, ["DROP VIEW IF EXISTS temp.units", "DROP VIEW IF EXISTS temp.files", "DROP VIEW IF EXISTS temp.parts"])
    conn.execute(f"DETACH {SCHEMA}")


def attach(conn: sqlite3.Connection, db_path: str) -> int:
    """The momentary sounds of `db_path` into `conn` (a connection to that .db), as they are now: units,
    files and parts read both afterwards. Returns their generation, -1 when there are none (the connection
    is then the database alone). Call again to follow changes (generation() says when)."""
    s = snapshot(db_path)
    detach(conn)
    if s is None:
        return -1
    conn.execute(f"ATTACH ':memory:' AS {SCHEMA}")
    conn.deserialize(s[1], name=SCHEMA)
    _views(conn)
    return s[0]


def generation(db_path: str) -> int:
    """The momentary sounds' generation now (-1: none): different from attach()'s, they changed."""
    h = info(db_path)
    return h["generation"] if h and h["size"] else -1


def clear(db_path: str) -> bool:
    """Removes a database's momentary shared memory (what a crash left; or Max's while it runs, which it
    makes again at the next change). True when there was some."""
    name = shared_name(db_path)
    m = _map(name, HEADER_BYTES)
    if m is None:
        return False
    try:
        h = _header(m)
    finally:
        m.close()
    if h and h["data"]:
        try:
            _posixshmem.shm_unlink(h["data"])
        except OSError:
            pass
    try:
        _posixshmem.shm_unlink(name)
    except OSError:
        pass
    return True


def _database_folders() -> List[str]:
    here = os.path.dirname(os.path.abspath(__file__))
    package = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))   # py/bach_mcp/audio_processing/library
    return [os.path.join(package, "databases"), os.path.join(package, "playground", "databases")]


def clear_all(folders: Optional[Iterable[str]] = None) -> List[str]:
    """clear() of every .db in `folders` (default: the package's databases/ and playground/databases/).
    Shared memory can't be listed on macOS: a database elsewhere is cleared by its path. Returns the
    databases that had some."""
    found = []
    for folder in folders or _database_folders():
        if not os.path.isdir(folder):
            continue
        for root, _, names in os.walk(folder):
            for n in names:
                if n.endswith(".db") and clear(os.path.join(root, n)):
                    found.append(os.path.join(root, n))
    return found
