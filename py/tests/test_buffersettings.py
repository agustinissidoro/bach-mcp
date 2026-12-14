"""Tests for what [bachmcp.gui.buffersettings] reads: BufferSettings.as_words (every setting as the words
that set it again) and the runner's settings_words (with target, source, auto_dump).
Run: python -m unittest discover -s py/tests"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from bach_mcp.audio_processing.settings import KEYS, BufferSettings  # noqa: E402


class AsWordsTest(unittest.TestCase):
    def roundtrip(self, s: BufferSettings, playground: str = "") -> BufferSettings:
        back = BufferSettings()
        words = s.as_words()
        for key, value in words.items():
            if key == "freesound":   # said by soundfile_sources already
                continue
            why = back.set(key, [str(w) for w in value], playground)
            self.assertIsNone(why, f"{key} {value}: {why}")
        return back

    def test_every_setting_has_words(self):
        words = BufferSettings().as_words()
        self.assertEqual(set(KEYS) - set(words), set())
        for key, value in words.items():
            self.assertTrue(value, f"{key}: no words (its word for nothing is none or all)")

    def test_defaults_come_back(self):
        self.assertEqual(self.roundtrip(BufferSettings()).as_dict(), BufferSettings().as_dict())

    def test_set_values_come_back(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "databases"))
            db = os.path.join(root, "databases", "mine.db")
            open(db, "w").close()
            folder = os.path.join(root, "sounds with spaces")
            os.makedirs(folder)
            s = BufferSettings()
            for key, words in (("soundfile_sources", ["database/drums", "mine.db/perc", folder, "freesound"]),
                               ("soundfile_sources_exclude", ["freesound"]), ("fx_exclude", ["reverse"]),
                               ("variations", ["8"]), ("plans", ["3"]), ("variety", ["0.4"]), ("explore", ["2"]),
                               ("freesound_candidates", ["40"]), ("material_exclude", ["12", "freesound:7"]),
                               ("negative_prompt", ["delay,", "a", "dog", "barking"]), ("style_reference", ["Otherworld"]),
                               ("become_mode", ["0"]), ("use_only", [folder, "3"]), ("use_only_recursive", ["0"]),
                               ("use", ["freesound:9"]), ("database_mix", ["0.5", "-1"]),
                               ("database_level", ["file", "attack"]), ("allow_vst", ["1"]), ("listen", ["1"]),
                               ("sanity_check", ["0"]), ("freesound_write_with_preview", ["1"]),
                               ("rubber_band_model", ["r3"]), ("placed_time_limit", ["120"]), ("length_ms", ["5000"])):
                self.assertIsNone(s.set(key, words, root), key)
            back = self.roundtrip(s, root)
            self.assertEqual(back.as_dict(), s.as_dict())
            self.assertIn(folder, s.as_words()["use_only"])   # a path with spaces is one word

    def test_nothing_words(self):
        s = BufferSettings()
        s.set("soundfile_sources", ["none"])
        w = s.as_words()
        self.assertEqual(w["soundfile_sources"], ["none"])
        self.assertEqual(w["freesound"], [0])
        self.assertEqual(w["fx"], ["all"])
        self.assertEqual(w["database_level"], ["all"])


class RunnerWordsTest(unittest.TestCase):
    def test_instance_words(self):
        from bach_mcp.audio_processing.runner import ProcessRunner
        runner = ProcessRunner.__new__(ProcessRunner)   # no worker: only the instances' state is read
        import threading
        runner._lock = threading.RLock()
        runner._instances = {}
        runner.set_auto = ProcessRunner.set_auto.__get__(runner)
        with runner._lock:
            runner._get("r1").target = "pepe"
        runner.set_auto("r1", True)
        words = runner.settings_words("r1")
        self.assertEqual(words["target"], ["pepe"])
        self.assertEqual(words["source"], ["r1-in"])
        self.assertEqual(words["auto_dump"], [1])
        self.assertEqual(words["variations"], [6])


if __name__ == "__main__":
    unittest.main()
