"""Every sound the library makes keeps the channels it was given, and every measure takes any number of them.
Made from the library itself (each at., ae. and ap. function that takes (x, sr) and needs nothing else), so a
new function is checked without being listed here (2026-12-08: an 8-channel instance failed on a loudness
meter that stops at 5 channels, and rooms, echoes and widening gave its 8 channels back as 2)."""
import inspect
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bach_mcp.audio_processing import worker  # noqa: E402,F401  (puts the library on the path)

import audio_core as ac  # noqa: E402
import audio_engines as ae  # noqa: E402
import audio_plugins as ap  # noqa: E402
import audio_treat as at  # noqa: E402

SR = 48000
SECONDS = 1.0


def _plain_calls():
    """(name, function) of every public function of the modules that runs on (x, sr) alone."""
    for prefix, module in (("at", at), ("ae", ae), ("ap", ap)):
        for name, fn in inspect.getmembers(module, inspect.isfunction):
            if name.startswith("_") or inspect.unwrap(fn).__module__ != module.__name__:
                continue
            try:
                params = list(inspect.signature(fn).parameters.values())
            except (TypeError, ValueError):
                continue
            if len(params) < 2 or params[0].name not in ("x", "samples") or params[1].name != "sr":
                continue
            if any(p.default is p.empty and p.kind in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY) for p in params[2:]):
                continue
            yield f"{prefix}.{name}", fn


class ChannelsKeptTest(unittest.TestCase):
    def setUp(self):
        self.allowed = ap.ALLOWED
        ap.ALLOWED = False   # the library's own way: the same on every computer
        rng = np.random.default_rng(8)
        self.x = {c: (rng.standard_normal((int(SR * SECONDS), c)) * 0.1).astype(np.float32) for c in (2, 8)}

    def tearDown(self):
        ap.ALLOWED = self.allowed

    def test_every_sound_made_keeps_its_channels(self):
        checked, wrong = 0, []
        for name, fn in _plain_calls():
            ac.start_chances({"seed": 1})
            try:
                two = fn(self.x[2].copy(), SR)
            except Exception:  # noqa: BLE001 — a call that needs more than (x, sr) in practice: not this test's
                continue
            ac.start_chances({"seed": 1})
            try:
                eight = fn(self.x[8].copy(), SR)
            except Exception as exc:  # noqa: BLE001
                wrong.append(f"{name}: 2 channels work, 8 fail ({type(exc).__name__}: {exc})")
                continue
            if not (isinstance(two, np.ndarray) and two.ndim == 2 and two.shape[1] == 2):
                continue   # a measure, or a sound that is not two channels from two
            checked += 1
            if not (isinstance(eight, np.ndarray) and eight.ndim == 2 and eight.shape[1] == 8):
                wrong.append(f"{name}: 8 channels in, {getattr(eight, 'shape', type(eight).__name__)} out")
        self.assertGreater(checked, 30, "the library's (x, sr) calls were not found")
        self.assertEqual(wrong, [])

    def test_loudness_of_many_channels(self):
        one = self.x[2][:, :1]
        eight = np.repeat(one, 8, axis=1)
        self.assertAlmostEqual(at.loudness(eight, SR) - at.loudness(one, SR), 10 * np.log10(8), places=1)
        import pyloudnorm
        three = self.x[8][:, :3]
        self.assertAlmostEqual(at._loudness_many(three, SR),
                               pyloudnorm.Meter(SR).integrated_loudness(three.astype(np.float64)), places=6)

    def test_pairs_keep_each_pair_on_its_channels(self):
        x = np.zeros((SR // 2, 5), np.float32)
        x[:, 2] = 0.5   # only the second pair's first channel sounds
        y = ac.by_pairs(lambda s, sr: s * 2.0)(x, SR)
        self.assertEqual(y.shape, x.shape)
        self.assertTrue(np.allclose(y[:, 2], 1.0) and not np.any(y[:, [0, 1, 3, 4]]))


class PluginsKeepChannels(unittest.TestCase):
    """A stereo plugin on more channels runs a pair at a time and every channel comes back (2026-12-08: the
    user's limiter at the end of every result made an 8-channel buffer 2)."""

    def test_by_pairs(self):
        from unittest import mock
        seen = []

        class Stereo:
            parameters = {}

            def reset(self):
                pass

            def __call__(self, block, sr):
                seen.append(block.shape[0])
                return block * 0.5

        rng = np.random.default_rng(0)
        for count in (8, 5, 2, 1):
            seen.clear()
            x = (0.1 * rng.standard_normal((4800, count))).astype(np.float32)
            with mock.patch.object(ap, "_instance", return_value=Stereo()):
                y = ap._run({"name": "his limiter", "job": "limit"}, x, SR, {}, 0.0)
            self.assertEqual(y.shape[1], max(count, 2) if count <= 2 else count, count)
            self.assertTrue(all(c == 2 for c in seen))
            if count > 2:
                np.testing.assert_allclose(y[:, :count - (count % 2)], 0.5 * x[:, :count - (count % 2)], atol=1e-6)

    def test_by_what_the_scan_found(self):
        """A plugin the scan found takes the count runs on all of them at once; one that takes only 1, one at a
        time; one never tried, by pairs."""
        from unittest import mock
        seen = []

        class Plugin:
            parameters = {}

            def reset(self):
                pass

            def __call__(self, block, sr):
                seen.append(block.shape[0])
                return block * 0.5

        x = (0.1 * np.random.default_rng(1).standard_normal((4800, 8))).astype(np.float32)
        for takes, widths in (([1, 2, 4, 6, 8], [8]), ([1, 2], [2] * 4), ([1], [1] * 8), (None, [2] * 4),
                              ([1, 2, 4], [2] * 4)):
            seen.clear()
            with mock.patch.object(ap, "_instance", return_value=Plugin()):
                y = ap._run({"name": "his plugin", "job": "limit", "channels": takes}, x, SR, {}, 0.0)
            self.assertEqual(y.shape[1], 8)
            self.assertEqual(seen, widths, takes)
            np.testing.assert_allclose(y, 0.5 * x, atol=1e-6)

    def test_scan_tries_each_count_alone(self):
        """Each channel count in its own process: a crash at one is a no for that count, the rest still tried."""
        from unittest import mock
        from bach_mcp.audio_processing import plugins as P

        def fake(argv, timeout):
            count = int(argv[-1]) if argv[-1].isdigit() else int(argv[-2])
            return None if count == 4 else {"ok": count <= 8}
        with mock.patch.object(P, "_run", side_effect=fake):
            self.assertEqual(P.channel_counts("/x.vst3", "X"), [1, 2, 6, 8])


if __name__ == "__main__":
    unittest.main()
