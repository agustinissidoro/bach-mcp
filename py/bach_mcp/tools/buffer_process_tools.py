"""
buffer_process_tools.py
----------------
send_buffer_process: the model writes offline audio processing, as Python: a file that defines
process(x, sr, p), for a buffer instance. One runner renders it: the instance's own, in Max
([bachmcp.python] with max_runner.py, audio_processing/runner.py), on the samples Max holds in a
bachmcp.shmbuffer~, into a bachmcp.pshmbuffer~ (<target>.1 .. .N, the options of a run).

Before a file is kept it is checked:
  - here, statically (ast): it parses, opens with a # comment (its description), defines
    process(x, sr, p), imports only from ALLOWED, calls none of FORBIDDEN, uses only names
    audio_core and audio_treat have, reads only parameters it declares, and calls nothing the
    instance's settings exclude;
  - in Max's runner (the listen test), through files only: the draft is written with a request
    (.<name>.listen.json, both in the scratch folder, utilities/scratch.py); the runner looks for
    it, takes it at once (.<name>.listening.json) and writes its answer (.<name>.listened.json).

    There it runs on a two-second test sound, at its declared values and at both ends of every
    slider (a file that reads the sound database: every slider low, then every slider high), then
    on the real source with the instance's settings (its databases, lists, negative prompt, style
    reference), and its result is described next to the source. The target gets nothing yet; a
    failure anywhere refuses the file.
Only a file that passes replaces the previous version. Then:

    <name> load_buffer_process <name>.json                  to Max: the panel's file

and the patch loads and runs it as it always did: the runner keeps the sound the listen test made
and that run puts it into <target>.1 as it is, then renders the other options. Nothing is rendered twice, and what the
model read is what the user hears first.

The instance's settings are its runner's: it publishes them in shared memory
(settings.publish_settings) and they are read here (instance_settings) for the checks, the
freesound tool and, in the hub, for what each prompt says.

Two files for the instance, in the playground's recipes/ folder:

    <name>.py     the code as the model wrote it
    <name>.json   {"description", "params"}: the panel, in the same spec as an algorithm's;
                  "qualities" and "materials" when the model sends them (recipe_spec.py: the panel's
                  axes, the roles material() reads); and, when the recipe has them, "spread" and
                  "prompt" (recompose.py's); "seed", the recipe's own, drawn at each send (with p's
                  seed and variation its chances: another recipe, other sounds). What the model does
                  not send again is kept: "spread" only for the parameters still declared,
                  "qualities" only while the params are the same and they fit them, "materials"
                  only the roles the code still names; "plan_cards", made here from the plans at
                  each send (recipe_spec.plan_cards: the panel's plans tab, each plan's description and chain)

Qualities sent are checked against the params (recipe_spec.qualities_of), roles against what the code
asks (material(p, "<role>") must name a role); the listen test then renders each quality at both
ends and says what the measures do between them. When the code takes material roles, the listen
test also renders it with materials far apart (worker.material_check) and says how much of their
difference the results keep; and it says when option 2 of a run is the same sound as option 1
(worker.options_check). With plans it renders every option instead and sets them side by side
(worker.plans_check, options_table): the run keeps those renders.
"""

from __future__ import annotations

import ast
import difflib
import functools
import json
import os
import re
import secrets
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Protocol, Sequence, Set, Tuple, Union

from mcp.server.fastmcp import FastMCP

from ..utilities import scratch
from ..audio_processing import recipe_spec
from ..audio_processing.analysis import clap_scale
from ..audio_processing.runner import OPTION_SECONDS, TIMEOUT_SECONDS, WORKER, recipe_masks
from ..audio_processing.settings import BufferSettings, read_settings
from ..bridge.max import MaxBridge
from ..bridge.protocol import line, words
from .recipe_dsp import dsp_refusal
from .recipe_plans import chain_refusal, construction_refusal, plan_ways, plans_ways_refusal
from .session import NoTarget, target

BUFFER_PROCESS_TOOLS = ("send_buffer_process",)
BUFFER_PROCESS_TYPES = ("buffer",)

# numpy and math for numbers, the library for sound. No scipy, librosa, sklearn, pedalboard or soundfile (the
# library does what they would), no random (audio_compose.rng(p) is the run's chances)
ALLOWED = ("numpy", "math", "itertools", "functools", "collections", "statistics", "dataclasses", "typing",
           "audio_core", "audio_treat", "audio_engines", "audio_plugins", "audio_corpus", "audio_compose",
           "audio_reference", "audio_space")
IMPORT_INSTEAD = {
    "random": "every chance comes from rng = audio_compose.rng(p): the user gets the same sound back",
    "scipy": "the signal processing is the library's: the calls of a Sound",
    "librosa": "the signal processing is the library's: s.stretch, s.pitch, s.split; measures in the database",
    "sklearn": "the signal processing is the library's: s.layers, s.decompose",
    "pedalboard": "the effects are a Sound's verbs (s.saturate, s.eq, s.space ...); codecs s.crush(codec=)",
    "soundfile": "sounds come from the source, the database (audio_corpus, material) or a reference",
}
FORBIDDEN = ("open", "exec", "eval", "compile", "__import__", "input", "breakpoint", "globals", "locals", "vars")
CHECK_TIMEOUT_SECONDS = 120.0
ACK_SECONDS = 15.0                           # Max's runner takes the request at once, or it is not there
LISTEN_POLL_SECONDS = 0.1                    # how often the answer files are looked for
LISTEN_SECONDS = TIMEOUT_SECONDS + 60.0      # its worker gives up after TIMEOUT_SECONDS, and answers


# ── The hub, when there is one: the prompt being answered ────────────── #

class Runner(Protocol):
    def goal(self, name: str) -> str: ...
    def already_sent(self, name: str) -> bool: ...
    def mark_sent(self, name: str) -> None: ...


_runner: Optional[Runner] = None
# what the plans step passed, per instance: {"plans", "layers", "materials", "qualities"} as sent. The file's
# send may leave any of them out: these are taken (the model need not send them twice, nor can it drift).
_plans_passed: Dict[str, Dict[str, Any]] = {}
# the looks of this prompt, per instance: {"goal", "specs": {role: its spec as last looked}, "count": {role: searches},
# "materials": the last looked}. A role is searched twice at most per prompt (the first search and one refined).
_looks: Dict[str, Dict[str, Any]] = {}
LOOKS_PER_ROLE = 2
# what this prompt's sends said, per instance: {"goal", "plans", "layers", "materials", "params", "qualities",
# "spread"}, the newest of each, refused sends too. A send leaves out what it does not change: a plans step sent
# alone after a refused one keeps that one's layers and materials, a look of two roles changes those two
# (materials merge by role; a role sent as null is dropped), layers sent alone are kept for the file (2026-12-13:
# each of these was lost once in one run, three refusals).
_drafts: Dict[str, Dict[str, Any]] = {}
DRAFT_FIELDS = ("plans", "layers", "materials", "params", "qualities", "spread")
# the last file this prompt sent and was refused, per instance: {"goal", "code", "params"}. A resend may carry only
# the functions it changes: they are put into this file (its other functions, header and params kept).
_last_file: Dict[str, Dict[str, Any]] = {}


# The error each instance's last send was refused with, and its code: the same error again after the code changed
# is most likely not the code's (2026-12-08: one failure of the worker's output level refused 4 rewrites of process).
_last_error: Dict[str, Tuple[str, str]] = {}

REPEATED = ("This is the same error as your last send, although you changed the code: it is most likely not in "
            "your code, and another change will not fix it. Do not send again: tell the user this error, word for "
            "word, and that the recipe could not be rendered.")


def _error_shape(error: str) -> str:
    """An error without its numbers (lines, options, counts, values): the same failure in another file."""
    return re.sub(r"\d+(\.\d+)?", "#", error).strip()


def repeated_error(name: str, error: str, code: str) -> bool:
    """Whether this refusal repeats the last send's after a change of the code; remembers it for the next."""
    shape = _error_shape(error)
    last = _last_error.get(name)
    _last_error[name] = (shape, code)
    return bool(shape) and last is not None and last[0] == shape and last[1] != code


def system_error_answer(heard: Dict[str, Any]) -> str:
    """A failure of bach-mcp's own code around the recipe (the worker's), said as one the model cannot fix."""
    where = f" ({heard['where']})" if heard.get("where") else ""
    return (f"ERROR in bach-mcp itself, not in your recipe: {heard.get('error')}{where}. Nothing was loaded. "
            "Your code is not the cause and no change to it fixes this: do not send the recipe again. Tell the user "
            "this error, word for word, so it can be fixed in bach-mcp.")

# the level refusals of this prompt, per instance: {"goal", "count"}. A recipe whose options are hardly heard is
# refused (level_refusal) at most LEVEL_REFUSALS times per prompt; after that it is loaded with its notes, so a
# model that cannot find the fix never loops on it
_level_refusals: Dict[str, Dict[str, Any]] = {}
LEVEL_REFUSALS = 2
LEVEL_NOTE = "level: "   # worker.LEVEL_NOTE: what every level note of a render starts with


def level_notes(heard: Dict[str, Any]) -> List[str]:
    """The level notes of the listen test's renders on the real sound, option 1's and every other option's
    ("option k: level: ..."), each without its marker. The test sound's own runs are not among them."""
    return [w.replace(LEVEL_NOTE, "", 1) for w in heard.get("warnings") or [] if isinstance(w, str) and LEVEL_NOTE in w]


def level_refusal(name: str, goal: str, notes: List[str]) -> Optional[str]:
    """The refusal of a recipe whose renders are hardly heard (notes: level_notes), counted for this prompt;
    None when there is nothing to refuse, or this prompt was refused LEVEL_REFUSALS times already."""
    if not notes:
        return None
    seen = _level_refusals.get(name)
    if not seen or seen.get("goal") != goal:
        seen = _level_refusals[name] = {"goal": goal, "count": 0}
    if seen["count"] >= LEVEL_REFUSALS:
        return None
    seen["count"] += 1
    left = LEVEL_REFUSALS - seen["count"]
    return ("the result is hardly heard where it should sound: " + "; ".join(notes) + ". Each option takes "
            "other material: make the levels hold for every sound the roles may give. Read where a sound is "
            "loud from the sound itself (s.loud_until(db), s.level_at(ms)); bring the quiet part up to what it "
            "follows, never the loud one down to it; let a ring ring out, or bring the next sound in under it. "
            + (f"{left} more refusal of this kind for this prompt, then it is loaded as it is."
               if left else "The next send is loaded even with these notes."))


# the last render of this prompt refused only for its level, per instance: {"goal", "draft", "finish"}. When the
# rounds of tools run out before the fix is sent, the hub loads it as it is (load_held_render), as a third send
# would have been after LEVEL_REFUSALS: a prompt never ends with nothing loaded when a render exists
_held_renders: Dict[str, Dict[str, Any]] = {}


def _hold_render(name: str, goal: str, draft: str, finish: Any) -> None:
    _drop_held(name)
    _held_renders[name] = {"goal": goal, "draft": draft, "finish": finish}


def _drop_held(name: str) -> None:
    held = _held_renders.pop(name, None)
    if held:
        scratch.drop(held["draft"])


def load_held_render(name: str) -> str:
    """The rounds of tools of the answer to a prompt ran out: its last render refused only for its level is
    saved and loaded as it is. The tool's answer (as an OK send's), "" when there is none for this prompt
    or the prompt already loaded a recipe."""
    held = _held_renders.pop(name, None)
    if not held:
        return ""
    try:
        goal = _runner.goal(name) if _runner is not None else ""
        if held["goal"] != goal or (_runner is not None and getattr(_runner, "already_sent", lambda n: False)(name)):
            return ""
        return held["finish"](spent=True)
    except Exception as exc:  # noqa: BLE001 - nothing more is loaded; the answer says what was done
        print(f"load_held_render: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
        return ""
    finally:
        scratch.drop(held["draft"])


def serve_runner(runner: Optional[Runner]) -> None:
    """The hub's runner (it knows the prompt being answered: goal); None: no hub."""
    global _runner
    _runner = runner
    _last_file.clear()   # another runner: no prompt of its own sent anything yet
    _level_refusals.clear()
    for name in list(_held_renders):
        _drop_held(name)


# ── Checks ───────────────────────────────────────────────────────────── #

def instance_settings(name: str, playground: str = "") -> BufferSettings:
    """The buffer settings of the instance, as its runner in Max last wrote them
    (shared memory: no file); the defaults before it has, or without a playground."""
    return read_settings(playground, name)


def _settings_refusal(tree: ast.AST, settings: BufferSettings) -> Optional[Dict[str, Any]]:
    """What the instance's settings forbid in the file: an excluded audio_treat function, the
    sound database when it is not a source."""
    refused = settings.refused_fx()   # audio_plugins is never refused: with allow_vst 0 the library does its jobs
    alias = {"audio_treat": "audio_treat", "audio_corpus": "audio_corpus"}  # local name -> module
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name in ("audio_treat", "audio_corpus"):
                    alias[a.asname or a.name] = a.name
        elif isinstance(node, ast.ImportFrom) and node.module in ("audio_treat", "audio_corpus"):
            for a in node.names:
                if node.module == "audio_treat" and (a.name in refused or a.name == "*") and refused:
                    return {"line": node.lineno, "error": f"audio_treat.{a.name} is excluded by this instance's fx settings"
                            if a.name != "*" else "from audio_treat import *: name the functions (some are excluded)"}
                if node.module == "audio_corpus" and a.name in ("corpus", "*") and not settings.database:
                    return {"line": node.lineno, "error": "the sound database is not among this instance's soundfile_sources"}
    modules = set(alias)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update((a.asname or a.name).split(".")[0] for a in node.names)
    treat = library_names("audio_treat")
    for node in ast.walk(tree):
        # a Sound's method is the audio_treat function of that name (s.stretch(2) is at.stretch)
        if (refused and isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in refused
                and node.func.attr in treat and not (isinstance(node.func.value, ast.Name) and node.func.value.id in modules)):
            return {"line": node.lineno, "error": f".{node.func.attr}() is audio_treat's {node.func.attr}, excluded by this "
                    f"instance's fx settings (not allowed: {', '.join(sorted(refused))})"}
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in alias:
            module = alias[node.value.id]
            if module == "audio_treat" and node.attr in refused:
                return {"line": node.lineno, "error": f"audio_treat.{node.attr} is excluded by this instance's fx settings "
                        f"(not allowed: {', '.join(sorted(refused))})"}
            if module == "audio_corpus" and node.attr == "corpus" and not settings.database:
                return {"line": node.lineno, "error": "the sound database is not among this instance's soundfile_sources "
                        "(audio_corpus.corpus may not be used)"}
    return None


LIBRARY = os.path.join(os.path.dirname(WORKER), "library")


@functools.lru_cache(maxsize=None)
def library_names(module: str) -> frozenset:
    """The public names of a library module (audio_core, audio_treat; for "Sound": the methods of
    audio_compose's Sound), read from its source: nothing is imported."""
    path = os.path.join(LIBRARY, ("audio_compose" if module == "Sound" else module) + ".py")
    try:
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
    except (OSError, SyntaxError):
        return frozenset()
    if module == "Sound":
        cls = next((n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Sound"), None)
        return frozenset(n.name for n in (cls.body if cls else []) if isinstance(n, ast.FunctionDef)
                         and not n.name.startswith("_"))
    names = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, (ast.Tuple, ast.List)):   # N_FFT, HOP = 2048, 512
                    names.update(e.id for e in t.elts if isinstance(e, ast.Name))
                if isinstance(t, ast.Name):
                    names.add(t.id)
                    if t.id == "__all__" and isinstance(node.value, (ast.List, ast.Tuple)):
                        names.update(e.value for e in node.value.elts if isinstance(e, ast.Constant))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.add(node.target.id)
    return frozenset(n for n in names if not n.startswith("_"))


SHORT = {"audio_core": "ac", "audio_treat": "at", "audio_engines": "ae", "audio_plugins": "ap", "audio_space": "sp"}

# what a recipe may no longer call of audio_treat: what does it instead, and why
REPLACED = {
    "granulate": "ae.grains (a granular cloud: several heads, bell windows)",
    "freeze": "ae.grains(..., scan=0, start_ms=...) for a frozen cloud, or ae.hold(..., scan=0) for the sound held still",
    "loop": "ae.texture (a steady sound extended without a seam)",
    "resonate": "ae.resonator (modes of real objects, or like=<a sound>)",
    "morph": "ae.morph (a becoming b: colour moves, partials dissolve; method=\"frames\": rebuilt from real frames)",
    "cross": "ae.cross (true envelope) or ae.vocoder",
    "stutter": "ae.stutter (repeats with roll, pitch steps, decay)",
    # the effects: one road each, the ap verbs (the user's plugins when allowed, the library otherwise; a
    # moving amount, a curve, always the library's)
    "reverb": "s.space(\"<character>\", size=, wet=); a recorded space s.space(\"room\", ir=<a sound>); "
              "wet may be a curve",
    "room": "s.space(\"<character>\", size=, wet=); a recorded space s.space(\"room\", ir=<a sound>); "
            "wet may be a curve",
    "compress": "s.compress(\"<character>\", amount=) in the chain, ae.finish(glue=) at its end: both set the "
                "threshold from the sound itself",
    "distort": "s.saturate(\"<character>\", amount=) (warm tape crunch broken fold rectify); amount may be a curve",
    "crush": "s.crush(bits=, rate_hz=); each may be a curve",
    "delay": "s.echo(\"<character>\", ms=, feedback=, wet=); each may be a curve",
    "tremolo": "s.modulate(\"tremolo\", rate_hz=, depth=); each may be a curve",
    "ring": "s.modulate(\"ring\", rate_hz=<the carrier>, wet=); each may be a curve",
    "filter": "s.eq([{\"shape\": \"Band Pass\", \"frequency\": <hz or a curve>, \"q\": 6}]): every filter, "
              "sweep and resonance; shapes Bell, Low Shelf, Low Cut, High Shelf, High Cut, Notch, Band Pass",
    "fx": "s.crush(codec=\"mp3\" or \"gsm\") for a codec; every other effect is a verb of s (s.saturate, s.eq ...)",
}
# ... also as a Sound's method (s.granulate(...)): the ones no engine or effect takes over under that name
REPLACED_ON_SOUND = ("granulate", "freeze", "loop", "resonate", "reverb", "room", "distort", "delay", "tremolo", "ring",
                     "filter", "fx")   # s.compress and s.crush are ap's verbs now
# ae.finish is the end of a chain only: what it no longer does, and what does it
FINISH_GONE = {"drive": "s.saturate(...) before it", "drive_kind": "s.saturate(...) before it",
               "space": "s.space(...) before it", "decay_ms": "s.space(...) before it", "ir": "s.space(ir=) before it",
               "width": "s.widen(...) before it", "rng": "nothing: finish takes no chances"}
# audio_compose names a recipe no longer calls
COMPOSE_GONE = {"process": "the effects (s.saturate, s.compress, s.eq, s.space, s.echo, s.modulate, s.crush; "
                           "ap.saturate(x, sr, ...) on samples): one road for every effect, the user's plugins included",
                "process_tools": "the effects (s.saturate, s.eq, s.space ...)"}


def _not_in_library(module: str, name: str) -> str:
    """Why module.name is not there, and where it is."""
    for other in ("audio_engines", "audio_treat", "audio_core"):
        if other != module and name in library_names(other):
            return f"{module} has no {name}: it is {other}'s ({SHORT[other]}.{name})"
    if name in library_names("Sound"):
        return (f"{module} has no {name}: it is a method of a Sound (s.{name}(...); audio_compose.source(x, sr) "
                "makes one of samples)")
    every = set().union(*(library_names(m) for m in SHORT)) - set(REPLACED)
    near = [f"ae.{n}" for n in difflib.get_close_matches(name, sorted(library_names("audio_engines")), n=1, cutoff=0.5)] \
        or difflib.get_close_matches(name, sorted(every), n=2)
    return f"{module} has no {name}" + (f" (did you mean {' or '.join(near)}?)" if near else "")


def _replaced_calls(tree: ast.AST) -> List[Dict[str, Any]]:
    """A call of an old treatment an engine or an effect replaced: at.granulate(...), s.granulate(...),
    from audio_treat import granulate; an effect of audio_treat the ap verbs do (at.distort, s.filter ...);
    ae.finish with a step it no longer has; audio_compose.process. (s.morph / s.cross / s.stutter on a
    Sound are the engines.)"""
    out: List[Dict[str, Any]] = []
    treat_alias = {"audio_treat"}
    compose_alias = {"audio_compose"}
    modules = set()   # every imported name: a module's function is not a Sound's method
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            treat_alias |= {a.asname or a.name for a in node.names if a.name == "audio_treat"}
            compose_alias |= {a.asname or a.name for a in node.names if a.name == "audio_compose"}
            modules |= {(a.asname or a.name).split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module == "audio_treat":
            for a in node.names:
                if a.name in REPLACED:
                    out.append({"line": node.lineno, "error": f"audio_treat.{a.name} is replaced: use {REPLACED[a.name]}"})
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "audio_compose":
            for a in node.names:
                if a.name in COMPOSE_GONE:
                    out.append({"line": node.lineno, "error": f"audio_compose.{a.name} is not for recipes: use {COMPOSE_GONE[a.name]}"})
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        name = fn.attr if isinstance(fn, ast.Attribute) else fn.id if isinstance(fn, ast.Name) else ""
        if name == "finish":
            gone = [k.arg for k in node.keywords if k.arg in FINISH_GONE]
            if gone:
                out.append({"line": node.lineno, "error": f"ae.finish has no {gone[0]}= (it only cleans, tones and glues; the "
                        f"loudness and the limiter come after your code): {FINISH_GONE[gone[0]]}"})
        if (name in COMPOSE_GONE and isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name)
                and fn.value.id in compose_alias):
            out.append({"line": node.lineno, "error": f"audio_compose.{name} is not for recipes: use {COMPOSE_GONE[name]}"})
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in REPLACED:
            owner = node.func.value
            if isinstance(owner, ast.Name) and owner.id in treat_alias:
                out.append({"line": node.lineno, "error": f"at.{node.func.attr} is replaced: use {REPLACED[node.func.attr]}"})
            if node.func.attr in REPLACED_ON_SOUND and not (isinstance(owner, ast.Name) and owner.id in modules):
                out.append({"line": node.lineno, "error": f".{node.func.attr}() is replaced: use {REPLACED[node.func.attr]}"})
    return out


def _replaced_call(tree: ast.AST) -> Optional[Dict[str, Any]]:
    """The first of _replaced_calls, or None."""
    found = _replaced_calls(tree)
    return found[0] if found else None


def _unknown_library_call(tree: ast.AST) -> Optional[Dict[str, Any]]:
    """The first of _unknown_library_calls, or None."""
    found = _unknown_library_calls(tree)
    return found[0] if found else None


def _unknown_library_calls(tree: ast.AST) -> List[Dict[str, Any]]:
    """Every name of audio_core or audio_treat the file uses that the module does not have (once a name)."""
    out: List[Dict[str, Any]] = []
    said: Set[str] = set()
    alias: Dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name in SHORT:
                    alias[a.asname or a.name] = a.name
        elif isinstance(node, ast.ImportFrom) and node.module in SHORT:
            for a in node.names:
                if a.name != "*" and library_names(node.module) and a.name not in library_names(node.module):
                    out.append({"line": node.lineno, "error": _not_in_library(node.module, a.name)})
    for node in ast.walk(tree):
        if (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in alias
                and isinstance(node.ctx, ast.Load)):
            module = alias[node.value.id]
            if library_names(module) and node.attr not in library_names(module) and (module, node.attr) not in said:
                said.add((module, node.attr))
                out.append({"line": node.lineno, "error": _not_in_library(module, node.attr)})
    return out


@functools.lru_cache(maxsize=None)
def _module_tree(module: str) -> Optional[ast.Module]:
    try:
        with open(os.path.join(LIBRARY, module + ".py"), encoding="utf-8") as f:
            return ast.parse(f.read())
    except (OSError, SyntaxError):
        return None


@functools.lru_cache(maxsize=None)
def library_signature(module: str, name: str, depth: int = 0) -> Optional[tuple]:
    """(the parameter names, whether it takes **kwargs) of module.name, read from the library's source
    (nothing imported), followed through re-exports (morph = _morph.morph, from audio_morph import ...);
    "Sound": a method of audio_compose's Sound. None when it is not a plain function found so."""
    tree = _module_tree("audio_compose" if module in COMPOSE_CLASSES else module)
    if tree is None or depth > 3:
        return None
    body = tree.body
    if module in COMPOSE_CLASSES:
        cls = next((n for n in body if isinstance(n, ast.ClassDef) and n.name == module), None)
        body = cls.body if cls else []
    aliases = {}
    for node in body:
        if isinstance(node, ast.Import):
            aliases.update({a.asname or a.name: a.name for a in node.names})
    for node in body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            a = node.args
            names = [p.arg for p in a.posonlyargs + a.args + a.kwonlyargs]
            return tuple(names), a.kwarg is not None
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            v = node.value
            if isinstance(v, ast.Attribute) and isinstance(v.value, ast.Name) and v.value.id in aliases:
                return library_signature(aliases[v.value.id], v.attr, depth + 1)
            return None
        if isinstance(node, ast.ImportFrom) and node.module and any((a.asname or a.name) == name for a in node.names):
            real = next(a.name for a in node.names if (a.asname or a.name) == name)
            return library_signature(node.module, real, depth + 1)
    return None


COMPOSE_CLASSES = ("Sound", "Canvas")   # audio_compose's classes whose methods library_signature reads


def _canvases(tree: ast.AST) -> Set[str]:
    """Variables bound to a canvas or one of its layers (cv = audio_compose.Canvas(...), rain = cv.layer("rain"))."""
    out: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and _makes_canvas(node.value):
            out.update(t.id for t in node.targets if isinstance(t, ast.Name))
    return out


def _makes_canvas(value: ast.AST) -> bool:
    if not isinstance(value, ast.Call):
        return False
    f = value.func
    return (isinstance(f, ast.Name) and f.id == "Canvas") or (isinstance(f, ast.Attribute) and f.attr in ("Canvas", "layer"))


def _compose_methods() -> Set[str]:
    """Method names of audio_compose's other classes (Canvas, a layer, events ...): a call by one of these
    names on a variable may be theirs, not a Sound's, and is not checked."""
    tree = _module_tree("audio_compose")
    return {f.name for c in (tree.body if tree else []) if isinstance(c, ast.ClassDef) and c.name != "Sound"
            for f in c.body if isinstance(f, ast.FunctionDef)}


def _unknown_keyword(tree: ast.AST) -> Optional[Dict[str, Any]]:
    """The first of _unknown_keywords, or None."""
    found = _unknown_keywords(tree)
    return found[0] if found else None


def _unknown_keywords(tree: ast.AST) -> List[Dict[str, Any]]:
    """Every keyword a library call does not take (s.cross(b, mode="partials"), ae.grains(..., size=)): said
    here, before any sound, with the arguments it does take. A Sound's call is resolved as the Sound
    resolves it (its own methods, the effects (not checked: the user's plugins), the engines,
    audio_treat, audio_core); a name that numpy arrays or audio_compose's other classes also have is
    left alone on a variable."""
    import numpy as np
    out: List[Dict[str, Any]] = []
    alias: Dict[str, str] = {}
    imported: Set[str] = set()   # numpy, math ... and anything else bound by an import: not the library's
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for a in node.names:
                imported.add((a.asname or a.name).split(".")[0])
                if isinstance(node, ast.Import) and (a.name in SHORT or a.name == "audio_compose"):
                    alias[a.asname or a.name] = a.name
    others = _compose_methods() | set(dir(np.ndarray))
    canvases = _canvases(tree)
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.keywords):
            continue
        name, owner = node.func.attr, node.func.value
        if isinstance(owner, ast.Name) and owner.id in imported and owner.id not in alias:
            continue
        if isinstance(owner, ast.Name) and owner.id in alias:
            module = alias[owner.id]
            if module == "audio_plugins":
                continue
            found, said = library_signature(module, name), f"{SHORT.get(module, module)}.{name}"
        elif _makes_canvas(owner) or (isinstance(owner, ast.Name) and owner.id in canvases):
            found = library_signature("Canvas", name)   # a canvas's or a layer's own method
            if found is None:
                continue
            found, said = (found[0][1:], found[1]), f"canvas.{name}"
        else:
            if name in others or name in REPLACED_ON_SOUND or name.startswith("_"):
                continue
            from_sound = library_signature("Sound", name)
            if from_sound is not None:
                found = (from_sound[0][1:], from_sound[1])   # self
            elif name in AP_VERBS_OF_SOUND:
                continue
            else:
                found = next((library_signature(m, name) for m in ("audio_engines", "audio_treat", "audio_core")
                              if name in library_names(m)), None)
                if found is not None:   # the Sound itself is its first argument, its rate is sr
                    found = (found[0][1:], found[1])
            said = f"s.{name}"
        if found is None or found[1]:
            continue
        taken = [p for p in found[0] if p not in ("x", "sr", "self")]
        wrong = [k.arg for k in node.keywords if k.arg is not None and k.arg not in found[0]]
        if wrong:
            near = difflib.get_close_matches(wrong[0], taken, n=1, cutoff=0.6)
            field = [w for w in wrong if w in _event_fields()] if said in ("canvas.play", "canvas.place") else []
            out.append({"line": node.lineno, "error": f"{said}() takes no argument {', '.join(wrong)}"
                        + (f" (did you mean {near[0]}?)" if near else "")
                        + (f" ({', '.join(field)}: a field of each event, ev.set(\"{field[0]}\", ...))"
                           if field and said == "canvas.play" else "")
                        + f"; its arguments: {', '.join(taken) or 'none'}"})
    return out


IMPORT_OF = {"audio_compose": "import audio_compose", "audio_corpus": "import audio_corpus",
             "audio_reference": "import audio_reference", "np": "import numpy as np", "numpy": "import numpy as np",
             "math": "import math", **{short: f"import {module} as {short}" for module, short in SHORT.items()},
             **{module: f"import {module}" for module in SHORT}}


def _undefined_names(tree: ast.AST) -> List[Dict[str, Any]]:
    """Every name the file reads that nothing in it binds and Python does not have (a module used and
    never imported: NameError at the first run). Scopes are not followed: a name bound anywhere counts
    as bound everywhere, so what is said here is always an error."""
    import builtins
    bound: Set[str] = set(dir(builtins))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            bound |= {(a.asname or a.name).split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            bound |= {a.asname or a.name for a in node.names}
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(node.name)
        elif isinstance(node, ast.arguments):
            bound |= {a.arg for a in node.posonlyargs + node.args + node.kwonlyargs}
            bound |= {a.arg for a in (node.vararg, node.kwarg) if a is not None}
        elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            bound.add(node.id)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            bound.add(node.name)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            bound |= set(node.names)
        elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            bound.add(node.name)
        elif isinstance(node, ast.MatchMapping) and node.rest:
            bound.add(node.rest)
    out: List[Dict[str, Any]] = []
    said: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id not in bound and node.id not in said:
            said.add(node.id)
            if node.id in IMPORT_OF:
                fix = f": add {IMPORT_OF[node.id]} at the top of the file"
            else:
                near = difflib.get_close_matches(node.id, sorted(bound - set(dir(builtins))), n=1, cutoff=0.7)
                fix = f" (did you mean {near[0]}?)" if near else ""
            out.append({"line": node.lineno, "error": f"name {node.id!r} is not defined{fix}"})
    return sorted(out, key=lambda e: e["line"])


@functools.lru_cache(maxsize=None)
def _class_members(module: str, cls: str) -> tuple:
    """(methods {name: (parameter names, takes **kwargs)}, other members: properties and the attributes
    its methods set on self), read from the source."""
    tree = _module_tree(module)
    node = next((n for n in (tree.body if tree else []) if isinstance(n, ast.ClassDef) and n.name == cls), None)
    methods: Dict[str, tuple] = {}
    others: Set[str] = set()
    for f in node.body if node else []:
        if isinstance(f, ast.FunctionDef):
            if any(isinstance(d, ast.Name) and d.id in ("property", "staticmethod") for d in f.decorator_list) \
                    and not any(isinstance(d, ast.Name) and d.id == "staticmethod" for d in f.decorator_list):
                others.add(f.name)
            else:
                a = f.args
                methods[f.name] = (tuple(p.arg for p in a.posonlyargs + a.args + a.kwonlyargs if p.arg != "self"),
                                   a.kwarg is not None)
            for n in ast.walk(f):
                if (isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "self"
                        and isinstance(n.ctx, ast.Store)):
                    others.add(n.attr)
        elif isinstance(f, ast.Assign):
            others |= {t.id for t in f.targets if isinstance(t, ast.Name)}
    return methods, frozenset(others)


def _events_vars(tree: ast.AST, canvases: Set[str]) -> Set[str]:
    """Variables that are only ever an event list: ev = layer.events(...), ev = ev.thin(...) ..."""
    events_methods = set(_class_members("audio_events", "Events")[0])
    makers: Dict[str, List[bool]] = {}
    assigns = [n for n in ast.walk(tree) if isinstance(n, ast.Assign)]
    # from every name assigned, the ones some assignment does not make an event list are taken out
    # until none is (ev = ev.thin(...) keeps ev one)
    found: Set[str] = {t.id for node in assigns for t in node.targets if isinstance(t, ast.Name)}
    while True:
        before = set(found)
        makers.clear()
        for node in assigns:
            v = node.value
            is_events = (isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and (
                (v.func.attr == "events" and (_makes_canvas(v.func.value) or (isinstance(v.func.value, ast.Name)
                                                                              and v.func.value.id in canvases)))
                or (v.func.attr in events_methods and isinstance(v.func.value, ast.Name) and v.func.value.id in found)))
            for t in node.targets:
                if isinstance(t, ast.Name):
                    makers.setdefault(t.id, []).append(is_events)
        found = {name for name, said in makers.items() if all(said)}
        if found == before:
            break
    # bound otherwise too (a for, a with, an argument): not known for sure
    for node in ast.walk(tree):
        if isinstance(node, ast.arg):
            found.discard(node.arg)
        targets = ([node.target] if isinstance(node, (ast.For, ast.comprehension, ast.AugAssign, ast.AnnAssign,
                                                      ast.NamedExpr))
                   else [i.optional_vars for i in node.items if i.optional_vars is not None]
                   if isinstance(node, ast.With)
                   else [t for t in node.targets if isinstance(t, (ast.Tuple, ast.List, ast.Starred))]
                   if isinstance(node, ast.Assign) else [])
        for target in targets:
            for n in ast.walk(target):
                if isinstance(n, ast.Name):
                    found.discard(n.id)
    return found


def _unknown_members(tree: ast.AST) -> List[Dict[str, Any]]:
    """Every method or keyword a canvas, a layer or an event list does not have: cv.place_at(...),
    layer.play(..., gain_db=) is _unknown_keywords'; ev.set(..., when_ms=), ev.shuffle()."""
    canvases = _canvases(tree)
    events = _events_vars(tree, canvases)
    canvas_methods, canvas_others = _class_members("audio_compose", "Canvas")
    event_methods, event_others = _class_members("audio_events", "Events")
    list_members = set(dir(list))
    out: List[Dict[str, Any]] = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Load)):
            continue
        owner, name = node.value, node.attr
        if name.startswith("_"):
            continue
        if _makes_canvas(owner) or (isinstance(owner, ast.Name) and owner.id in canvases):
            if name not in canvas_methods and name not in canvas_others:
                near = difflib.get_close_matches(name, sorted(canvas_methods), n=1, cutoff=0.6)
                out.append({"line": node.lineno, "error": f"a canvas (or layer) has no {name}"
                            + (f" (did you mean {near[0]}?)" if near else "")
                            + f"; its methods: {', '.join(sorted(m for m in canvas_methods if not m.startswith('_')))}"})
        elif isinstance(owner, ast.Name) and owner.id in events:
            if name not in event_methods and name not in event_others and name not in list_members:
                near = difflib.get_close_matches(name, sorted(event_methods), n=1, cutoff=0.6)
                out.append({"line": node.lineno, "error": f"an event list has no {name}"
                            + (f" (did you mean {near[0]}?)" if near else "")
                            + f"; its methods: {', '.join(sorted(m for m in event_methods if not m.startswith('_')))} "
                            "(and a list's); a field is set with ev.set(\"<field>\", value)"})
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.keywords
                and isinstance(node.func.value, ast.Name) and node.func.value.id in events):
            continue
        found = event_methods.get(node.func.attr)
        if found is None or found[1]:
            continue
        wrong = [k.arg for k in node.keywords if k.arg is not None and k.arg not in found[0]]
        if wrong:
            near = difflib.get_close_matches(wrong[0], list(found[0]), n=1, cutoff=0.6)
            out.append({"line": node.lineno, "error": f"ev.{node.func.attr}() takes no argument {', '.join(wrong)}"
                        + (f" (did you mean {near[0]}?)" if near else "") + f"; its arguments: {', '.join(found[0])}"})
    return out


@functools.lru_cache(maxsize=None)
def _event_fields() -> frozenset:
    """audio_events.EVENT_FIELDS and its QUALITIES: what an event may carry, read from the source."""
    tree = _module_tree("audio_events")
    out: Set[str] = set()
    for node in tree.body if tree else []:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in ("EVENT_FIELDS", "QUALITIES")
                                                for t in node.targets):
            try:
                out |= set(ast.literal_eval(node.value))
            except ValueError:
                pass
    return frozenset(out)


AP_VERBS_OF_SOUND = ("saturate", "compress", "eq", "space", "echo", "modulate", "crush", "use")   # audio_compose.AP_VERBS


def _roles_asked(tree: ast.AST) -> List[tuple]:
    """[(role, line)]: every material(<p>, "<role>") the file calls (audio_compose.material)."""
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        name = fn.attr if isinstance(fn, ast.Attribute) else fn.id if isinstance(fn, ast.Name) else ""
        if name != "material":
            continue
        given = node.args[1] if len(node.args) >= 2 else next((k.value for k in node.keywords if k.arg == "name"), None)
        if isinstance(given, ast.Constant) and isinstance(given.value, str):
            out.append((given.value, node.lineno))
    return out


def negative_calls(code: str, settings: Optional[BufferSettings]) -> List[str]:
    """Notes for the calls that make what the negative prompt names (negative_prompt "delay": Delay(...)
    of pedalboard, at.stutter ...; settings.negative_calls): not refused, said, so the model can think again."""
    from ..audio_processing.settings import negative_calls as calls_of
    if settings is None or not settings.negative:
        return []
    named = calls_of(settings.negative_terms())
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    found: Dict[str, int] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else fn.id if isinstance(fn, ast.Name) else ""
            if name.lower() in named and name not in found:
                found[name] = node.lineno
    return [f"the code calls {name} (line {line}), which the user's negative prompt ({settings.negative}) asks not "
            "to make: take it out unless the user asked for it in this prompt" for name, line in found.items()]


def negative_said(settings: Optional[BufferSettings]) -> str:
    """The user's negative prompt said to the model in every answer (a model that reaches the tool
    without the hub's prompt learns it here): what not to make, in the material and in the processing."""
    from ..audio_processing.settings import negative_calls as calls_of, treatments
    if settings is None or not settings.negative:
        return ""
    terms = settings.negative_terms()
    named = sorted(set(treatments()) & calls_of(terms))
    return ("The user does NOT want: " + "; ".join(terms) + ". Keep it out of the material (the searches already rank "
            "away from it; never write \"no ...\" in a text) and out of the processing: no treatment, plugin, layer or "
            "spread choice that makes it" + (f" (audio_treat {', '.join(named)} would)" if named else "")
            + ". audio_compose.toward already leaves those ways out and holds back tries that come closer to it.")


MEASURE_CALLS = {   # audio_compose's calls by measure: (argument, its place) holding measure names
    "order_by": (("by", 1),), "scale_by": (("by", 1),), "pick_by": (("rank", 2), ("where", 3)),
}
UNIT_MAKERS = {"material", "find", "find_all", "route", "children", "order_by", "pick_by", "candidates", "unit"}
MEASURE_SPECIAL = {"match"}


def _measure_keys(node: ast.AST) -> List[str]:
    """The measure names a by/rank/where argument names: "pitch", "-pitch", {"pitched": 1, ...}."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value.lstrip("-+")]
    if isinstance(node, ast.Dict):
        return [k.value for k in node.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
    return []


def _unit_vars(tree: ast.AST) -> Set[str]:
    """Names that only ever hold units: assigned from material(), find(), route() ... (or an item of one),
    and the loop variables over them."""
    said: Dict[str, List[bool]] = {}

    def makes_units(v: ast.AST, known: Set[str]) -> bool:
        if isinstance(v, ast.Call):
            f = v.func
            return (isinstance(f, ast.Attribute) and f.attr in UNIT_MAKERS) or (isinstance(f, ast.Name) and f.id in UNIT_MAKERS)
        if isinstance(v, ast.Subscript):
            return isinstance(v.value, ast.Name) and v.value.id in known and not (
                isinstance(v.slice, ast.Constant) and isinstance(v.slice.value, str))
        return isinstance(v, ast.Name) and v.id in known

    found: Set[str] = set()
    for _ in range(10):   # a name found lets its loop variables be found: a few rounds settle it
        said.clear()
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        said.setdefault(t.id, []).append(makes_units(node.value, found))
            elif isinstance(node, (ast.For, ast.comprehension)) and isinstance(node.target, ast.Name):
                said.setdefault(node.target.id, []).append(makes_units(node.iter, found))
            elif isinstance(node, (ast.AugAssign, ast.AnnAssign, ast.NamedExpr)) and isinstance(node.target, ast.Name):
                said.setdefault(node.target.id, []).append(False)
            elif isinstance(node, ast.arg):
                said.setdefault(node.arg, []).append(False)
        now = {name for name, all_said in said.items() if all(all_said)}
        if now == found:
            break
        found = now
    return found


def _unknown_measures(tree: ast.AST, columns: Set[str], roles: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Every measure name no database of the instance has: in a role's where/rank, in order_by/scale_by/
    pick_by, in unit["..."] / unit.get("..."). Nothing checked without columns (no database read)."""
    if not columns:
        return []
    out: List[Dict[str, Any]] = []

    def wrong(name: str, line: Optional[int], where: str) -> None:
        if name in columns or name in MEASURE_SPECIAL or ("*class_" in columns and name.startswith("class_")):
            return
        if name in ("near", "weight") and where.endswith('"rank"'):   # 2026-12-13: {"near": 7300} written bare, 12 times in one send
            out.append({"line": line, "error": f'{where}: "{name}" goes under the measure it is about: '
                        '{"pitch": {"near": 7300, "weight": 1}} (closest to 7300 mc first)'})
            return
        near = difflib.get_close_matches(name, sorted(columns), n=2, cutoff=0.6)
        out.append({"line": line, "error": f"{where}: no database of this instance has the measure {name!r}"
                    + (f" (did you mean {' or '.join(near)}?)" if near else "")
                    + "; the measures: the Measures line of the settings"})

    made: Set[str] = set()   # the measures the roles' "classes" make: theirs, and the code's on any unit
    for spec in (roles or {}).values():
        if isinstance(spec, dict) and isinstance(spec.get("classes"), dict):
            from ..audio_processing.recipe_spec import audio_classes
            made |= set(audio_classes().keys(spec["classes"]))
            if spec["classes"].get("use"):   # a saved set's classes: read at the run (its playground's)
                made.add("*class_")
    columns = set(columns) | made
    for role, spec in (roles or {}).items():
        if not isinstance(spec, dict):
            continue
        for part in ("where", "rank", "along"):
            if isinstance(spec.get(part), dict):
                for k in spec[part]:
                    wrong(str(k), None, f'material {role} "{part}"'
                          + (' (a class measure: give the role "classes" that makes it)'
                             if re.match(r"^(class|class_\w+|formant_f[12])$", str(k)) else ""))
    units = _unit_vars(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""
            for arg, place in MEASURE_CALLS.get(name, ()):
                given = next((k.value for k in node.keywords if k.arg == arg), None)
                if given is None and len(node.args) > place:
                    given = node.args[place]
                for k in _measure_keys(given) if given is not None else []:
                    wrong(k, node.lineno, f"{name}({arg}=)")
            if (isinstance(f, ast.Attribute) and f.attr == "get" and isinstance(f.value, ast.Name)
                    and f.value.id in units and node.args and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                wrong(node.args[0].value, node.lineno, f'{f.value.id}.get("{node.args[0].value}")')
        elif (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id in units
              and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str)):
            wrong(node.slice.value, node.lineno, f'{node.value.id}["{node.slice.value}"]')
    return out


def _offered_extensions() -> Set[str]:
    """The names of the user's extensions a recipe may call (s.<name>()), as the last scan found them."""
    try:
        from ..audio_processing import extensions
        made = extensions.latest()
        return {str(e["name"]) for e in made.offered()} if made else set()
    except Exception:  # noqa: BLE001 - no scan: nothing to hold the plans to
        return set()


def extension_in_every_plan(tree: ast.AST, entries: List[ast.FunctionDef], names: Set[str]) -> Optional[Dict[str, Any]]:
    """A user's extension the recipe calls (s.<name>()) is called by every plan: the user asked for it, so no
    option is made without it (his rule 2026-12-14: extensions1 used the vowelizer in its second plan only).
    A plan calls it in its own function or in any function it reaches (called, or handed to a call). None when
    every plan does; else {"error", "line"}."""
    if not names:
        return None
    functions = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}

    def reached(fn: ast.FunctionDef) -> Set[str]:
        seen, todo = {fn.name}, [fn]
        while todo:
            for node in ast.walk(todo.pop()):
                if isinstance(node, ast.Name) and node.id in functions and node.id not in seen \
                        and not node.id.startswith("plan_"):
                    seen.add(node.id)
                    todo.append(functions[node.id])
        return seen

    def calls(fn: ast.FunctionDef) -> Set[str]:
        out = set()
        for name in reached(fn):
            for node in ast.walk(functions[name]):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in names:
                    out.add(node.func.attr)
        return out

    used = {e.name: calls(e) for e in entries}
    every = set().union(*used.values())
    short = [(e, sorted(every - used[e.name])) for e in entries if every - used[e.name]]
    if not short:
        return None
    entry, gone = short[0]
    plans = "; ".join(f"{e.name} does not call {', '.join('s.' + g + '()' for g in miss)}" for e, miss in short)
    return {"line": entry.lineno,
            "error": (f"the user's extension{'s' if len(every) > 1 else ''} {', '.join(sorted(every))} must be used in "
                      f"EVERY plan, not only in some: {plans}. Each plan reaches it its own way (its own call, its "
                      "own settings, its own place in the chain); plans differ by what they compose, never by "
                      "leaving the extension out")}


def static_check(code: str, declared: Set[str], settings: Optional[BufferSettings] = None,
                 roles: Optional[Set[str]] = None, roles_of: Optional[Set[str]] = None,
                 columns: Optional[Set[str]] = None, role_specs: Optional[Dict[str, Any]] = None,
                 fixed_length: bool = False) -> Dict[str, Any]:
    """{"ok": True, "description": ...} or {"ok": False, "error": ..., "line": ...}.
    settings: the instance's (settings.py); p["variation"] may always be read, p["length_ms"] too when
    fixed_length (the run gives it: the length_ms setting, or the instance's masks). roles: the material
    roles of its .json (None: not checked); each material(p, "<role>") must name one. columns: the
    descriptors of the instance's databases (settings.measure_columns): every measure the roles
    (role_specs) and the code name must be one (none: not checked)."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return {"ok": False, "error": f"SyntaxError: {exc.msg}", "line": exc.lineno}
    first = code.lstrip().splitlines()[0] if code.strip() else ""
    if not first.startswith("#") or not first.lstrip("#").strip():
        return {"ok": False, "error": "the file opens with a # comment: what it does, in one line of plain words", "line": 1}
    description = first.lstrip("#").strip()

    fn = next((node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "process"), None)
    entries = [fn] if fn is not None else [node for node in tree.body if isinstance(node, ast.FunctionDef)
                                            and node.name.startswith("plan_")]
    if not entries:
        return {"ok": False, "error": "the file defines no top-level function process(x, sr, p), and no "
                                      "plan_<name>(x, sr, p) for its plans"}
    for entry in entries:
        args = entry.args.posonlyargs + entry.args.args
        if len(args) < 3:
            return {"ok": False, "error": f"{entry.name} takes three arguments: (x, sr, p)", "line": entry.lineno}
    if len(entries) > 1 and (settings is None or settings.extensions):
        missing = extension_in_every_plan(tree, entries, _offered_extensions())
        if missing:
            return {"ok": False, "line": missing["line"], "error": missing["error"]}

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if isinstance(node, ast.ImportFrom) and node.level:
                return {"ok": False, "error": "no relative imports", "line": node.lineno}
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for name in names:
                if name.split(".")[0] not in ALLOWED:
                    why = IMPORT_INSTEAD.get(name.split(".")[0], "")
                    return {"ok": False, "line": node.lineno,
                            "error": f"import {name}: only {', '.join(ALLOWED)} may be imported" + (f" ({why})" if why else "")}
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN:
            return {"ok": False, "error": f"{node.id} is not allowed in a process file", "line": node.lineno}
        elif isinstance(node, ast.ExceptHandler) and all(
                isinstance(b, ast.Pass) or (isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant)) for b in node.body):
            return {"ok": False, "line": node.lineno, "error": "an except that only passes hides the failure: the run "
                    "then makes a sound without that step and never says why. Let it raise (the error comes "
                    "back with its line), or do something in its place (another treatment, another material)"}
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__") and node.attr not in ("__name__", "__doc__"):
            return {"ok": False, "error": f"{node.attr} is not allowed in a process file", "line": node.lineno}
    # every wrong name at once: one answer, one resend (the model fixes them together)
    found: List[Dict[str, Any]] = (_undefined_names(tree) + _unknown_library_calls(tree) + _replaced_calls(tree)
                                   + _unknown_keywords(tree) + _unknown_members(tree)
                                   + _unknown_measures(tree, set(columns or ()), role_specs))
    if not found:
        dsp = dsp_refusal(tree)
        if dsp:
            found.append(dsp)

    undeclared: Set[str] = set()
    for node, p in ((node, entry.args.args[2].arg if len(entry.args.args) > 2 else entry.args.posonlyargs[2].arg)
                    for entry in entries for node in ast.walk(entry)):
        key = None
        if (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == p
                and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str)):
            key = node.slice.value
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get"
              and isinstance(node.func.value, ast.Name) and node.func.value.id == p and node.args
              and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
            key = node.args[0].value
        given = ("variation", "plan") + (("length_ms",) if fixed_length else ())
        if key is not None and key not in declared and key not in given and key not in undeclared:
            undeclared.add(key)
            found.append({"line": node.lineno, "error": f"{p}[{key!r}] is read but not declared in params"})
    if found:
        return _found(found)
    refused = _settings_refusal(tree, settings) if settings is not None else None
    if refused:
        return {"ok": False, **refused}
    asked = _roles_asked(tree)
    if asked and settings is not None and not settings.database and not settings.freesound:
        return {"ok": False, "line": asked[0][1], "error": "material() reads the sound databases, and none (neither the "
                "user's nor Freesound's) is among this instance's soundfile_sources"}
    if roles is not None:
        roles = set(roles) | {str(spec_of) for spec_of in (roles_of or ())}
        missing = [{"line": where, "error": f'material(p, "{role}"): no such role in materials '
                    f"(it has: {', '.join(sorted(roles)) or 'none'}); declare it in materials"}
                   for role, where in asked if role not in roles]
        if missing:
            return _found(missing)
    return {"ok": True, "description": description}


def _found(problems: List[Dict[str, Any]]) -> Dict[str, Any]:
    """static_check's refusal: the first problem as error and line, and every one of them (in the
    file's order, the same said once) as problems."""
    seen: Set[tuple] = set()
    kept = []
    for e in sorted(problems, key=lambda e: e.get("line") or 0):
        if (e.get("line"), e["error"]) not in seen:
            seen.add((e.get("line"), e["error"]))
            kept.append(e)
    return {"ok": False, "error": kept[0]["error"], "line": kept[0].get("line"), "problems": kept}


def run_check(path: str, params_path: Optional[str], python: str = sys.executable,
              timeout: float = CHECK_TIMEOUT_SECONDS, playground: str = "",
              materials_path: Optional[str] = None) -> Dict[str, Any]:
    """worker.py --check on the file. Returns its JSON answer, or {"ok": False, "error": ...}.
    playground: where its default database is looked for (<playground>/databases/).
    materials_path: a JSON file of its material roles (none: its .json's)."""
    env = {**os.environ, "BACHMCP_PLAYGROUND": playground} if playground else None
    try:
        done = subprocess.run([python, WORKER, "--check", path] + (["--params", params_path] if params_path else [])
                              + (["--materials", materials_path] if materials_path else []),
                              capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"it did not finish within {timeout:.0f} s on a two-second test sound"}
    rows = [row for row in done.stdout.splitlines() if row.strip()]
    try:
        return json.loads(rows[-1])
    except (IndexError, ValueError):
        detail = (done.stderr or done.stdout).strip().splitlines()[-1:] or ["no output"]
        return {"ok": False, "error": f"the check failed: {detail[0]}", "fatal": True}


def _object(value: Union[Dict[str, Any], str, None], what: str) -> Optional[Dict[str, Any]]:
    """An object a model may send as JSON text; None when not sent. Raises ValueError."""
    if value is None or value == "":
        return None
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError as exc:
            raise ValueError(f"{what} is not valid JSON ({exc})") from None
    if not isinstance(value, dict):
        raise ValueError(f"{what} must be an object")
    return value


def _list(value: Union[List[Any], str, None], what: str) -> Optional[List[Any]]:
    """A list a model may send as JSON text; None when not sent. Raises ValueError."""
    if value is None or value == "":
        return None
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError as exc:
            raise ValueError(f"{what} is not valid JSON ({exc})") from None
    if not isinstance(value, list):
        raise ValueError(f"{what} must be a list")
    return value


def _params(params: Union[Dict[str, Any], str, None]) -> Dict[str, Any]:
    """The panel's declarations as an object (a model may send them as JSON text). Raises ValueError."""
    if params is None or params == "":
        return {}
    if isinstance(params, str):
        try:
            params = json.loads(params)
        except ValueError as exc:
            raise ValueError(f"params is not valid JSON ({exc})") from None
    if not isinstance(params, dict) or not all(isinstance(v, dict) and "value" in v for v in params.values()):
        raise ValueError('params must be an object of declarations with a "value": '
                         '{"mix": {"type": "slider", "range": [0, 1], "value": 0.3}}')
    # the panel's own rule (bachmcp.runner.paramspec.js rangeOf), here so that the send is refused, not the
    # panel when Max loads it (2026-12-14: length_ms "range": [7200, 7200] rendered, then the panel refused it)
    bad = [name for name, spec in params.items() if "range" in spec and not (
        isinstance(spec["range"], list) and len(spec["range"]) == 2
        and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in spec["range"])
        and spec["range"][0] < spec["range"][1])]
    if bad:
        raise ValueError("; ".join(f'params.{name}: "range" must be [low, high] with low < high, e.g. [0, 100]'
                                   for name in bad)
                         + ". A number that should not move is no parameter: write it in the code")
    return params


_DOC = """ONLY for a buffer instance: a sound made or changed offline, as a Python file (a recipe).
        Never for notes or a score (write_score), note algorithms (send_algorithm) or real-time sound
        (send_gen). The sound designer skill says how to write it; in short:

        code: the whole file. A first line "# <what it does, in plain words>", then
          `def process(x, sr, p)`, or with plans one `def plan_<name>(x, sr, p)` per plan ("bell
          morph": plan_bell_morph) and no process (the runner calls the plan's own): x the instance's
          samples (frames, channels), maybe empty; sr its rate; p the parameters. It returns a Canvas
          (audio_compose) or a Sound; the mix is finished (ae.finish) by itself, canvas.finish(glue=)
          sets it. It imports numpy,
          math and the library only, and writes NO signal processing: it calls a Sound's methods,
          in any order (s.grains, s.pitch, s.morph, s.saturate ...); the verbs with a character
          (saturate, compress, eq, space, echo, modulate, crush) use the user's plugins when
          allow_vst is 1. A check refuses processing by hand, naming the call
          that does it.
        params: the panel, one entry per parameter the code reads:
          {"<name>": {"type": "slider", "range": [<low>, <high>], "value": <start>, "unit": "ms",
                      "description": "<what it changes>"}}; also "menu" (options) and "toggle".
        qualities: sliders in words of hearing shared by every plan (optional; each plan has its own
          in its "qualities"), each moving several params:
          {"<a quality>": {"ends": ["<at 0>", "<at 1>"], "value": 0.3,
                           "moves": {"<a param>": [[0, <value>], [1, <value>]]}}}
        layers: {"<a layer>": {"text": "<what it sounds like alone>", "description": "<its part>"}}
        materials: when the code calls audio_compose.material(p, "<role>"): one search per role,
          {"<role>": {"text": "<one sound, as a caption>", "level": "attack",
                      "becomes": "<another sound it is made into, only with becomes=<code> in material()>",
                      "where": {"<measure>": [<min>, <max>]}, "rank": {"<measure>": <weight>, "match": <w>},
                      "units": [<keys chosen from a look>], ...}};
          a role whose material differs by plan: "plans": {"<a plan>": {"text": ..., "becomes": ...}}
          (material(p, "<role>") gives the plan's own)
        plans: ONLY when the instance's settings ask for plans (its plans setting, 1 by default: no plans,
          one process); then the options of a run pre-composed, exactly as many as the settings say, each another composition
          (the run's other options are those plans again at other quality points)
          (another kind of material, technique, register, shape in time per layer):
          [{"name": "<a few words>", "idea": "<a sentence>", "description": "<what the user hears, plain
            words: the panel shows it>", "chain": {"<a layer>": ["<call> <its setting>", ...], "mix":
            [...]}, "layers": {"<a layer>": {"material": ..., "technique": ..., "register": ...,
            "time": ...}}, "relation": "<how the layers meet>", "qualities": {"<its own, 2 to 4>": {"ends", "moves",
            "value"}, "<a shared one>": <where it starts, 0..1>},
            "values": {"<a param>": <value>}}]; the code makes each in plan_<name> (p["plan"] is a menu
          made from the plans: not declared in params). Plans alike are refused; a chain naming a call
          its plan's code does not make is refused. A plan's own material: the role's "plans" entry.
        spread: optional, params that also change from one option to the next:
          {"<slider>": [<low>, <high>], "<menu>": ["<a way>", ...]}.
        What is not sent again is kept while it still fits (qualities while the params are the same,
        roles and layers the code still names).

        Look first: call this with materials alone (code empty, no plans): each role's first candidates
        come back with their measures, closeness to the words and closest-sounding neighbour, nothing is
        loaded. Compose with them (what goes together, what does not), then give a role its "units" or one
        refined search (each role is searched twice at most per prompt). The looked materials are kept for
        the code's send.

        Plans first: when the settings ask for plans (plans 2 or more), call this with plans (and layers,
        materials, params, qualities when you have them) and code empty: the plans are checked alone,
        nothing is loaded, and the answer is PLANS OK or every problem with them. A refusal then costs
        a few lines, not the whole file. Then send the file with its params: what the plans step passed
        (plans, layers, materials, qualities) is kept for whatever that send leaves out.

        The file is checked on a test sound and every option rendered once on the real sound before it
        is loaded (measured only with the instance's listen 1). One send per
        prompt: after OK a second call is refused; after ERROR fix what it names and send only the
        functions you change (each whole): they are put into the last file, the rest kept.
        """


NO_PLANS = ("this instance's plans setting is 1: no plans. Write one process(x, sr, p), no plan_ functions; the options "
             "differ by the material each one takes and by spread (the params that change from one option to the next)")


def _plan_names(plans: Any) -> List[str]:
    return [str(q["name"]).strip() for q in (plans if isinstance(plans, list) else [])
            if isinstance(q, dict) and str(q.get("name") or "").strip()]


def _plan_functions(code: str) -> Set[str]:
    """The file's top-level plan_ functions when it has no process (each then a plan's own, called by the
    runner); with a process they are its helpers, named as the writer liked: none here."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return set()
    tops = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    if any(n.name == "process" for n in tops):
        return set()
    return {n.name for n in tops if n.name.startswith("plan_")}


def _top_names(tree: ast.Module) -> Dict[str, ast.stmt]:
    """A module's top-level functions, classes and one-name assignments, by name."""
    tops: Dict[str, ast.stmt] = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            tops[node.name] = node
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if len(targets) == 1 and isinstance(targets[0], ast.Name):
                tops[targets[0].id] = node
    return tops


def _span(node: ast.stmt, lines: List[str], whole: bool = True) -> tuple:
    """Lines [start, end) of a top-level statement with its decorators and the comments right above it (in a
    whole file never its first line, the description; a resend's first comment is its function's)."""
    start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])]) - 1
    floor = 1 if whole and lines and lines[0].lstrip().startswith("#") else 0
    while start > floor and lines[start - 1].lstrip().startswith("#"):
        start -= 1
    return start, node.end_lineno


def _splice(last: str, new: str) -> Optional[tuple]:
    """`new` holds only some functions of `last` (a resend after a refusal): (the file with new's functions,
    classes and assignments in place of last's of the same name, the others added at the end, new imports added
    after last's; [what changed]). None when `new` is a whole file, does not parse, or holds top-level code that
    is neither of these. Whole is told by what it holds, never by which functions: a resend of process alone (the
    only function of a file without plans) is a part. A whole file has every import of `last`, or opens with its
    description line and imports and makes every plan_/process function of `last`."""
    try:
        old_tree, new_tree = ast.parse(last), ast.parse(new)
    except SyntaxError:
        return None
    old_tops, new_tops = _top_names(old_tree), _top_names(new_tree)
    needed = {n for n, node in old_tops.items() if isinstance(node, ast.FunctionDef)
              and (n == "process" or n.startswith("plan_"))}
    if not needed or not new_tops:
        return None
    old_imports = {ast.unparse(n) for n in old_tree.body if isinstance(n, (ast.Import, ast.ImportFrom))}
    new_imports = {ast.unparse(n) for n in new_tree.body if isinstance(n, (ast.Import, ast.ImportFrom))}
    described = new.lstrip().startswith("#") and bool(new_imports) and needed <= set(new_tops)
    if (old_imports and old_imports <= new_imports) or described or (not old_imports and needed <= set(new_tops)):
        return None   # a whole file
    if any(n.startswith("plan_") and n not in old_tops for n in new_tops) \
            or ("process" in new_tops and "process" not in old_tops):
        return None   # other plans, or the other way of writing them: a new file
    for node in new_tree.body:
        if not (isinstance(node, (ast.Import, ast.ImportFrom)) or node in new_tops.values()
                or (isinstance(node, ast.Expr) and isinstance(getattr(node, "value", None), ast.Constant))):
            return None
    old_lines, new_lines = last.splitlines(), new.splitlines()
    text_of = {n: "\n".join(new_lines[slice(*_span(node, new_lines, whole=False))]) for n, node in new_tops.items()}
    replaced, added = [], []
    out = list(old_lines)
    for name, node in sorted(((n, x) for n, x in old_tops.items() if n in new_tops),
                             key=lambda item: -item[1].lineno):
        a, b = _span(node, old_lines)
        out[a:b] = text_of[name].splitlines()
        replaced.append(name)
    for name in new_tops:
        if name not in old_tops:
            out += ["", ""] + text_of[name].splitlines()
            added.append(name)
    have = {ast.unparse(n) for n in old_tree.body if isinstance(n, (ast.Import, ast.ImportFrom))}
    imports = [ast.unparse(n) for n in new_tree.body if isinstance(n, (ast.Import, ast.ImportFrom))
               and ast.unparse(n) not in have]
    if imports:
        old_imports = [n for n in old_tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
        at = old_imports[-1].end_lineno if old_imports else (1 if old_lines and old_lines[0].startswith("#") else 0)
        out[at:at] = imports
    said = (["replaced " + ", ".join(reversed(replaced))] if replaced else []) + \
           (["added " + ", ".join(added)] if added else []) + (["imported " + "; ".join(imports)] if imports else [])
    return "\n".join(out) + "\n", said


def _names_in(code: str) -> Optional[Set[str]]:
    """The strings the code writes out; None when it does not parse, or takes a material role by a
    name it does not write out (material(p, role) with a variable): then every role may be read."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    found: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            found.add(node.value)
        elif isinstance(node, ast.Call):
            fn = node.func
            name = fn.attr if isinstance(fn, ast.Attribute) else fn.id if isinstance(fn, ast.Name) else ""
            at = 1 if name == "material" else 0 if name == "candidates" else None
            if at is not None:
                given = node.args[at] if len(node.args) > at else next((k.value for k in node.keywords if k.arg == "name"), None)
                if not isinstance(given, ast.Constant):
                    return None
    return found


def _kept(panel: str, declared: Dict[str, Any], code: str = "",
          dropped: Optional[List[str]] = None) -> Dict[str, Any]:
    """What the recipe's .json holds besides its description and params, kept across a new version:
    "spread" only for the parameters the new version still declares; "qualities" only when it declares
    the same parameters as the old one (a new version, not another recipe) and they still fit them;
    "materials" only the roles the new code still names; the rest ("prompt", what the runner keeps
    there) as it is. dropped: the names of the qualities left behind are added to it."""
    try:
        with open(panel, encoding="utf-8") as f:
            old = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(old, dict):
        return {}
    kept = {k: v for k, v in old.items() if k not in ("description", "params")}
    if isinstance(kept.get("spread"), dict):
        kept["spread"] = {k: v for k, v in kept["spread"].items() if k in declared}
        if not kept["spread"]:
            del kept["spread"]
    for key in ("materials", "layers"):   # only the roles and the layers the new code still names
        if isinstance(kept.get(key), dict) and code:
            named = _names_in(code)
            if named is not None:
                kept[key] = {k: v for k, v in kept[key].items() if k in named or k.split("/")[-1] in named
                             or (isinstance(v, dict) and v.get("of") in named)}
                if not kept[key]:
                    del kept[key]
    if "qualities" in kept:
        before = old.get("params") if isinstance(old.get("params"), dict) else {}
        try:
            if set(before) - {"plan"} != set(declared) - {"plan"}:
                raise recipe_spec.SpecError("other parameters: another recipe")
            recipe_spec.qualities_of(kept, declared)
        except recipe_spec.SpecError:
            if dropped is not None and isinstance(kept["qualities"], dict):
                dropped.extend(str(q) for q in kept["qualities"])
            del kept["qualities"]
    return kept


def _problems_answer(problems: List[str], again: str) -> str:
    """The ERROR answer for what the checks found before any sound: one problem as it always read, several
    numbered in one answer (each fixed in the same resend)."""
    if len(problems) == 1:
        one = problems[0]
        return (f"ERROR {one}" if one.startswith("in ") else f"ERROR: {one}") + f". Nothing was loaded. {again}"
    listed = "\n".join(f"{i}. {p}" for i, p in enumerate(problems, 1))
    return (f"ERROR: {len(problems)} problems, found together; fix every one of them in the next send:\n{listed}\n"
            f"Nothing was loaded. {again}")


def _number(v: Any) -> str:
    if v is None:
        return "-"
    if isinstance(v, str):   # a class's name
        return v
    a = abs(float(v))
    return f"{v:.0f}" if a >= 100 else f"{v:.1f}" if a >= 10 else f"{v:.2f}"


def look_answer(heard: Dict[str, Any], refused: Dict[str, str], unchanged: List[str], last: Dict[str, int]) -> str:
    """The look's answer, for the model to compose with: per role, its candidates numbered, each with its key,
    what it is, its closeness to the words, its measures and the candidate it sounds closest to."""
    out: List[str] = []
    for line in heard.get("freesound") or []:
        out.append(f"Freesound: {line}")
    if heard.get("use"):
        out.append(f"Note: {heard['use']}")
    for role, got in (heard.get("roles") or {}).items():
        left = LOOKS_PER_ROLE - last.get(role, 0)
        tail = (f"one more search of it is allowed (refined: other words, where, rank)" if left > 0
                else "its last search: choose from what the looks found")
        if got.get("error"):
            out.append(f"\n{role}: ERROR {got['error']} ({tail})")
            continue
        keys = got.get("measures") or []
        files = f" in {got['files']} different files" if got.get("files") else ""
        out.append(f"\n{role}: {got.get('found', 0)} found{files}, the first {len(got.get('units') or [])} shown ({tail}). "
                   f"Columns: key, match (the words), {', '.join(keys)}, sounds closest to")
        if got.get("unwanted"):   # the role's "unwanted": how many of what it found look like the negative
            out.append(f"  Negative, by measures: {got['unwanted']} (found; those that do are last in the rank)")
        if got.get("heard"):
            out.append(f"  Heard: {got['heard']}")
        if got.get("sanity"):
            out.append(f"  Sanity: {got['sanity']} (clipped: flat tops; squashed: limited or saturated; "
                       "the damaged are last in the rank, `\"sanity\": false` in the role when it wants them)")
        if got.get("classes"):   # each class's examples: what its centre is made of (wrong ones: give unit keys)
            c = got["classes"]
            if c.get("error"):
                out.append(f"  Classes: ERROR {c['error']}")
            for cls, ex in (c.get("examples") or {}).items():
                out.append(f"  Class {cls} from: {'; '.join(ex[:8])}")
            if c.get("check"):
                out.append(f"  Classes check (each example classified by the others): {c['check']}")
            if c.get("kept") is not None:
                out.append(f"  Classes: {c['kept']} of {c.get('found', 0)} found kept by the role's where on them")
        for i, u in enumerate(got.get("units") or [], 1):
            values = " ".join(_number(u["values"].get(k)) for k in keys)
            near = f" ~#{u['near'][0]} {u['near'][1]:.2f}" if u.get("near") else ""
            marked = f" [{'+'.join(u['flags'])}]" if u.get("flags") else ""
            out.append(f"  #{i} {u['key']} m{_number(u.get('match'))} | {values} |{near}  {u.get('about', '')}{marked}")
    for role, why in refused.items():
        out.append(f"\n{role}: not searched again: {why}")
    if unchanged:
        out.append(f"\nNot searched again (unchanged since the last look): {', '.join(unchanged)}")
    return "\n".join(out).strip()


def _draft(name: str, goal: str) -> Dict[str, Any]:
    """This prompt's draft for the instance (a new prompt starts an empty one). goal: the prompt's key."""
    found = _drafts.get(name)
    if not found or found.get("goal") != goal:
        found = _drafts[name] = {"goal": goal}
    return found


def merge_materials(before: Optional[Dict[str, Any]], sent: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    """The materials after a send: the sent roles over the ones before when the send names any of them (a change
    of some roles), else the sent ones alone (another set); a role sent as null dropped. Returns them and the
    roles kept from before without being sent."""
    before = before if isinstance(before, dict) else {}
    if not any(r in before for r in sent):
        return {r: v for r, v in sent.items() if v is not None}, []
    merged = {**before, **sent}
    return ({r: v for r, v in merged.items() if v is not None},
            [r for r in before if r not in sent])


def _look_step(t: Any, bridge: Any, name: str, goal: str, settings: BufferSettings,
               materials: Dict[str, Any], plan_names: Optional[List[str]] = None, kept: Sequence[str] = ()) -> str:
    """send_buffer_process with the materials alone: each new or changed role's candidates, before any code.
    A role is searched LOOKS_PER_ROLE times at most per prompt."""
    again = "Fix the materials and look again (code empty, materials alone)."
    try:   # a role's "plans" entries: each plan's own role, as the plans step and the file make them
        roles = recipe_spec.materials_of({"materials": recipe_spec.expand_plan_roles(materials, plan_names or [])})
    except recipe_spec.SpecError as exc:
        return _problems_answer([str(exc)], again)
    try:
        columns = settings.measure_columns(t.playground)
    except Exception:  # noqa: BLE001 - a database that cannot be read: its names are not checked
        columns = frozenset()
    wrong = _unknown_measures(ast.parse(""), set(columns), roles)
    if wrong:
        return _problems_answer([e["error"] for e in wrong], again)
    state = _looks.get(name)
    if not state or state.get("goal") != goal:
        state = _looks[name] = {"goal": goal, "specs": {}, "count": {}, "materials": {}}
    asked, refused, unchanged = [], {}, []
    for role, spec in roles.items():
        if not isinstance(spec, dict) or spec.get("of") or spec.get("units"):
            continue   # a copy of another role, or units chosen already: nothing to search
        said = json.dumps(spec, sort_keys=True, default=str)
        if state["specs"].get(role) == said:
            unchanged.append(role)
        elif state["count"].get(role, 0) >= LOOKS_PER_ROLE:
            refused[role] = (f"searched {LOOKS_PER_ROLE} times already this prompt: choose its \"units\" from what "
                             "the looks found, or send the code with the search as it is")
        else:
            asked.append(role)
    state["materials"] = json.loads(json.dumps(materials, default=str))
    if not asked:
        return ("Nothing searched: " + "; ".join([f"{r}: {w}" for r, w in refused.items()]
                                                 + ([f"unchanged: {', '.join(unchanged)}"] if unchanged else []))
                + ". Send the code now (materials kept from the look).")
    kept_note = (f"\n\nKept from the earlier sends, not sent now: {', '.join(kept)} (the materials are all of them; "
                 "a role sent as null is dropped)." if kept else "")
    request = {"id": str(time.time_ns() % 1_000_000_000), "look": True, "materials": roles, "roles": asked,
               "file": t.process_file}
    heard = listen_in_max(bridge, name, scratch.folder(t.processes), request)
    if not heard.get("ok"):
        if heard.get("max"):
            return f"ERROR: {heard['error']}. Nothing was searched: the look runs in Max."
        return f"ERROR: the look failed: {heard.get('error')}. {again}"
    for role in asked:
        state["count"][role] = state["count"].get(role, 0) + 1
        state["specs"][role] = json.dumps(roles[role], sort_keys=True, default=str)
    return (look_answer(heard, refused, unchanged, state["count"]) + kept_note + "\n\n" + LOOK_NEXT)


LOOK_NEXT = ("Compose with these numbers before the code: which candidates go together (close in brightness, "
             "pitches that make the harmony asked, attacks alike or set against each other, ~# the closest in sound) "
             "and which do not, and why. Then either choose: a role's \"units\": [keys] (its whole pool, in your "
             "order: give more than one where the options must differ), or let the search choose (no units). A role "
             "whose candidates miss what the piece needs (no steady pitch, all noisy): one refined search (other "
             "words, where, rank), only once. The materials are kept for the code's send: send them only to change "
             "them.")


def _plans_step(plans: List[Any], declared: Dict[str, Any], qualities: Optional[Dict[str, Any]],
                materials: Optional[Dict[str, Any]], layers: Optional[Dict[str, Any]],
                settings: BufferSettings, name: str = "") -> str:
    """send_buffer_process with plans and no code: every check of the plans that needs no code, so a
    refusal costs a few lines of JSON, not a whole file. Nothing is written or loaded. Without params,
    the plans' values and qualities wait for the file (they name parameters)."""
    about: Dict[str, Any] = {"plans": plans}
    waits = ""
    if declared:
        if qualities is not None:
            about["qualities"] = qualities
    else:
        about["plans"] = [{k: v for k, v in q.items() if k not in ("values", "qualities")} if isinstance(q, dict) else q
                          for q in plans]
        if any(isinstance(q, dict) and (q.get("values") or q.get("qualities")) for q in plans):
            waits = " The plans' values and qualities are checked with the file (no params were sent)."
    if layers is not None:
        about["layers"] = layers
    problems: List[str] = []
    if materials is not None:
        try:
            about["materials"] = recipe_spec.expand_plan_roles(materials, _plan_names(plans))
        except recipe_spec.SpecError as exc:
            problems.append(str(exc))
    kept: List[Dict[str, Any]] = []
    wanted = settings.plans_wanted()
    if not wanted:
        _plans_passed.pop(name, None)
        return _problems_answer([NO_PLANS], "Send the file (code) with its params, materials and qualities: no plans step.")
    try:
        kept = recipe_spec.plans_of(about, declared, wanted, wanted)
    except recipe_spec.SpecError as exc:
        problems.append(str(exc))
    for check in ((lambda: recipe_spec.layers_of(about)) if layers is not None else None,
                  (lambda: recipe_spec.materials_of(about)) if "materials" in about else None):
        if check is None:
            continue
        try:
            check()
        except recipe_spec.SpecError as exc:
            problems.append(str(exc))
    if not kept and not problems:
        problems.append(f"no plans: send {wanted} plans")
    said = kept or [q for q in plans if isinstance(q, dict) and q.get("name")]
    ways = plans_ways_refusal(said)
    if ways:
        problems.append(ways)
    if problems:
        _plans_passed.pop(name, None)
        return _problems_answer(problems, "Fix the plans and send them again alone (code empty): no file yet.")
    _plans_passed[name] = {k: v for k, v in (("plans", plans), ("layers", layers), ("materials", materials),
                                            ("qualities", qualities if declared else None),
                                            ("params", json.loads(json.dumps(declared, default=str)) or None))
                           if v is not None}
    kept_here = ", ".join(k for k in ("plans", "layers", "materials", "params", "qualities") if k in _plans_passed[name])
    listed = "\n".join(f"- {q['name']}: {', '.join(sorted(plan_ways(q))) or 'its layers as found'}" for q in kept)
    return (f"PLANS OK: {len(kept)} plans, each its own ways. Nothing was loaded and no file is written yet.\n"
            f"{listed}\n{waits.strip()}\n".replace("\n\n", "\n")
            + "Now write the whole file: one function per plan, plan_<its name>(x, sr, p) and no process, making exactly its chain "
              "(a chain step whose call its plan's code does not make is refused), and call send_buffer_process with "
              "the file" + ("" if "params" in _plans_passed[name] else " and its params") + f". The {kept_here} sent here are kept: leave them out of that send (send one "
              "again only to change it)" + ("" if "qualities" in _plans_passed[name] else "; send the qualities with it") + ".")


def register_buffer_process_tools(mcp: FastMCP, bridge: MaxBridge, python: str = sys.executable) -> None:
    """Register send_buffer_process on `mcp`. python: what runs the check (the hub's own Python)."""

    def send_buffer_process(code: str, params: Union[Dict[str, Any], str, None] = None,
                            qualities: Union[Dict[str, Any], str, None] = None,
                            materials: Union[Dict[str, Any], str, None] = None,
                            layers: Union[Dict[str, Any], str, None] = None,
                            spread: Union[Dict[str, Any], str, None] = None,
                            plans: Union[List[Any], str, None] = None) -> str:
        try:
            t = target()
        except NoTarget as exc:
            return f"ERROR: {exc}. Nothing was loaded."
        if t.type not in BUFFER_PROCESS_TYPES:
            return (f"ERROR: {t.name} is a {t.type} instance. send_buffer_process is for a buffer instance "
                    "(offline audio in Python). Nothing was loaded.")
        if _runner is not None and getattr(_runner, "already_sent", lambda n: False)(t.name):
            return ("REFUSED: this prompt already has its recipe: it was sent, rendered and is in Max now. "
                    "One send per prompt: do not send again. Stop here and tell the user in a sentence or two what "
                    "they will hear; they will ask for changes.")
        try:
            declared = _params(params)
            new_qualities, new_materials = _object(qualities, "qualities"), _object(materials, "materials")
            new_layers, new_spread = _object(layers, "layers"), _object(spread, "spread")
            new_plans = _list(plans, "plans")
        except ValueError as exc:
            return f"ERROR: {exc}. Nothing was loaded."

        name = t.name
        settings = instance_settings(name, t.playground)
        spliced: List[str] = []
        goal = _runner.goal(name) if _runner is not None else ""
        # this prompt's draft: what this send says goes in (materials by role), what it leaves out comes from it
        draft = _draft(name, _runner.prompt_key(name) if hasattr(_runner, "prompt_key") else goal)
        no_code = not (code or "").strip()
        sent_fields = [f for f, v in (("plans", new_plans), ("layers", new_layers), ("materials", new_materials),
                                      ("params", declared or None), ("qualities", new_qualities),
                                      ("spread", new_spread)) if v is not None]
        if no_code and not sent_fields:
            return ("ERROR: code is empty. Send the materials alone to look at them (code empty), the plans alone "
                    "(code empty, plans given), or the whole Python file. Nothing was loaded.")
        kept_roles: List[str] = []
        if new_materials is not None:
            new_materials, kept_roles = merge_materials(draft.get("materials"), new_materials)
        for field, value in (("plans", new_plans), ("layers", new_layers), ("materials", new_materials),
                             ("params", json.loads(json.dumps(declared, default=str)) if declared else None),
                             ("qualities", new_qualities), ("spread", new_spread)):
            if value is not None:
                draft[field] = json.loads(json.dumps(value, default=str))
        if no_code and new_plans is None and new_materials is None:   # layers, params, qualities alone: kept
            if name in _plans_passed:
                _plans_passed[name].update({f: draft[f] for f in sent_fields if f in ("layers", "params", "qualities")})
            return (f"KEPT: {', '.join(sent_fields)}, for the file. Nothing was loaded. Send what is still to come "
                    "(the plans alone, the materials alone to look, or the file): what was sent before is kept, "
                    "send a part again only to change it.")
        if kept_roles and not no_code:
            spliced.append(f"kept the roles sent before: {', '.join(kept_roles)} (a role sent as null is dropped)")
        said_layers = {str(l) for q in (new_plans or []) if isinstance(q, dict) and isinstance(q.get("layers"), dict)
                       for l in q["layers"]}
        for field in ("layers", "materials", "qualities", "spread"):   # left out: the draft's, the newest sent
            if field == "layers" and said_layers and not said_layers <= set(draft.get("layers") or {}):
                continue   # plans sent now name other layers: the draft's are another version's
            if field not in sent_fields and draft.get(field) is not None:
                value = json.loads(json.dumps(draft[field]))
                if field == "layers":
                    new_layers = value
                elif field == "materials":
                    new_materials = value
                elif field == "qualities":
                    new_qualities = value
                else:
                    new_spread = value
        if not declared and draft.get("params"):
            declared = json.loads(json.dumps(draft["params"]))
        last = _last_file.get(name)
        if last and (last.get("goal") != goal or (plans not in (None, "", []) and new_plans is not None
                                                   and _plan_names(new_plans) != last.get("plans"))):
            # another prompt's file, or one written for other plans
            _last_file.pop(name, None)
            last = None
        if last and (code or "").strip():
            made = _splice(last["code"], code)
            if made is not None:
                code, more = made
                spliced = list(more) + spliced
            # a resend, whole or in part, keeps what it does not send: the last attempt's, even a refused one
            if not declared and last.get("params"):
                declared = json.loads(json.dumps(last["params"]))
                if made is None:
                    spliced.append("kept its params")
            for field, value in (("materials", new_materials), ("layers", new_layers),
                                 ("qualities", new_qualities), ("spread", new_spread)):
                if value is None and last.get(field) is not None:
                    value = json.loads(json.dumps(last[field]))
                    if made is None:
                        spliced.append(f"kept its {field}")
                    if field == "materials":
                        new_materials = value
                    elif field == "layers":
                        new_layers = value
                    elif field == "qualities":
                        new_qualities = value
                    else:
                        new_spread = value
        params_sent = json.loads(json.dumps(declared, default=str))
        if no_code and "plans" not in sent_fields and "materials" in sent_fields:   # the look: candidates, no code
            return _look_step(t, bridge, name, goal, settings, new_materials,
                              _plan_names(draft.get("plans") or (_plans_passed.get(name) or {}).get("plans")),
                              kept_roles)
        if no_code:   # the plans step: the plans checked before any file is written
            return _plans_step(new_plans or [], declared, new_qualities, new_materials, new_layers, settings, name)
        passed = _plans_passed.get(name) or {}
        if passed and (new_plans is None or _plan_names(new_plans) == _plan_names(passed.get("plans"))):
            # what the plans step passed, for whatever this send leaves out (the same plans)
            new_plans = passed["plans"] if new_plans is None else new_plans
            new_layers = passed.get("layers") if new_layers is None else new_layers
            new_materials = passed.get("materials") if new_materials is None else new_materials
            new_qualities = passed.get("qualities") if new_qualities is None else new_qualities
            if not declared and passed.get("params"):
                declared = json.loads(json.dumps(passed["params"]))
                params_sent = json.loads(json.dumps(declared))
        looked = _looks.get(name) or {}
        if new_materials is None and looked.get("goal") == goal and looked.get("materials"):
            new_materials = json.loads(json.dumps(looked["materials"]))   # what the look searched, for the code
        panel = os.path.splitext(t.process_file)[0] + ".json"
        left: List[str] = []
        kept = _kept(panel, declared, code or "", left)
        if new_qualities is not None:
            kept["qualities"], left = new_qualities, []
        left_qualities = list(left)
        if new_materials is not None:
            kept["materials"] = new_materials
        if new_layers is not None:
            kept["layers"] = new_layers
        if new_spread is not None:
            kept["spread"] = new_spread
        elif kept.get("spread"):   # an old spread that no longer fits (a quality moves it now): dropped
            try:
                recipe_spec.spread_of(kept, declared)
            except recipe_spec.SpecError:
                left_spread = list(kept.pop("spread"))
                left.append(f"the spread of the previous version ({', '.join(left_spread)}) was dropped: it no longer "
                            "fits the parameters and qualities. Tell the user, if the options should differ by more "
                            "than their material")
        if new_plans is not None:
            kept["plans"] = new_plans
            said_layers = {str(l) for q in new_plans if isinstance(q, dict) and isinstance(q.get("layers"), dict)
                           for l in q["layers"]}
            if new_layers is None and isinstance(kept.get("layers"), dict) and said_layers \
                    and not said_layers <= set(kept["layers"]):   # the previous version's layers, not these plans'
                old_layers = list(kept.pop("layers"))
                left.append(f"the layers of the previous version ({', '.join(old_layers)}) were dropped: the plans "
                            f"name others ({', '.join(sorted(said_layers))}). Send layers with the plans to describe them")
        if new_materials is None and new_plans is not None and isinstance(kept.get("materials"), dict):
            names_now = set(_plan_names(new_plans))
            stale = [r for r, spec in kept["materials"].items() if isinstance(spec, dict) and spec.get("plan")
                     and not set([spec["plan"]] if isinstance(spec["plan"], str) else spec["plan"]) <= names_now]
            if stale:   # the previous version's roles were made for its own plans, not these
                kept.pop("materials")
                left.append(f"the materials of the previous version ({', '.join(stale)} ...) were dropped: they were made "
                            "for its plans, not these. Send materials with this version")
        problems: List[str] = []
        try:   # a role's "plans" entries made into each plan's own role (material(p, "<role>") takes it)
            kept["materials"] = recipe_spec.expand_plan_roles(kept.get("materials"), _plan_names(kept.get("plans")))
        except recipe_spec.SpecError as exc:
            problems.append(str(exc))
            kept["materials"] = {r: ({k: v for k, v in spec.items() if k != "plans"} if isinstance(spec, dict) else spec)
                                 for r, spec in (kept.get("materials") or {}).items()}
        if kept.get("materials") is None:
            kept.pop("materials", None)
        wanted = settings.plans_wanted()
        if not wanted:   # plans 1: one process; an older version's plans go, plans sent are refused
            if plans not in (None, "", []):
                problems.append(NO_PLANS)
            elif _plan_functions(code or ""):
                problems.append(NO_PLANS + f" (the file has {', '.join(sorted(_plan_functions(code or '')))})")
            kept.pop("plans", None)
            kept.pop("plan_cards", None)
            new_plans = None
        if kept.get("materials"):   # every recipe with material: the panel's repetition / consecutivity dials
            for dial, decl in recipe_spec.library_module("audio_sources").dial_params().items():
                declared.setdefault(dial, decl)
        own_plan = declared.pop("plan", None)   # the plan menu is the plans' own: made from them below
        if isinstance(kept.get("plans"), list):
            named_plans = [q for q in kept["plans"] if isinstance(q, dict) and str(q.get("name") or "").strip()]
            if named_plans:
                declared["plan"] = recipe_spec.plan_param([{**q, "name": str(q["name"]).strip()} for q in named_plans],
                                                    own_plan if isinstance(own_plan, dict) else None)
        # every check that needs no sound runs, and all they find comes back in one answer: one resend fixes all
        plans_kept: List[Dict[str, Any]] = []
        try:
            if wanted:
                plans_kept = recipe_spec.plans_of(kept, declared, wanted, None if new_plans is None else wanted)
        except recipe_spec.SpecError as exc:
            if new_plans is not None or not kept.get("plans"):
                problems.append(str(exc))
            else:
                kept.pop("plans")
                declared.pop("plan", None)
                left.append(f"the plans of the previous version were dropped ({exc}). Send plans again with this version")
        if wanted and not plans_kept and not problems:
            problems.append(f"no plans. Each run gives {settings.variations} options, and each must be another "
                            f"composition, not the same one with other material: pre-compose {wanted} plans "
                            "(the skill's step 6), each with its idea, for every layer its material, technique, register "
                            "and time, and how the layers meet; the code makes each in its own plan_<name>(x, sr, p)")
        plans_said = plans_kept or [q for q in (new_plans or []) if isinstance(q, dict) and str(q.get("name") or "").strip()]
        if plans_said:
            plan_names = [str(q["name"]).strip() for q in plans_said]
            named = _names_in(code or "")
            functions = _plan_functions(code or "")
            if functions:   # plan_<name> functions: the runner calls the plan's own, every plan must have one
                missing = [n for n in plan_names if recipe_spec.plan_function(n) not in functions]
                if missing:
                    problems.append("the code does not make every plan: "
                                    + "; ".join(f"no {recipe_spec.plan_function(n)}(x, sr, p) for plan {n}" for n in missing))
                stray = sorted(functions - {recipe_spec.plan_function(n) for n in plan_names})
                if stray:
                    problems.append(f"{', '.join(stray)}: no plan of that name (the plans: {', '.join(plan_names)}); a "
                                    "plan_ function is the plan's own, a helper is named otherwise")
            else:
                missing = [n for n in plan_names if named is not None and n not in named]
                if named is not None and ("plan" not in named or missing):
                    problems.append("the code does not make every plan: write a function per plan, "
                                    f"{recipe_spec.plan_function(plan_names[0])}(x, sr, p) and so on (the runner "
                                    "calls the plan's own)" + (f"; missing: {', '.join(missing)}" if missing else ""))
            for refusal, args in ((construction_refusal, (code or "", plan_names)), (chain_refusal, (code or "", plans_said))):
                try:
                    built = refusal(*args)
                except Exception as exc:  # noqa: BLE001 - a fault of this check, not of the file: the send goes on
                    print(f"send_buffer_process: {refusal.__name__} failed: {type(exc).__name__}: {exc}",
                          file=sys.stderr, flush=True)
                    continue
                if built:
                    problems.append(built)
        kept.pop("quick_variations", None)   # an older recipe's: the plans tab replaces them
        kept.pop("plan_cards", None)         # made again below from this version's plans
        roles: Dict[str, Any] = {}
        qualities_kept: Dict[str, Any] = {}
        layers_kept: Dict[str, Any] = {}
        spread_kept: Dict[str, Any] = {}
        failed: Set[str] = set()
        for what, check in (("materials", lambda: recipe_spec.materials_of(kept)),
                            ("qualities", lambda: recipe_spec.qualities_of(kept, declared)),
                            ("layers", lambda: recipe_spec.layers_of(kept)),
                            ("spread", lambda: recipe_spec.spread_of(kept, declared))):
            try:
                got = check()
            except recipe_spec.SpecError as exc:
                problems.append(str(exc))
                failed.add(what)
                continue
            if what == "materials":
                roles = got
            elif what == "qualities":
                qualities_kept = got
            elif what == "layers":
                layers_kept = got
            else:
                spread_kept = got
        if problems and new_plans is not None:   # found with a whole file: the plans step finds these for a few lines
            again_plans = ("\nNext time send the plans alone first (code empty): what is wrong with them comes back "
                           "before any file is written.")
        else:
            again_plans = ""
        text = code.rstrip() + "\n"
        if last and not text.lstrip().startswith("#"):   # a resend without its description: the last file's kept
            said_first = last["code"].splitlines()[0] if last.get("code") else ""
            if said_first.startswith("#"):
                text = said_first + "\n" + text
                spliced.append("kept its description line")
        _last_file[name] = {"goal": goal, "code": text, "params": params_sent, "plans": _plan_names(kept.get("plans")),
                            "materials": new_materials, "layers": new_layers, "qualities": new_qualities,
                            "spread": new_spread}
        try:
            columns = settings.measure_columns(t.playground)
        except Exception:  # noqa: BLE001 - a database that cannot be read: its names are not checked
            columns = frozenset()
        found = static_check(text, set(declared), settings, None if "materials" in failed else set(roles),
                             {spec["of"] for spec in roles.values() if isinstance(spec, dict) and spec.get("of")},
                             columns=columns, role_specs=None if "materials" in failed else roles,
                             fixed_length=settings.length_ms > 0 or bool(recipe_masks(name, t.playground)))
        again = ("Fix this and call send_buffer_process again with ONLY the functions you change, each whole under "
                 "its own name (and any new import or constant): they are put into this file, its other functions, "
                 "description and params kept (send params only to change them). The whole file only to start over."
                 + again_plans)
        if spliced:
            again = f"(Taken into the last file you sent: {'; '.join(spliced)}.) " + again
        negative = negative_said(settings)
        if negative:
            again += f"\n{negative}"
        if not found["ok"]:
            for one in found.get("problems") or [found]:
                where = f"{name}.py" + (f" line {one['line']}" if one.get("line") else "")
                problems.append(f"in {where}: {one['error']}")
        if problems:
            return _problems_answer(problems, again)
        if layers_kept:
            kept["layers"] = layers_kept
        if plans_kept:
            kept["plans"] = plans_kept
            kept["plan_cards"] = recipe_spec.plan_cards(plans_kept, qualities_kept, declared)

        folder = t.processes
        send_id = str(time.time_ns() % 1_000_000_000)
        draft = scratch.draft(t.process_file, send_id)   # this send's own file: another send never touches it
        with open(draft, "w", encoding="utf-8") as f:
            f.write(text)
        seed = secrets.randbelow(999_999) + 1   # the recipe's own: another recipe never repeats this one's chances
        request = {"id": send_id, "file": draft, "spec": declared, "materials": roles,
                   "qualities": recipe_spec.qualities_for(qualities_kept, plans_kept, declared,
                                                          (declared.get("plan") or {}).get("value")),
                   "layers": layers_kept, "spread": spread_kept,
                   "plans": plans_kept, "goal": _runner.goal(name) if _runner is not None else "", "seed": seed}
        heard = listen_in_max(bridge, name, scratch.folder(folder), request,
                              max(settings.variations, len(plans_kept)))
        if not heard.get("ok"):
            scratch.drop(draft)
            if heard.get("max"):   # not the code's fault: Max's runner is not there, or gave up
                return f"ERROR: {heard['error']}. Nothing was loaded: the recipe is checked and rendered in Max."
            if heard.get("system"):   # the worker's own code failed, not the recipe: no resend can fix it
                _last_error.pop(name, None)
                return system_error_answer(heard)
            where = f"{name}.py" + (f" line {heard['line']}" if heard.get("line") else "")
            on = {"check": ", on the two-second test sound", "options": ", rendering the options on the real sound",
                  "listen": ", rendering option 1 on the real sound"}.get(heard.get("stage"), ", on the real sound")
            if repeated_error(name, str(heard.get("error") or ""), text):
                return (f"ERROR in {where}{on}: {heard.get('error')}. Nothing was loaded. " + REPEATED)
            return f"ERROR in {where}{on}: {heard.get('error')}. Nothing was loaded. {again}"
        _last_error.pop(name, None)
        result = heard.get("checked") or {}
        levels = level_notes(heard)
        refused = level_refusal(name, goal, levels)

        def finish(spent: bool = False) -> str:
            """Save the recipe, load it and say so. spent: loaded as it is by load_held_render, the rounds of
            tools having run out after its level refusal."""
            nonlocal left
            final = t.process_file
            with open(final + ".tmp", "w", encoding="utf-8") as f:
                f.write(text)
            os.replace(final + ".tmp", final)
            scratch.drop(draft)
            # what the runner wrote into the .json while the listen test ran (the user's lists, negative prompt,
            # style reference ...) is read again: only what this call decides comes from before the test
            ours = ("qualities", "materials", "layers", "spread", "plans", "plan_cards")
            now = {k: v for k, v in _kept(panel, declared, text).items() if k not in ours + ("quick_variations",)}
            about = {"description": found["description"], "params": declared, **now,
                     **{k: kept[k] for k in ours if k in kept}, "seed": seed}
            with open(panel + ".tmp", "w", encoding="utf-8") as f:
                json.dump(about, f, indent=1)
            os.replace(panel + ".tmp", panel)

            bridge.flush()
            if _runner is not None and getattr(_runner, "hold_load", lambda n: False)(name):
                status = f"for Max ({name}): its panel appears when your answer ends"
            else:
                status = (f"and sent to Max ({name})" if bridge.send(line(name, "load_buffer_process", f"{name}.json"))
                          else "but Max could not be reached (is the patch open?)")
            listened = ""
            if heard.get("skipped"):
                listened = f"\nNot rendered yet: {heard['skipped']}. It runs when Max fills the source."
            elif heard:
                in_max = ("Max plays this very sound as the first option (it is not rendered again); "
                          "the other options are rendered after it")
                changes = list(heard.get("changes") or [])
                before = (heard.get("before") or {}).get("similarity")
                if before is not None and heard.get("similarity") is not None:
                    changes.append(f"prompt match (CLAP) {before:.2f} -> {heard['similarity']:.2f}")
                notes_heard = "".join(f"\nNote: {w.replace(LEVEL_NOTE, '', 1)}." for w in heard.get("warnings") or [])
                if levels and spent:   # the rounds of tools ran out before the fix: loaded as it is
                    notes_heard += ("\nLoaded as it is: the rounds of tools ran out after this render was refused "
                                    "for its level, still hardly heard where it should sound (the notes above): tell "
                                    "the user plainly that it is loaded with this fault, which options, and what you "
                                    "would change.")
                elif levels:   # loaded past the cap: still hardly heard
                    notes_heard += (f"\nLoaded after {LEVEL_REFUSALS} level refusals, still hardly heard where it "
                                    "should sound (the notes above): tell the user plainly which options and what you "
                                    "would change.")
                made = heard.get("made_of")
                named = (": " + ", ".join(made.get("names") or []) + (f" and {made['more']} more" if made.get("more") else "")
                         if made and made.get("names") else "")
                made_of = (f"\nMade of {made['sounds']} sounds placed, from {made['units']} units of {made['files']} files "
                           f"of the database{named} (recipes/{name}.manifest.json lists them once Max has run it)." if made else "")
                if made and made.get("repeats"):   # what the listener hears again: a pool too small for its events
                    made_of += ("\nRepeats (option 1, events of play: how often each sound comes back): " + "; ".join(
                        f"{k} {r['events']} events from {r['sounds']} sounds"
                        + (f" (each ~{r['events'] / r['sounds']:.1f} times, the most {r['most']})" if r["sounds"] else "")
                        for k, r in made["repeats"].items())
                        + ". A sound heard again is heard as the same sound: where the user asked for many different "
                        "ones, more in the pool (a wider search, classes \"each\") or fewer events, and say it.")
                if made and made.get("credits"):
                    made_of += ("\nFreesound sounds of option 1 (author, license; already known: never look them up): "
                                + "; ".join(made["credits"]) + ".")
                ends = heard.get("qualities") or []
                layered = "\n".join(x for x in (heard.get("selection_line"), heard.get("layers_line"), heard.get("effects_line")) if x)
                check = (heard.get("materials_check") or {}).get("line")
                options = "\n".join(x for x in (heard.get("options_table"), heard.get("options_check")) if x)
                if heard.get("options_table") or heard.get("quick"):
                    in_max = ("Max plays this very sound as the first option and the options rendered here as the "
                              "others (none is rendered again)")
                heading = "Rendered on the real sound" if heard.get("quick") else "Listen test on the real sound"
                listened = (f"\n\n{heading}: {heard['frames']} frames, {heard['channels']} ch at "
                            f"{heard['sr']:g} Hz in {heard['ms']} ms; {in_max}.{notes_heard}{made_of}"
                            + (f"\n{layered}" if layered else "")
                            + (f"\n{check}" if check else "") + (f"\n{options}" if options else "")
                            + ("\nSource -> result:\n" + "\n".join(changes) if changes else "")
                            + ("\nEach quality from 0 to 1 (the others where they start)" + (
                                f"; CLAP distances, for scale: {clap_scale()}" if any("in CLAP" in e for e in ends) else "")
                               + ":\n" + "\n".join(ends) if ends else "")
                            + f"\n\n{heard['text']}")
            if left_qualities:
                left = [f"the qualities of the previous version ({', '.join(left_qualities)}) were dropped: this version "
                        "declares other parameters. Tell the user: the next prompt can give it a space"] + left[len(left_qualities):]
            notes = "".join(f"Note: {w.replace(LEVEL_NOTE, '', 1)}.\n" for w in list(result.get("warnings") or [])
                            + negative_calls(text, settings) + left)
            names = ", ".join(declared) or "(none)"
            spaces = ""
            if qualities_kept:
                spaces += ((f"Shared qualities (coloured dials on the panel, every plan): " if plans_kept else
                            f"Qualities (coloured dials on the panel): ") + f"{', '.join(qualities_kept)}\n")
            own_kept = recipe_spec.plan_qualities(plans_kept, declared, qualities_kept) if plans_kept else {}
            if own_kept:
                spaces += ("Each plan's own qualities (its dials while it is the plan): "
                           + "; ".join(f"{plan}: {', '.join(own)}" for plan, own in own_kept.items()) + "\n")
            if layers_kept:
                spaces += f"Layers: {', '.join(layers_kept)}\n"
            if roles:
                spaces += f"Material roles (their files in the panel's files tab): {', '.join(roles)}\n"
            if plans_kept:
                spaces += (f"Plans (option 1 the panel's, each next option the next plan, at a quality point of its own): "
                           f"{', '.join(q['name'] for q in plans_kept)}\n")
            if spread_kept:
                spaces += f"Spread over a run's options besides the material: {', '.join(spread_kept)}\n"
            runs = f"{result['runs']} runs" if result.get("runs") else "Runs"
            if _runner is not None and hasattr(_runner, "mark_sent"):
                _runner.mark_sent(name)   # this prompt's one send: a second one is refused
            _plans_passed.pop(name, None)
            _last_file.pop(name, None)
            _drafts.pop(name, None)
            if spliced:
                notes = f"Taken into the last file you sent: {'; '.join(spliced)}.\n" + notes
            return (f"OK. Saved as recipes/{name}.py {status}.\n"
                    f'Shown above its panel: "{found["description"]}"\n'
                    f"Parameters (now a panel in Max): {names}\n{spaces}"
                    + ("Checked: by the run's options themselves (it composes from the database: no test-sound "
                       "runs).\n" if result.get("skipped") == "database" else
                       f"Checked: {runs} on a two-second stereo test sound at 48000 Hz (declared values and "
                       f"both ends of every slider).\n") + f"{notes}" + (f"{negative}\n" if negative else "")
                    + ("Not measured (the instance's listen is 0): every option was rendered once and none failed. "
                       + ("Tell the user what each plan is, from its description; they listen to the options."
                          if plans_kept else "Tell the user what the sound is and how its options differ (material, "
                          "spread, quality points); they listen to them.")
                       if heard.get("quick") else "" if heard.get("skipped") or not heard
                       else "Measured, not heard: the listen test below describes the result.")
                    + listened)

        if refused:   # every option rendered and measured: one that is hardly heard is fixed before the user hears it
            _hold_render(name, goal, draft, finish)   # kept: rounds that run out before the fix still load it
            return f"ERROR in {name}.py, rendering the options on the real sound: {refused} Nothing was loaded. {again}"
        _drop_held(name)
        return finish()

    @functools.wraps(send_buffer_process)
    def guarded(*args, **kwargs) -> str:
        """A failure of the tool itself said as the tool's, never as the file's: the model must not change a
        good file to get around it."""
        try:
            return send_buffer_process(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001
            import traceback
            where = traceback.extract_tb(exc.__traceback__)[-1]
            print(f"send_buffer_process failed:\n{traceback.format_exc()}", file=sys.stderr, flush=True)
            return (f"ERROR of bach-mcp itself, not of your file or arguments: {type(exc).__name__}: {exc} "
                    f"(in {os.path.basename(where.filename)} line {where.lineno}). Nothing was loaded. Do not change "
                    "the file to get around it and do not send again: stop and tell the user this error, word for word.")

    guarded.__doc__ = _DOC
    mcp.tool()(guarded)


def listen_in_max(bridge: Any, name: str, folder: str, request: Dict[str, Any], options: int = 1) -> Dict[str, Any]:
    """The listen test, asked of the instance's runner in Max through files only (the patch is not
    involved): the request into <folder>/.<name>.listen.json; the runner, which looks for it
    (max_runner's watch), writes .<name>.listening.json with its id at once (within ACK_SECONDS, or it
    is not there), then its answer into .<name>.listened.json. The three files are removed. {"ok":
    False, "max": True, "error"} when the runner does not answer; else its answer (runner.listen).
    bridge is not used: kept for the callers. options: the run's options, each rendered once (more time)."""
    asked = os.path.join(folder, f".{name}.listen.json")
    taken = os.path.join(folder, f".{name}.listening.json")
    answered = os.path.join(folder, f".{name}.listened.json")
    request_id = str(request["id"])

    def gone(*paths):
        for path in paths:
            try:
                os.remove(path)
            except OSError:
                pass

    def has_id(path: str) -> Optional[Dict[str, Any]]:
        try:
            with open(path, encoding="utf-8") as f:
                found = json.load(f)
        except (OSError, ValueError):
            return None
        return found if isinstance(found, dict) and str(found.get("id")) == request_id else None

    gone(taken, answered)
    os.makedirs(folder, exist_ok=True)
    with open(asked + ".tmp", "w", encoding="utf-8") as f:
        json.dump(request, f)
    os.replace(asked + ".tmp", asked)
    try:
        acked, start = False, time.monotonic()
        while True:
            answer = has_id(answered)
            if answer is not None:
                return answer
            if not acked and has_id(taken) is not None:
                acked, start = True, time.monotonic()
            waited = LISTEN_SECONDS + OPTION_SECONDS * max(0, int(options or 1) - 1)   # the worker's own limit grows so
            if time.monotonic() - start > (waited if acked else ACK_SECONDS):
                return {"ok": False, "max": True, "error":
                        f"Max's runner for {name} did not finish the listen test within {waited:.0f} s" if acked
                        else f"Max's runner for {name} did not answer (is the patch open, with its [bachmcp.python] "
                             "running?)"}
            time.sleep(LISTEN_POLL_SECONDS)
    finally:   # only this call's own files: a newer send's request and answers stay (2026-12-08: a call that
        # gave up dropped the next one's acknowledgement, which then waited ACK_SECONDS for nothing)
        scratch.drop(*[p for p in (asked, taken, answered) if has_id(p) is not None])


__all__ = ["register_buffer_process_tools", "static_check", "run_check", "serve_runner", "load_held_render", "BUFFER_PROCESS_TOOLS", "BUFFER_PROCESS_TYPES",
           "instance_settings", "negative_calls", "listen_in_max", "ALLOWED", "FORBIDDEN"]
