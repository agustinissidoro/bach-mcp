"""
runner.py
---------
Runs the code of buffer instances, offline: the samples Max holds in one bachmcp.shmbuffer~ go
through the instance's process(x, sr, p) and come back in a bachmcp.pshmbuffer~.

One runner renders: Max's own, in [bachmcp.python] (max_runner.py). send_buffer_process asks it
for the listen test (listen_request) and, once the file is saved, the sound that test made
becomes the first option of the batch (commit): a recipe is rendered once. It holds the
instance's settings and writes them to recipes/.settings/<name>.json (settings.write_settings),
where the hub and the tools read them. The hub keeps a runner of its own only to describe
sounds for its prompts (describe, prompt_analysis, set_goal): it renders nothing.

Each instance has a worker of its own (worker.py), a Python process started at its first run
and kept: imports and models are loaded once, and a crash or an endless loop never reaches the
runner. Its file is the playground's recipes/<name>.py, its panel recipes/<name>.json.

    load(name)                 recipes/<name>.py into its worker, nothing run; the kept values dropped
    run(name)                  run it now (after the last change, see below)
    set_param(name, key, words) a panel change: kept, then a run
    set_source / set_target    the bachmcp.shmbuffer~ it reads (default <name>-in) and the
                               bachmcp.pshmbuffer~ it writes (default <name>, the instance's own
                               name: one run is <name>.1, variations <name>.1 .. .N)
    loaded(name)               a new file: the values set before are dropped
    listen(name, file, spec)   the listen test of a file not yet loaded: checked on the test sound,
                               then run on the real source at its declared values, kept in the
                               worker (the target and Max get nothing), described next to the source
    listen_request(name, id)   the same for the request send_buffer_process wrote
                               (recipes/.history/.<name>.listen.json); the answer into
                               .<name>.listened.json
    commit(name)               after load: what the listen test made into the target as the first
                               option(s) of a batch, the others rendered after it. False when there
                               is nothing to commit (the caller runs the recipe instead)
    set_goal(name, text)       the prompt being answered: what CLAP measures the sound against
    set_setting(name, key, words)  a buffer setting (settings.py): sources, fx, fx_exclude, variations, variety;
                                   material_use / material_exclude, negative_prompt and style_reference are saved in
                                   recipes/<name>.json and come back when the recipe loads. Every change
                                   is written to recipes/.settings/<name>.json (publish)
    settings(name)             its BufferSettings
    prompt_analysis(name)      the description of its source (and of its result, once there is one)
                               that the hub adds to each prompt
    stop(name)                 the run in progress ends (its worker is killed)
    forget(name)               stop, and drop everything kept for it

The descriptions come from the worker (analysis.py, and listen.py's models when they are
downloaded: `models` is {"tagger": <path>, "clap": <path>, "pitch": <path>}).

Requests close together become one run: a slider drag runs the code at the last value, not at
every value it passed. A panel change waits until the panel has been still for quiet seconds
(QUIET_SECONDS) before the run starts; a run asked for directly (run, load) waits only settle. What comes out (send: the hub's _send):

    <name> processing
    <name> processed <ms> <frames> <channels> <sr>   (with variations > 1: the first one's, ms of all)
    <name> processed_variations <count>         before it, with variations > 1: <target>.1 .. .<count> are written

A run is a batch of options (the setting variations, 6 by default; 1: one sound): the same code
once for each, with p["variation"] one higher each time and its own material (audio_compose.material,
as varied as the setting variety), one at a time, each into its member as soon as it is made. A
change that comes while a batch renders ends it after the option in progress: the next run starts.
    <name> process_note <text>                  the result is silent, clips, had no sound in ...
    <name> process_error <text>
    <name> process_stopped

The space (space.py: the recipe's qualities and material roles), driven by the space view through
space(name, verb, words), Max's `call buffer_space <verb> ...`:

    open                       say the state (nothing rendered, nothing changed)
    point <quality> <pos> ...  the cursor moved there (positions 0..1; qualities not named stay):
                               the parameters its qualities move are set (said to the panel as
                               set <param> <value>) and it is rendered, unless it already was
    go <member>                back to a point rendered before: its values and its units, nothing run
    pin <role> <unit> ...      the units of a material role (12, freesound:12), chosen; rendered where the cursor stands
    unpin <role>               the role picks again by seed; rendered
    candidates <role> [<unit>] the role's candidates as points (the worker searches the database);
                               with a unit, the units inside it (a level down)
    more                       another batch where the cursor is: other options (other units, other
                               chances), the ones rendered there kept
    variations <n>             the options of each run (the setting variations), said in the state
    variety <0..1>             how varied their material is (the setting variety)
    clear                      forget the points rendered (the next one starts the set again)
    off                        back to the runs of a recipe without a space: a batch into .1 .. .N
    again <batch> <option>     a point of an earlier batch: its batch rendered again, the same
                               options exactly (the same values, units chosen and variations), that
                               option playing

A recipe whose .json has qualities or materials is in its space from its load, and so is any other
once the cursor has moved or a unit was chosen: every run (from the view or from the panel) is a
batch at a point of the space. The pshmbuffer holds that batch only: option k goes into <target>.k,
over the batch before (which stays in the trail as places, member 0 once overwritten, rendered again
with again); the first option plays (it becomes current), the others are there to be gone to (go).
Coming back to a point renders its last batch again, the same sounds; more gives new ones. What
comes out:

    <name> set <param> <value...>       to the panel: a value the space set
    <name> space state <path>           the state, as JSON in <playground>/recipes/.space/<name>.json:
                                        qualities, materials, params, point, pins, trail (each point
                                        rendered: member, point, pins, values, materials, edited,
                                        batch, option, options, variation), current (the member last
                                        rendered or gone to), rendering, batch (the one rendering:
                                        id, options, done), variations, variety, error, candidates
                                        ({role: {show, units, parent}})
"""

from __future__ import annotations

import contextlib
import json
import os
import queue
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from ..utilities.shmbuffer import NoShmBuffer, ShmBuffer
from . import space as qspace
from .settings import BufferSettings, write_settings

WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "worker.py")
TIMEOUT_SECONDS = 600.0
SETTLE_SECONDS = 0.05
QUIET_SECONDS = 0.4   # a panel change: the run waits until no change came for this long
POINTS = 240          # the points of the trail kept (as places: only the last batch is in memory)


def sound_models(audio: Any) -> Dict[str, str]:
    """What the worker needs of bachmcp.toml [audio] (config.AudioConfig): each model's folder and name."""
    out: Dict[str, str] = {}
    for kind in ("tagger", "clap", "pitch", "fx"):
        name = getattr(audio, f"{kind}_model", "").strip()
        if name:
            out[kind], out[f"{kind}_name"] = audio.model_path(name), name
    return out


def value(words: List[str]) -> Any:
    """A value as the panel sends it: one word or many (a list), numbers as numbers."""
    def one(w: str) -> Any:
        for kind in (int, float):
            try:
                return kind(w)
            except ValueError:
                pass
        return w

    out = [one(w) for w in words]
    return out[0] if len(out) == 1 else out


def _end(worker: subprocess.Popen) -> None:
    """Kill a worker and let go of its pipes (its reader thread closes stdout when it sees the end)."""
    worker.kill()
    try:
        worker.wait(5)
    except subprocess.TimeoutExpired:
        pass
    if worker.stdin:
        try:
            worker.stdin.close()
        except OSError:
            pass


@dataclass
class _Space:
    """An instance's space: where the cursor stands, the units chosen for its roles, the points
    rendered so far (each a member of the target) and the candidates last asked for."""
    on: bool = False
    point: Dict[str, float] = field(default_factory=dict)
    pins: Dict[str, List[Any]] = field(default_factory=dict)   # role -> unit keys (12, "freesound:12")
    trail: List[Dict[str, Any]] = field(default_factory=list)
    current: int = 0
    rendering: bool = False
    error: str = ""
    candidates: Dict[str, Any] = field(default_factory=dict)
    visits: int = 0
    more: bool = False                                       # the next run: new options, not the last ones here
    again: Dict[str, int] = field(default_factory=dict)      # the next run: an earlier batch again {"base", "option"}
    batches: int = 0                                         # the batches rendered so far (their ids)
    batch: Dict[str, Any] = field(default_factory=dict)      # the one rendering: {"id", "options", "done"}


def _full(spec: Dict[str, Any], values: Dict[str, Any]) -> Dict[str, Any]:
    """Every declared parameter at its value: the set ones, else the declared."""
    out = {k: (d.get("value") if isinstance(d, dict) else d) for k, d in (spec or {}).items()}
    out.update({k: v for k, v in values.items() if k in out})
    return out


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return abs(float(a) - float(b)) <= 1e-6 * max(1.0, abs(float(a)))
    return a == b


def _words(v: Any) -> List[Any]:
    return list(v) if isinstance(v, (list, tuple)) else [v]


def _unit_word(w: Any) -> Any:
    """A unit as Max says it: 12 (the instance's own database) or freesound:12 (another). ValueError else."""
    text = str(w).strip()
    name, colon, i = text.rpartition(":")
    if colon:
        if not name or "/" in name or not i.isdigit():
            raise ValueError(f"no unit {text}")
        return f"{name}:{int(i)}"
    return int(float(text))


def _variation(values: Dict[str, Any]) -> int:
    """The variation the panel sets (p["variation"]), else 1: the first option's."""
    try:
        return int(float(values.get("variation", 1)))
    except (TypeError, ValueError):
        return 1


def _here(sp: "_Space", values: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The points of the trail rendered with these values and the units chosen now."""
    return [e for e in sp.trail if e["pins"] == sp.pins and all(_same(values.get(k), v) for k, v in e["values"].items())]


@dataclass
class _Instance:
    source: str
    target: str
    values: Dict[str, Any] = field(default_factory=dict)
    wanted: bool = False
    quiet_at: float = 0.0        # time.monotonic() before which a panel change may still follow
    thread: Optional[threading.Thread] = None
    worker: Optional[subprocess.Popen] = None
    answers: "queue.Queue[Optional[str]]" = field(default_factory=queue.Queue)
    stopped: bool = False
    syncing: bool = False        # a listen test is running it, on a tool's thread
    has_result: bool = False     # a run wrote its target
    goal: str = ""
    settings: BufferSettings = field(default_factory=BufferSettings)
    asking: threading.Lock = field(default_factory=threading.Lock)  # one request at a time to its worker
    space: _Space = field(default_factory=_Space)
    rendered: Dict[int, Dict[str, Any]] = field(default_factory=dict)   # member -> {"request", "files", "materials"}: write
    loads: int = 0               # loads asked so far: a batch of an older file ends before its next option
    batching: threading.Lock = field(default_factory=threading.Lock)  # one batch at a time (the loop's, commit's, write's)
    busy: bool = False           # a batch holds batching: stop ends it whichever thread runs it


class ProcessRunner:
    """send: says a line (words); playground: the playground folder now ("" when none). owner: this
    runner holds the instances' settings and writes them for the others (Max's runner); the hub's
    (owner False) only describes sounds and writes nothing."""

    def __init__(self, send: Callable[..., None], playground: Callable[[], str],
                 python: str = sys.executable, timeout: float = TIMEOUT_SECONDS,
                 settle: float = SETTLE_SECONDS, quiet: float = QUIET_SECONDS, models: Optional[Dict[str, str]] = None,
                 analysis: bool = True, owner: bool = True) -> None:
        self.send, self.playground = send, playground
        self.python, self.timeout, self.settle, self.quiet = python, timeout, settle, quiet
        self.models, self.analysis, self.owner = dict(models or {}), analysis, owner
        self._lock = threading.Lock()
        self._saying = threading.Lock()   # one space state written and said at a time, in order
        self._instances: Dict[str, _Instance] = {}
        self._listens_taken: Dict[str, str] = {}   # the last listen request each instance took (answer_listens)
        self._listened: set = set()                 # instances with a listen test answered, not yet committed

    def _scope(self, instance: "_Instance") -> Dict[str, Any]:
        """What the worker gives audio_corpus.set_scope: the instance's databases, and the playground
        (where the default database is looked for)."""
        return {**instance.settings.scope(), "playground": self.playground() or ""}

    def _get(self, name: str) -> _Instance:
        """Call with the lock held."""
        if name not in self._instances:
            self._instances[name] = _Instance(f"{name}-in", name)  # the target: [bachmcp.pshmbuffer~ <name>]
        return self._instances[name]

    # ── What the hub asks ───────────────────────────────────────────── #

    def set_source(self, name: str, shm: str) -> None:
        with self._lock:
            self._get(name).source = shm
        self.publish(name)

    def set_target(self, name: str, shm: str) -> None:
        with self._lock:
            self._get(name).target = shm
        self.publish(name)

    def set_param(self, name: str, key: str, words: List[str]) -> None:
        with self._lock:
            instance = self._get(name)
            instance.values[key] = value(words)
            instance.quiet_at = time.monotonic() + self.quiet
        self.run(name)

    def load(self, name: str, keep_listen: bool = False) -> Dict[str, Any]:
        """recipes/<name>.py into the instance's worker, nothing run: the file is executed (its
        imports, what it loads at the top) and the panel's kept values are dropped, so the
        recipe starts at its declared values. {"ok": True}, or {"ok": False, "error", "line"}.
        A batch of the file before ends before its next option (whether this load succeeds or not).
        The worker drops a listen's result not yet committed, unless keep_listen (commit's load)."""
        root = self.playground()
        if not root:
            return {"ok": False, "error": "no playground: the patch sends set_playground <folder>"}
        file = os.path.join(root, "recipes", f"{name}.py")
        if not os.path.exists(file):
            return {"ok": False, "error": f"no recipes/{name}.py yet: prompt {name} for one"}
        with self._lock:
            instance = self._get(name)
            instance.loads += 1   # before the worker loads: an older batch never runs the new file
        answer = self._ask(instance, {"load": {"file": file, "keep_listen": bool(keep_listen)}})
        if answer is None:
            return {"ok": False, "error": "the worker ended"}
        if answer.get("ok"):  # only a file that loaded drops them: a failed load changes nothing
            space = self._new_space(name)
            about = self._recipe(name)
            lists = about.get("material_lists") if isinstance(about.get("material_lists"), dict) else {}
            with self._lock:
                instance.values.clear()
                instance.rendered.clear()   # write <member>: only what this recipe rendered
                instance.space = space   # a new recipe: its own space
                instance.settings.use = list(lists.get("use") or [])       # and its own lists and negative
                instance.settings.avoid = list(lists.get("exclude") or [])
                instance.settings.negative = str(about.get("negative_prompt") or "")
                instance.settings.reference = list(about.get("style_reference") or [])
            self.publish(name)
        return answer

    def publish(self, name: str) -> None:
        """The instance's settings into recipes/.settings/<name>.json, where the hub and the tools read
        them (settings.read_settings): what the model is told, what its checks refuse; with the
        memories it reads and writes, which the hub describes for each prompt (read_memories). Only
        the owner writes."""
        root = self.playground()
        if not self.owner:
            return
        with self._lock:
            instance = self._get(name)
            settings = BufferSettings.from_dict(instance.settings.as_dict())   # a copy, written unlocked
            memories = {"source": instance.source, "target": instance.target}
        try:
            write_settings(root, name, settings, memories)
        except OSError:
            pass

    def _new_space(self, name: str) -> _Space:
        """A recipe's space as it starts: on when its .json has qualities or materials (every run a
        batch at its point), at the qualities' own values."""
        about = self._recipe(name)
        try:
            qualities = qspace.qualities_of(about, about.get("params") or {})
            roles = qspace.materials_of(about)
        except qspace.SpaceError:
            return _Space()
        if not qualities and not roles:
            return _Space()
        return _Space(on=True, point=qspace.full_point(qualities, {}) if qualities else {})

    def loaded(self, name: str) -> None:
        with self._lock:
            instance = self._get(name)
            instance.values.clear()
            instance.space = _Space()

    def set_goal(self, name: str, text: str) -> None:
        with self._lock:
            self._get(name).goal = text

    def goal(self, name: str) -> str:
        """The prompt being answered (set_goal), "" when none."""
        with self._lock:
            return self._get(name).goal

    def set_setting(self, name: str, key: str, words: List[str]) -> Optional[str]:
        """One buffer setting (settings.py). None when set, else why not."""
        root = self.playground()
        with self._lock:
            settings = self._get(name).settings
            why = settings.set(key, words, root)
            lists = {"use": list(settings.use), "exclude": list(settings.avoid)}
            negative = settings.negative
            reference = list(settings.reference)
        if why is None and key in ("material_use", "material_exclude", "negative_prompt", "style_reference"):
            self._save_with_recipe(name, lists, negative, reference)
        if why is None:
            self.publish(name)
        return why

    def _save_with_recipe(self, name: str, lists: Dict[str, List[Any]], negative: str,
                          reference: Optional[List[Any]] = None) -> None:
        """The material_use / material_exclude lists ("material_lists"), the negative prompt
        ("negative_prompt") and the style reference ("style_reference") into recipes/<name>.json, so that they come back with the recipe (load) and
        survive a new version of it (the .json's other keys are kept). Empty: the key goes."""
        root = self.playground()
        if not root:
            return
        folder = os.path.join(root, "recipes")
        path = os.path.join(folder, f"{name}.json")
        about = self._recipe(name)
        before = dict(about)
        if lists["use"] or lists["exclude"]:
            about["material_lists"] = {k: v for k, v in lists.items() if v}
        else:
            about.pop("material_lists", None)
        if negative:
            about["negative_prompt"] = negative
        else:
            about.pop("negative_prompt", None)
        if reference:
            about["style_reference"] = list(reference)
        else:
            about.pop("style_reference", None)
        if about == before:
            return
        os.makedirs(folder, exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(about, f, indent=1)
        os.replace(path + ".tmp", path)

    def settings(self, name: str) -> BufferSettings:
        with self._lock:
            return self._get(name).settings

    def prompt_settings(self, name: str) -> str:
        """What the hub adds to a prompt of this instance about its settings ("" at the defaults)."""
        return self.settings(name).prompt_block()

    def describe(self, name: str, which: str = "source") -> Optional[Dict[str, Any]]:
        """The worker's description of the instance's source or target memory (None: the worker ended)."""
        with self._lock:
            instance = self._get(name)
            shm = instance.source if which == "source" else f"{instance.target}.1"  # the first result
            request = {"shm": shm, "title": "SOURCE" if which == "source" else "RESULT",
                       "goal": instance.goal, "models": self.models}
        answer = self._ask(instance, {"describe": request})
        return answer if answer and answer.get("ok") else None

    def references(self, name: str, names: List[str]) -> str:
        """The REFERENCES block for a prompt of this instance: the buffer_reference instances of the patch,
        each in a few lines, from their analysis in the instance's worker ("" when there are none)."""
        if not names:
            return ""
        if not self.analysis:   # sound analysis off: named only
            return ("REFERENCES (buffer_reference instances; read them with audio_reference.reference(\"<name>\")): "
                    + ", ".join(names))
        with self._lock:
            instance = self._get(name)
            request = {"names": list(names), "scope": self._scope(instance)}
        answer = self._ask(instance, {"references": request})
        if not answer or not answer.get("ok"):
            said = (answer or {}).get("error") or "the worker ended"
            return "REFERENCES: " + ", ".join(names) + f" (not described: {said})"
        return answer.get("text") or ""

    def prompt_analysis(self, name: str) -> str:
        """What the hub adds to a prompt of this instance: its source described, and its result
        when there is one: written by a run here, or by Max's own runner (bachmcp.python), so
        whenever <target>.1 exists. "" when analysis is off."""
        if not self.analysis:
            return ""
        blocks = []
        with self._lock:
            instance = self._get(name)
            has_result, first = instance.has_result, f"{instance.target}.1"
        if not has_result:
            try:
                ShmBuffer(first).close()
                has_result = True
            except (NoShmBuffer, ValueError):
                pass
        for which in ("source", "target") if has_result else ("source",):
            found = self.describe(name, which)
            if found:
                blocks.append(found["text"])
        if not blocks:
            return ""
        return ("[Bach's analysis of the sound, made for you: the user did not write it]\n" + "\n\n".join(blocks))

    def listen(self, name: str, file: str, spec: Dict[str, Any], materials: Optional[Dict[str, Any]] = None,
               qualities: Optional[Dict[str, Any]] = None, goal: Optional[str] = None,
               check: bool = True, seed: Optional[int] = None) -> Dict[str, Any]:
        """The listen test of a file not yet loaded, in the instance's worker, with the instance's
        settings: with check, first on the test sound at its declared values and the ends of its
        sliders; then its process on the real source at its declared values (a new file starts
        there; the values kept for the loaded one stay), described next to the source. Nothing
        reaches the target or Max until commit. materials: its material roles (None: its .json's);
        qualities: each is also rendered at both ends, and what the measures do between them is said
        ("qualities": one line each); goal: the prompt's words (None: set_goal's); seed: the
        recipe's own (send_buffer_process draws it; None: its .json's).
        {"ok": False, "error", "line"} when it fails ("stage": "check" on the test sound);
        {"ok": True, "skipped": why} with no sound."""
        with self._lock:
            instance = self._get(name)
            instance.stopped, instance.syncing = False, True
            if goal is not None:
                instance.goal = goal
            request = {"file": file, "spec": spec, "values": {}, "source": instance.source,
                       "scope": self._scope(instance), "check": bool(check),
                       "batch_options": instance.settings.variations, "batch_variety": instance.settings.variety,
                       "target": instance.target, "goal": instance.goal, "models": self.models if self.analysis else {}}
            if materials is not None:
                request["materials"] = materials
            if seed is not None:
                request["seed"] = seed
            if qualities:
                request["qualities"] = qualities
        try:
            answer = self._ask(instance, {"listen": request})
        finally:
            with self._lock:
                instance.syncing = False
        if answer is None:
            return {"ok": False, "error": "stopped before it finished (buffer_process_stop)" if instance.stopped
                    else "the worker ended"}
        return answer

    def listen_paths(self, name: str) -> tuple:
        """(the request send_buffer_process writes, the answer listen_request writes), in recipes/.history."""
        folder = os.path.join(self.playground() or "", "recipes", ".history")
        return os.path.join(folder, f".{name}.listen.json"), os.path.join(folder, f".{name}.listened.json")

    def listening_path(self, name: str) -> str:
        """Where answer_listens says it took a request ({"id"}), at once: the tool waits for it."""
        return os.path.join(self.playground() or "", "recipes", ".history", f".{name}.listening.json")

    def answer_listens(self, name: str) -> bool:
        """A listen request send_buffer_process wrote and nobody took yet: taken (.<name>.listening.json
        with its id, at once), run by listen_request, its answer written. No message from Max is
        needed: the runner looks for the request itself (max_runner polls this). True when it ran one."""
        if not self.playground():
            return False
        asked, _ = self.listen_paths(name)
        try:
            with open(asked, encoding="utf-8") as f:
                request_id = str(json.load(f).get("id", ""))
        except (OSError, ValueError, AttributeError):
            return False
        if not request_id or self._listens_taken.get(name) == request_id:
            return False
        self._listens_taken[name] = request_id
        taken = self.listening_path(name)
        with open(taken + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"id": request_id}, f)
        os.replace(taken + ".tmp", taken)
        self.listen_request(name, request_id)
        return True

    def has_listened(self, name: str) -> bool:
        """A listen test answered well and not yet committed (or forgotten): the next load + run of the
        file commits it instead of rendering its first option again."""
        with self._lock:
            return name in self._listened

    def listen_request(self, name: str, request_id: str = "") -> Dict[str, Any]:
        """The listen test send_buffer_process asks for: its request (recipes/.history/.<name>.listen.json:
        {"id", "file", "spec", "materials", "qualities", "goal", "seed"}) run by listen, the answer with the
        request's id into .<name>.listened.json (written whole, then moved into place). Returns it."""
        asked, answered = self.listen_paths(name)
        try:
            with open(asked, encoding="utf-8") as f:
                request = json.load(f)
            if not isinstance(request, dict) or not request.get("file"):
                raise ValueError("no file in it")
        except (OSError, ValueError) as exc:
            answer: Dict[str, Any] = {"ok": False, "error": f"no listen request for {name} ({exc})"}
        else:
            if request_id and str(request.get("id", "")) != str(request_id):
                answer = {"ok": False, "error": f"the listen request is {request.get('id')}, not {request_id}"}
            else:
                try:
                    answer = self.listen(name, request["file"], request.get("spec") or {}, request.get("materials"),
                                         request.get("qualities") or None, request.get("goal"),
                                         seed=request.get("seed"))
                except Exception as exc:  # noqa: BLE001 — said in the answer: the tool is waiting for it
                    answer = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        answer = {**answer, "id": str(request_id or "")}
        with self._lock:
            if answer.get("ok"):
                self._listened.add(name)
            else:
                self._listened.discard(name)
        if self.playground():
            os.makedirs(os.path.dirname(answered), exist_ok=True)
            with open(answered + ".tmp", "w", encoding="utf-8") as f:
                json.dump(answer, f, default=str)
            os.replace(answered + ".tmp", answered)
        return answer

    def commit(self, name: str) -> bool:
        """After load: what the listen test made into the target as the first option of a batch (and
        the options its material check made, when they are this batch's), the other options rendered
        after them, all said to Max as a run is. Nothing is rendered twice. False, with nothing done,
        when there is nothing to commit: nothing listened to, the file is not the one listened to, or
        the panel moved since the load; the caller runs the recipe instead."""
        root = self.playground()
        with self._lock:
            self._listened.discard(name)   # one commit per listen test, whatever comes of it
        if not root:
            return False
        with self._lock:
            instance = self._get(name)
            refused = bool(instance.values)   # not the declared values the listen test used
            instance.stopped = False
            loads = instance.loads
        if refused:
            self._ask(instance, {"forget": {}})   # the listened sound is not this run's: dropped
            return False
        with self._batch(instance):   # an older batch ends first (the load ended it); a newer run waits
            with self._lock:
                target = instance.target
                variations, variety = instance.settings.variations, instance.settings.variety
                request = {"source": instance.source, "target": target, "values": {}, "scope": self._scope(instance)}
            answer = self._ask(instance, {"commit": {"target": target, "file": os.path.join(root, "recipes", f"{name}.py"),
                                                    "options": variations, "variety": variety}},
                               guard=lambda: instance.loads != loads)
            if answer is None:   # stopped (nothing to run instead), or the worker ended
                return bool(instance.stopped)
            if answer.get("superseded"):   # a newer load came: its own flow runs it
                return True
            if not answer.get("ok") or not answer.get("members"):
                return False
            self._run_once(name, instance, request, made=list(answer["members"]))
        return True

    @contextlib.contextmanager
    def _batch(self, instance: _Instance):
        """One batch at a time per instance, marked busy (stop ends it, whichever thread runs it)."""
        with instance.batching:
            with self._lock:
                instance.busy = True
            try:
                yield
            finally:
                with self._lock:
                    instance.busy = False

    def run(self, name: str) -> None:
        with self._lock:
            instance = self._get(name)
            instance.wanted = True
            instance.stopped = False
            if instance.thread is None:
                instance.thread = threading.Thread(target=self._loop, args=(name, instance),
                                                   name=f"bach-process-{name}", daemon=True)
                instance.thread.start()

    def stop(self, name: str) -> None:
        """End the run in progress. An idle worker is kept, with what it holds (its loaded
        models, the result of a listen test not yet committed)."""
        with self._lock:
            instance = self._instances.get(name)
            if instance is None:
                return
            instance.wanted = False
            running = instance.thread is not None or instance.syncing or instance.busy
            instance.stopped = running
            worker = instance.worker if running else None
            if running:
                instance.worker = None
        if worker is not None:
            _end(worker)

    def forget(self, name: str) -> None:
        """Stop it and end its worker, busy or not."""
        self.stop(name)
        with self._lock:
            instance = self._instances.pop(name, None)
            worker = instance.worker if instance else None
        if worker is not None:
            _end(worker)

    def close(self) -> None:
        for name in list(self._instances):
            self.forget(name)

    # ── Running ─────────────────────────────────────────────────────── #

    def _loop(self, name: str, instance: _Instance) -> None:
        while True:
            time.sleep(self.settle)
            while True:  # a slider still moving: wait until it has been still for quiet seconds
                with self._lock:
                    left = instance.quiet_at - time.monotonic()
                if left <= 0:
                    break
                time.sleep(left)
            with self._lock:
                if not instance.wanted:
                    instance.thread = None
                    return
            # wanted stays set while a batch of another thread (commit's) runs: it sees itself
            # superseded and ends after its option in progress; then this one starts
            with self._batch(instance):
                with self._lock:
                    if not instance.wanted:   # stopped meanwhile
                        continue
                    instance.wanted = False
                    request = {"source": instance.source, "target": instance.target, "values": dict(instance.values),
                               "scope": self._scope(instance)}
                self._run_once(name, instance, request)

    def _run_once(self, name: str, instance: _Instance, request: Dict[str, Any],
                  made: Optional[List[Dict[str, Any]]] = None) -> Optional[Dict[str, Any]]:
        """One run, a batch of options (the setting variations), said to Max; returns the worker's answer
        for the first option (None: stopped or ended before it). made: the answers of options 1 .. m that
        are in the target already (commit: the listen test's sound and its material check's options),
        taken as they are, not rendered again; the others are rendered after them. A batch ends early
        when a newer run waits or a new file was loaded."""
        made = list(made or [])
        root = self.playground()
        if not root:
            self.send(name, "process_error", "no playground: the patch sends set_playground <folder>")
            return {"ok": False, "error": "no playground"}
        file = os.path.join(root, "recipes", f"{name}.py")
        if not os.path.exists(file):
            self.send(name, "process_error", f"no recipes/{name}.py yet: prompt {name} for one")
            return {"ok": False, "error": f"no recipes/{name}.py"}
        about = self._recipe(name)
        spec: Dict[str, Any] = about.get("params") or {}
        request.update(file=file, spec=spec)
        with self._lock:
            count, variety = instance.settings.variations, instance.settings.variety
            loads = instance.loads
            sp = instance.space
            space, point, pins, batch = sp.on, {}, {}, 0
            values = _full(spec, request.get("values") or {})
            base = _variation(values)
            want, earlier, option_pins = 1, None, {}
            if space:
                here = _here(sp, values)
                again, sp.again = dict(sp.again), {}   # taken by this batch: one asked while it renders waits for the next
                if again:         # an earlier batch, again
                    base, want, earlier = again["base"], int(again.get("option", 1)), again.get("batch")
                elif here and sp.more:   # new options here: the variations after every one heard here
                    base = max(int(e.get("variation", base)) for e in here) + 1
                elif here:        # back here: the last batch here again, the same sounds
                    last = max(here, key=lambda e: int(e.get("batch", 0)))
                    base = int(last.get("variation", base)) - int(last.get("option", 1)) + 1
                    earlier = last.get("batch")
                sp.more = False
                point, pins = dict(sp.point), {k: list(v) for k, v in sp.pins.items()}
                if earlier is not None:   # that batch exactly: its size, its variety, each option's units
                    entries = [e for e in sp.trail if e.get("batch") == earlier]
                    if entries:
                        count = int(entries[0].get("options") or count)
                        variety = float(entries[0].get("variety", variety))
                        option_pins = {int(e.get("option", 1)): {**{r: list(u) for r, u in (e.get("materials") or {}).items()},
                                                                  **pins} for e in entries}
                members, fresh = list(range(1, count + 1)), False
                request["pins"] = pins
                sp.batches += 1
                batch = sp.batches
                sp.rendering, sp.batch = True, {"id": batch, "options": len(members), "done": 0, "want": want}
            else:
                members, fresh = list(range(1, count + 1)), True
        if space:
            self._space_said(name)
        self.send(name, "processing")

        def stale() -> bool:     # a new file was loaded (or is loading): this batch ends here
            return instance.loads != loads

        def newer() -> bool:     # a newer run waits, or a stop came
            return stale() or self._superseded(instance)

        first: Optional[Dict[str, Any]] = None
        done, total = 0, 0.0
        failed: Optional[Dict[str, Any]] = None
        error: Optional[str] = None
        for k, member in enumerate(members, 1):
            ready = made[k - 1] if k <= len(made) else None   # in the target already: taken as it is
            if ready is None and (stale() or (k > 1 and self._superseded(instance))):
                break
            option = {**request, "member": member, "fresh": fresh and k == 1, "size": len(members) if space else 0,
                      "option": k, "options": len(members),
                      "variety": variety, "base": base, "variation": base + k - 1, "manifest": k == 1}
            if k in option_pins:
                option["pins"] = option_pins[k]
            # checked again once the worker is ours: a load or a newer run may have come while waiting for it
            answer = ready if ready is not None else self._ask(instance, {"run": option}, guard=newer if k > 1 else stale)
            if answer is not None and answer.get("superseded"):
                break
            if answer is None or not answer.get("ok"):
                if answer is not None:
                    where = f"line {answer['line']}: " if answer.get("line") else ""
                    error = where + answer.get("error", "it failed")
                    self.send(name, "process_error", (f"option {k}: " if k > 1 else "") + error)
                failed = answer if answer is not None else {"ok": False, "stopped": True}
                break
            if ready is None and stale():   # made by the file before, while the new one loaded: not this recipe's
                break
            done += 1
            total += float(answer.get("ms") or 0)
            with self._lock:
                instance.rendered[member] = {"request": dict(option), "files": list(answer.get("files") or []),
                                             "materials": answer.get("materials") or {}}
            if first is None:
                first = answer
                with self._lock:
                    instance.has_result = True
            if space:
                self._space_rendered(name, instance, sp, about, option, point, pins, answer, last=k == len(members))
            for note in answer.get("warnings") or []:
                self.send(name, "process_note", (f"option {k}: " if len(members) > 1 else "") + note)
        if space and done < len(members):   # ended early or failed: nothing renders any more
            with self._lock:
                mine = instance.space is sp
                if mine:
                    sp.rendering, sp.batch = False, {}
            if mine:
                self._space_said(name, error=error)
        if instance.stopped and done < len(members) and (failed is None or failed.get("stopped")):
            self.send(name, "process_stopped")   # killed mid-option, or ended by the stop before the next one
        if first is None:
            return None if failed is None or failed.get("stopped") else failed
        if len(members) > 1:   # what was rendered is in the target, whatever ended the batch
            self.send(name, "processed_variations", done)
        self.send(name, "processed", round(total), first["frames"], first["channels"], first["sr"])
        return first

    # ── Writing a result to a file ───────────────────────────────────── #

    def write(self, name: str, member: int = 1) -> None:
        """write <member>: make <target>.<member> ready to be written to a file, then say
        <name> write_buffer <member> (the patch writes it through the pshmbuffer). When it was made
        from Freesound previews, their originals are fetched (into <playground>/freesound/) and the
        member is rendered again, the same option with the same units, reading the originals: the
        member then holds that, and stays so. On a thread: Max is not held up."""
        threading.Thread(target=self._write, args=(name, int(member)), name=f"bach-write-{name}",
                         daemon=True).start()

    def _write(self, name: str, member: int) -> None:
        from bach_mcp.audio_processing.freesound import FreesoundError, is_preview, original_for
        from bach_mcp.config import ConfigError, load_config
        with self._lock:
            instance = self._get(name)
            record = instance.rendered.get(member)
        root = self.playground()
        previews = sorted({f for f in (record or {}).get("files", []) if root and is_preview(f, root)})
        if not previews:   # nothing from Freesound previews (or not rendered here): as it is
            self.send(name, "write_buffer", member)
            return
        self.send(name, "process_note", f"write {member}: {len(previews)} Freesound original"
                  f"{'s' if len(previews) > 1 else ''}, then rendered again")
        try:
            audio = load_config().audio
            originals = {p: original_for(p, root, audio) for p in previews}
        except (ConfigError, FreesoundError, OSError, ValueError) as exc:
            self.send(name, "process_error", f"write {member}: no original from Freesound ({exc}); not written")
            return
        request = {**record["request"], "member": member, "fresh": False, "size": 0, "manifest": False,
                   "originals": originals, "scope": self._scope(instance)}
        if record.get("materials"):
            request["pins"] = record["materials"]   # the same units, whatever the database got since
        self.send(name, "processing")
        with self._batch(instance):   # never inside a batch rendering: after it
            answer = self._ask(instance, {"run": request})
        if not answer or not answer.get("ok"):
            self.send(name, "process_error", f"write {member}: " + (answer or {}).get("error", "the worker ended"))
            return
        with self._lock:
            instance.rendered[member] = {**record, "files": list(answer.get("files") or []), "originals": originals}
        self.send(name, "processed", round(float(answer.get("ms") or 0)), answer["frames"], answer["channels"], answer["sr"])
        self.send(name, "write_buffer", member)

    def _superseded(self, instance: _Instance) -> bool:
        with self._lock:
            return instance.wanted or instance.stopped

    # ── The space (space.py) ────────────────────────────────────────── #

    def _recipe(self, name: str) -> Dict[str, Any]:
        """recipes/<name>.json ({} when there is none or it is not JSON)."""
        root = self.playground()
        try:
            with open(os.path.join(root, "recipes", f"{name}.json"), encoding="utf-8") as f:
                about = json.load(f)
            return about if isinstance(about, dict) else {}
        except (OSError, ValueError, TypeError):
            return {}

    def _spaces(self, name: str):
        """(params, qualities, material roles) of the recipe, checked (SpaceError when they are wrong)."""
        about = self._recipe(name)
        params = about.get("params") or {}
        return params, qspace.qualities_of(about, params), qspace.materials_of(about)

    def space(self, name: str, verb: str, words: List[str]) -> None:
        """A message of the space view: see the docstring. What is wrong is said in the state."""
        verbs = {"open": self._space_open, "point": self._space_point, "go": self._space_go,
                 "pin": self._space_pin, "unpin": self._space_unpin, "candidates": self._space_candidates,
                 "clear": self._space_clear, "off": self._space_off, "again": self._space_again,
                 "more": self._space_more, "variations": self._space_setting, "variety": self._space_setting}
        if verb not in verbs:
            self._space_said(name, error=f"space: no verb {verb} ({' '.join(verbs)})")
            return
        try:
            if verbs[verb] == self._space_setting:
                words = [verb, *words]
            verbs[verb](name, [str(w) for w in words])
        except (qspace.SpaceError, ValueError, KeyError, IndexError) as exc:
            self._space_said(name, error=f"{verb}: {exc.args[0] if exc.args else exc}")

    def _space_open(self, name: str, words: List[str]) -> None:
        self._spaces(name)
        self._space_said(name, error="")

    def _space_point(self, name: str, words: List[str]) -> None:
        params, qualities, _ = self._spaces(name)
        if not qualities:
            raise ValueError("the recipe has no qualities")
        if len(words) % 2:
            raise ValueError("quality position pairs")
        given = {words[i]: min(1.0, max(0.0, float(words[i + 1]))) for i in range(0, len(words), 2)}
        with self._lock:
            instance = self._get(name)
            sp = instance.space
            point = qspace.full_point(qualities, {**{k: v for k, v in sp.point.items() if k in qualities}, **given})
            moved = qspace.values_at(qualities, params, point)
            instance.values.update(moved)
            sp.point, sp.on, sp.error = point, True, ""
        for key, v in moved.items():
            self.send(name, "set", key, *_words(v))
        self._space_render(name)

    def _space_go(self, name: str, words: List[str]) -> None:
        member = int(words[0])
        with self._lock:
            instance = self._get(name)
            sp = instance.space
            entry = next((e for e in sp.trail if e["member"] == member), None)
            if entry is None:
                raise ValueError(f"no point rendered in member {member}")
            instance.values = dict(entry["values"])
            sp.point, sp.pins = dict(entry["point"]), {k: list(v) for k, v in entry["pins"].items()}
            sp.visits += 1
            entry["visit"], sp.current, sp.error = sp.visits, member, ""
            values = dict(entry["values"])
        for key, v in values.items():
            self.send(name, "set", key, *_words(v))
        self._space_said(name)

    def _space_pin(self, name: str, words: List[str]) -> None:
        _, _, roles = self._spaces(name)
        if not words or words[0] not in roles:
            raise ValueError(f"pin <role> <unit> ...: a role of the recipe ({', '.join(roles) or 'none'})")
        try:
            units = [_unit_word(w) for w in words[1:]]
        except ValueError:
            raise ValueError("pin <role> <unit> ...: unit ids (12) or <database>:<id> (freesound:12)") from None
        if not units:
            raise ValueError("pin <role> <unit> ...: which units")
        with self._lock:
            sp = self._get(name).space
            sp.pins[words[0]], sp.on, sp.error = units, True, ""
        self._space_render(name)

    def _space_unpin(self, name: str, words: List[str]) -> None:
        with self._lock:
            sp = self._get(name).space
            sp.pins.pop(words[0] if words else "", None)
            sp.on, sp.error = True, ""
        self._space_render(name)

    def _space_candidates(self, name: str, words: List[str]) -> None:
        """The worker searches (on a thread: the database may take a moment); said in the state."""
        _, _, roles = self._spaces(name)
        if not words or words[0] not in roles:
            raise ValueError(f"candidates <role>: a role of the recipe ({', '.join(roles) or 'none'})")
        role, parent = words[0], (_unit_word(words[1]) if len(words) > 1 else None)
        root = self.playground()
        with self._lock:
            instance = self._get(name)
            request = {"file": os.path.join(root, "recipes", f"{name}.py"), "role": role, "parent": parent,
                       "scope": self._scope(instance)}

        def work():
            answer = self._ask(instance, {"candidates": request}) or {"ok": False, "error": "the worker ended"}
            with self._lock:
                if answer.get("ok"):
                    instance.space.candidates[role] = {k: answer[k] for k in ("show", "units", "parent")}
            self._space_said(name, error="" if answer.get("ok") else f"candidates {role}: {answer.get('error')}")
        threading.Thread(target=work, name=f"bach-candidates-{name}", daemon=True).start()

    def _space_clear(self, name: str, words: List[str]) -> None:
        with self._lock:
            sp = self._get(name).space
            sp.trail, sp.current, sp.error = [], 0, ""
        self._space_said(name)

    def _space_off(self, name: str, words: List[str]) -> None:
        with self._lock:
            sp = self._get(name).space
            sp.on, sp.trail, sp.current, sp.pins, sp.error = False, [], 0, {}, ""
        self._space_said(name)

    def _space_again(self, name: str, words: List[str]) -> None:
        """again <batch> <option>: the point of an earlier batch, its batch rendered again (go, when it
        is still the one in memory)."""
        batch, option = int(float(words[0])), int(float(words[1])) if len(words) > 1 else 1
        with self._lock:
            instance = self._get(name)
            sp = instance.space
            entry = next((e for e in sp.trail if int(e.get("batch", 0)) == batch and int(e.get("option", 1)) == option), None)
            if entry is None:
                raise ValueError(f"no option {option} of batch {batch} in the trail")
            member = entry["member"]
            instance.values = dict(entry["values"])
            sp.point, sp.pins = dict(entry["point"]), {k: list(v) for k, v in entry["pins"].items()}
            sp.on, sp.error = True, ""
            if member:
                sp.visits += 1
                entry["visit"], sp.current = sp.visits, member
            else:
                sp.again = {"base": int(entry.get("variation", 1)) - option + 1, "option": option, "batch": batch}
            values = dict(entry["values"])
        for key, v in values.items():
            self.send(name, "set", key, *_words(v))
        if member:
            self._space_said(name)
        else:
            self.run(name)

    def _space_more(self, name: str, words: List[str]) -> None:
        """Another batch where the cursor stands (_run_once takes the variations after the ones there)."""
        with self._lock:
            instance = self._get(name)
            sp = instance.space
            if not sp.on:
                about = self._recipe(name)
                qualities = qspace.qualities_of(about, about.get("params") or {})
                sp.point = sp.point or (qspace.full_point(qualities, {}) if qualities else {})
            sp.on, sp.more, sp.error = True, True, ""
        self.run(name)

    def _space_setting(self, name: str, words: List[str]) -> None:
        """variations <n> | variety <v>: the buffer setting, said in the state."""
        problem = self.set_setting(name, words[0], words[1:])
        self._space_said(name, error=problem or "")

    def _space_render(self, name: str) -> None:
        """The point where the cursor stands: gone to when it was rendered already (the same values,
        the same units: the first option of the last batch there), else run."""
        spec = self._recipe(name).get("params") or {}
        with self._lock:
            instance = self._get(name)
            sp = instance.space
            here = [e for e in _here(sp, _full(spec, instance.values)) if e["member"]]   # in memory
            entry = min(here, key=lambda e: (-int(e.get("batch", 0)), int(e.get("option", 1)))) if here else None
            if entry is not None:
                sp.visits += 1
                entry["visit"], sp.current = sp.visits, entry["member"]
        if entry is not None:
            self._space_said(name)
        else:
            self.run(name)

    def _space_rendered(self, name: str, instance: _Instance, sp: _Space, about: Dict[str, Any], request: Dict[str, Any],
                        point: Dict[str, float], pins: Dict[str, List[int]], answer: Dict[str, Any],
                        last: bool = True) -> None:
        """An option rendered: into the trail of sp, the space its batch began in (none, when a new
        recipe has replaced it since); the option the batch was asked to play becomes current (the
        first, or again's)."""
        params = about.get("params") or {}
        values = _full(params, request.get("values") or {})
        try:
            owned = qspace.values_at(qspace.qualities_of(about, params), params, point) if point else {}
        except qspace.SpaceError:
            owned = {}
        edited = [k for k, v in owned.items() if not _same(values.get(k), v)]   # moved off the qualities (the panel)
        member = int(answer.get("member") or request["member"])
        with self._lock:
            if instance.space is not sp:
                return
            if request.get("fresh"):
                sp.trail = []
            for e in sp.trail:   # what this member held before: a place now, no sound
                if e["member"] == member:
                    e["member"] = 0
            sp.trail = sp.trail[-(POINTS - 1):]
            sp.visits += 1
            option = int(request.get("option") or 1)
            want = int(sp.batch.get("want", 1)) if sp.batch else 1
            variation = request.get("variation")
            sp.trail.append({"member": member, "point": point, "pins": pins, "values": values,
                             "materials": answer.get("materials") or {}, "edited": edited, "visit": sp.visits,
                             "ms": round(answer["frames"] * 1000.0 / float(answer["sr"])) if answer.get("sr") else 0,
                             "batch": sp.batch.get("id", sp.batches), "option": option,
                             "options": int(request.get("options") or 1),
                             "variety": float(request.get("variety", 1.0)),
                             "variation": int(variation) if variation is not None else _variation(values)})
            if option == want or not sp.current:
                sp.current = member
            if sp.batch:
                sp.batch["done"] = option
            if last:
                sp.batch = {}
            sp.rendering, sp.error = not last, ""
        self._space_said(name)

    def _space_said(self, name: str, error: Optional[str] = None) -> None:
        """The state into <playground>/recipes/.space/<name>.json, then: <name> space state <path>."""
        with self._saying:
            self._space_say(name, error)

    def _space_say(self, name: str, error: Optional[str] = None) -> None:
        root = self.playground()
        if not root:
            return
        about = self._recipe(name)
        params = about.get("params") or {}
        try:
            qualities, roles, problem = qspace.qualities_of(about, params), qspace.materials_of(about), ""
        except qspace.SpaceError as exc:
            qualities, roles, problem = {}, {}, str(exc)
        with self._lock:
            instance = self._get(name)
            sp = instance.space
            if error is not None:
                sp.error = error
            state = {"name": name, "target": instance.target, "on": sp.on, "description": about.get("description", ""),
                     "params": params, "qualities": qualities, "materials": roles,
                     "point": dict(sp.point) or {q: d["value"] for q, d in qualities.items()},
                     "pins": {k: list(v) for k, v in sp.pins.items()}, "current": sp.current,
                     "rendering": sp.rendering, "error": sp.error or problem,
                     "batch": dict(sp.batch), "variations": instance.settings.variations,
                     "variety": instance.settings.variety,
                     "trail": [dict(e) for e in sp.trail], "candidates": dict(sp.candidates)}
        folder = os.path.join(root, "recipes", ".space")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"{name}.json")
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(state, f, default=str)
        os.replace(path + ".tmp", path)
        self.send(name, "space", "state", path)

    def _ask(self, instance: _Instance, request: Dict[str, Any],
             guard: Optional[Callable[[], bool]] = None) -> Optional[Dict[str, Any]]:
        """Send a request to the instance's worker (started if needed) and wait for its answer.
        None when the worker ended (stopped, crashed or past the timeout): it is started again next time.
        guard: asked once the worker is free for this request; True: not sent, {"ok": False, "superseded": True}."""
        with instance.asking:
            if guard is not None and guard():
                return {"ok": False, "superseded": True}
            return self._ask_now(instance, request)

    def _ask_now(self, instance: _Instance, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        with self._lock:
            worker = instance.worker
            if worker is None or worker.poll() is not None:
                worker = subprocess.Popen([self.python, WORKER], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                          text=True, bufsize=1)
                instance.worker, instance.answers = worker, queue.Queue()
                answers = instance.answers
                threading.Thread(target=self._read, args=(worker, answers), daemon=True).start()
            answers = instance.answers
        try:
            worker.stdin.write(json.dumps(request) + "\n")
            worker.stdin.flush()
        except (BrokenPipeError, OSError):
            return None
        try:
            text = answers.get(timeout=self.timeout)
        except queue.Empty:
            _end(worker)
            with self._lock:
                instance.worker = None
            return {"ok": False, "error": f"it did not finish within {self.timeout:.0f} s"}
        if text is None:
            with self._lock:
                if instance.worker is worker:
                    instance.worker = None
            if instance.stopped:
                return None
            return {"ok": False, "error": "the worker ended (a crash in a library?)"}
        try:
            return json.loads(text)
        except ValueError:
            return {"ok": False, "error": f"the worker answered {text[:200]!r}"}

    @staticmethod
    def _read(worker: subprocess.Popen, answers: "queue.Queue[Optional[str]]") -> None:
        try:
            for text in worker.stdout:
                if text.strip():
                    answers.put(text)
        except (OSError, ValueError):
            pass
        finally:
            worker.stdout.close()
            answers.put(None)


__all__ = ["ProcessRunner", "sound_models", "value", "WORKER"]
