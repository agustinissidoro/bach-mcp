"""audio_compose.process: a chain of named tools, as written or fitted to the sound (style.transfer's
process-first method), the negative prompt leaving tools out, and the fit heard on the start only."""

import os
import sys
import unittest
from unittest import mock

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_compose  # noqa: E402
import audio_core as ac  # noqa: E402
import audio_treat as at  # noqa: E402

SR = 44100


def hit(seconds=1.0, seed=0):
    rng = np.random.default_rng(seed)
    n = int(SR * seconds)
    t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * 660 * t) + 0.3 * rng.standard_normal(n)) * np.exp(-t * 4)
    return audio_compose.Sound(np.stack([y, y * 0.9], axis=1).astype(np.float32) * 0.5, SR, [{"unit": 1}])


class ProcessCall(unittest.TestCase):
    def setUp(self):
        audio_compose._processes.clear()

    def test_as_written(self):
        s = hit()
        y = audio_compose.process(s, {"lowpass": 0.4, "reverb": 0.3}, fit=False)
        args = y.history[-1]["args"]
        self.assertEqual(y.history[-1]["op"], "process")
        self.assertEqual(args["fitted"], {"lowpass": 0.4, "reverb": 0.3})
        self.assertTrue(args["as written"])
        self.assertEqual(y.samples.shape[1], s.samples.shape[1])
        self.assertGreater(len(y.samples), len(s.samples))   # the room's tail is kept, not cut at the sound's end
        tail = y.samples[-ac.ms(SR, 2):]
        self.assertLess(float(np.abs(tail).max()), 1e-3 * float(np.abs(y.samples).max()))   # faded out
        self.assertEqual(y.sources, s.sources)
        self.assertLess(abs(at.loudness(y.samples, SR) - at.loudness(s.samples, SR)), 3.0)

    def test_fitted_within_the_leash(self):
        s = hit()
        written = {"lowpass": 0.3, "compress": 0.5, "reverb big": 0.4}
        y = audio_compose.process(s, {"process": written, "dims": {"decay": {"min": 1500}}})
        args = y.history[-1]["args"]
        self.assertEqual(args["written"], written)
        for t, a in args["fitted"].items():
            self.assertIn(t, written)
            self.assertLessEqual(abs(a - written[t]), audio_compose.PROCESS_LEASH + 1e-6)
        self.assertLessEqual(args["loss"][1], args["loss"][0])
        again = audio_compose.process(s, {"process": written, "dims": {"decay": {"min": 1500}}})
        self.assertEqual(again.history[-1]["args"]["fitted"], args["fitted"])   # remembered
        self.assertTrue(np.allclose(again.samples, y.samples, atol=1e-5))

    def test_unknown_tool(self):
        with self.assertRaises(ValueError) as e:
            audio_compose.process(hit(), {"reverbb": 0.3})
        self.assertIn("reverb big", str(e.exception))

    def test_negative_leaves_tools_out(self):
        with mock.patch.object(audio_compose, "_negative", return_value=(["reverb"], frozenset({"reverb", "room", "convolve"}))):
            y = audio_compose.process(hit(), {"lowpass": 0.3, "reverb": 0.4, "reverb big": 0.3}, fit=False)
        args = y.history[-1]["args"]
        self.assertEqual(sorted(args["left out"]), ["reverb", "reverb big"])
        self.assertEqual(args["fitted"], {"lowpass": 0.3})
        with mock.patch.object(audio_compose, "_negative", return_value=(["delay"], frozenset({"delay", "echo"}))):
            y = audio_compose.process(hit(), {"delay": 0.4})
        self.assertEqual(y.history[-1]["args"]["fitted"], {})
        self.assertEqual(y.ms, hit().ms)

    def test_fit_hears_the_start(self):
        s = hit(seconds=3.0)
        y = audio_compose.process(s, {"lowpass": 0.3, "compress": 0.4}, fit_ms=1000)
        self.assertEqual(y.history[-1]["args"]["measured_ms"], 1000)
        self.assertEqual(len(y.samples), len(s.samples))

    def test_tools_listed(self):
        tools = audio_compose.process_tools()
        self.assertIn("reverb big", tools)
        self.assertIn("hall", tools["reverb big"])


if __name__ == "__main__":
    unittest.main()
