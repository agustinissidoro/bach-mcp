"""The listen test of a batch (listen 0) renders options 2 .. on the runner's helper workers at the same time
as option 1 (runner._listen_at_once), not one after another; every failing or silent option still comes back
in one refusal, and commit places the helpers' renders instead of rendering them again.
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

from bach_mcp.audio_processing.runner import ProcessRunner  # noqa: E402
from bach_mcp.tools.buffer_process_tools import register_buffer_process_tools, serve_runner  # noqa: E402
from bach_mcp.tools.playground import prepare  # noqa: E402
from bach_mcp.tools.session import Target, serve_targets  # noqa: E402
from test_buffer_process import FakeMCP, MaxLike, Memory  # noqa: E402
from test_options_table import PARAMS  # noqa: E402
from test_plans import TWO_PLANS  # noqa: E402

# the second plan does what it is told by the real source (4800 frames; the test sound is two seconds)
RECIPE = """# Two plans; the second one {what} on the real sound only.
import numpy as np

def low(x, sr, p):
    return np.full((4800, 2), 0.2, dtype=np.float32)

def high(x, sr, p):
    if len(x) < 10000:
        {real}
    return np.full((4800, 2), 0.6, dtype=np.float32)

def process(x, sr, p):
    return {{"loud flip": low, "soft still": high}}[p["plan"]](x, sr, p)
"""
GOOD = RECIPE.format(what="is as on the test sound", real="pass")
FAILS = RECIPE.format(what="fails", real='raise ValueError("only on the real sound")')
SILENT = RECIPE.format(what="is silent", real="return np.zeros((4800, 2), dtype=np.float32)")


class ListenAtOnce(Memory):
    def setUp(self):
        patch = mock.patch.dict(os.environ, {"BACH_MCP_LEVEL_MATCH": "0", "BACH_MCP_WORKERS": "3"})
        patch.start()
        self.addCleanup(patch.stop)
        if ProcessRunner._slot_count() < 2:
            self.skipTest("one worker on this machine: the options render one after another")
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.root = prepare(self.folder)
        self.said = []
        self.runner = ProcessRunner(lambda *a: self.said.append([str(v) for v in a]), lambda: self.root,
                                    models={}, settle=0.01, timeout=60)
        self.addCleanup(self.runner.close)
        self.asked = []
        ask = self.runner._ask

        def recorded(instance, request, guard=None):
            self.asked.append((instance.helper, next(iter(request))))
            return ask(instance, request, guard)
        self.runner._ask = recorded
        self.mcp, self.bridge = FakeMCP(), MaxLike(self.runner)
        self.addCleanup(self.bridge.close)
        register_buffer_process_tools(self.mcp, self.bridge)
        source, buf = self.memory(frames=4800, channels=2)
        buf.array[:] = 0.5
        self.target = "t" + os.urandom(5).hex()
        self.cleanup_set(self.target)
        self.runner.set_source("amp", source)
        self.runner.set_target("amp", self.target)
        self.runner.set_setting("amp", "variations", ["2"])
        self.runner.set_setting("amp", "plans", ["3"])   # plans on (the default is 1)
        serve_runner(self.runner)
        self.addCleanup(serve_runner, None)
        self.addCleanup(serve_targets, None)
        serve_targets(lambda: Target("amp", "buffer", self.root))

    def send(self, code):
        return self.mcp.tools["send_buffer_process"](code, json.dumps(PARAMS), plans=json.dumps(TWO_PLANS))

    def test_option_two_on_a_helper_and_placed_not_rendered_again(self):
        result = self.send(GOOD)
        self.assertTrue(result.startswith("OK."), result)
        self.assertIn("at the same time on", result)
        self.assertIn("1 loud flip, 2 soft still", result)
        self.assertIn((True, "explore"), self.asked)          # option 2: a helper's
        self.assertIn((False, "listen"), self.asked)          # the test sound and option 1: the instance's own
        self.asked.clear()
        self.assertTrue(self.runner.load("amp", keep_listen=True).get("ok"))
        self.assertTrue(self.runner.commit("amp"))
        for _ in range(600):
            if any(s[1:2] == ["processed"] for s in self.said):
                break
            time.sleep(0.05)
        self.assertIn(["amp", "processed_variations", "2"], self.said)
        self.assertIn((True, "place"), self.asked)
        self.assertNotIn((True, "explore"), self.asked)       # nothing rendered again
        self.assertNotIn((False, "run"), self.asked)
        from bach_mcp.utilities.shmbuffer import ShmBuffer
        self.assertAlmostEqual(float(ShmBuffer(self.target + ".1").array[0, 0]), 0.2, places=4)
        self.assertAlmostEqual(float(ShmBuffer(self.target + ".2").array[0, 0]), 0.6, places=4)

    def test_one_option_per_plan_before_ok_the_rest_after_load(self):
        """4 options of 2 plans: options 1-2 rendered before OK, 3-4 (the plans again) only after the load."""
        self.runner.set_setting("amp", "variations", ["4"])
        self.runner.set_setting("amp", "plans", ["2"])
        result = self.send(GOOD)
        self.assertTrue(result.startswith("OK."), result)
        self.assertIn("options 3 .. 4: these plans again", result)
        self.assertEqual(sum(1 for helper, kind in self.asked if helper and kind == "explore"), 1)
        self.asked.clear()
        self.assertTrue(self.runner.load("amp", keep_listen=True).get("ok"))
        self.assertTrue(self.runner.commit("amp"))
        for _ in range(600):
            if any(s[1:2] == ["processed"] for s in self.said):
                break
            time.sleep(0.05)
        self.assertIn(["amp", "processed_variations", "4"], self.said)
        self.assertIn((True, "place"), self.asked)

    def test_an_option_that_fails_on_the_helper_is_refused(self):
        result = self.send(FAILS)
        self.assertTrue(result.startswith("ERROR"), result)
        self.assertIn("option 2 (plan 'soft still') fails", result)
        self.assertIn("only on the real sound", result)
        self.assertFalse(self.runner.has_listened("amp"))

    def test_after_a_refusal_only_the_changed_function_is_sent(self):
        result = self.send(FAILS)
        self.assertTrue(result.startswith("ERROR"), result)
        self.assertIn("ONLY the functions you change", result)
        fixed = "def high(x, sr, p):\n    return np.full((4800, 2), 0.6, dtype=np.float32)\n"
        result = self.mcp.tools["send_buffer_process"](fixed, None, plans=json.dumps(TWO_PLANS))
        self.assertTrue(result.startswith("OK."), result)
        self.assertIn("Taken into the last file you sent: replaced high", result)
        with open(os.path.join(self.root, "recipes", "amp.py"), encoding="utf-8") as f:
            saved = f.read()
        self.assertTrue(saved.startswith("# Two plans"), saved)
        self.assertIn("def low(", saved)
        self.assertNotIn("only on the real sound\")", saved)

    def test_params_of_the_plans_step_kept_for_the_file(self):
        step = self.mcp.tools["send_buffer_process"]("", json.dumps(PARAMS), plans=json.dumps(TWO_PLANS))
        self.assertTrue(step.startswith("PLANS OK"), step)
        self.assertIn("params", step.split("are kept")[0])
        result = self.mcp.tools["send_buffer_process"](GOOD)
        self.assertTrue(result.startswith("OK."), result)
        for param in PARAMS:
            self.assertIn(param, result.split("Parameters")[1].splitlines()[0])

    def test_a_resend_without_its_description_keeps_the_last_one(self):
        result = self.send(FAILS)
        self.assertTrue(result.startswith("ERROR"), result)
        whole = GOOD.split("\n", 1)[1]                                        # the file, its first line left out
        result = self.send(whole)
        self.assertTrue(result.startswith("OK."), result)
        self.assertIn("kept its description line", result)
        with open(os.path.join(self.root, "recipes", "amp.py"), encoding="utf-8") as f:
            self.assertTrue(f.read().startswith("# Two plans"))

    def test_an_option_silent_on_the_helper_is_refused(self):
        result = self.send(SILENT)
        self.assertTrue(result.startswith("ERROR"), result)
        self.assertIn("option 2 (plan 'soft still') is silent on the real sound", result)


if __name__ == "__main__":
    unittest.main()
