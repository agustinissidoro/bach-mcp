"""
runner.py
---------
Runs the code of buffer instances, offline: the samples Max holds in one bachmcp.shmbuffer~ go
through the instance's process(x, sr, p) and come back in a bachmcp.pshmbuffer~.

One runner renders: Max's own, in [bachmcp.python] (max_runner.py). send_buffer_process asks it
for the listen test (listen_request) and, once the file is saved, the sound that test made
becomes the first option of the batch (commit): a recipe is rendered once. It holds the
instance's settings in memory and publishes them in shared memory (settings.publish_settings),
where the hub and the tools read them: no file. The hub keeps a runner of its own only to describe
sounds for its prompts (describe, prompt_analysis, set_goal): it renders nothing.

Each instance has a worker of its own (worker.py), a Python process started at its first run
and kept: imports and models are loaded once, and a crash or an endless loop never reaches the
runner. Its file is the playground's recipes/<name>.py, its panel recipes/<name>.json.

    load(name)                 recipes/<name>.py into its worker, nothing run; the kept values dropped
    run(name)                  run it now (after the last change, see below)
    set_param(name, key, words) a panel change: kept, then a run
    set_source / set_target    the bachmcp.shmbuffer~ it reads (default <name>-in) and the
                               bachmcp.pshmbuffer~ it writes (default <name>, the instance's own
                               name: one run is <name>.1, variations <name>.1 .. .N); a
                               bachmcp.shmbuffer~ as the target holds one sound: one option a run
    loaded(name)               a new file: the values set before are dropped
    listen(name, file, spec)   the listen test of a file not yet loaded: checked on the test sound,
                               then run on the real source at its declared values, kept in the
                               worker (the target and Max get nothing), described next to the source
    listen_request(name, id)   the same for the request send_buffer_process wrote
                               (.<name>.listen.json in the scratch folder); the answer into
                               .<name>.listened.json
    commit(name)               after load: what the listen test made into the target as the first
                               option(s) of a batch, the others rendered after it. False when there
                               is nothing to commit (the caller runs the recipe instead)
    set_goal(name, text)       the prompt being answered: what CLAP measures the sound against
    set_setting(name, key, words)  a buffer setting (settings.py): sources, fx, fx_exclude, variations, variety;
                                   material_exclude, negative_prompt and style_reference are saved in
                                   recipes/<name>.json and come back when the recipe loads. Every change
                                   is published (publish)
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

Parallel options and exploring (the setting explore, 1 by default): a batch renders
explore x variations versions: option 1 at the panel's values first, into <target>.1 at once, then the
others in parallel worker processes (helpers, besides the instance's own: the strong cores less two, within
half the memory, MOST_SLOTS in all; BACH_MCP_WORKERS lowers it, 1: one option after another below). With
explore 1 every version is an option, kept in its order; above it, explore.choose keeps the variations - 1
most different from option 1 and from each other (the silent and those furthest from the words dropped),
and they are placed into .2 .. The helpers take the instance's own worker's auditions (share_out). A change
that comes meanwhile ends it.

A run is a batch of options (the setting variations, 6 by default; 1: one sound): the same code
once for each, with p["variation"] one higher each time and its own material (audio_compose.material,
as varied as the setting variety), one at a time, each into its member as soon as it is made. A
change that comes while a batch renders ends it after the option in progress: the next run starts.
    <name> process_note <text>                  the result is silent, clips, had no sound in ...
    <name> buffer_state <dictionary>            after each option and each panel verb: what the panel shows
                                                (_state_said), a Max dictionary, no file
    <name> process_error <text>
    <name> process_stopped

The panel's own verbs (a buffer's tabs), Max's `call buffer_panel <verb> ...`, panel(name, verb, words):

    open                       say the state (nothing rendered, nothing changed)
    run                        a batch now (after a choice in the use only tab)
    candidate <n>|all          the candidate (option) chosen: a change is then for it alone
    candidates <role> [<unit>] the role's candidates (the worker searches the database); with a unit,
                               the units inside it (a level down); with free last, every sound the role
                               could take, its use_only layer left aside
    pin <role> <unit> ...      the units of a material role (12, freesound:12), chosen; the next run takes them
    unpin <role>               the role picks again by seed
    solo <layer> [<member>]    that layer of an option alone, as it is processed, rendered into the
                               bachmcp.pshmbuffer~ <name>.solo (member 1)
"""

from __future__ import annotations

import contextlib
import json
import os
import queue
import re
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from ..utilities import scratch
from ..utilities.shmbuffer import NoShmBuffer, ShmBuffer, is_plain
from ..utilities.shmdict import NoShmDict, ShmDict
from . import overview as overview_file
from . import recipe_spec
from . import outside
from .settings import BufferSettings, publish_settings, retire_settings

WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "worker.py")
TIMEOUT_SECONDS = 600.0
OPTION_SECONDS = 300.0   # a listen that renders a batch: this much more for each option after the first
STALE_LISTEN_SECONDS = 30.0   # a listen request is taken within the tool's ACK_SECONDS (15 s) or not at all
SETTLE_SECONDS = 0.05
QUIET_SECONDS = 0.4   # a panel change: the run waits until no change came for this long
LOAD_RUN_WAIT_SECONDS = 1.0   # the run on a patch's load waits so long for the panel's values and settings
MOST_SLOTS = 6        # an explored run: at most so many worker processes at once (the instance's own included);
                      # 16 measured 2026-12-04 (60 versions in 112 s) took 32 GB: too much beside Max
SPARE_CORES = 2       # ... left to Max's audio and the rest
WORKER_GB = 2.0       # ... each worker's memory before any is measured (2026-12-04: 31.8 GB for 16 on a 24 s recipe)
MEMORY_SHARE = 0.5    # every worker together within this part of the computer's memory: a batch renders on as many
                      # as the recipe's measured peak (each answer's memory_gb) lets fit, and each worker is stopped
                      # past its share of it (2026-12-08: 4 workers at ~8 GB each and 40% of the memory allowed each,
                      # ~90 GB in all on a 48 GB computer)
MEMORY_BUDGET_GB = 12.0   # ... and never more than this in all (his rule 2026-12-08: audio needs no more)
MEMORY_MARGIN = 1.25  # ... a recipe's next run may take that much more than its last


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


EXTENSION_MARKS = os.path.join(os.path.expanduser("~/Library/Caches/bach-mcp"), "extensions")   # = audio_ext.CACHE_DIR


def _end(worker: subprocess.Popen) -> None:
    """Kill a worker and let go of its pipes (its reader thread closes stdout when it sees the end). Ended on
    purpose (a stop, a time limit, a helper no longer needed): the marks of the extension calls it was inside go
    with it, so no extension is quarantined for it (2026-12-13: the vowelizer was, after a stopped run); a worker
    that ends by itself (a crash) still leaves them. An extension past its own TIMEOUT_S quarantines itself."""
    def drop_marks() -> None:
        try:
            prefix = f"running-{worker.pid}-"
            for f in os.listdir(EXTENSION_MARKS):
                if f.startswith(prefix) and f.endswith(".json"):
                    os.remove(os.path.join(EXTENSION_MARKS, f))
        except OSError:
            pass
    worker.send_signal(signal.SIGSTOP)   # held still: no new mark, and its marks go while its pid still lives (a worker
    drop_marks()                         # starting meanwhile quarantines the marks of dead pids only: audio_ext)
    worker.kill()
    try:
        worker.wait(5)
    except subprocess.TimeoutExpired:
        pass
    drop_marks()
    if worker.stdin:
        try:
            worker.stdin.close()
        except OSError:
            pass


def _full(spec: Dict[str, Any], values: Dict[str, Any]) -> Dict[str, Any]:
    """Every declared parameter at its value: the set ones, else the declared."""
    out = {k: (d.get("value") if isinstance(d, dict) else d) for k, d in (spec or {}).items()}
    out.update({k: v for k, v in values.items() if k in out})
    return out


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


def _plain_state(v: Any) -> Any:
    """For a Max dictionary: no None and no number that is not finite (their keys left out)."""
    if isinstance(v, dict):
        return {str(k): _plain_state(x) for k, x in v.items() if x is not None and not (isinstance(x, float) and x != x)}
    if isinstance(v, (list, tuple)):
        return [_plain_state(x) for x in v if x is not None and not (isinstance(x, float) and x != x)]
    if isinstance(v, bool):
        return int(v)
    if v is None or isinstance(v, (str, int, float)):
        return v
    return str(v)


def instance_masks(name: str) -> Dict[str, Any]:
    """The instance's masks: what [bachmcp.shmdict <name>] holds ({<mask>: its JSON}, as [bachmcp.mask.1d] /
    [bachmcp.mask.2d] send it), read when a run starts. {} when there is none (no such shmdict, a name too
    long for one, or an empty one). Not checked here: the worker says what a wrong one gets wrong."""
    try:
        found = ShmDict(name).read()
    except (NoShmDict, ValueError, OSError):
        return {}
    return {str(k): {**v, "name": str(k)} if isinstance(v, dict) else v for k, v in (found or {}).items()}


def recipe_masks(name: str, playground: Optional[str]) -> Dict[str, Any]:
    """The masks a run of the instance uses: they travel with its recipe, under "masks" in recipes/<name>.json
    (kept across new versions, as the .json's other keys are). Masks sent to [bachmcp.shmdict <name>] are the
    new ones: when they differ from the recipe's, they replace them there. Nothing in the shmdict (a patch just
    reopened, the box not sent): the recipe's own. {} when neither has any."""
    sent = instance_masks(name)
    path = os.path.join(playground, "recipes", f"{name}.json") if playground else ""
    try:
        with open(path, encoding="utf-8") as f:
            about = json.load(f)
        if not isinstance(about, dict):
            about = None
    except (OSError, ValueError, TypeError):
        about = None
    stored = about.get("masks") if about is not None and isinstance(about.get("masks"), dict) else {}
    if not sent:
        return stored
    if about is not None and sent != stored:   # a recipe there: the masks sent become its own
        about["masks"] = sent
        try:
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(about, f, indent=1)
            os.replace(path + ".tmp", path)
        except OSError:
            pass
    return sent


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
    prompts: int = 0          # prompts started (set_goal): a draft of sends belongs to one of them
    name: str = ""               # the instance's name (its masks: [bachmcp.shmdict <name>])
    prompt_open: bool = False    # the hub is answering a prompt for it (set_goal .. end_prompt)
    sent: bool = False           # that prompt's send_buffer_process already answered OK: no second one
    held_load: bool = False      # its recipe reaches Max when the answer ends, not before
    settings: BufferSettings = field(default_factory=BufferSettings)
    asking: threading.Lock = field(default_factory=threading.Lock)  # one request at a time to its worker
    pins: Dict[str, List[Any]] = field(default_factory=dict)       # material role -> unit keys chosen in the panel
    candidates: Dict[str, Any] = field(default_factory=dict)       # material role -> the candidates last asked for
    error: str = ""                                                # what a panel verb said was wrong
    shown: Dict[str, int] = field(default_factory=dict)            # the last batch to hear: {"seq", "option", "play"}
    solo: Dict[str, Any] = field(default_factory=dict)             # the last layer rendered alone: {"seq", "layer", ...}
    rendered: Dict[int, Dict[str, Any]] = field(default_factory=dict)   # member -> {"request", "files", "materials"}: write
    loads: int = 0               # loads asked so far: a batch of an older file ends before its next option
    batching: threading.Lock = field(default_factory=threading.Lock)  # one batch at a time (the loop's, commit's, write's)
    busy: bool = False           # a batch holds batching: stop ends it whichever thread runs it
    batch_said: Dict[str, Any] = field(default_factory=dict)     # the batch the panel's tabs show: options, done, rendering
    helpers: List["_Instance"] = field(default_factory=list)      # more workers, for an explored batch (_slots)
    helper: bool = False         # this is one of them
    share_of: int = 1            # a helper: how many workers its batch renders on (its share of the memory budget)
    shared_mark: Optional[tuple] = None   # (loads, base, versions) whose auditions the helpers were given
    # the listen test's options 2 .., rendered at once on the helpers and kept in their pools until commit
    # places them: {"token", "file", "options": {k: (helper, answer)}} (_listen_at_once)
    listened_at_once: Dict[str, Any] = field(default_factory=dict)
    focus: int = 0               # the candidate (option) the panel has chosen: a change is for it alone (0: all)
    focus_dirty: bool = False    # its values changed: render that one again
    focus_thread: Optional[threading.Thread] = None
    focus_seq: int = 0           # candidates rendered again alone so far (the panel plays it when it changes)
    auto: bool = False           # auto_dump 1: a panel change runs; 0 (default): kept until a run (bang)
    silent: bool = False         # the batch running was asked not to play (the run on a patch's load)
    held: set = field(default_factory=set)   # the parameters the user moved on the panel (not those a patch's load
    #                                          brings back): every option of a batch keeps them (worker: "held")

    def first(self) -> str:
        """The memory of the first result: <target>.1, or the target itself when it is a bachmcp.shmbuffer~."""
        return self.target if is_plain(self.target) else f"{self.target}.1"

    def options(self) -> int:
        """A batch's options: the setting variations; one when the target is a bachmcp.shmbuffer~ (one sound)."""
        return 1 if is_plain(self.target) else self.settings.variations


def request_timeout(request: Dict[str, Any], base: float = TIMEOUT_SECONDS) -> float:
    """How long a request may take: base, and OPTION_SECONDS more for each option of a batch after the
    first (every option is rendered once on the real sound, one after another)."""
    inner = request.get("listen") if isinstance(request.get("listen"), dict) else request   # {"listen": {...}}
    try:
        options = int(inner.get("batch_options") or 1)
    except (TypeError, ValueError):
        options = 1
    return base + OPTION_SECONDS * max(0, options - 1)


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
        self._saying = threading.Lock()   # one state said at a time, in order
        self._instances: Dict[str, _Instance] = {}
        self._listens_taken: Dict[str, str] = {}   # the last listen request each instance took (answer_listens)
        self._listen_threads: Dict[str, threading.Thread] = {}   # the listen test running for each instance
        self._listened: set = set()                 # instances with a listen test answered, not yet committed
        self._busy = 0                              # workers with a request in flight (the memory budget's shares)
        self._busy_change = threading.Condition()
        self._alone = threading.Lock()              # a worker stopped for memory beside others tries again alone
        self._peak_gb: Dict[str, float] = {}        # target -> the most a worker took for it, last batch (memory_gb)

    def _scope(self, instance: "_Instance") -> Dict[str, Any]:
        """What the worker gives audio_corpus.set_scope: the instance's databases, and the playground
        (where the default database is looked for)."""
        scope = {**instance.settings.scope(), "playground": self.playground() or ""}
        masks = recipe_masks(instance.name, self.playground())   # the user's masks (audio_mask): ac.mask
        if masks:
            scope["masks"] = masks
        from . import extensions   # the user's extensions found ready at set_playground (extensions.py)
        scope["extensions"] = extensions.for_worker(self.playground() or "") if instance.settings.extensions else []
        return scope

    def _get(self, name: str) -> _Instance:
        """Call with the lock held."""
        if name not in self._instances:
            self._instances[name] = _Instance(f"{name}-in", name, name=name)  # the target: [bachmcp.pshmbuffer~ <name>]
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
        """A panel change. With a candidate chosen (panel candidate <n>) it is for that one alone: its own
        values change and only it is rendered again; with none, for every option, as a batch."""
        with self._lock:
            instance = self._get(name)
            member = self._member_of(instance, instance.focus)
            if member is not None:
                record = instance.rendered[member]
                own = dict(record["request"].get("values") or {})
                if not record["request"].get("no_spread"):
                    # the first change: what it ran with (plan, quality point, spread) becomes its own values.
                    # Only then: a quality dial sends one change per parameter it moves, before any render, and
                    # what it ran with laid again under each would undo the earlier ones
                    own.update((record.get("in_use") or {}).get("values") or {})
                own[key] = value(words)
                record["request"] = {**record["request"], "no_spread": True,   # its own values from now: not drawn again
                                     "values": own}
                instance.focus_dirty = True
                instance.quiet_at = time.monotonic() + self.quiet
                alone = True
            else:
                instance.values[key] = value(words)
                if not instance.silent and key != "plan":   # a move of the user's, not a patch's load giving them back
                    instance.held.add(key)
                instance.quiet_at = time.monotonic() + self.quiet
                alone = False
            auto = instance.auto
        if alone:
            if auto:
                self._focus_start(name, instance)
            return
        self._changed(name)

    def _member_of(self, instance: _Instance, option: int) -> Optional[int]:
        """The member holding candidate (option) n, when it is rendered; call with the lock held."""
        if option <= 0:
            return None
        for member, record in instance.rendered.items():
            if int((record.get("request") or {}).get("option") or member) == option:
                return member
        return None

    def _focus_start(self, name: str, instance: _Instance) -> None:
        with self._lock:
            if instance.focus_thread is None:
                instance.focus_thread = threading.Thread(target=self._focus_loop, args=(name, instance),
                                                         name=f"bach-candidate-{name}", daemon=True)
                instance.focus_thread.start()

    def _focus_loop(self, name: str, instance: _Instance) -> None:
        """The chosen candidate rendered again, alone, when its values have been still for a moment: the
        other candidates stay as they are (their files, their values, the sound in their members)."""
        while True:
            time.sleep(self.settle)
            while True:
                with self._lock:
                    left = instance.quiet_at - time.monotonic()
                if left <= 0:
                    break
                time.sleep(left)
            with self._lock:
                member = self._member_of(instance, instance.focus)
                if not instance.focus_dirty or member is None or instance.stopped:
                    instance.focus_dirty = False
                    instance.focus_thread = None
                    return
                instance.focus_dirty = False
                record = instance.rendered[member]
                option = int((record.get("request") or {}).get("option") or member)
            self._render_alone(name, instance, member, option)

    def _render_alone(self, name: str, instance: _Instance, member: int, option: int) -> None:
        with self._lock:
            record = instance.rendered.get(member)
            if not record:
                return
            request = {**record["request"], "member": member, "fresh": False, "size": 0, "manifest": False,
                       "scope": self._scope(instance), "source": instance.source, "target": instance.target}
            if record.get("materials"):
                request["pins"] = record["materials"]   # the same units: only the values changed
            if record.get("originals"):
                request["originals"] = record["originals"]
        self._stage(name, "rendering", f"candidate {option} alone")
        try:
            with self._batch(instance):
                answer = self._ask(instance, {"run": request}) or {"ok": False, "error": "the worker ended"}
        finally:
            self._stage(name, "")
        if not answer.get("ok"):
            if not answer.get("superseded"):
                self.send(name, "process_error", f"candidate {option}: " + str(answer.get("error", "it failed")))
            return
        with self._lock:
            record.update({"files": list(answer.get("files") or []), "materials": answer.get("materials") or {},
                           "in_use": answer.get("in_use") or record.get("in_use") or {}})
            instance.focus_seq += 1
            instance.batch_said["again"] = {"option": option, "seq": instance.focus_seq}
        self._state_said(name)
        for note in answer.get("warnings") or []:
            self.send(name, "process_note", f"candidate {option}: {note}")
        with self._batch(instance):   # its overview again: what the page shows is what is heard
            self._overview_after(name, instance, only=member)
        self.send(name, "processed", round(float(answer.get("ms") or 0)), answer["frames"], answer["channels"], answer["sr"])

    def set_auto(self, name: str, on: bool) -> None:
        """auto_dump 1: every panel change (a param, a quality, a pin) runs; 0 (the default): the
        change is kept and the next run (buffer_process_run, the patch's bang) takes it."""
        with self._lock:
            self._get(name).auto = bool(on)

    def _changed(self, name: str) -> None:
        """A change the next batch takes: run now with auto_dump 1, else wait for a bang."""
        with self._lock:
            auto = self._get(name).auto
        if auto:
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
            about = self._recipe(name)
            lists = about.get("material_lists") if isinstance(about.get("material_lists"), dict) else {}
            with self._lock:
                instance.values.clear()
                instance.held.clear()
                instance.rendered.clear()   # write <member>: only what this recipe rendered
                instance.pins, instance.candidates, instance.error, instance.solo = {}, {}, "", {}   # a new recipe
                instance.settings.avoid = list(lists.get("exclude") or [])   # and its own exclude list and negative
                instance.settings.negative = str(about.get("negative_prompt") or "")
                instance.settings.reference = list(about.get("style_reference") or [])
            self.publish(name)
        return answer

    def _find_outside(self, name: str) -> bool:
        """What use / use_only name that no declared database holds, noted in the settings (outside.py)."""
        root = self.playground()
        with self._lock:
            settings = self._get(name).settings
            copy = BufferSettings.from_dict(settings.as_dict())
        try:
            paths, _ = outside.find(copy, root, name)
        except Exception as exc:  # noqa: BLE001 - the run goes on with the declared databases
            self.send(name, "process_note", f"use: not looked for in the databases ({exc})")
            return False
        with self._lock:
            settings.outside = paths
            settings.outside_db = outside.instance_db(root, name) if paths else ""
        return bool(paths)

    def _analyse_outside(self, name: str) -> str:
        """Before anything reads the scope: those sounds analysed into <playground>/databases/<name>.db,
        waited for at most outside.WAIT_SECONDS (a big folder goes on in the background). The note for
        the model when the run draws from part of them, else ""."""
        if not self.owner or not self._find_outside(name):
            return ""
        with self._lock:
            settings = BufferSettings.from_dict(self._get(name).settings.as_dict())
        try:
            note = outside.ensure(settings, self.playground(), name,
                                  lambda text: self.send(name, "process_note", text))
        except Exception as exc:  # noqa: BLE001
            note = f"use: not analysed ({exc})"
            self.send(name, "process_note", note)
        self._find_outside(name)   # the instance's database may be there only now
        return note

    def publish(self, name: str) -> None:
        """The instance's settings, held here, into shared memory (settings.publish_settings), where the
        hub and the tools read them (settings.read_settings): what the model is told, what its checks
        refuse; with the memories it reads and writes, which the hub describes for each prompt
        (read_memories). No file. Only the owner publishes."""
        root = self.playground()
        if not self.owner:
            return
        self._find_outside(name)
        with self._lock:
            instance = self._get(name)
            settings = BufferSettings.from_dict(instance.settings.as_dict())   # a copy, published unlocked
            memories = {"source": instance.source, "target": instance.target}
        try:
            publish_settings(root, name, settings, memories)
        except (OSError, ValueError):
            pass

    def loaded(self, name: str) -> None:
        with self._lock:
            instance = self._get(name)
            instance.values.clear()
            instance.held.clear()
            instance.pins, instance.candidates, instance.error, instance.solo = {}, {}, "", {}

    def set_goal(self, name: str, text: str) -> None:
        """A prompt starts (the hub): its words, and nothing sent for it yet."""
        with self._lock:
            instance = self._get(name)
            instance.goal, instance.prompt_open, instance.sent = text, True, False
            instance.prompts += 1

    def prompt_key(self, name: str) -> str:
        """This prompt, apart from any other with the same words (a draft of its sends is its own)."""
        with self._lock:
            instance = self._get(name)
            return f"{id(self)}:{instance.prompts}:{instance.goal}"

    def end_prompt(self, name: str) -> bool:
        """The hub's answer to the prompt ended: sends are no longer counted (an MCP client of its own may send).
        True when a recipe sent during it waits to reach Max (hold_load): the hub sends load_buffer_process now."""
        with self._lock:
            instance = self._instances.get(name)
            if instance is None:
                return False
            held = instance.held_load
            instance.prompt_open = instance.sent = instance.held_load = False
            return held

    def hold_load(self, name: str) -> bool:
        """send_buffer_process saved a recipe: during a prompt, it reaches Max (its panel) only when the answer
        ends (end_prompt). False when no prompt is open: the caller sends it at once."""
        with self._lock:
            instance = self._get(name)
            if instance.prompt_open:
                instance.held_load = True
            return instance.prompt_open

    def mark_sent(self, name: str) -> None:
        """send_buffer_process answered OK: for the prompt being answered, that was its one send."""
        with self._lock:
            instance = self._get(name)
            instance.sent = instance.prompt_open

    def already_sent(self, name: str) -> bool:
        """True when the prompt being answered already had its one send that answered OK."""
        with self._lock:
            return name in self._instances and self._instances[name].sent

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
            lists = {"exclude": list(settings.avoid)}
            negative = settings.negative
            reference = list(settings.reference)
        if why is None and key in ("material_exclude", "negative_prompt", "style_reference"):
            self._save_with_recipe(name, lists, negative, reference)
        if why is None:
            self.publish(name)
        if why is None and key == "allow_vst" and settings.allow_vst and root:   # no catalogue yet: scanned once, in the background
            from bach_mcp.audio_processing import plugins
            plugins.ensure_catalogue(root)
        return why

    def _save_with_recipe(self, name: str, lists: Dict[str, List[Any]], negative: str,
                          reference: Optional[List[Any]] = None) -> None:
        """The material_exclude list ("material_lists"), the negative prompt
        ("negative_prompt") and the style reference ("style_reference") into recipes/<name>.json, so that they come back with the recipe (load) and
        survive a new version of it (the .json's other keys are kept). Empty: the key goes."""
        root = self.playground()
        if not root:
            return
        folder = os.path.join(root, "recipes")
        path = os.path.join(folder, f"{name}.json")
        about = self._recipe(name)
        before = dict(about)
        if lists["exclude"]:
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

    def settings_words(self, name: str) -> Dict[str, List[Any]]:
        """Every setting of the instance as the words that set it (BufferSettings.as_words), with the
        instance's own: target, source, auto_dump. What get_settings answers."""
        with self._lock:
            instance = self._get(name)
            words = instance.settings.as_words()
            words.update(target=[instance.target], source=[instance.source], auto_dump=[int(instance.auto)])
        return words

    def prompt_settings(self, name: str) -> str:
        """What the hub adds to a prompt of this instance about its settings ("" at the defaults)."""
        return self.settings(name).prompt_block()

    def describe(self, name: str, which: str = "source") -> Optional[Dict[str, Any]]:
        """The worker's description of the instance's source or target memory (None: the worker ended)."""
        with self._lock:
            instance = self._get(name)
            shm = instance.source if which == "source" else instance.first()  # the first result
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

    def prompt_masks(self, name: str) -> str:
        """The [Masks] block of a prompt of this instance: its masks described by its worker ("" with none:
        the mask workflow is off, gated by presence)."""
        with self._lock:
            instance = self._get(name)
            scope = self._scope(instance)
        if not scope.get("masks"):
            return ""
        answer = self._ask(instance, {"masks": {"scope": scope}})
        if not answer or not answer.get("ok"):
            return "[The user's masks]\n" + ", ".join(scope["masks"]) + \
                f" (not described: {(answer or {}).get('error') or 'the worker ended'})"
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
            has_result, first = instance.has_result, instance.first()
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
               check: bool = True, seed: Optional[int] = None, spread: Optional[Dict[str, Any]] = None,
               plans: Optional[List[Any]] = None) -> Dict[str, Any]:
        """The listen test of a file not yet loaded, in the instance's worker, with the instance's
        settings: with check, first on the test sound at its declared values and the ends of its
        sliders; then its process on the real source at its declared values (a new file starts
        there; the values kept for the loaded one stay), described next to the source. Nothing
        reaches the target or Max until commit. materials: its material roles (None: its .json's);
        qualities: each is also rendered at both ends, and what the measures do between them is said
        ("qualities": one line each); goal: the prompt's words (None: set_goal's); seed: the
        recipe's own (send_buffer_process draws it; None: its .json's); spread, plans: the new
        version's (None: its .json's), what options 2 .. of a run set (worker.option_values).
        {"ok": False, "error", "line"} when it fails ("stage": "check" on the test sound);
        {"ok": True, "skipped": why} with no sound."""
        use_note = self._analyse_outside(name)
        self._freesound(name, materials if materials is not None else self._recipe(name).get("materials"))
        with self._lock:
            instance = self._get(name)
            instance.stopped, instance.syncing = False, True
            if goal is not None:
                instance.goal = goal
            request = {"file": file, "spec": spec, "values": {}, "source": instance.source,
                       "scope": self._scope(instance), "check": bool(check),
                       "batch_options": self._options(name, instance), "batch_variety": instance.settings.variety,
                       "target": instance.target, "goal": instance.goal, "models": self.models if self.analysis else {},
                       "full_listen": bool(instance.settings.listen)}
            if materials is not None:
                request["materials"] = materials
            if seed is not None:
                request["seed"] = seed
            if qualities:
                request["qualities"] = qualities
            if spread is not None:
                request["spread"] = spread
            if plans is not None:
                request["plans"] = plans
                if request["batch_options"] > 1:   # every new plan heard (the .json may still hold the old ones)
                    request["batch_options"] = max(request["batch_options"],
                                                   len([q for q in plans if isinstance(q, dict) and q.get("name")]))
            instance.listened_at_once = {}
            at_once = (request["batch_options"] > 1 and not request["full_listen"]
                       and self._slot_count(self._estimate_gb(instance)) > 1)
        try:
            answer = (self._listen_at_once(name, instance, request) if at_once
                      else self._ask(instance, {"listen": request}))
        finally:
            with self._lock:
                instance.syncing = False
        if answer is None:
            return {"ok": False, "error": "stopped before it finished (buffer_process_stop)" if instance.stopped
                    else "the worker ended"}
        if use_note:
            answer = {**answer, "warnings": list(answer.get("warnings") or []) + [use_note]}
        return answer

    def _listen_at_once(self, name: str, instance: _Instance, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """The listen test (listen 0) with a batch: the test sound and option 1 on the instance's own worker,
        options 2 .. at the same time on its helpers (each a process of its own, as an explored run renders),
        so that it takes as long as its slowest option, not all of them one after another (2026-12-05: five
        plans took 123 s one after another, the slowest 44 s). Every option that fails or is silent comes
        back in one refusal, as before; what the helpers made waits in their pools, and commit places it
        (nothing is rendered twice). A refusal on the test sound comes back at once: the helpers' renders
        are then dropped (the next ones replace them)."""
        started = time.perf_counter()
        total = int(request["batch_options"])
        spec = request.get("spec") or {}
        base = _variation(_full(spec, {}))
        token = f"{name}-listen-{time.time_ns()}"
        plans = [q for q in request.get("plans") or [] if isinstance(q, dict) and q.get("name")]
        declared = _full(spec, {})

        def plan_of(k: int) -> str:
            return plans[recipe_spec.plan_index(plans, declared, k)]["name"] if plans else ""

        def named(k: int) -> str:
            return f"option {k}" + (f" (plan {plan_of(k)!r})" if plans else "")

        # one option per plan before OK: a run's further options are those plans at other quality points, rendered
        # after the load (the batch renders what commit did not place)
        heard = min(total, len(plans)) if plans else total
        version = {key: v for key, v in request.items() if key not in ("check", "full_listen")}
        slots = self._slots(instance)
        helpers = slots[1:]
        mine: Dict[int, List[int]] = {i: [] for i in range(len(helpers))}
        for k in range(2, heard + 1):
            mine[(k - 2) % len(helpers)].append(k)
        results: Dict[int, tuple] = {}
        hand = threading.Lock()

        def work(index: int, slot: _Instance) -> None:
            for k in mine[index]:
                if instance.stopped:
                    return
                began = time.perf_counter()
                answer = self._ask(slot, {"explore": {**version, "token": token, "option": k, "options": total,
                                                      "kept": total, "variety": float(request.get("batch_variety", 1.0)),
                                                      "base": base, "variation": base + k - 1, "fingerprint": False}})
                with hand:
                    results[k] = (slot, answer, time.perf_counter() - began)

        threads = [threading.Thread(target=work, args=(i, slot), name=f"bach-listen-{name}-{i}", daemon=True)
                   for i, slot in enumerate(helpers)]
        for t in threads:
            t.start()
        own = self._ask(instance, {"listen": {**request, "options_elsewhere": True}})
        if own is None or own.get("skipped"):
            return own   # stopped, or no sound
        for t in threads:   # also after a refusal on the test sound: every failure comes back in one answer
            t.join()
        if instance.stopped:
            return None
        checked_out = not own.get("ok") and own.get("stage") == "check"
        # a failure of the worker's own code (not the recipe's) in any option: the whole refusal says so
        system = next(({"system": True, **({"where": a["where"]} if a.get("where") else {})}
                       for a in [own] + [results.get(k, (None, None, 0.0))[1] for k in range(2, heard + 1)]
                       if a is not None and not a.get("ok") and a.get("system")), {})
        failed: List[tuple] = []   # (line, what), option 1's first
        if not own.get("ok") and not checked_out:
            failed.append((own.get("line"), own.get("error") or "option 1 fails"))
        where = " on the real sound" if checked_out else ""
        for k in range(2, heard + 1):
            _, answer, _ = results.get(k, (None, None, 0.0))
            if answer is None:
                failed.append((None, f"{named(k)}: the worker ended (a crash in a library?)"))
            elif not answer.get("ok"):
                failed.append((answer.get("line"), f"{named(k)} fails{where}: {answer.get('error') or 'it failed'}"))
            elif answer.get("silent"):
                failed.append((None, f"{named(k)} is silent on the real sound: nothing placed is heard. "
                                     "Fix what makes it silent"))
        if checked_out:   # the test sound's refusal, with what the other plans did on the real sound meanwhile
            if not failed:
                return own
            said = own.get("error") or "it fails"
            many = re.match(r"(\d+) runs fail, every one tried: (.*)", said, re.S)
            count, items = (int(many.group(1)), many.group(2)) if many else (
                1, "1) " + (f"line {own['line']}: " if own.get("line") else "") + said)
            items += "".join(f"; {count + i}) " + (f"line {line}: " if line else "") + what
                             for i, (line, what) in enumerate(failed, 1))
            return {"ok": False, "line": None, "stage": "check", **system,
                    "error": f"{count + len(failed)} runs fail, every one tried: {items}"}
        if failed:
            if len(failed) == 1:
                return {"ok": False, "line": failed[0][0], "stage": "listen" if not own.get("ok") else "options",
                        "error": failed[0][1], **system}
            listed = "; ".join(f"{i}) " + (f"line {line}: " if line else "") + what
                               for i, (line, what) in enumerate(failed, 1))
            return {"ok": False, "line": None, "stage": "options", **system,
                    "error": f"{len(failed)} options fail, every one rendered: {listed}"}
        timings = dict(own.get("timings") or {})
        timings.pop("all", None)
        for k in range(2, heard + 1):
            timings[f"option {k}"] = round(results[k][2], 2)
        timings["all"] = round(time.perf_counter() - started, 2)
        rendered = (", ".join(f"{k} {plan_of(k)}" for k in range(1, heard + 1)) if plans
                    else f"{total} options") + (f" (options {heard + 1} .. {total}: these plans again at other "
                                                 "quality points, rendered when the panel loads)" if heard < total else "")
        own = dict(own)
        own["timings"] = timings
        # each option's notes after option 1's: a note of one option is as much the recipe's (each takes other material)
        own["warnings"] = list(own.get("warnings") or []) + [
            f"option {k}: {w}" for k in range(2, heard + 1) for w in (results[k][1].get("warnings") or [])]
        own["text"] = (f"Rendered on the real sound, every option once (Max plays these), options 2 .. at the same "
                       f"time on {len(helpers)} more workers: {rendered}. Not measured (listen 0): the user listens. "
                       "Times: " + ", ".join(f"{k} {v:.1f} s" for k, v in timings.items()) + ".")
        with self._lock:
            instance.listened_at_once = {"token": token, "file": request["file"],
                                         "options": {k: (results[k][0], results[k][1]) for k in range(2, heard + 1)}}
        return own

    def _place_listened(self, instance: _Instance, made: List[Dict[str, Any]], size: int) -> List[Dict[str, Any]]:
        """After commit wrote option 1: the listen test's options 2 .. (_listen_at_once) placed from the helpers'
        pools into the target's next members, in order, as an explored run places them. Stops at the first one
        no longer there (a run in between replaced the pool): the batch renders the rest itself."""
        with self._lock:
            kept, instance.listened_at_once = instance.listened_at_once, {}
        if not kept:
            return made
        for k in sorted(kept["options"]):
            if len(made) >= size:
                break
            slot, _ = kept["options"][k]
            answer = self._ask(slot, {"place": {"token": kept["token"], "option": k, "member": len(made) + 1,
                                                "target": instance.target, "size": size}})
            if answer is None or not answer.get("ok"):
                break
            made.append(answer)
        return made

    def _freesound(self, name: str, roles: Any, said: Optional[List[str]] = None) -> bool:
        """With Freesound among the instance's sources: every material role that may draw from it searched
        there and its finds analysed into freesound.db (freesound.ensure_roles; once per search), so that
        the roles draw from Freesound with the databases. What it does or fails is said to Max as a note.
        True when it brought anything new."""
        root = self.playground()
        with self._lock:
            settings = self._get(name).settings
            on, candidates, negative = settings.freesound, settings.freesound_candidates, settings.negative
            ignored = settings.mix_ignored()
        if ignored:   # said at every run: a share that goes nowhere is never silent
            self.send(name, "process_note", ignored)
        if not on or not root or not isinstance(roles, dict) or not roles:
            return False
        from bach_mcp.audio_processing import freesound as fsmod
        try:
            def say(text: str) -> None:
                self.send(name, "process_note", text)
                if said is not None:
                    said.append(text)
            self._stage(name, "searching Freesound", "the roles' sounds, fetched and analysed when new")
            done = fsmod.ensure_roles(root, roles, candidates=candidates, negative=negative, say=say)
        except Exception as exc:  # noqa: BLE001 - the run goes on with the databases
            self.send(name, "process_note", f"freesound: not searched ({exc})")
            if said is not None:
                said.append(f"freesound: not searched ({exc})")
            return False
        return any(isinstance(d, dict) and d.get("new") for d in done.values())

    def _place_units(self, name: str, instance: "_Instance", about: Dict[str, Any]) -> None:
        """A recipe whose roles name their units ("units": the keys the model chose from a look) reloads whatever
        happened to the databases since: where each unit is (its file and span, worker.unit_places) is kept in the
        recipe's .json ("unit_places"), the Freesound previews among them that the cache let go are fetched and
        analysed again, and the run finds each unit by its place (audio_compose.chosen_units). Said to Max as
        notes; never stops the run."""
        roles = about.get("materials") or {}
        if not any(isinstance(r, dict) and r.get("units") for r in roles.values()):
            return
        root = self.playground()
        known = about.get("unit_places") if isinstance(about.get("unit_places"), dict) else {}
        self._stage(name, "placing", "the recipe's chosen sounds")
        answer = self._ask(instance, {"unit_places": {"file": os.path.join(root, "recipes", f"{name}.py"),
                                                      "scope": self._scope(instance), "places": known}})
        if not answer or not answer.get("ok"):
            if answer and answer.get("error"):
                self.send(name, "process_note", f"chosen units not placed: {answer['error']}")
            return
        places = answer.get("places") or {}
        missing = sorted({p["freesound"] for r in places.values() for p in r.values()
                          if isinstance(p.get("freesound"), int) and not os.path.isfile(str(p.get("path") or ""))})
        if missing:
            self._stage(name, "fetching", f"{len(missing)} Freesound previews the recipe chose")
            self.send(name, "process_note", f"fetching {len(missing)} Freesound previews the recipe chose, which the "
                                            "cache had let go")
            try:
                from bach_mcp.audio_processing import freesound as fsmod
                found = fsmod.restore_previews(root, missing)
                for r in places.values():
                    for p in r.values():
                        if p.get("freesound") in found:
                            p["path"] = found[p["freesound"]]
            except Exception as exc:  # noqa: BLE001 - the run goes on: those units are said gone
                self.send(name, "process_note", f"freesound: the recipe's previews not fetched again ({exc})")
        if answer.get("unplaced"):
            self.send(name, "process_note", "chosen units found nowhere (their files are gone, not Freesound "
                                            "previews): " + ", ".join(answer["unplaced"][:8]))
        if places != known:
            path = os.path.join(root, "recipes", f"{name}.json")
            try:
                with open(path, encoding="utf-8") as f:
                    current = json.load(f)
                if isinstance(current, dict):
                    current["unit_places"] = places
                    with open(path + ".tmp", "w", encoding="utf-8") as f:
                        json.dump(current, f, indent=1)
                    os.replace(path + ".tmp", path)
            except (OSError, ValueError):
                pass

    def listen_paths(self, name: str) -> tuple:
        """(the request send_buffer_process writes, the answer listen_request writes), in the scratch folder."""
        folder = self._scratch()
        return os.path.join(folder, f".{name}.listen.json"), os.path.join(folder, f".{name}.listened.json")

    def listening_path(self, name: str) -> str:
        """Where answer_listens says it took a request ({"id"}), at once: the tool waits for it."""
        return os.path.join(self._scratch(), f".{name}.listening.json")

    def _scratch(self) -> str:
        return scratch.folder(os.path.join(self.playground() or "", "recipes"))

    def answer_listens(self, name: str) -> bool:
        """A listen request send_buffer_process wrote and nobody took yet: taken (.<name>.listening.json
        with its id, at once), run by listen_request, its answer written. No message from Max is
        needed: the runner looks for the request itself (max_runner polls this). True when it ran one."""
        if not self.playground():
            return False
        asked, _ = self.listen_paths(name)
        try:
            if time.time() - os.path.getmtime(asked) > STALE_LISTEN_SECONDS:
                return False   # left by a call that gave up (or a crash): nobody waits for its answer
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
        # A newer send while one still runs: the one running is stopped first (its caller gave up: Claude
        # Code's tool timeout, then a resend), so that sends never queue behind each other (2026-12-08: three
        # sends of ~15 min one after another, each answer to a call nobody waited for any more).
        running = self._listen_threads.get(name)
        if running is not None and running.is_alive():
            self.send(name, "process_note", "a newer send_buffer_process came: the listen test running is stopped")
            self.stop(name)
            running.join()
        thread = threading.Thread(target=self.listen_request, args=(name, request_id),
                                  name=f"bach-listen-request-{name}", daemon=True)
        self._listen_threads[name] = thread
        thread.start()   # here, not in the watch: the watch keeps looking for a newer request meanwhile
        return True

    def has_listened(self, name: str) -> bool:
        """A listen test answered well and not yet committed (or forgotten): the next load + run of the
        file commits it instead of rendering its first option again."""
        with self._lock:
            return name in self._listened

    def listen_request(self, name: str, request_id: str = "") -> Dict[str, Any]:
        """The listen test send_buffer_process asks for: its request (.<name>.listen.json:
        {"id", "file", "spec", "materials", "qualities", "goal", "seed", "spread", "plans"}) run by listen, the answer with the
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
            elif request.get("look"):   # the model's look at its materials: no render, nothing to commit
                try:
                    answer = self.look(name, request)
                except Exception as exc:  # noqa: BLE001 — said in the answer: the tool is waiting for it
                    answer = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
                answer = {**answer, "id": str(request_id or ""), "look": True}
            else:
                try:
                    answer = self.listen(name, request["file"], request.get("spec") or {}, request.get("materials"),
                                         request.get("qualities") or None, request.get("goal"),
                                         seed=request.get("seed"), spread=request.get("spread"),
                                         plans=request.get("plans"))
                except Exception as exc:  # noqa: BLE001 — said in the answer: the tool is waiting for it
                    answer = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        answer = {**answer, "id": str(request_id or "")}
        with self._lock:
            if answer.get("look"):
                pass
            elif answer.get("ok"):
                self._listened.add(name)
            else:
                self._listened.discard(name)
        if self.playground():
            os.makedirs(os.path.dirname(answered), exist_ok=True)
            with open(answered + ".tmp", "w", encoding="utf-8") as f:
                json.dump(answer, f, default=str)
            os.replace(answered + ".tmp", answered)
        return answer

    def look(self, name: str, request: Dict[str, Any]) -> Dict[str, Any]:
        """send_buffer_process's look ({"materials", "roles"}): the roles searched on Freesound first (as a
        run would: the run after finds them searched), then each role's candidates from the instance's
        worker (worker.look), with what Freesound said."""
        roles = request.get("materials") or {}
        looked = {r: roles[r] for r in (request.get("roles") or list(roles)) if r in roles}
        said: List[str] = []
        use_note = self._analyse_outside(name)
        self._freesound(name, looked, said)
        root = self.playground()
        with self._lock:
            instance = self._get(name)
            ask = {"file": os.path.join(root, "recipes", f"{name}.py") if root else "", "materials": roles,
                   "roles": list(looked), "scope": self._scope(instance)}
        self._stage(name, "looking at the materials", ", ".join(looked))
        try:
            answer = self._ask(instance, {"look": ask}) or {"ok": False, "error": "the worker ended"}
        finally:
            self._stage(name, "")
        return {**answer, "freesound": said, **({"use": use_note} if use_note else {})}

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
            with self._lock:
                instance.listened_at_once = {}    # its other options too
            return False
        with self._batch(instance):   # an older batch ends first (the load ended it); a newer run waits
            with self._lock:
                target = instance.target
                variations, variety = self._options(name, instance), instance.settings.variety
                if variations > 1 and instance.settings.explore > 1:   # explored: only the listened sound is kept
                    variations = 1
                request = {"source": instance.source, "target": target, "values": {}, "scope": self._scope(instance)}
            answer = self._ask(instance, {"commit": {"target": target, "file": os.path.join(root, "recipes", f"{name}.py"),
                                                    "options": variations, "variety": variety}},
                               guard=lambda: instance.loads != loads)
            if answer is None:   # stopped (nothing to run instead), or the worker ended
                return bool(instance.stopped)
            if answer.get("superseded"):   # a newer load came: its own flow runs it
                return True
            if not answer.get("ok") or not answer.get("members"):
                with self._lock:
                    instance.listened_at_once = {}
                return False
            # the listen test's options 2 .. rendered on the helpers at once: placed, not rendered again
            members = self._place_listened(instance, list(answer["members"]), variations)
            self._run_once(name, instance, request, made=members)
            self._overview_after(name, instance, loads=loads)   # the commit's options are the ones the user hears: the page's overview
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

    def run(self, name: str, play: bool = True) -> None:
        """A batch. play False: its options are rendered, the panel plays none (the run on load)."""
        with self._lock:
            instance = self._get(name)
            if play and self._member_of(instance, instance.focus) is not None:
                # a candidate is chosen: a bang renders that one alone, from its own tracked values (edits made
                # with auto_dump 0 included); only the all-candidates mode (focus 0) renders the batch
                instance.focus_dirty = True
                instance.quiet_at = 0.0
                alone = True
            else:
                alone = False
        if alone:
            self._focus_start(name, instance)
            return
        if not play:   # the run on load waits for the panel's values: its worker gets ready meanwhile (warm)
            self._stage(name, "getting ready", "the patch's recipe: its worker starts, its sounds come next")
            threading.Thread(target=self._ask, args=(instance, {"warm": {"scope": self._scope(instance)}}),
                             name=f"bach-warm-{name}", daemon=True).start()
        with self._lock:
            if not play:   # the run on load: the panel's kept values come back through Max first
                instance.silent = True
                instance.quiet_at = max(instance.quiet_at, time.monotonic() + LOAD_RUN_WAIT_SECONDS)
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
        if running:
            self._end_helpers(instance)

    def _end_helpers(self, instance: _Instance) -> None:
        with self._lock:
            workers = [h.worker for h in instance.helpers if h.worker is not None]
            for h in instance.helpers:
                h.worker = None
        for w in workers:
            _end(w)

    def forget(self, name: str) -> None:
        """Stop it and end its worker, busy or not."""
        self.stop(name)
        with self._lock:
            instance = self._instances.pop(name, None)
            worker = instance.worker if instance else None
        if worker is not None:
            _end(worker)
        if instance is not None:
            self._end_helpers(instance)
            if instance.shared_mark is not None:
                scratch.drop(os.path.join(self._scratch(), f"{name}.shared.pkl"))
        if self.owner:
            retire_settings(self.playground(), name)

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
                    reopen = instance.silent   # the run on a patch's load: the panel says each step until option 1
                if reopen:
                    self._stage(name, "loading", f"{name}.py, its databases and materials")
                self._analyse_outside(name)   # before the request takes the scope
                with self._lock:
                    if not instance.wanted:   # stopped meanwhile
                        continue
                    instance.wanted = False
                    loads = instance.loads
                    request = {"source": instance.source, "target": instance.target, "values": dict(instance.values),
                               "held": sorted(k for k in instance.held if k in instance.values),
                               "scope": self._scope(instance)}
                try:
                    self._run_once(name, instance, request)
                finally:
                    with self._lock:
                        instance.silent = False
                        left = bool(instance.batch_said.get("stage"))
                    if left:   # ended before its options (no recipe, an error): the panel's line ends too
                        self._stage(name, "")
                self._overview_after(name, instance, loads=loads)

    def _overview_after(self, name: str, instance: _Instance, only: Optional[int] = None,
                        loads: Optional[int] = None) -> None:
        """The chat page's overview of each option (overview.py), made after a batch, one option at a time on
        the instance's worker, inside the batch lock: a newer run, a stop or a new file ends it early (what is
        not made is not shown, nor said). loads: the instance's loads when the batch began (a file loaded
        since, even before this starts: no overview of the old batch). No LLM, no sound written: JSON in the
        scratch folder, which the hub serves."""
        root = self.playground()
        if not root:
            return
        with self._lock:
            if instance.wanted or instance.stopped:
                return
            if loads is not None and instance.loads != loads:
                return
            members = {int((r.get("request") or {}).get("option") or m): (m, r) for m, r in instance.rendered.items()
                       if only is None or m == only}
            loads = instance.loads
        there = scratch.folder(root)
        order = sorted(members)
        try:
            for i, option in enumerate(order):
                member, record = members[option]
                with self._lock:   # a newer run, a stop, a new file, or a candidate's change waiting to render
                    if instance.wanted or instance.stopped or instance.loads != loads or instance.focus_dirty:
                        return
                overview_file.making(there, name, option, order[i:])   # the page says what is coming
                request = {**record["request"], "member": member, "fresh": False, "size": 0, "manifest": False,
                           "scope": self._scope(instance), "name": name, "option": option,
                           "out_path": overview_file.path_of(there, name, option)}
                if record.get("materials"):
                    request["pins"] = record["materials"]   # the same units as the option heard
                if record.get("originals"):
                    request["originals"] = record["originals"]
                answer = self._ask(instance, {"overview": request})
                if answer is not None and not answer.get("ok"):   # None: the worker was stopped or ended, not a failure
                    self.send(name, "process_note", f"overview {option}: {answer.get('error') or 'not made'}")
        finally:
            overview_file.making(there, name, None, [])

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
        self._freesound(name, about.get("materials"))   # before the worker reads the scope: freesound.db is there
        self._place_units(name, instance, about)   # the chosen units found again, whatever their ids now
        with self._lock:
            count, variety = self._options(name, instance), instance.settings.variety
            loads = instance.loads
            base = _variation(_full(spec, request.get("values") or {}))
            if instance.pins:
                request["pins"] = {k: list(v) for k, v in instance.pins.items()}   # the units chosen in the panel
            members = list(range(1, count + 1))
            staged = bool(instance.batch_said.get("stage"))   # a reopen's steps were on the panel's line
            instance.batch_said = {"options": count, "done": 0, "rendering": True}
            overview_file.clear(scratch.folder(root), name)   # these were of the batch before
            for gone in [m for m in instance.rendered if m > count]:
                del instance.rendered[gone]   # a smaller batch: those members are no longer in the target
        self.send(name, "processing")
        if staged:
            self._state_said(name)   # the panel's line: rendering option 1 of n, from now (not the step before it)
        with self._lock:
            factor = instance.settings.explore
        if len(members) > 1 and (factor > 1 or self._slot_count(self._estimate_gb(instance)) > 1):   # several at once
            return self._explore(name, instance, request, made, count, factor, base, variety, loads)

        def stale() -> bool:     # a new file was loaded (or is loading): this batch ends here
            return instance.loads != loads

        def newer() -> bool:     # a newer run waits, or a stop came
            return stale() or self._superseded(instance)

        first: Optional[Dict[str, Any]] = None
        done, total = 0, 0.0
        failed: Optional[Dict[str, Any]] = None
        for k, member in enumerate(members, 1):
            ready = made[k - 1] if k <= len(made) else None   # in the target already: taken as it is
            if ready is None and (stale() or (k > 1 and self._superseded(instance))):
                break
            self._stage(name, "rendering", f"option {k} of {count}", busy=False)
            option = {**request, "member": member, "fresh": k == 1, "size": 0, "option": k, "options": count,
                      "variety": variety, "base": base, "variation": base + k - 1, "manifest": k == 1}
            # checked again once the worker is ours: a load or a newer run may have come while waiting for it
            answer = ready if ready is not None else self._ask(instance, {"run": option}, guard=newer if k > 1 else stale)
            if answer is not None and answer.get("superseded"):
                break
            if answer is None or not answer.get("ok"):
                if answer is not None:
                    where = f"line {answer['line']}: " if answer.get("line") else ""
                    self.send(name, "process_error", (f"option {k}: " if k > 1 else "") + where + answer.get("error", "it failed"))
                failed = answer if answer is not None else {"ok": False, "stopped": True}
                break
            if ready is None and stale():   # made by the file before, while the new one loaded: not this recipe's
                break
            done += 1
            total += float(answer.get("ms") or 0)
            with self._lock:
                instance.rendered[member] = {"request": dict(option), "files": list(answer.get("files") or []),
                                             "materials": answer.get("materials") or {},
                                             "in_use": answer.get("in_use") or {}}
                instance.batch_said["done"] = k
                if k == count:
                    instance.batch_said["rendering"] = False
            if first is None:
                first = answer
                with self._lock:
                    instance.has_result = True
                    self._show(instance)
            self._state_said(name)   # before the lines that end the batch
            for note in answer.get("warnings") or []:
                self.send(name, "process_note", (f"option {k}: " if count > 1 else "") + note)
        if done < count:   # ended early or failed: said before the line that says so
            with self._lock:
                instance.batch_said["rendering"] = False
            self._state_said(name)
        if instance.stopped and done < count and (failed is None or failed.get("stopped")):
            self.send(name, "process_stopped")   # killed mid-option, or ended by the stop before the next one
        if first is None:
            return None if failed is None or failed.get("stopped") else failed
        if count > 1:   # what was rendered is in the target, whatever ended the batch
            self.send(name, "processed_variations", done)
        self.send(name, "processed", round(total), first["frames"], first["channels"], first["sr"])
        return first

    @staticmethod
    def _show(instance: _Instance) -> None:
        """Option 1 of a batch is in the target: the panel is to hear it (not after the run on a patch's
        load). Call with the lock held."""
        instance.shown = {"seq": instance.shown.get("seq", 0) + 1, "option": 1, "play": int(not instance.silent)}

    # ── Exploring: many versions, the most different kept ───────────── #

    @staticmethod
    def _budget_gb() -> float:
        """The memory every worker together may use: MEMORY_BUDGET_GB (BACH_MCP_MEMORY_GB to change it), never
        more than MEMORY_SHARE of the computer's; 0 when unknown."""
        from ..utilities.cores import memory_gb
        try:
            most = float(os.environ.get("BACH_MCP_MEMORY_GB") or MEMORY_BUDGET_GB)
        except ValueError:
            most = MEMORY_BUDGET_GB
        have = float(memory_gb() or 0) * MEMORY_SHARE
        return min(most, have) if have else 0.0

    def _estimate_gb(self, instance: Optional["_Instance"]) -> float:
        """What one worker is expected to take for the instance's recipe: its last measured peak, with a margin."""
        if instance is None:
            return WORKER_GB
        return max(WORKER_GB, self._peak_gb.get(instance.target, 0.0) * MEMORY_MARGIN)

    @classmethod
    def _slot_count(cls, worker_gb: float = WORKER_GB) -> int:
        """How many workers a batch renders on at once: the strong cores less SPARE_CORES, no more than the memory
        budget holds (worker_gb each: the recipe's measured peak, WORKER_GB before one is known), at most
        MOST_SLOTS; the environment's BACH_MCP_WORKERS lowers it (1: one option after another, in the instance's
        own worker)."""
        from ..utilities.cores import strong_cores
        count = strong_cores() - SPARE_CORES
        budget = cls._budget_gb()
        if budget:
            count = min(count, int(budget / max(worker_gb, 0.1)))
        try:
            count = min(count, int(os.environ.get("BACH_MCP_WORKERS") or count))
        except ValueError:
            pass
        return max(1, min(MOST_SLOTS, count))

    @classmethod
    def _helper_threads(cls, workers: int = 0) -> int:
        """Threads for each helper: the strong cores less SPARE_CORES, shared by the workers of a batch (one
        each made morph three times slower: measured 2026-12-04, 9.9 s against 2.9 s). workers: how many the
        batch really uses (a helper's share_of; 2026-12-14: 3 options on 6 slots gave each helper 1 thread
        while 3 cores stood idle); none: the slots."""
        from ..utilities.cores import strong_cores
        return max(1, (strong_cores() - SPARE_CORES) // max(1, workers or cls._slot_count()))

    def _slots(self, instance: _Instance) -> List[_Instance]:
        """The workers a batch renders on: the instance's own, then its helpers (made as needed, each a
        worker of its own), _slot_count in all."""
        count = self._slot_count(self._estimate_gb(instance))
        with self._lock:
            while len(instance.helpers) < count - 1:
                instance.helpers.append(_Instance(instance.source, instance.target, name=instance.name, helper=True))
            extra = [h.worker for h in instance.helpers[count - 1:] if h.worker is not None]
            for h in instance.helpers[count - 1:]:   # fewer fit now: the others end, their memory with them
                h.worker = None
            del instance.helpers[count - 1:]
            for h in instance.helpers:
                h.share_of = count
        for w in extra:
            _end(w)
        return [instance] + instance.helpers

    def _explore(self, name: str, instance: _Instance, request: Dict[str, Any], made: List[Dict[str, Any]],
                 count: int, factor: int, base: int, variety: float, loads: int) -> Optional[Dict[str, Any]]:
        """An explored batch (see the top): option 1 into <target>.1 (made[0] when commit wrote it), count *
        factor - 1 more versions on the slots, the count - 1 most different placed into .2 .. Returns the
        first option's answer, as _run_once does."""
        from bach_mcp.audio_processing import explore as explore_mod
        started = time.monotonic()
        total = count * factor
        goal = (instance.goal or self._recipe(name).get("description") or "").strip()
        models = self.models if self.analysis else {}

        def stale() -> bool:
            return instance.loads != loads

        def newer() -> bool:
            return stale() or self._superseded(instance) or instance.stopped

        def failed_line(k: int, answer: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
            if answer is None:
                return None if instance.stopped else {"ok": False, "error": "the worker ended"}
            where = f"line {answer['line']}: " if answer.get("line") else ""
            self.send(name, "process_error", (f"option {k}: " if k > 1 else "") + where + answer.get("error", "it failed"))
            return answer

        one = {**request, "option": 1, "options": total, "kept": count, "variety": variety, "base": base,
               "variation": base}
        slots = self._slots(instance)
        # options 2 .. always on the same helper (each keeps its own cache of calls: audio_compose's), option 1
        # on the instance's own worker; with one worker, all on it
        helpers = slots[1:] if len(slots) > 1 else slots
        # one shot (factor 1): the options commit wrote already (the listen test's renders) stay as they are
        ready = max(1, min(len(made), total) if factor == 1 else 1)   # members 1 .. ready need no render
        mine: Dict[int, List[int]] = {i: [] for i in range(len(helpers))}
        for k in range(ready + 1, total + 1):
            mine[(k - 2) % len(helpers)].append(k)
        mark = (loads, base, total)
        shared = os.path.join(self._scratch(), f"{name}.shared.pkl")
        # the helpers have option 1's auditions already (this file, these chances): every option at once
        warm = (not made and factor == 1 and len(slots) > 1 and instance.shared_mark == mark
                and os.path.exists(shared))
        token = f"{name}-{time.time_ns()}"
        results: Dict[int, tuple] = {}
        hand = threading.Lock()
        abandon = threading.Event()

        def work(index: int, slot: _Instance, share: str) -> None:
            for k in mine[index]:
                if newer() or abandon.is_set():
                    return
                version = {**request, "token": token, "option": k, "options": total, "kept": count, "variety": variety,
                           "base": base, "variation": base + k - 1, "goal": goal, "models": models,
                           "fingerprint": factor > 1,
                           **({"shared": share} if share and slot is not instance else {})}
                answer = self._ask(slot, {"explore": version}, guard=newer)
                if answer is None or answer.get("superseded"):
                    return
                with hand:
                    results[k] = (slot, version, answer)

        def start(share: str) -> List[threading.Thread]:
            began = [threading.Thread(target=work, args=(i, slot, share), name=f"bach-explore-{name}-{i}", daemon=True)
                     for i, slot in enumerate(helpers)]
            for t in began:
                t.start()
            return began

        # each helper's share of the memory: the workers this batch really uses (2026-12-14: 3 options on 6 slots, a
        # helper stopped at 2.06 of its 2 GB, rendered again alone: 82 s lost), never more than the slots
        used = 1 + sum(1 for i in mine if mine[i] and helpers[i] is not instance)
        for h in instance.helpers:
            h.share_of = max(1, min(len(slots), used))
        threads = start(shared) if warm else []
        warming = []
        if not warm and len(slots) > 1:   # a cold batch (a patch reopened): the helpers with work get ready meanwhile
            for i, slot in enumerate(helpers):
                if mine.get(i) and (slot.worker is None or slot.worker.poll() is not None):
                    t = threading.Thread(target=self._ask, args=(slot, {"warm": {"scope": request.get("scope") or {}}}),
                                         name=f"bach-warm-{name}", daemon=True)
                    t.start()
                    warming.append(t)
        if made:
            first = made[0]
        else:
            first = self._ask(instance, {"run": {**one, "member": 1, "fresh": True, "size": 0, "manifest": True}},
                              guard=stale)
            if first is None or first.get("superseded") or not first.get("ok"):
                abandon.set()
                for t in threads:
                    t.join()
                with self._lock:
                    instance.batch_said["rendering"] = False
                self._state_said(name)
                if first is not None and first.get("superseded"):
                    return None
                if instance.stopped:
                    self.send(name, "process_stopped")
                    return None
                return failed_line(1, first)
        with self._lock:
            instance.rendered = {1: {"request": {**one, "member": 1}, "files": list(first.get("files") or []),
                                     "materials": first.get("materials") or {}, "in_use": first.get("in_use") or {}}}
            for k in range(2, ready + 1):   # in the target already (commit): recorded as the run would
                m = made[k - 1]
                instance.rendered[k] = {"request": {**request, "option": k, "options": total, "kept": count,
                                                    "variety": variety, "base": base, "variation": base + k - 1,
                                                    "member": k, "size": 0, "fresh": False, "manifest": False},
                                        "files": list(m.get("files") or []), "materials": m.get("materials") or {},
                                        "in_use": m.get("in_use") or {}}
            instance.has_result = True
            instance.batch_said["done"] = ready
            self._show(instance)
        self._state_said(name)   # option 1 is in the target: the panel can play it now
        for note in first.get("warnings") or []:
            self.send(name, "process_note", note)

        if factor > 1:
            self.send(name, "process_note", f"exploring: {total - 1} more versions on {len(slots)} workers, "
                                            f"then the {count - 1} most different kept")
        anchor = self._ask(instance, {"member_fingerprint": {"target": instance.target, "goal": goal, "models": models}}) \
            if factor > 1 else None
        if not warm:
            os.makedirs(os.path.dirname(shared), exist_ok=True)
            if (self._ask(instance, {"share_out": {"path": shared}}) or {}).get("ok"):
                instance.shared_mark = mark
            else:
                shared = ""   # the helpers then try candidates themselves
            threads = start(shared)
        anchor_fp = (anchor or {}).get("fingerprint") if (anchor or {}).get("ok") else None
        for t in threads:
            t.join()

        def finish(placed: int) -> None:
            for slot in slots:
                if slot.worker is not None and slot.worker.poll() is None:
                    self._ask(slot, {"pool_clear": {}})
            with self._lock:
                instance.batch_said["rendering"] = False
            self._state_said(name)

        if newer():   # options 1 .. ready are in the target: said as a batch of those
            finish(ready)
            if instance.stopped:
                self.send(name, "process_stopped")
            else:
                self.send(name, "processed_variations", ready)
                self.send(name, "processed", round(float(first.get("ms") or 0)), first["frames"], first["channels"],
                          first["sr"])
            return first
        good = [(k, a.get("fingerprint")) for k, (_, _, a) in sorted(results.items())
                if a.get("ok") and (a.get("fingerprint") or factor == 1)]
        bad = [(k, a) for k, (_, _, a) in sorted(results.items()) if not a.get("ok")]
        if bad and not good:
            finish(ready)
            failed_line(bad[0][0], bad[0][1])
            self.send(name, "processed_variations", ready)
            self.send(name, "processed", round(float(first.get("ms") or 0)), first["frames"], first["channels"], first["sr"])
            return first
        if factor == 1:   # one shot: every option kept, in its order (rendered at once, not chosen)
            picked = {"chosen": [k for k, _ in good], "silent": 0, "far": 0}
        else:
            picked = explore_mod.choose(anchor_fp, good, count - 1, plans=self._plan_of_options(name, request, total))
        size = ready + len(picked["chosen"])
        placed = ready
        ms = float(first.get("ms") or 0) + sum(float(m.get("ms") or 0) for m in made[1:ready])
        if factor == 1:   # every option was to be kept: what failed is said
            for k, answer in bad:
                failed_line(k, answer)
        for member, k in enumerate(picked["chosen"], ready + 1):
            slot, version, _ = results[k]
            answer = self._ask(slot, {"place": {"token": token, "option": k, "member": member, "target": instance.target,
                                                "size": size}}, guard=stale)
            if answer is None or not answer.get("ok"):
                failed_line(member, answer)
                break
            placed += 1
            ms += float(answer.get("ms") or 0)
            if factor == 1:
                for note in results[k][2].get("warnings") or []:
                    self.send(name, "process_note", f"option {member}: {note}")
            kept = {key: v for key, v in version.items() if key not in ("token", "goal", "models")}
            with self._lock:
                instance.rendered[member] = {"request": {**kept, "member": member, "size": 0, "fresh": False,
                                                         "manifest": False},
                                             "files": list(answer.get("files") or []),
                                             "materials": answer.get("materials") or {},
                                             "in_use": answer.get("in_use") or {}}
                instance.batch_said["done"] = placed
        finish(placed)
        dropped = [f"{n} {why}" for n, why in ((picked["silent"], "silent"), (len(bad), "failed"),
                                                (picked["far"], "furthest from the words")) if n]
        if factor > 1:
            self.send(name, "process_note", f"explored {1 + len(results)} versions in {time.monotonic() - started:.0f} s: "
                                            f"kept the {placed - 1} most different from option 1"
                                            + (f" (dropped {', '.join(dropped)})" if dropped else ""))
        self.send(name, "processed_variations", placed)
        self.send(name, "processed", round(ms), first["frames"], first["channels"], first["sr"])
        return first

    def _plan_of_options(self, name: str, request: Dict[str, Any], total: int) -> Optional[Dict[int, str]]:
        """With the recipe's plans: {option: the plan it makes} for options 1 .. total (recipe_spec.plan_index);
        None without plans."""
        about = self._recipe(name)
        plans = [q for q in about.get("plans") or [] if isinstance(q, dict) and q.get("name")]
        if not plans:
            return None
        values = _full(about.get("params") or {}, request.get("values") or {})
        return {k: plans[recipe_spec.plan_index(plans, values, k)]["name"] for k in range(1, total + 1)}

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
        self._stage(name, "writing", f"option {member}")
        try:
            with self._batch(instance):   # never inside a batch rendering: after it
                answer = self._ask(instance, {"run": request})
        finally:
            self._stage(name, "")
        if not answer or not answer.get("ok"):
            self.send(name, "process_error", f"write {member}: " + (answer or {}).get("error", "the worker ended"))
            return
        with self._lock:
            instance.rendered[member] = {**record, "files": list(answer.get("files") or []), "originals": originals,
                                         "in_use": answer.get("in_use") or record.get("in_use") or {}}
        self._state_said(name)
        self.send(name, "processed", round(float(answer.get("ms") or 0)), answer["frames"], answer["channels"], answer["sr"])
        self.send(name, "write_buffer", member)

    def _superseded(self, instance: _Instance) -> bool:
        with self._lock:
            return instance.wanted or instance.stopped

    # ── The panel's verbs ───────────────────────────────────────────── #

    def _options(self, name: str, instance: _Instance) -> int:
        """A run's options: the instance's (instance.options), and with the recipe's plans at least one a
        plan, so that every pre-composed plan is heard (a plan past the variations was never rendered)."""
        count = instance.options()
        if count > 1:
            plans = self._recipe(name).get("plans")
            if isinstance(plans, list):
                count = max(count, len([q for q in plans if isinstance(q, dict) and q.get("name")]))
        return count

    def _recipe(self, name: str) -> Dict[str, Any]:
        """recipes/<name>.json ({} when there is none or it is not JSON)."""
        root = self.playground()
        try:
            with open(os.path.join(root, "recipes", f"{name}.json"), encoding="utf-8") as f:
                about = json.load(f)
            return about if isinstance(about, dict) else {}
        except (OSError, ValueError, TypeError):
            return {}

    def _roles(self, name: str) -> Dict[str, Any]:
        """The recipe's material roles, checked (SpecError when they are wrong)."""
        return recipe_spec.materials_of(self._recipe(name))

    def panel(self, name: str, verb: str, words: List[str]) -> None:
        """A verb of a buffer's panel: see the docstring. What is wrong is said in the state."""
        verbs = {"open": self._panel_open, "run": self._panel_run, "candidate": self._panel_candidate,
                 "candidates": self._panel_candidates, "pin": self._panel_pin, "unpin": self._panel_unpin,
                 "solo": self._panel_solo, "write": self._panel_write,
                 "writeall": lambda n, w: self._panel_write(n, w, every=True)}
        if verb not in verbs:
            self._panel_error(name, f"panel: no verb {verb} ({' '.join(verbs)})")
            return
        try:
            verbs[verb](name, [str(w) for w in words])
        except (recipe_spec.SpecError, ValueError, KeyError, IndexError) as exc:
            self._panel_error(name, f"{verb}: {exc.args[0] if exc.args else exc}")

    def _panel_error(self, name: str, error: str) -> None:
        with self._lock:
            self._get(name).error = error
        self._state_said(name)

    def _panel_open(self, name: str, words: List[str]) -> None:
        self._panel_error(name, "")

    def _panel_run(self, name: str, words: List[str]) -> None:
        """run: a batch now, as the panel's values and the settings are (after a choice in use only)."""
        self.run(name)

    def _panel_candidate(self, name: str, words: List[str]) -> None:
        """candidate <n>: the panel chose candidate n (0 or all: the all_candidates mode, the
        exception: a change is for every option and renders them all). A change is otherwise for it alone: only it
        is rendered again."""
        n = 0 if not words or words[0] in ("all", "all_candidates") else int(words[0])
        with self._lock:
            self._get(name).focus = max(0, n)
        self._state_said(name)

    def _role(self, name: str, words: List[str], usage: str) -> str:
        roles = self._roles(name)
        if not words or words[0] not in roles:
            raise ValueError(f"{usage}: a role of the recipe ({', '.join(roles) or 'none'})")
        return words[0]

    def _panel_pin(self, name: str, words: List[str]) -> None:
        role = self._role(name, words, "pin <role> <unit> ...")
        try:
            units = [_unit_word(w) for w in words[1:]]
        except ValueError:
            raise ValueError("pin <role> <unit> ...: unit ids (12) or <database>:<id> (freesound:12)") from None
        if not units:
            raise ValueError("pin <role> <unit> ...: which units")
        with self._lock:
            instance = self._get(name)
            instance.pins[role], instance.error = units, ""
        self._state_said(name)
        self._changed(name)

    def _panel_unpin(self, name: str, words: List[str]) -> None:
        with self._lock:
            instance = self._get(name)
            instance.pins.pop(words[0] if words else "", None)
            instance.error = ""
        self._state_said(name)
        self._changed(name)

    def _panel_candidates(self, name: str, words: List[str]) -> None:
        """The worker searches (on a thread: the database may take a moment); said in the state."""
        role = self._role(name, words, "candidates <role>")
        free = words[-1] == "free"   # the panel's use only tab: every sound the role could take
        words = words[:-1] if free else words
        parent = _unit_word(words[1]) if len(words) > 1 else None
        root = self.playground()
        with self._lock:
            instance = self._get(name)
            request = {"file": os.path.join(root, "recipes", f"{name}.py"), "role": role, "parent": parent,
                       "scope": self._scope(instance), "free": free}

        def work():
            self._stage(name, "searching candidates", role)
            try:
                answer = self._ask(instance, {"candidates": request}) or {"ok": False, "error": "the worker ended"}
            finally:
                self._stage(name, "")
            with self._lock:
                if answer.get("ok"):
                    instance.candidates[role] = {k: answer[k] for k in ("show", "units", "parent")}
            self._panel_error(name, "" if answer.get("ok") else f"candidates {role}: {answer.get('error')}")
        threading.Thread(target=work, name=f"bach-candidates-{name}", daemon=True).start()

    def _panel_write(self, name: str, words: List[str], *, every: bool = False) -> None:
        """write [layers] [dry] <n> / writeall [layers] [dry]: candidate n (all of them) written as wav
        files into <playground>/sounds: <name>.<n>.wav; layers: one file per layer, <name>.<n>.<layer>.wav;
        dry: no fx, the name ends .dry (.wav). One at a time, on a thread, never inside a batch."""
        words = list(words)
        layers, dry = "layers" in words, "dry" in words
        rest = [w for w in words if w not in ("layers", "dry")]
        usage = "writeall [layers] [dry]" if every else "write [layers] [dry] <candidate>"
        root = self.playground()
        if not root:
            raise ValueError("write: no playground")
        with self._lock:
            instance = self._get(name)
            by_option = {}
            for member, record in sorted(instance.rendered.items()):
                by_option[int((record.get("request") or {}).get("option") or member)] = member
        if every:
            if rest:
                raise ValueError(usage)
            options = sorted(by_option)
        else:
            if len(rest) != 1 or not rest[0].isdigit():
                raise ValueError(usage)
            options = [int(rest[0])]
        for n in options:
            if n not in by_option:
                raise ValueError(f"write: candidate {n} is not rendered since the runner started: render (run) first")
        if not options:
            raise ValueError("write: nothing rendered since the runner started: render (run) first")
        out_dir = os.path.join(root, "sounds")
        with self._lock:
            instance.error, instance.note = "", ""

        def work():
            try:
                _write_work()
            except Exception as exc:   # whatever it is, the panel says it
                self.send(name, "process_error", f"write: {exc}")
                self._panel_error(name, f"write: {exc}")

        def _write_work():
            from bach_mcp.audio_processing.freesound import FreesoundError, is_preview, original_for
            from bach_mcp.config import ConfigError, load_config
            written: List[str] = []
            adopted = 0
            try:
                for n in options:
                    member = by_option[n]
                    with self._lock:
                        record = instance.rendered.get(member)
                    if not record:
                        continue
                    self._stage(name, "writing" + (" layers" if layers else "") + (" dry" if dry else ""), f"candidate {n}")
                    request = {**record["request"], "member": member, "fresh": False, "size": 0, "manifest": False,
                               "scope": self._scope(instance), "per_layer": layers, "dry": dry, "out_dir": out_dir,
                               "stem": f"{name}.{n}"}
                    if record.get("materials"):
                        request["pins"] = record["materials"]
                    previews = sorted({f for f in record.get("files", []) if is_preview(f, root)})
                    if previews and instance.settings.freesound_write_with_preview:
                        previews = []   # freesound_write_with_preview 1: the previews as they are
                    if previews:   # a file is written from the originals, not the previews
                        try:
                            request["originals"] = record.get("originals") or {p: original_for(p, root, load_config().audio)
                                                                              for p in previews}
                        except (ConfigError, FreesoundError, OSError, ValueError) as exc:
                            self.send(name, "process_error", f"write {n}: no original from Freesound ({exc}); not written")
                            self._panel_error(name, f"write {n}: no original from Freesound ({exc}); not written")
                            continue
                    elif record.get("originals"):
                        request["originals"] = record["originals"]
                    with self._batch(instance):
                        answer = self._ask(instance, {"export": request}) or {"ok": False, "error": "the worker ended"}
                    if not answer.get("ok"):
                        self.send(name, "process_error", f"write {n}: {answer.get('error')}")
                        self._panel_error(name, f"write {n}: {answer.get('error')}")
                        continue
                    written += answer.get("files") or []
                    if previews:   # written: each original takes its preview's place
                        adopted += self._adopt(name, request.get("originals") or {}, root, record)
            finally:
                self._stage(name, "")
            if written:
                with self._lock:
                    self._get(name).error = ""
                    self._get(name).note = f"wrote {len(written)} file{'s' if len(written) != 1 else ''} to {out_dir}"
                self._state_said(name)
                if adopted:
                    self.send(name, "process_note", f"{adopted} Freesound original{'s' if adopted != 1 else ''} kept "
                              "in <playground>/freesound/, in place of the preview")
                self.send(name, "process_note", f"wrote {len(written)} file{'s' if len(written) != 1 else ''} to {out_dir}: "
                          + ", ".join(os.path.basename(f) for f in written[:6]) + (" ..." if len(written) > 6 else ""))
        threading.Thread(target=work, name=f"bach-write-{name}", daemon=True).start()

    def _adopt(self, name: str, originals: Dict[str, str], root: str, record: Dict[str, Any]) -> int:
        """Each original of a write takes its preview's place (freesound.adopt_original); the candidate's
        record keeps reading the original from the preview's path. How many."""
        from bach_mcp.audio_processing.freesound import adopt_original
        count = 0
        for preview, original in originals.items():
            try:
                adopt_original(preview, original, root)
                count += 1
            except Exception as exc:   # noqa: BLE001 - the file is written; the swap is said, not fatal
                self.send(name, "process_note", f"write: the original of {os.path.basename(preview)} could not "
                          f"take the preview's place ({exc})")
        with self._lock:
            record["originals"] = {**(record.get("originals") or {}), **originals}
        return count

    def _panel_solo(self, name: str, words: List[str]) -> None:
        """solo <layer> [<member>]: that layer of the option in <target>.<member> (1) alone, as it is
        processed, rendered again with its units into the bachmcp.pshmbuffer~ <name>.solo (member 1);
        the state then says it ("solo": the panel plays it). On a thread; never inside a batch."""
        if not words:
            raise ValueError("solo <layer> [<member>]")
        member = 1
        if len(words) > 1 and words[-1].isdigit():
            member, words = int(words[-1]), words[:-1]
        layer = " ".join(words)
        with self._lock:
            instance = self._get(name)
            record = instance.rendered.get(member)
        if not record:
            raise ValueError(f"solo: option {member} is not rendered")
        target = f"{name}.solo"
        request = {**record["request"], "member": member, "fresh": False, "size": 0, "manifest": False,
                   "scope": self._scope(instance), "layer": layer, "solo_target": target}
        if record.get("materials"):
            request["pins"] = record["materials"]   # the same units as the option heard
        if record.get("originals"):
            request["originals"] = record["originals"]

        def work():
            self._stage(name, "layer alone", f"{layer} (option {member})")
            try:
                with self._batch(instance):
                    answer = self._ask(instance, {"solo": request}) or {"ok": False, "error": "the worker ended"}
            finally:
                self._stage(name, "")
            if not answer.get("ok"):
                self.send(name, "process_error", f"solo {layer}: {answer.get('error')}")
                return
            with self._lock:
                instance.error = ""
                instance.solo = {"seq": instance.solo.get("seq", 0) + 1, "layer": layer, "member": member,
                                 "target": target, "ms": answer.get("ms")}
            self._state_said(name)
        threading.Thread(target=work, name=f"bach-solo-{name}", daemon=True).start()

    # ── What the panel shows ────────────────────────────────────────── #

    def _stage(self, name: str, stage: str, detail: str = "", busy: bool = True) -> None:
        """Our code doing sound (not the model): what it is at now, for the panel's rendering line, said in
        the state as "stage" and "detail" ("" ends it). A batch says its own (rendering option k of n)."""
        with self._lock:
            batch = self._get(name).batch_said
            if stage:
                batch.update({"stage": stage, "detail": detail, "busy": busy, "stage_at": time.time()})
            else:
                for key in ("stage", "detail", "busy", "stage_at"):
                    batch.pop(key, None)
        self._state_said(name)

    def _state_said(self, name: str) -> None:
        """<name> buffer_state <dictionary>, to the panel, nothing on disk: {"name", "target", "options":
        the batch's size, "done", "rendering", "focus", "error", "pins", "candidates" ({role: {show, units,
        parent}}), "shown" ({seq, option, play}: a batch to hear), "solo" ({seq, layer, member, target,
        ms}), "members": [{"member", "option", "variation", "materials", "files", "layers", "values"}]}
        (worker.in_use: each file, where it comes from, its roles and layers)."""
        if not self.owner or not self.playground():
            return
        with self._saying:
            spec = self._recipe(name).get("params") or {}
            with self._lock:
                instance = self._get(name)
                members = []
                for member in sorted(instance.rendered):
                    record = instance.rendered[member]
                    request, used = record.get("request") or {}, record.get("in_use") or {}
                    members.append({"member": member, "option": int(request.get("option") or member),
                                    "values": _full(spec, {**(request.get("values") or {}), **(used.get("values") or {})}),
                                    "variation": request.get("variation"), "materials": record.get("materials") or {},
                                    "files": used.get("files") or [], "layers": used.get("layers") or {},
                                    **({"originals": True} if record.get("originals") else {})})
                batch = dict(instance.batch_said)
                if not batch.get("rendering") and not batch.get("busy"):
                    batch.pop("stage", None)     # the sound work is over: nothing to say
                    batch.pop("detail", None)
                state = _plain_state({"name": name, "target": instance.target, "focus": instance.focus, **batch,
                                      "error": instance.error, "note": getattr(instance, "note", ""), "pins": instance.pins,
                                      "candidates": instance.candidates, "shown": instance.shown,
                                      "solo": instance.solo, "members": members})
            self.send(name, "buffer_state", state)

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
        """_ask's sending, within the memory budget: the worker gets its share of it (the budget over the workers
        busy now, a helper over its batch's), and a helper stopped for memory while others ran tries once more
        when it is alone, with all of it: an option never fails for being rendered beside others."""
        budget = self._budget_gb()
        with self._busy_change:
            self._busy += 1
            sharing = max(self._busy, instance.share_of if instance.helper else 1)
        try:
            answer = self._ask_worker(instance, self._with_limit(request, budget / sharing if budget else 0.0))
        finally:
            with self._busy_change:
                self._busy -= 1
                self._busy_change.notify_all()
        if answer is not None and answer.get("memory") and budget and sharing > 1:
            with self._alone:   # those stopped take turns, each with no other worker running
                with self._busy_change:
                    self._busy_change.wait_for(lambda: self._busy == 0 or instance.stopped, timeout=self.timeout)
                    self._busy += 1
                try:
                    answer = self._ask_worker(instance, self._with_limit(request, budget))
                finally:
                    with self._busy_change:
                        self._busy -= 1
                        self._busy_change.notify_all()
        if answer is not None and answer.get("memory_gb"):
            with self._lock:   # the batch's heaviest worker: what the next batch of this recipe plans by
                self._peak_gb[instance.target] = max(float(answer["memory_gb"]),   # a lighter recipe: back in a few runs
                                                     0.8 * self._peak_gb.get(instance.target, 0.0))
        return answer

    @staticmethod
    def _with_limit(request: Dict[str, Any], gb: float) -> Dict[str, Any]:
        if gb <= 0 or len(request) != 1:
            return request
        kind, body = next(iter(request.items()))
        return {kind: {**body, "memory_limit_gb": round(gb, 2)}} if isinstance(body, dict) else request

    def _ask_worker(self, instance: _Instance, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        with self._lock:
            worker = instance.worker
            if worker is None or worker.poll() is not None:
                env = None
                if instance.helper:   # one of many at once: its share of the cores for numpy's libraries and numba
                    env = {**os.environ, **{k: str(self._helper_threads(instance.share_of)) for k in (
                        "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                        "NUMBA_NUM_THREADS")}}
                # a session of its own: the stop bachmcp.python sends its script's process group (closing or
                # reopening the patch) never reaches a worker inside an extension's call, which would leave its mark
                # and quarantine the extension (2026-12-13, the vowelizer: candidate 2 of extensions1 then failed on
                # every reopen). The runner ends its workers itself (close: _end, the marks cleared); a worker whose
                # runner is gone ends by itself (worker._watch_runner)
                worker = subprocess.Popen([self.python, WORKER], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env,
                                          text=True, bufsize=1, start_new_session=True)
                instance.worker, instance.answers = worker, queue.Queue()
                answers = instance.answers
                threading.Thread(target=self._read, args=(worker, answers), daemon=True).start()
            answers = instance.answers
        try:
            worker.stdin.write(json.dumps(request) + "\n")
            worker.stdin.flush()
        except (BrokenPipeError, OSError):
            return None
        limit = request_timeout(request, self.timeout)
        try:
            text = answers.get(timeout=limit)
        except queue.Empty:
            _end(worker)
            with self._lock:
                instance.worker = None
            return {"ok": False, "error": f"it did not finish within {limit:.0f} s"}
        if text is None:
            with self._lock:
                if instance.worker is worker:
                    instance.worker = None
            if instance.stopped:
                return None
            try:
                code = worker.wait(timeout=5)
            except subprocess.TimeoutExpired:
                code = None
            if code in (-9, 137):   # SIGKILL: the system took it, nearly always for its memory
                return {"ok": False, "error": "the worker was killed by the system, most likely for running out of "
                                              "memory: something in the recipe makes sounds without end (a chain "
                                              "applied many times, a stretch or slow-down repeated, many long "
                                              "sounds kept at once)"}
            return {"ok": False, "error": "the worker ended (a crash in a library?"
                                          + (f" exit {code}" if code is not None else "") + ")"}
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
