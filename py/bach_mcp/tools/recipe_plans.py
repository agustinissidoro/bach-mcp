"""recipe_plans.py: the plans of a buffer recipe made by their own code (send_buffer_process's static check).

The plans are checked as text (recipe_spec.plans_of); this reads the code that makes them. Two plans described
apart but built by the same calls are one composition with other numbers: the options sound alike,
whatever the plans say. What is refused here:

  - plans that are rows of one table (a dict of numbers per plan name) run by one function: each plan
    has its own code (its plan_<name> function, or a branch on p["plan"]);
  - two plans whose code calls mostly the same techniques (the library's engines, treatments and
    effects, followed into the helpers each one calls; a call's way counted apart: morph by model and
    by frames are two; placing, panning, gains and curves not counted).

The same comparison runs on the plans alone, before any code (plans_ways_refusal): each plan's "chain"
names its calls, so two plans that will be built by the same ways are refused while a resend is a few
lines of JSON, not a whole file.

Everything here reads the code (ast); nothing runs.
"""

from __future__ import annotations

import ast
import os
import re
from typing import Dict, List, Optional, Set

LIBRARY_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "audio_processing", "library")
VERB_FILES = ("audio_engines.py", "audio_treat.py", "audio_core.py")
AP_VERBS = {"saturate", "compress", "eq", "space", "echo", "modulate", "crush", "use"}
COMPOSING = {"events", "play", "voice", "pieces", "focus", "route"}   # how sounds are placed in time: every
# plan places its sounds, and a shared placing helper made every plan "alike" in the code while their
# chains (which name the ways, not the placing) differed; counted as placing, not as a technique
PLUMBING = {   # placing, levels, curves and reading: every plan does them, they make no technique
    "pan", "fade", "gain", "shape", "slice", "then", "curve", "mix", "db", "to_db", "seeds", "finish", "level",
    "place", "layer", "master", "material", "sound", "become", "normalize", "trim", "mono", "stereo", "rng",
    "length", "at_rate", "decay", "swell", "thin", "attack", "body",
}
WAY_ARGS = {   # one call, several ways: its argument says which (the default when not given)
    "morph": ("method", "model"), "resonator": ("method", "spectral"),
    "grains": ("mode", "cloud"), "mosaic": ("method", "frames"),
}
WAY_VALUES = {   # the ways each of them knows, read from the library (a chain says "morph frames")
    "morph": ("audio_morph.py", "MORPH_METHODS"), "resonator": ("audio_engines.py", "RESONATOR_METHODS"),
    "grains": ("audio_grain.py", "MODES"), "mosaic": ("audio_mosaic.py", "METHODS"),
}
ALIKE = 0.75     # two plans whose techniques overlap this much (shared over all) are refused
LEAST = 3        # ... when they use at least so many techniques between them


def _all_of(path: str) -> Set[str]:
    """The names in a library file's __all__, read from its source."""
    try:
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
    except (OSError, SyntaxError):
        return set()
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            try:
                return {str(v) for v in ast.literal_eval(node.value)}
            except ValueError:
                return set()
    return set()


_verbs: Optional[Set[str]] = None


def verbs() -> Set[str]:
    """The techniques a plan can call: the engines', treatments' and core's names, the effects, the
    composing calls; placing and levels left out (PLUMBING)."""
    global _verbs
    if _verbs is None:
        found: Set[str] = set(AP_VERBS)
        for name in VERB_FILES:
            found |= _all_of(os.path.join(LIBRARY_DIR, name))
        _verbs = {v for v in found if v not in PLUMBING and v not in COMPOSING and not v.isupper()}
    return _verbs


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _strings(node: ast.AST) -> Set[str]:
    return {n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)}


def _regions(tree: ast.Module, names: List[str]) -> tuple:
    """({plan: [nodes that make it]}, {plan: True when it is only a key of a table of values})."""
    functions = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    by_norm = {_norm(f): node for f, node in functions.items()}
    regions: Dict[str, List[ast.AST]] = {n: [] for n in names}
    tabled: Dict[str, bool] = {n: False for n in names}
    from ..audio_processing.recipe_spec import plan_function
    for plan in names:   # a function named for the plan (plan_<name>, the runner's, or the name itself)
        f = functions.get(plan_function(plan)) or functions.get(plan) or by_norm.get(_norm(plan))
        if f is not None:
            regions[plan].append(f)
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):   # {"plan": function} dispatch, or {"plan": {numbers}} table
            for k, v in zip(node.keys, node.values):
                if not (isinstance(k, ast.Constant) and k.value in regions):
                    continue
                if isinstance(v, ast.Name) and v.id in functions:
                    regions[k.value].append(functions[v.id])
                elif isinstance(v, ast.Lambda):
                    regions[k.value].append(v)
                elif isinstance(v, (ast.Dict, ast.Call, ast.Tuple, ast.List, ast.Constant)):
                    tabled[k.value] = True
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "dict":
            continue
        elif isinstance(node, ast.If):   # if p["plan"] == "plan": ... (or in (...))
            said = {s for c in ast.walk(node.test) if isinstance(c, ast.Compare) for s in _strings(c)}
            for plan in said & set(regions):
                regions[plan].extend(node.body)
    return regions, tabled


def _way(name: str, call: ast.Call) -> str:
    """A technique as called: "morph:frames", "resonator:filters"; the name alone for a call of one way,
    or when its way comes from a variable (not known here)."""
    if name not in WAY_ARGS:
        return name
    key, default = WAY_ARGS[name]
    for kw in call.keywords:
        if kw.arg == key:
            return f"{name}:{kw.value.value}" if isinstance(kw.value, ast.Constant) else name
    return f"{name}:{default}"


def _calls(nodes: List[ast.AST], functions: Dict[str, ast.FunctionDef], seen: Set[str],
           also: frozenset = frozenset()) -> Set[str]:
    """The techniques called in these nodes and in the helpers they call (followed once each); also:
    more names to collect (the placing calls, for what a chain may name)."""
    known = verbs() | also
    out: Set[str] = set()
    for root in nodes:
        for node in ast.walk(root):
            if not isinstance(node, ast.Call):
                continue
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None
            if not name:
                continue
            if name in known:
                out.add(_way(name, node))
            if name in functions and name not in seen and name != "process":
                seen.add(name)
                out |= _calls([functions[name]], functions, seen, also)
    return out


def _constant(file: str, name: str) -> tuple:
    """A tuple constant of a library file, read from its source."""
    try:
        with open(os.path.join(LIBRARY_DIR, file), encoding="utf-8") as f:
            tree = ast.parse(f.read())
    except (OSError, SyntaxError):
        return ()
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            try:
                return tuple(str(v) for v in ast.literal_eval(node.value))
            except ValueError:
                return ()
    return ()


_way_values: Optional[Dict[str, tuple]] = None


def way_values() -> Dict[str, tuple]:
    global _way_values
    if _way_values is None:
        _way_values = {call: _constant(file, const) for call, (file, const) in WAY_VALUES.items()}
    return _way_values


def step_way(step: str) -> Optional[str]:
    """The technique a chain step names ("morph frames 0.5" -> "morph:frames", "grains scan 0" ->
    "grains:cloud", "s.saturate 0.3" -> "saturate"), or None for placing, levels and free words."""
    words = re.findall(r"[a-z_]+", str(step).lower())
    while words and words[0] in ("s", "ae", "ac", "at", "ap", "acomp", "x", "self"):
        words = words[1:]
    if not words or words[0] not in verbs():
        return None
    name = words[0]
    if name not in WAY_ARGS:
        return name
    said = [w for w in words[1:] if w in way_values().get(name, ())]
    return f"{name}:{said[0] if said else WAY_ARGS[name][1]}"


def _alike_answer(alike: List[str], before_code: bool = False) -> str:
    return (("plans that will be built by the same calls (their chains): " if before_code else
             "plans built by the same calls: ") + "; ".join(alike) + ". Each plan solves each task another way "
            "(a sound held: resonator spectral, resonator filters, hold scan 0, grains scan 0, stretch, texture; X into Y: morph model, "
            "morph frames, cross, mosaic frames, mosaic units, vocoder, imprint, resonator like=Y), not the "
            "same chain with other numbers")


def _alike_pairs(made: Dict[str, Set[str]]) -> List[str]:
    names, alike = list(made), []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            union, shared = made[a] | made[b], made[a] & made[b]
            if len(union) >= LEAST and len(shared) / len(union) >= ALIKE:
                alike.append(f"{a} and {b} (both {', '.join(sorted(shared))})")
    return alike


def plan_ways(plan: Dict) -> Set[str]:
    """The techniques a plan's chain names, every layer's and the mix's."""
    return {w for steps in (plan.get("chain") or {}).values() if isinstance(steps, list)
            for w in (step_way(x) for x in steps) if w}


def plans_ways_refusal(plans: List[Dict]) -> Optional[str]:
    """construction_refusal's comparison on the plans alone: two plans whose chains name mostly the same
    ways are refused before any code is written. None when they differ (or say too little)."""
    made = {str(p.get("name")): plan_ways(p) for p in plans if isinstance(p, dict) and p.get("name")}
    if len(made) < 2:
        return None
    alike = _alike_pairs(made)
    return _alike_answer(alike, before_code=True) if alike else None


def construction_refusal(code: str, plans: List[str]) -> Optional[str]:
    """Why the plans are not each their own construction (an ERROR line's text), or None."""
    names = [p for p in plans if p]
    if len(names) < 2:
        return None
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None   # the syntax is said elsewhere
    functions = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    regions, tabled = _regions(tree, names)
    own = [n for n in names if regions[n]]
    in_table = [n for n in names if tabled[n] and not regions[n]]
    if len(in_table) * 2 >= len(names) and len(own) < 2:
        return ("the plans " + ", ".join(in_table) + " are rows of one table of numbers run by one function: that is "
                "one composition with other numbers, and the options sound alike whatever the plans say. Write each "
                "plan as its own function, plan_<its name>(x, sr, p), with its own techniques, "
                "layers and placement: what its plan's text says, not one chain with other settings")
    alike = _alike_pairs({n: _calls(regions[n], functions, set()) for n in own})
    return _alike_answer(alike) if alike else None


def chain_refusal(code: str, plans: List[Dict]) -> Optional[str]:
    """Why a plan's "chain" (the panel shows it) does not say what its code does, or None: a step whose
    first word is a call of the library (grains, resonator, saturate ...) that the plan's code never
    makes. Other words are free; a plan whose code is not found (one function for all) is not read."""
    names = [str(p.get("name") or "") for p in plans if p.get("name")]
    if not names:
        return None
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    functions = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    regions, _ = _regions(tree, names)
    known = verbs() | PLUMBING | COMPOSING
    wrong = []
    for plan in plans:
        name = str(plan.get("name") or "")
        if not regions.get(name):
            continue
        made = {c.split(":")[0] for c in _calls(regions[name], functions, set(), frozenset(COMPOSING))}
        made |= {n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id
                 for root in regions[name] for n in ast.walk(root) if isinstance(n, ast.Call)
                 and isinstance(n.func, (ast.Attribute, ast.Name))}
        for layer, steps in (plan.get("chain") or {}).items():
            for step in steps or []:
                first = re.split(r"[^a-zA-Z_]+", str(step).strip(), maxsplit=1)[0].lower()
                if first in known and first not in made and first not in PLUMBING:
                    wrong.append(f'{name}, {layer}: "{step}" ({first} is not called in its code)')
    if wrong:
        return ("a plan's chain says calls its code does not make (the panel shows the chain to the user): "
                + "; ".join(wrong) + ". Write each chain as the plan's code makes it, in order")
    return None


__all__ = ["construction_refusal", "chain_refusal", "plans_ways_refusal", "plan_ways", "step_way", "verbs", "ALIKE"]
