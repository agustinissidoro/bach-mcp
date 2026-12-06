"""The listen test over time (analysis.py): the motion block, what moves and what wobbles, where two
sounds differ in time; and the CLAP distances of a quality's ends and of the options (worker.py).
Run: python -m unittest discover -s py/tests"""

import json
import os
os.environ.setdefault("BACH_MCP_OUTPUT_LUFS", "off")   # exact samples here; the output loudness: test_engines.OutputLevelTest
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bach_mcp", "audio_processing", "library"))

import numpy as np  # noqa: E402

import audio_core as ac  # noqa: E402
import audio_treat as at  # noqa: E402
from bach_mcp.audio_processing import analysis, worker  # noqa: E402

SR = 48000
OPEN = {"wobble_level": 0.3, "wobble_brightness": 0.3, "ends_apart": 0.02}   # every claim made


def noise(seconds=6.0, channels=2, seed=1):
    return np.random.default_rng(seed).uniform(-0.3, 0.3, (int(SR * seconds), channels)).astype(np.float32)


class MotionTests(unittest.TestCase):
    def test_rows_and_silence(self):
        x = noise(3, 1)
        x[: SR // 2] = 0.0                                                    # the first sixth silent
        m = analysis.motion(x, SR)
        self.assertEqual(len(m["level"]), 12)
        self.assertIsNone(m["level"][0])
        self.assertIsNone(m["brightness"][1])
        self.assertAlmostEqual(m["level"][6], m["level"][11], delta=1.0)
        self.assertGreater(m["noise"][6], 0.5)                                 # a noise, 0 .. 1
        self.assertNotIn("balance", m)                                         # mono: no stereo rows
        self.assertEqual(analysis.motion(np.zeros((100, 1)), SR), {"silent": True})

    def test_a_filtered_noise_is_still_a_noise(self):
        m = analysis.motion(at.filter(noise(2, 1), SR, "lowpass", 1000), SR)
        t = np.arange(2 * SR) / SR
        tone = analysis.motion((0.3 * np.sin(2 * np.pi * 440 * t))[:, None], SR)
        self.assertGreater(min(m["noise"]), 0.4)
        self.assertLess(max(tone["noise"]), 0.05)

    def test_what_moves(self):
        sweep = at.filter(noise(), SR, "lowpass", ac.curve([[0, 300], [0.25, 300], [0.75, 6000], [1, 6000]]), q=2)
        said = analysis.moves(analysis.motion(sweep, SR))
        self.assertTrue(any(s.startswith("brightness rises") and "most of it from" in s for s in said), said)
        self.assertEqual(analysis.moves(analysis.motion(noise(), SR)), [])
        walk = at.pan(noise(4), [[0, -1], [1, 1]], SR)
        self.assertTrue(any(s.startswith("position goes right L") for s in analysis.moves(analysis.motion(walk, SR))))
        swell = (noise(4, 1) * np.sin(np.linspace(0, np.pi, 4 * SR))[:, None] ** 2).astype(np.float32)
        self.assertTrue(any(s.startswith("level rises to") and "then falls" in s for s in analysis.moves(analysis.motion(swell, SR))))

    def test_the_pitch_row_reads_the_pitch_model_s_steps(self):
        steps = [6000.0] * 8 + [7200.0] * 8                                    # 16 steps of 250 ms: 4 s
        m = analysis.motion(noise(4, 1), SR, {"pitches": steps, "step": 250.0})
        self.assertEqual(m["pitch"][0], 6000.0)
        self.assertEqual(m["pitch"][-1], 7200.0)
        self.assertTrue(any(s.startswith("pitch rises 6000 mc -> 7200 mc") for s in analysis.moves(m)))
        self.assertNotIn("pitch", {k for k, v in analysis.motion(noise(4, 1), SR, {"pitches": [0.0] * 16}).items() if v})


class WobbleTests(unittest.TestCase):
    def test_a_tremolo_and_an_lfo_filter(self):
        found = analysis.wobbles(at.tremolo(noise(), SR, 5.0, 0.8), SR, OPEN)
        level = [w for w in found if w["of"] == "level"]
        self.assertEqual(len(level), 1)
        self.assertAlmostEqual(level[0]["hz"], 5.0, delta=0.2)
        self.assertAlmostEqual(level[0]["depth"], 20 * np.log10(1 / 0.2), delta=3.0)   # 1 down to 0.2: 14 dB
        swept = analysis.wobbles(at.filter(noise(), SR, "lowpass", ac.lfo(0.7, 400, 5000), q=3), SR, OPEN)
        bright = [w for w in swept if w["of"] == "brightness"]
        self.assertEqual(len(bright), 1)
        self.assertAlmostEqual(bright[0]["hz"], 0.7, delta=0.1)
        self.assertLess(bright[0]["low"], bright[0]["high"])

    def test_what_does_not_go_round(self):
        self.assertEqual(analysis.wobbles(noise(), SR, OPEN), [])
        one_way = at.filter(noise(), SR, "lowpass", ac.curve([[0, 300], [1, 6000]]), q=2)   # a sweep: not a round
        self.assertEqual(analysis.wobbles(one_way, SR, OPEN), [])
        self.assertEqual(analysis.wobbles(noise(0.5), SR, OPEN), [])                         # under a second
        never = dict(OPEN, wobble_level=1.01, wobble_brightness=1.01)                        # a claim calibrated out
        self.assertEqual(analysis.wobbles(at.tremolo(noise(), SR, 5.0, 0.8), SR, never), [])

    def test_the_block_says_it(self):
        with mock.patch.object(analysis, "thresholds", return_value=OPEN):
            text = analysis.describe(at.tremolo(noise(), SR, 5.0, 0.8), SR, "RESULT")
        self.assertIn("motion     12 slices of 500 ms", text)
        self.assertIn("  level dB", text)
        self.assertIn("level wobbles 5.0 times a second", text)
        self.assertLess(text.index("motion "), text.index("spectrogram:"))

    def test_thresholds_come_from_the_calibration(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "t.json")
        with mock.patch.object(analysis, "THRESHOLDS", path), mock.patch.dict(analysis._thresholds, clear=True):
            self.assertEqual(analysis.thresholds(), analysis.DEFAULT_THRESHOLDS)            # none written: the defaults
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"thresholds": {"wobble_level": 0.7, "other": 3}}, f)
        with mock.patch.object(analysis, "THRESHOLDS", path), mock.patch.dict(analysis._thresholds, clear=True):
            self.assertEqual(analysis.thresholds()["wobble_level"], 0.7)
            self.assertNotIn("other", analysis.thresholds())


class DifferenceTests(unittest.TestCase):
    def test_where_in_time_two_ends_differ(self):
        x = noise(4)
        a = analysis.motion(x, SR)
        self.assertEqual(analysis.differ_over_time(a, a), "")
        self.assertEqual(analysis.differ_over_time(a, analysis.motion(x * 2, SR)), "louder throughout")
        later = at.filter(x, SR, "lowpass", ac.curve([[0, 20000], [0.5, 20000], [0.55, 800], [1, 800]]))
        said = analysis.differ_over_time(a, analysis.motion(later, SR))
        self.assertTrue(said.startswith("the same until 50%, then ") and "darker" in said, said)
        early = x.copy()
        early[: SR] *= 0.25
        self.assertEqual(analysis.differ_over_time(a, analysis.motion(early, SR)), "quieter until 25%, then the same")

    def test_ends_lines(self):
        quality = {"ends": ["clean", "shattered"]}
        same = analysis.features(noise(2), SR)
        timed = worker.ends_line("break", quality, same, same, over_time="the same until 40%, then darker", apart=0.2)
        self.assertEqual(timed, "break (clean -> shattered): over time: the same until 40%, then darker; the ends 0.20 apart in CLAP")
        no_verdict = dict(OPEN, ends_apart=None)                     # as calibrated on 2026-11-29: CLAP only a number
        with mock.patch.object(analysis, "thresholds", return_value=no_verdict):
            self.assertEqual(worker.ends_line("break", quality, same, same, apart=0.3),
                             "break (clean -> shattered): nothing measured moves: it may not be heard (the ends 0.30 apart in CLAP)")
        with mock.patch.object(analysis, "thresholds", return_value=OPEN):   # a CLAP that passed would say it
            self.assertEqual(worker.ends_line("break", quality, same, same, apart=0.3),
                             "break (clean -> shattered): no number moves, but the ends 0.30 apart in CLAP: heard, in its character")
            self.assertIn("it may not be heard", worker.ends_line("break", quality, same, same, apart=0.001))
        self.assertIn("it may not be heard", worker.ends_line("break", quality, same, same))   # no CLAP: as before

    def test_the_scale_comes_from_the_calibration(self):
        self.assertTrue(analysis.clap_scale().startswith("two files of the database about 1"))
        with mock.patch.dict(analysis._scale, {"a room added": 0.2}, clear=True):
            self.assertEqual(analysis.clap_scale(), "two files of the database about 1; a room added 0.20")

    def test_options_lines(self):
        x = noise(1)
        self.assertIn("came out identical", worker.options_line(x, x.copy(), 2, apart=0.0))
        said = worker.options_line(x, noise(1, seed=2), 2, apart=0.31)
        self.assertTrue(said.startswith('Options: option 2 (p["variation"] = 2) is 0.31 apart from option 1 in CLAP '
                                        "(for scale: two files of the database about 1"), said)
        self.assertEqual(worker.options_line(x, noise(1, seed=2), 2), "")              # no CLAP: nothing to say

    def test_clap_apart_without_a_database(self):
        self.assertIsNone(worker.clap_apart(None, (noise(1), SR), (noise(1), SR)))


class LightEndsTests(unittest.TestCase):
    def test_light_measures_are_the_ends_rows(self):
        t = np.arange(2 * SR) / SR
        tone = (0.3 * np.sin(2 * np.pi * 440 * t))[:, None].astype(np.float32)
        for x in (tone, noise(2, 1)):
            full, light = analysis.features(x, SR), analysis.features(x, SR, light=True)
            for key in ("ms", "rms_db", "peak_db", "centroid_hz", "rolloff_hz", "flatness", "onsets_ms"):
                self.assertEqual(light[key], full[key], key)
            self.assertAlmostEqual(light["harmonic_share"], full["harmonic_share"], delta=0.12)
            self.assertNotIn("partials", light)
            self.assertNotIn("reverb_ms", light)
        self.assertGreater(analysis.features(tone, SR, light=True)["harmonic_share"],
                           analysis.features(noise(2, 1), SR, light=True)["harmonic_share"] + 0.3)


class EndsBudgetTests(unittest.TestCase):
    def setUp(self):
        from bach_mcp.audio_processing import recipe_spec
        self.space = recipe_spec
        self.folder = tempfile.mkdtemp()
        self.file = os.path.join(self.folder, "slow.py")
        with open(self.file, "w", encoding="utf-8") as f:
            f.write("# x\nimport time\nimport numpy as np\n\ndef process(x, sr, p):\n    time.sleep(p['wait'])\n"
                    "    return (x * p['a'] * p['b'] * p['c']).astype(np.float32)\n")
        self.spec = {k: {"type": "slider", "range": [0.1, 1.0], "value": 0.5} for k in "abc"}
        self.spec["wait"] = {"type": "slider", "range": [0.0, 1.0], "value": 0.0}
        self.x = noise(1, 1)

    def request(self, qualities):
        return {"file": self.file, "spec": self.spec, "values": {},
                "qualities": self.space.qualities_of({"qualities": qualities}, self.spec)}

    def quality(self, param, value=0.5):
        return {"ends": ["less", "more"], "show": "x", "value": value, "moves": {param: [[0, 0.1], [0.5, 0.5], [1, 1.0]]}}

    def test_what_does_not_fit_is_named(self):
        request = self.request({"one": self.quality("a"), "two": self.quality("b"), "three": self.quality("c")})
        request["spec"] = dict(self.spec, wait={"type": "slider", "range": [0.0, 1.0], "value": 0.3})
        with mock.patch.object(worker, "LISTEN_BUDGET_SECONDS", 1.5):
            lines = worker.quality_ends(request, self.x, SR, started=time.perf_counter())
        self.assertTrue(lines[0].startswith("one (less -> more): "), lines)
        self.assertTrue(lines[-1].startswith("not measured, for time (the listen test keeps to 2 s; one end takes about"), lines)
        self.assertTrue(lines[-1].endswith("two, three") or lines[-1].endswith("three"), lines)

    def test_an_end_where_the_listen_rendered_is_not_rendered_again(self):
        request = self.request({"one": self.quality("a", value=0.0)})
        request["spec"] = dict(self.spec, a={"type": "slider", "range": [0.1, 1.0], "value": 0.1})   # = the end at 0
        y, out_sr, _, millis = worker._process(request, self.x, SR)
        calls = []
        real = worker._process
        with mock.patch.object(worker, "_process", lambda *a, **k: calls.append(1) or real(*a, **k)):
            lines = worker.quality_ends(request, self.x, SR, done=(y, out_sr, millis))
        self.assertEqual(len(calls), 1)                                       # only the end at 1
        self.assertTrue(lines[0].startswith("one (less -> more): level"), lines)


if __name__ == "__main__":
    unittest.main()
