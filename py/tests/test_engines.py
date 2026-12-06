"""audio_grain / audio_morph prototypes: the properties they exist for."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bach_mcp", "audio_processing", "library"))
import audio_core as ac  # noqa: E402
import audio_grain as ag  # noqa: E402
import audio_morph as am  # noqa: E402
import audio_mosaic as amo  # noqa: E402
import audio_engines as ae  # noqa: E402

SR = 48000


def sine(hz, s=2.0):
    t = np.arange(int(SR * s)) / SR
    return (0.3 * np.sin(2 * np.pi * hz * t))[:, None]


def peaks(y, at=0.5):
    n = 16384
    i = int(len(y) * at) - n // 2
    m = np.abs(np.fft.rfft(y[i:i + n, 0] * np.hanning(n)))
    f = np.fft.rfftfreq(n, 1 / SR)
    top = m.max()
    return [round(f[k]) for k in range(1, len(m) - 1) if m[k] > m[k - 1] and m[k] >= m[k + 1] and m[k] > top * 0.1]


class TransportTest(unittest.TestCase):
    def test_moves_instead_of_fading(self):
        y = am.transport(sine(440), sine(660), SR, 0.25)
        self.assertEqual(len(peaks(y)), 1)
        self.assertAlmostEqual(peaks(y)[0], 495, delta=4)

    def test_ends_are_the_sources(self):
        a = sine(440)
        y = am.transport(a, sine(660), SR, 0.0)
        self.assertLess(float(np.sqrt(np.mean((y - a) ** 2))), 1e-3)

    def test_curve(self):
        y = am.transport(sine(440, 3), sine(880, 3), SR, ac.curve([[0, 0], [1, 1]]))
        self.assertLess(peaks(y, 0.1)[0], peaks(y, 0.9)[0])


class MorphTest(unittest.TestCase):
    """morph: no frequency moves (no pitch shift); the ends are the sources."""
    def test_model_does_not_glide(self):
        """Halfway, the energy is at 440 and 660 (dissolving), none at a frequency in between."""
        y = am.morph(sine(440), sine(660), SR, 0.5, dissolve=0.0)
        m = np.abs(np.fft.rfft(y[SR // 2:SR // 2 + 16384, 0] * np.hanning(16384))) ** 2
        f = np.fft.rfftfreq(16384, 1 / SR)
        at = lambda lo, hi: float(m[(f > lo) & (f < hi)].sum())
        self.assertGreater(at(430, 450), 20 * at(480, 620))
        self.assertGreater(at(650, 670), 20 * at(480, 620))

    def test_model_ends(self):
        a = sine(440)
        y = am.morph(a, sine(660), SR, 0.0)
        self.assertEqual(len(peaks(y)), 1)
        self.assertAlmostEqual(peaks(y)[0], 440, delta=2)
        self.assertAlmostEqual(float(np.sqrt(np.mean(y[SR // 4:-SR // 4] ** 2))), 0.212, delta=0.02)
        self.assertAlmostEqual(peaks(am.morph(a, sine(660), SR, 1.0))[0], 660, delta=2)

    def test_model_dissolves_into_noise(self):
        noise = 0.2 * np.random.default_rng(0).standard_normal((SR * 2, 1))
        def flat(y):
            m = np.abs(np.fft.rfft(y[SR // 2:SR // 2 + 16384, 0])) + 1e-9
            return float(np.exp(np.mean(np.log(m))) / np.mean(m))
        self.assertGreater(flat(am.morph(sine(440), noise, SR, 0.6)), flat(am.morph(sine(440), noise, SR, 0.6, dissolve=0.0)) - 0.02)
        self.assertGreater(flat(am.morph(sine(440), noise, SR, 0.6)), flat(sine(440)) + 0.1)

    def test_frames_ends_and_curve(self):
        y = am.morph(sine(440, 3), sine(880, 3), SR, ac.curve([[0, 0], [0.3, 0], [0.7, 1], [1, 1]]), method="frames")
        self.assertEqual([round(f / 10) for f in peaks(y, 0.15)], [44])
        self.assertEqual([round(f / 10) for f in peaks(y, 0.85)], [88])

    def test_engine_is_the_new_morph(self):
        self.assertIs(ae.morph, am.morph)

    def test_a_seed_number_as_rng(self):
        """rng=7 (or p["seed"]) is a seed, not a crash ('int' object has no attribute 'uniform', 2026-12-05)."""
        a, b = sine(440, 1), sine(880, 1)
        seeded = am.morph(a, b, SR, 0.5, method="frames", rng=7)
        again = am.morph(a, b, SR, 0.5, method="frames", rng=np.random.default_rng(7))
        self.assertTrue(np.allclose(seeded, again))
        self.assertIsInstance(ac.chances(3.0), np.random.Generator)
        self.assertIs(ac.chances(True), True)   # not a number here: given back as it is

    def test_frames_long_sound_in_seconds(self):
        """A frames morph of 20 s took 73 s (np.einsum on complex frames, 2026-12-05); now a few seconds."""
        import time
        n = SR * 20
        rng = np.random.default_rng(1)
        a = np.stack([np.sin(2 * np.pi * 220 * np.arange(n) / SR) + 0.05 * rng.standard_normal(n)] * 2, axis=1)
        b = 0.2 * rng.standard_normal((n, 2))
        began = time.perf_counter()
        am.morph(a, b, SR, 0.5, method="frames", rng=1)
        self.assertLess(time.perf_counter() - began, 30.0)


class ThinTest(unittest.TestCase):
    def test_runs_stay_consecutive(self):
        keep = amo._thin(10000, 3000, 42)
        self.assertLessEqual(len(keep), 3000)
        self.assertGreater((np.diff(keep) == 1).mean(), 0.95)


class GrainsTest(unittest.TestCase):
    def test_stretch_keeps_a_tone_whole(self):
        y = ag.stretch(sine(440), SR, 3000, scan=0.5)
        self.assertEqual(len(peaks(y)), 1)
        self.assertGreater(float(np.sqrt(np.mean(y ** 2))), 0.18)

    def test_cloud_level_near_source(self):
        y = ag.grains(sine(440), SR, 3000)
        self.assertAlmostEqual(float(np.sqrt(np.mean(y ** 2))), 0.212, delta=0.07)

    def test_cloud_is_a_cloud(self):
        """Several heads, grains overlapping: no gaps in a default cloud (noise: no interference), whatever
        its chances (heads drawing their own chance onsets once left a hole in about one cloud in five)."""
        noise = 0.2 * np.random.default_rng(0).standard_normal((SR * 2, 1))
        h = ac.ms(SR, 20)
        for seed in range(12):
            y = ag.grains(noise, SR, 3000, rng=np.random.default_rng(seed))
            lv = np.sqrt((y[:len(y) // h * h, 0].reshape(-1, h) ** 2).mean(axis=1))
            self.assertGreater(float(lv[5:-5].min()), 0.25 * float(np.median(lv)), f"seed {seed}")

    def test_sparse_grains_still_come_by_chance(self):
        """Overlap under OVERLAP_PER_SHAPE: chance onsets (drops clump and leave holes), not a grid."""
        noise = 0.2 * np.random.default_rng(0).standard_normal((SR * 2, 1))
        y = ag.grains(noise, SR, 6000, overlap=0.5, heads=2, window_kind="expodec", grain_ms=30,
                      size_jitter=0, rng=np.random.default_rng(3))
        on = np.flatnonzero(np.diff((np.abs(ac.mono(y)[:, 0]) > 1e-4).astype(int)) == 1)
        gaps = np.diff(on) / SR
        self.assertGreater(len(gaps), 20)
        self.assertGreater(float(np.std(gaps) / np.mean(gaps)), 0.6)   # a grid would be near 0

    def test_windows_start_and_end_at_zero(self):
        for kind in ag.WINDOWS:
            w = ag.window(1000, kind)
            self.assertLess(w[0], 0.02)
            self.assertLess(w[-1], 0.02)
            self.assertAlmostEqual(float(w.max()), 1.0, delta=0.05)


class MosaicTest(unittest.TestCase):
    """A source with four pitches, a target with them in another order: the mosaic follows the target."""

    def setUp(self):
        def tone(hz, s):
            t = np.arange(int(SR * s)) / SR
            return 0.2 * np.sin(2 * np.pi * hz * t) * np.hanning(int(SR * s)) ** 0.2
        self.src = np.concatenate([tone(h, 1.0) for h in (220, 330, 440, 550)])[:, None]
        self.order = (550, 220, 440, 330, 550, 220)
        self.tgt = np.concatenate([tone(h, 0.5) for h in self.order])[:, None]

    def f0s(self, y):
        out = []
        for k in range(len(self.order)):
            seg = y[int((k + 0.25) * SR * 0.5):int((k + 0.75) * SR * 0.5), 0]
            m = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 16384))
            out.append(np.argmax(m) * SR / 16384)
        return out

    def test_frames(self):
        got = self.f0s(amo.mosaic(self.tgt, self.src, SR, "frames"))
        for g, want in zip(got, self.order):
            self.assertAlmostEqual(g, want, delta=12)

    def test_units(self):
        got = self.f0s(amo.mosaic(self.tgt, self.src, SR, "units"))
        for g, want in zip(got, self.order):
            self.assertAlmostEqual(g, want, delta=12)

    def test_prefer_picks_the_source(self):
        other = np.concatenate([np.zeros(SR // 10), 0.2 * np.random.default_rng(0).standard_normal(SR * 4)])[:, None]
        y = amo.mosaic(self.tgt, [self.src, other], SR, "units", prefer=[1.0, 0.001])
        for g, want in zip(self.f0s(y), self.order):
            self.assertAlmostEqual(g, want, delta=12)


class NewEnginesTest(unittest.TestCase):
    def click(self, s=1.0):
        x = np.zeros((int(SR * s), 1))
        x[100] = 0.8
        return x

    def test_resonator_rings_the_model(self):
        y = ae.resonator(self.click(), SR, "bar", hz=400, damping=0.0, detune_cents=0)
        found = sorted(ac.partials(y, SR, 3)["hz"])
        for f, want in zip(found, (400, 400 * 2.756, 400 * 5.404)):
            self.assertAlmostEqual(f, want, delta=want * 0.01)

    def test_resonator_rings_longer_than_x(self):
        y = ae.resonator(self.click(0.2), SR, "bell", midicents=6000, decay_ms=1500)
        self.assertGreater(len(y), int(SR * 1.5))

    def test_texture_any_length_steady(self):
        noise = 0.1 * np.random.default_rng(1).standard_normal((SR * 2, 2))
        y = ae.texture(noise, SR, 10000)
        self.assertEqual(len(y), SR * 10)
        h = ac.ms(SR, 100)
        lv = 20 * np.log10(np.sqrt((y[h:len(y) - h, 0][:((len(y) - 2 * h) // h) * h].reshape(-1, h) ** 2).mean(axis=1)))
        self.assertLess(float(lv.max() - lv.min()), 4.0)

    def test_texture_tone_has_no_dips(self):
        y = ae.texture(sine(220, 1.0), SR, 6000, segment_ms=300)
        h = ac.ms(SR, 20)
        lv = np.sqrt((y[h * 3:-h * 3, 0][:((len(y) - 6 * h) // h) * h].reshape(-1, h) ** 2).mean(axis=1))
        self.assertGreater(float(lv.min()), 0.5 * float(np.median(lv)))

    def test_stutter_repeats_the_slice(self):
        x = 0.2 * np.random.default_rng(2).standard_normal((SR * 2, 1))
        y = ae.stutter(x, SR, grid_ms=100, every_ms=1000, gate_ms=400, fade_ms=1)
        g = ac.ms(SR, 100)
        a, b = y[ac.ms(SR, 10):g - ac.ms(SR, 10)], y[g + ac.ms(SR, 10):2 * g - ac.ms(SR, 10)]
        self.assertGreater(float(np.corrcoef(a[:, 0], b[:, 0])[0, 1]), 0.99)
        self.assertEqual(len(y), len(x))
        np.testing.assert_allclose(y[ac.ms(SR, 500):ac.ms(SR, 900)], x[ac.ms(SR, 500):ac.ms(SR, 900)], atol=1e-6)


class ReplacedCallsTest(unittest.TestCase):
    def check(self, body):
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
        from bach_mcp.tools.buffer_process_tools import static_check
        code = "# a test\nimport audio_treat as at\nimport audio_engines as ae\ndef process(x, sr, p):\n    return " + body + "\n"
        return static_check(code, set())

    def test_old_calls_refused(self):
        r = self.check("at.granulate(x, sr, 1000)")
        self.assertFalse(r["ok"])
        self.assertIn("ae.grains", r["error"])

    def test_engines_pass(self):
        self.assertTrue(self.check("ae.grains(x, sr, 1000)")["ok"], self.check("ae.grains(x, sr, 1000)"))

    def test_unknown_engine_named(self):
        r = self.check("ae.granular(x, sr, 1000)")
        self.assertFalse(r["ok"])
        self.assertIn("ae.grains", r["error"])


def hits(s=3.0, every=0.5):
    """A loud and a quiet decaying hit, by turns."""
    n = int(SR * s)
    y = np.zeros(n)
    rng = np.random.default_rng(1)
    for k, start in enumerate(range(0, n, int(SR * every))):
        m = min(int(SR * every), n - start)
        y[start:start + m] = rng.standard_normal(m) * np.exp(-np.arange(m) / (SR * 0.08)) * (0.2 if k % 2 else 0.025)
    return y[:, None].astype(np.float32)


class FinishTest(unittest.TestCase):
    def test_level_kept_and_ceiling(self):
        import audio_treat as at
        x = hits()
        for kw in ({}, {"glue": 0.5}, {"glue": 1.0, "bright": 0.5}, {"body": 0.5, "mud": 0.5}):
            y = ae.finish(x, SR, **kw)
            self.assertAlmostEqual(at.loudness(y, SR), at.loudness(x, SR), delta=1.0)
            self.assertLessEqual(float(np.abs(y).max()), 10 ** (-1 / 20) + 1e-6)

    def test_glue_is_relative_and_grows(self):
        x = hits()
        spread = []
        for g in (0.0, 0.5, 1.0):
            y = ae.finish(x, SR, glue=g)
            spread.append(float(np.abs(y[int(SR * 0.5):int(SR * 0.6)]).max() / np.abs(y[:int(SR * 0.1)]).max()))
        self.assertGreater(spread[0], spread[1])   # the loud hit pressed towards the quiet one
        self.assertGreater(spread[1], spread[2])
        quiet = ae.finish(x * 0.05, SR, glue=0.5)  # the same sound 26 dB lower: pressed the same
        y = ae.finish(x, SR, glue=0.5)
        self.assertAlmostEqual(float(np.abs(quiet).max() / np.abs(quiet).mean()), float(np.abs(y).max() / np.abs(y).mean()),
                               delta=0.15 * float(np.abs(y).max() / np.abs(y).mean()))

    def test_lufs_target(self):
        import audio_treat as at
        self.assertAlmostEqual(at.loudness(ae.finish(hits(), SR, lufs=-30), SR), -30, delta=0.7)


class OutputLevelTest(unittest.TestCase):
    """Every result ends at one loudness through the limiter, once (worker.master_level, ae.level);
    finish neither levels to a target nor limits, and its tone steps are one equaliser pass."""

    def test_master_level_reaches_the_target_under_the_ceiling(self):
        from unittest import mock
        import audio_treat as at
        from bach_mcp.audio_processing import worker
        rng = np.random.default_rng(3)
        swell = np.sin(np.linspace(0, np.pi, SR * 3))[:, None] ** 2
        x = (rng.standard_normal((SR * 3, 2)) * 0.01 * (0.3 + swell)).astype(np.float32)   # a soft render
        with mock.patch.dict(os.environ, {"BACH_MCP_OUTPUT_LUFS": ""}):
            y, done = worker.master_level(x, SR)
        self.assertIsNotNone(done)
        self.assertAlmostEqual(at.loudness(y, SR), worker.OUTPUT_LUFS, delta=1.0)
        self.assertLessEqual(float(np.abs(y).max()), 10 ** (-1 / 20) + 1e-6)
        with mock.patch.dict(os.environ, {"BACH_MCP_OUTPUT_LUFS": "off"}):
            same, done = worker.master_level(x, SR)
        self.assertIsNone(done)
        self.assertIs(same, x)

    def test_a_peaky_sound_is_not_pressed_more_than_limit_db(self):
        import audio_treat as at
        x = np.zeros((SR * 3, 1), np.float32)
        x[::SR // 2] = 0.9   # clicks: far under -16 LUFS with peaks at the top
        y = ae.level(x, SR, -16.0)
        gain = at.loudness(y, SR) - at.loudness(x, SR)
        self.assertLessEqual(gain, ae.LIMIT_DB + 0.5)

    def test_finish_tone_steps_are_one_eq_pass_and_no_limiter(self):
        from unittest import mock
        calls = []
        with mock.patch.object(ae, "_plugin", side_effect=lambda step, y, sr, **k: calls.append((step, k)) or None):
            y = ae.finish(hits(), SR, clean=0.3, bright=0.4, body=-0.2, mud=0.5, glue=0.3)
        self.assertEqual([c[0] for c in calls], ["eq", "glue"])
        self.assertEqual([b["shape"] for b in calls[0][1]["bands"]], ["Low Cut", "High Shelf", "Low Shelf", "Bell"])
        self.assertEqual(y.shape, hits().shape)


class EffectAuditTest(unittest.TestCase):
    def run_audit(self, code):
        import tempfile
        from bach_mcp.audio_processing import effect_audit, worker
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
            f.write(code)
        fn = worker.load(f.name)
        x = hits()
        with effect_audit.recording(f.name) as st:
            y = worker.call(fn, f.name, x, SR, {})
        sites = list(st.sites)

        def without(key):
            with effect_audit.switched_off(f.name, key):
                return worker.call(fn, f.name, x, SR, {}), SR
        import time
        return effect_audit.audit(f.name, sites, without, y, SR, time.perf_counter() + 60, 1.0)

    def test_effects_heard_or_not_and_chain(self):
        said = self.run_audit("# t\nimport audio_treat as at\n\ndef process(x, sr, p):\n"
                              "    y = at.room(x, sr, decay_ms=2000, wet=0.8)\n"
                              "    y = at.compress(y, sr, threshold_db=-30, ratio=4)\n"
                              "    y = at.delay(y, sr, ms=300, feedback=0.0, mix=0.002)\n    return y\n")
        self.assertIn("room (line 5): clear", said)
        self.assertIn("delay (line 7): almost nothing", said)
        self.assertIn("compress (line 6) runs after room (line 5)", said)
        self.assertIn("wet 0.8", said)
        self.assertIn("no ae.finish", said)

    def test_after_finish_only_for_the_same_sound(self):
        said = self.run_audit("# t\nimport audio_treat as at\nimport audio_engines as ae\n\ndef process(x, sr, p):\n"
                              "    a = ae.finish(x, sr, glue=0.3)\n"
                              "    b = at.room(x[::-1].copy(), sr, decay_ms=800, wet=0.2)\n"
                              "    c = at.filter(a, sr, 'lowpass', 2000)\n    return a + b[:len(a)] + c\n")
        self.assertIn("filter (line 8) gets what ae.finish (line 6) made", said)
        self.assertNotIn("room (line 7) gets", said)

    def test_convolve_is_audited(self):
        said = self.run_audit("# t\nimport audio_treat as at\n\ndef process(x, sr, p):\n"
                              "    return at.convolve(x, x[:2000].copy(), wet=0.4, sr=sr)\n")
        self.assertIn("convolve (line 5)", said)

    def test_finish_steps_are_sites(self):
        said = self.run_audit("# t\nimport audio_engines as ae\n\ndef process(x, sr, p):\n"
                              "    return ae.finish(x, sr, glue=0.8, bright=0.6)\n")
        self.assertIn("finish.glue (line 5)", said)
        self.assertIn("finish.bright (line 5)", said)
        self.assertNotIn("finish.clean", said)
        self.assertNotIn("Chain", said)

    def test_nothing_recorded_outside_the_audit(self):
        import audio_treat as at
        from bach_mcp.audio_processing import effect_audit
        with effect_audit.recording("none") as st:
            pass
        at.room(hits(0.5), SR, wet=0.2)
        self.assertEqual(st.sites, [])


class DspRulesTest(unittest.TestCase):
    H = ("# t\nimport numpy as np\nimport audio_treat as at\nimport audio_core as ac\nimport audio_engines as ae\n"
         "import audio_plugins as ap\nimport audio_compose\n")
    P = {"length_ms", "gain", "a", "n", "mix"}

    def check(self, body):
        from bach_mcp.tools.buffer_process_tools import static_check
        return static_check(self.H + body, self.P)

    def refused(self, body, said=None):
        r = self.check(body)
        self.assertFalse(r["ok"], body)
        self.assertIn("line", r)
        if said:
            self.assertIn(said, r["error"], body)

    def test_modules_and_calls_refused(self):
        for body, said in (
                ("from scipy.signal import butter\ndef process(x, sr, p):\n    return x\n", "library"),
                ("from scipy import ndimage\ndef process(x, sr, p):\n    return x\n", "library"),
                ("def process(x, sr, p):\n    return np.fft.irfft(np.fft.rfft(x, axis=0), axis=0)\n", "ae.morph"),
                ("def process(x, sr, p):\n    F = np.fft\n    return F.irfft(F.rfft(x, axis=0), axis=0)\n", "ae.morph"),
                ("def process(x, sr, p):\n    F = getattr(np, 'fft')\n    return x\n", "getattr"),
                ("def process(x, sr, p):\n    return np.convolve(x[:, 0], np.ones(9) / 9)[:, None]\n", "ap.space(ir="),
                ("def process(x, sr, p):\n    S, f, t = ac.stft(x, sr)\n    return x\n", "ae.morph"),
                ("import librosa\ndef process(x, sr, p):\n    return librosa.resample(x.T, orig_sr=sr, target_sr=sr * 2).T\n",
                 "s.stretch"),
                ("def process(x, sr, p):\n    f = np.lib.stride_tricks.sliding_window_view(x[:, 0], 1024)\n    return x\n",
                 "ae.grains"),
                ("from sklearn.decomposition import NMF\ndef process(x, sr, p):\n    return x\n", "s.layers"),
                ("def process(x, sr, p):\n    return at.compress(x, sr, -24, 4)\n", "s.compress"),
                ("def process(x, sr, p):\n    return at.reverb(x, sr, 0.8, 0.3)\n", "s.space"),
                ("def process(x, sr, p):\n    return at.distort(x, sr, 12)\n", "s.saturate"),
                ("def process(x, sr, p):\n    s = audio_compose.source(x, sr)\n    return s.filter('lowpass', 300)\n", "s.eq"),
                ("def process(x, sr, p):\n    return ae.finish(x, sr, space=0.3)\n", "s.space"),
                ("import random\ndef process(x, sr, p):\n    return x\n", "audio_compose.rng(p)"),
                ("def process(x, sr, p):\n    return audio_compose.process(x, {'drive': 0.3})\n", "s.saturate")):
            self.refused(body, said)

    def test_pedalboard(self):
        """pedalboard is not imported: its effects are a Sound's verbs, its codecs s.crush(codec=)."""
        for body, said in (
                ("from pedalboard import Reverb\ndef process(x, sr, p):\n    return x\n", "s.space"),
                ("import pedalboard\ndef process(x, sr, p):\n    return x\n", "codec"),
                ("def process(x, sr, p):\n    return at.fx(x, sr)\n", "codec")):
            self.refused(body, said)
        self.assertTrue(self.check("def process(x, sr, p):\n    s = audio_compose.source(x, sr)\n"
                                   "    return s.crush(codec='mp3')\n")["ok"])

    def test_numpy_on_samples_refused(self):
        for body, said in (
                ("def process(x, sr, p):\n    w = np.hanning(2048)\n    out = np.zeros_like(x)\n"
                 "    for i in range(0, len(x) - 2048, 512):\n        out[i:i + 2048] += x[i:i + 2048] * w[:, None]\n"
                 "    return out\n", "ae.grains"),
                ("def process(x, sr, p):\n    out = np.zeros((len(x) * 2, 2), np.float32)\n    pos = 0\n"
                 "    for k in range(8):\n        out[pos:pos + len(x)] += x\n        pos += ac.ms(sr, 125)\n    return out\n",
                 "ae.stutter"),
                ("def process(x, sr, p):\n    t = np.linspace(0, 1, len(x))[:, None]\n    return x * (1 - t) + x[::-1] * t\n",
                 "ae.morph"),
                ("def process(x, sr, p):\n    y = np.zeros_like(x)\n    for i in range(1, len(x)):\n"
                 "        y[i] = 0.99 * y[i - 1] + 0.01 * x[i]\n    return y\n", "ap.eq"),
                ("def process(x, sr, p):\n    c = np.cumsum(x, axis=0)\n    return (c[64:] - c[:-64]) / 64\n", "at.envelope"),
                ("def process(x, sr, p):\n    i = np.arange(0, len(x), 1.5)\n"
                 "    return np.stack([np.interp(i, np.arange(len(x)), x[:, c]) for c in range(2)], 1)\n", "at.varispeed"),
                ("def process(x, sr, p):\n    return x[::2]\n", "at.varispeed"),
                ("def process(x, sr, p):\n    return np.tanh(x * 8)\n", "ap.saturate"),
                ("def process(x, sr, p):\n    return np.clip(x * 4, -0.5, 0.5)\n", "ap.saturate"),
                ("def process(x, sr, p):\n    y = x * 4\n    return y.clip(-0.5, 0.5)\n", "ap.saturate"),
                ("def process(x, sr, p):\n    t = np.arange(len(x)) / sr\n    return x * np.sin(2 * np.pi * 30 * t)[:, None]\n",
                 "tremolo"),
                ("def process(x, sr, p):\n    env = at.envelope(x, sr, 20)\n    return x * env\n", "at.shape"),
                ("def process(x, sr, p):\n    return x * x[::-1]\n", "ring"),
                ("def process(x, sr, p):\n    return np.roll(x, 4800, axis=0) * 0.5 + x\n", "ap.echo"),
                ("def process(x, sr, p):\n    return np.tile(x, (4, 1))\n", "ae.stutter"),
                ("def process(x, sr, p):\n    return np.pad(x, ((0, len(x)), (0, 0)), mode='wrap')\n", "ae.texture"),
                ("def process(x, sr, p):\n    rng = audio_compose.rng(p)\n    n = rng.standard_normal((ac.ms(sr, 2000), 2))\n"
                 "    return ap.eq(n, sr, [{'shape': 'Band Pass', 'frequency': 800, 'q': 4}])\n", "database"),
                ("def process(x, sr, p):\n    rng = audio_compose.rng(p)\n    return x + rng.standard_normal(x.shape) * 0.01\n",
                 "database"),
                ("def helper(y):\n    return np.tanh(y * 3)\n\ndef process(x, sr, p):\n    return helper(x)\n", "ap.saturate"),
                ("def process(x, sr, p):\n    canvas = audio_compose.Canvas(sr)\n"
                 "    canvas.master(lambda y: np.clip(y, -0.9, 0.9))\n    return canvas\n", "ap.saturate")):
            self.refused(body, said)

    def test_library_and_arithmetic_pass(self):
        for body in (
                "def process(x, sr, p):\n    return ae.finish(np.concatenate([x, x[::-1]]) * 0.5, sr, glue=0.4)\n",
                "def process(x, sr, p):\n    return ap.compress(x, sr, 'punch', 0.5)\n",
                # measuring, slicing, joining, silence, one gain, mono, channel copies
                "def process(x, sr, p):\n    if not len(x):\n        x = np.zeros((ac.ms(sr, 1000), 2), np.float32)\n"
                "    peak = float(np.max(np.abs(x)))\n    rms = np.sqrt(np.mean(x ** 2))\n    n = ac.ms(sr, p['length_ms'])\n"
                "    mono = x.mean(axis=1, keepdims=True)\n    st = np.repeat(mono, 2, axis=1)\n"
                "    y = np.concatenate([x[:n], np.zeros((ac.ms(sr, 200), 2), np.float32), st[::-1]])\n"
                "    y = np.pad(y, ((0, 100), (0, 0)))\n    y = y / max(peak, 1e-9) * 0.5 * ac.db(p['gain'])\n"
                "    if ac.to_db(peak) > -1:\n        y = y * 0.8\n    return ae.finish(y.astype(np.float32), sr, lufs=-18)\n",
                # random numbers as numbers (times, pans, gains), a loop over sounds, lambdas, a Canvas
                "def process(x, sr, p):\n    rng = audio_compose.rng(p)\n"
                "    canvas = audio_compose.Canvas(sr, length_ms=p['length_ms'])\n    layer = canvas.layer('hits')\n"
                "    units = audio_compose.material(p, 'hit', 8)\n"
                "    times = np.sort(rng.uniform(0, p['length_ms'] - 500, len(units)))\n"
                "    pans = rng.uniform(-0.8, 0.8, len(units))\n    gains = rng.uniform(-9, 0, len(units))\n"
                "    for i, u in enumerate(units):\n        s = audio_compose.toward(u, 'a dry knock').pitch(float(rng.uniform(-300, 300)))\n"
                "        layer.place(s, at_ms=times[i], gain_db=gains[i], pan=pans[i], label='knock')\n"
                "    layer.master(lambda y: ae.finish(y, sr, glue=0.3))\n    return canvas\n",
                # curves, engines, effects on a Sound
                "def process(x, sr, p):\n    src = audio_compose.source(x, sr)\n"
                "    b = audio_compose.material(p, 'rain').sound(sr)\n    pos = ac.curve([[0, 0], [0.3, 0], [0.9, 1], [1, 1]])\n"
                "    m = src.hold(6000, 0.25).morph(b.texture(6000), pos)\n    m = ap.saturate(m, sr, 'tape', amount=0.3)\n"
                "    amt = float(np.clip(p['a'], 0, 1))\n"
                "    m = m.eq([{'shape': 'High Cut', 'frequency': ac.lfo(0.3, 800, 4000), 'q': 0.7 + 4 * amt}])\n"
                "    return ae.finish(m.space('plate', wet=0.2).samples, sr)\n",
                # slices placed in a loop; channels in a loop; helpers on Sounds; librosa analysis
                "def treat(s, amount):\n    return s.eq([{'shape': 'Low Cut', 'frequency': 200}]).saturate('warm', amount=amount)\n\n"
                "def process(x, sr, p):\n    src = audio_compose.source(x, sr)\n"
                "    onsets = (at.onsets_ms(x, sr) * sr / 1000.0).astype(int)\n"
                "    canvas = audio_compose.Canvas(sr)\n    layer = canvas.layer('hits')\n    cents = np.linspace(0, 1200, 8)\n"
                "    for i in range(8):\n        layer.place(src.slice(i * 250, i * 250 + 200).pitch(float(cents[i])), at_ms=i * 300)\n"
                "    for on in onsets[:8]:\n        piece = x[on:on + ac.ms(sr, 120)]\n"
                "        layer.place(treat(audio_compose.Sound(piece, sr, src.sources), p['a']), at_ms=on * 1000.0 / sr)\n"
                "    out = np.zeros_like(x)\n    for c in range(x.shape[1]):\n"
                "        out[:, c] = ap.eq(x[:, c], sr, [{'shape': 'Band Pass', 'frequency': 1000 + 500 * c, 'q': 4}])[:, 0]\n"
                "    layer.place(audio_compose.Sound(out, sr, src.sources), at_ms=0, gain_db=-12)\n    return canvas\n",
                # a name that is a sound in one function and a number in another
                "def smooth(a, b):\n    return np.clip((np.linspace(0, 1, 50) - a) / max(b - a, 1e-6), 0, 1)\n\n"
                "def louder(a):\n    return a * 2.0\n\ndef process(x, sr, p):\n    c = smooth(0.2, 0.8)\n"
                "    return at.shape(louder(x), ac.curve([[0, float(c[0])], [1, float(c[-1])]]), sr)\n"):
            r = self.check(body)
            self.assertTrue(r["ok"], (body, r))


class EffectGuardsTest(unittest.TestCase):
    def test_fx_refuses_the_users_plugins(self):
        import pedalboard
        import audio_treat as at
        external = getattr(pedalboard, "ExternalPlugin", None)
        if external is None:
            self.skipTest("no ExternalPlugin in this pedalboard")

        class Fake(external):   # noqa: D401 — an instance of the class at.fx refuses
            def __init__(self):
                pass
        with self.assertRaises(TypeError):
            at.fx(hits(0.2), SR, object.__new__(Fake))
        self.assertEqual(at.fx(hits(0.2), SR, pedalboard.MP3Compressor(5.0)).shape[1], 1)

    def test_plugin_verbs_take_a_sound(self):
        import audio_compose
        import audio_plugins as ap
        s = audio_compose.Sound(hits(0.5), SR, [{"unit": 1, "path": "a.wav"}])
        for y in (ap.saturate(s, SR, "tape", amount=0.3), ap.saturate(s, "tape", amount=0.3),
                  ap.space(s, "plate", size=0.3, wet=0.2)):
            self.assertIsInstance(y, audio_compose.Sound)
            self.assertEqual(y.sources, s.sources)
            self.assertTrue(y.history[-1]["op"].startswith("ap."))
        self.assertIsInstance(ap.compress(hits(0.5), SR, "glue", 0.4), np.ndarray)


class TwoSoundsOfOtherChannelsTest(unittest.TestCase):
    """A stereo ring and a mono rain together (a real recipe's mosaic failed on it in Max)."""

    def test_mosaic_of_a_stereo_and_a_mono_source(self):
        stereo = np.hstack([sine(440), sine(445)])
        for method in ("frames", "units"):
            y = amo.mosaic(stereo, [stereo, sine(660)], SR, method=method, iterations=5)
            self.assertEqual(y.shape, stereo.shape)
            self.assertTrue(np.all(np.isfinite(y)))

    def test_a_sound_takes_material_units_where_sounds_go(self):
        import audio_compose

        class Unit:   # what material() gives: a unit with .sound(sr)
            def __init__(self, channels):
                self.channels = channels

            def sound(self, sr=48000, **_):
                x = np.hstack([sine(330 * self.channels)] * self.channels)
                return audio_compose.Sound(x, sr, sources=[{"id": self.channels}])

        ring = audio_compose.Sound(np.hstack([sine(440), sine(445)]), SR)
        made = ring.mosaic([Unit(2), Unit(1)], method="frames", iterations=5)
        self.assertEqual(made.samples.shape[1], 2)
        self.assertEqual(made.sources, [{"id": 2}, {"id": 1}])
        self.assertEqual(ring.morph(Unit(1), method="model").sources, [{"id": 1}])

    def test_a_hybrid_voice_of_one_sound_plays_it(self):
        import audio_compose   # s.pieces() of a ringing body can give one piece: the option must not fail
        s = audio_compose.Sound(np.hstack([sine(440), sine(445)]), SR)
        cv = audio_compose.Canvas(SR, length_ms=2000)
        ev = cv.events(density=3, regularity=0)
        cv.layer("dust").play(ev, audio_compose.voice([s], pick="hybrid", blend=[0.2, 0.8]))
        self.assertGreater(len(ev), 0)


if __name__ == "__main__":
    unittest.main()
