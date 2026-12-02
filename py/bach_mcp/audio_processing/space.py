"""space: the two spaces a recipe is navigated in, its qualities and its materials (the recipe's .json).

Qualities are meanings the sound moves along ("distance", "weight"). A quality never sets one effect:
it moves several of the recipe's parameters together (distance: the room, the lost highs, the level,
the narrower image ...):

    "qualities": {
      "distance": {"ends": ["near, dry", "far, behind a wall"],
                   "description": "The room grows, the highs go, the level drops, the image narrows.",
                   "show": "z",            the display channel it suits (x y z size colour shape); optional
                   "value": 0.3,           where the cursor starts; optional, 0.5
                   "moves": {"depth":  [[0, 0.05], [1, 0.8]],                 breakpoints [position, value]
                             "air_hz": [[0, 16000], [0.5, 7000], [1, 2500]]}}}

A point is a position 0..1 for each quality; the qualities it does not name stay at their value. The
parameters at a point: each moved parameter from its breakpoints (a straight line between two of
them, held outside; a whole number when the parameter is whole; a value that is not a number held
from the breakpoint at or before the position). A parameter is moved by one quality at most. The
parameters no quality moves keep the panel's value.

Materials are the recipe's searches of the database, named by their role:

    "materials": {
      "hit": {"text": "a metal object struck, ringing", "level": "attack", "per_file": 2, "limit": 30,
              "where": {"duration_ms": [150, 2500]}, "fields": ["attack_ms"],
              "description": "the struck sound the piece starts from",
              "show": {"x": "pitch", "colour": "centroid_mean"}}}       optional: see SHOW

The search keys are those of audio_corpus's find(): text level where near order limit per_file fields
text_files. The code takes its material with audio_compose.material(p, "hit"). A role's candidates are
units that already exist: browsing them renders nothing.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

CHANNELS = ("x", "y", "z", "size", "colour", "shape")
FIND_KEYS = ("text", "level", "where", "near", "order", "limit", "per_file", "fields", "text_files")  # = audio_compose's
ROLE_KEYS = FIND_KEYS + ("description", "show", "from", "not", "style", "layer")
LAYER_KEYS = ("text", "description")
QUALITY_KEYS = ("ends", "description", "show", "value", "moves")
# What a role's candidates are shown by when its "show" leaves a channel out: brightness across, noise
# up, length in depth, loudness as size, how sustained as colour, roughness as shape.
SHOW = {"x": "centroid_mean", "y": "flatness_mean", "z": "duration_ms", "size": "lufs",
        "colour": "harmonic_share", "shape": "roughness_mean"}


class SpaceError(Exception):
    pass


def _number(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _whole(decl: Dict[str, Any]) -> bool:
    """Whether a parameter takes whole numbers: a step of 1 or more, or a whole starting value."""
    step = decl.get("step")
    if _number(step):
        return float(step) >= 1 and float(step) == int(step)
    return isinstance(decl.get("value"), int) and not isinstance(decl.get("value"), bool)


def qualities_of(about: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """The .json's qualities, checked against the recipe's parameters (SpaceError says what is wrong)."""
    found = about.get("qualities") or {}
    if not isinstance(found, dict):
        raise SpaceError('"qualities" must be an object: {name: {"ends", "moves", ...}}')
    owner: Dict[str, str] = {}
    out: Dict[str, Dict[str, Any]] = {}
    for name, q in found.items():
        if not isinstance(q, dict) or not isinstance(q.get("moves"), dict) or not q["moves"]:
            raise SpaceError(f'quality {name}: give "moves", {{parameter: [[position, value], ...]}}')
        unknown = [k for k in q if k not in QUALITY_KEYS]
        if unknown:
            raise SpaceError(f"quality {name}: no key {', '.join(unknown)} ({' '.join(QUALITY_KEYS)})")
        if q.get("show") is not None and q["show"] not in CHANNELS:
            raise SpaceError(f"quality {name}: show is one of {' '.join(CHANNELS)}")
        value = q.get("value", 0.5)
        if not _number(value) or not 0 <= value <= 1:
            raise SpaceError(f"quality {name}: value is a position from 0 to 1")
        ends = q.get("ends")
        if ends is not None and (not isinstance(ends, list) or len(ends) != 2):
            raise SpaceError(f'quality {name}: "ends" is two words, what 0 and 1 sound like')
        for param, points in q["moves"].items():
            if param not in params:
                raise SpaceError(f"quality {name} moves {param}, which the recipe does not declare "
                                 f"(it has: {', '.join(params) or 'none'})")
            if param in owner:
                raise SpaceError(f"{param} is moved by {owner[param]} and by {name}: a parameter belongs to one quality")
            owner[param] = name
            if (not isinstance(points, list) or not points
                    or not all(isinstance(b, list) and len(b) == 2 and _number(b[0]) for b in points)):
                raise SpaceError(f"quality {name}, {param}: breakpoints are [[position, value], ...], positions 0..1")
            if [b[0] for b in points] != sorted(b[0] for b in points):
                raise SpaceError(f"quality {name}, {param}: the breakpoints' positions must rise")
        out[name] = {**q, "value": float(value)}
    return out


def _at(points: List[List[Any]], position: float) -> Any:
    if position <= points[0][0]:
        return points[0][1]
    for (a, va), (b, vb) in zip(points, points[1:]):
        if position <= b:
            if _number(va) and _number(vb) and b > a:
                return va + (vb - va) * (position - a) / (b - a)
            return vb if position == b else va
    return points[-1][1]


def full_point(qualities: Dict[str, Dict[str, Any]], point: Optional[Dict[str, float]] = None) -> Dict[str, float]:
    """Every quality's position: the point's, else the quality's starting value."""
    point = dict(point or {})
    unknown = [k for k in point if k not in qualities]
    if unknown:
        raise SpaceError(f"no quality {', '.join(unknown)} (the recipe has: {', '.join(qualities) or 'none'})")
    for k, v in point.items():
        if not _number(v) or not 0 <= float(v) <= 1:
            raise SpaceError(f"{k}: a position from 0 to 1, not {v}")
    return {name: round(float(point.get(name, q["value"])), 4) for name, q in qualities.items()}


def values_at(qualities: Dict[str, Dict[str, Any]], params: Dict[str, Any],
              point: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """The parameters the qualities set at a point (only those they move)."""
    where = full_point(qualities, point)
    out: Dict[str, Any] = {}
    for name, q in qualities.items():
        for param, points in q["moves"].items():
            v = _at(points, where[name])
            decl = params.get(param) if isinstance(params.get(param), dict) else {}
            if _number(v):
                v = int(round(v)) if _whole(decl) else round(float(v), 4)
            out[param] = v
    return out


def materials_of(about: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """The .json's material roles, checked (SpaceError says what is wrong)."""
    found = about.get("materials") or {}
    if not isinstance(found, dict):
        raise SpaceError('"materials" must be an object: {role: {"text", "level", "where", ...}}')
    for role, spec in found.items():
        if not isinstance(spec, dict):
            raise SpaceError(f"material {role}: a search, {{\"text\": ..., \"level\": ...}}")
        unknown = [k for k in spec if k not in ROLE_KEYS]
        if unknown:
            raise SpaceError(f"material {role}: no key {', '.join(unknown)} ({' '.join(ROLE_KEYS)})")
        show = spec.get("show") or {}
        if not isinstance(show, dict) or any(k not in CHANNELS for k in show):
            raise SpaceError(f"material {role}: show is {{channel: descriptor}}, channels {' '.join(CHANNELS)}")
    return dict(found)


def layers_of(about: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """The .json's layers, checked (SpaceError says what is wrong): {name: {"text": what it sounds like
    alone, in words of hearing; "description": its part in the whole, optional}}. A layer of a layer is
    named by its path ("sand/grains"). A material role may say which layer it feeds ("layer")."""
    found = about.get("layers") or {}
    if not isinstance(found, dict):
        raise SpaceError('"layers" must be an object: {layer: {"text": "<what it sounds like alone>"}}')
    out: Dict[str, Dict[str, Any]] = {}
    for name, spec in found.items():
        if not str(name).strip() or any(not part.strip() for part in str(name).split("/")):
            raise SpaceError(f"layer {name!r}: a name of a word or a few (a layer of a layer: its path, a/b)")
        if isinstance(spec, str):
            spec = {"text": spec}
        if not isinstance(spec, dict) or not str(spec.get("text") or "").strip():
            raise SpaceError(f'layer {name}: give "text", what it sounds like alone ("<one sound, as a caption>")')
        unknown = [k for k in spec if k not in LAYER_KEYS]
        if unknown:
            raise SpaceError(f"layer {name}: no key {', '.join(unknown)} ({' '.join(LAYER_KEYS)})")
        out[str(name)] = dict(spec)
    for role, spec in (about.get("materials") or {}).items():
        layer = spec.get("layer") if isinstance(spec, dict) else None
        if layer is not None and layer not in out:
            raise SpaceError(f"material {role} feeds the layer {layer}, which \"layers\" does not name "
                             f"(it has: {', '.join(out) or 'none'})")
    return out


def spread_of(about: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    """The .json's spread, checked: what changes from one option of a run to the next besides the
    material. {param: [low, high]} for a slider (each option another value in that range), {param:
    [choice, choice, ...]} for a menu (each option the next choice: other ways to the sound), {param:
    [false, true]} for a toggle. Option 1 keeps the panel's values; a parameter a quality moves is not
    spread (it belongs to the space)."""
    found = about.get("spread") or {}
    if not isinstance(found, dict):
        raise SpaceError('"spread" must be an object: {param: [low, high]} or {menu param: [choice, ...]}')
    moved = {p for q in (about.get("qualities") or {}).values() if isinstance(q, dict) for p in (q.get("moves") or {})}
    for name, values in found.items():
        decl = params.get(name)
        if not isinstance(decl, dict):
            raise SpaceError(f"spread {name}: the recipe does not declare it (it has: {', '.join(params) or 'none'})")
        if name in ("variation", "seed"):
            raise SpaceError(f"spread {name}: every option has its own already")
        if name in moved:
            raise SpaceError(f"spread {name}: a quality moves it; a parameter is in the space or spread, not both")
        if not isinstance(values, list) or len(values) < 2:
            raise SpaceError(f"spread {name}: a list, [low, high] or the choices")
        kind = decl.get("type", "slider")
        if kind == "menu":
            options = decl.get("options") or []
            bad = [v for v in values if v not in options]
            if bad:
                raise SpaceError(f"spread {name}: {', '.join(map(str, bad))} not among its options ({', '.join(map(str, options))})")
        elif kind == "toggle":
            if any(not isinstance(v, bool) for v in values):
                raise SpaceError(f"spread {name}: a toggle spreads over [false, true]")
        else:
            if len(values) != 2 or not all(_number(v) for v in values):
                raise SpaceError(f"spread {name}: a slider spreads over [low, high]")
            low, high = sorted(float(v) for v in values)
            rng = decl.get("range")
            if isinstance(rng, list) and len(rng) == 2 and all(_number(v) for v in rng) and (low < min(rng) or high > max(rng)):
                raise SpaceError(f"spread {name}: [{low:g}, {high:g}] goes outside its range {rng}")
    return dict(found)


def spread_values(spread: Dict[str, Any], params: Dict[str, Any], values: Dict[str, Any], option: int,
                  seeds: List[int]) -> Dict[str, Any]:
    """What option `option` (1, 2 ...) of a run sets from the spread: nothing for option 1 (the panel's
    values); a slider a value of its range drawn from the seeds (the same option, the same value); a menu
    or a toggle the choice `option - 1` places after the panel's, round the list."""
    import zlib
    import numpy as np
    if option <= 1 or not spread:
        return {}
    out: Dict[str, Any] = {}
    for name, choices in spread.items():
        decl = params.get(name) if isinstance(params.get(name), dict) else {}
        if decl.get("type") in ("menu", "toggle"):
            now = values.get(name, decl.get("value"))
            start = choices.index(now) if now in choices else -1
            out[name] = choices[(start + option - 1) % len(choices)]
        else:
            low, high = sorted(float(v) for v in choices)
            g = np.random.default_rng([*[abs(int(s)) for s in seeds], int(option), zlib.crc32(name.encode())])
            v = low * (high / low) ** float(g.random()) if low > 0 and high / low >= 4 else low + (high - low) * float(g.random())
            out[name] = int(round(v)) if _whole(decl) else round(v, 4)
    return out


def show_of(role: Dict[str, Any], columns) -> Dict[str, str]:
    """The descriptor on each channel for a role's candidates (its own show over SHOW), only those
    the database has."""
    return {ch: key for ch, key in {**SHOW, **(role.get("show") or {})}.items() if key in columns}


def placed(units: List[Any], show: Dict[str, str]) -> List[Dict[str, Any]]:
    """The units as points: each channel 0..1 over these units (lowest 0, highest 1; None when the
    unit has no such descriptor), with the descriptor's own value beside it."""
    raw = {ch: [u.get(key) for u in units] for ch, key in show.items()}
    span = {}
    for ch, values in raw.items():
        nums = [float(v) for v in values if _number(v) and math.isfinite(float(v))]
        span[ch] = (min(nums), max(nums)) if nums else None
    out = []
    for i, u in enumerate(units):
        at: Dict[str, Optional[float]] = {}
        for ch in show:
            v, s = raw[ch][i], span[ch]
            at[ch] = None if s is None or not _number(v) else round(0.5 if s[1] == s[0] else (float(v) - s[0]) / (s[1] - s[0]), 3)
        out.append({"unit": u.key, "name": u.name, "path": u.path, "level": u.level,
                    "start_ms": round(u.start_ms), "end_ms": round(u.end_ms),
                    "similarity": None if u.similarity is None else round(u.similarity, 3),
                    "at": at, "values": {show[ch]: (None if raw[ch][i] is None else round(float(raw[ch][i]), 3))
                                         for ch in show if _number(raw[ch][i])}})
    return out


__all__ = ["qualities_of", "values_at", "full_point", "materials_of", "layers_of", "spread_of", "spread_values",
           "show_of", "placed", "SpaceError", "CHANNELS", "FIND_KEYS", "SHOW", "LAYER_KEYS"]
