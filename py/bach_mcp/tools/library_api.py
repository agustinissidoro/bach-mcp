"""
library_api.py
--------------
The recipe library's calls, exactly: every function and method a recipe may call, with its real
argument names and defaults, read from the library's source (nothing is imported). It goes into
the buffer skill where the line <!-- library api --> stands (prompt/skill.py), so the model writes
names it has read, not names it remembers. Being made from the code, it is never out of date: a
renamed argument is renamed here at the next start.

What is left out: names starting with _ or set_ (the runner's), and what the static check refuses
(buffer_process_tools: REPLACED, REPLACED_ON_SOUND, COMPOSE_GONE).
"""

from __future__ import annotations

import ast
import functools
import os
from typing import Dict, Iterable, List, Optional, Sequence

from .buffer_process_tools import COMPOSE_GONE, LIBRARY, REPLACED, REPLACED_ON_SOUND, SHORT

MARKER = "<!-- library api -->"
# the space's calls, only in the part of the skill for more than 2 channels (<!-- when speakers -->):
# a stereo buffer's sheet has no scene, no az/el/distance on the canvas and no sp (2026-12-08)
SPACE_MARKER = "<!-- library api space -->"
SPACE_ARGS = ("az", "el", "distance", "spread", "width", "room")   # canvas.layer / canvas.place
SPACE_FIELDS = ("az", "el", "distance", "spread")                    # an event's
# the masks' calls, only in the part of the skill for an instance with masks (gated by presence, his call
# 2026-12-10): with none, the sheet has no ac.mask and no events(edges=)
MASK_MARKER = "<!-- library api masks -->"
MASK_ARGS = ("edges",)                                                # canvas.events
MASK_METHODS = ("follow",)                                            # an Events list's
DEFAULT_CHARS = 16   # a default longer than this is shown as …
# a corpus's methods the runner and the analysis use, never a recipe (left out of the sheet only: not refused)
CORPUS_INTERNAL = ("analysis", "centred", "clap", "close", "kept_levels", "kind_shift", "labels", "music_score",
                   "own_vector", "penalty", "raw_own_vector", "raw_vector", "refresh", "sound_embedding", "tag_boost",
                   "tag_penalty", "term_labels", "text_embedding", "text_labels", "vectors", "timbre", "kind_of")


@functools.lru_cache(maxsize=None)
def _tree(module: str) -> Optional[ast.Module]:
    try:
        with open(os.path.join(LIBRARY, module + ".py"), encoding="utf-8") as f:
            return ast.parse(f.read())
    except (OSError, SyntaxError):
        return None


def _all(tree: ast.Module) -> Optional[List[str]]:
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            try:
                return list(ast.literal_eval(node.value))
            except ValueError:
                return None
    return None


def _default(node: ast.AST) -> str:
    text = ast.unparse(node)
    return text if len(text) <= DEFAULT_CHARS else "…"


def _space_rooms() -> List[str]:
    """The room words of audio_space (read from its source)."""
    tree = _tree("audio_space")
    for node in (tree.body if tree is not None else []):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "ROOMS" for t in node.targets) \
                and isinstance(node.value, ast.Dict):
            return [k.value for k in node.value.keys if isinstance(k, ast.Constant)]
    return []


def signature(fn: ast.FunctionDef, drop: Sequence[str] = ("self",), hide: Sequence[str] = ()) -> str:
    """name(a, b=1, *, c=2, **kw): its arguments as the call takes them, `drop` left out."""
    a = fn.args
    positional = a.posonlyargs + a.args
    defaults = [None] * (len(positional) - len(a.defaults)) + list(a.defaults)
    out: List[str] = []
    for p, d in zip(positional, defaults):
        if p.arg in drop:
            continue
        out.append(p.arg if d is None else f"{p.arg}={_default(d)}")
    if a.vararg:
        out.append("*" + a.vararg.arg)
    elif [p for p in a.kwonlyargs if not p.arg.startswith("_") and p.arg not in hide]:
        out.append("*")
    for p, d in zip(a.kwonlyargs, a.kw_defaults):
        if p.arg.startswith("_") or p.arg in hide:   # the library's own (canvas.place(_as_is=)): not the recipe's
            continue
        out.append(p.arg if d is None else f"{p.arg}={_default(d)}")
    if a.kwarg:
        out.append("**" + a.kwarg.arg)
    return f"{fn.name}({', '.join(out)})"


def _functions(module: str, names: Optional[Iterable[str]] = None, leave: Iterable[str] = ()) -> List[ast.FunctionDef]:
    """The public functions of a module (its __all__ when it has one, else every def without _),
    re-exports followed (morph = _morph.morph, from audio_morph import grains)."""
    tree = _tree(module)
    if tree is None:
        return []
    wanted = set(names) if names is not None else None
    public = _all(tree)
    leave = set(leave)
    out: List[ast.FunctionDef] = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            name = node.name
            if name.startswith(("_", "set_")) or name in leave:
                continue
            if wanted is not None and name not in wanted:
                continue
            if wanted is None and public is not None and name not in public:
                continue
            out.append(node)
    if public is not None:   # names of __all__ defined elsewhere (from audio_morph import morph ...)
        found = {f.name for f in out}
        for name in public:
            if name in found or name in leave or name.startswith(("_", "set_")) or (wanted is not None and name not in wanted):
                continue
            fn = _followed(tree, name)
            if fn is not None:
                out.append(fn)
    return out


def _followed(tree: ast.Module, name: str, depth: int = 0) -> Optional[ast.FunctionDef]:
    if depth > 3:
        return None
    aliases = {a.asname or a.name: a.name for node in tree.body if isinstance(node, ast.Import) for a in node.names}
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            v = node.value
            if isinstance(v, ast.Attribute) and isinstance(v.value, ast.Name) and v.value.id in aliases:
                other = _tree(aliases[v.value.id])
                return _followed(other, v.attr, depth + 1) if other else None
        if isinstance(node, ast.ImportFrom) and node.module and any((a.asname or a.name) == name for a in node.names):
            real = next(a.name for a in node.names if (a.asname or a.name) == name)
            other = _tree(node.module)
            return _followed(other, real, depth + 1) if other else None
        if isinstance(node, ast.FunctionDef) and node.name == name:
            renamed = ast.FunctionDef(**{**node.__dict__})
            renamed.name = name
            return renamed
    return None


def _methods(module: str, cls: str, leave: Iterable[str] = ()) -> List[ast.FunctionDef]:
    tree = _tree(module)
    node = next((n for n in (tree.body if tree else []) if isinstance(n, ast.ClassDef) and n.name == cls), None)
    leave = set(leave)
    return [f for f in (node.body if node else []) if isinstance(f, ast.FunctionDef)
            and not f.name.startswith("_") and f.name not in leave
            and not any(isinstance(d, ast.Name) and d.id == "property" for d in f.decorator_list)]


def _properties(module: str, cls: str) -> List[str]:
    tree = _tree(module)
    node = next((n for n in (tree.body if tree else []) if isinstance(n, ast.ClassDef) and n.name == cls), None)
    return [f.name for f in (node.body if node else []) if isinstance(f, ast.FunctionDef) and not f.name.startswith("_")
            and any(isinstance(d, ast.Name) and d.id == "property" for d in f.decorator_list)]


def _init(module: str, cls: str) -> Optional[str]:
    tree = _tree(module)
    node = next((n for n in (tree.body if tree else []) if isinstance(n, ast.ClassDef) and n.name == cls), None)
    fn = next((f for f in (node.body if node else []) if isinstance(f, ast.FunctionDef) and f.name == "__init__"), None)
    if fn is None:
        return None
    return signature(fn).replace("__init__", cls, 1)


def _constant(module: str, name: str):
    tree = _tree(module)
    for node in tree.body if tree else []:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            try:
                return ast.literal_eval(node.value)
            except ValueError:
                return None
    return None


def _lines(prefix: str, fns: Iterable[ast.FunctionDef], drop: Sequence[str] = ("self",),
           hide: Optional[Dict[str, Sequence[str]]] = None) -> List[str]:
    return [f"  {prefix}{signature(f, drop, (hide or {}).get(f.name, ()))}" for f in sorted(fns, key=lambda f: f.name)]


def _canvas_space_hidden() -> Dict[str, Sequence[str]]:
    return {"layer": SPACE_ARGS, "place": SPACE_ARGS, "events": MASK_ARGS}


def sheet() -> str:
    """The whole sheet, in the skill's words."""
    out: List[str] = [
        "## The library, exactly",
        "",
        "Made from the library's code: every call a recipe may make and every argument each one takes, by "
        "name, with its default. Write only these names. An argument that is not on a call's line is not "
        "there, however natural it sounds (a field of an event is not an argument of play; a `voice()` "
        "argument is not one of `scatter`'s unless it is on its line). `*` marks where the arguments that "
        "go by name begin.",
        "",
    ]
    compose_leave = set(COMPOSE_GONE) | {"manifest_of", "unit_key", "batch", "taken", "declared_layers",
                                         "selection", "selection_line", "preparation", "apply_preparation",
                                         "plan_role", "placed_notes", "clear_call_cache", "start_run",
                                         "measure", "describe_unit", "short_path"}
    out.append("**audio_compose** (`import audio_compose`):")
    out += _lines("audio_compose.", _functions("audio_compose", leave=compose_leave)
                  + _functions("audio_compose", names=["voice"]))
    out.append(f"  audio_compose.{_init('audio_compose', 'Canvas')}")
    out.append("")
    out.append("**a canvas and its layers** (`cv = audio_compose.Canvas(...)`, `layer = cv.layer(\"name\")`: "
               "the same methods):")
    out += _lines("layer.", _methods("audio_compose", "Canvas", leave=("all_layers", "stems", "manifest", "render", "scene")),
                  hide=_canvas_space_hidden())
    out.append("")
    out.append("**events** (`ev = layer.events(...)`: a list of dicts, `ev[i][\"field\"]`, `ev + other`):")
    out += _lines("ev.", _methods("audio_events", "Events", leave=MASK_METHODS))
    props = _properties("audio_events", "Events")
    if props:
        out.append(f"  ev.{', ev.'.join(props)} (no call)")
    fields = _constant("audio_events", "EVENT_FIELDS") or ()
    qualities = _constant("audio_events", "QUALITIES") or {}
    if fields:
        fields = [f for f in fields if f not in SPACE_FIELDS]
        out.append(f"  an event's fields (`ev.set(\"<field>\", ...)`; not arguments of any call): {', '.join(fields)}; "
                   f"qualities 0..1 that pick the nearest sound: {', '.join(qualities)}")
    picks = _constant("audio_events", "PICKS")
    if picks:
        out.append(f"  voice(pick=): {', '.join(repr(p) for p in picks)}")
    out.append("")
    out.append("**a Sound** (`s = audio_compose.source(x, sr)`, a unit's `.sound(sr)`; each call gives a new Sound):")
    out += _lines("s.", _methods("audio_compose", "Sound"))
    props = _properties("audio_compose", "Sound")
    if props:
        out.append(f"  s.{', s.'.join(props)}, s.samples, s.sr (no call)")
    out.append("  s.<verb>(...) for every ap verb below and s.<name>(...) for every ae, at and ac function below: "
               "the same arguments without x and sr (the Sound is x).")
    out.append("")
    verbs = _functions("audio_plugins", leave=("available", "preferred", "report", "configure"))
    out.append("**ap** (`import audio_plugins as ap`): the effects. A character is a word of the verb's list in the "
               "prompt; an amount a plugin plays is one fixed number (a curve is the library's):")
    out += _lines("ap.", verbs)
    out.append("")
    titles = {"audio_engines": "the engines", "audio_treat": "treatments", "audio_core": "levels, curves, analysis"}
    for module in ("audio_engines", "audio_treat", "audio_core"):
        short = SHORT[module]
        leave = set(REPLACED) if module == "audio_treat" else set()
        out.append(f"**{short}** (`import {module} as {short}`): {titles[module]}:")
        out += _lines(f"{short}.", _functions(module, leave=leave))
        out.append("")
    gone = sorted(set(REPLACED) | set(REPLACED_ON_SOUND))
    out.append(f"Replaced, never called (at.<name> or s.<name>): {', '.join(gone)}.")
    out.append("")
    out.append("**audio_corpus** (`import audio_corpus`):")
    out += _lines("audio_corpus.", _functions("audio_corpus", leave=("own_vectors", "negative", "unit_vectors",
                                                                     "split_layers", "apart", "database_path",
                                                                     "freesound_path", "source_of", "mix", "place")))
    out.append("  a corpus (`corpus = audio_corpus.corpus(path)`):")
    out += _lines("  corpus.", _methods("audio_corpus", "Corpus", leave=CORPUS_INTERNAL))
    out.append("  a unit (what material() and corpus.find give):")
    out += _lines("  unit.", _methods("audio_corpus", "Unit"))
    out.append("")
    out.append("**audio_reference** (`import audio_reference`):")
    out += _lines("audio_reference.", _functions("audio_reference", leave=("write_names", "folder")))
    return "\n".join(out).rstrip() + "\n"


def space_sheet() -> str:
    """The space's calls, for more than 2 channels: the canvas's scene and positions, an event's, and sp."""
    out: List[str] = ["The space's exact calls (on top of the sheet's):"]
    wanted = ("layer", "place", "scene")
    out += _lines("canvas.", [f for f in _methods("audio_compose", "Canvas") if f.name in wanted])
    out.append(f"  an event's fields for where it is: {', '.join(SPACE_FIELDS)}")
    out.append("**sp** (`import audio_space as sp`): az degrees clockwise from the front, el degrees up, "
               "distance m, spread degrees; each may be a curve. These on a sound alone (samples or a Sound):")
    out.append("  sp.Room(kind='room', size_m=None, absorption=None, decay_ms=None, damping=None, early=1.0, "
               "level_db=0.0)   kinds: " + ", ".join(_space_rooms()))
    out += _lines("sp.", _functions("audio_space", leave=("gains", "reach_frames", "ring", "elevations", "heard_from",
                                                          "layout", "decorrelate")))
    return "\n".join(out).rstrip() + "\n"


def mask_sheet() -> str:
    """The masks' calls, for an instance with masks: ac.mask, what a lane (and a field, a choice, a score)
    answers, and canvas.events with its edges."""
    out: List[str] = ["The masks' exact calls (on top of the sheet's):",
                      "  canvas.events(..., edges=None)   edges: a mask (its sharp rises), its edges(), or ms",
                      "  canvas.events(..., times=score)   a score mask: each note an event (its pitch, length_ms, "
                      "gain_db from vel, vel, voice)",
                      "  ac.mask(name)   the user's mask of that name: a lane, field, choice or score"]
    out += _lines("ev.", [f for f in _methods("audio_events", "Events") if f.name in MASK_METHODS])
    out.append('  a role\'s keys: "follow": "<mask>", "along": {"<measure>": [<at mask 0>, <at mask 1>], ...}')
    for cls, var in (("Lane", "lane"), ("Field", "field"), ("Choice", "choice"), ("Score", "score")):
        out += _lines(f"{var}.", _methods("audio_mask", cls, leave=("describe", "head", "outline", "from_dict")))
    return "\n".join(out).rstrip() + "\n"


def expand(text: str) -> str:
    """The text with the marker lines replaced by the sheet and the space's sheet (unchanged when it has none)."""
    for marker, make in ((MARKER, sheet), (SPACE_MARKER, space_sheet), (MASK_MARKER, mask_sheet)):
        if marker not in text:
            continue
        try:
            made = make()
        except Exception as exc:   # never a skill lost for it: the model is told the sheet is missing
            made = f"(The library's exact calls could not be listed: {exc}.)\n"
        text = text.replace(marker, made.rstrip("\n"))
    return text


__all__ = ["MARKER", "SPACE_MARKER", "sheet", "space_sheet", "expand", "signature"]
