"""The treatments as a sound designer hears them (2026-12-03): morph full in the middle, dissolve,
grains only from where the sound is (and in an order, under a window, on a chord), attacks kept,
width made from one channel, recorded rooms, convolve wet and predelay."""

import os
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"), os.path.join(HERE, "..")]

import audio_core as ac  # noqa: E402
import audio_treat as at  # noqa: E402

SR = 48000


def rms(a):
    return float(np.sqrt(np.mean(np.asarray(a, dtype=np.float64) ** 2))) if np.size(a) else 0.0


def db(a):
    return 20.0 * np.log10(max(rms(a), 1e-12))


def noise(ms, amp=0.1, ch=1, seed=0):
    return (amp * np.random.default_rng(seed).standard_normal((ac.ms(SR, ms), ch))).astype(np.float32)


def tone(ms, hz=220.0, amp=0.3):
    t = np.arange(ac.ms(SR, ms)) / SR
    return (amp * np.sin(2 * np.pi * hz * t))[:, None].astype(np.float32)


def share(y, lo, hi):
    """The share of y's power between lo and hi Hz."""
    power = np.abs(np.fft.rfft(np.asarray(y, dtype=np.float64)[:, 0])) ** 2
    f = np.fft.rfftfreq(len(y), 1.0 / SR)
    return float(power[(f >= lo) & (f < hi)].sum() / max(power.sum(), 1e-30))


def centroid(y):
    mag = np.abs(np.fft.rfft(np.asarray(y, dtype=np.float64)[:, 0]))
    f = np.fft.rfftfreq(len(y), 1.0 / SR)
    return float((mag * f).sum() / max(mag.sum(), 1e-30))


def frame_db(y, ms=20):
    n = ac.ms(SR, ms)
    m = len(y) // n
    power = (np.asarray(y[:m * n], dtype=np.float64) ** 2).mean(axis=1).reshape(m, n).mean(axis=1)
    return 10.0 * np.log10(power + 1e-24)


def hits(times_ms, length_ms=1000, amp=0.15):
    """Short struck noises (8 ms, falling fast) at times_ms."""
    x = np.zeros((ac.ms(SR, length_ms), 1), dtype=np.float32)
    hit = noise(8, amp, seed=3) * np.exp(-np.arange(ac.ms(SR, 8)) / (SR * 0.002))[:, None]
    for t in times_ms:
        i = ac.ms(SR, t)
        x[i:i + len(hit)] += hit
    return x


class Morph(unittest.TestCase):
    def test_the_middle_is_full(self):
        a, b = tone(2000, 220, 0.3), noise(2000, 0.15)
        ends = (db(a) + db(b)) / 2.0
        middle = at.morph(a, b, SR, 0.5)
        self.assertAlmostEqual(db(middle[SR // 4:-SR // 4]), ends, delta=3.0)
        hollow = at.morph(a, b, SR, 0.5, mode="magnitudes")                     # the old one: hollow
        self.assertLess(db(hollow[SR // 4:-SR // 4]), ends - 6.0)

    def test_a_curve_moves_without_a_hole(self):
        a, b = tone(2000, 220, 0.3), noise(2000, 0.15)
        y = at.morph(a, b, SR, [[0, 0], [1, 1]])
        levels = frame_db(y[SR // 10:-SR // 10], 50)
        self.assertLess(float(np.abs(np.diff(levels)).max()), 3.5)
        self.assertGreater(float(levels.min()), min(db(a), db(b)) - 3.0)
        old = frame_db(at.morph(a, b, SR, [[0, 0], [1, 1]], mode="magnitudes")[SR // 10:-SR // 10], 50)
        self.assertLess(float(old.min()), min(db(a), db(b)) - 8.0)                # the old hole at 0.5
        self.assertGreater(share(y[:SR // 4], 200, 240), 0.8)                     # a at first
        self.assertLess(share(y[-SR // 8:], 200, 240), 0.15)                      # b at the end

    def test_ends_and_silence(self):
        a, b = tone(1000, 220, 0.3), noise(1000, 0.15)
        steps = [share(at.morph(a, b, SR, k), 200, 240) for k in (0.0, 0.25, 0.5, 0.75, 1.0)]
        self.assertGreater(steps[0], 0.9)
        self.assertLess(steps[-1], 0.05)
        self.assertTrue(all(p > q for p, q in zip(steps, steps[1:])), steps)    # a giving way, step by step
        self.assertTrue(0.3 < steps[2] < 0.8, steps)
        silent = at.morph(np.zeros_like(a), b, SR, 0.5)                         # one of them silent: the other's
        self.assertAlmostEqual(db(silent[SR // 4:-SR // 4]), db(b) - 3.0, delta=2.0)
        self.assertEqual(at.morph(a, b, SR).dtype, np.float32)
        with self.assertRaises(ValueError):
            at.morph(a, b, SR, 0.5, mode="spectra")


class Dissolve(unittest.TestCase):
    def test_partials_into_noise_at_the_same_level(self):
        s = tone(1000, 440, 0.3)
        d = at.dissolve(s, SR, 1.0, np.random.default_rng(1))
        self.assertLess(1.0 - share(s, 430, 450), 1e-6)
        self.assertGreater(1.0 - share(d, 430, 450), 0.5)                          # spread around 440
        self.assertGreater(share(d, 300, 650), 0.9)                                # ... in its own colour
        self.assertAlmostEqual(db(d[SR // 4:-SR // 4]), db(s[SR // 4:-SR // 4]), delta=1.0)
        np.testing.assert_array_equal(at.dissolve(s, SR, 0.0), s)

    def test_chances_and_curves(self):
        s = tone(1000, 440, 0.3)
        np.testing.assert_array_equal(at.dissolve(s, SR, 0.6, np.random.default_rng(2)),
                                      at.dissolve(s, SR, 0.6, np.random.default_rng(2)))
        y = at.dissolve(s, SR, [[0, 0], [1, 1]], np.random.default_rng(2))
        self.assertGreater(share(y[:SR // 5], 430, 450), share(y[-SR // 5:], 430, 450) + 0.3)
        silent = np.zeros((SR // 2, 1), np.float32)
        self.assertEqual(float(np.abs(at.dissolve(silent, SR, 1.0)).max()), 0.0)


class Grains(unittest.TestCase):
    def test_floor_reads_only_where_it_sounds(self):
        x = np.concatenate([tone(1000, 300, 0.3), tone(1000, 3000, 0.3 * 10 ** (-50 / 20))])
        anywhere = at.granulate(x, SR, 3000, 60, 30, 1.0, rng=np.random.default_rng(1), floor_db=None)
        sounding = at.granulate(x, SR, 3000, 60, 30, 1.0, rng=np.random.default_rng(1))     # -40 by default
        quiet = lambda y: 10 * np.log10(share(y, 2900, 3100) / share(y, 250, 350))
        self.assertGreater(quiet(anywhere), -60.0)
        self.assertLess(quiet(sounding), quiet(anywhere) - 12.0)

    def test_by_brightness_reads_dark_to_bright(self):
        x = np.concatenate([tone(500, 3000), tone(500, 300), tone(500, 1000)])
        y = at.granulate(x, SR, 3000, 40, 40, 0.0, rng=np.random.default_rng(1), by="brightness")
        thirds = [centroid(y[i * SR:(i + 1) * SR]) for i in range(3)]
        self.assertLess(thirds[0], thirds[1])
        self.assertLess(thirds[1], thirds[2])
        in_time = at.granulate(x, SR, 3000, 40, 40, 0.0, rng=np.random.default_rng(1), floor_db=None)
        self.assertGreater(centroid(in_time[:SR]), centroid(in_time[SR:2 * SR]))            # as x goes
        self.assertEqual(at.granulate(x, SR, 1000, by="level", rng=np.random.default_rng(1)).shape, (SR, 1))

    def test_pitches_make_a_chord(self):
        y = at.granulate(tone(1000, 440), SR, 3000, 60, 30, 1.0, rng=np.random.default_rng(1), pitches=[0, 1200])
        self.assertGreater(share(y, 420, 460), 0.2)
        self.assertGreater(share(y, 860, 900), 0.2)
        self.assertLess(share(y, 520, 800), 1e-4)                                            # nothing between

    def test_windows_and_options(self):
        x = noise(1000)
        for window in at.GRAIN_WINDOWS:
            y = at.granulate(x, SR, 1500, 60, 40, 1.0, rng=np.random.default_rng(1), window=window)
            self.assertEqual(y.shape, (ac.ms(SR, 1500), 1))
            self.assertGreater(rms(y), 0.01)
        self.assertEqual(at._window_power("hann"), 0.375)
        perc = at._grain_window("perc", 2880, SR)
        self.assertLess(int(np.argmax(perc)), ac.ms(SR, 3))                                  # struck: loud at once
        with self.assertRaises(ValueError):
            at.granulate(x, SR, 500, window="gauss")
        with self.assertRaises(ValueError):
            at.granulate(x, SR, 500, by="pitch")

    def test_curves_take_the_new_options(self):
        x = np.concatenate([tone(500, 300), np.zeros((SR // 2, 1), np.float32)])
        y = at.granulate(x, SR, 2000, 40, [[0, 5], [1, 60]], 1.0, rng=np.random.default_rng(3), pitches=[0, 700])
        self.assertEqual(y.shape, (2 * SR, 1))
        np.testing.assert_array_equal(y, at.granulate(x, SR, 2000, 40, [[0, 5], [1, 60]], 1.0,
                                                      rng=np.random.default_rng(3), pitches=[0, 700]))
        self.assertGreater(share(y, 240, 360) + share(y, 390, 510), 0.95)                   # 300 and 449 Hz only
        self.assertGreater(share(y, 390, 510), 0.2)
        struck = at.granulate(x, SR, 2000, 40, [[0, 5], [1, 60]], 1.0, rng=np.random.default_rng(3), window="perc")
        self.assertGreater(rms(struck), 0.01)

    def test_silence_and_short(self):
        self.assertEqual(float(np.abs(at.granulate(np.zeros((SR, 1), np.float32), SR, 500,
                                                   rng=np.random.default_rng(1))).max()), 0.0)
        self.assertEqual(at.granulate(noise(0.2), SR, 500, rng=np.random.default_rng(1)).shape, (ac.ms(SR, 500), 1))


class AttacksKept(unittest.TestCase):
    def test_onsets(self):
        np.testing.assert_allclose(at.onsets_ms(hits([100, 350, 600, 850]), SR), [100, 350, 600, 850], atol=2)
        self.assertEqual(len(at.onsets_ms(np.zeros((SR, 1), np.float32), SR)), 0)
        self.assertEqual(len(at.onsets_ms(np.zeros((10, 1), np.float32), SR)), 0)

    def test_blurred_hits_get_their_strikes_back(self):
        x = hits([100, 350, 600, 850])
        y = at.blur(x, SR, 200)
        kept = at.keep_attacks(x, y, SR)
        for t in (100, 350, 600, 850):
            i = ac.ms(SR, t)
            strike = slice(i - ac.ms(SR, 10), i + ac.ms(SR, 20))
            self.assertGreater(float(np.abs(y[strike] - x[strike]).max()), 0.1)            # the blur smeared it
            np.testing.assert_allclose(kept[strike], x[strike], atol=1e-6)                 # back as it was
            after = slice(i + ac.ms(SR, 60), i + ac.ms(SR, 200))
            np.testing.assert_allclose(kept[after], y[after], atol=1e-6)                   # then the treatment
        np.testing.assert_array_equal(at.attacks(x, SR, lambda z: at.blur(z, SR, 200)), kept)

    def test_longer_and_wider_treatments(self):
        x = hits([100, 500])
        y = ac.pad(ac.channels(at.blur(x, SR, 100), 2), SR, 300)
        kept = at.keep_attacks(x, y, SR)
        self.assertEqual(kept.shape, y.shape)
        np.testing.assert_allclose(kept[-ac.ms(SR, 250):], y[-ac.ms(SR, 250):], atol=1e-7)


class Widen(unittest.TestCase):
    def test_dual_mono_widened_mono_sum_kept(self):
        m = ac.channels(noise(1000, 0.1, seed=5), 2)
        self.assertGreater(np.corrcoef(*at.width(m, 2.0).T)[0, 1], 0.999)                  # width() cannot
        w = at.widen(m, SR, 1.0)
        self.assertLess(np.corrcoef(*w.T)[0, 1], 0.3)
        self.assertLess(np.corrcoef(*at.widen(m, SR, 0.5).T)[0, 1], 0.9)
        mono = w.mean(axis=1)                                                                # summed: as it was, quieter
        gain = float(np.dot(mono, m[:, 0]) / np.dot(m[:, 0], m[:, 0]))
        np.testing.assert_allclose(mono, gain * m[:, 0], atol=1e-6)
        self.assertGreater(gain, 0.6)
        self.assertAlmostEqual(db(w), db(m), delta=0.5)                                      # as loud as it was

    def test_mono_lows_and_curves(self):
        x = noise(1000, 0.1, seed=5)
        w0 = at.widen(x, SR, 0.0)
        self.assertEqual(w0.shape, (SR, 2))
        np.testing.assert_array_equal(w0[:, 0], w0[:, 1])
        w = at.widen(x, SR, 1.0, low_hz=200)
        lows = [np.fft.irfft(np.where(np.fft.rfftfreq(SR, 1 / SR) < 100, np.fft.rfft(w[:, c]), 0), SR) for c in (0, 1)]
        self.assertGreater(np.corrcoef(*lows)[0, 1], 0.95)                                  # the lows stay in the middle
        opening = at.widen(ac.channels(x, 2), SR, [[0, 0], [1, 1]])
        self.assertGreater(np.corrcoef(*opening[:SR // 10].T)[0, 1], 0.95)
        self.assertLess(np.corrcoef(*opening[-SR // 10:].T)[0, 1], 0.3)

    def test_nothing_before_a_hit(self):
        x = np.zeros((SR // 4, 1), np.float32)
        x[SR // 8:SR // 8 + 48] = 0.3
        self.assertLess(float(np.abs(at.widen(x, SR, 1.0)[:SR // 8]).max()), 1e-9)


class RecordedRoom(unittest.TestCase):
    def setUp(self):
        self.ir = (noise(1000, 0.3, seed=7) * np.exp(-np.arange(SR) / (SR * 0.15))[:, None]).astype(np.float32)
        self.ir[ac.ms(SR, 5)] = 2.0                                                          # its direct sound
        self.click = np.zeros((SR // 2, 1), np.float32)
        self.click[0] = 0.5

    def test_length_predelay_stereo(self):
        r = at.room(self.click, SR, predelay_ms=20, wet=1.0, ir=self.ir)
        cut = SR - ac.ms(SR, 5) + ac.ms(SR, 0.5)                                            # from its direct sound
        self.assertEqual(r.shape, (len(self.click) + ac.ms(SR, 20) + cut, 2))
        first = int(np.flatnonzero(np.abs(r).max(axis=1) > 1e-7)[0])
        self.assertAlmostEqual(first * 1000.0 / SR, 20.0, delta=0.5)
        self.assertLess(np.corrcoef(*r.T)[0, 1], 0.8)                                       # one channel opened out
        stereo = ac.channels(self.ir, 2).copy()
        stereo[:, 1] = np.roll(stereo[:, 1], 10)
        self.assertEqual(at.room(self.click, SR, ir=stereo, wet=1.0).shape[1], 2)

    def test_dry_decay_and_level(self):
        r0 = at.room(self.click, SR, ir=self.ir, wet=0.0)
        np.testing.assert_array_equal(r0[:len(self.click)], ac.channels(self.click, 2))
        self.assertEqual(float(np.abs(r0[len(self.click):]).max()), 0.0)
        own = ac.reverberation_ms(self.ir[ac.ms(SR, 5):], SR)
        short = at.room(self.click, SR, 300, ir=self.ir, wet=1.0)
        self.assertLess(len(short), len(at.room(self.click, SR, ir=self.ir, wet=1.0)))
        self.assertLess(ac.reverberation_ms(short[ac.ms(SR, 12):], SR), own * 0.5)
        x = noise(1000, 0.1, seed=2)
        self.assertAlmostEqual(db(at.room(x, SR, ir=self.ir, wet=1.0)),
                               db(at.room(x, SR, wet=1.0, rng=np.random.default_rng(1))), delta=4.0)
        with self.assertRaises(ValueError):
            at.room(self.click, SR, ir=np.zeros((100, 1), np.float32))


class Convolve(unittest.TestCase):
    def test_wet_and_predelay(self):
        click = np.zeros((SR // 2, 1), np.float32)
        click[0] = 0.5
        y = at.convolve(click, click, predelay_ms=10, sr=SR)
        self.assertEqual(int(np.argmax(np.abs(y[:, 0]))), ac.ms(SR, 10))
        self.assertEqual(len(y), 2 * len(click) - 1 + ac.ms(SR, 10))
        x, ir = noise(1000, seed=2), noise(300, seed=4)
        dry = at.convolve(x, ir, wet=0.0)
        np.testing.assert_array_equal(dry[:len(x)], x)
        self.assertEqual(float(np.abs(dry[len(x):]).max()), 0.0)
        np.testing.assert_allclose(at.convolve(x, ir, wet=[[0, 0], [1, 1]], sr=SR)[:100], x[:100], atol=1e-3)
        np.testing.assert_array_equal(at.convolve(x, ir), at.convolve(x, ir, wet=1.0))


class OnASound(unittest.TestCase):
    def test_the_new_treatments_are_sound_methods(self):
        for name in ("dissolve", "widen", "keep_attacks", "attacks"):
            self.assertIn(name, at.__all__)


if __name__ == "__main__":
    unittest.main()
