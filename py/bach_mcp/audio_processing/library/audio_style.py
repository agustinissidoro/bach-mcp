"""audio_style: the style space, and how close sounds are to a reference's style.

A sound's style is three parts, each a unit vector, joined with equal weight:

    sound    its CLAP embedding as the database keeps it (what it is, broadly), centred on the database
    timbre   MFCC (mean, std) and every number the database keeps of it (spectrum, envelope, dynamics,
             texture, rhythm, stereo ...), each scaled on the database's files
    fx       Fx-Encoder++ (how it was processed: reverb, compression, distortion, EQ ...), centred on
             FX_SAMPLE files of the database; computed here and kept beside the database
             (<name>.style.sqlite), as the database itself is bachmcp.database's

Measured on 2,047 sounds of the package's database (17 packs, 18 artists, 2026-11-28): among a sound's
10 nearest, the same pack or artist came 6.0 times as often as by chance with the three joined (sounds
of the same kind left out), 5.6 without fx, 5.1 with CLAP alone. Style is roughly what a pack or an
artist shares beyond the kind of sound: the recording, the processing, the spectrum, the envelope.

The reference: one sound or many (a pack, a folder, units chosen, a sound file anywhere), set by the
instance's style_reference (set_reference). Its measure says where a sound stands: the share of the
database farther from the reference than it ("closer than 91% of the database"), for the three parts
joined and for each, and whether it is within the reference's own range; for several sounds, how far
they are as a set (KAD, a kernel distance between two sets of sounds) against random sounds of the
database. rank() orders units by closeness to the reference (a material role's "style": true: the
closest outside the reference itself; use_only's units draw from the reference itself).

    import audio_style
    ref = audio_style.reference()                 # the instance's (None: no reference set)
    ref = audio_style.reference(["Otherworld", 1234, "freesound:12", "/path/sound.wav"])
    ref.measure([(y, sr), ...])                   # {"results": [...], "set": {...} | None, "line": "Style: ..."}
    ref.rank(units)                               # the units, closest in style first
"""

from __future__ import annotations

import math
import os
import sqlite3
import tempfile
import threading
import warnings
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

import audio_corpus

PARTS = ("sound", "timbre", "fx")
PART_WORDS = {"sound": "kind of sound", "timbre": "spectrum and envelope", "fx": "processing"}
SKIP = ("id", "file", "parent", "start_ms", "end_ms", "level")   # not descriptors
FX_SAMPLE = 300       # database files the fx part is centred on, and that every closeness is ranked among
NEAREST = 5           # a sound's closeness: its mean similarity to so many nearest of the reference
FX_POOL = 300         # rank(): so many best without fx get their fx computed, then all three decide
INSIDE = 0.1          # within the reference's range: as close as all but this share of its own sounds
KAD_DRAWS = 20        # random batches of the database the set distance is compared with
SIDECAR = ".style.sqlite"

_reference_entries: List[Any] = []
_reference: Optional["Reference"] = None
_spaces: Dict[str, "Space"] = {}
_fx_model: Any = None
_lock = threading.Lock()


class StyleError(Exception):
    pass


# ── The effects model ── #

def fx_model() -> Any:
    """listen.Fx of bachmcp.toml [audio] fx_model, or a str saying why there is none."""
    global _fx_model
    if _fx_model is None:
        try:
            from bach_mcp.audio_processing import listen
            from bach_mcp.config import load_config
            name = getattr(load_config().audio, "fx_model", "").strip()
            if not name:
                _fx_model = "no effects model ([audio] fx_model is empty)"
            else:
                from bach_mcp.config import AudioConfig
                folder = AudioConfig().model_path(name)
                _fx_model = listen.shared("fx", folder) if listen.available(folder) else \
                    f"the effects model {name} is not downloaded (python py/main.py download {name})"
        except Exception as exc:  # noqa: BLE001 — no fx part, never fatal
            _fx_model = f"the effects model could not load ({type(exc).__name__}: {str(exc).splitlines()[0][:120]})"
    return _fx_model


def fx_model_id() -> str:
    """The effects model's name as the sidecar keeps it beside each vector ([audio] fx_model without
    "-onnx": "fxencoder-plusplus"); a vector of another model is heard again."""
    try:
        from bach_mcp.config import load_config
        name = getattr(load_config().audio, "fx_model", "").strip()
    except Exception:  # noqa: BLE001 — no config: the package's model
        name = ""
    name = name or "fxencoder-plusplus"
    return name[:-len("-onnx")] if name.endswith("-onnx") else name


def _fx(x: np.ndarray, sr: float) -> Optional[np.ndarray]:
    m = fx_model()
    return None if isinstance(m, str) else m.embed(x, sr)


# ── The space: one per database (its own scales), the instance's database's for every sound ── #

class Space:
    """The style space of a database: its scales, its files' parts, their fx kept in the sidecar."""

    def __init__(self, corpus) -> None:
        self.corpus = corpus
        self._version = None
        self._fx_db: Optional[sqlite3.Connection] = None
        self._fx_mean: Optional[np.ndarray] = None
        self._sample: Optional[List[int]] = None

    # the database's sound and timbre parts, read once (again when the database was written)
    def _build(self) -> None:
        c = self.corpus
        c.refresh()
        if self._version == c._version:
            return
        self.columns = [k for k, t in c.columns.items() if t in ("REAL", "INTEGER") and k not in SKIP]
        mfcc = [k for k in ("mfcc_mean", "mfcc_std") if k in c.columns]
        keys = self.columns + mfcc + (["clap"] if "clap" in c.columns else [])
        ids, scalars, timbres, claps = [], [], [], []
        current = {int(f) for (f,) in c.db.execute("SELECT u.file FROM units u WHERE u.level = 'file'" + c.clap_files)} \
            if c.clap_files else None   # files whose CLAP is the database's (a new CLAP half done: not the others)
        for r in c.db.execute(f"SELECT u.file, {', '.join('u.' + audio_corpus._q(k) for k in keys)} FROM units u "
                              "JOIN files f ON f.id = u.file WHERE u.level = 'file' AND f.state = 'ok'"):
            ids.append(int(r[0]))
            scalars.append([np.nan if r[k] is None else float(r[k]) for k in self.columns])
            timbres.append(np.concatenate([np.frombuffer(r[k], dtype=c.dtype).astype(np.float32) if r[k] else
                                           np.full(self._mfcc_size(), np.nan, np.float32) for k in mfcc])
                           if mfcc else np.zeros(0, np.float32))
            claps.append(None if "clap" not in keys or r["clap"] is None or (current is not None and int(r[0]) not in current)
                         else np.frombuffer(r["clap"], dtype=c.dtype).astype(np.float32))
        if not ids:
            raise StyleError(f"no analysed file in {c.path}")
        t = np.concatenate([np.array(scalars, dtype=np.float64), np.stack(timbres).astype(np.float64)], axis=1)
        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)   # a number no file has: its mean is 0
            self.t_mean = np.nanmean(t, axis=0)
        self.t_mean = np.where(np.isfinite(self.t_mean), self.t_mean, 0.0)
        t = np.where(np.isfinite(t), t, self.t_mean)
        self.t_std = np.maximum(t.std(axis=0), 1e-9)
        size = max((len(v) for v in claps if v is not None), default=0)
        have = [v for v in claps if v is not None and len(v) == size]
        self.c_mean = np.stack(have).mean(axis=0) if have else None
        self.ids = np.array(ids)
        self.row = {f: i for i, f in enumerate(ids)}
        self.timbre = _rows_unit((t - self.t_mean) / self.t_std)
        self.sound = np.zeros((len(ids), size), np.float32)
        self.has_sound = np.zeros(len(ids), bool)
        for i, v in enumerate(claps):
            if v is not None and len(v) == size:
                self.sound[i] = _unit(v - self.c_mean)
                self.has_sound[i] = True
        self._version = c._version
        self._sample = None
        self._fx_mean = None   # centred on the sample of this version

    def _mfcc_size(self) -> int:
        row = self.corpus.db.execute("SELECT mfcc_mean FROM units WHERE mfcc_mean IS NOT NULL LIMIT 1").fetchone()
        return len(np.frombuffer(row[0], dtype=self.corpus.dtype)) if row else 0

    def parts(self, file_ids: Sequence[int], fx: bool = True) -> Dict[str, np.ndarray]:
        """{"sound": (n, d), "timbre": (n, d), "fx": (n, 128) or absent, "ok": (n,) bool}: the files' parts."""
        self._build()
        rows = [self.row.get(int(f), -1) for f in file_ids]
        ok = np.array([r >= 0 for r in rows], bool)
        take = [max(r, 0) for r in rows]
        out = {"sound": self.sound[take] * ok[:, None], "timbre": self.timbre[take] * ok[:, None],
               "ok": ok & self.has_sound[take]}
        if fx:
            found = self.fx(file_ids)
            if found is not None:
                mean = self.fx_mean()
                out["fx"] = np.stack([_unit(found[int(f)] - mean) if int(f) in found else np.zeros(len(mean), np.float32)
                                      for f in file_ids]).astype(np.float32)
                out["ok"] = out["ok"] & np.array([int(f) in found for f in file_ids], bool)
        return out

    def new_parts(self, sounds: Sequence[Tuple[np.ndarray, float]]) -> Dict[str, np.ndarray]:
        """The same parts of sounds that are not in the database: analysed by its own core, at its own
        settings, file level only (bachmcp.database's numbers, its CLAP), fx here."""
        self._build()
        from bach_mcp.audio_processing import database_core
        import soundfile
        settings = dict(self.corpus.settings)
        settings.update(levels=["file"], clap_levels=["file"])
        with tempfile.TemporaryDirectory(prefix="bachmcp-style-") as folder:
            paths = []
            for i, (y, sr) in enumerate(sounds):
                a = np.asarray(y, dtype=np.float32)
                path = os.path.join(folder, f"{i:04d}.wav")
                soundfile.write(path, a if a.ndim == 1 or a.shape[1] <= 8 else a.T, int(sr), subtype="FLOAT")
                paths.append(path)
            db = os.path.join(folder, "style.db")
            database_core.add(db, paths, settings=settings)
            con = sqlite3.connect(db)
            con.row_factory = sqlite3.Row
            cols = {r["name"] for r in con.execute("PRAGMA table_info(units)")}
            dtype = "<f2" if (con.execute("SELECT value FROM meta WHERE key = 'vectors'").fetchone() or ["float32"])[0] == "float16" else "<f4"
            rows = {os.path.basename(r["path"]): r for r in con.execute("SELECT f.path AS path, u.* FROM units u JOIN files f ON f.id = u.file "
                                                       "WHERE u.level = 'file'")}
            n_mfcc = self._mfcc_size()
            sound, timbre, ok = [], [], []
            for path in paths:
                r = rows.get(os.path.basename(path))
                scal = [float(r[k]) if r is not None and k in cols and r[k] is not None else np.nan for k in self.columns]
                vecs = []
                for k in ("mfcc_mean", "mfcc_std"):
                    if k in self.corpus.columns:
                        v = np.frombuffer(r[k], dtype=dtype).astype(np.float64)[:n_mfcc] if r is not None and k in cols and r[k] else np.full(n_mfcc, np.nan)
                        vecs.append(np.pad(v, (0, n_mfcc - len(v)), constant_values=np.nan))
                t = np.concatenate([np.array(scal), *vecs]) if vecs else np.array(scal)
                t = np.where(np.isfinite(t), t, self.t_mean)
                timbre.append(_unit(((t - self.t_mean) / self.t_std).astype(np.float32)))
                c = np.frombuffer(r["clap"], dtype=dtype).astype(np.float32) if r is not None and "clap" in cols and r["clap"] else None
                good = c is not None and self.c_mean is not None and len(c) == len(self.c_mean)
                sound.append(_unit(c - self.c_mean) if good else np.zeros(self.sound.shape[1], np.float32))
                ok.append(good)
            con.close()
        out = {"sound": np.stack(sound), "timbre": np.stack(timbre), "ok": np.array(ok, bool)}
        if not isinstance(fx_model(), str):
            mean = self.fx_mean()
            vs = [_fx(y, sr) for y, sr in sounds]
            out["fx"] = np.stack([_unit(v - mean) if v is not None else np.zeros(len(mean), np.float32) for v in vs])
            out["ok"] &= np.array([v is not None for v in vs], bool)
        return out

    # fx: kept beside the database, by file and its hash (a file analysed again is heard again)
    def _sidecar(self) -> sqlite3.Connection:
        if self._fx_db is None:
            path = os.path.splitext(self.corpus.path)[0] + SIDECAR
            self._fx_db = sqlite3.connect(path, timeout=10, check_same_thread=False)
            self._fx_db.execute("CREATE TABLE IF NOT EXISTS fx(file INTEGER PRIMARY KEY, hash TEXT, model TEXT, vector BLOB)")
            self._fx_db.commit()
        return self._fx_db

    def fx(self, file_ids: Sequence[int], say=None) -> Optional[Dict[int, np.ndarray]]:
        """{file id: its fx embedding} (heard now when not kept yet), None when there is no effects model."""
        m = fx_model()
        if isinstance(m, str):
            return None
        want = sorted({int(f) for f in file_ids})
        if not want:
            return {}
        db, c, out = self._sidecar(), self.corpus, {}
        model = fx_model_id()
        files = {}
        for at in range(0, len(want), 500):
            chunk = want[at:at + 500]
            q = ", ".join("?" * len(chunk))
            for r in c.db.execute(f"SELECT id, path, hash, duration_ms FROM files WHERE id IN ({q})", chunk):
                files[int(r["id"])] = (r["path"], r["hash"] or "", float(r["duration_ms"] or 0.0))
            for r in db.execute(f"SELECT file, hash, vector, model FROM fx WHERE file IN ({q})", chunk):
                if int(r[0]) in files and files[int(r[0])][1] == (r[1] or "") and (r[3] or "") == model:
                    out[int(r[0])] = np.frombuffer(r[2], dtype="<f4").copy()
        todo = [f for f in want if f in files and f not in out]
        with _lock:
            for k, f in enumerate(todo):
                path, digest, ms = files[f]
                try:
                    x = audio_corpus.read_span(path, 0.0, min(ms, 30000.0) or 30000.0, 44100)
                    v = m.embed(x, 44100)
                except Exception:  # noqa: BLE001 — a file that cannot be read: no fx for it
                    v = None
                if v is None:
                    continue
                out[f] = v.astype(np.float32)
                db.execute("INSERT OR REPLACE INTO fx(file, hash, model, vector) VALUES (?, ?, ?, ?)",
                           (f, digest, model, out[f].astype("<f4").tobytes()))
                if k % 50 == 49:
                    db.commit()
                    if say:
                        say(f"fx: {k + 1} of {len(todo)}")
            db.commit()
        return out

    def sample(self) -> List[int]:
        """FX_SAMPLE files of the database, always the same ones (closeness is ranked among them)."""
        self._build()
        if self._sample is None:
            ok = self.ids[self.has_sound]
            rng = np.random.default_rng(0)
            self._sample = sorted(int(f) for f in rng.choice(ok, size=min(FX_SAMPLE, len(ok)), replace=False))
        return self._sample

    def fx_mean(self) -> np.ndarray:
        if self._fx_mean is None:
            found = self.fx(self.sample()) or {}
            if not found:
                raise StyleError("no fx embedding of the database's files")
            self._fx_mean = np.stack(list(found.values())).mean(axis=0)
        return self._fx_mean


def space(corpus=None) -> Space:
    corpus = corpus or audio_corpus.corpus()
    if corpus.path not in _spaces:
        _spaces[corpus.path] = Space(corpus)
    return _spaces[corpus.path]


def joined(parts: Dict[str, np.ndarray], only: Optional[str] = None) -> np.ndarray:
    """The parts as one vector each (rows): the parts there are, equal weight, about unit length."""
    names = [only] if only else [p for p in PARTS if p in parts]
    return np.concatenate([parts[p] for p in names], axis=1) / math.sqrt(len(names))


def fill(corpus=None, say=print) -> int:
    """Hear the fx of every file of the database now (about 0.03 s a file), so that rank() never
    waits for them: how many it has."""
    s = space(corpus)
    s._build()
    found = s.fx(list(s.ids), say=say)
    return 0 if found is None else len(found)


# ── The reference ── #

def set_reference(entries: Optional[Sequence[Any]]) -> None:
    """The instance's style_reference (the worker's scope): unit keys, paths or folders, sound files."""
    global _reference_entries, _reference
    entries = list(entries or [])
    if entries != _reference_entries:
        _reference_entries, _reference = entries, None


def reference(entries: Optional[Sequence[Any]] = None) -> Optional["Reference"]:
    """The Reference of these entries, or the instance's (None when it has none)."""
    global _reference
    if entries is not None:
        return Reference(list(entries))
    if not _reference_entries:
        return None
    now = _state()
    if _reference is None or _reference.state != now:   # another database, or its sounds changed
        _reference = Reference(_reference_entries)
        _reference.state = now
    return _reference


def _state() -> tuple:
    """What a Reference is built on: the instance's database and every database it draws from, each at
    its version (a database written since: its files may be the reference's now, its scales moved)."""
    return (audio_corpus.corpus().path,) + tuple((c.path, c._version) for c in audio_corpus.corpora())


def _members(entries: Sequence[Any]) -> Tuple[List[Tuple[Any, int]], List[str]]:
    """[(corpus, file id)] the entries name in the instance's databases, and the sound files named that
    are in none (heard as new sounds). A unit is its file; a path or folder: the files under it; a
    name: the files whose path has it."""
    found: Dict[Tuple[str, int], Tuple[Any, int]] = {}
    outside = []
    sources = audio_corpus.corpora()
    for e in entries:
        if isinstance(e, int) or (isinstance(e, str) and e.strip().isdigit()) or (isinstance(e, str) and audio_corpus._KEY.match(e)):
            u = audio_corpus.unit(e)
            found[(u.corpus.path, int(u.file))] = (u.corpus, int(u.file))
            continue
        text = str(e).strip()
        hit = False
        if os.path.isabs(text):   # a file or folder: it, or what is under it (whole path components)
            sql, args = audio_corpus._under(text, "path")
        else:                     # a name: the files whose path has it ("Otherworld")
            sql, args = f"path{audio_corpus.LIKE}", [f"%{audio_corpus._esc(text)}%"]
        for c in sources:
            for r in c.db.execute(f"SELECT id FROM files WHERE {sql} AND state = 'ok'", args):
                found[(c.path, int(r[0]))] = (c, int(r[0]))
                hit = True
        if not hit and os.path.isfile(text):
            outside.append(text)
        elif not hit:
            raise StyleError(f"style_reference: {text} names no sound of this instance's databases, and is no sound file")
    return list(found.values()), outside


class Reference:
    def __init__(self, entries: Sequence[Any]) -> None:
        self.entries = list(entries)
        self.state: tuple = ()   # what it was built on (reference(): _state)
        self.space = space()
        members, outside = _members(entries)
        if not members and not outside:
            raise StyleError("style_reference names no sound")
        parts, self.names, self.own = [], [], set()
        by_corpus: Dict[str, List[int]] = {}
        for c, f in members:
            by_corpus.setdefault(c.path, []).append(f)
        for path, files in by_corpus.items():
            c = audio_corpus._open.get(path) or audio_corpus.corpus(path)
            if c.path == self.space.corpus.path:
                p = self.space.parts(files)
                self.own.update(files)
            else:   # another database: its sounds heard as new ones, in this database's scales
                p = self.space.new_parts([(audio_corpus.read_span(_path(c, f), 0, 30000, 48000), 48000) for f in files])
            parts.append(p)
            self.names += [os.path.basename(_path(c, f)) for f in files]
        if outside:
            import soundfile
            sounds = []
            for path in outside:
                x, sr = soundfile.read(path, dtype="float32", always_2d=True)
                sounds.append((x, sr))
            parts.append(self.space.new_parts(sounds))
            self.names += [os.path.basename(p) for p in outside]
        self.parts = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]
                      if all(k in p for p in parts)}
        ok = self.parts.pop("ok")
        self.parts = {k: v[ok] for k, v in self.parts.items()}
        self.names = [n for n, good in zip(self.names, ok) if good]
        if not len(self.names):
            raise StyleError("no sound of the style_reference could be analysed")
        self.n = len(self.names)
        self.matrix = joined(self.parts)
        # the database's own files, as the measure ranks every sound among them (the reference's left out)
        sample = [f for f in self.space.sample() if f not in self.own]
        base = self.space.parts(sample)
        good = base.pop("ok")
        self.base = {k: v[good] for k, v in base.items() if k in self.parts}
        self.base_scores = {p: self._score(self.base, p) for p in [None, *self.parts]}
        self.own_scores = self._leave_one_out() if self.n >= 3 else None

    def _score(self, parts: Dict[str, np.ndarray], only: Optional[str] = None, skip_self: bool = False) -> np.ndarray:
        """Each sound's closeness to the reference: its mean similarity to the NEAREST nearest of it."""
        a = joined(parts, only)
        r = joined(self.parts, only)
        sims = a @ r.T
        if skip_self:
            np.fill_diagonal(sims, -np.inf)
        k = max(1, min(NEAREST, r.shape[0] - (1 if skip_self else 0)))
        return np.sort(sims, axis=1)[:, -k:].mean(axis=1)

    def _leave_one_out(self) -> Dict[Optional[str], np.ndarray]:
        return {p: self._score(self.parts, p, skip_self=True) for p in [None, *self.parts]}

    def _rank(self, score: float, part: Optional[str] = None) -> float:
        """The share of the database's files less close to the reference than this score."""
        base = self.base_scores[part]
        return float((base < score).mean()) if len(base) else 0.0

    def measure(self, sounds: Sequence[Tuple[np.ndarray, float]]) -> Dict[str, Any]:
        """Where each sound stands against the reference, and the sounds as a set; "line": in words."""
        parts = self.space.new_parts(sounds)
        ok = parts.pop("ok")
        parts = {k: v for k, v in parts.items() if k in self.parts}
        results = []
        overall = self._score(parts)
        by = {p: self._score(parts, p) for p in self.parts}
        nearest = np.argmax(joined(parts) @ self.matrix.T, axis=1)
        floor = None if self.own_scores is None else float(np.quantile(self.own_scores[None], INSIDE))
        for i in range(len(sounds)):
            if not ok[i]:
                results.append({"ok": False})
                continue
            results.append({"ok": True, "closer_than": self._rank(float(overall[i])),
                            "parts": {p: self._rank(float(by[p][i]), p) for p in self.parts},
                            "inside": None if floor is None else bool(overall[i] >= floor),
                            "nearest": self.names[int(nearest[i])], "score": float(overall[i])})
        found = {"results": results, "set": self._set(joined({k: v[ok] for k, v in parts.items()})) if ok.sum() >= 2 else None,
                 "own": None if self.own_scores is None else self._rank(float(np.median(self.own_scores[None])))}
        found["line"] = self.line(found)
        return found

    def _set(self, a: np.ndarray) -> Optional[Dict[str, float]]:
        """The sounds as a set against the reference (KAD) and against random sounds of the database."""
        if self.n < 2:
            return None
        b = joined(self.base)
        everything = np.concatenate([self.matrix, b[:200]])
        d = np.sqrt(np.maximum(0, 2 - 2 * everything @ everything.T))
        sigma = float(np.median(d[np.triu_indices(len(d), 1)])) or 1.0
        rng = np.random.default_rng(0)
        random = [kad(b[rng.choice(len(b), size=min(len(a), len(b)), replace=False)], self.matrix, sigma)
                  for _ in range(KAD_DRAWS)] if len(b) >= 2 else []
        return {"kad": kad(a, self.matrix, sigma), "random": float(np.mean(random)) if random else float("nan")}

    def line(self, found: Dict[str, Any]) -> str:
        results = [r for r in found["results"] if r.get("ok")]
        what = self.names[0] if self.n == 1 else f"{self.n} sounds"
        if not results:
            return f"Style (reference: {what}): the result could not be analysed."
        own = "" if found.get("own") is None else f"; its own sounds: {found['own']:.0%} typically"
        parts = lambda r: ", ".join(f"{PART_WORDS[p]} {v:.0%}" for p, v in r["parts"].items())
        if len(found["results"]) == 1:
            r = results[0]
            inside = "" if r["inside"] is None else (" Within the reference's range." if r["inside"] else
                                                     " Outside the reference's range.")
            text = (f"Style (reference: {what}): closer to it than {r['closer_than']:.0%} of the database{own}. "
                    f"By part: {parts(r)}.{inside} Nearest: {r['nearest']}.")
        else:
            inside = [r for r in results if r["inside"]]
            each = "; ".join(f"{k + 1}: {r['closer_than']:.0%}" if r.get("ok") else f"{k + 1}: not analysed"
                             for k, r in enumerate(found["results"]))
            mean = {p: float(np.mean([r["parts"][p] for r in results])) for p in results[0]["parts"]}
            text = (f"Style (reference: {what}): {len(found['results'])} sounds, closer to it than so much of the "
                    f"database: {each}{own}. By part, on average: "
                    + ", ".join(f"{PART_WORDS[p]} {v:.0%}" for p, v in mean.items()) + "."
                    + ("" if results[0]["inside"] is None else f" {len(inside)} of {len(results)} within the reference's range."))
            s = found.get("set")
            if s:
                text += (f" As a set: {s['kad']:.2f} from the reference (KAD; {len(results)} random sounds of the "
                         f"database: {s['random']:.2f}; 0 is the reference itself).")
        return text

    def rank(self, units: Sequence[Any], outside: bool = False) -> List[Any]:
        """The units, closest in style to the reference first (a unit is its file's style). Without fx
        first, then the FX_POOL best heard with it too. Units of another database: by their order.
        outside: not the reference's own sounds (material in its style, not the reference again)."""
        if outside:
            units = [u for u in units if not (u.corpus.path == self.space.corpus.path and int(u.file) in self.own)]
        mine = [u for u in units if u.corpus.path == self.space.corpus.path]
        others = [u for u in units if u.corpus.path != self.space.corpus.path]
        if not mine:
            return list(units)
        files = sorted({int(u.file) for u in mine})
        quick = self.space.parts(files, fx=False)
        ok = quick.pop("ok")
        no_fx = {k: v for k, v in self.parts.items() if k != "fx"}
        first = joined(quick) @ joined(no_fx).T
        k = max(1, min(NEAREST, self.n))
        score = {f: (float(np.sort(first[i])[-k:].mean()) if ok[i] else -1.0) for i, f in enumerate(files)}
        order = sorted(files, key=lambda f: -score[f])
        if "fx" in self.parts:
            pool = order[:FX_POOL]
            full = self.space.parts(pool)
            good = full.pop("ok")
            heard = self._score({k: v for k, v in full.items() if k in self.parts})
            score.update({f: float(heard[i]) for i, f in enumerate(pool) if good[i]})
            order = sorted([f for i, f in enumerate(pool) if good[i]], key=lambda f: -score[f]) + \
                [f for i, f in enumerate(pool) if not good[i]] + order[FX_POOL:]
        place = {f: i for i, f in enumerate(order)}
        for u in mine:
            u.style = score[int(u.file)]
        return sorted(mine, key=lambda u: place[int(u.file)]) + others


def kad(a: np.ndarray, b: np.ndarray, sigma: float) -> float:
    """The kernel distance between two sets of vectors (an unbiased MMD with a Gaussian kernel of width
    sigma, its square root): 0 when they are spread alike, more the more they differ."""
    def k(x, y):
        d2 = np.maximum(0.0, (x * x).sum(1)[:, None] + (y * y).sum(1)[None] - 2 * x @ y.T)
        return np.exp(-d2 / (2 * sigma * sigma))
    m, n = len(a), len(b)
    if m < 2 or n < 2:
        return float("nan")
    kaa, kbb, kab = k(a, a), k(b, b), k(a, b)
    mmd = ((kaa.sum() - np.trace(kaa)) / (m * (m - 1)) + (kbb.sum() - np.trace(kbb)) / (n * (n - 1))
           - 2 * kab.mean())
    return float(math.sqrt(max(0.0, mmd)))


def _path(corpus, file_id: int) -> str:
    row = corpus.db.execute("SELECT path FROM files WHERE id = ?", (int(file_id),)).fetchone()
    return row[0] if row else ""


def _unit(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=np.float32)
    return v / max(float(np.linalg.norm(v)), 1e-12)


def _rows_unit(m: np.ndarray) -> np.ndarray:
    m = np.asarray(m, dtype=np.float32)
    return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)


__all__ = ["reference", "set_reference", "space", "fill", "fx_model_id", "kad", "Reference", "Space", "StyleError", "PARTS"]
