"""The process's error output without the decoders' noise.

libsndfile decodes MP3 (Freesound's previews) with libmpg123, which writes to the process's stderr (file
descriptor 2, below Python) a line for every damaged frame it skips: "[src/libmpg123/layer3.c:...] error:
part2_3_length (3072) too large for available bit count (2712)". Harmless (the frame is skipped, the sound
reads), but a search reading hundreds of previews fills the Max console with them.

filter_stderr() puts a pipe in place of descriptor 2: a thread passes every line on to the real stderr but the
decoders' ones, which are dropped without a word (skipped() counts them). Python's own writes, C extensions' and
subprocesses' that inherit descriptor 2 all go through it.
"""

import os
import re
import sys
import threading
from typing import Optional

NOISE = re.compile(rb"\[src/libmpg123/[^\]]*\] error: |^\[?mpg123\b|libmpg123", re.IGNORECASE)
_state = {"installed": False, "count": 0}


def filter_stderr() -> bool:
    """Descriptor 2 through a filter dropping the decoders' lines. True when installed (once per
    process); False where it cannot be (no os.pipe, a closed stderr)."""
    if _state["installed"]:
        return True
    try:
        real = os.dup(2)
        r, w = os.pipe()
        os.dup2(w, 2)
        os.close(w)
    except OSError:
        return False
    _state["installed"] = True

    def write(data: bytes) -> None:
        try:
            os.write(real, data)
        except OSError:
            pass

    def run() -> None:
        rest = b""
        while True:
            try:
                chunk = os.read(r, 65536)
            except OSError:
                break
            if not chunk:
                break
            rest += chunk
            *lines, rest = rest.split(b"\n")
            out = []
            for line in lines:
                if NOISE.search(line):
                    _state["count"] += 1
                    continue
                out.append(line)
            if out:
                write(b"\n".join(out) + b"\n")
            if len(rest) > 65536:   # a line without end, long: passed on as it is
                write(rest)
                rest = b""
        if rest and not NOISE.search(rest):
            write(rest)

    threading.Thread(target=run, name="stderr-filter", daemon=True).start()
    return True


def skipped() -> int:
    """How many decoder lines were dropped so far."""
    return int(_state["count"])


def installed() -> Optional[bool]:
    return _state["installed"]
