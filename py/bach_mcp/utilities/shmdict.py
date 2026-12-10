"""A bachmcp.shmdict from Python: the same dictionary Max holds, as a dict.

    d = ShmDict("params")               # join the memory of [bachmcp.shmdict params]
    d.read()                            # a dict: a copy of what Max has (nested, any size)
    d["tempo"]                          # one key
    d["tempo"] = 90                     # read, change, write back
    d.update(a=1, b=[1, 2, 3])
    d.write({"voices": [...]})          # replace it all; Max hears it (with @notify 1 it outputs it)

    while d.wait():                     # until Max puts something in (dictionary <name>, clear ...)
        work(d.read())

    d = ShmDict.create("params", {"x": 1})      # make it from Python: [bachmcp.shmdict params] joins it

In Max, `dictionary <name>` copies a Max dictionary into the memory and `bang` writes the memory
into a dictionary (the target, or one of the object's own) and sends `dictionary <name>` out.

The memory is a POSIX shared memory object, "/bachmcp.d.<name>": a 64-byte header, then the
dictionary as JSON text (layout: sources/bachmcp.shmdict/source/bachmcp.shmdict.h). Nothing
goes through a socket or a file. Reading is whole or retried: `serial` is odd while someone
writes, so read() never returns a half-written text. The memory cannot be resized: a text that
does not fit makes a new, larger object under the same name; both sides follow that by
themselves. One writer at a time.

Uses the standard library only (macOS, Linux).
"""

from __future__ import annotations

import _posixshmem
import ctypes
import json
import mmap
import os
import select
import struct
import time

PREFIX = "/bachmcp.d."
NOTIFY_PREFIX = "bachmcp.shmdict."
NOTIFY_FROM_MAX = ".max"
NAME_MAX = 31                       # macOS: the leading slash included
MAGIC = b"BMSD"
VERSION = 1
HEADER_SIZE = 64
MIN_CAPACITY = 65536
LIVE, RETIRED = 1, 0

# magic, version, data_offset, zero, length, capacity, serial, state, creator_pid
_HEADER = struct.Struct("<4sIIIQQQII")
_LENGTH, _CAPACITY, _SERIAL, _STATE = 16, 24, 32, 40


try:                                # macOS: Darwin notifications, what the Max object listens to
    _notify_post = ctypes.CDLL(None).notify_post
    _notify_post.argtypes = [ctypes.c_char_p]
    _notify_register_fd = ctypes.CDLL(None).notify_register_file_descriptor
    _notify_register_fd.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_int), ctypes.c_int,
                                    ctypes.POINTER(ctypes.c_int)]
    _notify_cancel = ctypes.CDLL(None).notify_cancel
    _notify_cancel.argtypes = [ctypes.c_int]
except (AttributeError, OSError):
    _notify_post = _notify_register_fd = _notify_cancel = None


class NoShmDict(Exception):
    """No live shared memory under this name."""


def shm_name(name: str) -> str:
    full = PREFIX + name
    if not name or "/" in name or len(full) > NAME_MAX:
        raise ValueError(f"shmdict name {name!r}: 1 to {NAME_MAX - len(PREFIX)} characters, no slash")
    return full


def _capacity_for(length: int) -> int:
    cap = MIN_CAPACITY
    while cap < length * 2:
        cap <<= 1
    return cap


def _dumps(obj) -> bytes:
    if not isinstance(obj, dict):
        raise TypeError("a shmdict holds a dict (a JSON object)")
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


class ShmDict:
    """The memory of the bachmcp.shmdict of this name. Raises NoShmDict if there is none."""

    def __init__(self, name: str):
        self.name = name
        self.shm = shm_name(name)
        self._map: mmap.mmap | None = None
        self._listen: tuple[int, int] | None = None     # fd, token of the notification from Max
        self._attach()

    # ---------------------------------------------------------------- making and joining

    @classmethod
    def create(cls, name: str, data: dict | None = None) -> "ShmDict":
        """New memory under the name holding `data` (default {}), replacing what was there. Max follows."""
        d = cls.__new__(cls)
        d.name, d.shm, d._map, d._listen = name, shm_name(name), None, None
        d._make(_dumps(data if data is not None else {}))
        d._announce()
        return d

    def _attach(self) -> None:
        self._map = None            # text handed out is copied, so nothing keeps the old mapping
        try:
            fd = _posixshmem.shm_open(self.shm, os.O_RDWR, mode=0o600)
        except FileNotFoundError:
            raise NoShmDict(self.name) from None
        try:
            size = os.fstat(fd).st_size
            if size < HEADER_SIZE:
                raise NoShmDict(self.name)
            with mmap.mmap(fd, HEADER_SIZE, prot=mmap.PROT_READ) as head:
                magic, version, offset, _, length, capacity, _, state, _ = _HEADER.unpack_from(head)
            if (magic != MAGIC or version != VERSION or state != LIVE or offset < HEADER_SIZE
                    or length > capacity or offset + capacity > size):
                raise NoShmDict(self.name)
            self._map = mmap.mmap(fd, offset + capacity)
            self._offset = offset
        finally:
            os.close(fd)

    def _make(self, text: bytes) -> None:
        """A new object holding this text; the old one (if any) is retired and unlinked."""
        serial = 0
        try:
            self._refresh()
            serial = self._get("<Q", _SERIAL)
            self._put("<I", _STATE, RETIRED)
        except NoShmDict:
            pass
        self._map = None
        try:
            _posixshmem.shm_unlink(self.shm)
        except FileNotFoundError:
            pass
        capacity = _capacity_for(len(text))
        fd = _posixshmem.shm_open(self.shm, os.O_CREAT | os.O_EXCL | os.O_RDWR, mode=0o600)
        try:
            os.ftruncate(fd, HEADER_SIZE + capacity)
            self._map = mmap.mmap(fd, HEADER_SIZE + capacity)
        finally:
            os.close(fd)
        self._offset = HEADER_SIZE
        self._map[HEADER_SIZE:HEADER_SIZE + len(text)] = text
        _HEADER.pack_into(self._map, 0, b"\0\0\0\0", VERSION, HEADER_SIZE, 0, len(text), capacity,
                          (serial & ~1) + 2, LIVE, os.getpid())
        self._map[0:4] = MAGIC      # last: now it is ready

    def _refresh(self) -> None:
        """Make sure the mapping is the live memory: Max may have replaced it."""
        if self._map is None or self._get("<I", _STATE) != LIVE:
            self._attach()

    def _get(self, fmt: str, offset: int):
        return struct.unpack_from(fmt, self._map, offset)[0]

    def _put(self, fmt: str, offset: int, value) -> None:
        struct.pack_into(fmt, self._map, offset, value)

    def _announce(self) -> None:
        if _notify_post:
            _notify_post((NOTIFY_PREFIX + self.name).encode())

    # ---------------------------------------------------------------- the header

    @property
    def serial(self) -> int:
        """Raised by whoever writes (twice: odd while writing): compare two readings to know
        if it changed."""
        self._refresh()
        return self._get("<Q", _SERIAL)

    @property
    def nbytes(self) -> int:
        """Bytes of JSON in the memory."""
        self._refresh()
        return self._get("<Q", _LENGTH)

    def touch(self) -> None:
        """Tell the Max object the dictionary changed (write() does it itself): with
        @notify 1 it then outputs it."""
        self._announce()

    # ---------------------------------------------------------------- the dictionary

    def text(self) -> str:
        """The JSON text as it is: whole, never a half-written one."""
        for _ in range(4000):
            self._refresh()
            before = self._get("<Q", _SERIAL)
            length = self._get("<Q", _LENGTH)
            if not before & 1 and length <= len(self._map) - self._offset:
                data = bytes(self._map[self._offset:self._offset + length])
                if self._get("<Q", _SERIAL) == before:
                    return data.decode("utf-8")
            time.sleep(0.0005)
        raise OSError(f"shmdict {self.name}: being written all the time")

    def read(self) -> dict:
        """The dictionary: a copy, as nested dicts and lists."""
        return json.loads(self.text())

    def write(self, data: dict) -> None:
        """Replace the dictionary. A text that does not fit makes a new, larger memory."""
        text = _dumps(data)
        try:
            self._refresh()
            fits = len(text) <= self._get("<Q", _CAPACITY)
        except NoShmDict:
            fits = False
        if not fits:
            self._make(text)
        else:
            self._put("<Q", _SERIAL, self._get("<Q", _SERIAL) + 1)         # odd: being written
            self._map[self._offset:self._offset + len(text)] = text
            self._put("<Q", _LENGTH, len(text))
            self._put("<Q", _SERIAL, self._get("<Q", _SERIAL) + 1)         # even: whole again
        self._announce()

    def update(self, *args, **kwargs) -> None:
        """dict.update on the shared dictionary: read, change, write."""
        data = self.read()
        data.update(*args, **kwargs)
        self.write(data)

    def clear(self) -> None:
        self.write({})

    def __getitem__(self, key):
        return self.read()[key]

    def __setitem__(self, key, value) -> None:
        data = self.read()
        data[key] = value
        self.write(data)

    def __delitem__(self, key) -> None:
        data = self.read()
        del data[key]
        self.write(data)

    def __contains__(self, key) -> bool:
        return key in self.read()

    def __len__(self) -> int:
        return len(self.read())

    def __iter__(self):
        return iter(self.read())

    def get(self, key, default=None):
        return self.read().get(key, default)

    def keys(self):
        return self.read().keys()

    def items(self):
        return self.read().items()

    # ---------------------------------------------------------------- waiting for Max

    def listen(self) -> None:
        """Start hearing Max's changes. wait() does it by itself; call it earlier so that
        nothing Max does between now and the first wait() is missed."""
        if self._listen is None:
            if _notify_register_fd is None:
                raise OSError("waiting for Max needs macOS notifications")
            fd, token = ctypes.c_int(), ctypes.c_int()
            key = (NOTIFY_PREFIX + self.name + NOTIFY_FROM_MAX).encode()
            if _notify_register_fd(key, ctypes.byref(fd), 0, ctypes.byref(token)) != 0:
                raise OSError("can't listen for Max's changes")
            self._listen = (fd.value, token.value)

    def wait(self, timeout: float | None = None) -> bool:
        """Sleep until the Max object changes the memory (dictionary, source, clear, set_name).
        True: it did, since the last wait() or listen(). False: timeout (seconds)."""
        self.listen()
        fd = self._listen[0]
        if not select.select([fd], [], [], timeout)[0]:
            return False
        while select.select([fd], [], [], 0)[0]:    # several changes: one answer
            os.read(fd, 4)
        return True

    # ---------------------------------------------------------------- leaving

    def close(self) -> None:
        """Let go of the memory; it stays for Max."""
        self._map = None
        if self._listen is not None:
            _notify_cancel(self._listen[1])
            self._listen = None

    def unlink(self) -> None:
        """Remove memory this side made, when no Max object owns it."""
        try:
            self._refresh()
            self._put("<I", _STATE, RETIRED)
        except NoShmDict:
            pass
        self._map = None
        try:
            _posixshmem.shm_unlink(self.shm)
        except FileNotFoundError:
            pass
