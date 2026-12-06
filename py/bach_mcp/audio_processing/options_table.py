"""options_table.py
-----------------
The options of a run side by side, as the listen test renders them (worker.plans_check): one row per
option, its plan and what can be measured of the aspects a plan names (register, time) and of the
sound (density, brightness, noise, width), then what came out alike. The model writes one plan per
option and cannot hear them: this says whether they differ where the plans said they would, in the
same words. Measures of the signal (analysis.features, light), no CLAP: no score of closeness to
the words steers the options toward each other.

    rows = [(option, plan name or None, measure(y, sr)), ...]
    line(rows)  ->  "Options (...):\\n  1 <plan>: ...\\n  ...\\nAlike ..."
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

TONAL_FLATNESS = 0.25   # under this flatness and ...
TONAL_SUSTAINED = 0.4   # ... at least this sustained share, a sound has a register in midicents
PARTIAL_DB = 12.0       # its register: the lowest partial within this of the strongest
SHAPE_DB = 6.0          # the first and last third this far apart: it builds or dies away
MONO_DB = -40.0         # the side this far under the middle: said as mono
RISE_DB = 2.0           # an onset counts as an event when the level rises so much ...
RISE_HOP_MS = 10.0      # ... measured in frames of this length,
RISE_BEFORE_MS = 50.0   # ... the quietest of so long before it
RISE_AFTER_MS = 30.0    # ... against the loudest of so long after

# when two options are alike in an aspect
REGISTER_CENTS = 300.0     # tonal: within so many cents
BRIGHTNESS_RATIO = 1.2     # brightness (and a noise's register): within this ratio
DENSITY_RATIO = 1.3        # events a second: within this ratio, or both under SPARSE
SPARSE = 0.5
SPAN_SHARE = 0.15          # time: the same shape, and sounding spans within this share
ALIKE_ASPECTS = 3          # two options alike in this many of the four aspects are named as a pair
ASPECTS = ("register", "brightness", "density", "time")


def measure(y: np.ndarray, sr: float) -> Dict[str, Any]:
    """What a row says of one rendered option."""
    from bach_mcp.audio_processing import analysis
    f = analysis.features(y, sr, light=True)
    if f.get("silent"):
        return {"silent": True, "ms": f.get("ms", 0.0)}
    span = max(f["sound_to_ms"] - f["sound_from_ms"], 1.0)
    row: Dict[str, Any] = {
        "ms": f["ms"], "from_ms": f["sound_from_ms"], "to_ms": f["sound_to_ms"],
        "events": len(_rising(y, sr, f["onsets_ms"])) / (span / 1000.0),
        "brightness": f["centroid_hz"], "brightness_range": list(f["centroid_range_hz"]),
        "noise": f["flatness"], "sustained": f["harmonic_share"],
        "width": f.get("side_db"), "shape": _shape(y, sr),
    }
    row["register"] = _register(y, sr) if (f["flatness"] < TONAL_FLATNESS and f["harmonic_share"] >= TONAL_SUSTAINED) else None
    return row


def _rising(y: np.ndarray, sr: float, onsets_ms: Sequence[float]) -> List[float]:
    """The onsets where the level rises by RISE_DB at least (what comes after against what came before):
    an onset detector also finds onsets in a steady tone or a held noise, which are no events."""
    e = np.asarray(y, dtype=np.float64)
    e = (e ** 2).sum(axis=1) if e.ndim == 2 else e ** 2
    hop = max(1, int(sr * RISE_HOP_MS / 1000.0))
    frames = e[:len(e) // hop * hop].reshape(-1, hop).mean(axis=1) if len(e) >= hop else e
    db = 10.0 * np.log10(frames + 1e-20)
    before, after = max(1, int(RISE_BEFORE_MS / RISE_HOP_MS)), max(1, int(RISE_AFTER_MS / RISE_HOP_MS))
    out = []
    for t in onsets_ms:
        i = int(t / RISE_HOP_MS)
        ahead = db[i:i + after]
        back = db[max(0, i - before):i]
        if len(ahead) and (not len(back) or float(ahead.max()) - float(back.min()) >= RISE_DB):
            out.append(float(t))
    return out


def _register(y: np.ndarray, sr: float) -> Optional[int]:
    """The lowest strong partial of the whole sound, in midicents (analysis._partials on its mean
    spectrum), or None when it has no clear peak."""
    from bach_mcp.audio_processing import analysis
    mono = analysis._mono(analysis._frames(y))
    power, freqs = analysis._power_spectrogram(mono, sr)
    peaks = analysis._partials(power.mean(axis=1), freqs, sr)
    strong = [mc for mc, db in peaks if db >= -PARTIAL_DB]
    return min(strong) if strong else None


def _shape(y: np.ndarray, sr: float) -> str:
    """How its energy goes over its length, in a word: builds, dies away, swells (the middle loudest),
    or steady."""
    e = np.asarray(y, dtype=np.float64)
    e = (e ** 2).sum(axis=1) if e.ndim == 2 else e ** 2
    if len(e) < 3:
        return "steady"
    thirds = [float(np.mean(part)) + 1e-20 for part in np.array_split(e, 3)]
    first, middle, last = (10.0 * math.log10(t) for t in thirds)
    if middle - max(first, last) > SHAPE_DB:
        return "swells"
    if last - first > SHAPE_DB:
        return "builds"
    if first - last > SHAPE_DB:
        return "dies away"
    return "steady"


def _alike(a: Dict[str, Any], b: Dict[str, Any], aspect: str) -> bool:
    if aspect == "register":
        if a["register"] is not None and b["register"] is not None:
            return abs(a["register"] - b["register"]) < REGISTER_CENTS
        if a["register"] is None and b["register"] is None:   # both noise: where it sits
            return _ratio(a["brightness"], b["brightness"]) < BRIGHTNESS_RATIO
        return False
    if aspect == "brightness":
        return _ratio(a["brightness"], b["brightness"]) < BRIGHTNESS_RATIO
    if aspect == "density":
        return (a["events"] < SPARSE and b["events"] < SPARSE) or _ratio(a["events"], b["events"]) < DENSITY_RATIO
    span_a, span_b = a["to_ms"] - a["from_ms"], b["to_ms"] - b["from_ms"]
    return a["shape"] == b["shape"] and abs(span_a - span_b) <= SPAN_SHARE * max(span_a, span_b, 1.0)


def _ratio(a: float, b: float) -> float:
    a, b = max(float(a), 1e-9), max(float(b), 1e-9)
    return max(a, b) / min(a, b)


def _row_text(option: int, plan: Optional[str], m: Dict[str, Any]) -> str:
    head = f"  {option}" + (f" {plan}" if plan else "")
    if m.get("silent"):
        return head + ": silent"
    register = f"register {m['register']}" if m["register"] is not None else "no register (noise)"
    low, high = m["brightness_range"]
    width = ("" if m["width"] is None else ", mono" if m["width"] < MONO_DB else f", width {m['width']:+.0f} dB")
    return (f"{head}: sounds {m['from_ms'] / 1000:.1f}-{m['to_ms'] / 1000:.1f} s, {m['shape']}, "
            f"{m['events']:.1f} events/s, {register}, brightness {m['brightness']:.0f} Hz ({low:.0f}-{high:.0f}), "
            f"noise {m['noise']:.2f}{width}")


def line(rows: Sequence[Tuple[int, Optional[str], Dict[str, Any]]], skipped: int = 0) -> str:
    """The table, then what came out alike: an aspect alike in every option, and pairs alike in most
    aspects (named by option and plan)."""
    head = ("Options (rendered here, one per plan, at one loudness; Max gets these, not new renders): "
            "do they differ where the plans say?")
    out = [head] + [_row_text(o, plan, m) for o, plan, m in rows]
    if skipped:
        out.append(f"  ... {skipped} more not rendered here (the listen test's time): the run renders them")
    live = [(o, plan, m) for o, plan, m in rows if not m.get("silent")]
    silent = [str(o) for o, _, m in rows if m.get("silent")]
    notes: List[str] = []
    if silent:
        notes.append(f"silent: option {', '.join(silent)}")
    if len(live) >= 2:
        everywhere = [a for a in ASPECTS
                      if all(_alike(live[i][2], live[j][2], a) for i in range(len(live)) for j in range(i + 1, len(live)))]
        if everywhere:
            notes.append(f"alike in every option: {', '.join(everywhere)}")
        pairs = []
        for i in range(len(live)):
            for j in range(i + 1, len(live)):
                same = [a for a in ASPECTS if _alike(live[i][2], live[j][2], a)]
                if len(same) >= ALIKE_ASPECTS and len(same) > len(everywhere):
                    pairs.append(f"{_name(live[i])} and {_name(live[j])} ({', '.join(same)})")
        if pairs:
            notes.append("alike pairs: " + "; ".join(pairs))
    out.append(("Alike: " + ". ".join(notes) + ".") if notes else "Alike: no two options alike in most aspects.")
    return "\n".join(out)


def _name(row: Tuple[int, Optional[str], Dict[str, Any]]) -> str:
    return f"{row[0]}" + (f" ({row[1]})" if row[1] else "")


__all__ = ["measure", "line", "ASPECTS"]
