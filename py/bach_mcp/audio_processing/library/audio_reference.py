"""audio_reference: the sounds the patch holds as references (`import audio_reference`).

A buffer_reference instance in Max ([bachmcp.soundref <name>]) is a sound, or a group of sounds, in
shared memory under the instance's name: one bachmcp.shmbuffer~ <name>, or with @folder 1 a
bachmcp.pshmbuffer~ <name> (members <name>.1 .. <name>.N). It is only read: it has no conversation,
it is never the active instance; a buffer instance's recipe reads it here.

    ref = audio_reference.reference("pipo")     # the reference named so in the patch
    len(ref), ref.group                         # how many sounds; whether it is a group (a pshmbuffer~)
    s = ref.sound(sr)                           # its sound (a group: the first), an audio_compose.Sound
    s = ref.sound(sr, 3)                        # a group's third (from 1; -1: the last)
    ref.sounds(sr)                              # every one, in order
    ref.first(sr), ref.last(sr)                 # the first and the last (first and last frame of a sequence)
    c = ref.corpus()                            # its analysis: the same find() as a database
    c.find(level="attack", order="-peak_db", limit=8)
    ref.unit(2)                                 # member 2's file unit (its descriptors: unit["centroid_mean"] ...)
    audio_reference.names()                     # the references in the patch
    audio_reference.references()                # all of them

Its analysis is bachmcp.database's. When Max has analysed the reference's memories (the soundref's
[bachmcp.database] sends add_momentary memory <name>), that analysis is the one used: the core's own,
read from the momentary sounds Max publishes (audio_momentary), if they were made from the samples the
memories hold now. Otherwise (Max not running, the samples changed since) it is made in Python
(audio_processing/mirror.py) with the settings of the instance's own database. Either way a reference's
numbers are the database's numbers: its units can be
compared with the database's (near=, like=), searched by words (CLAP), taken apart into layers
(level "layer"), cut at its attacks (level "attack"). A material role takes from a reference as from a
database: "materials": {"hit": {"from": ["pipo"], "level": "attack"}} (its units' keys: "pipo:12").

Each sound is analysed once: the analysis is kept in <playground>/references/<name>/ (the sounds as
.wav, the analysis as <name>.db) and only the members whose samples changed are analysed again.

A Sound from a reference names it in its sources ({"reference": "pipo", "member": 2, ...}), so a
manifest says which reference a result was made from.
"""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import sys
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
if PY not in sys.path:
    sys.path.insert(1, PY)

from bach_mcp.utilities.shmbuffer import NoShmBuffer, PShmBuffer, ShmBuffer  # noqa: E402

FOLDER = "references"      # in the playground
INDEX = "index.json"       # <playground>/references/index.json: the names in the patch (the hub writes it)
STATE = "state.json"       # per reference: each member's serial, size and hash when it was last analysed
MODELS = True              # the analysis with its models (tags, CLAP, pitch) when they are there


class ReferenceError(Exception):
    """A reference that cannot be read; the message says what to do."""


# ── Where ─────────────────────────────────────────────────────────────── #

def _playground() -> str:
    import audio_corpus
    return audio_corpus._playground_folder()


def folder(name: str) -> str:
    """<playground>/references/<name>: its sounds as .wav and its analysis."""
    return os.path.join(_playground(), FOLDER, name)


def names() -> List[str]:
    """The buffer_reference instances in the patch, as the hub last wrote them ([] when it never did)."""
    path = os.path.join(_playground(), FOLDER, INDEX)
    try:
        with open(path, encoding="utf-8") as f:
            return [str(n) for n in json.load(f).get("references", [])]
    except (OSError, ValueError):
        return []


def write_names(playground: str, found: Sequence[str]) -> None:
    """<playground>/references/index.json with these names (the hub, whenever its map changes)."""
    if not playground:
        return
    where = os.path.join(playground, FOLDER)
    os.makedirs(where, exist_ok=True)
    path = os.path.join(where, INDEX)
    text = json.dumps({"references": list(found)}, indent=1)
    try:
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                return
    except OSError:
        pass
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".tmp", path)


# ── The memories ──────────────────────────────────────────────────────── #

def _memories(name: str) -> Tuple[bool, List[str]]:
    """(group, the memories' names): a pshmbuffer~ <name> gives <name>.1 .. N, a shmbuffer~ <name> itself."""
    try:
        poly = PShmBuffer(name)
    except NoShmBuffer:
        poly = None
    except ValueError:
        poly = None   # a name too long for a group is a single memory
    if poly is not None:
        try:
            return True, [poly.member(n) for n in range(1, len(poly) + 1)]
        finally:
            poly.close()
    try:
        ShmBuffer(name).close()
    except NoShmBuffer:
        known = names()
        said = f" (the references in the patch: {', '.join(known)})" if known else ""
        raise ReferenceError(f"no reference {name}: no bachmcp.soundref (shmbuffer~ or pshmbuffer~) holds "
                             f"a sound under that name{said}") from None
    except ValueError as exc:
        raise ReferenceError(f"reference {name}: {exc}") from None
    return False, [name]


def _read(memory: str) -> Tuple[np.ndarray, float, int]:
    """(samples (frames, channels) float32, sr, serial) of one memory, copied."""
    buf = ShmBuffer(memory)
    try:
        return np.array(buf.read(), dtype=np.float32, copy=True), float(buf.sr), int(buf.serial)
    finally:
        buf.close()


def _hash(x: np.ndarray, sr: float) -> str:
    h = hashlib.blake2b(digest_size=8)
    h.update(f"{x.shape}{sr}".encode())
    h.update(np.ascontiguousarray(x).tobytes())
    return h.hexdigest()


def _at(x: np.ndarray, rate: float, sr: Optional[float]) -> np.ndarray:
    if sr is None or int(sr) == int(rate) or not len(x):
        return x
    import soxr
    return soxr.resample(x, rate, sr, quality="HQ").astype(np.float32)


@contextlib.contextmanager
def _locked(where: str) -> Iterator[None]:
    """One analysis of a reference at a time (Max's runner and the hub's worker may both ask)."""
    os.makedirs(where, exist_ok=True)
    with open(os.path.join(where, ".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


# ── A reference ───────────────────────────────────────────────────────── #

class Reference:
    """The sound or the group of sounds of a buffer_reference instance (see the module's docstring)."""

    def __init__(self, name: str) -> None:
        self.name = str(name)
        self.group, self.memories = _memories(self.name)
        self._corpus = None

    def __len__(self) -> int:
        return len(self.memories)

    def __repr__(self) -> str:
        return f"<Reference {self.name}: {'a group of ' + str(len(self)) + ' sounds' if self.group else 'one sound'}>"

    def _index(self, n: int) -> int:
        count = len(self.memories)
        if count == 0:
            raise ReferenceError(f"reference {self.name} is an empty group: load sounds into it in Max")
        k = n + count + 1 if n < 0 else n
        if not 1 <= k <= count:
            raise ReferenceError(f"reference {self.name} has sounds 1 to {count}, not {n}")
        return k

    def _wav(self, n: int) -> str:
        return os.path.join(folder(self.name), f"{self.name}.{n}.wav" if self.group else f"{self.name}.wav")

    def samples(self, n: int = 1, sr: Optional[float] = None) -> Tuple[np.ndarray, float]:
        """(samples, rate) of sound n (from 1), at sr (None: the memory's own rate)."""
        x, rate, _ = _read(self.memories[self._index(n) - 1])
        return _at(x, rate, sr), float(sr or rate)

    def sound(self, sr: float = 48000, n: int = 1):
        """Sound n (from 1; -1: the last) as an audio_compose.Sound at sr, naming the reference."""
        import audio_compose
        k = self._index(n)
        x, rate = self.samples(k, sr)
        source = {"reference": self.name, "path": self._wav(k), "start_ms": 0.0,
                  "end_ms": round(len(x) * 1000.0 / rate, 3), **({"member": k} if self.group else {})}
        return audio_compose.Sound(x, rate, [source])

    def sounds(self, sr: float = 48000) -> list:
        return [self.sound(sr, n) for n in range(1, len(self) + 1)]

    def first(self, sr: float = 48000):
        return self.sound(sr, 1)

    def last(self, sr: float = 48000):
        return self.sound(sr, -1)

    # ── Its analysis ── #

    def db_path(self) -> str:
        return os.path.join(folder(self.name), f"{self.name}.db")

    def analyse(self, models: Optional[bool] = None) -> str:
        """Bring its analysis up to date (only the members whose samples changed) and give the .db's path."""
        import audio_corpus
        from bach_mcp.audio_processing import mirror
        where = folder(self.name)
        with _locked(where):
            settings = _database_settings(mirror)
            state_path = os.path.join(where, STATE)
            try:
                with open(state_path, encoding="utf-8") as f:
                    state = json.load(f)
            except (OSError, ValueError):
                state = {}
            if state.get("settings") != settings or state.get("group") != self.group:
                state = {"settings": settings, "group": self.group, "members": {}}
                for stale in (self.db_path(), self.db_path() + "-wal", self.db_path() + "-shm"):
                    with contextlib.suppress(FileNotFoundError):
                        os.remove(stale)
            known: Dict[str, Any] = state.get("members", {})
            sounds = []
            fresh: Dict[str, Any] = {}
            for k, memory in enumerate(self.memories, start=1):
                x, rate, serial = _read(memory)
                wav = self._wav(k)
                key = [serial, int(x.shape[0]), int(x.shape[1]), rate]
                was = known.get(str(k)) or {}
                digest = was.get("hash") if was.get("key") == key and os.path.isfile(wav) else _hash(x, rate)
                if digest != was.get("hash") or not os.path.isfile(wav):
                    import soundfile
                    soundfile.write(wav, x, int(round(rate)), subtype="FLOAT")
                fresh[str(k)] = {"key": key, "hash": digest}
                sounds.append((wav, x, rate, digest))
            # wavs of members gone (a group that shrank)
            for k in set(known) - set(fresh):
                with contextlib.suppress(FileNotFoundError):
                    os.remove(self._wav(int(k)))
            models = MODELS if models is None else bool(models)
            unchanged = fresh == known and os.path.isfile(self.db_path())
            # The core's own analysis, when Max made it (add_momentary memory <name>) of these very samples
            core = _momentary_analysis(self, fresh)
            if core is not None:
                if unchanged and state.get("from") == "momentary":
                    return self.db_path()   # the core's analysis of these samples, as it is
                _write_from_momentary(self, core)
                state.update({"members": fresh, "from": "momentary"})
                state.pop("models", None)
                _write_state(state_path, state)
                audio_corpus._open.pop(os.path.abspath(self.db_path()), None)
                self._corpus = None
                return self.db_path()
            if unchanged and (state.get("from") == "momentary" or state.get("models") == models):
                return self.db_path()   # nothing changed: the analysis as it is (the core's, kept after Max closed)
            for stale in (self.db_path(), self.db_path() + "-wal", self.db_path() + "-shm"):
                if state.get("from") == "momentary":   # the mirror starts afresh, not over the core's file
                    with contextlib.suppress(FileNotFoundError):
                        os.remove(stale)
            state["from"] = "mirror"
            db = mirror.MirrorDatabase(self.db_path(), settings)
            try:
                db.update(sounds, models=models)
            finally:
                close = getattr(db, "close", None)
                if close:
                    close()
            state["members"], state["models"] = fresh, models
            _write_state(state_path, state)
        audio_corpus._open.pop(os.path.abspath(self.db_path()), None)   # read afresh
        self._corpus = None
        return self.db_path()

    def corpus(self):
        """Its analysis as an audio_corpus.Corpus (analysed first if it changed): find(), near, levels."""
        import audio_corpus
        path = self.analyse()
        if self._corpus is None:
            self._corpus = audio_corpus.Corpus(path)
            audio_corpus._open[os.path.abspath(path)] = self._corpus
        return self._corpus

    def units(self, level: str = "file", fields: Any = None) -> list:
        """Its units at a level, in order of member then time."""
        c = self.corpus()
        found = c.find(level=level, order="start_ms", limit=100000, fields=fields)
        order = {os.path.abspath(self._wav(k)): k for k in range(1, len(self) + 1)}
        return sorted(found, key=lambda u: (order.get(os.path.abspath(u.path), 0), u.start_ms))

    def unit(self, n: int = 1, fields: Any = "all"):
        """Sound n's file unit: every descriptor of the whole sound (unit["lufs"], unit["tags"] ...)."""
        k = self._index(n)
        wav = os.path.abspath(self._wav(k))
        for u in self.units("file", fields):
            if os.path.abspath(u.path) == wav:
                return u
        raise ReferenceError(f"reference {self.name}: sound {k} has no analysis")

    def summary(self, limit: int = 12) -> str:
        """A few lines: what the reference is, each sound's length and character (for a prompt)."""
        head = (f"{self.name}: a group of {len(self)} sounds (pshmbuffer~)" if self.group
                else f"{self.name}: one sound (shmbuffer~)")
        if not len(self):
            return head + ", empty"
        try:
            files = self.units("file", "all")
            levels = self.corpus().levels
        except Exception as exc:  # noqa: BLE001 — the summary says why, the reference stays usable
            return f"{head}; not analysed ({type(exc).__name__}: {exc})"
        lines = [head]
        counts = _counts(self.corpus(), [u.file for u in files], [l for l in ("section", "attack", "layer") if l in levels])
        for i, u in enumerate(files[:limit], start=1):
            label = f"  {i}" if self.group else "  "
            lines.append(f"{label} {_describe_unit(u, counts.get(u.file, {}))}".rstrip())
        if len(files) > limit:
            lines.append(f"  ... and {len(files) - limit} more")
        return "\n".join(lines)


def _write_state(path: str, state: Dict[str, Any]) -> None:
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1)
    os.replace(path + ".tmp", path)


def _momentary_databases() -> List[str]:
    """The databases whose momentary sounds may hold a reference's analysis: the instance's own first,
    then any other the package's database folders have that Max has momentary sounds of now."""
    import audio_corpus
    import audio_momentary
    out: List[str] = []
    with contextlib.suppress(Exception):
        out.append(audio_corpus.corpus().path)
    for folder in audio_momentary._database_folders():
        if not os.path.isdir(folder):
            continue
        for root, _, files in os.walk(folder):
            for n in files:
                p = os.path.abspath(os.path.join(root, n))
                if n.endswith(".db") and p not in out and audio_momentary.info(p):
                    out.append(p)
    return out


def _momentary_analysis(ref: "Reference", fresh: Dict[str, Any]) -> Optional[bytes]:
    """The momentary sounds' database (bytes) of the database that has every member of `ref` analysed by
    the core from these very samples (memory:<memory>, its hash the memory's serial, frames and channels);
    None when none has (Max not running, add_momentary not sent, or the samples changed since)."""
    try:
        import sqlite3
        import audio_momentary
    except ImportError:
        return None
    wanted = {f"memory:{m}": "shm:{}:{}:{}".format(*fresh[str(k)]["key"][:3]) for k, m in enumerate(ref.memories, start=1)}
    if not wanted:
        return None
    for db in _momentary_databases():
        snap = audio_momentary.snapshot(db)
        if snap is None:
            continue
        conn = sqlite3.connect(":memory:")
        try:
            conn.deserialize(snap[1])
            marks = ", ".join("?" * len(wanted))
            have = dict(conn.execute(f"SELECT path, hash FROM files WHERE state = 'ok' AND path IN ({marks})", list(wanted)))
        except sqlite3.Error:
            continue
        finally:
            conn.close()
        if have == wanted:
            return snap[1]
    return None


def _write_from_momentary(ref: "Reference", data: bytes) -> None:
    """<name>.db from the core's analysis: the members' sounds alone, each at the path of its .wav."""
    import sqlite3
    conn = sqlite3.connect(":memory:")
    try:
        conn.deserialize(data)
        conn.execute("PRAGMA foreign_keys = ON")   # a file's units and parts go with it
        paths = {f"memory:{m}": ref._wav(k) for k, m in enumerate(ref.memories, start=1)}
        marks = ", ".join("?" * len(paths))
        conn.execute(f"DELETE FROM files WHERE path NOT IN ({marks})", list(paths))
        for name, wav in paths.items():
            conn.execute("UPDATE files SET path = ?, name = ? WHERE path = ?", (wav, os.path.basename(wav), name))
        conn.execute("DELETE FROM sources")
        conn.execute("DELETE FROM working")
        conn.execute("DELETE FROM meta WHERE key = 'momentary'")
        conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES('reference_from', 'bachmcp.database (momentary)')")
        conn.commit()
        target = ref.db_path()
        for stale in (target, target + "-wal", target + "-shm", target + ".tmp"):
            with contextlib.suppress(FileNotFoundError):
                os.remove(stale)
        conn.execute("VACUUM INTO ?", (target + ".tmp",))
        os.replace(target + ".tmp", target)
    finally:
        conn.close()


def _database_settings(mirror) -> Dict[str, Any]:
    """The analysis settings of the instance's own database (a reference is analysed as it was), else the core's."""
    import audio_corpus
    try:
        path = audio_corpus.corpus().path
    except Exception:  # noqa: BLE001 — no database: the core's defaults
        return dict(mirror.DEFAULTS)
    return dict(mirror.settings_of(path))


def _counts(c, files: List[int], levels: List[str]) -> Dict[int, Dict[str, int]]:
    out: Dict[int, Dict[str, int]] = {}
    if not files or not levels:
        return out
    marks = ", ".join("?" * len(files))
    for level in levels:
        for file, count in c.db.execute(f"SELECT file, count(*) FROM units WHERE level = ? AND file IN ({marks}) "
                                        "GROUP BY file", [level, *files]):
            out.setdefault(int(file), {})[level] = int(count)
    return out


def _num(u, key: str) -> Optional[float]:
    try:
        v = u[key]
    except Exception:  # noqa: BLE001
        return None
    return None if v is None or isinstance(v, (str, bytes, np.ndarray)) else float(v)


def _describe_unit(u, counts: Dict[str, int]) -> str:
    """One line of a file unit: length, channels, loudness, register, pitch, tags, its attacks and layers."""
    parts = [f"{u.duration_ms / 1000.0:.2f} s"]
    lufs, centroid, pitch = _num(u, "lufs"), _num(u, "centroid_mean"), _num(u, "pitch")
    if lufs is not None and np.isfinite(lufs):
        parts.append(f"{lufs:.0f} LUFS")
    if centroid is not None:
        parts.append(f"centroid {centroid:.0f} Hz")
    harmonic = _num(u, "harmonic_share")
    if harmonic is not None:
        parts.append(f"harmonic {harmonic:.2f}")
    if pitch is not None:
        parts.append(f"pitch {pitch:.0f} mc")
    for level, one in (("attack", "attack"), ("layer", "layer"), ("section", "section")):
        n = counts.get(level, 0)
        if n and not (level == "section" and n == 1):   # one section: the whole sound
            parts.append(f"{n} {one}{'' if n == 1 else 's'}")
    try:
        tags = u["tags"]
    except Exception:  # noqa: BLE001
        tags = None
    if isinstance(tags, list) and tags:
        words = [t.get("label") if isinstance(t, dict) else (t[0] if isinstance(t, (list, tuple)) else str(t)) for t in tags[:4]]
        parts.append("heard as " + "; ".join(w for w in words if w))   # labels have commas ("Violin, fiddle")
    return ", ".join(parts)


# ── Many ──────────────────────────────────────────────────────────────── #

_kept: Dict[str, Reference] = {}


def reference(name: Optional[str] = None) -> Reference:
    """The reference of this name (none: the only one in the patch)."""
    if name is None:
        known = names()
        if len(known) != 1:
            raise ReferenceError("name the reference: " + (", ".join(known) if known else "the patch has none"))
        name = known[0]
    name = str(name)
    was = _kept.get(name)
    try:
        group, memories = _memories(name)
    except ReferenceError:
        _kept.pop(name, None)
        raise
    if was is not None and (was.group, was.memories) == (group, memories):
        return was
    ref = Reference.__new__(Reference)
    ref.name, ref.group, ref.memories, ref._corpus = name, group, memories, None
    _kept[name] = ref
    return ref


def references() -> List[Reference]:
    """Every reference in the patch that holds a sound now."""
    out = []
    for n in names():
        try:
            out.append(reference(n))
        except ReferenceError:
            continue
    return out


def is_reference(name: str) -> bool:
    """Whether a name (in a material role's "from", a unit key) is a reference of the patch."""
    return str(name) in names()


def summaries(found: Optional[Sequence[str]] = None) -> str:
    """The prompt's REFERENCES block: each reference in a few lines ("" when there are none)."""
    listed = list(found) if found is not None else names()
    if not listed:
        return ""
    blocks = []
    for n in listed:
        try:
            blocks.append(reference(n).summary())
        except ReferenceError as exc:
            blocks.append(f"{n}: {exc}")
    return ("REFERENCES (buffer_reference instances; read them with audio_reference.reference(\"<name>\")):\n"
            + "\n".join(blocks))


__all__ = ["Reference", "ReferenceError", "reference", "references", "names", "is_reference", "summaries",
           "folder", "write_names"]
