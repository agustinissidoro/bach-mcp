"""measures: what a database's descriptors mean and how they spread in it, for the model (prompt_block).

    sheet(path)            one line per database: each measure's p10 / median / p90 over its sections
    sheet_rows(paths)      the lines of several databases, with the meanings once

The meanings are the analysis's (mirror.py, the core); the numbers are the database's own, so the model
writes a role's "where" and "rank" (and its code's checks) on the scale this database really has: a
bound that every unit passes is no bound. Kept per file until the database grows.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

# (descriptor, what it says): the measures that tell sounds apart by what a piece asks of them
MEASURES: Tuple[Tuple[str, str], ...] = (
    ("pitched", "share of the sounding time with a pitch, 0..1: the measure of a tonal sound"),
    ("periodicity_mean", "how periodic, 0..1: higher = clearer pitch"),
    ("pitch", "midicents, the median of the pitched part (None: unpitched)"),
    ("pitch_std", "cents the pitch wanders (low: a steady tone)"),
    ("centroid_mean", "Hz, brightness"),
    ("roughness_mean", "beating, buzz"),
    ("harmonic_share", "sustained energy against percussive, 0..1"),
    ("onset_density", "onsets per second"),
    ("attack_ms", "ms to the peak"),
    ("sustain_ms", "ms held"),
    ("lufs", "loudness"),
    ("lra", "loudness range, LU"),
    ("mod_depth", "how much the level moves, textures of 1 s or more"),
    ("streams", "parallel strands, textures"),
    ("width", "stereo width, 0..1"),
)
LEVEL = "section"         # the level the spread is measured on (a file never cut into sections is one)
NOTE = ("flatness_mean, as the analysis measures it, sits near 0 for most sounds, noise too: never use it for "
        "tonal against noisy; pitched and periodicity_mean tell them apart")
_cache: Dict[str, tuple] = {}


def _stamp(path: str) -> Optional[tuple]:
    try:
        return (os.path.getmtime(path), os.path.getsize(path))
    except OSError:
        return None


def spread(path: str) -> Dict[str, Tuple[float, float, float]]:
    """{descriptor: (p10, median, p90)} over the database's sections (its files when it has none)."""
    stamp = _stamp(path)
    if stamp is None:
        return {}
    kept = _cache.get(path)
    if kept and kept[0] == stamp:
        return kept[1]
    out: Dict[str, Tuple[float, float, float]] = {}
    try:
        db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=10)
        try:
            cols = {r[1] for r in db.execute("PRAGMA table_info(units)")}
            keys = [k for k, _ in MEASURES if k in cols]
            if keys:
                # the sections, and the files never cut into sections (each its own section, as find() takes them)
                rows = db.execute(f"SELECT {', '.join(keys)} FROM units u WHERE u.level = ? OR (u.level = 'file' "
                                  "AND NOT EXISTS (SELECT 1 FROM units s WHERE s.file = u.file AND s.level = ?))",
                                  (LEVEL, LEVEL)).fetchall()
                for j, k in enumerate(keys):
                    v = np.array([r[j] for r in rows if isinstance(r[j], (int, float))], dtype=np.float64)
                    if len(v) >= 10:
                        out[k] = tuple(float(x) for x in np.percentile(v, [10, 50, 90]))
        finally:
            db.close()
    except sqlite3.Error:
        return {}
    _cache[path] = (stamp, out)
    return out


_columns: Dict[str, tuple] = {}


def columns(path: str) -> frozenset:
    """The database's descriptors (its units table's columns), empty when it cannot be read."""
    stamp = _stamp(path)
    if stamp is None:
        return frozenset()
    kept = _columns.get(path)
    if kept and kept[0] == stamp:
        return kept[1]
    try:
        db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=10)
        try:
            found = frozenset(r[1] for r in db.execute("PRAGMA table_info(units)"))
        finally:
            db.close()
    except sqlite3.Error:
        return frozenset()
    _columns[path] = (stamp, found)
    return found


def _number(v: float) -> str:
    a = abs(v)
    if a >= 100:
        return f"{v:.0f}"
    if a >= 10:
        return f"{v:.1f}"
    return f"{v:.2f}"


def sheet(path: str, name: Optional[str] = None) -> str:
    """One line: the database's measures, p10 / median / p90 each ("" without any)."""
    found = spread(path)
    if not found:
        return ""
    parts = [f"{k} {' / '.join(_number(x) for x in found[k])}" for k, _ in MEASURES if k in found]
    return f"{name or os.path.basename(path)}: " + "; ".join(parts)


def sheet_rows(paths: Sequence[Tuple[str, str]]) -> List[str]:
    """The model's lines for these databases ([(path, name)]): the meanings once, then each database's spread."""
    lines = [sheet(p, n) for p, n in paths]
    lines = [l for l in lines if l]
    if not lines:
        return []
    meanings = "; ".join(f"{k}: {m}" for k, m in MEASURES)
    return ["Measures of the databases (p10 / median / p90 over their sections), for each role's \"where\" (bounds) "
            "and \"rank\" (what comes first) and for the code (unit[\"pitch\"] ...): " + meanings + ". " + NOTE + "."] + \
        ["  " + l for l in lines]


def default_database(playground: str = "") -> str:
    """The database of bachmcp.toml as the worker finds it (audio_corpus.database_path), "" when none is found."""
    from .outside import made   # an instance's database of outside sounds is never the default
    named = os.environ.get("BACHMCP_DATABASE", "")
    if not named:
        try:
            from bach_mcp.config import load_config
            named = getattr(load_config().audio, "database", "") or ""
        except Exception:  # noqa: BLE001 - no config: the folder
            named = ""
    repo = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
    if named:
        return named if os.path.isabs(named) else os.path.join(repo, named)
    for folder in ([os.path.join(playground, "databases")] if playground else []) + [
            os.path.join(repo, "playground", "databases"), os.path.join(repo, "databases")]:
        found = sorted(f for f in os.listdir(folder) if f.endswith(".db") and f != "freesound.db"
                       and not made(os.path.join(folder, f))) if os.path.isdir(folder) else []
        if len(found) == 1:
            return os.path.join(folder, found[0])
    return ""


__all__ = ["MEASURES", "spread", "sheet", "sheet_rows", "default_database"]
