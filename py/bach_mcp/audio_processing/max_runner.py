"""max_runner.py — the Python runner driven straight from Max: the only one that renders.

runner.ProcessRunner (one worker process per instance, slider drags coalesced into one run),
so a buffer instance's code iterates the same way whether the MCP server is running or not.
With the server, send_buffer_process asks this runner for its listen test through files (the
runner looks for the request itself: below) and the sound that test made becomes the first option
in the target when the patch then loads and runs the recipe: the recipe is rendered once, here,
with this runner's settings. The patch needs nothing for it. The settings are held here and published
in shared memory whenever they change; the server reads them there (what the model is told, what its
checks refuse).

    [bachmcp.python @python <the package's .venv/bin/python> @folder <the package>]
    run py/bach_mcp/audio_processing/max_runner.py

First tell it which instance it serves and where its files are:

    call set_name <instance>                         the instance this runner serves
    call playground <folder>                         where recipes/<instance>.py and .json are
                                                     (set_playground <folder>: the same)

Once both are known (after either one, in any order) it looks for the instance's files, says
what it found, and loads the code it found as try_load does (below):

    <instance> load_buffer_process <instance>.json   recipes/<instance>.py and its panel are there
    <instance> no_buffer_panel <instance>.json       the .py is there, its panel is not
    <instance> no_buffer_process <instance>.py       no process yet: prompt the instance for one
    load <instance>.py                               then, when the .py was there and it loaded; with
                                                     its .json too, a run follows whose options the
                                                     panel does not play (reopening a patch renders
                                                     the recipe's candidates again)

Then, with call (the hub's verbs). After set_name they take no instance name, the runner
serves that one (a first word equal to the name is dropped); without set_name, the instance
name comes first, as the hub takes them:

    call buffer_process_source [<name>] <shmbuffer>    the bachmcp.shmbuffer~ it reads (default <name>-in)
    call buffer_process_target [<name>] <pshmbuffer>   the bachmcp.pshmbuffer~ it writes (default <name>,
                                                       the instance's own name): a run's options are
                                                       .1 .. .N (variations); 17 characters at most.
                                                       A bachmcp.shmbuffer~ instead holds one sound:
                                                       each run makes option 1 only, into it.
                                                       No name (or none): the instance's name again.
                                                       Also buffer_settings target [<name>]
    call buffer_process_run [<name>]                   run recipes/<name>.py on its source
    call buffer_process_param [<name>] <param> <value> ...   a panel change: kept, then a run with auto_dump 1
    call auto_dump [<name>] 0|1                        0 (default): panel changes (params, qualities, pins)
                                                       are kept until buffer_process_run (the patch's bang);
                                                       1: each change runs
    call buffer_settings [<name>] <setting> <words> ...      soundfile_sources, fx, variations, use_only, use, database_mix ...
                                                       (settings.py); buffer_settings database <database> ...
                                                       is call database below, buffer_settings target <name>
                                                       is call buffer_process_target
    (masks: no message. [bachmcp.mask.1d] / [bachmcp.mask.2d] -> [bachmcp.shmdict <name>]: every run
     reads that memory when it starts, ac.mask("<mask>"). They travel with the recipe ("masks" in
     recipes/<name>.json): masks sent replace the recipe's; none sent (a patch reopened), the recipe's)
    call get_settings [<name>]                       every setting, as the words that set it again
                                                     → settings <dictionary>  (no name first:
                                                       {"name", "settings": {<setting>: [words]}},
                                                       settings.py as_words, with target, source
                                                       and auto_dump; [bachmcp.gui.buffersettings])
    call buffer_process_stop [<name>]                end the run in progress
    call buffer_panel [<name>] <verb> <words> ...      the panel's own verbs (runner.py): open, run,
                                                       candidate <n>|all, candidates <role> [<unit>],
                                                       pin <role> <unit> ..., unpin <role>,
                                                       solo <layer> [<member>] (into <name>.solo)
    call write [<name>] [<member>]                     <target>.<member> (1) made ready to be written to a
                                                       file: from Freesound previews, their originals
                                                       fetched and the member rendered again with them
                                                       (it stays so); then
                                                       → <name> write_buffer <member>   write it now
                                                       → <name> process_error write ...  (not written)
    call remove [<name>]                               stop it and end its worker
    call database [<name>] <database> ...              (or buffer_settings database ...)
                                                       the databases the recipe draws from and
                                                       analyses with (audio_corpus.corpus()):
                                                       a name: <playground>/databases/<name>(.db)
                                                       (sub/folder/name too); a full path
                                                       (absolute or ~/...): that file;
                                                       freesound: <playground>/databases/freesound.db
                                                       (a note when it is not there yet);
                                                       none, or no word (@database empty): no
                                                       database; with freesound 1 the recipe
                                                       draws from Freesound only. database:
                                                       bachmcp.toml's.
                                                       Sound-file folders set with buffer_settings
                                                       soundfile_sources stay.
                                                       → database <path> ... (as found)
                                                       → <name> error database: <why>  (nothing changed)

Loading and running are two things. load puts the recipe into the instance's worker (a Python
process of its own, kept between runs): recipes/<name>.py is executed, its imports and what it
loads at the top, and no sound is processed; the panel values kept from an older version are
dropped, so the recipe starts at its declared values. A run says nothing about loading; if
the file was not loaded, or changed on disk since, the worker executes it first, quietly.

    call load [<name>]                               → load <name>.py         (to [route load];
                                                       <name>.py is taken as <name>)
                                                     → <name> process_error <why>  (no file, a
                                                       syntax error, a failed import: with its line)

What send_buffer_process asks, without Max: it writes the draft and a request into
.<name>.listen.json in the scratch folder (utilities/scratch.py); this runner looks for it every LISTEN_POLL_SECONDS
(runner.answer_listens), says it took it in .<name>.listening.json ({"id"}) at once, runs the
listen test (checked on the test sound, run on the real source with this runner's settings,
described; nothing reaches the target) and writes its answer into .<name>.listened.json. Once the
file passed and is saved the server sends Max <name> load_buffer_process <name>.json, and the patch
does what it always did, load then buffer_process_run: the load keeps the listened sound, and that
run puts it into <target>.1 as it is (and the options its material check made, when they are the
batch's) and renders only the other options (runner.commit). Nothing is rendered twice. A run with
nothing listened to (or another file, or the panel moved) runs as always.

    call listen [<name>] <id>                        the same listen test, asked by a message
                                                     → <name> listening <id>, <name> listened <id>
    call commit [<name>]                             load + the run above, in one verb
    call try_load [<name>]                           the same, silent (as the algorithm runner's
                                                     try_load_algo): load <name>.py if it loads,
                                                     nothing otherwise (why: in the log). Before
                                                     the name or the playground is known it waits
                                                     and is tried when both are: the order things
                                                     arrive in does not matter.
A failed load or try_load changes nothing: the values kept stay.

    call rescan_extensions                           <playground>/extensions read and tested again (also
                                                     done when the playground is set: extensions.py); the
                                                     next run uses what it finds. One line per extension
                                                     in the log (not used: why)

What comes out of the left outlet besides is what the hub sends Max, word for word:

    <name> processing
    <name> processed <ms> <frames> <channels> <sr>
    <name> processed_variations <count>
    <name> process_note <text>
    <name> process_error <text>
    <name> process_stopped
    <name> error <text>                              a setting refused
    set <param> <value...>                           a value for the panel (no name first)
    buffer_state <dictionary>                        what the panel shows: the options, their files and
                                                     layers, candidates, pins, what to play (no name first)
    set_name <instance>                              the name taken
    playground <folder>                              the playground taken (set_playground <folder>
                                                     when it came as set_playground)

A new set_name ends the worker of the previous name. eof (or closing the patch) ends every
worker and the script. The workers run with the same Python as this script. bachmcp_max sits
in this folder, so it is imported from here.
"""

from __future__ import annotations

import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))  # the bach_mcp package

from bachmcp_max import loop, on, out  # noqa: E402

from bach_mcp.audio_processing import extensions  # noqa: E402
from bach_mcp.audio_processing.runner import ProcessRunner, sound_models  # noqa: E402
from bach_mcp.audio_processing.settings import local_path  # noqa: E402

playground = ""
name = ""  # the instance this runner serves (set_name); "" until then
_waiting = None  # a try_load before the name or the playground: its name ("": the set one), tried when both are known


def _words(values) -> list:
    """Arguments as the hub gets them from Max: words (the runner reads numbers back)."""
    return [str(v) for v in values]


def _who(verb: str, args: tuple, least: int = 0):
    """(instance, the rest): the set name, or without one the first argument. With a set name,
    a first argument equal to it is dropped, so lines written name-first still work."""
    if name:
        rest = args[1:] if args and str(args[0]) == name else args
    elif args:
        return str(args[0]), args[1:]
    else:
        raise TypeError(f"{verb} needs the instance name first (or call set_name <instance> before)")
    if len(rest) < least:
        raise TypeError(f"{verb}: {least} argument{'s' if least > 1 else ''} after the name at least")
    return name, rest


def _search() -> None:
    """With a name and a playground: say whether recipes/<name>.py and its panel exist, and
    load the .py found (silently, as try_load: load <name>.py only if it loads)."""
    if not (name and playground):
        return
    runner.publish(name)   # the settings where the server reads them, from the start
    folder = os.path.join(playground, "recipes")
    if not os.path.isfile(os.path.join(folder, f"{name}.py")):
        out(name, "no_buffer_process", f"{name}.py")
        return
    if not os.path.isfile(os.path.join(folder, f"{name}.json")):
        out(name, "no_buffer_panel", f"{name}.json")
    else:
        out(name, "load_buffer_process", f"{name}.json")
        _load(name, quiet=True, then_run=True)   # a recipe with its panel: its options rendered, not played
        return
    _load(name, quiet=True)


def _send(*said) -> None:
    """The runner's lines, as the hub sends them (<name> first); the panel's (set, buffer_state)
    without the name: [routepass set buffer_state] sends them to the panel."""
    if len(said) > 1 and said[1] in ("set", "buffer_state"):
        said = said[1:]
    out(*said)


def _models() -> tuple:
    """(the sound models of bachmcp.toml [audio], whether to describe sounds with them): the listen
    test describes the result here, as the server used to. ({}, True) without a config."""
    try:
        from bach_mcp.config import load_config
        audio = load_config().audio
        return sound_models(audio), bool(getattr(audio, "sound_analysis", True))
    except Exception as exc:  # noqa: BLE001 — described without the models, said in the log
        print(f"max_runner: no sound models ({type(exc).__name__}: {exc})", file=sys.stderr, flush=True)
        return {}, True


_found_models, _analysis = _models()
runner = ProcessRunner(_send, lambda: playground, models=_found_models, analysis=_analysis)


@on
def set_name(instance):
    """The instance this runner serves: the verbs then take no name."""
    global name
    instance = str(instance).strip()
    if not instance:
        raise ValueError("set_name needs an instance name")
    if name and name != instance:
        runner.forget(name)  # the old name's worker and what was kept for it
    name = instance
    out("set_name", name)
    _search()
    _try_waiting()


def _set_playground(path, verb: str) -> None:
    """The folder of the instances' files: recipes/<name>.py and recipes/<name>.json."""
    global playground
    folder = os.path.abspath(local_path(str(path)))  # Max's "Macintosh HD:/..." too
    if not os.path.isdir(folder):
        raise ValueError(f"no folder {folder}")
    if folder != playground:   # the user's extensions: found and tested in the background, waited for by a run
        extensions.start(folder, _said_extensions)
    playground = folder
    out(verb, folder)
    _search()
    _try_waiting()


def _said_extensions(made) -> None:
    """Only the extensions that are not used reach the Max console: the ready ones are said nowhere,
    nor the quarantined ones (the web page says them)."""
    for text in made.report():
        if ": not used: " in text and ": not used: quarantined" not in text:
            print(f"max_runner: {text}", file=sys.stderr, flush=True)


@on
def rescan_extensions(*args):
    """<playground>/extensions read and tested again; the next run uses what is ready."""
    if not playground:
        raise ValueError("rescan_extensions: no playground yet")
    extensions.rescan(playground, _said_extensions)


@on("playground")
def set_playground_folder(path):
    _set_playground(path, "playground")


@on
def set_playground(path):
    _set_playground(path, "set_playground")


def _bare(args: tuple) -> tuple:
    """load pepe.py is load pepe: the first word without its .py."""
    if args and str(args[0]).endswith(".py"):
        return (str(args[0])[:-3],) + tuple(args[1:])
    return args


_loaded = threading.Event()   # no load in progress (a run after a listen test waits for the load before it)
_loaded.set()


def _load(who: str, quiet: bool, then_run: bool = False) -> None:
    """recipes/<who>.py into its worker, on a thread of its own (a slow import never holds up a
    stop or a param): load <who>.py when it loaded; otherwise process_error, or with quiet only
    the log (try_load). then_run: once loaded, a batch whose options the panel does not play
    (a patch opened on a recipe it had: its candidates there again). After a listen test, the sound it made stays in the worker for the run
    that follows (buffer_process_run commits it)."""
    global _waiting
    _waiting = None  # a load of any kind: an earlier try_load waits no more
    _loaded.clear()

    def work():
        try:
            answer = runner.load(who, keep_listen=runner.has_listened(who))
        finally:
            _loaded.set()
        if answer.get("ok"):
            out("load", f"{who}.py")
            if then_run:
                runner.run(who, play=False)   # waits settle + quiet: the settings and panel values resent meanwhile
            return
        where = f"line {answer['line']}: " if answer.get("line") else ""
        if quiet:
            print(f"try_load: {who}.py skipped, {where}{answer.get('error', 'it failed')}", file=sys.stderr, flush=True)
        else:
            out(who, "process_error", where + answer.get("error", "it failed"))
    threading.Thread(target=work, name=f"bach-load-{who}", daemon=True).start()


LOAD_WAIT_SECONDS = 300.0     # a run after a listen test waits so long at most for the load sent before it
LISTEN_POLL_SECONDS = 0.2     # how often the runner looks for a listen request of send_buffer_process


def _watch_listens() -> None:
    """send_buffer_process's listen tests, found by the runner itself in the scratch folder (runner.
    answer_listens): nothing goes through the patch, which only loads and runs as it always did."""
    while True:
        try:
            if name and playground:
                runner.answer_listens(name)
        except Exception as exc:  # noqa: BLE001 — said in the log; the watch goes on
            print(f"listen: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
        time.sleep(LISTEN_POLL_SECONDS)


@on
def load(*args):
    """recipes/<name>.py into its worker; a failure is said (process_error)."""
    who, _ = _who("load", _bare(args))
    _load(who, quiet=False)


@on
def try_load(*args):
    """load, silent: a recipe that cannot be loaded is ignored (said in the log). Without a name
    or a playground yet, it waits for them."""
    global _waiting
    args = _bare(args)
    if name:
        who = name
    else:
        who = str(args[0]) if args else ""
    if who and playground:
        _load(who, quiet=True)
    else:
        _waiting = who
        print(f"try_load: waits for {'the playground' if who else 'set_name'}", file=sys.stderr, flush=True)


@on
def listen(*args):
    """send_buffer_process's listen test, run here (see the module's docstring): <name> listening <id> at
    once, <name> listened <id> when its answer is in .<name>.listened.json in the scratch folder."""
    who, rest = _who("listen", args)
    request_id = str(rest[0]) if rest else ""
    runner._listens_taken[who] = request_id   # taken here: the watch (_watch_listens) leaves it
    out(who, "listening", request_id)

    def work():
        runner.listen_request(who, request_id)
        out(who, "listened", request_id)
    threading.Thread(target=work, name=f"bach-listen-{who}", daemon=True).start()


@on
def commit(*args):
    """After load_buffer_process: the recipe loaded, then what its listen test made into the target, the
    other options rendered after it; nothing listened to (or another file): loaded and run."""
    global _waiting
    who, _ = _who("commit", _bare(args))
    _waiting = None

    def work():
        answer = runner.load(who, keep_listen=True)   # the listened sound stays for the commit below
        if not answer.get("ok"):
            where = f"line {answer['line']}: " if answer.get("line") else ""
            out(who, "process_error", where + answer.get("error", "it failed"))
            return
        out("load", f"{who}.py")
        if not runner.commit(who):   # True also when stopped meanwhile: nothing run instead
            runner.run(who)
    threading.Thread(target=work, name=f"bach-commit-{who}", daemon=True).start()


def _try_waiting() -> None:
    """A try_load that came early, now that the name or the playground arrived."""
    if _waiting is None:
        return
    who = _waiting or name
    if who and playground:
        _load(who, quiet=True)


@on
def buffer_process_source(*args):
    who, rest = _who("buffer_process_source", args, 1)
    runner.set_source(who, str(rest[0]))


@on
def buffer_process_target(*args):
    who, rest = _who("buffer_process_target", args)
    _set_target(who, _words(rest))


def _set_target(who: str, words: list) -> None:
    """call buffer_process_target and buffer_settings target: the memory the instance writes; no name
    (or none): the instance's own name, the default."""
    if len(words) > 1:
        out(who, "error", "target: one name, a bachmcp.pshmbuffer~ or a bachmcp.shmbuffer~ (none: the instance's name)")
        return
    runner.set_target(who, words[0] if words and words[0].lower() != "none" else who)


@on
def buffer_process_run(*args):
    """A run. Right after a listen test (the patch's load + run on load_buffer_process), the sound
    that test made becomes the first option and only the others are rendered (runner.commit), once
    the load sent before this run is done; otherwise, or when there is nothing to commit, a run."""
    who, _ = _who("buffer_process_run", args)
    if not runner.has_listened(who):
        runner.run(who)
        return

    def work():
        _loaded.wait(LOAD_WAIT_SECONDS)
        if not runner.commit(who):   # True also when stopped meanwhile: nothing run instead
            runner.run(who)
    threading.Thread(target=work, name=f"bach-commit-{who}", daemon=True).start()


@on
def auto_dump(*args):
    """auto_dump [<name>] 0|1: 1, a panel change runs; 0 (the default), it waits for buffer_process_run (bang)."""
    who, rest = _who("auto_dump", args, 1)
    runner.set_auto(who, str(rest[0]).strip() not in ("0", "0.0", "off", "false"))


@on
def buffer_process_param(*args):
    who, rest = _who("buffer_process_param", args, 2)
    runner.set_param(who, str(rest[0]), _words(rest[1:]))


@on
def buffer_settings(*args):
    who, rest = _who("buffer_settings", args, 1)
    if not rest:   # a value with no setting before the name is set ("buffer_settings 2"): said, nothing set
        print(f"buffer_settings {' '.join(map(str, args))}: a setting and its value, e.g. buffer_settings channels 2",
              file=sys.stderr, flush=True)
        return
    key = str(rest[0]).lower()
    if key == "database":   # the same as call database, for this instance
        _set_database(who, _words(rest[1:]))
        return
    if key == "target":     # the same as call buffer_process_target
        _set_target(who, _words(rest[1:]))
        return
    if key == "source":     # the same as call buffer_process_source; none: the default (<name>-in)
        words = _words(rest[1:])
        if words and words[0].lower() != "none":
            runner.set_source(who, words[0])
        return
    if key == "candidates":   # the patch's attribute name for variations: how many options a run makes
        rest = ("variations",) + tuple(rest[1:])
    if key == "database_levels":   # the patch's attribute name for database_level
        rest = ("database_level",) + tuple(rest[1:])
    why = runner.set_setting(who, str(rest[0]), _words(rest[1:]))
    if why:
        out(who, "error", why)


@on
def get_settings(*args):
    """get_settings [<name>]: settings <dictionary>, what [bachmcp.gui.buffersettings] shows."""
    who, _ = _who("get_settings", args)
    out("settings", {"name": who, "settings": runner.settings_words(who)})


@on
def buffer_panel(*args):
    """The panel's verbs (runner.py: open, run, candidate, candidates, pin, unpin, solo)."""
    who, rest = _who("buffer_panel", args, 1)
    runner.panel(who, str(rest[0]), _words(rest[1:]))


@on
def buffer_process_stop(*args):
    who, _ = _who("buffer_process_stop", args)
    runner.stop(who)


@on
def write(*args):
    who, rest = _who("write", args)
    runner.write(who, int(float(rest[0])) if rest else 1)


@on
def remove(*args):
    who, _ = _who("remove", args)
    runner.forget(who)


def _database_word(word: str) -> str:
    """One word of database: freesound and none as they are; a full path (absolute or ~/...),
    that file; anything else, <playground>/databases/<word>(.db). Raises ValueError when there
    is no such file."""
    low = word.lower()
    if low in ("freesound", "none", "database"):
        return low
    path = local_path(word)  # Max's "Macintosh HD:/..." too
    if not os.path.isabs(path):
        if not playground:
            raise ValueError(f"{word}: no playground yet (call playground <folder>), or give a full path")
        path = os.path.join(playground, "databases", word if word.lower().endswith(".db") else word + ".db")
    path = os.path.abspath(path)
    if not path.lower().endswith(".db"):
        raise ValueError(f"{word} is not a database (a .db file)")
    if not os.path.isfile(path):
        raise ValueError(f"no database {word} ({path})")
    return path


@on
def database(*args):
    """The databases the instance's recipe may draw from: see the module's docstring."""
    who, words = _who("database", args)
    _set_database(who, _words(words))


def _set_database(who: str, words: list) -> None:
    """call database and buffer_settings database: the instance's soundfile_sources become these
    databases, its sound-file folders kept, and Freesound kept when it was on (freesound 1 comes
    before database at load: only freesound 0 takes it off). No word (@database empty) is none:
    no database, so with freesound 1 the material comes from Freesound alone."""
    try:
        found = [_database_word(w) for w in words] or ["none"]   # no word: no database (his rule 2026-12-11)
    except ValueError as exc:
        out(who, "error", f"database: {exc}")
        return
    if "none" in found:
        found = [w for w in found if w != "none"]
    current = runner.settings(who)
    kept = current.paths()                                           # sound-file folders stay
    if current.freesound and "freesound" not in found:               # and Freesound, when it was on
        kept = kept + ["freesound"]
    why = runner.set_setting(who, "soundfile_sources", (found + kept) or ["none"])
    if why:
        out(who, "error", f"database: {why}")
        return
    out("database", *(found or ["none"]))
    if "freesound" in found and playground and not os.path.isfile(os.path.join(playground, "databases", "freesound.db")):
        out(who, "process_note", "freesound: nothing found and analysed yet (databases/freesound.db)")


if __name__ == "__main__":
    import signal
    try:   # the MP3 decoder's line per damaged frame (Freesound previews analysed here), dropped
        from bach_mcp.utilities.quiet import filter_stderr
        filter_stderr()
    except Exception:  # noqa: BLE001 - the plain stderr then
        pass

    def _terminated(signum, frame):  # stop's second step (SIGTERM): said, then the same end
        print("max_runner: terminated (SIGTERM)", file=sys.stderr, flush=True)
        raise SystemExit(128 + signal.SIGTERM)  # 143, as a shell says it
    signal.signal(signal.SIGTERM, _terminated)
    threading.Thread(target=_watch_listens, name="bach-listen-watch", daemon=True).start()
    try:
        loop()
    finally:
        runner.close()   # every worker ends with the script
        print("max_runner: ended, its workers too", file=sys.stderr, flush=True)
