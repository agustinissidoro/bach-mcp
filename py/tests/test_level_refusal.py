"""A recipe whose options are hardly heard is refused before it is loaded (send_buffer_process level_refusal),
at most LEVEL_REFUSALS times per prompt; and the Sound measures it can fix it with (loud_until, level_at)."""
import os
import shutil
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_compose as C  # noqa: E402
from bach_mcp.audio_processing import worker  # noqa: E402
from bach_mcp.tools import buffer_process_tools as B  # noqa: E402

SR = 48000


class LevelRefusalTest(unittest.TestCase):
    def setUp(self):
        B._level_refusals.clear()

    def heard(self):
        x = np.random.default_rng(3).standard_normal(SR * 8) * 0.003
        x[:SR] = np.sin(2 * np.pi * 440 * np.arange(SR) / SR) * 0.5
        notes = worker.level_buried(x[:, None].astype(np.float32), SR)
        return {"warnings": ["the result peaks at +1 dBFS"] + [f"option 2: {w}" for w in notes]}

    def test_the_notes_of_every_option_without_their_marker(self):
        notes = B.level_notes(self.heard())
        self.assertEqual(len(notes), 1)
        self.assertTrue(notes[0].startswith("option 2: "))
        self.assertNotIn(B.LEVEL_NOTE, notes[0])

    def test_refused_twice_per_prompt_then_loaded(self):
        notes = B.level_notes(self.heard())
        first = B.level_refusal("x", "a bell", notes)
        self.assertIn("hardly heard", first)
        self.assertIn("1 more refusal", first)
        self.assertIn("loaded even with these notes", B.level_refusal("x", "a bell", notes))
        self.assertIsNone(B.level_refusal("x", "a bell", notes))
        self.assertIsNotNone(B.level_refusal("x", "rain", notes))      # another prompt counts again
        self.assertIsNotNone(B.level_refusal("y", "a bell", notes))    # and another instance

    def test_nothing_to_refuse(self):
        self.assertIsNone(B.level_refusal("x", "a bell", []))
        self.assertEqual(B._level_refusals, {})

    def test_the_marker_is_the_workers(self):
        self.assertEqual(B.LEVEL_NOTE, worker.LEVEL_NOTE)


class HeldRenderTest(unittest.TestCase):
    """A render refused for its level is kept: when the rounds of tools run out before the fix, it is loaded."""

    class Runner:
        def __init__(self, goal, sent=False):
            self._goal, self.sent = goal, sent

        def goal(self, name):
            return self._goal

        def already_sent(self, name):
            return self.sent

    def setUp(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        self.folder = os.path.join(root, "scratch")   # scratch.drop removes its folder once empty
        self.addCleanup(B.serve_runner, None)
        B.serve_runner(self.Runner("birds"))
        self.calls = []

    def draft(self, name="d.py"):
        os.makedirs(self.folder, exist_ok=True)
        path = os.path.join(self.folder, name)
        with open(path, "w") as f:
            f.write("x")
        return path

    def finish(self, spent=False):
        self.calls.append(spent)
        return "OK. Saved as recipes/x.py"

    def test_loaded_as_it_is_once(self):
        draft = self.draft()
        B._hold_render("x", "birds", draft, self.finish)
        self.assertEqual(B.load_held_render("x"), "OK. Saved as recipes/x.py")
        self.assertEqual(self.calls, [True])
        self.assertFalse(os.path.exists(draft), "its draft is gone")
        self.assertEqual(B.load_held_render("x"), "", "loaded once")

    def test_not_for_another_prompt_or_after_a_load(self):
        B._hold_render("x", "rain", self.draft(), self.finish)
        self.assertEqual(B.load_held_render("x"), "")
        B.serve_runner(self.Runner("birds", sent=True))
        B._hold_render("x", "birds", self.draft(), self.finish)
        self.assertEqual(B.load_held_render("x"), "")
        self.assertEqual(self.calls, [])

    def test_a_newer_render_replaces_it(self):
        old = self.draft("old.py")
        B._hold_render("x", "birds", old, lambda spent=False: "old")
        B._hold_render("x", "birds", self.draft("new.py"), lambda spent=False: "new")
        self.assertFalse(os.path.exists(old))
        self.assertEqual(B.load_held_render("x"), "new")

    def test_a_failing_load_says_nothing(self):
        def broken(spent=False):
            raise OSError("disk")
        B._hold_render("x", "birds", self.draft(), broken)
        self.assertEqual(B.load_held_render("x"), "")


class SoundLevelTest(unittest.TestCase):
    def bell(self, tau, seconds):
        t = np.arange(int(SR * seconds)) / SR
        x = np.sin(2 * np.pi * 440 * t) * np.exp(-t / tau)
        return C.Sound(np.stack([x, x], 1).astype(np.float32), SR)

    def test_loud_until_follows_each_sound(self):
        long, short = self.bell(2.5, 15), self.bell(1.0, 6)
        # 12 dB down a decay of time constant tau: tau * ln 4 (the window's half length on top)
        self.assertAlmostEqual(long.loud_until(12), 2500 * np.log(4), delta=300)
        self.assertAlmostEqual(short.loud_until(12), 1000 * np.log(4), delta=300)

    def test_loud_until_a_steady_sound_is_its_length(self):
        t = np.arange(SR * 3) / SR
        s = C.Sound((np.sin(2 * np.pi * 440 * t) * 0.3)[:, None].astype(np.float32), SR)
        self.assertEqual(s.loud_until(12), s.ms)

    def test_level_at(self):
        s = self.bell(1.0, 6)
        self.assertGreater(s.level_at(200), s.level_at(3000) + 20)


if __name__ == "__main__":
    unittest.main()
