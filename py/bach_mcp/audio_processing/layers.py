"""layers: the listen test's look at each layer of a result (a Canvas with canvas.layer(...)).

A sound is made of layers, and which ones depends on the sound. The result is measured as a whole
elsewhere (analysis.describe); here each layer alone, as the mix has it:

    - its share: how loud it is against the whole (LU), and its register (spectral centroid);
    - what the whole loses without it: the mix rendered with that layer muted (level, brightness);
      a layer whose absence changes nothing is not heard in the mix;
    - how close it is to its words (its "text"), on the database's scale (audio_compose.closeness:
      0.9 = closer to them than 90% of the database's files), as found (the units placed in it,
      untreated) and as it sounds in the result: whether the treatment brought it closer;
    - what audio_compose.toward chose for its sounds, when the code used it;
    - when the instance has a negative prompt: a layer that came closer to one of its terms than its
      material was (the treatment made what the user does not want).

Every number is of the result alone or of its own layers: no measure compares it with the source.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

import numpy as np

MOST_LAYERS = 12          # layers measured (the rest named)
MATERIALS_PER_LAYER = 2   # units measured as found, per layer
SILENT_DB = -60.0
HIT_WORDS = ("hit", "hits", "strike", "struck", "stroke", "impact", "knock", "clang", "slam", "thud", "bang",
             "crash", "blow", "attack", "onset", "tap", "smash", "punch")   # a layer whose words name a hit
HIT_RISE_DB = 15.0   # its attack: the level rises this much ...
HIT_RISE_MS = 25.0   # ... within this long, somewhere in the layer (from silence at its start counts)
RISE = 0.1    # a layer said closer to a negative term when it rose this much over its material as found
HIGH = 0.9    # or, with no material to compare, when it is this close


def _active(y: np.ndarray, sr: float) -> np.ndarray:
    """y from its first to its last sample above SILENT_DB (a layer that enters late is measured where it sounds)."""
    import audio_core as ac
    level = np.abs(y).max(axis=1) if y.size else np.zeros(0)
    loud = np.nonzero(level > ac.db(SILENT_DB))[0]
    return y[loud[0]:loud[-1] + 1] if len(loud) else y[:0]


def _loudness(y: np.ndarray, sr: float) -> Optional[float]:
    import audio_treat as at
    if not y.size or float(np.max(np.abs(y))) <= 0:
        return None
    return float(at.loudness(y, sr))


def names_hit(text: str) -> bool:
    """Whether a layer's words name a hit (HIT_WORDS)."""
    import re
    return any(w in HIT_WORDS for w in re.findall(r"[a-z]+", (text or "").lower()))


def attack_db(y: np.ndarray, sr: float) -> float:
    """The steepest rise of the level, in dB within HIT_RISE_MS (5 ms frames, silence before the start):
    a struck sound rises 20-40 dB, a held, granulated or faded-in one a few."""
    mono = np.asarray(y, dtype=np.float64)
    mono = mono.mean(axis=1) if mono.ndim > 1 else mono
    hop = max(1, int(sr * 0.005))
    n = len(mono) // hop
    if n < 2:
        return 0.0
    rms = np.sqrt(np.mean(mono[:n * hop].reshape(n, hop) ** 2, axis=1))
    lev = np.concatenate([[-120.0], 20.0 * np.log10(np.maximum(rms, 1e-6))])
    top = float(lev.max())
    lev = np.maximum(lev, top - 40.0)   # the floor: 40 dB under its loudest
    k = max(1, int(round(HIT_RISE_MS / 5.0)))
    best = 0.0
    for lag in range(1, k + 1):
        rise = lev[lag:] - lev[:-lag]
        loud = lev[lag:] >= top - 10.0   # a rise that ends near its loudest: the hit, not a small grain
        if loud.any():
            best = max(best, float(np.max(rise[loud])))
    return best


def _materials(canvas: Any, path: str, sr: float) -> List[Any]:
    """The units placed in the layer (not the references toward borrowed a colour from), as Sounds."""
    import audio_corpus
    keys: List[Any] = []
    for p in canvas.placed:
        if (p.get("layer") or "") != path:
            continue
        for s in p.get("sources") or []:
            if s.get("unit") is not None and s.get("role") != "toward" and s["unit"] not in keys:
                keys.append(s["unit"])
    out = []
    for k in keys[:MATERIALS_PER_LAYER]:
        try:
            out.append(audio_corpus.unit(k).sound(sr).slice(0, 10000))
        except Exception:  # noqa: BLE001 — a unit that cannot be read is not measured
            continue
    return out


def _toward_steps(canvas: Any, path: str) -> List[str]:
    said: List[str] = []
    for p in canvas.placed:
        if (p.get("layer") or "") != path:
            continue
        for step in p.get("history") or []:
            if step.get("op") != "toward":
                continue
            a = step.get("args") or {}
            if a.get("measured") is False:
                line = "toward: not measured (no CLAP)"
            else:
                tried = a.get("tried") or {}
                others = ", ".join(f"{k} {v:.2f}" for k, v in sorted(tried.items(), key=lambda kv: -kv[1])[:4]
                                   if k != a.get("way"))
                line = (f"toward: {a.get('way')} {a.get('before'):.2f} -> {a.get('after'):.2f}"
                        + (f" (also tried: {others})" if others else ""))
                kept = (a.get("kept") or {}).get(a.get("way"))
                if kept is not None:
                    line += f"; {kept:.2f} of the material kept (hold {a.get('hold', 0):.2f})"
                bad = (a.get("negative") or {}).get("toward it") or {}
                if bad:
                    line += f"; tries that came closer to what the user does not want, held back: {', '.join(bad)}"
            if a.get("left out"):
                line += f"; left out for the negative prompt: {', '.join(a['left out'])}"
            if line not in said:
                said.append(line)
    return said[:3]


def _units_of(lay: Any) -> List[Any]:
    """The different sounds a layer was built from (its placements' sources, its own layers' too): a unit by
    its key (12, "freesound:12"), else the file and span."""
    seen: Dict[Any, None] = {}
    for placed in lay.placed:
        for src in placed.get("sources") or []:
            if not isinstance(src, dict):
                continue
            key = src["unit"] if src.get("unit") is not None else (src.get("path"), src.get("start_ms"), src.get("end_ms"))
            seen[key] = None
    return list(seen)


def made_of(lay: Any) -> str:
    """'made of 5 sounds, placed 9 times': the layer's density, as a fact."""
    count, placed = len(_units_of(lay)), len(lay.placed)
    if count == 0:
        return "made of no found sound (generated)"
    return f"made of {count} sound{'s' if count != 1 else ''}, placed {placed} time{'s' if placed != 1 else ''}"


def report(canvas: Any, y: np.ndarray, sr: float, declared: Optional[Dict[str, Any]] = None,
           budget_seconds: float = 60.0) -> Dict[str, Any]:
    """{"line": the Layers block of the listen test, "layers": [{path, ...numbers}]} for a Canvas result
    (y: its render, as heard). declared: the recipe's .json layers (to name those never made)."""
    import audio_compose
    import audio_core as ac
    started = time.perf_counter()
    if not isinstance(canvas, audio_compose.Canvas):
        made: List[Any] = []
    else:
        made = canvas.all_layers()
    declared = dict(declared or {})
    if not made:
        if declared:
            return {"line": f"Layers: {', '.join(declared)} declared, but the code places nothing on canvas.layer(...): "
                            "the result is measured only as a whole.", "layers": []}
        return {"line": "Layers: none on the canvas (canvas.layer(name).place(...)): the result is measured only as a "
                        "whole, and no layer can be heard alone.", "layers": []}
    try:
        import audio_corpus
        terms = audio_corpus.negative()
    except Exception:  # noqa: BLE001
        terms = []
    whole = _loudness(y, sr)
    whole_c = audio_compose._centroid(audio_compose.Sound(y, sr))
    trim = ac.db(getattr(canvas, "trim_db", 0.0) or 0.0)
    stems = canvas.stems(len(y))
    rows, lines = [], []
    for lay in made[:MOST_LAYERS]:
        if time.perf_counter() - started > budget_seconds:
            lines.append(f"- {lay.path}: not measured, for time")
            continue
        stem = stems.get(lay.path)
        if stem is None:
            continue
        stem = stem * trim
        row: Dict[str, Any] = {"layer": lay.path}
        parts: List[str] = [made_of(lay)]
        row["sounds"] = len(_units_of(lay))
        level = _loudness(stem, sr)
        if level is None:
            parts.append("silent in the result")
        else:
            if whole is not None:
                row["share_lu"] = round(level - whole, 1)
                parts.append(f"{abs(row['share_lu']):.1f} LU {'under' if row['share_lu'] <= 0 else 'over'} the whole")
            if names_hit(lay.text or ""):   # its words name a hit: the hit must be heard as one
                rise = attack_db(stem, sr)
                row["attack_db"] = round(rise, 1)
                if rise < HIT_RISE_DB:
                    parts.append(f"its words name a hit, but it has no attack (its level rises at most {rise:.0f} dB "
                                 f"within {HIT_RISE_MS:.0f} ms; a struck sound rises over {HIT_RISE_DB:.0f}): the hit is "
                                 "not heard. Place the struck sound itself, its transient kept, before any hold, "
                                 "stretch, grains or morph")
            c = audio_compose._centroid(audio_compose.Sound(_active(stem, sr), sr))
            if c:
                row["centroid_hz"] = round(c)
                parts.append(f"centroid {c:.0f} Hz")
            try:
                without = canvas.render(peak_db=200.0, mute={lay.path}) * trim
                lw = _loudness(without, sr)
                cw = audio_compose._centroid(audio_compose.Sound(without, sr))
                gone = []
                if lw is not None and whole is not None:
                    row["without_lu"] = round(lw - whole, 1)
                    gone.append(f"{row['without_lu']:+.1f} LU")
                elif lw is None:
                    gone.append("silence")
                if cw and whole_c:
                    row["without_brightness"] = round(cw / whole_c - 1.0, 3)
                    if abs(row["without_brightness"]) >= 0.03:
                        gone.append(f"{abs(row['without_brightness']):.0%} {'darker' if cw < whole_c else 'brighter'}")
                parts.append("without it the whole " + (", ".join(gone) if gone else "barely changes"))
            except Exception as exc:  # noqa: BLE001
                parts.append(f"without it: not measured ({type(exc).__name__})")
        if lay.text:
            if level is not None:
                now = audio_compose.closeness(audio_compose.Sound(_active(stem, sr), sr), lay.text)
                found = [audio_compose.closeness(m, lay.text) for m in _materials(canvas, lay.path, sr)]
                found = [f for f in found if f is not None]
                if now is None:
                    parts.append(f'its words ("{lay.text}"): not measured (no CLAP)')
                else:
                    row["words"] = now
                    if found:
                        row["words_as_found"] = round(float(np.mean(found)), 3)
                    parts.append(f'its words ("{lay.text}") ' + (f"{row['words_as_found']:.2f} as found -> " if found else "")
                                 + f"{now:.2f} in the result")
        else:
            parts.append("no words given (layer text)")
        if terms and level is not None:   # what the user does not want: did this layer move toward it?
            now_bad = audio_compose.against(audio_compose.Sound(_active(stem, sr), sr), terms)
            if now_bad:
                found_bad = [audio_compose.against(m, terms) or {} for m in _materials(canvas, lay.path, sr)]
                rose = []
                for term, v in now_bad.items():
                    was = [f[term] for f in found_bad if term in f]
                    start = float(np.mean(was)) if was else None
                    if (start is not None and v >= start + RISE) or (start is None and v >= HIGH):
                        rose.append(f'"{term}" ' + (f"{start:.2f} as found -> " if start is not None else "") + f"{v:.2f}")
                if rose:
                    row["negative"] = now_bad
                    parts.append("closer to what the user does not want: " + ", ".join(rose))
        parts += _toward_steps(canvas, lay.path)
        rows.append(row)
        lines.append(f"- {lay.path}: " + "; ".join(parts))
    if len(made) > MOST_LAYERS:
        lines.append(f"- and {', '.join(l.path for l in made[MOST_LAYERS:])}: not measured")
    never = [k for k in declared if k not in {l.path for l in made} and k not in {l.name for l in made}]
    if never:
        lines.append(f"- declared, never made: {', '.join(never)}")
    loose = [p for p in canvas.placed if not p.get("layer")]
    if loose:
        lines.append(f"- {len(loose)} sound(s) placed outside any layer")
    head = ("Layers (each alone, as the result has it; words: 0.90 = closer to them than 90% of the database's files, "
            "as found = its units untreated):")
    return {"line": head + "\n" + "\n".join(lines), "layers": rows}


__all__ = ["report", "made_of", "MOST_LAYERS"]
