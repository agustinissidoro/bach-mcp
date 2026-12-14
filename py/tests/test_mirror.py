"""The mirror of bachmcp.database's analysis (mirror.py): its .db is read by audio_corpus.Corpus as a
database made in Max, an update analyses only what changed, and (when the package's core is there)
its units and descriptors are the core's.

The parity tests run the core (database_core, in a child process) and take about a minute: set
BACHMCP_SKIP_PARITY=1 to leave them out."""

import os
import sqlite3
import sys
import tempfile
import unittest
from collections import Counter

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_corpus as ac  # noqa: E402
from bach_mcp.audio_processing import database_core, mirror  # noqa: E402

SR = 48000
MEDIA = "/Applications/Max.app/Contents/Resources/C74/media/msp"
NO_MODELS = {"tagger": "none", "clap": "none", "pitch": "none"}
parity = unittest.skipIf(os.environ.get("BACHMCP_SKIP_PARITY") or not os.path.isfile(database_core.CORE),
                         "no shipped bachmcp.database core (or BACHMCP_SKIP_PARITY)")


def plucked(seconds=4.0, sr=SR):
    t = np.arange(int(sr * seconds)) / sr
    notes = np.zeros_like(t)
    for i, f in enumerate([220, 277.2, 329.6, 440, 392, 261.6, 196, 246.9]):
        start = int(i * sr * seconds / 8)
        n = np.arange(len(t) - start) / sr
        notes[start:] += np.exp(-6 * n) * sum(np.sin(2 * np.pi * f * k * n) / k for k in range(1, 8))
    return 0.3 * notes / np.abs(notes).max()


def bursts(seconds=4.0, sr=SR, seed=0):
    t = np.arange(int(sr * seconds)) / sr
    return np.random.default_rng(seed).normal(0, 0.2, len(t)) * ((t * 3) % 1 < 0.1)


def synthetic():
    t = np.arange(int(SR * 4)) / SR
    return {
        "sine": 0.4 * np.sin(2 * np.pi * 440 * t),
        "plucked": plucked(),
        "bursts": bursts(),
        "chirp": 0.3 * np.sin(2 * np.pi * (100 * t + 400 * t ** 2)),
        "grain": 0.5 * np.sin(2 * np.pi * 1000 * t[:int(SR * 0.03)]),
        "stereo": np.stack([plucked() + bursts(), 0.2 * np.sin(2 * np.pi * 330 * t) + 0.5 * bursts()], 1),
    }


def media(seconds=12.0):
    """Max's own sounds, at the analysis rate (so both sides read the same samples: the resamplers differ)."""
    out = {}
    if not os.path.isdir(MEDIA):
        return out
    import soxr
    for n in sorted(os.listdir(MEDIA)):
        if n.startswith("senita"):   # 8 channels: the core weighs only 5 in its loudness
            continue
        x, r = sf.read(os.path.join(MEDIA, n), dtype="float32", always_2d=True)
        out[os.path.splitext(n)[0]] = soxr.resample(x, r, SR, quality="HQ")[:int(SR * seconds)]
    return out


def write(folder, sounds):
    """The sounds as float wavs in folder: [(path, x, sr, None)]."""
    out = []
    for name, x in sounds.items():
        x = np.asarray(x, dtype=np.float32)
        path = os.path.join(folder, name + ".wav")
        sf.write(path, x, SR, subtype="FLOAT")
        out.append((path, x, SR, None))
    return out


def units_of(db):
    """{file name: [unit rows in id order]}, the columns {name: type}, the meta."""
    c = sqlite3.connect(db)
    c.row_factory = sqlite3.Row
    columns = {r[1]: r[2] for r in c.execute("PRAGMA table_info(units)")}
    out = {}
    for f in c.execute("SELECT id, name FROM files"):
        out[os.path.splitext(f["name"])[0]] = [dict(r) for r in c.execute("SELECT * FROM units WHERE file = ? ORDER BY id", (f["id"],))]
    meta = dict(c.execute("SELECT key, value FROM meta").fetchall())
    c.close()
    return out, columns, meta


def compare(core_db, mirror_db, skip=()):
    """Every unit of both databases, level by level: (problems, {(level, column): (worst, where)}). A value's
    difference is relative to max(1, |core's|); a list's, to max(1, its largest |value|)."""
    A, columns, _ = units_of(core_db)
    B, mine, _ = units_of(mirror_db)
    problems, worst = [], {}
    if set(columns) != set(mine):
        problems.append(f"columns: only the core's {sorted(set(columns) - set(mine))}, only the mirror's {sorted(set(mine) - set(columns))}")
    for name, a in A.items():
        b = B.get(name, [])
        for level in sorted({u["level"] for u in a} | {u["level"] for u in b}):
            ua, ub = [u for u in a if u["level"] == level], [u for u in b if u["level"] == level]
            if len(ua) != len(ub):
                problems.append(f"{name} {level}: {len(ua)} units, the mirror {len(ub)}")
                continue
            for x, y in zip(ua, ub):
                for col in columns:
                    if col in ("id", "file", "parent") or col in skip:
                        continue
                    va, vb = x.get(col), y.get(col)
                    if va is None and vb is None:
                        continue
                    if (va is None) != (vb is None):
                        problems.append(f"{name} {level} {col}: core {'has it' if va is not None else 'none'}, mirror {'has it' if vb is not None else 'none'}")
                        continue
                    if isinstance(va, bytes):
                        fa, fb = np.frombuffer(va, "<f2").astype(float), np.frombuffer(vb, "<f2").astype(float)
                        d = float(np.max(np.abs(fa - fb))) / max(1.0, float(np.max(np.abs(fa)))) if len(fa) == len(fb) else np.inf
                    elif isinstance(va, str):
                        d = 0.0 if va == vb else np.inf
                    else:
                        d = abs(va - vb) / max(1.0, abs(va))
                    if d > worst.get((level, col), (-1.0,))[0]:
                        worst[(level, col)] = (d, f"{name}: core {va if not isinstance(va, bytes) else '[...]'}, mirror {vb if not isinstance(vb, bytes) else '[...]'}")
    return problems, worst


class MirrorDatabaseRead(unittest.TestCase):
    """The mirror's .db through audio_corpus, and its updates (no models: fast)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = np.arange(int(SR * 3)) / SR
        tone = 0.3 * np.sin(2 * np.pi * 220 * t)
        hits = np.zeros_like(t)
        for k in range(1, 6):
            i = int(k * 0.5 * SR)
            hits[i:i + 2000] += 0.7 * np.random.default_rng(k).standard_normal(2000) * np.exp(-np.arange(2000) / 250)
        self.sounds = {"tone and hits": np.stack([tone + hits, 0.7 * tone + hits], 1), "plucked": plucked(2.0)}
        self.db = os.path.join(self.tmp.name, "references.db")

    def test_analyse_units(self):
        units = mirror.analyse(self.sounds["tone and hits"], SR, models=False)
        self.assertEqual(units[0]["level"], "file")
        self.assertEqual(units[0]["parent"], -1)
        levels = [u["level"] for u in units]
        self.assertIn("attack", levels)
        self.assertEqual(levels, sorted(levels, key=["file", "section", "attack", "layer"].index))
        for i, u in enumerate(units[1:], 1):
            self.assertTrue(0 <= u["parent"] < i)
        f = units[0]
        self.assertAlmostEqual(f["end_ms"], 3000.0)
        for key in ("duration_ms", "lufs", "centroid_mean", "harmonic_share", "width", "streams", "layers"):
            self.assertIn(key, f["values"])
        self.assertEqual(len(f["vectors"]["mfcc_mean"]), 13)
        self.assertNotIn("tags", f["labels"])
        # another rate: analysed at the settings' rate, the same length in ms
        at44 = mirror.analyse(self.sounds["plucked"][::2], SR / 2, {"levels": ["file"]}, models=False)
        self.assertEqual([u["level"] for u in at44], ["file"])
        self.assertAlmostEqual(at44[0]["end_ms"], 2000.0, delta=1)

    def test_corpus_reads_it(self):
        sounds = write(self.tmp.name, self.sounds)
        with mirror.MirrorDatabase(self.db, NO_MODELS) as m:
            report = m.update(sounds, models=False)
        self.assertEqual(report["analysed"], 2)
        self.assertEqual(mirror.settings_of(self.db), mirror.normal_settings(NO_MODELS))
        c = ac.Corpus(self.db)
        self.assertIn("attack", c.levels)
        self.assertEqual(c.analysis()["core"], mirror.VERSION)
        files = c.find(level="file", limit=10)
        self.assertEqual(sorted(u.name for u in files), ["plucked.wav", "tone and hits.wav"])
        attacks = c.find(level="attack", where={"duration_ms": [50, None]}, limit=50)
        self.assertTrue(attacks)
        near = c.find(level="attack", near={"unit": attacks[0].id}, limit=3)
        self.assertTrue(all(u.distance is not None for u in near))
        x = attacks[0].sound(SR).samples
        self.assertEqual(len(x), int(round(attacks[0].duration_ms * SR / 1000)))
        self.assertGreaterEqual(files[0]["layers"], 1)
        c.close()

    def test_update_only_what_changed(self):
        sounds = write(self.tmp.name, self.sounds)
        with mirror.MirrorDatabase(self.db, NO_MODELS) as m:
            m.update(sounds, models=False)

        def ids(name):
            with sqlite3.connect(self.db) as c:
                return [r[0] for r in c.execute("SELECT u.id FROM units u JOIN files f ON f.id = u.file WHERE f.name = ?", (name,))]

        kept = ids("plucked.wav")
        with mirror.MirrorDatabase(self.db) as m:
            self.assertEqual(m.update(sounds, models=False)["unchanged"], 2)
            changed = dict(self.sounds, **{"tone and hits": 0.5 * self.sounds["tone and hits"]})
            report = m.update(write(self.tmp.name, changed), models=False)
            self.assertEqual((report["changed"], report["unchanged"]), (1, 1))
            self.assertEqual(ids("plucked.wav"), kept)   # untouched
            moved = os.path.join(self.tmp.name, "moved.wav")
            os.rename(os.path.join(self.tmp.name, "plucked.wav"), moved)
            report = m.update([(moved, self.sounds["plucked"], SR, None)], models=False)
            self.assertEqual((report["moved"], report["removed"], report["analysed"]), (1, 1, 0))
        self.assertEqual(ids("moved.wav"), kept)
        with sqlite3.connect(self.db) as c:
            self.assertEqual(c.execute("SELECT count(*) FROM files").fetchone()[0], 1)
            self.assertEqual(c.execute("SELECT version FROM files").fetchone()[0], 1)

    def test_settings_and_fingerprints(self):
        s = mirror.normal_settings({"levels": ["sections", "events", "phases"], "rate": 44100, "clap": "off"})
        self.assertEqual(s["levels"], ["file", "section", "event", "phase"])
        self.assertEqual((s["rate"], s["clap"]), (44100.0, "none"))
        self.assertEqual(mirror.fingerprint(s, "clap"), mirror.fingerprint({"clap": "none"}, "clap"))
        self.assertNotEqual(mirror.fingerprint(s, "base"), mirror.fingerprint({}, "base"))
        with self.assertRaises(ValueError):
            mirror.normal_settings({"no such": 1})


class MirrorParity(unittest.TestCase):
    """The mirror against bachmcp.database's core on the same sounds and settings: the same units, and
    every descriptor (worst differences printed)."""

    def run_both(self, sounds, settings):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        listed = write(tmp.name, sounds)
        core_db, mirror_db = os.path.join(tmp.name, "core.db"), os.path.join(tmp.name, "mirror.db")
        database_core.add(core_db, [p for p, *_ in listed], settings=settings)
        with mirror.MirrorDatabase(mirror_db, settings) as m:
            m.update(listed)
        _, _, meta_core = units_of(core_db)
        _, _, meta_mirror = units_of(mirror_db)
        for key in ("settings", "part_base", "part_tags", "part_clap", "part_pitch"):
            self.assertEqual(meta_core.get(key), meta_mirror.get(key), key)
        return core_db, mirror_db

    @staticmethod
    def show(title, worst):
        print(f"\n{title}: the worst difference per column")
        for (level, col), (d, where) in sorted(worst.items(), key=lambda kv: -kv[1][0])[:25]:
            print(f"  {level:8s} {col:22s} {d:.2g}  {where[:110]}")

    @parity
    def test_base(self):
        sounds = {**synthetic(), **media()}
        problems, worst = compare(*self.run_both(sounds, NO_MODELS))
        self.show("base", worst)
        self.assertEqual(problems, [])
        # the frame descriptors are librosa's in double on both sides (two FFTs); the rest is the same code
        bad = {k: v for k, v in worst.items() if v[0] > 1e-3}
        self.assertEqual(bad, {})

    @parity
    def test_models(self):
        from bach_mcp.audio_processing import listen
        from bach_mcp.config import AudioConfig
        cfg = AudioConfig()
        if not all(listen.available(cfg.model_path(n)) for n in ("ced-base", "laion-clap-freesound", "penn")):
            self.skipTest("the sound models are not downloaded")
        sounds = {"plucked": plucked(), "stereo": synthetic()["stereo"]}
        sounds.update({k: v for k, v in media(8.0).items() if k in ("cello-f2", "drumLoop", "anton")})
        settings = {"levels": ["file", "section", "attack", "layer"]}
        # tags: the core resamples to CED's 16 kHz with r8brain and makes its own filter bank, listen.py
        # resamples with soxr and runs sherpa-onnx's: scores differ by up to a few hundredths, and two
        # labels that close may change places in the list (the text column "tags")
        problems, worst = compare(*self.run_both(sounds, settings), skip=("tags",))
        self.show("models", worst)
        self.assertEqual(problems, [])
        # the rest (CLAP, PENN through 8 kHz): 1e-2. periodicity_curve 0.02: PENN hears twice (the second two
        # octaves down, resampled from a quarter of the rate on both sides), and where the two hearings are about
        # as clear (a drum loop) r8brain and soxr may give a curve point the other one's value (0.015, 2026-12-12)
        tolerance = {"tag_scores": 0.05, "tag_score": 0.05, "periodicity_curve": 0.02}
        bad = {k: v for k, v in worst.items() if v[0] > tolerance.get(k[1], 1e-2)}
        self.assertEqual(bad, {})


if __name__ == "__main__":
    unittest.main()
