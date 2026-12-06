"""buffer_settings use_only / use_only_recursive (settings.py -> audio_corpus scope, never on
freesound.db) and target as a plain bachmcp.shmbuffer~ (one sound: one option a run).
Run: python -m unittest discover -s py/tests"""

import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
import uuid

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_corpus  # noqa: E402
from test_material_sources import DOG, METAL, WATER, WIND, make_db  # noqa: E402
from bach_mcp.audio_processing import worker  # noqa: E402
from bach_mcp.audio_processing.runner import _Instance  # noqa: E402
from bach_mcp.audio_processing.settings import BufferSettings  # noqa: E402
from bach_mcp.utilities.shmbuffer import NoShmBuffer, PShmBuffer, ShmBuffer, is_plain  # noqa: E402


class UseOnlySettingTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.a = os.path.join(self.root, "a")
        self.b = os.path.join(self.root, "b.wav")
        os.makedirs(self.a)
        open(self.b, "wb").close()

    def test_set_add_remove_none(self):
        s = BufferSettings()
        self.assertIsNone(s.set("use_only", [self.a]))
        self.assertEqual(s.only, [self.a])
        self.assertIsNone(s.set("use_only", ["add", self.b]))
        self.assertEqual(s.only, [self.a, self.b])
        self.assertIsNone(s.set("use_only", ["remove", self.a]))
        self.assertEqual(s.only, [self.b])
        self.assertIsNone(s.set("use_only", ["none"]))
        self.assertEqual(s.only, [])

    def test_a_missing_path_changes_nothing(self):
        s = BufferSettings()
        s.set("use_only", [self.a])
        self.assertIn("no unit or file", s.set("use_only", [os.path.join(self.root, "nothere")]))
        self.assertEqual(s.only, [self.a])

    def test_max_paths_and_recursive_flag(self):
        s = BufferSettings()
        self.assertIsNone(s.set("use_only", ["Macintosh HD:" + self.a]))
        self.assertEqual(s.only, [self.a])
        self.assertTrue(s.only_recursive)
        self.assertIsNone(s.set("use_only_recursive", ["0"]))
        self.assertFalse(s.only_recursive)
        self.assertIn("1 or 0", s.set("use_only_recursive", ["maybe"]))
        self.assertEqual(s.scope()["only"], [self.a])
        self.assertFalse(s.scope()["only_recursive"])

    def test_saved_and_told(self):
        s = BufferSettings()
        s.set("use_only", [self.a])
        s.set("use_only_recursive", ["0"])
        back = BufferSettings.from_dict(s.as_dict())
        self.assertEqual((back.only, back.only_recursive), ([self.a], False))
        block = s.prompt_block()
        self.assertIn(self.a, block)
        self.assertIn("not their subfolders", block)


class FreesoundFlagTests(unittest.TestCase):
    def test_on_and_off_leave_the_other_sources(self):
        s = BufferSettings()
        s.set("soundfile_sources", ["database"])
        self.assertFalse(s.freesound)
        self.assertIsNone(s.set("freesound", ["1"]))
        self.assertTrue(s.freesound)
        self.assertEqual(s.sources, [("db", "", ""), ("freesound", "", "")])
        self.assertIsNone(s.set("freesound", ["1"]))                  # not twice
        self.assertEqual(len(s.sources), 2)
        self.assertIsNone(s.set("freesound", ["0"]))
        self.assertEqual(s.sources, [("db", "", "")])
        self.assertIn("1 or 0", s.set("freesound", ["yes"]))

    def test_on_lifts_an_exclusion(self):
        s = BufferSettings()
        s.set("soundfile_sources_exclude", ["freesound"])
        self.assertFalse(s.freesound)
        s.set("freesound", ["1"])
        self.assertTrue(s.freesound)


class UseOnlyCorpusTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        os.makedirs(os.path.join(self.root, "databases"))
        self.mine = os.path.join(self.root, "mine")
        self.main = make_db(os.path.join(self.root, "databases", "main.db"),
                            [("dog.wav", DOG), ("wind.wav", WIND), ("water.wav", WATER)], self.mine)
        sub = os.path.join(self.mine, "sub")   # water.wav moves into mine/sub
        os.makedirs(sub)
        os.rename(os.path.join(self.mine, "water.wav"), os.path.join(sub, "water.wav"))
        db = sqlite3.connect(self.main)
        db.execute("UPDATE files SET path = ? WHERE name = 'water.wav'", (os.path.join(sub, "water.wav"),))
        db.commit()
        db.close()
        make_db(os.path.join(self.root, "databases", "freesound.db"),
                [("1-metal.mp3", METAL), ("2-bark.mp3", DOG)], os.path.join(self.root, "freesound", "previews"))
        self.addCleanup(self._close)

    def _close(self):
        audio_corpus.set_scope(None)
        for c in audio_corpus._open.values():
            c.close()
        audio_corpus._open.clear()

    def names(self, only, recursive=True):
        s = BufferSettings()
        s.set("soundfile_sources", [self.main, "freesound"], self.root)
        s.set("use_only", only)
        s.set("use_only_recursive", ["1" if recursive else "0"])
        audio_corpus.set_scope({**s.scope(), "playground": self.root})
        mine = {u.name for u in audio_corpus.corpus(self.main).find(level="file")}
        found = {u.name for u in audio_corpus.freesound().find(level="file")}
        return mine, found

    def test_a_folder_with_its_subfolders(self):
        mine, found = self.names([self.mine])
        self.assertEqual(mine, {"dog.wav", "wind.wav", "water.wav"})
        self.assertEqual(found, {"1-metal.mp3", "2-bark.mp3"})          # Freesound untouched

    def test_a_folder_without_its_subfolders(self):
        mine, found = self.names([self.mine], recursive=False)
        self.assertEqual(mine, {"dog.wav", "wind.wav"})
        self.assertEqual(found, {"1-metal.mp3", "2-bark.mp3"})

    def test_files_and_a_subfolder(self):
        mine, _ = self.names([os.path.join(self.mine, "dog.wav"), os.path.join(self.mine, "sub")])
        self.assertEqual(mine, {"dog.wav", "water.wav"})
        mine, _ = self.names([os.path.join(self.mine, "dog.wav")], recursive=False)   # a file is itself either way
        self.assertEqual(mine, {"dog.wav"})


class PlainTargetTests(unittest.TestCase):
    def name(self):
        name = "t" + uuid.uuid4().hex[:10]

        def gone():
            for opened in (PShmBuffer, ShmBuffer):
                try:
                    m = opened(name)
                    if opened is PShmBuffer:
                        m.clear()
                    m.unlink()
                except NoShmBuffer:
                    pass
        self.addCleanup(gone)
        return name

    def test_a_plain_target_holds_the_first_result(self):
        name = self.name()
        ShmBuffer.create(name, 10, 1, 48000.0).close()
        self.assertTrue(is_plain(name))
        one, two = np.full((100, 2), 0.5, dtype=np.float32), np.full((50, 2), -0.5, dtype=np.float32)
        worker._write(name, [(one, 44100.0), (two, 44100.0)])
        held = ShmBuffer(name)
        self.assertEqual(held.read().shape, (100, 2))
        self.assertEqual(held.sr, 44100.0)
        held.close()
        worker._write_member(name, 3, two, 48000.0)   # a point of the space: into it too
        self.assertEqual(ShmBuffer(name).read().shape, (50, 2))
        y, sr = worker._member_one(name)
        self.assertEqual((y.shape, sr), ((50, 2), 48000.0))
        with self.assertRaises(NoShmBuffer):
            PShmBuffer(name)                           # still a plain memory, not replaced

    def test_one_option_for_a_plain_target(self):
        name = self.name()
        instance = _Instance("src", name)
        instance.settings.variations = 6
        self.assertEqual((instance.options(), instance.first()), (6, f"{name}.1"))   # nothing yet: a pshmbuffer
        ShmBuffer.create(name, 10, 1, 48000.0).close()
        self.assertEqual((instance.options(), instance.first()), (1, name))

    def test_a_pshmbuffer_target_is_not_plain(self):
        name = self.name()
        PShmBuffer.create(name)
        self.assertFalse(is_plain(name))
        worker._write(name, [(np.zeros((10, 1), dtype=np.float32), 48000.0)] * 2)
        self.assertEqual(len(PShmBuffer(name)), 2)


if __name__ == "__main__":
    unittest.main()
