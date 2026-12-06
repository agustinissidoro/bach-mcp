"""The result's sudden falls (a ring cut short) are said in the answer, measured on the result alone
(worker.level_falls); a natural decay and the music's own rhythm say nothing."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bach_mcp.audio_processing import worker  # noqa: E402

SR = 48000
T = np.arange(SR * 8) / SR


class LevelFallsTest(unittest.TestCase):
    def test_a_cut_ring_is_said_at_its_moment(self):
        x = np.sin(2 * np.pi * 440 * T) * 0.5
        x[int(0.45 * SR):] *= 0.02
        x[3 * SR:] = np.random.default_rng(1).standard_normal(5 * SR) * 0.2
        said = worker.level_falls(np.stack([x, x], 1).astype(np.float32), SR)
        self.assertEqual(len(said), 1)
        self.assertIn("at 0.45 s", said[0])

    def test_a_natural_decay_says_nothing(self):
        bell = np.sin(2 * np.pi * 440 * T) * np.exp(-T / 2.5) * 0.5
        self.assertEqual(worker.level_falls(bell[:, None].astype(np.float32), SR), [])

    def test_rhythm_says_nothing(self):
        r = np.zeros_like(T)
        noise = np.random.default_rng(2).standard_normal(2000) * 0.5
        for k in range(16):
            r[int(k * 0.5 * SR):int(k * 0.5 * SR) + 2000] = noise
        self.assertEqual(worker.level_falls(r[:, None].astype(np.float32), SR), [])

    def test_the_end_says_nothing(self):
        x = np.sin(2 * np.pi * 440 * T) * 0.5
        x[int(7.5 * SR):] = 0
        self.assertEqual(worker.level_falls(x[:, None].astype(np.float32), SR), [])


class LevelBuriedTest(unittest.TestCase):
    def test_a_hit_then_near_silence_is_said(self):
        x = np.random.default_rng(3).standard_normal(SR * 8) * 0.003
        x[:SR] = np.sin(2 * np.pi * 440 * T[:SR]) * 0.5
        said = worker.level_buried(x[:, None].astype(np.float32), SR)
        self.assertEqual(len(said), 1)
        self.assertIn("hardly heard", said[0])

    def test_a_hit_then_a_layer_near_its_level_says_nothing(self):
        x = np.random.default_rng(4).standard_normal(SR * 8) * 0.08
        x[:SR] += np.sin(2 * np.pi * 440 * T[:SR]) * 0.5
        self.assertEqual(worker.level_buried(x[:, None].astype(np.float32), SR), [])


if __name__ == "__main__":
    unittest.main()
