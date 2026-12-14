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
FIND_KEYS = ("text", "level", "where", "near", "order", "limit", "per_file", "fields", "text_files", "kind", "rank")  # = audio_compose's
ROLE_KEYS = FIND_KEYS + ("description", "show", "from", "not", "style", "layer",
                         "becomes", "hold", "prepare", "audition", "plan", "of", "units", "unwanted", "sanity", "heard",
                         "follow", "along", "classes", "per_author", "sources", "pitch_range")   # what audio_compose.material reads besides
MASK_ROLE_KEYS = ("follow", "along")   # a role that follows a mask: never named to a model with no masks
ROLE_PLAN_KEYS = tuple(k for k in ROLE_KEYS if k not in ("plan", "of", "layer"))   # what a plan's entry of a role may say
LAYER_KEYS = ("text", "description")
QUALITY_KEYS = ("ends", "description", "show", "value", "moves")
# What a role's candidates are shown by when its "show" leaves a channel out: brightness across, noise
# up, length in depth, loudness as size, how sustained as colour, roughness as shape.
SHOW = {"x": "centroid_mean", "y": "flatness_mean", "z": "duration_ms", "size": "lufs",
        "colour": "harmonic_share", "shape": "roughness_mean"}


class SpecError(Exception):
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
    """The .json's qualities, checked against the recipe's parameters (SpecError says what is wrong)."""
    found = about.get("qualities") or {}
    if not isinstance(found, dict):
        raise SpecError('"qualities" must be an object: {name: {"ends", "moves", ...}}')
    owner: Dict[str, str] = {}
    out: Dict[str, Dict[str, Any]] = {}
    for name, q in found.items():
        if not isinstance(q, dict) or not isinstance(q.get("moves"), dict) or not q["moves"]:
            raise SpecError(f'quality {name}: give "moves", {{parameter: [[position, value], ...]}}')
        unknown = [k for k in q if k not in QUALITY_KEYS]
        if unknown:
            raise SpecError(f"quality {name}: no key {', '.join(unknown)} ({' '.join(QUALITY_KEYS)})")
        if q.get("show") is not None and q["show"] not in CHANNELS:
            raise SpecError(f"quality {name}: show is one of {' '.join(CHANNELS)}")
        value = q.get("value", 0.5)
        if not _number(value) or not 0 <= value <= 1:
            raise SpecError(f"quality {name}: value is a position from 0 to 1")
        ends = q.get("ends")
        if ends is not None and (not isinstance(ends, list) or len(ends) != 2):
            raise SpecError(f'quality {name}: "ends" is two words, what 0 and 1 sound like')
        for param, points in q["moves"].items():
            if param not in params:
                raise SpecError(f"quality {name} moves {param}, which the recipe does not declare "
                                 f"(it has: {', '.join(params) or 'none'})")
            if param in owner:
                raise SpecError(f"{param} is moved by {owner[param]} and by {name}: a parameter belongs to one quality")
            owner[param] = name
            if (not isinstance(points, list) or not points
                    or not all(isinstance(b, list) and len(b) == 2 and _number(b[0]) for b in points)):
                raise SpecError(f"quality {name}, {param}: breakpoints are [[position, value], ...], positions 0..1")
            if [b[0] for b in points] != sorted(b[0] for b in points):
                raise SpecError(f"quality {name}, {param}: the breakpoints' positions must rise")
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
        raise SpecError(f"no quality {', '.join(unknown)} (the recipe has: {', '.join(qualities) or 'none'})")
    for k, v in point.items():
        if not _number(v) or not 0 <= float(v) <= 1:
            raise SpecError(f"{k}: a position from 0 to 1, not {v}")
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
    """The .json's material roles, checked (SpecError says what is wrong)."""
    found = about.get("materials") or {}
    if not isinstance(found, dict):
        raise SpecError('"materials" must be an object: {role: {"text", "level", "where", ...}}')
    for role, spec in found.items():
        if not isinstance(spec, dict):
            raise SpecError(f"material {role}: a search, {{\"text\": ..., \"level\": ...}}")
        unknown = [k for k in spec if k not in ROLE_KEYS]
        if unknown:
            said = [k for k in ROLE_KEYS if k not in MASK_ROLE_KEYS]
            raise SpecError(f"material {role}: no key {', '.join(unknown)} ({' '.join(said)})")
        along = spec.get("along")
        if along is not None and (not isinstance(along, dict) or not along or any(
                not isinstance(v, (list, tuple)) or len(v) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float))
                                                                     for x in v) for v in along.values())):
            raise SpecError(f'material {role}: "along" is {{"<measure>": [<at mask 0>, <at mask 1>], ...}}')
        if along is not None and not spec.get("follow"):
            raise SpecError(f'material {role}: "along" goes with "follow": "<a mask>"')
        show = spec.get("show") or {}
        if not isinstance(show, dict) or any(k not in CHANNELS for k in show):
            raise SpecError(f"material {role}: show is {{channel: descriptor}}, channels {' '.join(CHANNELS)}")
        units = spec.get("units")
        if units is not None and (not isinstance(units, list) or not units
                                  or any(isinstance(k, bool) or not isinstance(k, (int, str)) for k in units)):
            raise SpecError(f'material {role}: "units" is the units you chose from a look, by key: [12, "freesound:40"]')
        per_author = spec.get("per_author")
        if per_author is not None and (isinstance(per_author, bool) or not isinstance(per_author, int) or per_author < 1):
            raise SpecError(f'material {role}: "per_author" is how many of its units one author may give, 1 or more '
                            '(a Freesound uploader; in a database of your own, a folder)')
        if "pitch_range" in spec:
            r = spec["pitch_range"]
            if (not isinstance(r, list) or len(r) != 2 or r == [None, None]
                    or any(x is not None and (isinstance(x, bool) or not isinstance(x, (int, float))) for x in r)
                    or (r[0] is not None and r[1] is not None and r[0] >= r[1])):
                raise SpecError(f'material {role}: "pitch_range" is [low, high] in midicents, the pitch heard only '
                                'there (null: open), e.g. [3135, 9908] for 50 Hz - 2.5 kHz')
        if "sources" in spec:
            sources_error = library_module("audio_sources").check(spec["sources"])
            if sources_error:
                raise SpecError(f"material {role}: {sources_error}")
        if "classes" in spec:
            classes_error = audio_classes().check(spec["classes"])
            if classes_error:
                raise SpecError(f"material {role}: {classes_error}")
        rank_error = check_rank(spec.get("rank"))
        if rank_error:
            raise SpecError(f"material {role}: {rank_error}")
        if "plan" in spec and not role_plans(spec):
            raise SpecError(f'material {role}: "plan" is the name of the plan it belongs to, or a list of them')
    return dict(found)


def audio_classes():
    """The library's audio_classes (its check and the measures a "classes" makes)."""
    return library_module("audio_classes")


def library_module(name: str):
    """A module of the worker's library (audio_classes, audio_sources), loaded from its file: the worker's
    library is not on the server's path."""
    import sys
    if name in sys.modules:
        return sys.modules[name]
    import importlib.util
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library", f"{name}.py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sys.modules[name] = module
    return module


def check_rank(rank: Any) -> Optional[str]:
    """What is wrong with a role's "rank" ({descriptor: weight} or {descriptor: {"near": v, "weight": w}},
    "match" the words), None when nothing is (its descriptors are checked against the database at the run)."""
    if rank is None:
        return None
    if not isinstance(rank, dict) or not rank:
        return ('"rank" is {"<descriptor>": weight, ...}: > 0 wants more, < 0 less, '
                '{"near": value, "weight": w} close to a value; "match": closeness to the words')
    for key, said in rank.items():
        if isinstance(said, dict):
            if not _number(said.get("near")) or ("weight" in said and not _number(said["weight"])):
                return f'rank {key}: {{"near": <number>, "weight": <number>}}'
        elif not _number(said):
            return f"rank {key}: a weight, a number (> 0 more, < 0 less)"
    return None


def plan_function(name: str) -> str:
    """The function that makes a plan: "plan_" and its name in lower case, every run of other characters
    one underscore ("bell morph" -> plan_bell_morph). The runner calls it when the file has no process."""
    import re
    return "plan_" + re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")


def expand_plan_roles(materials: Any, plan_names: List[str]) -> Dict[str, Any]:
    """A role with "plans" ({plan: {its own keys}}) made into today's roles: one per plan it names, called
    <role>_<plan> with that plan's keys over the role's and "plan" and "of" set, so the code asks
    material(p, "<role>") and gets the plan's own; the role itself stays, shared, only when a plan has no
    entry. Roles without "plans" are left as they are. SpecError says what is wrong."""
    if not isinstance(materials, dict):
        return materials
    out: Dict[str, Any] = {}
    known = [str(n) for n in plan_names]
    for role, spec in materials.items():
        if not (isinstance(spec, dict) and "plans" in spec):
            out[role] = spec
            continue
        own = spec["plans"]
        if not isinstance(own, dict) or not own or not all(isinstance(v, dict) for v in own.values()):
            raise SpecError(f'material {role}: "plans" is {{"<a plan>": {{"text": ..., "becomes": ...}}, ...}}, the '
                             "words of each plan's own material")
        unknown = [n for n in own if n not in known]
        if unknown and known:
            raise SpecError(f'material {role}: "plans" names {", ".join(unknown)}, not among the plans ({", ".join(known)})')
        base = {k: v for k, v in spec.items() if k not in ("plans", "plan", "of")}
        for plan, keys in own.items():
            extra = [k for k in keys if k not in ROLE_PLAN_KEYS]
            if extra:
                raise SpecError(f"material {role}, plan {plan}: no key {', '.join(extra)} "
                              f"({' '.join(k for k in ROLE_PLAN_KEYS if k not in MASK_ROLE_KEYS)})")
            name = f"{role}_{plan_function(plan)[5:]}"
            if name in materials:
                raise SpecError(f"material {role}: plan {plan}'s role would be {name}, which the materials already have")
            out[name] = {**base, **keys, "plan": plan, "of": role}
        if not known or any(n not in own for n in known):   # plans with no entry take the role as it is
            out[role] = base
    return out


def role_plans(spec: Any) -> List[str]:
    """The plans a material role belongs to (its "plan": a name or a list of names); [] when it belongs to
    every plan. A role of its own plans is that plan's material: chosen for that plan alone, by its own
    words (never the layer's text, which every plan shares), the same unit whichever option shows it."""
    said = spec.get("plan") if isinstance(spec, dict) else None
    if isinstance(said, str):
        said = [said]
    if not isinstance(said, list):
        return []
    return [str(n).strip() for n in said if isinstance(n, str) and str(n).strip()]


def layers_of(about: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """The .json's layers, checked (SpecError says what is wrong): {name: {"text": what it sounds like
    alone, in words of hearing; "description": its part in the whole, optional}}. A layer of a layer is
    named by its path ("sand/grains"). A material role may say which layer it feeds ("layer")."""
    found = about.get("layers") or {}
    if not isinstance(found, dict):
        raise SpecError('"layers" must be an object: {layer: {"text": "<what it sounds like alone>"}}')
    out: Dict[str, Dict[str, Any]] = {}
    for name, spec in found.items():
        if not str(name).strip() or any(not part.strip() for part in str(name).split("/")):
            raise SpecError(f"layer {name!r}: a name of a word or a few (a layer of a layer: its path, a/b)")
        if isinstance(spec, str):
            spec = {"text": spec}
        if not isinstance(spec, dict) or not str(spec.get("text") or "").strip():
            raise SpecError(f'layer {name}: give "text", what it sounds like alone ("<one sound, as a caption>")')
        unknown = [k for k in spec if k not in LAYER_KEYS]
        if unknown:
            raise SpecError(f"layer {name}: no key {', '.join(unknown)} ({' '.join(LAYER_KEYS)})")
        out[str(name)] = dict(spec)
    for role, spec in (about.get("materials") or {}).items():
        layer = spec.get("layer") if isinstance(spec, dict) else None
        if layer is not None and layer not in out:
            raise SpecError(f"material {role} feeds the layer {layer}, which \"layers\" does not name "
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
        raise SpecError('"spread" must be an object: {param: [low, high]} or {menu param: [choice, ...]}')
    moved = {p for q in (about.get("qualities") or {}).values() if isinstance(q, dict) for p in (q.get("moves") or {})}
    for plan in about.get("plans") or []:   # a plan's own qualities move theirs too
        for q in ((plan.get("qualities") or {}) if isinstance(plan, dict) else {}).values():
            if isinstance(q, dict):
                moved |= set(q.get("moves") or {})
    for name, values in found.items():
        decl = params.get(name)
        if not isinstance(decl, dict):
            raise SpecError(f"spread {name}: the recipe does not declare it (it has: {', '.join(params) or 'none'})")
        if name in ("variation", "seed"):
            raise SpecError(f"spread {name}: every option has its own already")
        if name in moved:
            raise SpecError(f"spread {name}: a quality moves it; a parameter is in the space or spread, not both")
        if not isinstance(values, list) or len(values) < 2:
            raise SpecError(f"spread {name}: a list, [low, high] or the choices")
        kind = decl.get("type", "slider")
        if kind == "menu":
            options = decl.get("options") or []
            bad = [v for v in values if v not in options]
            if bad:
                raise SpecError(f"spread {name}: {', '.join(map(str, bad))} not among its options ({', '.join(map(str, options))})")
        elif kind == "toggle":
            if any(not isinstance(v, bool) for v in values):
                raise SpecError(f"spread {name}: a toggle spreads over [false, true]")
        else:
            if len(values) != 2 or not all(_number(v) for v in values):
                raise SpecError(f"spread {name}: a slider spreads over [low, high]")
            low, high = sorted(float(v) for v in values)
            rng = decl.get("range")
            if isinstance(rng, list) and len(rng) == 2 and all(_number(v) for v in rng) and (low < min(rng) or high > max(rng)):
                raise SpecError(f"spread {name}: [{low:g}, {high:g}] goes outside its range {rng}")
    return dict(found)


def _layout_base(values: Dict[str, Any], option: int) -> int:
    """The batch's first variation (the panel's): another one lays the options out anew (0: variation 1,
    the default, as before it was known)."""
    try:
        base = abs(int(float(values.get("variation", option)))) - option + 1
    except (TypeError, ValueError):
        return 0
    return base if base > 1 else 0


def spread_values(spread: Dict[str, Any], params: Dict[str, Any], values: Dict[str, Any], option: int,
                  seeds: List[int], options: int = 0) -> Dict[str, Any]:
    """What option `option` (1, 2 ...) of a run of `options` sets from the spread: nothing for option 1 (the
    panel's values); a slider a value of its range from the seeds (the same option, the same value), and
    with `options` known, evenly over the range: the range cut into one slice per option after the first,
    each option in its own slice, the slices shuffled for each slider by the seeds (a Latin hypercube: every
    slider's range covered, no two options alike in any); the menus and toggles counted through every
    combination of their choices (the first one fastest, from the panel's), not in step: two menus of three
    give all nine before one comes back."""
    if option <= 1 or not spread:
        return {}
    out: Dict[str, Any] = {}
    base = _layout_base(values, option)
    count = option - 1   # the combination, counted in mixed radix over the menus
    for name, choices in spread.items():
        decl = params.get(name) if isinstance(params.get(name), dict) else {}
        if decl.get("type") in ("menu", "toggle"):
            now = values.get(name, decl.get("value"))
            start = choices.index(now) if now in choices else -1
            out[name] = choices[(start + count) % len(choices)]
            count //= max(1, len(choices))
        else:
            low, high = sorted(float(v) for v in choices)
            u = _slice_u(seeds, name, option, options, base)   # its own slice of the range (option 2 .. options)
            v = low * (high / low) ** u if low > 0 and high / low >= 4 else low + (high - low) * u
            out[name] = int(round(v)) if _whole(decl) else round(v, 4)
    return out


# ── Plans: the options of a run pre-composed ─────────────────────────── #
#
# A run gives several options; they must be other compositions, not the same one with other material.
# The model writes them before the code, as "plans" in the .json, and the code makes each one:
#
#     "plans": [
#       {"name": "metal, granular hold",
#        "idea": "a struck plate whose ring is torn into grains while the rain thins to a tone",
#        "layers": {"hit":  {"material": "struck metal plate", "technique": "plain attack, pitched up",
#                            "register": "high, about 8400", "time": "one hit at the start"},
#                   "hold": {"material": "the plate's own ring", "technique": "granular, sparse grains",
#                            "register": "the hit's", "time": "swells for 4 s, then breaks up"},
#                   ...},
#        "relation": "the hold grows out of the hit; the rain covers it at the end",
#        "description": "a bright metal strike whose ring breaks into grains as the rain fades",   for the user
#        "chain": {"hit": ["pitch +700", "transients"], "hold": ["grains scan 0", "space plate 0.2"],
#                  "mix": ["finish glue 0.3"]},   each layer's calls in order (and the mix's): the panel shows them
#        "qualities": {"distance": 0.2},          optional: where the option starts in the qualities
#        "values": {"hit_pitch": 8400}},          optional: parameters the plan sets
#       ...]
#
# The code reads p["plan"] (a menu the panel gets, its options the plans' names) and makes that plan.
# Option 1 is the panel's plan at the panel's values; option k the k-th plan after it, at its own
# values and at a quality point of its own. The panel's plans tab shows each plan's description and
# chain (plan_cards); a click there makes that plan. Plans are checked as text: a layer whose material or
# technique is alike in most plans is refused, naming it. Register and time are not: the request often
# fixes them (a hit at the start, rain broad), and refusing them only made the model invent differences.

PLAN_KEYS = ("name", "idea", "description", "chain", "layers", "relation", "qualities", "values")
MIX_CHAIN = "mix"   # a chain's key for what is done to the whole (master, buses), besides the layers
PLAN_ASPECTS = ("material", "technique", "register", "time")
PLAN_STRICT = ("material", "technique")   # alike in at most half the plans; register and time not checked
MOST_PLANS = 12
PLANS = 3   # plans a prompt pre-composes (his call 2026-12-05: 5 took ~4 min of writing); a run's other options are
            # those plans again at other quality points (plan_index goes round)


def plans_wanted(options: int) -> int:
    """How many plans a prompt pre-composes for a run of `options` options: PLANS, fewer when the run has fewer
    options, never under 2."""
    try:
        return max(2, min(PLANS, int(options or 0)))
    except (TypeError, ValueError):
        return PLANS
QUALITY_EDGE = 0.1   # options' quality points stay this far inside the ends
_STOP = {"a", "an", "the", "and", "or", "of", "to", "in", "on", "at", "by", "for", "with", "from", "into",
         "its", "it", "is", "as", "then", "than", "that", "this", "very", "more", "less", "some", "one",
         "each", "all", "every", "like", "about", "over", "under", "out", "up", "down", "while", "but"}


def _words(text: Any) -> frozenset:
    """The content words of a plan's text: lower case, no small words, a plural's s dropped."""
    import re
    out = set()
    for w in re.findall(r"[a-zA-Z0-9]+", str(text).lower()):
        if w in _STOP or (len(w) < 3 and not w.isdigit()):
            continue
        out.add(w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w)
    return frozenset(out)


def _alike(a: frozenset, b: frozenset, threshold: float) -> bool:
    if not a and not b:
        return True
    if not a or not b:
        return False
    return len(a & b) / len(a | b) >= threshold


def _largest_alike(texts: List[Any], threshold: float) -> List[int]:
    """The largest group of texts each alike to its first (indices), in their order."""
    words = [_words(t) for t in texts]
    best: List[int] = []
    for i in range(len(words)):
        group = [j for j in range(len(words)) if _alike(words[i], words[j], threshold)]
        if len(group) > len(best):
            best = group
    return best


def _value_problem(param: str, value: Any, params: Dict[str, Any]) -> Optional[str]:
    """What is wrong with setting param to value (None: nothing)."""
    decl = params.get(param)
    if not isinstance(decl, dict):
        return f"the recipe does not declare {param} (it has: {', '.join(params) or 'none'})"
    kind = decl.get("type", "slider")
    if kind == "menu":
        if value not in (decl.get("options") or []):
            return f"{param} {value} is not among its options ({', '.join(map(str, decl.get('options') or []))})"
    elif kind == "toggle":
        if not isinstance(value, bool):
            return f"{param} is a toggle, true or false"
    elif kind in ("slider", "seed"):
        if not _number(value):
            return f"{param} takes a number"
        rng = decl.get("range")
        if isinstance(rng, list) and len(rng) == 2 and all(_number(r) for r in rng) and not min(rng) <= float(value) <= max(rng):
            return f"{param} {value:g} is outside its range {rng}"
    return None


def plans_of(about: Dict[str, Any], params: Dict[str, Any], least: int = 0,
             most: Optional[int] = None) -> List[Dict[str, Any]]:
    """The .json's plans, checked (SpecError says what is wrong, and which plans are alike in what).
    least: how many there must be at least; most: at most (MOST_PLANS without). [] when there are none."""
    found = about.get("plans")
    if found is None or found == []:
        owned = [r for r, spec in (about.get("materials") or {}).items() if role_plans(spec)]
        if owned:
            raise SpecError(f'material {", ".join(owned)}: "plan" names a plan, but the recipe has no plans '
                             '(drop "plan", or send the plans)')
        return []
    if not isinstance(found, list):
        raise SpecError('"plans" must be a list: [{"name", "idea", "layers": {layer: {"material", "technique", '
                         '"register", "time"}}, "relation"}, ...]')
    top = MOST_PLANS if most is None else max(2, int(most))
    if len(found) < max(2, least) or len(found) > top:
        wanted = max(2, least)
        exactly = wanted == top
        raise SpecError(f"plans: {len(found)} given; pre-compose " + (f"exactly {wanted}" if exactly else
                        f"{wanted} to {top}") + ", each another way to the sound (a run's other options are "
                        "those plans again at other quality points)")
    qualities = qualities_of(about, params) if about.get("qualities") else {}
    declared_layers = set((about.get("layers") or {}).keys()) if isinstance(about.get("layers"), dict) else set()
    out: List[Dict[str, Any]] = []
    names: List[str] = []
    layer_names: Optional[List[str]] = None
    for i, plan in enumerate(found, 1):
        if not isinstance(plan, dict):
            raise SpecError(f"plan {i}: an object, {{\"name\", \"idea\", \"layers\", \"relation\"}}")
        name = str(plan.get("name") or "").strip()
        if not name:
            raise SpecError(f'plan {i}: give "name", a few words for it (the panel\'s plan menu shows it)')
        if name in names:
            raise SpecError(f"plan {name}: two plans have this name")
        same_fn = [n for n in names if plan_function(n) == plan_function(name)]
        if same_fn or plan_function(name) == "plan_":
            raise SpecError(f"plan {name}: its function would be {plan_function(name)}"
                             + (f", as plan {same_fn[0]}'s: name them apart" if same_fn else ": give it a name in words"))
        names.append(name)
        unknown = [k for k in plan if k not in PLAN_KEYS]
        if unknown:
            raise SpecError(f"plan {name}: no key {', '.join(unknown)} ({' '.join(PLAN_KEYS)})")
        if not str(plan.get("idea") or "").strip():
            raise SpecError(f'plan {name}: give "idea", the composition in a sentence or two')
        layers = plan.get("layers")
        if not isinstance(layers, dict) or not layers:
            raise SpecError(f'plan {name}: give "layers", {{layer: {{{", ".join(PLAN_ASPECTS)}}}}} for every layer')
        for layer, spec in layers.items():
            if not isinstance(spec, dict):
                raise SpecError(f"plan {name}, layer {layer}: {{{', '.join(PLAN_ASPECTS)}}}")
            missing = [a for a in PLAN_ASPECTS if not str(spec.get(a) or "").strip()]
            if missing:
                raise SpecError(f"plan {name}, layer {layer}: give {', '.join(missing)} (in words: "
                                 "what sound, made how, where in pitch, how it goes in time)")
            extra = [k for k in spec if k not in PLAN_ASPECTS]
            if extra:
                raise SpecError(f"plan {name}, layer {layer}: no key {', '.join(extra)} ({' '.join(PLAN_ASPECTS)})")
            if declared_layers and layer not in declared_layers:
                raise SpecError(f"plan {name}: layer {layer} is not among the layers ({', '.join(sorted(declared_layers))})")
        if layer_names is None:
            layer_names = list(layers)
        elif set(layers) != set(layer_names):
            raise SpecError(f"plan {name} describes the layers {', '.join(layers)}, plan {names[0]} "
                             f"{', '.join(layer_names)}: every plan describes the same layers (one may be "
                             f"silent in a plan: say so in its technique and time)")
        if not str(plan.get("description") or "").strip():
            raise SpecError(f'plan {name}: give "description", what the user hears in plain words, a sentence or '
                             "two (the panel's plans tab shows it)")
        chain = plan.get("chain")
        if not isinstance(chain, dict) or not chain:
            raise SpecError(f'plan {name}: give "chain", each layer\'s calls in order as the code makes them '
                             f'{{"<layer>": ["<call> <its setting>", ...], "{MIX_CHAIN}": [...]}} (the panel shows it; '
                             "[] for a layer placed as found)")
        for layer, steps in chain.items():
            if layer != MIX_CHAIN and layer not in layers:
                raise SpecError(f"plan {name}: chain names {layer}, not among its layers ({', '.join(layers)}) "
                                 f"or {MIX_CHAIN}")
            if not isinstance(steps, list) or not all(isinstance(x, str) and x.strip() for x in steps):
                raise SpecError(f'plan {name}: chain {layer} is a list of steps in words, ["grains scan 0", ...]')
        missing_chain = [l for l in layers if l not in chain]
        if missing_chain:
            raise SpecError(f"plan {name}: chain has no {', '.join(missing_chain)} (every layer: [] when placed as found)")
        if len(layers) > 1 and not str(plan.get("relation") or "").strip():
            raise SpecError(f'plan {name}: give "relation", how its layers meet (which sets off, covers or '
                             "becomes which)")
        points = plan.get("qualities") or {}
        if not isinstance(points, dict):
            raise SpecError(f'plan {name}: qualities is {{"<its own>": {{"ends", "moves", "value"}}, '
                             '"<a shared one>": <where it starts, 0..1>}')
        own = own_qualities(plan, params, qualities)   # SpecError names what is wrong
        for q, v in points.items():
            if q in own:
                continue
            if q not in qualities:
                raise SpecError(f"plan {name}: no quality {q} (shared: {', '.join(qualities) or 'none'}; a quality of "
                                 'its own is {"ends", "moves", "value"})')
            if not _number(v) or not 0 <= float(v) <= 1:
                raise SpecError(f"plan {name}: quality {q} is a position from 0 to 1")
        values = plan.get("values") or {}
        if not isinstance(values, dict):
            raise SpecError(f"plan {name}: values is {{param: value}}")
        moved = {p for q in {**qualities, **own}.values() for p in q["moves"]}
        for param, value in values.items():
            if param in ("plan", "variation", "seed"):
                raise SpecError(f"plan {name}: values cannot set {param}")
            if param in moved:
                raise SpecError(f"plan {name}: {param} is moved by a quality; give the quality's position "
                                 "(or its value) in the plan's qualities instead")
            problem = _value_problem(param, value, params)
            if problem:
                raise SpecError(f"plan {name}: {problem}")
        out.append({"name": name, **{k: plan[k] for k in PLAN_KEYS if k != "name" and k in plan}})
    for role, spec in (about.get("materials") or {}).items():   # a plan's own roles name plans that exist
        unknown = [n for n in role_plans(spec) if n not in names]
        if unknown:
            raise SpecError(f'material {role}: "plan" names {", ".join(unknown)}, not among the plans '
                             f'({", ".join(names)})')
    _plans_differ(out, about.get("materials"))
    return out


def bus_layers(plans: List[Dict[str, Any]], materials: Any = None) -> set:
    """The layers made of the other layers (a shared room, a return): every plan's chain for it starts with
    "bus", or the materials say which layers they feed and none feeds it. Their material is the others' in every
    plan: only their technique can differ (2026-12-13: "the four layers sent" refused as alike material)."""
    found = set()
    fed = {str(spec.get("layer")) for spec in (materials or {}).values()
           if isinstance(spec, dict) and spec.get("layer")} if isinstance(materials, dict) else set()
    for layer in plans[0]["layers"]:
        chains = [p.get("chain", {}).get(layer) for p in plans]
        if all(isinstance(c, list) and c and all(str(x).strip().lower().startswith("bus") for x in c) for c in chains):
            found.add(layer)
        elif fed and layer not in fed:
            found.add(layer)
    return found


def _plans_differ(plans: List[Dict[str, Any]], materials: Any = None) -> None:
    """Refuses plans that are one composition: a layer's material or technique alike in more than half of
    them (a bus layer's material not: it is the others'), two ideas alike, or two plans with the same material
    and technique in every layer."""
    n = len(plans)
    problems: List[str] = []
    names = [p["name"] for p in plans]
    buses = bus_layers(plans, materials)
    for layer in plans[0]["layers"]:
        for aspect in PLAN_STRICT:
            if aspect == "material" and layer in buses:
                continue
            texts = [p["layers"][layer][aspect] for p in plans]
            group = _largest_alike(texts, 0.5)
            if len(group) > max(1, n // 2):
                problems.append(f'{layer} {aspect}: "{texts[group[0]]}" or alike in {len(group)} of {n} plans '
                                f"({', '.join(names[j] for j in group)})")
    ideas = _largest_alike([p["idea"] for p in plans], 0.6)
    if len(ideas) > 1:
        problems.append(f"idea: plans {', '.join(names[j] for j in ideas)} say nearly the same")
    for i in range(n):
        for j in range(i + 1, n):
            same = all(_alike(_words(plans[i]["layers"][l][a]), _words(plans[j]["layers"][l][a]), 0.5)
                       for l in plans[0]["layers"] for a in PLAN_STRICT if not (a == "material" and l in buses))
            if same:
                problems.append(f"plans {names[i]} and {names[j]}: the same material and technique in every layer")
    if problems:
        raise SpecError("the plans are too alike: one composition, not other compositions. Alike: "
                         + "; ".join(problems) + ". Each plan is another way to the sound: another kind of material, "
                         "another technique (granular, spectral freeze, time stretch, resonator bank, morph, mosaic, "
                         "cross ...), another register, another shape in time, layers meeting otherwise")


def plan_index(plans: List[Dict[str, Any]], values: Dict[str, Any], option: int) -> int:
    """Which plan option `option` makes: option 1 the panel's (p["plan"]), each next one the plan after."""
    if not plans:
        return -1
    names = [p["name"] for p in plans]
    start = names.index(values.get("plan")) if values.get("plan") in names else 0
    return (start + max(1, int(option)) - 1) % len(plans)


def plan_param(plans: List[Dict[str, Any]], declared: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The panel's plan menu: its options the plans' names, at the declared value when it is one of them."""
    names = [p["name"] for p in plans]
    now = (declared or {}).get("value")
    return {"type": "menu", "options": names, "value": now if now in names else names[0],
            "description": "which pre-composed plan the sound makes (each option of a run is another one)"}


def _slice_u(seeds: List[int], name: str, option: int, options: int, base: int) -> float:
    """A position 0..1 for option `option` (2 ..) of a run: with `options` known, each option in its own
    slice of 0..1, the slices shuffled per name by the seeds (a Latin hypercube); else drawn."""
    import zlib
    import numpy as np
    g = np.random.default_rng([*[abs(int(s)) for s in seeds], int(option), zlib.crc32(name.encode())]
                              + ([base] if base else []))
    u = float(g.random())
    slices = int(options) - 1
    if slices >= 2 and option - 2 < slices:
        order = np.random.default_rng([*[abs(int(s)) for s in seeds], slices, zlib.crc32(name.encode())]
                                      + ([base] if base else [])).permutation(slices)
        u = (int(order[option - 2]) + u) / slices
    return u


def own_qualities(plan: Dict[str, Any], params: Dict[str, Any],
                  shared: Optional[Dict[str, Dict[str, Any]]] = None) -> Dict[str, Dict[str, Any]]:
    """A plan's own qualities (its "qualities" entries that are objects, {"ends", "moves", "value", ...}),
    checked as the recipe's are: the controls of this approach, shown on the panel while it is the plan.
    shared: the recipe's qualities; an own quality takes none of their names or parameters."""
    shared = shared or {}
    found = {q: v for q, v in (plan.get("qualities") or {}).items() if isinstance(v, dict)}
    if not found:
        return {}
    name = plan.get("name")
    clash = [q for q in found if q in shared]
    if clash:
        raise SpecError(f"plan {name}: {', '.join(clash)} is a shared quality; its own qualities take other names")
    try:
        own = qualities_of({"qualities": found}, params)
    except SpecError as exc:
        raise SpecError(f"plan {name}: {exc}") from None
    taken = {p: q for q, v in shared.items() for p in v["moves"]}
    for q, v in own.items():
        both = [p for p in v["moves"] if p in taken]
        if both:
            raise SpecError(f"plan {name}: its quality {q} moves {', '.join(both)}, which the shared quality "
                             f"{taken[both[0]]} moves: a parameter belongs to one quality")
    return own


def plan_qualities(plans: List[Dict[str, Any]], params: Dict[str, Any],
                   shared: Optional[Dict[str, Dict[str, Any]]] = None) -> Dict[str, Dict[str, Dict[str, Any]]]:
    """{plan name: its own qualities} for the plans that have any."""
    out = {}
    for plan in plans or []:
        own = own_qualities(plan, params, shared)
        if own:
            out[plan["name"]] = own
    return out


def qualities_for(shared: Dict[str, Dict[str, Any]], plans: List[Dict[str, Any]], params: Dict[str, Any],
                  plan_name: Any) -> Dict[str, Dict[str, Any]]:
    """The qualities the panel shows for a plan: the shared ones and the plan's own."""
    plan = next((q for q in plans or [] if q.get("name") == plan_name), None)
    return {**shared, **(own_qualities(plan, params, shared) if plan else {})}


def option_values(qualities: Dict[str, Dict[str, Any]], plans: List[Dict[str, Any]], params: Dict[str, Any],
                  values: Dict[str, Any], option: int, seeds: List[int], options: int = 0) -> Dict[str, Any]:
    """What option `option` (2 ..) of a run sets besides the spread: a quality point of its own (every
    quality spread over the options, QUALITY_EDGE inside its ends; a plan's own positions win) and, with
    plans, its plan ("plan" and the plan's values). Nothing for option 1: the panel's values."""
    if option <= 1 or (not qualities and not plans):
        return {}
    out: Dict[str, Any] = {}
    base = _layout_base(values, option)
    plan = plans[plan_index(plans, values, option)] if plans else None
    own = own_qualities(plan, params, qualities) if plan else {}
    every = {**qualities, **own}   # the shared qualities and the plan's own: each option a point of its own
    if every:
        point = {q: round(QUALITY_EDGE + (1 - 2 * QUALITY_EDGE) * _slice_u(seeds, "quality " + q, option, options, base), 4)
                 for q in every}
        if plan:   # where the plan starts on a shared quality wins
            point.update({q: float(v) for q, v in (plan.get("qualities") or {}).items() if not isinstance(v, dict)})
        out.update(values_at(every, params, point))
    if plan:
        out.update(plan.get("values") or {})
        out["plan"] = plan["name"]
    return out


def plan_cards(plans: List[Dict[str, Any]], qualities: Dict[str, Dict[str, Any]],
               params: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The plans as the panel's plans tab shows them: {"name", "description", "chain", "values",
    "qualities"}: values what a click sets (the plan, its values, where it starts on shared qualities,
    its own qualities at their values), qualities its own ({name: quality}: the panel's dials for it)."""
    out = []
    for plan in plans:
        values: Dict[str, Any] = {}
        own = own_qualities(plan, params, qualities)
        starts = {q: float(v) for q, v in (plan.get("qualities") or {}).items() if not isinstance(v, dict) and q in qualities}
        if starts:   # only what the plan's positions on shared qualities move
            values.update(values_at({q: qualities[q] for q in starts}, params, starts))
        if own:
            values.update(values_at(own, params))
        values.update(plan.get("values") or {})
        values["plan"] = plan["name"]
        out.append({"name": plan["name"], "description": str(plan.get("description") or plan.get("idea") or ""),
                    "chain": dict(plan.get("chain") or {}), "values": values,
                    **({"qualities": own} if own else {})})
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
        out.append({"unit": u.key, "id": int(u.id), "database_path": str(u.corpus.path), "name": u.name, "path": u.path, "level": u.level,
                    "start_ms": round(u.start_ms), "end_ms": round(u.end_ms),
                    "similarity": None if u.similarity is None else round(u.similarity, 3),
                    "at": at, "values": {show[ch]: (None if raw[ch][i] is None else round(float(raw[ch][i]), 3))
                                         for ch in show if _number(raw[ch][i])}})
    return out


__all__ = ["qualities_of", "values_at", "full_point", "materials_of", "layers_of", "spread_of", "spread_values",
           "plans_of", "plans_wanted", "PLANS", "role_plans", "plan_index", "plan_param",
           "option_values", "plan_cards", "own_qualities", "plan_qualities", "qualities_for", "PLAN_ASPECTS", "MIX_CHAIN",
           "show_of", "placed", "SpecError", "CHANNELS", "FIND_KEYS", "SHOW", "LAYER_KEYS"]
