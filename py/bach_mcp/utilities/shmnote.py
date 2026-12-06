"""A small dictionary one Python process holds and others read, in POSIX shared memory: no file.

    write("settings\n/playground\nfree", {...})     # the process that holds it
    read("settings\n/playground\nfree")             # any other: the dictionary, or None

The memory is "/bachmcp.n.<hash of the key>". It is removed when the writer calls remove, or ends
(atexit). A writer killed outright leaves it until the next write of the same key or a reboot.
Standard library only (macOS, Linux).
"""

from __future__ import annotations

import _posixshmem
import atexit
import hashlib
import json
import mmap
import os
import struct
import threading
import time
from typing import Any, Dict, Optional

SIZE = 1 << 20                       # made once at this size: macOS sizes a memory only once
_HEADER = struct.Struct("<4sIQ")     # magic, length, serial (odd while being written)
_MAGIC = b"BMNT"

_mine: Dict[str, mmap.mmap] = {}
_lock = threading.Lock()


def _name(key: str) -> str:
    return "/bachmcp.n." + hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]


def write(key: str, value: Dict[str, Any]) -> None:
    """ValueError when it does not fit."""
    data = json.dumps(value).encode("utf-8")
    if len(data) > SIZE - _HEADER.size:
        raise ValueError(f"too large to publish ({len(data)} bytes)")
    name = _name(key)
    with _lock:
        memory = _mine.get(name)
        if memory is None:
            try:
                _posixshmem.shm_unlink(name)      # left by a writer before: replaced
            except FileNotFoundError:
                pass
            fd = _posixshmem.shm_open(name, os.O_CREAT | os.O_EXCL | os.O_RDWR, mode=0o600)
            try:
                os.ftruncate(fd, SIZE)
                memory = _mine[name] = mmap.mmap(fd, SIZE)
            finally:
                os.close(fd)
        serial = _HEADER.unpack_from(memory, 0)[2] | 1
        _HEADER.pack_into(memory, 0, _MAGIC, 0, serial)
        memory[_HEADER.size:_HEADER.size + len(data)] = data
        _HEADER.pack_into(memory, 0, _MAGIC, len(data), serial + 1)


def read(key: str) -> Optional[Dict[str, Any]]:
    try:
        fd = _posixshmem.shm_open(_name(key), os.O_RDWR, mode=0o600)
    except OSError:
        return None
    try:
        memory = mmap.mmap(fd, SIZE)
    except (OSError, ValueError):
        return None
    finally:
        os.close(fd)
    try:
        for _ in range(50):
            magic, length, serial = _HEADER.unpack_from(memory, 0)
            if magic == _MAGIC and length and not serial & 1:
                data = bytes(memory[_HEADER.size:_HEADER.size + length])
                if _HEADER.unpack_from(memory, 0)[2] == serial:
                    found = json.loads(data)
                    return found if isinstance(found, dict) else None
            time.sleep(0.002)
        return None
    except ValueError:
        return None
    finally:
        memory.close()


def remove(key: str) -> None:
    """Only what this process wrote."""
    name = _name(key)
    with _lock:
        memory = _mine.pop(name, None)
        if memory is None:
            return
        memory.close()
        try:
            _posixshmem.shm_unlink(name)
        except FileNotFoundError:
            pass


@atexit.register
def _remove_all() -> None:
    with _lock:
        for name, memory in list(_mine.items()):
            memory.close()
            try:
                _posixshmem.shm_unlink(name)
            except FileNotFoundError:
                pass
        _mine.clear()
