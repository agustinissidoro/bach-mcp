"""The options of a run side by side (options_table, worker.plans_check): with plans, the listen test
renders every option, measures them in a table the model reads, and Max gets those very renders.
Run: python -m unittest discover -s py/tests"""

import json
import os
os.environ.setdefault("BACH_MCP_OUTPUT_LUFS", "off")
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing"))

import numpy as np  # noqa: E402

from bach_mcp.audio_processing import options_table as T  # noqa: E402
from bach_mcp.audio_processing.runner import ProcessRunner  # noqa: E402
from bach_mcp.tools.buffer_process_tools import register_buffer_process_tools, serve_runner  # noqa: E402
from bach_mcp.tools.playground import prepare  # noqa: E402
from bach_mcp.tools.session import Target, serve_targets  # noqa: E402
from test_buffer_process import FakeMCP, MaxLike, Memory  # noqa: E402
from test_plans import TWO_PLANS  # noqa: E402

SR = 48000


def tone(hz, seconds=2.0, fade=None):
    t = np.arange(int(SR * seconds)) / SR
    y = 0.3 * np.sin(2 * np.pi * hz * t)
    if fade == "out":
        y *= np.linspace(1, 0, len(t)) ** 3
    elif fade == "in":
        y *= np.linspace(0, 1, len(t)) ** 3
    return np.stack([y, y], axis=1).astype(np.float32)


def noise(seconds=2.0, seed=0):
    return (0.2 * np.random.default_rng(seed).standard_normal((int(SR * seconds), 2))).astype(np.float32)


class MeasureTests(unittest.TestCase):
    def test_a_tone_has_its_register(self):
        m = T.measure(tone(440.0), SR)
        self.assertIsNotNone(m["register"])
        self.assertLess(abs(m["register"] - 6900), 50)     # A 440 Hz = 6900 midicents
        self.assertEqual(m["shape"], "steady")

    def test_noise_has_none(self):
        m = T.measure(noise(), SR)
        self.assertIsNone(m["register"])
        self.assertGreater(m["noise"], 0.25)

    def test_shapes(self):
        self.assertEqual(T.measure(tone(440.0, fade="out"), SR)["shape"], "dies away")
        self.assertEqual(T.measure(tone(440.0, fade="in"), SR)["shape"], "builds")

    def test_silence(self):
        self.assertTrue(T.measure(np.zeros((SR, 2), np.float32), SR)["silent"])


class LineTests(unittest.TestCase):
    def test_rows_by_plan_and_alike_said(self):
        rows = [(1, "high bell", T.measure(tone(880.0), SR)), (2, "low drone", T.measure(tone(110.0, fade="out"), SR)),
                (3, "glass", T.measure(tone(890.0), SR))]
        said = T.line(rows)
        self.assertIn("1 high bell:", said)
        self.assertIn("2 low drone:", said)
        self.assertRegex(said, r"1 high bell: .*register 81\d\d")   # 880 Hz: A6, 8100 midicents
        self.assertIn("alike pairs: 1 (high bell) and 3 (glass)", said)
        self.assertNotIn("register", said.split("alike in every option")[1].split(".")[0] if "alike in every option" in said else "")
        self.assertIn("mono", said)

    def test_alike_everywhere(self):
        rows = [(k, None, T.measure(tone(440.0 * (1 + 0.01 * k)), SR)) for k in (1, 2, 3)]
        self.assertIn("alike in every option: register, brightness, density, time", T.line(rows))

    def test_skipped_and_silent(self):
        rows = [(1, "a", T.measure(tone(440.0), SR)), (2, "b", T.measure(np.zeros((SR, 2), np.float32), SR))]
        said = T.line(rows, skipped=3)
        self.assertIn("3 more not rendered here", said)
        self.assertIn("silent: option 2", said)


COUNTED = """# Says how many times it ran, by plan.
import numpy as np
CALLS = [0]

def low(x, sr, p):
    CALLS[0] += 1
    return np.full((4800, 2), CALLS[0] / 100.0, dtype=np.float32)

def high(x, sr, p):
    CALLS[0] += 1
    return np.full((4800, 2), 0.5 + CALLS[0] / 100.0, dtype=np.float32)

def process(x, sr, p):
    return {"loud flip": low, "soft still": high}[p["plan"]](x, sr, p)
"""
PARAMS = {"gain_db": {"type": "slider", "range": [-24, 6], "value": -6, "unit": "dB"}}


class ListenRendersEveryPlan(Memory):
    def setUp(self):
        patch = mock.patch.dict(os.environ, {"BACH_MCP_LEVEL_MATCH": "0"})
        patch.start()
        self.addCleanup(patch.stop)
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.root = prepare(self.folder)
        self.said = []
        self.runner = ProcessRunner(lambda *a: self.said.append([str(v) for v in a]), lambda: self.root,
                                    models={}, settle=0.01, timeout=60)
        self.addCleanup(self.runner.close)
        self.mcp, self.bridge = FakeMCP(), MaxLike(self.runner)
        self.addCleanup(self.bridge.close)
        register_buffer_process_tools(self.mcp, self.bridge)
        source, buf = self.memory(frames=4800, channels=2)
        buf.array[:] = 0.5
        self.target = "t" + os.urandom(5).hex()
        self.addCleanup(self.gone, self.target)
        self.runner.set_source("amp", source)
        self.runner.set_target("amp", self.target)
        self.runner.set_setting("amp", "variations", ["2"])
        self.runner.set_setting("amp", "plans", ["3"])   # plans on (the default is 1)
        self.runner.set_setting("amp", "listen", ["1"])   # the full listen test: the options table
        serve_runner(self.runner)
        self.addCleanup(serve_runner, None)
        self.addCleanup(serve_targets, None)
        serve_targets(lambda: Target("amp", "buffer", self.root))

    def gone(self, name):
        import _posixshmem
        for shm in (name, name + ".1", name + ".2"):
            try:
                _posixshmem.shm_unlink("/bachmcp." + shm)
            except FileNotFoundError:
                pass

    def test_the_table_and_the_same_renders_in_max(self):
        result = self.mcp.tools["send_buffer_process"](COUNTED, json.dumps(PARAMS), plans=json.dumps(TWO_PLANS))
        self.assertTrue(result.startswith("OK."), result)
        self.assertIn("Options (rendered here, one per plan", result)
        self.assertIn("1 loud flip:", result)
        self.assertIn("2 soft still:", result)
        self.assertIn("none is rendered again", result)
        self.assertTrue(self.runner.has_listened("amp"))
        self.assertTrue(self.runner.load("amp", keep_listen=True).get("ok"))
        self.assertTrue(self.runner.commit("amp"))
        for _ in range(600):
            if any(s[1:2] == ["processed"] for s in self.said):
                break
            time.sleep(0.05)
        self.assertIn(["amp", "processed_variations", "2"], self.said)
        from bach_mcp.utilities.shmbuffer import ShmBuffer
        one = float(ShmBuffer(self.target + ".1").array[0, 0])
        two = float(ShmBuffer(self.target + ".2").array[0, 0])
        # option 2 is the listen test's own render, made right after option 1 in the same worker (a render
        # again, here or on a helper, would count otherwise)
        self.assertAlmostEqual(two - 0.5, one + 0.01, places=4)


if __name__ == "__main__":
    unittest.main()
