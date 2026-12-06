"""buffer_settings database_level: the levels the material comes from (settings.py -> audio_corpus scope),
every search kept to them, on the sources' databases only.
Run: python -m unittest discover -s py/tests"""

import os
import shutil
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_compose  # noqa: E402
import audio_corpus  # noqa: E402
from test_material_sources import DOG, METAL, WATER, WIND, WORDS, make_db  # noqa: E402
from bach_mcp.audio_processing import settings as settings_mod  # noqa: E402
from bach_mcp.audio_processing.settings import BufferSettings  # noqa: E402


class SettingTests(unittest.TestCase):
    def test_set_all_and_unknown(self):
        s = BufferSettings()
        self.assertIsNone(s.levels)
        self.assertIsNone(s.set("database_level", ["section", "Layer", "section"]))
        self.assertEqual(s.levels, ["section", "layer"])
        self.assertIn("not a level", s.set("database_level", ["sections"]))
        self.assertEqual(s.levels, ["section", "layer"])          # nothing changed
        self.assertIsNone(s.set("database_level", ["all"]))
        self.assertIsNone(s.levels)
        self.assertTrue(s.is_default())

    def test_saved_scoped_and_told(self):
        s = BufferSettings()
        s.set("database_level", ["attack", "layer"])
        self.assertEqual(BufferSettings.from_dict(s.as_dict()).levels, ["attack", "layer"])
        self.assertIsNone(BufferSettings.from_dict(BufferSettings().as_dict()).levels)
        self.assertEqual(s.scope()["levels"], ["attack", "layer"])
        self.assertIsNone(BufferSettings().scope()["levels"])
        block = s.prompt_block()
        self.assertIn("database_level", block)
        self.assertIn("attack, layer", block)

    def test_the_levels_are_audio_corpus_s(self):
        self.assertEqual(settings_mod.LEVELS, audio_corpus.LEVELS)


class SearchTests(unittest.TestCase):
    """make_db: each file a file unit and one event."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        os.makedirs(os.path.join(self.root, "databases"))
        self.main = make_db(os.path.join(self.root, "databases", "main.db"),
                            [("dog.wav", DOG), ("wind.wav", WIND), ("water.wav", WATER)], os.path.join(self.root, "mine"))
        self.other = make_db(os.path.join(self.root, "other.db"), [("metal.wav", METAL)], os.path.join(self.root, "other"))
        real = audio_corpus.Corpus.text_embedding
        audio_corpus.Corpus.text_embedding = lambda self, text: WORDS.get(text, np.full(4, 0.5, dtype=np.float32))
        self.addCleanup(setattr, audio_corpus.Corpus, "text_embedding", real)
        self.addCleanup(self._close)

    def _close(self):
        audio_corpus.set_scope(None)
        audio_compose.set_materials({})
        for c in audio_corpus._open.values():
            c.close()
        audio_corpus._open.clear()

    def scope(self, levels):
        s = BufferSettings()
        s.set("soundfile_sources", [self.main], self.root)
        if levels:
            s.set("database_level", levels)
        audio_corpus.set_scope({**s.scope(), "playground": self.root})
        return audio_corpus.corpus(self.main)

    def test_no_level_named_finds_only_those_kept(self):
        c = self.scope(["event"])
        self.assertEqual({u.level for u in c.find(limit=100)}, {"event"})
        self.assertEqual({u.level for u in c.find(text="a dog", limit=100)}, {"event"})
        self.assertEqual(c.kept_levels(), ["event"])
        c = self.scope(None)
        self.assertEqual({u.level for u in c.find(limit=100)}, {"file", "event"})
        self.assertIsNone(c.kept_levels())

    def test_levels_named_are_kept_to_or_refused(self):
        c = self.scope(["event"])
        self.assertEqual({u.level for u in c.find(level=["file", "event"], limit=100)}, {"event"})
        with self.assertRaises(audio_corpus.CorpusError) as said:
            c.find(level="file")
        self.assertIn("database_level", str(said.exception))
        with self.assertRaises(audio_corpus.CorpusError) as said:   # a level the database lacks: as before
            c.find(level="layer")
        self.assertIn("no level layer", str(said.exception))

    def test_a_level_the_database_lacks_finds_nothing(self):
        c = self.scope(["layer"])
        self.assertEqual(c.find(limit=100), [])
        self.assertEqual(c.find(text="a dog", limit=100), [])

    def test_not_on_a_database_outside_the_sources(self):
        self.scope(["event"])
        other = audio_corpus.Corpus(self.other)   # a reference instance's, say
        self.addCleanup(other.close)
        self.assertIsNone(other.kept_levels())
        self.assertEqual([u.name for u in other.find(level="file")], ["metal.wav"])

    def test_a_refused_role_is_named(self):
        self.scope(["event"])
        audio_compose.set_materials({"hit": {"text": "a dog", "level": "file"}})
        with self.assertRaises(audio_corpus.CorpusError) as said:
            audio_compose.candidates("hit")
        self.assertIn("material hit:", str(said.exception))
        self.assertIn("database_level", str(said.exception))
        audio_compose.set_materials({"hit": {"text": "a dog"}})
        self.assertTrue(all(u.level == "event" for u in audio_compose.candidates("hit")))


if __name__ == "__main__":
    unittest.main()
