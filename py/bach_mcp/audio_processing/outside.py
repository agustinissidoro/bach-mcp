"""The sounds of use / use_only that no declared database holds: analysed into
<playground>/databases/<instance>.db, which the instance then draws them from (his rule 2026-12-13).

The analysis is the one of the first declared database (its stored settings), bachmcp.database's
defaults when there is none. A database made here carries meta made_for = <instance>: it is never taken
as the default database, and it is built again when the declared database's analysis changes."""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import threading
import time
import unicodedata
from typing import Any, Callable, Dict, List, Optional, Tuple

MARK = "made_for"
WAIT_SECONDS = 90.0   # how long a run waits for the analysis before it draws from what is analysed by then
_jobs: Dict[str, threading.Thread] = {}               # per database: the analysis running
_progress: Dict[str, Tuple[List[str], float]] = {}    # per database: its files, when it started
_guard = threading.Lock()


def _corpus():
    """The library's audio_corpus (it imports its neighbours by name: their folder on the path)."""
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library")
    if folder not in sys.path:
        sys.path.append(folder)
    import audio_corpus
    return audio_corpus


def instance_db(playground: str, name: str) -> str:
    return os.path.abspath(os.path.join(playground, "databases", f"{name}.db"))


def _query(db: str, sql: str, write: bool = False) -> List[tuple]:
    """[] when the database cannot be read."""
    try:
        # read-write with query_only, not mode=ro: see Corpus.__init__
        c = sqlite3.connect(f"file:{db}?mode=rw", uri=True)
        try:
            if not write:
                c.execute("PRAGMA query_only = 1")
            rows = c.execute(sql).fetchall()
            c.commit()
            return rows
        finally:
            c.close()
    except sqlite3.Error:
        return []


def _key(path: str) -> str:
    return unicodedata.normalize("NFC", path)


def wanted(settings: Any) -> List[str]:
    """The files and folders use_only, use_only layer and use name (unit keys are in a database already)."""
    paths = list(settings.only) + [p for files in settings.only_layers.values() for p in files]
    paths += [p for p in settings.place if isinstance(p, str) and os.path.isabs(p)]
    return list(dict.fromkeys(paths))


def _files(settings: Any, path: str) -> List[str]:
    audio_corpus = _corpus()
    files = audio_corpus.files_in([path])
    if not settings.only_recursive and path in settings.only and os.path.isdir(path):
        files = [f for f in files if os.path.dirname(f) == path.rstrip("/")]
    return files


def _declared(settings: Any, playground: str) -> List[Tuple[str, Dict[str, List[str]]]]:
    """The declared databases that are there, with their folder rules, in source order."""
    audio_corpus = _corpus()
    out = []
    for path, rules in settings.declared().items():
        if not path:
            try:
                path = audio_corpus.database_path(playground)
            except audio_corpus.CorpusError:
                continue
        if os.path.isfile(path):
            out.append((os.path.abspath(path), rules))
    return out


def _allowed(path: str, rules: Dict[str, List[str]]) -> bool:
    def under(folder: str) -> bool:
        folder = _key(folder.rstrip("/"))
        if os.path.isabs(folder):
            return path == folder or path.startswith(folder + "/")
        return f"/{folder.strip('/')}/" in path
    return (not rules["in"] or any(under(f) for f in rules["in"])) and not any(under(f) for f in rules["out"])


def find(settings: Any, playground: str, name: str) -> Tuple[List[str], List[str]]:
    """(paths, files): the files of use / use_only that no declared database holds (but the instance's
    own), and the paths of the settings that have some."""
    asked = wanted(settings)
    if not asked or not playground or not name:
        return [], []
    own = instance_db(playground, name)
    held: List[Tuple[set, Dict[str, List[str]]]] = []
    for db, rules in _declared(settings, playground):
        if db != own:
            held.append(({_key(r[0]) for r in _query(db, "SELECT path FROM files WHERE state = 'ok'")}, rules))
    paths, files = [], []
    for path in asked:
        missing = [f for f in _files(settings, path)
                   if not any(_key(f) in known and _allowed(_key(f), rules) for known, rules in held)]
        if missing:
            paths.append(path)
            files += missing
    return paths, list(dict.fromkeys(files))


def _analysis(db: str) -> Optional[Dict[str, Any]]:
    rows = _query(db, "SELECT value FROM meta WHERE key = 'settings'")
    try:
        return json.loads(rows[0][0]) if rows else None
    except ValueError:
        return None


def made(db: str) -> bool:
    """True for a database made here."""
    return bool(_query(db, f"SELECT value FROM meta WHERE key = '{MARK}'"))


def _todo(own: str, files: List[str]) -> List[str]:
    """Those of files not in own yet, or changed in size since."""
    sizes = {_key(p): s for p, s in _query(own, "SELECT path, size FROM files")} if os.path.isfile(own) else {}
    return [f for f in files if sizes.get(_key(f)) != os.path.getsize(f)]


def _done(own: str, todo: List[str]) -> int:
    ok = {_key(r[0]) for r in _query(own, "SELECT path FROM files WHERE state = 'ok'")}
    return sum(1 for f in todo if _key(f) in ok)


def _analyse(settings: Any, playground: str, name: str, todo: List[str], say: Callable[[str], None]) -> None:
    """todo analysed into the instance's database (in a thread of its own: see ensure)."""
    from . import database_core
    own = instance_db(playground, name)
    declared = _declared(settings, playground)
    template = next((a for a in (_analysis(db) for db, _ in declared if db != own) if a), None)
    mine = os.path.isfile(own) and made(own)
    if mine and template and own not in [db for db, _ in declared] and _analysis(own) != template:
        say(f"{name}.db: the declared database's analysis is another now: built again")
        for end in ("", "-wal", "-shm"):
            if os.path.exists(own + end):
                os.remove(own + end)
        todo = _todo(own, todo)
    new = not os.path.isfile(own)
    os.makedirs(os.path.dirname(own), exist_ok=True)
    say(f"analysing {len(todo)} sound{'s' if len(todo) != 1 else ''} outside the databases into "
        f"databases/{name}.db" + ("" if template else " (default analysis)"))
    try:
        database_core.add(own, todo, recursive=False, settings=template)
    finally:
        if new and os.path.isfile(own):
            quoted = name.replace("'", "''")
            _query(own, f"INSERT OR REPLACE INTO meta(key, value) VALUES('{MARK}', '{quoted}')", write=True)
    ok = {_key(r[0]) for r in _query(own, "SELECT path FROM files WHERE state = 'ok'")}
    failed = [f for f in todo if _key(f) not in ok]
    say(f"databases/{name}.db: {len(todo) - len(failed)} analysed"
        + (f", {len(failed)} could not be ({', '.join(os.path.basename(f) for f in failed[:5])})" if failed else ""))


def _job(settings: Any, playground: str, name: str, todo: List[str], say: Callable[[str], None]) -> None:
    try:
        _analyse(settings, playground, name, todo, say)
    except Exception as exc:  # noqa: BLE001 - said: the runs go on with what is analysed
        say(f"use: not analysed ({exc})")


def ensure(settings: Any, playground: str, name: str, say: Callable[[str], None],
           wait: float = WAIT_SECONDS) -> str:
    """The files of use / use_only that no declared database holds, analysed into the instance's database
    (those already there and unchanged in size are not analysed again). The analysis runs in a thread of
    its own, one per database, and the run waits for it at most `wait` seconds: a folder of thousands of
    sounds takes an hour or more the first time, far past the run's own limit (2026-12-14: 1979 bird
    sounds, ~22 a minute; the tool gave up at 11 min and the run with it). Past `wait` the run draws from
    what is analysed by then, and each run after from what is analysed by its time. Returns "" when
    everything is analysed, else the note that says how far it is (also said to Max)."""
    own = instance_db(playground, name)
    with _guard:
        job = _jobs.get(own)
        if job is None or not job.is_alive():
            _, files = find(settings, playground, name)
            todo = _todo(own, files) if files else []
            if not todo:
                return ""
            job = threading.Thread(target=_job, args=(settings, playground, name, todo, say),
                                   name=f"bach-outside-{name}", daemon=True)
            _jobs[own] = job
            _progress[own] = (todo, time.monotonic())
            job.start()
    job.join(max(0.0, wait))
    if not job.is_alive():
        return ""
    todo, started = _progress[own]
    done = _done(own, todo)
    rate = done / max(1.0, time.monotonic() - started)
    left = f" (about {(len(todo) - done) / rate / 60:.0f} min left)" if rate > 0 else ""
    note = (f"databases/{name}.db: {done} of {len(todo)} sounds of use / use_only analysed so far{left}; "
            "this run draws only from those, the analysis goes on in the background and each run after draws "
            "from what is analysed by then")
    say(note)
    return note
