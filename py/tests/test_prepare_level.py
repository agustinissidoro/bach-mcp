"""Every unit material() gives comes at one loudness (audio_compose PREPARE "level"): a recipe's gain_db
means the same in every option, whatever file each option takes."""
import os
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_compose as C  # noqa: E402
import audio_treat  # noqa: E402

SR = 48000
T = np.arange(SR * 6) / SR


def tone(gain):
    x = np.sin(2 * np.pi * 330 * T) * np.exp(-T / 2.0) * gain
    return C.Sound(np.stack([x, x], 1).astype(np.float32), SR)


class PrepareLevelTest(unittest.TestCase):
    def test_loud_and_quiet_recordings_come_alike(self):
        loud, quiet = C.prepare(tone(0.5)), C.prepare(tone(0.005))
        a, b = audio_treat.loudness(loud.samples, SR), audio_treat.loudness(quiet.samples, SR)
        self.assertAlmostEqual(a, C.LEVEL_LUFS, delta=0.5)
        self.assertAlmostEqual(b, C.LEVEL_LUFS, delta=0.5)

    def test_level_is_the_last_step(self):
        steps = C.preparation(tone(0.1))
        self.assertEqual(steps[-1], {"op": "level", "lufs": C.LEVEL_LUFS})

    def test_another_loudness_or_none(self):
        s = C.prepare(tone(0.1), {"level": -30})
        self.assertAlmostEqual(audio_treat.loudness(s.samples, SR), -30.0, delta=0.5)
        raw = tone(0.1)
        kept = C.prepare(raw, {"level": False})
        self.assertNotIn("level", [st["op"] for st in C.preparation(raw, {"level": False})])
        self.assertAlmostEqual(audio_treat.loudness(kept.samples, SR), audio_treat.loudness(raw.samples, SR), delta=0.3)

    def test_the_peak_is_never_pushed_past_full_scale(self):
        click = np.zeros(SR * 2, np.float32)
        click[1000:1100] = 0.05   # a high crest: -23 LUFS would need a peak far past 1
        s = C.prepare(C.Sound(np.stack([click, click], 1), SR), {"trim": False, "low_hz": 0})
        self.assertLessEqual(float(np.max(np.abs(s.samples))), C.LEVEL_PEAK + 1e-6)


if __name__ == "__main__":
    unittest.main()
