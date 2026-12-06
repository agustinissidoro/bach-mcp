"""Curves (audio_core) and the treatments that take them, old and new (audio_treat): filters, echoes,
modulation, steering, resonators, rooms. Run: python -m unittest discover -s py/tests"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bach_mcp", "audio_processing", "library"))

import numpy as np  # noqa: E402

import audio_compose  # noqa: E402
import audio_core as ac  # noqa: E402
import audio_treat as at  # noqa: E402

SR = 48000


def sine(hz, seconds=1.0, level=0.5):
    t = np.arange(int(SR * seconds)) / SR
    return (level * np.sin(2 * np.pi * hz * t))[:, None].astype(np.float32)


def noise(seconds=1.0, channels=2, seed=1):
    return np.random.default_rng(seed).uniform(-0.3, 0.3, (int(SR * seconds), channels)).astype(np.float32)


def impulse(seconds=1.0, at_ms=0.0):
    x = np.zeros((int(SR * seconds), 1), np.float32)
    x[ac.ms(SR, at_ms), 0] = 0.9
    return x


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2))) if np.size(x) else 0.0


def centroid(x):
    m = np.abs(np.fft.rfft(ac.mono(x)[:, 0]))
    return float((m * np.fft.rfftfreq(len(x), 1 / SR)).sum() / max(m.sum(), 1e-12))


def level_at(x, hz):
    """The magnitude of x's spectrum at hz (Hann window)."""
    m = ac.mono(x)[:, 0] * np.hanning(len(x))
    spectrum = np.abs(np.fft.rfft(m))
    return float(spectrum[int(round(hz * len(m) / SR))])


def rising_crossings(v, middle):
    return int(np.sum((v[:-1] < middle) & (v[1:] >= middle)))


class CurveTests(unittest.TestCase):
    def test_breakpoints(self):
        c = ac.curve([[0, 100], [1, 1000]])
        np.testing.assert_allclose(c.values(5, SR), [100, 325, 550, 775, 1000])
        np.testing.assert_allclose(c.values(3, SR, log=True), [100, 10 ** 2.5, 1000])     # frequencies: geometric
        np.testing.assert_allclose(c.values(6, SR, length=3), [100, 550, 1000, 1000, 1000, 1000])   # a tail holds
        in_ms = ac.curve([[0, 0], [500, 1]], ms=True)
        np.testing.assert_allclose(in_ms.values(4, 2), [0, 1, 1, 1])                       # 2 a second: 0, 500 ms ...
        np.testing.assert_allclose(ac.values([[0, 0], [1, 1]], 3, SR), [0, 0.5, 1])        # breakpoints given directly
        np.testing.assert_allclose(ac.values(np.array([0.0, 2.0]), 3, SR), [0, 1, 2])      # a 1-D array: stretched
        np.testing.assert_allclose(ac.values(2.5, 3, SR), [2.5, 2.5, 2.5])
        self.assertFalse(ac.is_curve(3.0))
        with self.assertRaises(ValueError):
            ac.curve([])

    def test_combined(self):
        c = ac.curve([[0, 100], [1, 1000]])
        np.testing.assert_allclose((c * 2 + 1).values(3, SR), [201, 1101, 2001])
        np.testing.assert_allclose((1000 - c).values(2, SR), [900, 0])
        np.testing.assert_allclose(c.invert().values(3, SR), [1000, 550, 100])
        np.testing.assert_allclose(ac.curve([[0, 0], [1, 1]]).scale(100, 400).values(3, SR, log=True), [100, 200, 400])

    def test_lfo(self):
        three = ac.lfo(3, 0, 1).values(2 * SR, SR)
        self.assertEqual(rising_crossings(three, 0.5), 6)
        self.assertAlmostEqual(three[0], 0.0)                                              # it starts at low
        faster = ac.lfo([[0, 1], [1, 20]], 0, 1).values(2 * SR, SR)
        self.assertGreater(rising_crossings(faster[SR:], 0.5), 3 * rising_crossings(faster[:SR], 0.5))
        steps = ac.lfo(4, 10, 20, "random", rng=np.random.default_rng(3)).values(SR, SR)
        self.assertEqual(len(np.unique(steps)), 4)
        self.assertTrue(np.all((steps >= 10) & (steps <= 20)))
        with self.assertRaises(ValueError):
            ac.lfo(1, shape="wobble")

    def test_drift_is_the_run_s(self):
        one = ac.drift(-1, 1, 200, rng=np.random.default_rng(1))
        np.testing.assert_array_equal(one.values(SR, SR), one.values(SR, SR))              # read twice: the same
        v = one.values(SR, SR)
        self.assertTrue(np.all((v >= -1) & (v <= 1)))
        self.assertFalse(np.array_equal(v, ac.drift(-1, 1, 200, rng=np.random.default_rng(2)).values(SR, SR)))
        np.testing.assert_allclose(one.values(100, 100), one.values(SR, SR)[::480], atol=1e-6)   # in time, whatever the rate

    def test_follow(self):
        burst = np.zeros((SR, 1), np.float32)
        burst[:SR // 10] = 0.8
        level = ac.follow(burst, SR, 5, 50).values(2 * SR, SR)
        self.assertAlmostEqual(float(level.max()), 1.0, places=3)
        self.assertGreater(level[SR // 20], 0.9)
        self.assertLess(level[SR // 2], 0.01)                                              # fallen after it
        self.assertEqual(float(level[-1]), 0.0)                                            # it has ended
        fitted = ac.follow(burst, SR, 5, 50, fit=True).values(200, SR, length=200)
        self.assertGreater(fitted[5], 0.9)                                                 # stretched over 200 values
        sound = audio_compose.Sound(burst, SR)
        np.testing.assert_allclose(ac.follow(sound).values(100, 100), ac.follow(burst, SR).values(100, 100))

    def test_partials(self):
        t = np.arange(SR) / SR
        tone = (np.sin(2 * np.pi * 220 * t) + 0.5 * np.sin(2 * np.pi * 550 * t) + 0.25 * np.sin(2 * np.pi * 1000 * t))[:, None]
        found = ac.partials(tone, SR, 4)
        np.testing.assert_allclose(found["hz"], [220, 550, 1000], atol=1.0)
        self.assertEqual(found["levels"][0], 1.0)
        self.assertEqual(ac.partials(np.zeros((10, 1)), SR), {"hz": [], "levels": []})


class FilterTests(unittest.TestCase):
    def test_lowpass_and_a_constant_curve(self):
        x = sine(5000) + sine(200)
        y = at.filter(x, SR, "lowpass", 500)
        self.assertLess(level_at(y, 5000), level_at(x, 5000) * 0.05)
        self.assertGreater(level_at(y, 200), level_at(x, 200) * 0.9)
        np.testing.assert_array_equal(at.filter(x, SR, "lowpass", [[0, 500], [1, 500]]), y)   # a held curve: the number
        steeper = at.filter(x, SR, "lowpass", 500, order=8)
        self.assertLess(level_at(steeper, 5000), level_at(y, 5000) * 0.1)

    def test_a_sweep_opens(self):
        y = at.filter(noise(2), SR, "lowpass", ac.curve([[0, 200], [1, 8000]]), q=4)
        self.assertGreater(centroid(y[-SR // 2:]), 3 * centroid(y[:SR // 2]))

    def test_resonance_rings_and_shelves_lift(self):
        rung = at.filter(impulse(1), SR, "bandpass", 1000, q=30)
        self.assertGreater(level_at(rung, 1000), 10 * level_at(rung, 3000))
        x = noise(1)
        self.assertGreater(rms(at.filter(x, SR, "highshelf", 3000, gain_db=12)), 1.5 * rms(x))
        self.assertLess(rms(at.filter(x, SR, "peak", 1000, 1, -12)), rms(x))
        with self.assertRaises(ValueError):
            at.filter(x, SR, "wah", 1000)

    def test_without_numba_the_same(self):
        f = np.clip(ac.values(ac.lfo(2, 300, 3000), 1000, SR / 16, log=True), 10, SR * 0.49)
        b, a = at._biquads("lowpass", f, np.full(1000, 4.0), np.zeros(1000), SR)
        x = noise(1)[:16000].astype(np.float64)
        compiled = at._through(x, b, a, 16)
        saved = list(at._BIQUAD)
        at._BIQUAD[:] = [None]
        try:
            np.testing.assert_allclose(at._through(x, b, a, 16), compiled, atol=1e-9)
        finally:
            at._BIQUAD[:] = saved


class EchoTests(unittest.TestCase):
    def test_echoes_fall_by_the_feedback_and_darken(self):
        y = at.delay(impulse(1), SR, 250, 0.5, 0.5)
        echoes = [float(np.abs(y[ac.ms(SR, ms) - 2:ac.ms(SR, ms) + 3]).max()) for ms in (250, 500, 750)]
        self.assertAlmostEqual(echoes[1] / echoes[0], 0.5, places=2)
        self.assertAlmostEqual(echoes[2] / echoes[1], 0.5, places=2)
        dark = at.delay(noise(0.05, 1), SR, 200, 0.7, 1.0, tone_hz=1500, tail_ms=1000)
        first, third = dark[ac.ms(SR, 200):ac.ms(SR, 250)], dark[ac.ms(SR, 600):ac.ms(SR, 650)]
        self.assertLess(centroid(third), centroid(first) * 0.8)
        self.assertEqual(len(at.delay(impulse(1), SR, 100, 0.0, 0.5)), SR + ac.ms(SR, 100))   # no feedback: one echo long

    def test_spread_crosses_and_a_loop_that_builds_stays_bounded(self):
        y = at.delay(impulse(1), SR, 300, 0.6, 1.0, spread=1.0)
        first, second = y[ac.ms(SR, 300):ac.ms(SR, 310)], y[ac.ms(SR, 600):ac.ms(SR, 610)]
        self.assertGreater(np.abs(first[:, 0]).max(), 10 * np.abs(first[:, 1]).max())
        self.assertGreater(np.abs(second[:, 1]).max(), 10 * np.abs(second[:, 0]).max())
        held = at.delay(noise(0.2, 1), SR, 50, 1.3, 0.5, tail_ms=3000)
        self.assertTrue(np.isfinite(held).all())
        self.assertLessEqual(float(np.abs(held).max()), 1.0)
        self.assertGreater(rms(held[-SR // 2:]), 0.01)                                       # it holds

    def test_a_moving_delay_is_a_chorus(self):
        y = at.delay(sine(440, 2), SR, ac.lfo(0.5, 6, 12), 0.0, 1.0)
        self.assertTrue(np.isfinite(y).all())
        np.testing.assert_array_equal(at.delay(sine(440), SR, [[0, 10], [1, 10]], 0.3, 0.4), at.delay(sine(440), SR, 10, 0.3, 0.4))


class ModulationTests(unittest.TestCase):
    def test_tremolo(self):
        y = at.tremolo(np.full((SR, 1), 0.5, np.float32), SR, 4, 0.8)
        self.assertAlmostEqual(float(y.max()), 0.5, places=3)
        self.assertAlmostEqual(float(y.min()), 0.1, places=3)

    def test_ring(self):
        y = at.ring(sine(1000), SR, 100.0)
        self.assertGreater(level_at(y, 900), 10 * level_at(y, 1000))
        self.assertGreater(level_at(y, 1100), 10 * level_at(y, 1000))
        self.assertAlmostEqual(rms(y), rms(sine(1000)), places=3)                           # the level is x's
        self.assertEqual(at.ring(sine(1000), SR, noise(0.3)).shape, (SR, 1))                # a sound: repeated

    def test_duck_and_transients(self):
        by = np.zeros((SR, 1), np.float32)
        by[SR // 2:SR // 2 + 4800] = 0.9
        y = at.duck(np.full((SR, 1), 0.5, np.float32), SR, by, 12)
        self.assertAlmostEqual(float(y[SR // 4, 0]), 0.5, places=3)
        self.assertLess(float(y[SR // 2 + 2400, 0]), 0.5 * 10 ** (-10 / 20))
        hit = (sine(300, 1, 0.5) * np.exp(-np.arange(SR) / SR * 3)[:, None]).astype(np.float32)
        shaped = at.transients(hit, SR, 9, -9)
        self.assertGreater(np.abs(shaped[:ac.ms(SR, 10)]).max() / np.abs(hit[:ac.ms(SR, 10)]).max(), 1.5)
        self.assertLess(rms(shaped[SR // 2:]) / rms(hit[SR // 2:]), 0.5)


class SpectralTests(unittest.TestCase):
    def test_spectral_gate(self):
        x = sine(1000, 1, 0.3) + noise(1, 1, 4) * 0.5
        peaks = at.spectral_gate(x, SR, 6, "peaks")
        between = at.spectral_gate(x, SR, 6, "noise")
        def band(y):   # the noise's level, away from the tone
            return rms(at.filter(at.filter(y, SR, "highpass", 3000, order=4), SR, "lowpass", 8000, order=4))
        self.assertAlmostEqual(level_at(peaks, 1000) / level_at(x, 1000), 1.0, delta=0.15)
        self.assertLess(band(peaks), band(x) * 0.25)
        self.assertLess(level_at(between, 1000), level_at(x, 1000) * 0.2)
        self.assertGreater(band(between), band(x) * 0.7)

    def test_resonate(self):
        y = at.resonate(impulse(0.2), SR, midicents=[6900], decay_ms=1000)
        self.assertEqual(len(y), ac.ms(SR, 200) + ac.ms(SR, 1000))
        self.assertGreater(level_at(y, 440), 20 * level_at(y, 600))
        start, later = rms(y[ac.ms(SR, 10):ac.ms(SR, 60)]), rms(y[ac.ms(SR, 510):ac.ms(SR, 560)])
        self.assertAlmostEqual(20 * np.log10(later / start), -30.0, delta=3.0)               # half the decay: 30 dB down
        t = np.arange(SR) / SR
        body = (np.sin(2 * np.pi * 330 * t) + 0.6 * np.sin(2 * np.pi * 870 * t))[:, None]
        rung = at.resonate(noise(1, 1, 5), SR, body, decay_ms=800)                             # tuned to a sound's partials
        self.assertGreater(level_at(rung, 330), 5 * level_at(rung, 600))
        moving = at.resonate(noise(0.5, 1), SR, [440.0], decay_ms=ac.curve([[0, 50], [1, 2000]]))
        self.assertTrue(np.isfinite(moving).all())
        with self.assertRaises(ValueError):
            at.resonate(noise(0.1), SR)


class RoomTests(unittest.TestCase):
    def test_a_room_of_its_own(self):
        a = at.room(impulse(0.5), SR, 1200, predelay_ms=30, wet=1.0, rng=np.random.default_rng(1))
        np.testing.assert_array_equal(a, at.room(impulse(0.5), SR, 1200, predelay_ms=30, wet=1.0, rng=np.random.default_rng(1)))
        other = at.room(impulse(0.5), SR, 1200, predelay_ms=30, wet=1.0, rng=np.random.default_rng(2))
        self.assertFalse(np.array_equal(a, other))                                          # another option, another room
        self.assertEqual(a.shape[1], 2)
        self.assertLess(float(np.abs(a[:ac.ms(SR, 29)]).max()), 1e-6)                         # nothing before the predelay
        self.assertGreater(float(np.abs(a[ac.ms(SR, 30):ac.ms(SR, 120)]).max()), 0.01)
        early, late = rms(a[ac.ms(SR, 100):ac.ms(SR, 200)]), rms(a[ac.ms(SR, 700):ac.ms(SR, 800)])
        self.assertAlmostEqual(20 * np.log10(late / early), -30.0, delta=8.0)                 # 60 dB in 1200 ms
        dark = at.room(noise(0.3, 1), SR, 1500, damping=1.0, wet=1.0, rng=np.random.default_rng(1))
        bright = at.room(noise(0.3, 1), SR, 1500, damping=0.0, wet=1.0, rng=np.random.default_rng(1))
        self.assertLess(centroid(dark[SR:]), centroid(bright[SR:]))

    def test_distance_and_wet_curves(self):
        x = noise(2)
        near = at.distance(x, SR, 0.0, rng=np.random.default_rng(1))[:2 * SR]
        far = at.distance(x, SR, 1.0, rng=np.random.default_rng(1))[:2 * SR]
        self.assertLess(rms(far), rms(near) * 0.4)
        self.assertLess(centroid(far), centroid(near) * 0.7)
        going = at.distance(x, SR, [[0, 0], [1, 1]], rng=np.random.default_rng(1))
        self.assertLess(rms(going[int(1.6 * SR):2 * SR]), rms(going[:int(0.4 * SR)]) * 0.5)
        arriving = at.room(x, SR, wet=[[0, 0], [1, 1]], rng=np.random.default_rng(1))
        np.testing.assert_allclose(arriving[:100], ac.channels(x, 2)[:100], atol=1e-3)       # dry at first
        rev = at.reverb(x * 0.3, SR, 0.5, ac.curve([[0, 0], [1, 1]]))
        np.testing.assert_allclose(rev[:100], x[:100] * 0.3, atol=1e-3)


class OldTreatmentsTakeCurves(unittest.TestCase):
    def test_pitch_tune_stretch(self):
        bent = at.pitch(sine(220, 2), SR, ac.curve([[0, 0], [1, 1200]]))
        self.assertEqual(len(bent), 2 * SR)
        self.assertGreater(rising_crossings(bent[-SR // 4:, 0], 0) / rising_crossings(bent[:SR // 4, 0], 0), 1.7)
        sung = at.tune(sine(220, 2), SR, 5700, [[0, 5700], [1, 6900]])
        self.assertGreater(rising_crossings(sung[-SR // 4:, 0], 0) / rising_crossings(sung[:SR // 4, 0], 0), 1.7)
        slowing = at.stretch(sine(220, 1), SR, ac.curve([[0, 1], [1, 3]]))
        self.assertAlmostEqual(len(slowing) / SR, np.sum(ac.values(ac.curve([[0, 1], [1, 3]]), SR, SR, log=True)) / SR, places=3)

    def test_cross_morph_imprint_match(self):
        a, b = noise(2), ac.channels(sine(300, 2), 2)
        for y in (at.cross(a, b, SR, [[0, 0], [1, 1]]), at.morph(a, b, SR, [[0, 0], [1, 1]])):
            self.assertGreater(centroid(y[:SR // 4]), 5 * centroid(y[-SR // 4:]))            # a at first, b at the end
        rung = at.imprint(a, SR, impulse(0.1), [[0, 0], [1, 1]])
        np.testing.assert_allclose(rung[:200], a[:200], atol=1e-4)
        matched = at.match_spectrum(a, b, SR, [[0, 0], [1, 1]])
        self.assertGreater(centroid(matched[:SR // 4]), centroid(matched[-SR // 4:]))

    def test_distort_crush_granulate(self):
        driven = at.distort(sine(220, 2), SR, [[0, 0], [1, 30]])
        self.assertGreater(centroid(driven[-SR // 4:]), 2 * centroid(driven[:SR // 4]))
        self.assertAlmostEqual(rms(driven[-SR // 4:]), rms(sine(220)), delta=0.05)           # the level kept
        crushed = at.crush(sine(220, 2), SR, [[0, 16], [1, 2]], [[0, 24000], [1, 1000]])
        self.assertLess(rms(crushed[:SR // 4] - sine(220, 2)[:SR // 4]), rms(crushed[-SR // 4:] - sine(220, 2)[-SR // 4:]))
        cloud = at.granulate(noise(1), SR, 2000, 40, [[0, 2], [1, 120]], 1.0, rng=np.random.default_rng(1))
        self.assertGreater(rms(cloud[-SR // 2:]), 3 * rms(cloud[:SR // 2]))
        np.testing.assert_array_equal(at.granulate(noise(1), SR, 500, 40, 30, rng=np.random.default_rng(2)),
                                      at.granulate(noise(1), SR, 500, 40, 30, rng=np.random.default_rng(2)))

    def test_pan_width_shape(self):
        moving = at.pan(sine(300, 2), [[0, -1], [1, 1]], SR)
        self.assertGreater(rms(moving[:SR // 50, 0]), 10 * rms(moving[:SR // 50, 1]))     # left at first
        self.assertAlmostEqual(rms(moving[SR - 500:SR + 500, 0]), rms(moving[SR - 500:SR + 500, 1]), delta=0.01)
        self.assertGreater(rms(moving[-SR // 50:, 1]), 10 * rms(moving[-SR // 50:, 0]))   # right at the end
        narrowing = at.width(noise(2), [[0, 1], [1, 0]], SR)
        np.testing.assert_allclose(narrowing[-10:, 0], narrowing[-10:, 1], atol=1e-4)     # mono at the end
        faded = at.shape(sine(300), ac.curve([[0, 1], [1, 0]]), SR)
        self.assertAlmostEqual(float(np.abs(faded[-100:]).max()), 0.0, places=2)


class SoundMethodTests(unittest.TestCase):
    def test_curves_through_a_sound_and_its_history(self):
        s = audio_compose.source(noise(1), SR).filter("lowpass", ac.curve([[0, 200], [1, 4000]]), q=3)
        s = s.delay(ac.lfo(0.5, 5, 10), 0.2, 0.4).resonate(midicents=[6000], decay_ms=300)
        ops = [h["op"] for h in s.history]
        self.assertEqual(ops[-3:], ["filter", "delay", "resonate"])
        self.assertEqual(s.history[-3]["args"]["hz"], {"curve": {"points": [[0.0, 200.0], [1.0, 4000.0]]}})
        self.assertEqual(s.history[-2]["args"]["ms"]["curve"]["shape"], "sine")
        self.assertEqual(s.partials(2)["hz"][:0], [])


class CheckTests(unittest.TestCase):
    def test_the_static_check_knows_them(self):
        from bach_mcp.tools.buffer_process_tools import static_check
        code = ("# x\nimport audio_plugins as ap\nimport audio_core as ac\nimport audio_engines as ae\ndef process(x, sr, p):\n"
                "    y = ap.eq(x, sr, [{'shape': 'High Cut', 'frequency': ac.curve([[0, 200], [1, 4000]]), 'q': 4}])\n"
                "    y = ap.echo(y, sr, 'clean', ms=ac.lfo(0.3, 5, 12), feedback=0.3, wet=0.4) * ac.drift(0.5, 1, 300).values(1, sr)[0]\n"
                "    return ap.space(ae.resonator(y, sr, 'bell', midicents=[6000]), sr, 'room', wet=ac.follow(x, sr).scale(0, 0.5))\n")
        self.assertTrue(static_check(code, set())["ok"], static_check(code, set()))


class RateTests(unittest.TestCase):
    def test_arguments_in_the_wrong_order_are_said(self):
        a = np.zeros((4800, 2), dtype=np.float32)
        with self.assertRaises(TypeError) as said:
            at.cross(a, 48000, a, 0.5)   # cross(a, b, sr, amount): a number in b's place, a sound in sr's
        self.assertIn("at.cross(a, b, sr, amount)", str(said.exception))
        self.assertEqual(ac.rate(np.float32(44100)), 44100.0)
        with self.assertRaises(TypeError):
            ac.rate(0)


if __name__ == "__main__":
    unittest.main()
