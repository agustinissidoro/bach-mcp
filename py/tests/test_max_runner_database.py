"""buffer_settings database: the same as call database, for one instance (max_runner.py).
Run: python -m unittest discover -s py/tests"""

import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bach_mcp", "audio_processing"))

import max_runner  # noqa: E402


class BufferSettingsDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.folder, "databases"))
        open(os.path.join(self.folder, "databases", "mine.db"), "wb").close()
        self.said = []
        patches = [mock.patch.object(max_runner, "playground", self.folder),
                   mock.patch.object(max_runner, "name", ""),
                   mock.patch.object(max_runner, "out", lambda *w: self.said.append(w))]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.folder, True)

    def sources(self, who):
        return max_runner.runner.settings(who).sources

    def test_buffer_settings_database_sets_that_instance(self):
        max_runner.buffer_settings("one", "database", "mine", "freesound")
        mine = os.path.join(self.folder, "databases", "mine.db")
        self.assertIn(("db", mine, ""), self.sources("one"))
        self.assertIn(("freesound", "", ""), self.sources("one"))
        self.assertIn(("database", mine, "freesound"), self.said)
        self.assertNotIn(("db", mine, ""), self.sources("two"))   # another instance keeps its own

    def test_same_as_call_database(self):
        max_runner.buffer_settings("three", "database", "mine")   # fresh instances: the runner is shared
        max_runner.database("four", "mine")
        self.assertEqual(self.sources("three"), self.sources("four"))

    def test_database_keeps_freesound_in_either_order(self):
        fs = ("freesound", "", "")
        max_runner.buffer_settings("one", "freesound", "1")           # the patcher's order at load
        max_runner.buffer_settings("one", "database", "mine")
        max_runner.buffer_settings("two", "database", "mine")
        max_runner.buffer_settings("two", "freesound", "1")
        for who in ("one", "two"):
            self.assertIn(fs, self.sources(who))
            self.assertEqual(1, self.sources(who).count(fs))
        max_runner.buffer_settings("one", "freesound", "0")           # only freesound 0 takes it off
        max_runner.buffer_settings("one", "database", "mine")
        self.assertNotIn(fs, self.sources("one"))

    def test_candidates_is_the_patch_name_for_variations(self):
        max_runner.buffer_settings("five", "candidates", "5")         # @candidates 5 on bachmcp.soundrender~
        self.assertEqual(max_runner.runner.settings("five").variations, 5)
        max_runner.buffer_settings("five", "candidates", "0")         # out of range: said, nothing changed
        self.assertEqual(max_runner.runner.settings("five").variations, 5)
        self.assertTrue(any("variations is 1 to" in str(w) for w in self.said))

    def test_buffer_settings_target(self):
        max_runner.buffer_settings("one", "target", "elsewhere")
        self.assertEqual(max_runner.runner._get("one").target, "elsewhere")
        max_runner.buffer_settings("one", "target", "a", "b")          # two names: an error, nothing changed
        self.assertTrue(any(w[:2] == ("one", "error") for w in self.said))
        self.assertEqual(max_runner.runner._get("one").target, "elsewhere")
        max_runner.buffer_settings("one", "target")                    # no name: the instance's own
        self.assertEqual(max_runner.runner._get("one").target, "one")
        max_runner.buffer_process_target("one", "x")
        max_runner.buffer_process_target("one", "none")
        self.assertEqual(max_runner.runner._get("one").target, "one")

    def test_unknown_database_is_an_error_and_changes_nothing(self):
        before = list(self.sources("one"))
        max_runner.buffer_settings("one", "database", "nothere")
        self.assertEqual(before, self.sources("one"))
        self.assertTrue(any(w[:2] == ("one", "error") and "database:" in w[2] for w in self.said))


if __name__ == "__main__":
    unittest.main()
