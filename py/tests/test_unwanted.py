"""A role's "unwanted": what a negative term looks like in the measures. Units inside every range go last
(soft: they stay), and the look and the Selection count them."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import numpy as np  # noqa: E402

import audio_compose  # noqa: E402
import audio_corpus  # noqa: E402


class U:
    def __init__(self, **values):
        self.values = values

    def get(self, key, default=None):
        return self.values.get(key, default)


ROLE = {"unwanted": {"pitched": [None, 0.3], "periodicity_mean": [None, 0.4]}}


class UnwantedTest(unittest.TestCase):
    def test_inside_all_ranges_goes_last_and_stays(self):
        a, b, c, d = U(pitched=.1, periodicity_mean=.2), U(pitched=.9, periodicity_mean=.2), \
            U(pitched=.1, periodicity_mean=.9), U(pitched=None, periodicity_mean=.1)
        out = audio_compose._unwanted_last([a, b, c, d], ROLE)
        self.assertEqual(out, [b, c, d, a])   # only a is inside both; a missing value is not inside

    def test_count_says_what_it_counted(self):
        us = [U(pitched=.1, periodicity_mean=.2), U(pitched=.9, periodicity_mean=.2)]
        self.assertEqual(audio_compose.unwanted_count(us, ROLE),
                         "1 of 2 look unwanted by pitched under 0.3, periodicity_mean under 0.4")
        self.assertIsNone(audio_compose.unwanted_count(us, {}))


class SanityTest(unittest.TestCase):
    def test_hard_clip_is_flagged_and_clean_is_not(self):
        t = np.arange(48000) / 48000.0
        clean = (0.8 * np.sin(2 * np.pi * 220 * t) * np.exp(-3 * t)).astype(np.float32)
        loud = np.clip(3.0 * np.sin(2 * np.pi * 220 * t), -0.9, 0.9).astype(np.float32)
        self.assertEqual(audio_corpus.sanity_of(clean[:, None])["flags"], [])
        self.assertIn("clipped", audio_corpus.sanity_of(loud[:, None])["flags"])

    def test_quiet_sound_is_not_judged(self):
        x = np.full((4800, 1), 0.01, dtype=np.float32)
        self.assertEqual(audio_corpus.sanity_of(x)["flags"], [])

    def test_a_tone_is_not_squashed_but_squashed_noise_is(self):
        rng = np.random.default_rng(0)
        noise = np.tanh(6 * rng.standard_normal(48000)).astype(np.float32) * 0.8
        self.assertIn("squashed", audio_corpus.sanity_of(noise[:, None], pitched=0.0)["flags"])
        self.assertNotIn("squashed", audio_corpus.sanity_of(noise[:, None], pitched=0.9)["flags"])

    def test_the_damaged_go_last_and_stay(self):
        class S(U):
            def sanity(self):
                return {"flags": self.values.get("flags", [])}
        a, b = S(flags=["clipped"]), S()
        self.assertEqual(audio_compose._insane_last([a, b]), [b, a])
        self.assertEqual(audio_compose.sanity_count([a, b], {}), "1 of 2 damaged (clipped 1)")
        self.assertIsNone(audio_compose.sanity_count([a, b], {"sanity": False}))


if __name__ == "__main__":
    unittest.main()
