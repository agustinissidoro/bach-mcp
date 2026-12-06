"""No FFT under 4096 in what is heard (his rule, 2026-12-04), and the faster morph (same numbers)."""

import os
import sys
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bach_mcp", "audio_processing", "library"))

import audio_core as ac  # noqa: E402
import audio_morph as am  # noqa: E402
import audio_mosaic as amo  # noqa: E402
import audio_treat as at  # noqa: E402

SR = 48000.0


def tone(ms, hz=440.0):
    t = np.arange(int(SR * ms / 1000)) / SR
    return (0.3 * np.sin(2 * np.pi * hz * t))[:, None].astype(np.float32)


class FftRuleTests(unittest.TestCase):
    def test_sizes(self):
        self.assertGreaterEqual(ac.N_FFT, 4096)
        self.assertGreaterEqual(ac.STEADY_FFT, 8192)
        self.assertGreaterEqual(am.P_FFT, 4096)
        self.assertGreaterEqual(amo.F_FFT, 4096)

    def test_short_sounds_keep_the_fft(self):
        seen = []
        real = ac.stft

        def stft(x, sr, n_fft=ac.N_FFT, hop=ac.HOP):
            seen.append(n_fft)
            return real(x, sr, n_fft, hop)
        short = tone(15)
        with mock.patch.object(ac, "stft", side_effect=stft):
            for y in (at.dereverb(short, SR), at.spectral_gate(short, SR), at.recompose(short, tone(12, 300), SR, count=2),
                      *at.layers(short, SR, count=3)):
                self.assertEqual(len(y), len(short))
                self.assertTrue(np.all(np.isfinite(y)))
        self.assertTrue(seen)
        self.assertGreaterEqual(min(seen), 4096)
        self.assertGreaterEqual(at._hop_for(len(short), 8), 16)

    def test_istft_rebuilds(self):
        x = np.random.default_rng(0).standard_normal((48000, 2)).astype(np.float32)
        for n_fft, hop in ((ac.N_FFT, ac.HOP), (ac.STEADY_FFT, ac.STEADY_HOP), (1000, 300)):
            y = ac.istft(ac.stft(x, SR, n_fft, hop)[0], SR, len(x), n_fft, hop)
            self.assertLess(float(np.abs(y - x).max()), 1e-5)


class MorphSpeedTests(unittest.TestCase):
    def test_sliding_median_is_scipys(self):
        from scipy.ndimage import median_filter
        db = np.random.default_rng(1).standard_normal((300, 40)) * 20
        db[10:20] = 3.0                                         # ties
        np.testing.assert_array_equal(am._sliding_median(db, 31), median_filter(db, size=(31, 1), mode="nearest"))
        np.testing.assert_array_equal(am._median_bins(db, 31, threads=1), median_filter(db, size=(31, 1), mode="nearest"))

    def test_an_unchanged_sound_is_not_analysed_again(self):
        am._analyses.clear()
        rng = np.random.default_rng(2)
        a = tone(400, 330).astype(np.float64)
        b = (rng.standard_normal((len(a), 1)) * 0.05)
        first = am.morph(a, b, SR, 0.5, rng=np.random.default_rng(5))
        with mock.patch.object(am, "_partials", wraps=am._partials) as made:
            again = am.morph(a, b, SR, 0.5, rng=np.random.default_rng(5))
            self.assertEqual(made.call_count, 0)                # both remembered
            np.testing.assert_array_equal(first, again)
            am.morph(a * 0.5, b, SR, 0.5, rng=np.random.default_rng(5))
            self.assertEqual(made.call_count, 1)                # only the one that changed


if __name__ == "__main__":
    unittest.main()
