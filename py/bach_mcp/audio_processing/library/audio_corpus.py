"""audio_corpus: the sound database (bachmcp.database's file) read from Python (`import audio_corpus`).

    corpus = audio_corpus.corpus()                # the database of bachmcp.toml [audio] (or Corpus(path))
    hits = corpus.find(text="a metal plate struck", level="event", where={"duration_ms": [200, 2000]}, limit=20)
    s = hits[0].sound(sr)                         # an audio_compose.Sound: the samples, and where they come from

find() speaks the query language of bachmcp.database (query.cpp), with words added:

    text     words: the files that sound most like them (CLAP, the database's own; the first
             `text_files` of them), then their units at `level`. Each unit has `similarity`, its
             file's cosine to the words (-1..1; compare within one search, not between searches),
             both centred so that no file comes first for any words.
    like     samples or a Sound: the files that sound most like it (the same CLAP, sound against
             sound), used as `text` is. With both, the two are summed.
             corpus.timbre(x, sr) gives {"mfcc_mean": ...} of any samples, for `near`: units with
             the timbre of a sound that is not in the database (a layer, a result, the source).
    level    "file", "section", "event", "phase", "grid", or a list of them (default: all)
    where    {key: condition}, all must hold: a number or a text (equal), [min, max] (None: no bound),
             ["a", "b"] (one of these texts), {"min": .., "max": ..}. Keys: any descriptor,
             start_ms, end_ms, duration_ms, level, parent, file, id, "path" (the file's path
             contains it), "name" (the file's name is it).
    near     {"unit": <id or Unit>, "by": ["mfcc_mean", ...]} units like that one (default by
             mfcc_mean: timbre), or {key: number or [numbers]} units near these values. Each key is
             standardized over the candidates. Each unit has `distance`.
    order    "key" (rising), "-key" (falling), "random" (rng: its chances; none: the run's);
             default: by distance with near, by similarity with text, else as stored
    limit    how many (20)
    per_file at most so many units of one file (None: no bound). With words, the best files have
             many units each: per_file=1 or 2 spreads a search over more files.
    fields   descriptors to bring along ("all": every one); a unit always has id, file, path, name,
             level, parent, start_ms, end_ms, duration_ms, and the keys the query names

Freesound: the sounds found there (bachmcp.server.freesound.js fetches their previews and originals, bachmcp.database
analyses them into <playground>/databases/freesound.db) are one more database:

    fs = audio_corpus.freesound()                 # the same find(), on what was found on Freesound
    audio_corpus.freesound_info(unit)             # its id, name, author, license, url ({} for other sounds)

A unit's descriptors are read as unit["pitch"], unit["streams"] ...; one the unit does not have
(a texture descriptor of a short unit, the pitch of a noise) is None. A file not analysed with the
database's current core has none of the newer descriptors: `where` on them leaves it out.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import sys
from collections import OrderedDict
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple, Union

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
if PY not in sys.path:
    sys.path.insert(1, PY)   # bach_mcp (listen.py's CLAP, the config's model folders)

LEVELS = ("file", "section", "event", "phase", "grid")
BASE = ("id", "file", "level", "parent", "start_ms", "end_ms", "duration_ms")
RANDOM_DRAWS = 50000  # a random search draws so many ids at most (any unit equally) before it reads every match
NEAR_KEPT = 3         # near searches whose candidates stay in memory (the same search at each panel move)
# Captions that fit any sound: what they share is taken out of a search's words (files_like)
GENERIC = ("a sound", "a recording", "an audio clip", "a sound effect", "music", "noise", "ambience",
           "an instrument", "a field recording", "a voice", "a texture", "a loop", "a short sound",
           "a long sound", "an electronic sound", "a natural sound")


class CorpusError(Exception):
    pass


class Unit:
    """One unit of the database: a span of a file, with the descriptors asked for."""

    def __init__(self, corpus: "Corpus", row: Dict[str, Any]) -> None:
        self.corpus = corpus
        self.id, self.file, self.level, self.parent = row["id"], row["file"], row["level"], row["parent"]
        self.path, self.name = row["path"], row["name"]
        self.start_ms, self.end_ms = float(row["start_ms"]), float(row["end_ms"])
        self.duration_ms = self.end_ms - self.start_ms
        self.values = {k: v for k, v in row.items() if k not in ("path", "name")}
        self.similarity: Optional[float] = None
        self.distance: Optional[float] = None
        self.style: Optional[float] = None   # its closeness to the style reference (audio_style.Reference.rank)
        self.role: Optional[str] = None   # the recipe's material role it was taken for (audio_compose.material)

    def __getitem__(self, key: str) -> Any:
        if key not in self.values:
            self.values.update(self.corpus._row(self.id, [key]))
        return self.values.get(key)

    def get(self, key: str, default: Any = None) -> Any:
        value = self[key] if key in self.corpus.columns else None
        return default if value is None else value

    @property
    def key(self) -> Union[int, str]:
        """The unit across databases: its id in the instance's own database (corpus()), "<database>:<id>"
        in any other ("freesound:12"): what pins, manifests and the space view name it by (unit(key))."""
        return self.id if self.corpus.path == _primary_path() else f"{self.corpus.name}:{self.id}"

    def source(self) -> Dict[str, Any]:
        """Where this sound comes from, for a manifest."""
        return {"unit": self.key, "level": self.level, "path": self.path, "start_ms": self.start_ms, "end_ms": self.end_ms,
                **({"role": self.role} if self.role else {})}

    def samples(self, sr: float = 48000, before_ms: float = 0.0, after_ms: float = 0.0) -> np.ndarray:
        """The unit's samples at sr, (frames, channels), with so much of the file before and after it."""
        return read_span(self.path, self.start_ms - before_ms, self.end_ms + after_ms, sr)

    def sound(self, sr: float = 48000, before_ms: float = 0.0, after_ms: float = 0.0):
        import audio_compose
        source = self.source()
        if before_ms or after_ms:
            source["start_ms"], source["end_ms"] = max(0.0, self.start_ms - before_ms), self.end_ms + after_ms
        return audio_compose.Sound(self.samples(sr, before_ms, after_ms), sr, [source])

    def children(self, level: Optional[str] = None, fields: Union[str, Sequence[str], None] = None) -> List["Unit"]:
        where: Dict[str, Any] = {"parent": self.id}
        return self.corpus.find(level=level, where=where, order="start_ms", limit=100000, fields=fields)

    def __repr__(self) -> str:
        extra = "" if self.similarity is None else f" similarity {self.similarity:.3f}"
        where = "" if self.corpus.path == _primary_path() else f" in {self.corpus.name}"
        extra += "" if self.distance is None else f" distance {self.distance:.3f}"
        return f"<{self.level} {self.id}{where} {self.name} {self.start_ms:.0f}-{self.end_ms:.0f} ms{extra}>"


_originals: Dict[str, str] = {}   # Freesound preview path -> its original (set_originals): read instead


def set_originals(originals: Optional[Dict[str, str]]) -> None:
    """Read these files instead of those (the worker sets it when a result is written: each
    Freesound preview a unit comes from, its original). Units keep their own path."""
    _originals.clear()
    _originals.update({os.path.abspath(k): v for k, v in (originals or {}).items()})


def read_span(path: str, start_ms: float, end_ms: float, sr: float) -> np.ndarray:
    """A span of a sound file at sr, float32 (frames, channels)."""
    import soundfile
    path = _originals.get(os.path.abspath(path), path)
    start_ms = max(0.0, float(start_ms))
    try:
        with soundfile.SoundFile(path) as f:
            rate = f.samplerate
            a, b = int(round(start_ms * rate / 1000.0)), min(f.frames, int(round(end_ms * rate / 1000.0)))
            f.seek(min(a, f.frames))
            x = f.read(max(0, b - a), dtype="float32", always_2d=True)
    except Exception:  # noqa: BLE001 — a format libsndfile does not read (m4a): librosa's readers
        import librosa
        y, rate = librosa.load(path, sr=None, mono=False, offset=start_ms / 1000.0, duration=max(0.0, end_ms - start_ms) / 1000.0)
        x = np.atleast_2d(y).T.astype(np.float32)
    if int(rate) != int(sr) and len(x):
        import soxr
        x = soxr.resample(x, rate, sr, quality="HQ").astype(np.float32)
    return np.ascontiguousarray(x, dtype=np.float32)


class Corpus:
    def __init__(self, path: str) -> None:
        if not os.path.isfile(path):
            raise CorpusError(f"no database at {path}")
        self.path = os.path.abspath(path)
        self.name = os.path.splitext(os.path.basename(self.path))[0]   # "freesound": what unit keys say
        self.db = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self._clap = None          # the loaded CLAP (listen.Clap)
        self._texts: Dict[str, np.ndarray] = {}
        self._generic: Optional[np.ndarray] = None
        self._read()

    def _read(self) -> None:
        """What is read once and kept: the columns, the settings, the files' CLAP space. Read again
        by refresh() when another program (bachmcp.database adding sounds) has written the file."""
        self._version = self.db.execute("PRAGMA data_version").fetchone()[0]
        self.columns = {r["name"]: (r["type"] or "").upper() for r in self.db.execute("PRAGMA table_info(units)")}
        meta = {r["key"]: r["value"] for r in self.db.execute("SELECT key, value FROM meta")}
        self.settings: Dict[str, Any] = json.loads(meta.get("settings", "{}"))
        self.dtype = "<f2" if meta.get("vectors") == "float16" else "<f4"
        # Only the files whose clap part is the database's (core 0.5.0, table parts): while a new CLAP is
        # half done, the other files' vectors are the old model's, in another space.
        parts = self.db.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'parts'").fetchone()
        self.clap_files = (" AND u.file IN (SELECT file FROM parts WHERE part = 'clap' AND fingerprint = "
                           "(SELECT value FROM meta WHERE key = 'part_clap'))") if parts and meta.get("part_clap") else ""
        self._embeddings = None    # (file ids, unit embeddings of the file units)
        self._rows: Dict[int, int] = {}   # file id -> its row in _embeddings
        self._raw: Dict[int, Optional[np.ndarray]] = {}   # file id -> its CLAP embedding as stored, normalised
        self._lists: Optional[tuple] = None   # the instance's use/exclude lists as they apply here (_listed)
        self._allowed: Optional[tuple] = None   # (scope, file ids): the files the instance's scope leaves (_allowed_files)
        self._near: "OrderedDict[tuple, tuple]" = OrderedDict()   # near searches' candidates (_near_rows)
        self._ids = tuple(self.db.execute("SELECT min(id), max(id) FROM units").fetchone())   # random draws
        self.__dict__.pop("_mfcc_size", None)
        self.__dict__.pop("_labels", None)
        self._tag_rows = None

    def refresh(self) -> bool:
        """Read the database again if it was written since (new sounds analysed while the worker
        runs): True when it was. find() and corpus() call it, so a run always sees every sound."""
        if self.db.execute("PRAGMA data_version").fetchone()[0] == self._version:
            return False
        self._read()
        return True

    # ── Reading ── #

    def _value(self, key: str, value: Any) -> Any:
        if isinstance(value, bytes):
            return np.frombuffer(value, dtype=self.dtype).astype(np.float32)
        if key in ("tags",) and isinstance(value, str):
            try:
                return json.loads(value)
            except ValueError:
                return value
        return value

    def _row(self, unit_id: int, keys: Iterable[str]) -> Dict[str, Any]:
        keys = [k for k in keys if k in self.columns]
        if not keys:
            return {}
        row = self.db.execute(f"SELECT {', '.join(_q(k) for k in keys)} FROM units WHERE id = ?", (unit_id,)).fetchone()
        return {} if row is None else {k: self._value(k, row[k]) for k in keys}

    def unit(self, unit_id: int, fields: Union[str, Sequence[str], None] = None) -> Unit:
        found = self._units([int(unit_id)], self._fields(fields, []))
        if not found:
            raise CorpusError(f"no unit {unit_id}")
        return found[0]

    def _fields(self, fields: Union[str, Sequence[str], None], named: Iterable[str]) -> List[str]:
        if fields == "all":
            return list(self.columns)
        wanted = list(BASE) + [k for k in list(fields or []) + list(named) if k not in BASE]
        unknown = [k for k in wanted if k not in self.columns]
        if unknown:
            raise CorpusError(f"no descriptor {', '.join(unknown)} in this database")
        return list(dict.fromkeys(wanted))

    def _units(self, ids: Sequence[int], fields: List[str]) -> List[Unit]:
        out: Dict[int, Unit] = {}
        for at in range(0, len(ids), 500):
            chunk = list(ids[at:at + 500])
            sql = (f"SELECT {', '.join('u.' + _q(k) for k in fields)}, f.path AS path, f.name AS name FROM units u "
                   f"JOIN files f ON f.id = u.file WHERE u.id IN ({', '.join('?' * len(chunk))})")
            for r in self.db.execute(sql, chunk):
                row = {k: self._value(k, r[k]) for k in fields}
                row["path"], row["name"] = r["path"], r["name"]
                out[r["id"]] = Unit(self, row)
        return [out[i] for i in ids if i in out]

    # ── Searching ── #

    def _scope_sql(self, files_only: bool = False) -> Tuple[List[str], List[Any]]:
        """The instance's scope as SQL clauses on f (and u): its soundfile_sources' folders, its use and
        exclude lists. files_only: on the files alone (a unit of the use list: its file; the exclude
        list's units leave their files in)."""
        clauses: List[str] = []
        args: List[Any] = []
        rules = (_scope or {}).get(self.path)
        if rules:  # the instance's soundfile_sources: only these folders, never those
            if rules["in"]:
                inside = [_inside(f) for f in rules["in"]]
                clauses.append("(" + " OR ".join(s for s, _ in inside) + ")")
                args += [a for _, a_ in inside for a in a_]
            for folder in rules["out"]:
                s, a = _inside(folder)
                clauses.append(f"NOT {s}")
                args += a
        use, exclude = self._listed()
        if use is not None:   # the instance's use list: only these units, files and folders
            units, files, paths = use
            either: List[str] = []
            if units:
                ids = ", ".join(map(str, units))
                either.append(f"f.id IN (SELECT file FROM units WHERE id IN ({ids}))" if files_only else f"u.id IN ({ids})")
            if files:
                either.append(f"f.id IN ({', '.join(map(str, files))})")
            for p in paths:
                s, a = _under(p)
                either.append(s)
                args += a
            clauses.append("(" + " OR ".join(either) + ")" if either else "0")
        units, files, paths = exclude   # the exclude list: never these
        if units and not files_only:
            clauses.append(f"u.id NOT IN ({', '.join(map(str, units))})")
        if files:
            clauses.append(f"f.id NOT IN ({', '.join(map(str, files))})")
        for p in paths:
            s, a = _under(p)
            clauses.append(f"NOT {s}")
            args += a
        return clauses, args

    def _allowed_files(self) -> Optional[np.ndarray]:
        """The ids of the files the instance's scope leaves in this database (None: every file): a search
        by words or a sound ranks only these, so that its best files are ones it may take."""
        clauses, args = self._scope_sql(files_only=True)
        if not clauses:
            return None
        key = (" AND ".join(clauses), tuple(args), self._version)
        if self._allowed is None or self._allowed[0] != key:
            ids = [r[0] for r in self.db.execute("SELECT f.id FROM files f WHERE f.state = 'ok' AND " + key[0], args)]
            self._allowed = (key, np.array(ids, dtype=np.int64))
        return self._allowed[1]

    def _where(self, level, where: Optional[Dict[str, Any]]) -> tuple:
        clauses, args = ["f.state = 'ok'"], []
        scope, scope_args = self._scope_sql()
        clauses += scope
        args += scope_args
        if level:
            levels = [level] if isinstance(level, str) else list(level)
            bad = [l for l in levels if l not in LEVELS]
            if bad:
                raise CorpusError(f"no level {', '.join(bad)} ({' '.join(LEVELS)})")
            clauses.append(f"u.level IN ({', '.join('?' * len(levels))})")
            args += levels
        for key, cond in (where or {}).items():
            if key == "path":
                clauses.append(f"f.path{LIKE}")
                args.append(f"%{_esc(str(cond))}%")
                continue
            if key == "name":
                clauses.append("f.name = ?")
                args.append(cond)
                continue
            if key not in self.columns:
                raise CorpusError(f"where: no descriptor {key} in this database")
            col = "u." + _q(key)
            if isinstance(cond, dict):
                cond = [cond.get("min"), cond.get("max")]
            if isinstance(cond, (list, tuple)):
                if cond and all(isinstance(c, str) for c in cond):
                    clauses.append(f"{col} IN ({', '.join('?' * len(cond))})")
                    args += list(cond)
                elif len(cond) == 2:
                    lo, hi = cond
                    if lo is not None:
                        clauses.append(f"{col} >= ?")
                        args.append(lo)
                    if hi is not None:
                        clauses.append(f"{col} <= ?")
                        args.append(hi)
                    if lo is None and hi is None:
                        clauses.append(f"{col} IS NOT NULL")
                else:
                    raise CorpusError(f"where {key}: a range is [min, max]")
            else:
                clauses.append(f"{col} = ?")
                args.append(cond)
        return " AND ".join(clauses), args

    def _listed(self) -> tuple:
        """The instance's use and exclude lists (set_scope) as they apply to this database: (use, exclude),
        each (unit ids, file ids, paths); use is None when there is no use list. A file-level unit is
        its whole file; a "<database>:<id>" of another database, or a bare id when this is not the
        instance's own database, is not here. A use list naming nothing here leaves nothing here."""
        given = (tuple(_lists["use"]), tuple(_lists["exclude"]), self._version, _primary_path())
        if self._lists is None or self._lists[0] != given:
            mine = self.path == given[3]

            def resolve(entries):
                ids, paths = [], []
                for e in entries:
                    if isinstance(e, int) or (isinstance(e, str) and e.isdigit()):
                        if mine:
                            ids.append(int(e))
                    elif isinstance(e, str) and _KEY.match(e):
                        name, _, i = e.rpartition(":")
                        if name == self.name:
                            ids.append(int(i))
                    else:
                        paths.append(str(e))
                units, files = [], []
                for at in range(0, len(ids), 500):
                    chunk = ids[at:at + 500]
                    for r in self.db.execute(f"SELECT id, file, level FROM units WHERE id IN ({', '.join('?' * len(chunk))})", chunk):
                        (files if r["level"] == "file" else units).append(int(r["file"] if r["level"] == "file" else r["id"]))
                return units, files, paths
            use = resolve(given[0]) if given[0] else None
            self._lists = (given, use, resolve(given[1]))
        return self._lists[1], self._lists[2]

    def raw_vector(self, file_id: int) -> Optional[np.ndarray]:
        """A file's CLAP embedding as the database keeps it, normalised (None: it has none): comparable
        with another database's of the same CLAP (similarity_in)."""
        if file_id not in self._raw:
            row = self.db.execute("SELECT u.clap FROM units u WHERE u.file = ? AND u.level = 'file' AND u.clap IS NOT NULL"
                                  + self.clap_files, (int(file_id),)).fetchone() if "clap" in self.columns else None
            v = None if row is None else np.frombuffer(row[0], dtype=self.dtype).astype(np.float32)
            self._raw[file_id] = None if v is None else v / max(float(np.linalg.norm(v)), 1e-12)
        return self._raw[file_id]

    def clap(self):
        """The database's CLAP (listen.Clap), which gave its files their embeddings."""
        if self._clap is None:
            name = str(self.settings.get("clap", "none"))
            if name in ("", "none"):
                raise CorpusError("this database has no CLAP: no search by words (analysis clap <name> in Max)")
            from bach_mcp.audio_processing import listen
            from bach_mcp.config import AudioConfig
            folder = AudioConfig().model_path(name)
            if not listen.available(folder):
                raise CorpusError(f"the database's CLAP, {name}, is not downloaded (python py/main.py download {name})")
            self._clap = listen.Clap(folder)
        return self._clap

    def text_embedding(self, text: str) -> np.ndarray:
        if text not in self._texts:
            self._texts[text] = np.asarray(self.clap().embed_text(text), dtype=np.float32)
        return self._texts[text]

    def sound_embedding(self, sound, sr: Optional[float] = None) -> np.ndarray:
        samples, rate = (sound.samples, sound.sr) if hasattr(sound, "samples") else (np.asarray(sound, dtype=np.float32), sr)
        if rate is None:
            raise CorpusError("like: samples need their rate: find(like=samples, sr=sr), or give a Sound")
        e = self.clap().embed(samples, rate)
        if e is None:
            raise CorpusError("like: the sound is empty")
        return np.asarray(e, dtype=np.float32)

    def timbre(self, x, sr: float) -> Dict[str, np.ndarray]:
        """{"mfcc_mean": ...} of any samples, computed as the database computes it (librosa's MFCC at the
        database's settings): for find(near=corpus.timbre(x, sr))."""
        import librosa
        s = self.settings
        rate = float(s.get("rate") or sr)
        a = np.asarray(x.samples if hasattr(x, "samples") else x, dtype=np.float32)
        mono = a.mean(axis=1) if a.ndim == 2 else a
        if int(sr) != int(rate) and len(mono):
            mono = librosa.resample(mono, orig_sr=float(sr), target_sr=rate)
        if len(mono) < 64:
            raise CorpusError("timbre: the sound is too short")
        m = librosa.feature.mfcc(y=mono, sr=rate, n_mfcc=int(s.get("n_mfcc", 20)), n_fft=int(s.get("n_fft", 2048)),
                                 hop_length=int(s.get("hop", 512)), n_mels=int(s.get("n_mels", 128)))
        if not hasattr(self, "_mfcc_size"):   # as many coefficients as the database keeps
            row = self.db.execute("SELECT mfcc_mean FROM units WHERE mfcc_mean IS NOT NULL LIMIT 1").fetchone()
            self._mfcc_size = len(np.frombuffer(row[0], dtype=self.dtype)) if row else m.shape[0]
        return {"mfcc_mean": m.mean(axis=1)[:self._mfcc_size].astype(np.float32)}

    def _space(self, size: int) -> tuple:
        """(file ids, their embeddings centred and normalised, the mean embedding taken out)."""
        if self._embeddings is None or self._embeddings[1].shape[1] != size:
            ids, rows = [], []
            for r in self.db.execute("SELECT u.file, u.clap FROM units u JOIN files f ON f.id = u.file "
                                     "WHERE u.level = 'file' AND u.clap IS NOT NULL AND f.state = 'ok'" + self.clap_files):
                v = np.frombuffer(r["clap"], dtype=self.dtype)
                if len(v) == size:
                    ids.append(r["file"])
                    rows.append(v)
            if not rows:
                raise CorpusError("no file of this database has an embedding of its CLAP yet (reanalyse it)")
            matrix = np.stack(rows).astype(np.float32)
            mean = matrix.mean(axis=0)
            centred = matrix - mean
            centred /= np.maximum(np.linalg.norm(centred, axis=1, keepdims=True), 1e-12)
            self._embeddings = (np.array(ids), centred, mean)
        return self._embeddings

    def _embedding_size(self) -> int:
        """The size of the files' CLAP embeddings (the loaded CLAP's, else the first file's; 0: none)."""
        if self._embeddings is not None:
            return int(self._embeddings[1].shape[1])
        if "clap" not in self.columns:
            return 0
        row = self.db.execute("SELECT u.clap FROM units u WHERE u.level = 'file' AND u.clap IS NOT NULL"
                              + self.clap_files + " LIMIT 1").fetchone()
        return len(np.frombuffer(row[0], dtype=self.dtype)) if row else 0

    def vectors(self, file_ids: Iterable[int]) -> Dict[int, np.ndarray]:
        """{file id: its CLAP embedding, centred and normalised as files_like compares them}, for the
        files that have one ({} in a database without CLAP). 1 - a @ b is how far apart two files sound:
        about 1 for any two files of the database, 0 for the same."""
        size = self._embedding_size()
        if not size:
            return {}
        try:
            ids, matrix, _ = self._space(size)
        except CorpusError:
            return {}
        if len(self._rows) != len(ids):
            self._rows = {int(f): i for i, f in enumerate(ids)}
        return {int(f): matrix[self._rows[int(f)]] for f in file_ids if int(f) in self._rows}

    def centred(self, embedding) -> np.ndarray:
        """A sound's CLAP embedding (sound_embedding) as vectors() gives the files': comparable with them."""
        e = np.asarray(embedding, dtype=np.float32)
        _, _, mean = self._space(len(e))
        e = e - mean
        return e / max(float(np.linalg.norm(e)), 1e-12)

    def _words(self, text: str) -> np.ndarray:
        """The words' embedding without what all words said of a sound share (GENERIC's mean)."""
        if self._generic is None:
            self._generic = np.mean([self.text_embedding(t) for t in GENERIC], axis=0).astype(np.float32)
        e = self.text_embedding(text) - self._generic
        return e / max(float(np.linalg.norm(e)), 1e-12)

    def penalty(self, matrix: np.ndarray, terms: Sequence[str]) -> np.ndarray:
        """What the negative prompt takes off each file's score by CLAP: NEGATIVE_WEIGHT times its highest
        match to a term (0 where it matches none), the same centred space as files_like."""
        if not terms:
            return np.zeros(len(matrix), dtype=np.float32)
        near = np.max(np.stack([matrix @ self._words(t) for t in terms]), axis=0)
        return NEGATIVE_WEIGHT * np.maximum(0.0, near)

    def labels(self) -> Dict[str, str]:
        """{lowercased: label} of the tagger's labels the database's files carry (AudioSet: Music, Speech,
        Dog, Echo, Reverberation ...)."""
        if not hasattr(self, "_labels"):
            found: Dict[str, str] = {}
            if "tags" in self.columns:
                for (t,) in self.db.execute("SELECT tags FROM units WHERE level = 'file' AND tags IS NOT NULL"):
                    try:
                        for d in json.loads(t):
                            found.setdefault(str(d["label"]).lower(), str(d["label"]))
                    except (ValueError, TypeError, KeyError):
                        continue
            self._labels = found
        return self._labels

    def term_labels(self, terms: Sequence[str]) -> List[str]:
        """The tagger's labels the negative terms name: the term itself or its singular, or LABEL_ALIASES."""
        known, out = self.labels(), []
        for t in terms:
            low = t.lower().strip()
            for cand in (low, low[:-1] if low.endswith("s") else low, LABEL_ALIASES.get(low, "").lower()):
                if cand and cand in known and known[cand] not in out:
                    out.append(known[cand])
                    break
        return out

    def tag_penalty(self, file_ids: Sequence[int], terms: Sequence[str]) -> np.ndarray:
        """What the negative prompt takes off each file's score by the tagger: NEGATIVE_TAG_WEIGHT times the
        highest score of a label a term names (measured 2026-11-28 at 0.5: the files tagged so leave the
        top at about 5% of the match to the words)."""
        out = np.zeros(len(file_ids), dtype=np.float32)
        labels = self.term_labels(terms) if terms else []
        if not labels:
            return out
        if getattr(self, "_tag_rows", None) is None:
            self._tag_rows = {}
            for f, t in self.db.execute("SELECT file, tags FROM units WHERE level = 'file' AND tags IS NOT NULL"):
                try:
                    self._tag_rows[int(f)] = {str(d["label"]): float(d["score"]) for d in json.loads(t)}
                except (ValueError, TypeError, KeyError):
                    continue
        for i, f in enumerate(file_ids):
            row = self._tag_rows.get(int(f), {})
            out[i] = max(row.get(l, 0.0) for l in labels)
        return NEGATIVE_TAG_WEIGHT * out

    def files_like(self, text, limit: int = 200, sound=None, avoid: Sequence[str] = (), scoped: bool = True) -> List[tuple]:
        """[(file id, similarity), ...]: the files that sound most like the words (or like an embedding
        of a sound, or both: `sound`), best first. Both sides are centred (the files' mean embedding
        taken out of every file and sound, what any words share taken out of the words): otherwise the
        few files that are near every caption come first, whatever the words. Files whose embedding is
        another CLAP's (a database being reanalysed with a new one) are left out. scoped: only the files
        the instance's scope leaves (its folders, its use and exclude lists), ranked among themselves."""
        given = [e for e in (None if text is None or isinstance(text, str) else text, sound) if e is not None]
        size = len(self.text_embedding(text)) if isinstance(text, str) else len(given[0]) if given else 0
        if not size:
            return []
        ids, matrix, mean = self._space(size)
        query = np.zeros(size, dtype=np.float32)
        if isinstance(text, str):
            query += self._words(text)
        for e in given:
            a = np.asarray(e, dtype=np.float32) - mean
            query += a / max(float(np.linalg.norm(a)), 1e-12)
        query /= max(float(np.linalg.norm(query)), 1e-12)
        sims = matrix @ query - self.penalty(matrix, avoid) - self.tag_penalty(ids, avoid)
        allowed = self._allowed_files() if scoped else None
        if allowed is not None:
            sims = np.where(np.isin(ids, allowed), sims, -np.inf)
        best = np.argsort(-sims)[:limit]
        return [(int(ids[i]), float(sims[i])) for i in best if np.isfinite(sims[i])]

    def find(self, text: Optional[str] = None, level=None, where: Optional[Dict[str, Any]] = None,
             near: Optional[Dict[str, Any]] = None, order: Optional[str] = None, limit: int = 20,
             fields: Union[str, Sequence[str], None] = None, text_files: int = 200, rng=None,
             per_file: Optional[int] = None, like=None, sr: Optional[float] = None, avoid=None) -> List[Unit]:
        """Units by words (text), by a sound (like), by descriptors (where, near, order). avoid: what not to
        find, terms ("delay, music" or a list), with the instance's negative prompt (set_scope): a
        search by words or by a sound ranks away from them (files_like); other searches ignore them.
        Every search looks at every unit that matches (near, random: the whole database, not a part)."""
        self.refresh()
        terms = negative() + _terms(avoid)
        clause, args = self._where(level, where)
        limit, per_file = int(limit), (int(per_file) if per_file else None)

        similarity: Dict[int, float] = {}
        sound = self.sound_embedding(like, sr) if like is not None else None
        words = text if text is not None and (not isinstance(text, str) or text) else None
        if words is not None or sound is not None:   # the best files among those the scope leaves
            similarity = dict(self.files_like(words, text_files, sound=sound, avoid=terms))
            if not similarity:
                return []
        if limit <= 0:
            return []
        files_in = f" AND u.file IN ({', '.join(str(i) for i in similarity)})" if similarity else ""
        named = [k for k in (where or {}) if k in self.columns]
        base = f"FROM units u JOIN files f ON f.id = u.file WHERE {clause}{files_in}"
        distance: Dict[int, float] = {}

        if near:
            by, target = self._near_target(near)
            named += by
            ids, files, mats = self._near_rows(base, args, by)
            skip = near.get("unit")
            skip = skip.id if isinstance(skip, Unit) else skip
            if skip is not None:
                keep = ids != int(skip)
                ids, files, mats = ids[keep], files[keep], {k: m[keep] for k, m in mats.items()}
            if not len(ids):
                return []
            total = np.zeros(len(ids), dtype=np.float32)
            for k in by:
                m = mats[k].astype(np.float32)
                t = np.atleast_1d(np.asarray(target[k], dtype=np.float32))
                z = (m - t[None, :]) / np.maximum(m.std(axis=0, dtype=np.float64), 1e-9).astype(np.float32)[None, :]
                total += (z * z).mean(axis=1)
            dist = np.sqrt(total / len(by))
            if per_file:
                pick = _spread(np.argsort(dist, kind="stable"), lambda i: files[i], limit, per_file)
            else:
                k = min(limit, len(dist))
                part = np.argpartition(dist, k - 1)[:k] if k < len(dist) else np.arange(len(dist))
                pick = part[np.argsort(dist[part], kind="stable")].tolist()
            chosen = [int(ids[i]) for i in pick]
            distance = {int(ids[i]): float(dist[i]) for i in pick}
        elif order == "random":
            import audio_core   # none given: the run's chances (seed and variation), never unseeded
            chosen = self._random(clause + files_in, args, audio_core.chances(rng), limit, per_file, bool(similarity))
        elif similarity and not order:   # the best files' units first, each file's as stored
            chosen = self._by_similarity(clause, args, similarity, limit, per_file)
        else:
            sort = ""
            if order:
                key = order.lstrip("-")
                if key not in self.columns:
                    raise CorpusError(f"order: no descriptor {key}")
                named.append(key)
                sort = f" ORDER BY u.{_q(key)} IS NULL, u.{_q(key)} {'DESC' if order.startswith('-') else 'ASC'}"
            chosen = self._paged(f"SELECT u.id, u.file {base}{sort}", args, limit, per_file)
        units = self._units(chosen, self._fields(fields, named))
        for u in units:
            if u.file in similarity:
                u.similarity = similarity[u.file]
            if u.id in distance:
                u.distance = distance[u.id]
        return units

    def _near_rows(self, base: str, args: Sequence[Any], by: Sequence[str]) -> tuple:
        """(unit ids, file ids, {key: (n, d) values}) of every unit the search matches that has all of `by`;
        the last NEAR_KEPT searches kept (until the database is written)."""
        key = (base, tuple(args), tuple(by))
        if key in self._near:
            self._near.move_to_end(key)
            return self._near[key]
        rows = self.db.execute(f"SELECT u.id, u.file, {', '.join('u.' + _q(k) for k in by)} {base} AND "
                               f"{' AND '.join('u.' + _q(k) + ' IS NOT NULL' for k in by)}", list(args)).fetchall()
        n = len(rows)
        columns, keep = [], np.ones(n, dtype=bool)
        for j in range(len(by)):
            col = [r[2 + j] for r in rows]
            if n and isinstance(col[0], bytes):   # vectors: those of the usual size (another size: left out)
                sizes = np.fromiter(map(len, col), dtype=np.int64, count=n)
                keep &= sizes == np.bincount(sizes).argmax()
            columns.append(col)
        sel = None if keep.all() else np.flatnonzero(keep)
        count = n if sel is None else len(sel)
        mats: Dict[str, np.ndarray] = {}
        for k, col in zip(by, columns):
            col = col if sel is None else [col[i] for i in sel]
            if count and isinstance(col[0], bytes):
                mats[k] = np.frombuffer(b"".join(col), dtype=self.dtype).reshape(count, -1)
            else:
                mats[k] = np.asarray(col, dtype=np.float64).reshape(count, -1)
        ids = np.fromiter((r[0] for r in rows), dtype=np.int64, count=n)
        files = np.fromiter((r[1] for r in rows), dtype=np.int64, count=n)
        found = (ids, files, mats) if sel is None else (ids[sel], files[sel], mats)
        self._near[key] = found
        while len(self._near) > NEAR_KEPT:
            self._near.popitem(last=False)
        return found

    def _random(self, clause: str, args: Sequence[Any], rng, limit: int, per_file: Optional[int], few: bool) -> List[int]:
        """`limit` unit ids in a random order (rng's), any unit the clause matches as likely as any other:
        ids drawn over the table, those that match kept; when few match, every match read and shuffled."""
        lo, hi = self._ids
        if not few and lo is not None and hi >= lo:
            sql = ("SELECT u.id, u.file FROM json_each(?) AS pick CROSS JOIN units u ON u.id = pick.value "
                   f"JOIN files f ON f.id = u.file WHERE {clause}")
            taken: List[int] = []
            count: Dict[int, int] = {}
            seen: set = set()
            batch, drawn = max(256, 8 * limit), 0
            while drawn < RANDOM_DRAWS:
                n = min(batch, RANDOM_DRAWS - drawn)
                drawn += n
                fresh = [i for i in dict.fromkeys(rng.integers(lo, hi + 1, size=n).tolist()) if i not in seen]
                seen.update(fresh)
                found = dict(self.db.execute(sql, [json.dumps(fresh), *args]).fetchall())
                for i in fresh:
                    f = found.get(i)
                    if f is None or (per_file and count.get(f, 0) >= per_file):
                        continue
                    count[f] = count.get(f, 0) + 1
                    taken.append(i)
                    if len(taken) >= limit:
                        return taken
                batch *= 4
        rows = self.db.execute(f"SELECT u.id, u.file FROM units u JOIN files f ON f.id = u.file WHERE {clause}",
                               list(args)).fetchall()
        return [rows[i][0] for i in _spread(rng.permutation(len(rows)), lambda i: rows[i][1], limit, per_file)]

    def _by_similarity(self, clause: str, args: Sequence[Any], similarity: Dict[int, float], limit: int,
                       per_file: Optional[int]) -> List[int]:
        """Unit ids of the most similar files first (each file's units as stored), read a few files at a time."""
        ranked = sorted(similarity, key=lambda f: -similarity[f])
        taken: List[int] = []
        count: Dict[int, int] = {}
        at, step = 0, 16
        while at < len(ranked):
            chunk = ranked[at:at + step]
            at, step = at + step, min(step * 2, 512)
            place = {f: i for i, f in enumerate(chunk)}
            rows = self.db.execute(f"SELECT u.id, u.file FROM units u JOIN files f ON f.id = u.file WHERE {clause} "
                                   f"AND u.file IN ({', '.join(map(str, chunk))})", list(args)).fetchall()
            rows.sort(key=lambda r: (place[r[1]], r[0]))
            for i, f in rows:
                if per_file and count.get(f, 0) >= per_file:
                    continue
                count[f] = count.get(f, 0) + 1
                taken.append(i)
                if len(taken) >= limit:
                    return taken
        return taken

    def _paged(self, sql: str, args: Sequence[Any], limit: int, per_file: Optional[int]) -> List[int]:
        """The first `limit` unit ids of (id, file) rows, at most per_file of a file: more rows read until
        there are enough, or there are no more."""
        cap = limit * (50 if per_file else 1)
        while True:
            rows = self.db.execute(f"{sql} LIMIT {cap}", list(args)).fetchall()
            pick = _spread(range(len(rows)), lambda i: rows[i][1], limit, per_file)
            if len(pick) >= limit or len(rows) < cap:
                return [rows[i][0] for i in pick]
            cap *= 4

    def _near_target(self, near: Dict[str, Any]) -> tuple:
        if "unit" in near:
            by = list(near.get("by") or ["mfcc_mean"])
            by = [by] if isinstance(by, str) else by
            ref = near["unit"]
            ref = ref if isinstance(ref, Unit) else self.unit(int(ref))
            target = {k: ref[k] for k in by}
            missing = [k for k in by if target[k] is None]
            if missing:
                raise CorpusError(f"near: unit {ref.id} has no {', '.join(missing)}")
        else:
            by = list(near)
            target = {k: np.asarray(v, dtype=np.float64) for k, v in near.items()}
        unknown = [k for k in by if k not in self.columns]
        if unknown:
            raise CorpusError(f"near: no descriptor {', '.join(unknown)} in this database")
        return by, target

    def close(self) -> None:
        self.db.close()


_open: Dict[str, Corpus] = {}
_scope: Optional[Dict[str, Dict[str, List[str]]]] = None  # None: every database, all of it
_playground = ""  # the instance's playground (the scope says it; else BACHMCP_PLAYGROUND): its databases/
FREESOUND_DB = "freesound.db"   # in <playground>/databases/: never the default database
_lists: Dict[str, list] = {"use": [], "exclude": []}   # the instance's material_use / material_exclude
_primary: Dict[str, Any] = {}   # the path corpus() opens, found once per scope (_primary_path)
_KEY = re.compile(r"^[^/:]+:\d+$")   # "freesound:12": a unit of another database
_negative: List[str] = []   # the instance's negative prompt, its terms
NEGATIVE_WEIGHT = 1.0       # score - this x the match to the nearest negative term (measured 2026-11-28: 0.5 too weak)
NEGATIVE_TAG_WEIGHT = 0.5   # score - this x the tagger's score of a label a negative term names (Corpus.tag_penalty)
LABEL_ALIASES = {"delay": "Echo", "echoes": "Echo", "reverb": "Reverberation", "voice": "Speech", "voices": "Speech",
                 "talking": "Speech", "talk": "Speech", "drums": "Drum kit", "song": "Music", "songs": "Music",
                 "singer": "Singing", "barking": "Bark", "traffic": "Traffic noise, roadway noise",
                 "crowd": "Crowd", "birds": "Bird", "birdsong": "Bird vocalization, bird call, song"}


def _terms(value) -> List[str]:
    """Negative terms from "delay, music; a dog" or a list of them."""
    if not value:
        return []
    items = [value] if isinstance(value, str) else list(value)
    return [t.strip() for item in items for t in re.split(r"[,;\n]", str(item)) if t.strip()]


def negative() -> List[str]:
    """The instance's negative prompt (set_scope), its terms: what searches by words rank away from."""
    return list(_negative)


def set_scope(scope: Optional[Dict[str, Any]]) -> None:
    """The buffer instance's soundfile_sources (the worker sets it before each run):
    {"databases": {path ("": bachmcp.toml's): {"in": folders (none: all), "out": folders}},
      "playground": <folder>,  where the default database is looked for first (<playground>/databases/)
     "negative": "delay, music",  the negative prompt: searches by words rank away from its terms
     "use": [...], "exclude": [...],   the instance's lists of units (unit keys: 12, "freesound:12"),
                              files and folders (paths): only those / never those, in every database
     "reference": [...]}      the style_reference: unit keys, paths, names (audio_style)"""
    global _scope, _playground
    _primary.clear()
    _lists["use"] = list((scope or {}).get("use") or [])
    _lists["exclude"] = list((scope or {}).get("exclude") or [])
    _negative[:] = _terms((scope or {}).get("negative"))
    reference = list((scope or {}).get("reference") or [])
    if reference or "audio_style" in sys.modules:
        import audio_style
        audio_style.set_reference(reference)
    if scope is None:
        _scope = None
        return
    _playground = scope.get("playground") or _playground
    if "databases" not in scope and "freesound" not in scope:   # lists, negative, reference only (recompose):
        _scope = None                                            # every database
        return
    out: Dict[str, Dict[str, List[str]]] = {}
    for path, rules in (scope.get("databases") or {}).items():
        if not path:
            try:
                path = database_path()
            except CorpusError:
                continue
        out[os.path.abspath(path)] = {"in": list(rules.get("in") or []), "out": list(rules.get("out") or [])}
    if scope.get("freesound"):   # Freesound among the sources: what was found there, once analysed
        path = freesound_path()
        if os.path.isfile(path):
            out.setdefault(path, {"in": [], "out": []})
    _scope = out


LIKE = " LIKE ? ESCAPE '\\'"   # with _esc: % and _ in a path are themselves


def _esc(text: str) -> str:
    """Text for LIKE, its own % and _ (and the escape) taken literally."""
    return str(text).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _under(path: str, column: str = "f.path") -> Tuple[str, List[str]]:
    """A file or a folder of the use/exclude lists, as SQL: the file itself or anything under it, by
    whole path components (an absolute path from the start; a relative one at any depth: drums is
    .../drums and .../drums/..., never .../kickdrums/...)."""
    p = str(path).strip()
    if os.path.isabs(p):
        p = p.rstrip("/")
        return f"({column}{LIKE} OR {column}{LIKE})", [_esc(p), _esc(p) + "/%"]
    p = _esc(p.strip("/"))
    return f"({column}{LIKE} OR {column}{LIKE})", ["%/" + p, "%/" + p + "/%"]


def _inside(folder: str, column: str = "f.path") -> Tuple[str, List[str]]:
    """Anything under a folder of soundfile_sources, by whole path components, as SQL."""
    p = str(folder).strip()
    if os.path.isabs(p):
        return f"{column}{LIKE}", [_esc(p.rstrip("/")) + "/%"]
    return f"{column}{LIKE}", ["%/" + _esc(p.strip("/")) + "/%"]


def _spread(order: Iterable[int], file_of: Callable[[int], Any], limit: int, per_file: Optional[int]) -> List[int]:
    """The first `limit` of `order`, at most per_file of each file."""
    if not per_file:
        return [int(i) for i in order[:limit]]   # a range or an array
    kept: List[int] = []
    count: Dict[Any, int] = {}
    for i in order:
        f = file_of(i)
        if count.get(f, 0) < per_file:
            count[f] = count.get(f, 0) + 1
            kept.append(int(i))
            if len(kept) >= limit:
                break
    return kept


def database_path() -> str:
    """The database a process file reads: BACHMCP_DATABASE, else bachmcp.toml [audio] database, else
    the one .db file of the playground's databases/ folder (the instance's playground; else the
    package's own playground/), else of the package's databases/ folder."""
    named = os.environ.get("BACHMCP_DATABASE", "")
    if not named:
        try:
            from bach_mcp.config import load_config
            named = getattr(load_config().audio, "database", "") or ""
        except Exception:  # noqa: BLE001 — no config: the folder
            named = ""
    repo = os.path.abspath(os.path.join(PY, ".."))
    if named:
        return named if os.path.isabs(named) else os.path.join(repo, named)
    playground = _playground or os.environ.get("BACHMCP_PLAYGROUND", "")
    folders = [os.path.join(playground, "databases")] if playground else []
    folders += [os.path.join(repo, "playground", "databases"), os.path.join(repo, "databases")]
    for folder in dict.fromkeys(os.path.abspath(f) for f in folders):
        found = sorted(f for f in os.listdir(folder) if f.endswith(".db") and f != FREESOUND_DB) \
            if os.path.isdir(folder) else []
        if len(found) == 1:
            return os.path.join(folder, found[0])
        if found:
            raise CorpusError(f"several databases in {folder} ({', '.join(found)}): name one, "
                              "database <name> in Max, or [audio] database in bachmcp.toml")
    raise CorpusError("no database in " + ", ".join(dict.fromkeys(os.path.abspath(f) for f in folders))
                      + ": put one in the playground's databases/ folder, or name one in bachmcp.toml")


def _playground_folder() -> str:
    return _playground or os.environ.get("BACHMCP_PLAYGROUND", "") or os.path.join(os.path.abspath(os.path.join(PY, "..")), "playground")


def freesound_path() -> str:
    """<playground>/databases/freesound.db: the sounds found on Freesound, analysed."""
    return os.path.abspath(os.path.join(_playground_folder(), "databases", FREESOUND_DB))


def freesound() -> "Corpus":
    """The sounds found on Freesound (previews and originals), as a database: the same find()."""
    path = freesound_path()
    if not os.path.isfile(path):
        raise CorpusError("nothing from Freesound yet: search and preview first (bachmcp.server.freesound.js)")
    return corpus(path)


def freesound_info(unit_or_path: Any) -> Dict[str, Any]:
    """Who made a Freesound sound and under which license: {id, name, username, license, url, original}
    from <playground>/freesound/search.db ({} when the file is not from Freesound)."""
    path = unit_or_path if isinstance(unit_or_path, str) else getattr(unit_or_path, "path", "") or ""
    m = re.match(r"(\d+)(?:[-.]|$)", os.path.basename(str(path)))
    store = os.path.join(_playground_folder(), "freesound", "search.db")
    if not m or "freesound" not in str(path) or not os.path.isfile(store):
        return {}
    db = sqlite3.connect(f"file:{store}?mode=ro", uri=True)
    try:
        row = db.execute("SELECT id, name, username, license, url, original_path FROM sounds WHERE id = ?",
                         (int(m.group(1)),)).fetchone()
    finally:
        db.close()
    if not row:
        return {}
    return {"id": row[0], "name": row[1], "username": row[2], "license": row[3], "url": row[4], "original": bool(row[5])}


def corpus(path: Optional[str] = None) -> Corpus:
    """The sound database, opened once (its CLAP too): the one of bachmcp.toml, or the file at `path`."""
    if _scope is not None:
        allowed = sorted(_scope)
        if not allowed:
            raise CorpusError("no database is among this instance's soundfile_sources")
        if path is None:
            try:
                default = os.path.abspath(database_path())
            except CorpusError:
                default = ""
            path = default if default in _scope else allowed[0] if len(allowed) == 1 else None
            if path is None:
                raise CorpusError("this instance has several databases: name one, corpus(path), of "
                                  + ", ".join(allowed))
        elif os.path.abspath(path) not in _scope:
            raise CorpusError(f"{path} is not among this instance's soundfile_sources ({', '.join(allowed)})")
    path = os.path.abspath(path or database_path())
    if path not in _open:
        _open[path] = Corpus(path)
    else:
        _open[path].refresh()
    return _open[path]


def _primary_path() -> str:
    """The database corpus() opens ("" when it cannot say which): its units are named by their id alone."""
    where = (os.environ.get("BACHMCP_DATABASE", ""), os.environ.get("BACHMCP_PLAYGROUND", ""), _playground)
    if _primary.get("where") != where:
        try:
            found = corpus().path
        except CorpusError:
            found = ""
        _primary.update(where=where, path=found)
    return _primary["path"]


def corpora(names: Optional[Sequence[str]] = None) -> List[Corpus]:
    """Every database this instance may draw from, its own (corpus()) first, then the others of its
    soundfile_sources, Freesound's among them (without a scope: corpus() and freesound.db when there
    is one). names: only these ("database": the instance's own; "freesound"; a database's name, mine
    or mine.db)."""
    if _scope is not None:
        paths = sorted(_scope)
    else:
        paths = [p for p in (_primary_path(), freesound_path()) if p and os.path.isfile(p)]
    first = _primary_path()
    paths = sorted(dict.fromkeys(paths), key=lambda p: p != first)
    if names:
        wanted = {str(n).lower().removesuffix(".db") for n in ([names] if isinstance(names, str) else names)}
        paths = [p for p in paths if (p == first and "database" in wanted)
                 or os.path.splitext(os.path.basename(p))[0].lower() in wanted]
        if not paths:
            raise CorpusError(f"from {', '.join(sorted(wanted))}: none of this instance's databases "
                              f"({', '.join(os.path.basename(p) for p in sorted(_scope or [first]) if p) or 'none'})")
    return [corpus(p) for p in paths]


def unit(key: Union[int, str], fields: Union[str, Sequence[str], None] = None) -> Unit:
    """A unit by its key (Unit.key): 12 in the instance's own database, "freesound:12" in another."""
    if isinstance(key, str) and _KEY.match(key.strip()):
        name, _, i = key.strip().rpartition(":")
        try:
            known = corpora()
        except CorpusError:
            known = []
        for c in known + [c for c in _open.values() if c not in known and (_scope is None or c.path in _scope)]:
            if c.name == name:
                return c.unit(int(i), fields)
        raise CorpusError(f"unit {key}: no database {name} among this instance's sources")
    try:
        return corpus().unit(int(float(key)), fields)
    except (TypeError, ValueError):
        raise CorpusError(f"unit {key!r}: an id (12) or <database>:<id> (freesound:12)") from None


def _ref_mean(ref: Corpus, size: int) -> Optional[np.ndarray]:
    try:
        return ref._space(size)[2]
    except CorpusError:
        return None


def _same_clap(a: Corpus, b: Corpus) -> bool:
    return str(a.settings.get("clap", "")) == str(b.settings.get("clap", "")) not in ("", "none")


def unit_vectors(units: Sequence[Unit], ref: Optional[Corpus] = None) -> Dict[tuple, np.ndarray]:
    """{(database path, file id): the file's CLAP embedding, centred and normalised}: as vectors() for one
    database, and across databases that share a CLAP centred on one of them (ref: the instance's own,
    else the first unit's), so that 1 - a @ b says how far apart sounds of different databases are."""
    out: Dict[tuple, np.ndarray] = {}
    if not units:
        return out
    groups: Dict[str, List[Unit]] = {}
    for u in units:
        groups.setdefault(u.corpus.path, []).append(u)
    first = _primary_path()
    ref = ref or next((u.corpus for u in units if u.corpus.path == first), units[0].corpus)
    for path, us in groups.items():
        c = us[0].corpus
        if c is ref or not _same_clap(c, ref):
            out.update({(path, f): v for f, v in c.vectors({u.file for u in us}).items()})
            continue
        for u in us:
            raw = c.raw_vector(u.file)
            mean = None if raw is None else _ref_mean(ref, len(raw))
            if mean is not None:
                e = raw - mean
                out[(path, u.file)] = e / max(float(np.linalg.norm(e)), 1e-12)
    return out


def find_all(sources: Sequence[Corpus], **query: Any) -> List[Unit]:
    """Corpus.find over several databases, one list: each database's own search (its limit each), merged
    and cut to the limit. By words, the files are compared in one space (the first database's centring:
    the databases share a CLAP; a database of another CLAP comes in by rank). By near, by distance; by
    an order, by that descriptor; random, taken by turns. A database that cannot answer (a descriptor
    it lacks) is left out, unless none can."""
    lists, errors = [], []
    for c in sources:
        try:
            lists.append(c.find(**query))
        except CorpusError as exc:
            errors.append(exc)
    if not lists and errors:
        raise errors[0]
    merged: List[Unit] = []
    for rank in range(max((len(l) for l in lists), default=0)):   # by turns: rank 1 of each, rank 2 ...
        merged += [l[rank] for l in lists if rank < len(l)]
    text, order = query.get("text"), query.get("order")
    compared = False   # similarities in one space (words, several databases)
    if isinstance(text, str) and text and len(sources) > 1:
        ref = sources[0]
        try:
            words = ref._words(text)
            mean = _ref_mean(ref, len(words))
        except CorpusError:
            words, mean = None, None
        if words is not None and mean is not None:
            terms = negative() + _terms(query.get("avoid"))
            for u in merged:
                if u.corpus is not ref:
                    raw = u.corpus.raw_vector(u.file) if _same_clap(u.corpus, ref) else None
                    if raw is not None and len(raw) == len(mean):
                        e = raw - mean
                        e = e / max(float(np.linalg.norm(e)), 1e-12)
                        u.similarity = float(e @ words - ref.penalty(e[None, :], terms)[0]
                                             - u.corpus.tag_penalty([u.file], terms)[0])
                    else:
                        u.similarity = None
            compared = True
    # what the search asks orders the merged list; the similarity only when nothing else does
    if query.get("near"):
        merged.sort(key=lambda u: np.inf if u.distance is None else u.distance)
    elif order == "random":
        pass   # taken by turns: each database's own random order
    elif order:
        key = order.lstrip("-")
        flip = -1.0 if order.startswith("-") else 1.0
        merged.sort(key=lambda u: (u.get(key) is None, flip * float(u.get(key) or 0.0)))
    elif compared:
        merged.sort(key=lambda u: np.inf if u.similarity is None else -u.similarity)
    return merged[:int(query.get("limit") or 20)]


def _q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def apart(vectors: Sequence[np.ndarray]) -> float:
    """How far apart sounds are: the mean of 1 - a @ b over every pair of their vectors (Corpus.vectors,
    Corpus.centred). About 1 for any two files of a database, 0 for the same sound; nan for fewer than two."""
    vs = [np.asarray(v, dtype=np.float32) for v in vectors if v is not None]
    if len(vs) < 2:
        return float("nan")
    m = np.stack(vs)
    sims = m @ m.T
    n = len(vs)
    return float((n * n - n - (sims.sum() - np.trace(sims))) / (n * n - n))


__all__ = ["negative", "NEGATIVE_WEIGHT", "NEGATIVE_TAG_WEIGHT", "LABEL_ALIASES", "corpus", "corpora", "unit", "find_all", "unit_vectors", "freesound", "freesound_info", "freesound_path", "FREESOUND_DB", "set_originals", "Corpus", "Unit", "CorpusError", "read_span", "database_path", "set_scope", "LEVELS", "apart"]
