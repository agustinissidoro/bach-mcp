"""A recipe whose options are hardly heard is refused before it is loaded (send_buffer_process level_refusal),
at most LEVEL_REFUSALS times per prompt; and the Sound measures it can fix it with (loud_until, level_at)."""
import os
import sys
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
