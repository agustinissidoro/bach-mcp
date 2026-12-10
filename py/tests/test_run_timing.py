"""The fixes of 2026-12-08 (a send took ~15 min and timed out three times): a database recipe has no
check renders, each send has its own draft, a share of database_mix that goes nowhere is said, and pitch /
tune / glide in a row on a Sound are one Rubber Band pass."""

import os
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

from bach_mcp.audio_processing import worker  # noqa: E402
from bach_mcp.audio_processing.settings import BufferSettings  # noqa: E402
from bach_mcp.utilities import scratch  # noqa: E402


class DatabaseRecipeCheck(unittest.TestCase):
    def test_a_database_recipe_is_not_rendered_on_the_test_sound(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "r.py")
            with open(path, "w", encoding="utf-8") as f:
                f.write("import audio_compose\ndef process(x, sr, p):\n    raise RuntimeError('rendered')\n"
                        "    audio_compose.material(p, 'a')\n")
            calls = []
            real = worker.check
            worker.check = lambda *a, **k: calls.append(a) or {"ok": True, "runs": 1}
            try:
                answer = worker.listen({"file": path, "check": True, "spec": {},
                                        "source": "nowhere-in", "target": "nowhere"})
            except Exception:  # noqa: BLE001 - what comes after the check needs Max's memories
                answer = None
            finally:
                worker.check = real
            self.assertEqual(calls, [])
            if isinstance(answer, dict) and "checked" in answer:
                self.assertEqual(answer["checked"].get("skipped"), "database")


class OwnDraftPerSend(unittest.TestCase):
    def test_two_sends_write_two_files_and_each_finds_its_recipe(self):
        with tempfile.TemporaryDirectory() as d:
            final = os.path.join(d, "recipes", "ligeti.py")
            a, b = scratch.draft(final, "111"), scratch.draft(final, "222")
            self.assertNotEqual(a, b)
            self.assertEqual(os.path.basename(a), "ligeti.draft.py")
            for p in (a, b):
                with open(p, "w", encoding="utf-8") as f:
                    f.write("x")
                self.assertEqual(scratch.final(p), os.path.abspath(final))
            scratch.drop(a)
            self.assertTrue(os.path.exists(b))
            self.assertFalse(os.path.exists(os.path.dirname(a)))
            scratch.drop(b)


class MixThatGoesNowhere(unittest.TestCase):
    def test_two_shares_for_one_database_are_said(self):
        s = BufferSettings()
        s.sources = [("db", "/x/mydatabase.db", "")]
        s.mix = [0.5, 0.5]
        said = s.mix_ignored()
        self.assertIn("goes nowhere", said)
        self.assertIn("freesound 1", said)

    def test_shares_for_every_source_say_nothing(self):
        s = BufferSettings()
        s.sources = [("db", "/x/mydatabase.db", ""), ("freesound", "", "")]
        s.mix = [0.5, 0.5]
        self.assertEqual(s.mix_ignored(), "")


class PitchInOnePass(unittest.TestCase):
    def test_tune_then_glide_is_one_pass_as_long_as_the_sound(self):
        import audio_compose
        import audio_treat as at
        sr = 48000
        t = np.arange(sr * 3) / sr
        x = np.stack([np.sin(2 * np.pi * 220 * t)] * 2, axis=1).astype(np.float32) * 0.3
        passes = []
        real = at._shift
        at._shift = lambda *a, **k: passes.append(a[2]) or real(*a, **k)
        try:
            y = audio_compose.Sound(x, sr).tune(5700, 6200).glide(0.0, 300.0)
            self.assertEqual(y.ms, 3000.0)   # known before the render
            self.assertEqual(passes, [])
            out = y.samples
        finally:
            at._shift = real
        self.assertEqual(len(passes), 1)
        self.assertEqual(out.shape, x.shape)
        self.assertAlmostEqual(float(passes[0][0]), 5.0, places=6)
        self.assertAlmostEqual(float(passes[0][-1]), 8.0, places=6)
        self.assertEqual([h["op"] for h in y.history], ["tune", "glide"])


if __name__ == "__main__":
    unittest.main()
