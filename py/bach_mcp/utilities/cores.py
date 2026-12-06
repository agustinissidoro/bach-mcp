"""How much of the computer parallel audio work may take.

strong_cores(): the cores that are not efficiency cores. Apple Silicon names its core kinds by level
(hw.perflevelN.name): an M1-M4 has "Performance" and "Efficiency"; an M5 Pro has "Super" (6) and
"Performance" (12), both strong. Counting only level 0 left 12 strong cores of an M5 Pro idle.
memory_gb(): the computer's memory. Elsewhere: half the logical cores, and no memory known.
"""

from __future__ import annotations

import os
import subprocess
from typing import Dict, Optional

_found: Dict[str, Optional[float]] = {}


def _sysctl(key: str) -> str:
    try:
        return subprocess.run(["sysctl", "-n", key], capture_output=True, text=True, timeout=2).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def strong_cores() -> int:
    """The cores of every level not named Efficiency (macOS); else half the logical cores."""
    if "strong" not in _found:
        count = 0
        levels = _sysctl("hw.nperflevels")
        for level in range(int(levels) if levels.isdigit() else 0):
            name = _sysctl(f"hw.perflevel{level}.name").lower()
            cores = _sysctl(f"hw.perflevel{level}.physicalcpu")
            if cores.isdigit() and "efficiency" not in name:
                count += int(cores)
        _found["strong"] = count or max(1, (os.cpu_count() or 2) // 2)
    return int(_found["strong"])


def memory_gb() -> Optional[float]:
    """The computer's memory in GB, or None when it cannot say."""
    if "memory" not in _found:
        size = _sysctl("hw.memsize")
        _found["memory"] = int(size) / 1e9 if size.isdigit() else None
    return _found["memory"]


__all__ = ["strong_cores", "memory_gb"]
