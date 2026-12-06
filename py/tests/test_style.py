"""The style space and the reference measure (audio_style): the parts of a file, the fx kept beside the
database, a reference by folder name, where a sound stands against it, rank(), a role's "style": true,
the set distance (kad), and the style_reference setting."""

import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

import numpy as np
import soundfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_compose  # noqa: E402
import audio_corpus  # noqa: E402
import audio_style  # noqa: E402
from bach_mcp.audio_processing.settings import BufferSettings  # noqa: E402

SR = 8000
GROUPS = {"warm": 0, "harsh": 1}
PER_GROUP = 12


def style_of(group, k, size=8, seed=0):
    """A group's vector with a little of each file's own: the files of a group lie together."""
    rng = np.random.default_rng(seed + 100 * GROUPS[group] + k)
    base = np.zeros(size, np.float32)
    base[GROUPS[group]] = 1.0
    return base + 0.25 * rng.standard_normal(size).astype(np.float32)


def make_db(path, folder):
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE files(id INTEGER PRIMARY KEY, path TEXT UNIQUE NOT NULL, name TEXT, state TEXT,
                           duration_ms REAL, hash TEXT);
        CREATE TABLE units(id INTEGER PRIMARY KEY, file INTEGER, level TEXT, parent INTEGER, start_ms REAL,
                           end_ms REAL, duration_ms REAL, centroid_mean REAL, flatness_mean REAL,
                           mfcc_mean BLOB, mfcc_std BLOB, clap BLOB);
    """)
    db.execute("INSERT INTO meta VALUES ('settings', ?)", (json.dumps({"clap": "fake"}),))
    f = 0
    for group in GROUPS:
        os.makedirs(os.path.join(folder, group), exist_ok=True)
        for k in range(PER_GROUP):
            f += 1
            wav = os.path.join(folder, group, f"{group}{k}.wav")
            # the sound says its group to the fake effects model: positive for warm, negative for harsh
            soundfile.write(wav, np.full((SR // 2, 1), 0.1 if group == "warm" else -0.1, np.float32), SR)
            v = style_of(group, k)
            db.execute("INSERT INTO files VALUES (?, ?, ?, 'ok', 500, ?)", (f, wav, os.path.basename(wav), f"h{f}"))
            db.execute("INSERT INTO units VALUES (?, ?, 'file', NULL, 0, 500, 500, ?, ?, ?, ?, ?)",
                       (2 * f - 1, f, float(1000.0 + 3000 * GROUPS[group] + 100 * v[3]), 0.1 + 0.5 * GROUPS[group],
                        v[:4].astype("<f4").tobytes(), np.abs(v[4:]).astype("<f4").tobytes(), v.astype("<f4").tobytes()))
            db.execute("INSERT INTO units VALUES (?, ?, 'event', ?, 0, 500, 500, NULL, NULL, NULL, NULL, NULL)",
                       (2 * f, f, 2 * f - 1))
    db.commit()
    db.close()
    return path


class FakeFx:
    def __init__(self):
        self.calls = 0

    def embed(self, x, sr):
        self.calls += 1
        warm = float(np.mean(x)) > 0
        v = np.zeros(4, np.float32)
        v[0 if warm else 1] = 1.0
        v[2] = 0.1 * (self.calls % 3)
        return v / np.linalg.norm(v)


class StyleTests(unittest.TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        os.makedirs(os.path.join(self.root, "databases"))
        self.db = make_db(os.path.join(self.root, "databases", "main.db"), os.path.join(self.root, "sounds"))
        saved = os.environ.get("BACHMCP_DATABASE")
        os.environ["BACHMCP_DATABASE"] = self.db
        self.addCleanup(lambda: os.environ.__setitem__("BACHMCP_DATABASE", saved) if saved is not None
                        else os.environ.pop("BACHMCP_DATABASE", None))
        self.fx = FakeFx()
        real = audio_style._fx_model
        audio_style._fx_model = self.fx
        self.addCleanup(setattr, audio_style, "_fx_model", real)
        audio_corpus.set_scope({"databases": {self.db: {"in": [], "out": []}}, "playground": self.root})
        self.addCleanup(self._close)

    def _close(self):
        audio_corpus.set_scope(None)
        audio_compose.set_materials({})
        for s in audio_style._spaces.values():
            if s._fx_db is not None:
                s._fx_db.close()
        audio_style._spaces.clear()
        for c in audio_corpus._open.values():
            c.close()
        audio_corpus._open.clear()

    def new_parts_from_files(self, files):
        """Space.new_parts for tests: the "new" sounds are files of the database, heard as such."""
        space = audio_style.space()
        real = space.new_parts

        def fake(sounds):
            return space.parts(files[:len(sounds)])
        space.new_parts = fake
        self.addCleanup(setattr, space, "new_parts", real)

    def test_parts_are_unit_vectors_and_fx_is_kept(self):
        space = audio_style.space()
        p = space.parts([1, 2, 13])
        self.assertEqual(set(p), {"sound", "timbre", "fx", "ok"})
        for k in ("sound", "timbre", "fx"):
            np.testing.assert_allclose(np.linalg.norm(p[k], axis=1), 1.0, atol=1e-5)
        self.assertTrue(p["ok"].all())
        calls = self.fx.calls
        space.parts([1, 2, 13])
        self.assertEqual(self.fx.calls, calls)                       # kept beside the database
        self.assertTrue(os.path.isfile(os.path.join(self.root, "databases", "main.style.sqlite")))
        with sqlite3.connect(self.db) as db:                         # the file analysed again: heard again
            db.execute("UPDATE files SET hash = 'new' WHERE id = 1")
        space.corpus.refresh()
        space.fx([1])
        self.assertEqual(self.fx.calls, calls + 1)

    def test_a_reference_by_name_and_where_sounds_stand(self):
        ref = audio_style.reference(["sounds/warm/warm1.wav", "warm2.wav", "warm3.wav", "sounds/warm/warm4.wav"])
        self.assertEqual(ref.n, 4)
        self.new_parts_from_files([6, 18])                           # another warm file, a harsh one
        found = ref.measure([(np.zeros(10), SR), (np.zeros(10), SR)])
        warm, harsh = found["results"]
        self.assertGreater(warm["closer_than"], harsh["closer_than"])
        self.assertGreater(warm["closer_than"], 0.7)
        self.assertLess(harsh["closer_than"], 0.5)
        self.assertEqual(set(warm["parts"]), {"sound", "timbre", "fx"})
        self.assertTrue(warm["inside"])
        self.assertFalse(harsh["inside"])
        self.assertTrue(warm["nearest"].startswith("warm"))
        self.assertIn("Style (reference: 4 sounds)", found["line"])
        self.assertIn("As a set", found["line"])

    def test_one_sound_and_nothing_named(self):
        ref = audio_style.reference([1])
        self.new_parts_from_files([2])
        found = ref.measure([(np.zeros(10), SR)])
        self.assertIsNone(found["results"][0]["inside"])            # one sound: no range of its own
        self.assertIn("warm0.wav", found["line"])
        with self.assertRaises(audio_style.StyleError):
            audio_style.reference(["nothing-like-this"])

    def test_rank_puts_the_reference_style_first(self):
        audio_style.set_reference(["sounds/harsh"])
        ref = audio_style.reference()
        units = audio_corpus.corpus().find(level="file", limit=100)
        ranked = ref.rank(units)
        self.assertTrue(all("harsh" in u.path for u in ranked[:PER_GROUP]))
        self.assertIsNotNone(ranked[0].style)

    def test_a_role_with_style_true(self):
        audio_compose.set_materials({"bed": {"level": "file", "limit": 5, "style": True}})
        with self.assertRaises(audio_corpus.CorpusError):
            audio_compose.candidates("bed")                          # no reference yet
        audio_corpus.set_scope({"databases": {self.db: {"in": [], "out": []}}, "playground": self.root,
                                "reference": ["warm0.wav", "warm1.wav", "warm2.wav"]})
        found = audio_compose.candidates("bed")                      # its style, not the reference again
        self.assertEqual(len(found), 5)
        self.assertTrue(all("warm" in u.path and u.name not in ("warm0.wav", "warm1.wav", "warm2.wav") for u in found))

    def test_kad(self):
        rng = np.random.default_rng(0)
        a, b = rng.standard_normal((40, 3)), rng.standard_normal((40, 3))
        c = rng.standard_normal((40, 3)) + 3
        self.assertLess(audio_style.kad(a, b, 1.0), 0.15)
        self.assertGreater(audio_style.kad(a, c, 1.0), 0.5)
        self.assertTrue(np.isnan(audio_style.kad(a[:1], b, 1.0)))


class StyleSettingTests(unittest.TestCase):

    def test_style_reference_words(self):
        s = BufferSettings()
        self.assertIsNone(s.set("style_reference", ["Otherworld", "12", "freesound:3"]))
        self.assertEqual(s.reference, ["Otherworld", 12, "freesound:3"])
        self.assertIsNone(s.set("style_reference", ["remove", "12"]))
        self.assertEqual(s.reference, ["Otherworld", "freesound:3"])
        self.assertEqual(s.scope()["reference"], ["Otherworld", "freesound:3"])
        self.assertIn("Style reference", s.prompt_block())
        self.assertIsNone(s.set("style_reference", ["none"]))
        self.assertEqual(s.reference, [])

    def test_the_listen_line_says_why_not(self):
        from bach_mcp.audio_processing import worker
        audio_style.set_reference(["nothing-here"])
        self.addCleanup(audio_style.set_reference, [])
        line = worker.style_line(np.zeros(100, np.float32), SR)
        self.assertTrue(line.startswith("Style: not measured"), line)



class FakeClap:
    """A positive sound -> axis 1, a negative one -> axis 0; every text -> axis 2."""

    def embed(self, x, sr):
        x = np.asarray(x, np.float32)
        if not x.size or not x.any():
            return None
        return np.array([0, 1, 0, 0], np.float32) if x.mean() > 0 else np.array([1, 0, 0, 0], np.float32)

    def embed_text(self, text):
        return np.array([0, 0, 1, 0], np.float32)


class EffectProbeTests(unittest.TestCase):
    """The negative prompt's effect terms answered by the probe on the result's CLAP embedding alone."""

    def setUp(self):
        from bach_mcp.audio_processing import listen, worker
        self.worker = worker
        kept_models, kept_probe, available = dict(worker._models), dict(worker._effect_probe), listen.available
        worker._models["fake-clap"] = FakeClap()
        listen.available = lambda path: path == "fake-clap" or available(path)
        worker._effect_probe.clear()
        worker._effect_probe.update({"model": "fake", "classes": {
            "delay": {"w": [0, 8, 0, 0], "b": -2, "threshold": 0.7},      # axis 1: delay heard
            "reverb": {"w": [8, 0, 0, 0], "b": -2, "threshold": 0.7}}})
        self.models = {"clap": "fake-clap", "clap_name": "fake"}

        def restore():
            worker._models.clear()
            worker._models.update(kept_models)
            worker._effect_probe.clear()
            worker._effect_probe.update(kept_probe)
            listen.available = available
        self.addCleanup(restore)

    def test_an_effect_is_heard_in_the_result_alone(self):
        y = np.full(SR, 0.1, np.float32)
        found, _ = self.worker.effect_match(y, SR, "echoes, reverb, a dog", self.models)
        self.assertTrue(found["echoes"][0])
        self.assertIn("delay heard", found["echoes"][1])
        self.assertFalse(found["reverb"][0])
        self.assertNotIn("a dog", found)                # not an effect: CLAP's rough value says it
        line = self.worker.negative_line(self.worker.negative_match(y, SR, "a dog", self.models), found)
        self.assertIn("the result has echoes", line)
        self.assertIn("a dog [CLAP, rough, no verdict]", line)

    def test_unmeasured_and_missing(self):
        y = np.full(SR, -0.1, np.float32)
        heard = self.worker.effects_heard(y, SR, "chorus, stretched, granular, delay", self.models)
        self.assertIn("no measure hears it", heard["chorus"][1])
        self.assertIn("no measure hears it", heard["stretched"][1])
        self.assertIn("does not have it", heard["granular"][1])
        self.assertFalse(heard["delay"][0])
        self.assertIn("none of it heard", self.worker.negative_line(None, heard))
        other = self.worker.effects_heard(y, SR, "delay", {**self.models, "clap_name": "another"})
        self.assertIn("train it again", other["delay"][1])
        self.assertEqual(self.worker.effect_match(y, SR, "a dog", self.models), ({}, ""))
        self.assertIsNone(self.worker.effects_heard(np.zeros(0, np.float32), SR, "delay", self.models))
        self.assertEqual(self.worker.negative_line(None, None), "")


if __name__ == "__main__":
    unittest.main()
