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
    (recipes/.history/.<name>.listen.json); the runner looks for it, takes it at once
    (.<name>.listening.json) and writes its answer (.<name>.listened.json).

    There it runs on a two-second test sound, at its declared values and at both ends of every
    slider (a file that reads the sound database: every slider low, then every slider high), then
    on the real source with the instance's settings (its databases, lists, negative prompt, style
    reference), and its result is described next to the source. The target gets nothing yet; a
    failure anywhere refuses the file.
Only a file that passes replaces the previous version (kept in recipes/.history). Then:

    <name> load_buffer_process <name>.json                  to Max: the panel's file

and the patch loads and runs it as it always did: the runner keeps the sound the listen test made
and that run puts it into <target>.1 as it is, then renders the other options. Nothing is rendered twice, and what the
model read is what the user hears first.

The instance's settings are its runner's: it writes them to recipes/.settings/<name>.json
(settings.write_settings) and they are read here (instance_settings) for the checks, the
freesound tool and, in the hub, for what each prompt says.

Two files for the instance, in the playground's recipes/ folder:

    <name>.py     the code as the model wrote it
    <name>.json   {"description", "params"}: the panel, in the same spec as an algorithm's;
                  "qualities" and "materials" when the model sends them (space.py: the space view's
                  axes, the roles material() reads); and, when the recipe has them, "spread" and
                  "prompt" (recompose.py's); "seed", the recipe's own, drawn at each send (with p's
                  seed and variation its chances: another recipe, other sounds). What the model does
                  not send again is kept: "spread" only for the parameters still declared,
                  "qualities" only while the params are the same and they fit them, "materials"
                  only the roles the code still names

Qualities sent are checked against the params (space.qualities_of), roles against what the code
asks (material(p, "<role>") must name a role); the listen test then renders each quality at both
ends and says what the measures do between them. When the code takes material roles, the listen
test also renders it with materials far apart (worker.material_check) and says how much of their
difference the results keep; and it says when option 2 of a run is the same sound as option 1
(worker.options_check).
"""

from __future__ import annotations

import ast
import difflib
import functools
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Protocol, Set, Union

from mcp.server.fastmcp import FastMCP

from ..audio_processing import space
from ..audio_processing.analysis import clap_scale
from ..audio_processing.runner import TIMEOUT_SECONDS, WORKER
from ..audio_processing.settings import BufferSettings, read_settings
from ..bridge.max import MaxBridge
from ..bridge.protocol import line, words
from .session import NoTarget, target

BUFFER_PROCESS_TOOLS = ("send_buffer_process",)
BUFFER_PROCESS_TYPES = ("buffer",)

ALLOWED = ("numpy", "scipy", "math", "cmath", "random", "itertools", "functools", "collections", "statistics",
           "dataclasses", "typing", "audio_core", "audio_treat", "audio_corpus", "audio_compose", "audio_reference",
           "pedalboard", "sklearn", "librosa", "soundfile")
FORBIDDEN = ("open", "exec", "eval", "compile", "__import__", "input", "breakpoint", "globals", "locals", "vars")
CHECK_TIMEOUT_SECONDS = 120.0
ACK_SECONDS = 15.0                           # Max's runner takes the request at once, or it is not there
LISTEN_POLL_SECONDS = 0.1                    # how often the answer files are looked for
LISTEN_SECONDS = TIMEOUT_SECONDS + 60.0      # its worker gives up after TIMEOUT_SECONDS, and answers


# ── The hub, when there is one: the prompt being answered ────────────── #

class Runner(Protocol):
    def goal(self, name: str) -> str: ...


_runner: Optional[Runner] = None


def serve_runner(runner: Optional[Runner]) -> None:
    """The hub's runner (it knows the prompt being answered: goal); None: no hub."""
    global _runner
    _runner = runner


# ── Checks ───────────────────────────────────────────────────────────── #

def instance_settings(name: str, playground: str = "") -> BufferSettings:
    """The buffer settings of the instance, as its runner in Max last wrote them
    (recipes/.settings/<name>.json); the defaults before it has, or without a playground."""
    return read_settings(playground, name)


def _settings_refusal(tree: ast.AST, settings: BufferSettings) -> Optional[Dict[str, Any]]:
    """What the instance's settings forbid in the file: an excluded audio_treat function, the
    sound database when it is not a source."""
    refused = settings.refused_fx()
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


def _not_in_library(module: str, name: str) -> str:
    """Why module.name is not there, and where it is."""
    other = "audio_core" if module == "audio_treat" else "audio_treat"
    short = {"audio_core": "ac", "audio_treat": "at"}
    if name in library_names(other):
        return f"{module} has no {name}: it is {other}'s ({short[other]}.{name})"
    if name in library_names("Sound"):
        return (f"{module} has no {name}: it is a method of a Sound (s.{name}(...); audio_compose.source(x, sr) "
                "makes one of samples)")
    near = difflib.get_close_matches(name, sorted(library_names(module) | library_names(other)), n=2)
    return f"{module} has no {name}" + (f" (did you mean {' or '.join(near)}?)" if near else "")


def _unknown_library_call(tree: ast.AST) -> Optional[Dict[str, Any]]:
    """A name of audio_core or audio_treat the file uses that the module does not have."""
    alias: Dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name in ("audio_core", "audio_treat"):
                    alias[a.asname or a.name] = a.name
        elif isinstance(node, ast.ImportFrom) and node.module in ("audio_core", "audio_treat"):
            for a in node.names:
                if a.name != "*" and library_names(node.module) and a.name not in library_names(node.module):
                    return {"line": node.lineno, "error": _not_in_library(node.module, a.name)}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in alias
                and isinstance(node.ctx, ast.Load)):
            module = alias[node.value.id]
            if library_names(module) and node.attr not in library_names(module):
                return {"line": node.lineno, "error": _not_in_library(module, node.attr)}
    return None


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


def static_check(code: str, declared: Set[str], settings: Optional[BufferSettings] = None,
                 roles: Optional[Set[str]] = None) -> Dict[str, Any]:
    """{"ok": True, "description": ...} or {"ok": False, "error": ..., "line": ...}.
    settings: the instance's (settings.py); p["variation"] may always be read. roles: the material
    roles of its .json (None: not checked); each material(p, "<role>") must name one."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return {"ok": False, "error": f"SyntaxError: {exc.msg}", "line": exc.lineno}
    first = code.lstrip().splitlines()[0] if code.strip() else ""
    if not first.startswith("#") or not first.lstrip("#").strip():
        return {"ok": False, "error": "the file opens with a # comment: what it does, in one line of plain words", "line": 1}
    description = first.lstrip("#").strip()

    fn = next((node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "process"), None)
    if fn is None:
        return {"ok": False, "error": "the file defines no top-level function process(x, sr, p)"}
    args = fn.args.posonlyargs + fn.args.args
    if len(args) < 3:
        return {"ok": False, "error": "process takes three arguments: (x, sr, p)", "line": fn.lineno}
    p = args[2].arg

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if isinstance(node, ast.ImportFrom) and node.level:
                return {"ok": False, "error": "no relative imports", "line": node.lineno}
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for name in names:
                if name.split(".")[0] not in ALLOWED:
                    return {"ok": False, "line": node.lineno,
                            "error": f"import {name}: only {', '.join(ALLOWED)} may be imported"}
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN:
            return {"ok": False, "error": f"{node.id} is not allowed in a process file", "line": node.lineno}
        elif isinstance(node, ast.ExceptHandler) and all(
                isinstance(b, ast.Pass) or (isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant)) for b in node.body):
            return {"ok": False, "line": node.lineno, "error": "an except that only passes hides the failure: the listen "
                    "test then measures a sound without that step and never says why. Let it raise (the error comes "
                    "back with its line), or do something in its place (another treatment, another material)"}
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__") and node.attr not in ("__name__", "__doc__"):
            return {"ok": False, "error": f"{node.attr} is not allowed in a process file", "line": node.lineno}
    unknown = _unknown_library_call(tree)
    if unknown:
        return {"ok": False, **unknown}

    for node in ast.walk(fn):
        key = None
        if (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == p
                and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str)):
            key = node.slice.value
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get"
              and isinstance(node.func.value, ast.Name) and node.func.value.id == p and node.args
              and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
            key = node.args[0].value
        if key is not None and key not in declared and key != "variation":
            return {"ok": False, "line": node.lineno,
                    "error": f"{p}[{key!r}] is read but not declared in params"}
    refused = _settings_refusal(tree, settings) if settings is not None else None
    if refused:
        return {"ok": False, **refused}
    asked = _roles_asked(tree)
    if asked and settings is not None and not settings.database and not settings.freesound:
        return {"ok": False, "line": asked[0][1], "error": "material() reads the sound databases, and none (neither the "
                "user's nor Freesound's) is among this instance's soundfile_sources"}
    if roles is not None:
        for role, where in asked:
            if role not in roles:
                return {"ok": False, "line": where, "error": f'material(p, "{role}"): no such role in materials '
                        f"(it has: {', '.join(sorted(roles)) or 'none'}); declare it in materials"}
    return {"ok": True, "description": description}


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
    return params


_DOC = """ONLY for a buffer instance: offline processing of a recorded sound, as a Python file.
        Never for notes or a score (write_score), an algorithm that makes notes (send_algorithm),
        or real-time sound in gen~ (send_gen); any other instance refuses it.
        The code runs on the sound in the instance's memory in Max and the result goes back
        there. It is checked, listened to on that sound, and only then loaded; `params` become
        a panel in Max, and each change there runs it again.

        code: the whole file. It opens with a # comment: what it does, in one line of plain
          words (shown above its panel). It defines `process(x, sr, p)`: x the samples, a numpy
          float32 array of shape (frames, channels); sr the sampling rate; p the parameters by
          name. It returns the samples, any length and number of channels, or (samples, sr).
          It may import numpy, scipy, pedalboard, sklearn, librosa, soundfile, math, random,
          and `audio_core` (ac.ms, ac.mono, ac.stft/istft, ac.normalize, ac.fade, ac.pad, ac.mix; and
          curves, values that move over time, which any amount of a treatment takes: ac.curve, ac.lfo,
          ac.drift, ac.follow).
          Load heavy things (models, impulse responses) at the top of the file: it stays loaded.
          It may also make sound from the user's sound database, with or without x: `audio_corpus`
          (find sounds by words, by descriptors, by likeness), `audio_treat` (stretch, pitch,
          formants, cross-synthesis, layers, freeze, grains, filters, echoes, resonators,
          rooms ...) and `audio_compose` (Sounds
          that keep their sources, a Canvas to place them on; return the Canvas or a Sound).
          Then x may be empty: the file runs all the same.
          `audio_reference` reads the patch's references (the prompt's REFERENCES: a sound or a group
          of sounds the user holds in Max): reference("<name>").sound(sr) / .sounds(sr) / .first(sr) /
          .last(sr), and .corpus(), its analysis with the database's find(); a material role takes
          from one with "from": ["<name>"]. Only when the prompt names one.
        params: the panel, one entry for each parameter the code reads, with its starting value:
          {"mix": {"type": "slider", "range": [0, 1], "value": 0.3},
           "size_ms": {"type": "slider", "range": [10, 2000], "value": 400, "unit": "ms"},
           "freeze": {"type": "toggle", "value": false},
           "mode": {"type": "menu", "options": ["up", "down"], "value": "up"}}
        qualities: optional, the space the user navigates (a 3D view beside the panel): meanings of
          the sound found in the request, each moving several params together, never one effect
          alone (the shape; the content is yours):
          {"<a quality>": {"ends": ["<what 0 sounds like>", "<what 1 sounds like>"], "show": "z", "value": 0.3,
                           "moves": {"<a param>": [[0, <value>], [1, <value>]],
                                     "<a frequency param>": [[0, <high>], [0.5, <lower>], [1, <lowest>]]}}}
          moves: breakpoints [position 0..1, value] for params it declares; a param belongs to one
          quality. show: x, y, z, size, colour or shape. Sent again, they replace the old ones; not
          sent, the old ones stay only while the params are the same.
        materials: optional, the roles the code takes its sounds by, as audio_corpus.find's
          arguments: {"<role>": {"text": "<one sound, as a caption>", "level": "attack",
          "where": {"duration_ms": [<shortest>, <longest>]}, "per_file": 2, "limit": 30}}; the code
          calls audio_compose.material(p, "<role>") (one unit) or material(p, "<role>", 12) (a list),
          and the user browses and chooses the candidates. Not sent: the old roles the code still names stay.
          A role may say which layer it feeds: "layer": "<a layer>".
        layers: optional but usual, the layers this sound is made of, which depend entirely on the sound
          (a hit may be three, a dense texture seven), each said as it sounds alone:
          {"<a layer>": {"text": "<what it sounds like alone, as a caption>", "description": "<its part>"}};
          the code places each layer's sounds on canvas.layer("<a layer>") (its own chain with
          layer.master). The listen test measures each layer alone: its share, its register, what the
          mix loses without it, and how close it is to its text, as found and as treated.
          Not sent: the old layers the code still names stay.
        spread: optional, what else changes from one option of a run to the next besides the
          material: {"<a slider>": [<low>, <high>]} (each option another value), {"<a menu>":
          ["<choice>", "<choice>"]} (each option the next choice: another way to the sound), {"<a
          toggle>": [false, true]}. Option 1 keeps the panel's values; never a parameter a quality moves.
        The answer describes the result next to the source (levels, spectrum, a text spectrogram,
        what it sounds like, how close to the prompt), and what each quality does between its
        ends: call again only if that shows the result missed what was asked.
        """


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
                kept[key] = {k: v for k, v in kept[key].items() if k in named or k.split("/")[-1] in named}
                if not kept[key]:
                    del kept[key]
    if "qualities" in kept:
        before = old.get("params") if isinstance(old.get("params"), dict) else {}
        try:
            if set(before) != set(declared):
                raise space.SpaceError("other parameters: another recipe")
            space.qualities_of(kept, declared)
        except space.SpaceError:
            if dropped is not None and isinstance(kept["qualities"], dict):
                dropped.extend(str(q) for q in kept["qualities"])
            del kept["qualities"]
    return kept


def register_buffer_process_tools(mcp: FastMCP, bridge: MaxBridge, python: str = sys.executable) -> None:
    """Register send_buffer_process on `mcp`. python: what runs the check (the hub's own Python)."""

    def send_buffer_process(code: str, params: Union[Dict[str, Any], str, None] = None,
                            qualities: Union[Dict[str, Any], str, None] = None,
                            materials: Union[Dict[str, Any], str, None] = None,
                            layers: Union[Dict[str, Any], str, None] = None,
                            spread: Union[Dict[str, Any], str, None] = None) -> str:
        try:
            t = target()
        except NoTarget as exc:
            return f"ERROR: {exc}. Nothing was loaded."
        if t.type not in BUFFER_PROCESS_TYPES:
            return (f"ERROR: {t.name} is a {t.type} instance. send_buffer_process is for a buffer instance "
                    "(offline audio in Python). Nothing was loaded.")
        if not (code or "").strip():
            return "ERROR: code is empty. Send the whole Python file. Nothing was loaded."
        try:
            declared = _params(params)
            new_qualities, new_materials = _object(qualities, "qualities"), _object(materials, "materials")
            new_layers, new_spread = _object(layers, "layers"), _object(spread, "spread")
        except ValueError as exc:
            return f"ERROR: {exc}. Nothing was loaded."

        name = t.name
        settings = instance_settings(name, t.playground)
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
                space.spread_of(kept, declared)
            except space.SpaceError:
                left_spread = list(kept.pop("spread"))
                left.append(f"the spread of the previous version ({', '.join(left_spread)}) was dropped: it no longer "
                            "fits the parameters and qualities. Send spread again if the options should differ by more "
                            "than their material")
        try:
            roles = space.materials_of(kept)
            qualities_kept = space.qualities_of(kept, declared)
            layers_kept = space.layers_of(kept)
            spread_kept = space.spread_of(kept, declared)
        except space.SpaceError as exc:
            return f"ERROR: {exc}. Nothing was loaded. Fix it and call send_buffer_process again."
        if layers_kept:
            kept["layers"] = layers_kept
        text = code.rstrip() + "\n"
        found = static_check(text, set(declared), settings, set(roles))
        again = "Fix this and call send_buffer_process again with the whole file and its params."
        negative = negative_said(settings)
        if negative:
            again += f"\n{negative}"
        if not found["ok"]:
            where = f"{name}.py" + (f" line {found['line']}" if found.get("line") else "")
            return f"ERROR in {where}: {found['error']}. Nothing was loaded. {again}"

        folder = t.processes
        history = os.path.join(folder, ".history")
        os.makedirs(history, exist_ok=True)
        draft = os.path.join(history, f".{name}.draft.py")
        with open(draft, "w", encoding="utf-8") as f:
            f.write(text)
        seed = secrets.randbelow(999_999) + 1   # the recipe's own: another recipe never repeats this one's chances
        request = {"id": str(time.time_ns() % 1_000_000_000), "file": draft, "spec": declared, "materials": roles,
                   "qualities": qualities_kept, "layers": layers_kept, "spread": spread_kept,
                   "goal": _runner.goal(name) if _runner is not None else "", "seed": seed}
        heard = listen_in_max(bridge, name, history, request)
        if not heard.get("ok"):
            os.remove(draft)
            if heard.get("max"):   # not the code's fault: Max's runner is not there, or gave up
                return f"ERROR: {heard['error']}. Nothing was loaded: the recipe is checked and listened to in Max."
            where = f"{name}.py" + (f" line {heard['line']}" if heard.get("line") else "")
            on = "" if heard.get("stage") == "check" else ", on the real sound (the listen test)"
            return f"ERROR in {where}{on}: {heard.get('error')}. Nothing was loaded. {again}"
        result = heard.get("checked") or {}

        final = t.process_file
        if os.path.exists(final):
            with open(final, encoding="utf-8") as f:
                previous = f.read()
            if previous != text:
                shutil.copy2(final, os.path.join(history, f"{name}-{time.strftime('%Y%m%d-%H%M%S')}.py"))
        os.replace(draft, final)
        # what the runner wrote into the .json while the listen test ran (the user's lists, negative prompt,
        # style reference ...) is read again: only what this call decides comes from before the test
        ours = ("qualities", "materials", "layers", "spread")
        now = {k: v for k, v in _kept(panel, declared, text).items() if k not in ours}
        about = {"description": found["description"], "params": declared, **now,
                 **{k: kept[k] for k in ours if k in kept}, "seed": seed}
        with open(panel + ".tmp", "w", encoding="utf-8") as f:
            json.dump(about, f, indent=1)
        os.replace(panel + ".tmp", panel)

        bridge.flush()
        status = (f"and sent to Max ({name})" if bridge.send(line(name, "load_buffer_process", f"{name}.json"))
                  else "but Max could not be reached (is the patch open?)")
        listened = ""
        if heard.get("skipped"):
            listened = f"\nNot listened to: {heard['skipped']}. It runs when Max fills the source."
        elif heard:
            in_max = ("Max plays this very sound as the first option (it is not rendered again); "
                      "the other options are rendered after it")
            changes = list(heard.get("changes") or [])
            before = (heard.get("before") or {}).get("similarity")
            if before is not None and heard.get("similarity") is not None:
                changes.append(f"prompt match (CLAP) {before:.2f} -> {heard['similarity']:.2f}")
            notes_heard = "".join(f"\nNote: {w}." for w in heard.get("warnings") or [])
            made = heard.get("made_of")
            made_of = (f"\nMade of {made['sounds']} sounds placed, from {made['units']} units of {made['files']} files "
                       f"of the database (recipes/{name}.manifest.json lists them once Max has run it)." if made else "")
            ends = heard.get("qualities") or []
            layered = "\n".join(x for x in (heard.get("selection_line"), heard.get("layers_line")) if x)
            check = (heard.get("materials_check") or {}).get("line")
            options = heard.get("options_check")
            listened = (f"\n\nListen test on the real sound: {heard['frames']} frames, {heard['channels']} ch at "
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
                    "declares other parameters. Send qualities again to give it a space"] + left[len(left_qualities):]
        notes = "".join(f"Note: {w}.\n" for w in list(result.get("warnings") or [])
                        + negative_calls(text, settings) + left)
        names = ", ".join(declared) or "(none)"
        spaces = ""
        if qualities_kept:
            spaces += f"Qualities (the space view): {', '.join(qualities_kept)}\n"
        if layers_kept:
            spaces += f"Layers (each measured alone in the listen test): {', '.join(layers_kept)}\n"
        if roles:
            spaces += f"Material roles (browsed and chosen in the space view): {', '.join(roles)}\n"
        if spread_kept:
            spaces += f"Spread over a run's options besides the material: {', '.join(spread_kept)}\n"
        runs = f"{result['runs']} runs" if result.get("runs") else "Runs"
        return (f"OK. Saved as recipes/{name}.py {status}.\n"
                f'Shown above its panel: "{found["description"]}"\n'
                f"Parameters (now a panel in Max): {names}\n{spaces}"
                f"Checked: {runs} on a two-second stereo test sound at 48000 Hz (declared values and "
                f"both ends of every slider).\n{notes}" + (f"{negative}\n" if negative else "") +
                f"Measured, not heard: the listen test below describes the result.{listened}")

    send_buffer_process.__doc__ = _DOC
    mcp.tool()(send_buffer_process)


def listen_in_max(bridge: Any, name: str, history: str, request: Dict[str, Any]) -> Dict[str, Any]:
    """The listen test, asked of the instance's runner in Max through files only (the patch is not
    involved): the request into <history>/.<name>.listen.json; the runner, which looks for it
    (max_runner's watch), writes .<name>.listening.json with its id at once (within ACK_SECONDS, or it
    is not there), then its answer into .<name>.listened.json. The three files are removed. {"ok":
    False, "max": True, "error"} when the runner does not answer; else its answer (runner.listen).
    bridge is not used: kept for the callers."""
    asked = os.path.join(history, f".{name}.listen.json")
    taken = os.path.join(history, f".{name}.listening.json")
    answered = os.path.join(history, f".{name}.listened.json")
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
            if time.monotonic() - start > (LISTEN_SECONDS if acked else ACK_SECONDS):
                return {"ok": False, "max": True, "error":
                        f"Max's runner for {name} did not finish the listen test within {LISTEN_SECONDS:.0f} s" if acked
                        else f"Max's runner for {name} did not answer (is the patch open, with its [bachmcp.python] "
                             "running?)"}
            time.sleep(LISTEN_POLL_SECONDS)
    finally:
        gone(asked, taken, answered)


__all__ = ["register_buffer_process_tools", "static_check", "run_check", "serve_runner", "BUFFER_PROCESS_TOOLS", "BUFFER_PROCESS_TYPES",
           "instance_settings", "negative_calls", "listen_in_max", "ALLOWED", "FORBIDDEN"]
