"""The fixes of the audio treatment library (2026-11-29): short sounds, tails, levels, sample rates."""

import os
import sys
import unittest
import warnings

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"), os.path.join(HERE, "..")]

import audio_core as ac  # noqa: E402
import audio_treat as at  # noqa: E402

SR = 48000


def rms(a):
    return float(np.sqrt(np.mean(np.asarray(a, dtype=np.float64) ** 2))) if np.size(a) else 0.0


def noise(ms, ch=1, sr=SR, seed=0):
    return (0.3 * np.random.default_rng(seed).standard_normal((ac.ms(sr, ms), ch))).astype(np.float32)


def tone(ms, hz=220.0, sr=SR):
    t = np.arange(ac.ms(sr, ms)) / sr
    return (0.5 * np.sin(2 * np.pi * hz * t))[:, None].astype(np.float32)


class TreatFixes(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore")

    def test_follow_is_exact_at_44100(self):
        for sr in (44100, 48000, 22050):
            n = int(31 * sr)
            drums = np.zeros((n, 1), np.float32)
            hit = int(30 * sr)
            drums[hit:hit + ac.ms(sr, 4)] = 0.9
            v = ac.follow(drums, sr, 1, 50).values(n, sr)
            lag_ms = (np.argmax(v[hit - sr // 4:hit + sr // 4]) - sr // 4) / sr * 1000
            self.assertLess(abs(lag_ms), 8, sr)

    def test_transients_on_time_at_44100(self):
        sr = 44100
        x = np.full((31 * sr, 1), 0.01, np.float32)
        hit = 30 * sr
        x[hit:hit + sr // 5] += 0.5 * np.exp(-np.arange(sr // 5) / (0.03 * sr))[:, None]
        y = at.transients(x, sr, 12, 0)
        self.assertGreater(abs(y[hit + 10, 0]) / abs(x[hit + 10, 0]), 1.5)

    def test_fit_beyond_the_range(self):
        for ms_in, ms_out in ((20, 3000), (3000, 30), (60, 600)):
            self.assertEqual(len(at.fit(tone(ms_in), SR, ms_out)), ac.ms(SR, ms_out))
        tiny = np.ones((5, 2), np.float32)
        self.assertEqual(at.fit(tiny, SR, 100).shape, (ac.ms(SR, 100), 2))

    def test_layers_always_count(self):
        for ms in (1, 5, 10, 20, 40, 60):
            for count in (2, 4, 8):
                x = noise(ms)
                parts = at.layers(x, SR, count)
                self.assertEqual(len(parts), count)
                np.testing.assert_allclose(sum(parts), x, atol=1e-3)
        a, b, c, d = at.layers(noise(10), SR, 4)
        self.assertGreater(sum(rms(p) > 0 for p in (a, b, c, d)), 1)   # really taken apart, not x and silence

    def test_granulate_ends_and_level(self):
        x = noise(500)
        for cloud in (at.granulate(x, SR, 2000, 100, 40, rng=np.random.default_rng(3)),
                      at.granulate(x, SR, 2000, ac.curve([[0, 80], [1, 120]]), 40, rng=np.random.default_rng(3))):
            self.assertEqual(len(cloud), ac.ms(SR, 2000))
            self.assertLess(rms(cloud[-20:]), 0.02)                         # the last grain ends, not cut
        dense = at.granulate(noise(1000), SR, 2000, 200, 400, rng=np.random.default_rng(3))
        self.assertLessEqual(float(np.abs(dense).max()), 1.0)
        self.assertLess(abs(ac.to_db(rms(dense)) - ac.to_db(0.3)), 6)       # about x's level
        end = np.zeros((SR, 1), np.float32)
        end[-2000:] = 1.0
        wild = at.granulate(end, SR, 1000, 20, 200, jitter=0.0, rng=np.random.default_rng(1))
        self.assertEqual(rms(at.granulate(end, SR, 1000, 20, 200, jitter=-3.0, rng=np.random.default_rng(1))), rms(wild))

    def test_loop_short_sound(self):
        x = np.full((ac.ms(SR, 60), 1), 0.5, np.float32)
        y = at.loop(x, SR, 1000)
        body = y[:-ac.ms(SR, 10)]
        self.assertAlmostEqual(float(body.min()), 0.5, places=3)
        self.assertLess(float(np.abs(np.diff(body[:, 0])).max()), 0.01)
        self.assertLess(abs(y[-1, 0]), 0.01)
        self.assertLess(abs(at.loop(np.full((SR, 1), 0.5, np.float32), SR, 500)[-1, 0]), 0.01)

    def test_cross(self):
        rng = np.random.default_rng(0)
        a = np.concatenate([0.5 * np.sin(2 * np.pi * 220 * np.arange(SR // 2) / SR),
                            1e-6 * rng.standard_normal(SR // 2)])[:, None].astype(np.float32)
        b = (0.3 * rng.standard_normal((SR, 1))).astype(np.float32)
        y = at.cross(a, b, SR)
        self.assertLess(rms(y[-SR // 4:]), rms(y[:SR // 4]) * 0.01)        # a's quiet tail stays quiet
        mono = (0.3 * rng.standard_normal((SR, 1))).astype(np.float32)
        right = np.zeros((SR, 2), np.float32)
        right[:, 1] = 0.3 * rng.standard_normal(SR)
        for mode in ("envelope", "partials"):
            self.assertGreater(rms(at.cross(mono, right, SR, mode=mode)), 0.05)
        self.assertGreater(rms(at.morph(mono, right, SR, 1.0)), 0.05)
        half = np.concatenate([0.3 * rng.standard_normal((SR // 2, 1)), np.zeros((SR // 2, 1))]).astype(np.float32)
        y = at.cross(mono, half, SR, mode="partials")
        self.assertGreater(rms(y[-SR // 4:]), rms(mono) * 0.6)                # b silent: a there (the whole only peak-trimmed)
        loud = at.cross(np.ones((SR, 1), np.float32) * 0.9, b * 3, SR)
        self.assertLessEqual(float(np.abs(loud).max()), 0.9991)

    def test_freeze_fades(self):
        y = at.freeze(noise(500), SR, 200, 1000, rng=np.random.default_rng(0))
        self.assertEqual(len(y), SR)
        self.assertLess(abs(y[0]).max(), 1e-3)
        self.assertLess(abs(y[-1]).max(), 1e-3)

    def test_tails_fade(self):
        y = at.delay(noise(300), SR, 350, feedback=1.0, mix=0.5)
        self.assertLess(rms(y[-ac.ms(SR, 5):]), 0.01)
        y = at.delay(noise(300), SR, 350, feedback=0.6, mix=0.5, tail_ms=500)
        self.assertLess(abs(y[-1]).max(), 1e-3)
        y = at.resonate(noise(300), SR, midicents=[6000], decay_ms=4000, tail_ms=200)
        self.assertLess(abs(y[-1]).max(), 1e-3)
        click = np.zeros((SR // 10, 2), np.float32)
        click[:100] = 0.5
        y = at.reverb(click, SR, size=1.0, wet=1.0)
        self.assertLess(abs(y[-1]).max(), 1e-4)

    def test_short_inputs(self):
        for n in (16, 20, 30, 200, 1000, 3000):
            x = noise(1)[:0] if n == 0 else (0.3 * np.random.default_rng(n).standard_normal((n, 1))).astype(np.float32)
            self.assertEqual(len(at.band(x, SR, 200, 2000, order=8)), n)
            for y in (at.recompose(x, noise(200), SR, 4), at.spectral_gate(x, SR), at.dereverb(x, SR)):
                self.assertEqual(y.shape, x.shape)
                self.assertTrue(np.all(np.isfinite(y)))
            self.assertFalse(np.array_equal(at.spectral_gate(x, SR), x))      # treated, not handed back
        self.assertFalse(np.array_equal(at.recompose(noise(20), noise(30, seed=1), SR, 4), noise(20)))
        for ms in (0, 10, 50, 200):
            self.assertGreater(len(at.body(noise(ms) if ms else np.zeros((0, 1), np.float32), SR, 80)), 0)

    def test_moving_filter_block_is_the_same(self):
        x = noise(300, 2)
        sweep = ac.lfo(2, 200, 4000)
        with_numba = at.filter(x, SR, "bandpass", sweep, q=6)
        saved = list(at._BIQUAD)
        try:
            at._BIQUAD[:] = [None]
            without = at.filter(x, SR, "bandpass", sweep, q=6)
        finally:
            at._BIQUAD[:] = saved
        np.testing.assert_allclose(with_numba, without, atol=1e-5)

    def test_imprint_silent_body(self):
        x = noise(500)
        np.testing.assert_array_equal(at.imprint(x, SR, np.zeros((SR, 1), np.float32)), x)


if __name__ == "__main__":
    unittest.main()
