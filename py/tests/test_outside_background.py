"""A big use_only folder: its analysis goes on in the background, the run waits only outside.WAIT_SECONDS."""

import os
import sqlite3
import tempfile
import threading
import time
import types
import unittest
from unittest import mock

from bach_mcp.audio_processing import outside


class OutsideBackground(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        folder = os.path.join(self.root, "sounds")
        os.makedirs(folder)
        self.files = []
        for i in range(4):
            path = os.path.join(folder, f"s{i}.wav")
            with open(path, "wb") as f:
                f.write(b"x" * (10 + i))
            self.files.append(path)
        self.release = threading.Event()

    def _add(self, db, paths, recursive=False, settings=None):
        c = sqlite3.connect(db)
        c.execute("CREATE TABLE IF NOT EXISTS files (path TEXT, size INTEGER, state TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)")
        for i, p in enumerate(paths):
            if i == 1:
                self.release.wait(10)   # the rest only once the test lets it
            c.execute("INSERT INTO files VALUES (?, ?, 'ok')", (p, os.path.getsize(p)))
            c.commit()
        c.close()
        return {}

    def test_run_goes_on_while_analysis_runs(self):
        said = []
        core = types.SimpleNamespace(add=self._add)
        with mock.patch.object(outside, "find", return_value=([os.path.dirname(self.files[0])], self.files)), \
                mock.patch.object(outside, "_declared", return_value=[]), \
                mock.patch.dict("sys.modules", {"bach_mcp.audio_processing.database_core": core}), \
                mock.patch("bach_mcp.audio_processing.database_core", core, create=True):
            started = time.monotonic()
            note = outside.ensure(object(), self.root, "inst", said.append, wait=0.5)
            self.assertLess(time.monotonic() - started, 3)
            self.assertIn("1 of 4", note)
            self.assertIn("background", note)
            again = outside.ensure(object(), self.root, "inst", said.append, wait=0.2)   # joins the same job
            self.assertIn("of 4", again)
            self.release.set()
            self.assertEqual(outside.ensure(object(), self.root, "inst", said.append, wait=5), "")
        self.assertEqual(sum("analysing 4 sounds" in s for s in said), 1)
        self.assertTrue(any("4 analysed" in s for s in said))


if __name__ == "__main__":
    unittest.main()
