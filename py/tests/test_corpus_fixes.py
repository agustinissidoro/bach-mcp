"""audio_corpus searches over the whole database (near, random, per_file), the instance's scope before
the best files are taken, find_all keeping what the search asks, folders matched by whole path components,
recompose applying the recipe's saved scope, and audio_style's reference and fx sidecar kept current."""

import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
import soundfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_corpus  # noqa: E402
import audio_style  # noqa: E402
from bach_mcp.audio_processing.settings import BufferSettings, publish_settings, retire_settings  # noqa: E402
from bach_mcp.audio_processing import recompose  # noqa: E402

A, B = np.array([1, 0, 0, 0], np.float32), np.array([0, 1, 0, 0], np.float32)
WORDS = {"like a": A, "like b": B}


def build(path, files, root):
    """A database of files [(relative path, clap vector, events, mfcc centre)], each a file unit then its
    events (stored file after file, as bachmcp.database does)."""
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE files(id INTEGER PRIMARY KEY, path TEXT UNIQUE NOT NULL, name TEXT, state TEXT,
                           duration_ms REAL, hash TEXT);
        CREATE TABLE units(id INTEGER PRIMARY KEY, file INTEGER, level TEXT, parent INTEGER, start_ms REAL,
                           end_ms REAL, duration_ms REAL, lufs REAL, mfcc_mean BLOB, clap BLOB);
        CREATE INDEX units_file ON units(file);
        CREATE INDEX units_level ON units(level);
    """)
    db.execute("INSERT INTO meta VALUES ('settings', ?)", (json.dumps({"clap": "fake"}),))
    rng = np.random.default_rng(5)
    unit = 0
    for f, (rel, clap, events, centre) in enumerate(files, start=1):
        db.execute("INSERT INTO files VALUES (?, ?, ?, 'ok', 1000, ?)", (f, os.path.join(root, rel), os.path.basename(rel), f"h{f}"))
        unit += 1
        parent = unit
        db.execute("INSERT INTO units VALUES (?, ?, 'file', NULL, 0, 1000, 1000, ?, ?, ?)",
                   (unit, f, float(rng.uniform(-40, 0)), np.asarray(centre, "<f4").tobytes(), np.asarray(clap, "<f4").tobytes()))
        for e in range(events):
            unit += 1
            m = np.asarray(centre, np.float32) + rng.normal(0, 0.01, len(centre)).astype(np.float32)
            db.execute("INSERT INTO units VALUES (?, ?, 'event', ?, ?, ?, 10, ?, ?, NULL)",
                       (unit, f, parent, e * 10.0, e * 10.0 + 10, float(rng.uniform(-40, 0)), m.astype("<f4").tobytes()))
    db.commit()
    db.close()
    return path


class Base(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        real = audio_corpus.Corpus.text_embedding
        audio_corpus.Corpus.text_embedding = lambda self, text: WORDS.get(text, np.full(4, 0.5, np.float32))
        self.addCleanup(setattr, audio_corpus.Corpus, "text_embedding", real)
        self.addCleanup(self._close)

    def _close(self):
        audio_corpus.set_scope(None)
        for c in audio_corpus._open.values():
            c.close()
        audio_corpus._open.clear()

    def db(self, name, files):
        os.makedirs(os.path.join(self.root, "databases"), exist_ok=True)
        return build(os.path.join(self.root, "databases", name), files, self.root)


class WholeDatabaseTests(Base):
    def setUp(self):
        super().setUp()
        rng = np.random.default_rng(1)
        files = [(f"snd/a/{i:03d}.wav", A + rng.normal(0, 0.1, 4), 100, rng.normal(0, 10, 4)) for i in range(200)]
        files += [(f"snd/quiet/{i}.wav", B + rng.normal(0, 0.1, 4), 5, rng.normal(0, 10, 4)) for i in range(4)]
        self.path = self.db("main.db", files)
        self.c = audio_corpus.Corpus(self.path)
        self.addCleanup(self.c.close)

    def test_random_draws_from_every_file_and_repeats_with_its_rng(self):
        one = self.c.find(level="event", order="random", limit=60, rng=np.random.default_rng(7))
        again = self.c.find(level="event", order="random", limit=60, rng=np.random.default_rng(7))
        other = self.c.find(level="event", order="random", limit=60, rng=np.random.default_rng(8))
        self.assertEqual([u.id for u in one], [u.id for u in again])
        self.assertNotEqual([u.id for u in one], [u.id for u in other])
        self.assertEqual(len(one), 60)
        self.assertGreater(max(u.file for u in one), 150)   # not only the first files stored
        self.assertLess(min(u.file for u in one), 50)
        self.assertTrue(all(u.level == "event" for u in one))

    def test_random_with_few_matches_returns_them_all(self):
        few = self.c.find(level="event", order="random", where={"path": "quiet"}, limit=100, rng=np.random.default_rng(1))
        self.assertEqual(len(few), 20)
        one_each = self.c.find(level="event", order="random", per_file=1, limit=50, rng=np.random.default_rng(1))
        self.assertEqual(len({u.file for u in one_each}), 50)

    def test_near_finds_the_unit_s_own_file_even_stored_last(self):
        last = self.c.find(level="event", where={"file": 200}, limit=1)[0]
        near = self.c.find(level="event", near={"unit": last.id}, limit=10)
        self.assertEqual({u.file for u in near}, {200})
        self.assertNotIn(last.id, [u.id for u in near])
        self.assertEqual([u.distance for u in near], sorted(u.distance for u in near))
        spread = self.c.find(level="event", near={"unit": last.id}, limit=10, per_file=2)
        self.assertEqual(len(spread), 10)
        self.assertEqual(max(sum(u.file == f for u in spread) for f in {u.file for u in spread}), 2)

    def test_near_is_kept_until_the_database_is_written(self):
        last = self.c.find(level="event", where={"file": 1}, limit=1)[0]
        self.c.find(level="event", near={"unit": last.id}, limit=3)
        self.assertEqual(len(self.c._near), 1)
        db = sqlite3.connect(self.path)
        db.execute("UPDATE files SET duration_ms = 999 WHERE id = 1")
        db.commit()
        db.close()
        self.c.find(level="file", limit=1)   # refresh: the database was written
        self.assertEqual(len(self.c._near), 0)

    def test_per_file_without_words_gives_the_limit(self):
        found = self.c.find(level="event", per_file=1, limit=20)
        self.assertEqual(len(found), 20)
        self.assertEqual(len({u.file for u in found}), 20)
        ordered = self.c.find(level="event", per_file=2, limit=30, order="-lufs")
        self.assertEqual(len(ordered), 30)
        lufs = [u["lufs"] for u in ordered]
        self.assertEqual(lufs, sorted(lufs, reverse=True))

    def test_the_scope_comes_before_the_best_files(self):
        audio_corpus.set_scope({"databases": {self.path: {"in": ["quiet"], "out": []}}})
        found = self.c.find(text="like a", level="event", text_files=20, limit=50)
        self.assertEqual(len(found), 20)   # the 4 quiet files' events, though 200 files match better
        self.assertTrue(all("/quiet/" in u.path for u in found))
        audio_corpus.set_scope(None)
        top = [f for f, _ in self.c.files_like("like a", 3, scoped=False)]
        whole = [u.id for f in top for u in self.c.find(level="file", where={"file": f})]   # file units: whole files
        audio_corpus.set_scope({"databases": {self.path: {"in": [], "out": []}}, "exclude": whole})
        self.assertFalse({u.file for u in self.c.find(text="like a", level="event", text_files=3, limit=50)} & set(top))
        self.assertEqual(len({u.file for u in self.c.find(text="like a", level="event", text_files=3, limit=500)}), 3)

    def test_words_with_per_file(self):
        found = self.c.find(text="like a", level="event", per_file=2, limit=30)
        self.assertEqual(len(found), 30)
        sims = [u.similarity for u in found]
        self.assertEqual(sims, sorted(sims, reverse=True))


class FolderTests(Base):
    def test_folders_are_whole_path_components(self):
        files = [(rel, A, 1, np.zeros(4)) for rel in ("x/drums/1.wav", "x/kickdrums/2.wav", "x/a_b/3.wav", "x/aXb/4.wav",
                                                       "x/100%/5.wav", "x/1000/6.wav", "x/drums2.wav")]
        path = self.db("f.db", files)
        c = audio_corpus.Corpus(path)
        self.addCleanup(c.close)

        def names(**scope):
            audio_corpus.set_scope({"databases": {path: scope.pop("rules", {"in": [], "out": []})}, **scope})
            return sorted(u.name for u in c.find(level="file", limit=50))
        self.assertEqual(names(rules={"in": ["drums"], "out": []}), ["1.wav"])
        self.assertEqual(names(rules={"in": [os.path.join(self.root, "x", "drums")], "out": []}), ["1.wav"])
        self.assertEqual(names(rules={"in": ["a_b"], "out": []}), ["3.wav"])
        self.assertEqual(names(rules={"in": ["100%"], "out": []}), ["5.wav"])
        self.assertEqual(names(rules={"in": [], "out": ["drums"]}), ["2.wav", "3.wav", "4.wav", "5.wav", "6.wav", "drums2.wav"])
        self.assertEqual(names(use=[os.path.join(self.root, "x", "drums")]), ["1.wav"])
        self.assertEqual(names(exclude=["a_b", os.path.join(self.root, "x", "drums")]),
                         ["2.wav", "4.wav", "5.wav", "6.wav", "drums2.wav"])
        audio_corpus.set_scope(None)
        self.assertEqual(sorted(u.name for u in c.find(level="file", where={"path": "a_b"})), ["3.wav"])


class FindAllTests(Base):
    def setUp(self):
        super().setUp()
        rng = np.random.default_rng(2)
        self.one = audio_corpus.Corpus(self.db("one.db", [(f"o/{i}.wav", A + rng.normal(0, 0.3, 4), 3, rng.normal(0, 1, 4))
                                                          for i in range(10)]))
        self.two = audio_corpus.Corpus(self.db("two.db", [(f"t/{i}.wav", A + rng.normal(0, 0.3, 4), 3, rng.normal(0, 1, 4))
                                                          for i in range(10)]))
        self.addCleanup(self.one.close)
        self.addCleanup(self.two.close)

    def test_what_is_asked_orders_the_merge(self):
        both = [self.one, self.two]
        loud = audio_corpus.find_all(both, text="like a", level="event", order="-lufs", limit=12, fields=["lufs"])
        self.assertEqual([u["lufs"] for u in loud], sorted((u["lufs"] for u in loud), reverse=True))
        self.assertEqual({u.corpus.name for u in loud}, {"one", "two"})
        near = audio_corpus.find_all(both, text="like a", level="event", near={"lufs": -20}, limit=12)
        self.assertEqual([u.distance for u in near], sorted(u.distance for u in near))
        alike = audio_corpus.find_all(both, text="like a", level="event", limit=12)
        self.assertEqual([u.similarity for u in alike], sorted((u.similarity for u in alike), reverse=True))
        rand = audio_corpus.find_all(both, text="like a", level="event", order="random", limit=12, rng=np.random.default_rng(3))
        self.assertEqual([u.corpus.name for u in rand[:4]], ["one", "two", "one", "two"])   # by turns, not re-sorted


class RecomposeScopeTests(Base):
    def test_the_recipe_s_saved_scope_is_applied(self):
        recipes = os.path.join(self.root, "recipes")
        os.makedirs(recipes)
        recipe = os.path.join(recipes, "r.py")
        with open(recipe, "w") as f:
            f.write("# r\ndef process(x, sr, p):\n    return x\n")
        about = {"description": "r", "params": {}, "material_lists": {"use": [3], "exclude": ["freesound:4"]},
                 "negative_prompt": "delay, music", "style_reference": ["Otherworld"]}
        with open(os.path.join(recipes, "r.json"), "w") as f:
            json.dump(about, f)
        saved = os.environ.pop("BACHMCP_DATABASE", None)
        self.addCleanup(lambda: saved is not None and os.environ.__setitem__("BACHMCP_DATABASE", saved))
        self.addCleanup(audio_style.set_reference, [])
        scope = recompose.apply_scope(recipe)
        self.assertEqual((audio_corpus._lists["use"], audio_corpus._lists["exclude"]), ([], ["freesound:4"]))   # use: the instance's use_only, not the recipe's
        self.assertEqual(audio_corpus.negative(), ["delay", "music"])
        self.assertEqual(audio_style._reference_entries, ["Otherworld"])
        self.assertIsNone(audio_corpus._scope)   # no settings of the instance: every database
        self.assertNotIn("databases", scope)

        main = self.db("main.db", [("m/1.wav", A, 1, np.zeros(4))])
        published = BufferSettings.from_dict({"soundfile_sources": [["db", main, "drums"]]})
        publish_settings(self.root, "r", published)                       # as the instance's runner does
        self.addCleanup(retire_settings, self.root, "r")
        recompose.apply_scope(recipe)
        self.assertEqual(audio_corpus._scope, {main: {"in": ["drums"], "out": []}})


class StyleTests(Base):
    def setUp(self):
        super().setUp()
        self.path = self.db("main.db", [("s/1.wav", A, 1, np.zeros(4)), ("s/2.wav", B, 1, np.ones(4))])
        saved = os.environ.get("BACHMCP_DATABASE")
        os.environ["BACHMCP_DATABASE"] = self.path
        self.addCleanup(lambda: os.environ.__setitem__("BACHMCP_DATABASE", saved) if saved is not None
                        else os.environ.pop("BACHMCP_DATABASE", None))
        self.addCleanup(audio_style.set_reference, [])
        self.addCleanup(audio_style._spaces.clear)

    def test_the_reference_is_built_again_when_the_database_changes(self):
        built = []

        class Stub:
            def __init__(self, entries):
                built.append(list(entries))
                self.state = ()
        with mock.patch.object(audio_style, "Reference", Stub):
            audio_style.set_reference(["s"])
            first = audio_style.reference()
            self.assertIs(audio_style.reference(), first)
            db = sqlite3.connect(self.path)
            db.execute("INSERT INTO files VALUES (3, ?, '3.wav', 'ok', 1000, 'h3')", (os.path.join(self.root, "s", "3.wav"),))
            db.commit()
            db.close()
            self.assertIsNot(audio_style.reference(), first)
        self.assertEqual(len(built), 2)

    def test_the_fx_sidecar_keeps_vectors_of_its_model_only(self):
        wav = os.path.join(self.root, "s", "1.wav")
        os.makedirs(os.path.dirname(wav), exist_ok=True)
        soundfile.write(wav, np.zeros((4800, 1), np.float32), 48000)
        model = mock.Mock()
        model.embed.return_value = np.ones(8, np.float32)
        space = audio_style.Space(audio_corpus.corpus(self.path))
        side = space._sidecar()
        side.execute("INSERT INTO fx VALUES (1, 'h1', 'another-model', ?)", (np.zeros(8, "<f4").tobytes(),))
        side.commit()
        with mock.patch.object(audio_style, "fx_model", return_value=model), \
                mock.patch.object(audio_style, "fx_model_id", return_value="fxencoder-plusplus"):
            found = space.fx([1])
            self.assertEqual(model.embed.call_count, 1)     # another model's vector: heard again
            np.testing.assert_array_equal(found[1], np.ones(8))
            space.fx([1])
            self.assertEqual(model.embed.call_count, 1)     # its own: kept
        self.assertEqual(side.execute("SELECT model FROM fx WHERE file = 1").fetchone()[0], "fxencoder-plusplus")
        side.close()


if __name__ == "__main__":
    unittest.main()
