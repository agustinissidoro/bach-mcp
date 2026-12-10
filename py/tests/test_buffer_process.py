"""Tests for offline audio: send_buffer_process (buffer_process_tools.py), the worker and the hub's runner
(audio_processing/). Run: python -m unittest discover -s py/tests"""

import json
import os
os.environ.setdefault("BACH_MCP_OUTPUT_LUFS", "off")   # exact samples here; the output loudness: test_engines.OutputLevelTest
os.environ["BACHMCP_PLUGIN_SCAN"] = "off"   # a hub in a test never scans the real plugins
import shutil
import sys
import tempfile
import threading
import time
import unittest
import uuid
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np  # noqa: E402
from bach_mcp.audio_processing import recipe_spec  # noqa: E402

from bach_mcp.audio_processing.runner import ProcessRunner, value  # noqa: E402
from bach_mcp.audio_processing.settings import VARIATIONS  # noqa: E402
from bach_mcp.bridge.protocol import line, words  # noqa: E402
from bach_mcp.prompt.modes import MODE_TOOLS, TYPE_MODE, split_prefix  # noqa: E402
from bach_mcp.tools.playground import prepare  # noqa: E402
from bach_mcp.tools.buffer_process_tools import register_buffer_process_tools, run_check, serve_runner, static_check  # noqa: E402
from bach_mcp.tools.session import Target, serve_targets  # noqa: E402
from bach_mcp.utilities import scratch  # noqa: E402
from bach_mcp.utilities.shmbuffer import NoShmBuffer, PShmBuffer, ShmBuffer  # noqa: E402

GAIN = """# Changes the level and flips the channels.
import numpy as np
import audio_core as ac

def process(x, sr, p):
    y = x[:, ::-1] * ac.db(p["gain_db"])
    return y
"""
GAIN_PARAMS = {"gain_db": {"type": "slider", "range": [-24, 6], "value": -6, "unit": "dB"}}

SPECTRAL = """# Keeps only the strongest partials of every frame.
import audio_treat as at

def process(x, sr, p):
    return at.spectral_gate(x, sr, threshold_db=3.0 + 12.0 * (1.0 - p["keep"]), keep="peaks")
"""
SPECTRAL_PARAMS = {"keep": {"type": "slider", "range": [0.01, 1], "value": 0.1}}


def shm_name():
    return "t" + uuid.uuid4().hex[:10]


class FakeMCP:
    def __init__(self):
        self.tools = {}

    def tool(self):
        def register(fn):
            self.tools[fn.__name__] = fn
            return fn
        return register


class FakeBridge:
    def __init__(self):
        self.sent = []

    def flush(self):
        pass

    def send(self, text):
        self.sent.append(text)
        return True

    def receive(self, timeout_seconds=10.0):
        return None


class MaxLike(FakeBridge):
    """The patch and its [bachmcp.python]: the runner looks for listen requests itself, as max_runner's
    watch does (runner.answer_listens); the patch only receives what the server sends."""

    def __init__(self, runner, names=("amp",)):
        super().__init__()
        self.runner, self.names, self.watching = runner, list(names), True
        self.thread = threading.Thread(target=self._watch, daemon=True)
        self.thread.start()

    def _watch(self):
        while self.watching:
            for name in self.names:
                self.runner.answer_listens(name)
            time.sleep(0.02)

    def close(self):
        self.watching = False
        self.thread.join(5)

    def verbs(self):
        return [words(s)[1] for s in self.sent]


class ModeTests(unittest.TestCase):
    def test_process_has_its_own_mode_and_tool(self):
        self.assertEqual(TYPE_MODE["buffer"], "buffer")
        self.assertEqual(MODE_TOOLS["buffer"], ("send_buffer_process", "freesound"))
        for mode in ("score", "algo", "gen"):
            self.assertNotIn("send_buffer_process", MODE_TOOLS[mode])
        self.assertEqual(split_prefix("/buffer a reverb"), ("buffer", "a reverb"))

    def test_panel_values(self):
        self.assertEqual(value(["0.5"]), 0.5)
        self.assertEqual(value(["3"]), 3)
        self.assertEqual(value(["up"]), "up")
        self.assertEqual(value(["1", "2.5"]), [1, 2.5])


class StaticTests(unittest.TestCase):
    def refused(self, code, saying, declared=()):
        found = static_check(code, set(declared))
        self.assertFalse(found["ok"], code)
        self.assertIn(saying, found["error"])
        return found

    def test_a_keyword_a_library_call_does_not_take_is_refused(self):
        head = "# x\nimport numpy as np\nimport audio_compose\nimport audio_engines as ae\ndef process(x, sr, p):\n"
        found = self.refused(head + "    s = audio_compose.source(x, sr)\n    return s.cross(s, mode=\"partials\")\n",
                             "s.cross() takes no argument mode")
        self.assertIn("detail_ms", found["error"])
        self.refused(head + "    return ae.grains(x, sr, 1000, sise=3)\n", "ae.grains() takes no argument sise")
        fine = (head + "    s = audio_compose.source(x, sr)\n    e = np.linspace(0, 1, num=5)\n"
                "    return s.cross(s, detail_ms=0.4).morph(s, method=\"frames\")\n")
        self.assertTrue(static_check(fine, set())["ok"], static_check(fine, set()))

    def test_an_except_that_only_passes_is_refused(self):
        hidden = ("# x\nimport audio_treat as at\ndef process(x, sr, p):\n    try:\n"
                  "        x = at.match_spectrum(x, x, sr, 0.5)\n    except Exception:\n        pass\n    return x\n")
        found = self.refused(hidden, "hides the failure")
        self.assertEqual(found["line"], 6)
        handled = hidden.replace("        pass\n", "        x = at.blur(x, sr, 20)\n")
        self.assertTrue(static_check(handled, set())["ok"], static_check(handled, set()))

    def test_a_good_file(self):
        found = static_check(GAIN, {"gain_db"})
        self.assertTrue(found["ok"], found)
        self.assertEqual(found["description"], "Changes the level and flips the channels.")

    def test_what_is_refused(self):
        body = "def process(x, sr, p):\n    return x\n"
        self.refused(body, "opens with a # comment")
        self.refused("# x\ndef process(x, sr, p)\n    return x\n", "SyntaxError")
        self.refused("# x\ndef run(x, sr, p):\n    return x\n", "no top-level function process")
        self.refused("# x\ndef process(x, sr):\n    return x\n", "three arguments")
        self.refused("# x\nimport os\n" + body, "import os")
        self.refused("# x\nfrom subprocess import run\n" + body, "import subprocess")
        self.refused("# x\n" + body + "f = open('a')\n", "open is not allowed")
        self.refused("# x\n" + body + "k = ().__class__.__subclasses__()\n", "__subclasses__ is not allowed")
        found = self.refused("# x\ndef process(x, sr, p):\n    return x * p['gain']\n", "p['gain'] is read but not declared")
        self.assertEqual(found["line"], 3)
        self.refused("# x\ndef process(x, sr, q):\n    return x * q.get('mix', 1)\n", "q['mix']")

    def test_names_the_library_does_not_have(self):
        head = "# x\nimport audio_treat as at\nimport audio_core as ac\ndef process(x, sr, p):\n    return "
        for call, saying in (("at.gain(x, 6)", "audio_treat has no gain: it is a method of a Sound (s.gain(...)"),
                             ("at.normalize(x, -1)", "audio_treat has no normalize: it is audio_core's (ac.normalize)"),
                             ("ac.stretch(x, sr, 2.0)", "audio_core has no stretch: it is audio_treat's (at.stretch)"),
                             ("at.granulat(x, sr, 100)", "audio_treat has no granulat (did you mean ae.grains")):
            self.assertEqual(self.refused(head + call + "\n", saying)["line"], 5)
        self.refused("# x\nfrom audio_treat import slice\ndef process(x, sr, p):\n    return x\n",
                     "audio_treat has no slice: it is a method of a Sound")
        self.assertTrue(static_check(head + "ac.fade(at.stretch(x, sr, 2.0), sr, 5, 5) * ac.db(-3)\n", set())["ok"])


class CheckTests(unittest.TestCase):
    def check(self, code, params=None):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "x.py")
            with open(path, "w", encoding="utf-8") as f:
                f.write(code)
            declared = os.path.join(folder, "x.json")
            with open(declared, "w", encoding="utf-8") as f:
                json.dump(params or {}, f)
            return run_check(path, declared)

    def test_it_runs_at_values_and_slider_edges(self):
        result = self.check(GAIN, GAIN_PARAMS)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["runs"], 3)
        self.assertEqual((result["frames"], result["channels"], result["sr"]), (96000, 2, 48000.0))

    def test_spectral_and_libraries(self):
        self.assertTrue(self.check(SPECTRAL, SPECTRAL_PARAMS)["ok"])
        board = ("# A plate.\nimport pedalboard\n\ndef process(x, sr, p):\n"
                 "    return pedalboard.Pedalboard([pedalboard.Reverb(room_size=p['size'])])(x.T.copy(), sr).T\n")
        self.assertTrue(self.check(board, {"size": {"type": "slider", "range": [0, 1], "value": 0.5}})["ok"])

    def test_errors_carry_the_line(self):
        result = self.check("# x\nimport numpy as np\n\ndef process(x, sr, p):\n    return np.zeros((10, 2)) / undefined\n")
        self.assertFalse(result["ok"])
        self.assertIn("NameError", result["error"])
        self.assertEqual(result["line"], 5)

    def test_what_is_not_samples(self):
        self.assertIn("None", self.check("# x\ndef process(x, sr, p):\n    pass\n")["error"])
        self.assertIn("transpose", self.check("# x\ndef process(x, sr, p):\n    return x.T\n")["error"])
        result = self.check("# x\nimport numpy as np\ndef process(x, sr, p):\n    return x * np.inf\n")
        self.assertIn("NaN or infinite", result["error"])
        edge = self.check("# x\ndef process(x, sr, p):\n    return x / p['d']\n",
                          {"d": {"type": "slider", "range": [0, 1], "value": 0.5}})
        self.assertFalse(edge["ok"])
        self.assertIn("with d = 0", edge["error"])

    def test_warnings(self):
        result = self.check("# x\ndef process(x, sr, p):\n    return x * 0\n")
        self.assertTrue(result["ok"])
        self.assertIn("silent", result["warnings"][0])

    def test_prints_do_not_break_the_answer(self):
        self.assertTrue(self.check("# x\nprint('hello')\ndef process(x, sr, p):\n    print(x.shape)\n    return x\n")["ok"])


PLAN_WORDS = [("struck plate", "granular cloud", "high", "rises"), ("wooden log", "spectral freeze", "low", "falls"),
              ("glass tap", "resonator bank", "middle", "pulses"), ("drum skin", "time stretch", "very low", "swells"),
              ("paper rustle", "mosaic pieces", "very high", "scatters"), ("water drop", "morph into tone", "sub", "fades"),
              ("bowed wire", "cross synthesis", "upper middle", "stutters")]


def planned(code, n):
    """A test file made into n plans that make the same sound (the options then differ only as the file
    makes them): its process renamed, a new one reading p["plan"]; and the plans, as text unlike."""
    names = [f"plan {i + 1}" for i in range(n)]
    plans = [{"name": name, "idea": f"idea {words[0]} {words[1]}", "description": f"heard {words[0]}",
              "chain": {"all": []},
              "layers": {"all": dict(zip(("material", "technique", "register", "time"), words))}}
             for name, words in zip(names, PLAN_WORDS)]
    code = code.replace("def process(", "def _made(") + (
        f"\n\ndef process(x, sr, p):\n    assert p['plan'] in {tuple(names)!r}\n    return _made(x, sr, p)\n")
    return code, plans


class Memory(unittest.TestCase):
    def doCleanups(self):
        """The runner's files outside the test's playground (the page's overviews in the scratch folder), gone too."""
        root = getattr(self, "root", None)
        folder = scratch.folder(root) if root else ""   # before the playground is removed (realpath)
        result = super().doCleanups()
        if folder:
            shutil.rmtree(os.path.join(folder, "overview"), ignore_errors=True)
            try:
                os.rmdir(folder)   # only when nothing else of the test is left in it
            except OSError:
                pass
        return result

    def memory(self, frames=4800, channels=2, sr=48000.0):
        name = shm_name()
        buf = ShmBuffer.create(name, frames, channels, sr)
        self.addCleanup(buf.unlink)
        return name, buf

    def cleanup_name(self, name):
        def gone():
            try:
                ShmBuffer(name).unlink()
            except NoShmBuffer:
                pass
        self.addCleanup(gone)

    def cleanup_set(self, name):
        """A target: the pshmbuffer's members, then its index."""
        def gone():
            try:
                PShmBuffer(name).clear()
            except NoShmBuffer:
                pass
            self.cleanup_name_now(name)
        self.addCleanup(gone)

    @staticmethod
    def cleanup_name_now(name):
        import _posixshmem
        try:
            _posixshmem.shm_unlink("/bachmcp." + name)
        except FileNotFoundError:
            pass


def first_of(target, n=1):
    """Memory n of the target pshmbuffer (one run: 1)."""
    poly = PShmBuffer(target)
    return poly[n]


class RunnerTests(Memory):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.root = prepare(self.folder)
        self.said = []
        self.done = threading.Event()
        self.runner = ProcessRunner(self.say, lambda: self.root, settle=0.01, timeout=60)
        self.addCleanup(self.runner.close)

    def say(self, *said):
        self.said.append(line(*said))
        if said[1] in ("processed", "process_error", "process_stopped"):
            self.done.set()

    def write(self, name, code, params):
        with open(os.path.join(self.root, "recipes", f"{name}.py"), "w", encoding="utf-8") as f:
            f.write(code)
        with open(os.path.join(self.root, "recipes", f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump({"description": "x", "params": params}, f)

    def wait(self):
        self.assertTrue(self.done.wait(30), self.said)
        self.done.clear()
        return self.said[-1]

    def test_source_to_target(self):
        source, buf = self.memory()
        buf.array[:, 0] = 0.5
        buf.array[:, 1] = 0.25
        target = shm_name()
        self.cleanup_set(target)
        self.write("amp", GAIN, GAIN_PARAMS)
        self.runner.set_source("amp", source)
        self.runner.set_target("amp", target)
        self.runner.run("amp")
        last = self.wait()
        self.assertEqual(words(last)[:2], ["amp", "processed"], self.said)
        self.assertEqual(words(last)[3:], ["4800", "2", "48000.0"])
        self.assertEqual(len(PShmBuffer(target)), VARIATIONS)  # the target is always a set: a run, its options
        self.assertIn(f"amp processed_variations {VARIATIONS}", self.said)
        np.testing.assert_allclose(first_of(target).array[0], [0.25 * 10 ** (-6 / 20), 0.5 * 10 ** (-6 / 20)], rtol=1e-5)
        self.assertIn("amp processing", self.said)

        self.runner.set_param("amp", "gain_db", ["0"])  # auto_dump 0 (the default): kept, nothing run
        time.sleep(0.2)
        self.assertFalse(self.runner._get("amp").wanted)
        self.runner.set_auto("amp", True)
        self.runner.set_param("amp", "gain_db", ["0"])  # auto_dump 1: a panel change runs it again
        self.wait()
        np.testing.assert_allclose(first_of(target).array[0], [0.25, 0.5], rtol=1e-6)

    def test_a_changed_length_resizes_the_target(self):
        source, buf = self.memory(frames=1000, channels=1)
        target = shm_name()
        self.cleanup_set(target)
        PShmBuffer.create(target).append(frames=10, channels=1)
        self.write("x", "# x\nimport numpy as np\ndef process(x, sr, p):\n    return np.ones((3000, 2)) * 0.1, 22050\n", {})
        self.runner.set_source("x", source)
        self.runner.set_target("x", target)
        self.runner.run("x")
        self.assertIn("processed", self.wait())
        out = first_of(target)
        self.assertEqual((out.frames, out.channels, out.sr), (3000, 2, 22050.0))

    def test_the_default_target_is_the_instance_name(self):
        source, _ = self.memory(frames=100, channels=1)
        name = shm_name()                                        # an instance named like a fresh memory
        self.cleanup_set(name)
        self.write(name, GAIN, GAIN_PARAMS)
        self.runner.set_source(name, source)                     # no set_target: [bachmcp.pshmbuffer~ <name>]
        self.runner.run(name)
        self.assertIn("processed", self.wait())
        self.assertEqual((len(PShmBuffer(name)), first_of(name).frames), (VARIATIONS, 100))

    def test_a_plain_target_holds_one_sound(self):
        source, _ = self.memory(frames=100, channels=1)
        target, _ = self.memory(frames=10, channels=1)  # a bachmcp.shmbuffer~ as the target
        self.write("amp", GAIN, GAIN_PARAMS)
        self.runner.set_source("amp", source)
        self.runner.set_target("amp", target)
        self.assertIsNone(self.runner.set_setting("amp", "variations", ["4"]))
        self.runner.set_setting("amp", "plans", ["3"])   # plans on (the default is 1)
        self.runner.run("amp")
        self.assertIn("processed", self.wait())
        self.assertFalse(any("processed_variations" in str(w) for w in self.said))   # one option: one sound
        self.assertEqual(ShmBuffer(target).frames, 100)
        with self.assertRaises(NoShmBuffer):
            PShmBuffer(target)                           # kept a plain memory

    def test_one_run_after_variations_leaves_one_memory(self):
        source, _ = self.memory(frames=100, channels=1)
        target = shm_name()
        self.cleanup_set(target)
        self.write("amp", GAIN, GAIN_PARAMS)
        self.runner.set_source("amp", source)
        self.runner.set_target("amp", target)
        self.assertIsNone(self.runner.set_setting("amp", "variations", ["3"]))
        self.runner.set_setting("amp", "plans", ["3"])   # plans on (the default is 1)
        self.runner.run("amp")
        self.assertIn("processed", self.wait())
        self.assertEqual(len(PShmBuffer(target)), 3)
        self.assertIsNone(self.runner.set_setting("amp", "variations", ["1"]))
        self.runner.run("amp")
        self.assertIn("processed", self.wait())
        self.assertEqual(len(PShmBuffer(target)), 1)

    def test_errors_and_missing_things(self):
        self.runner.run("none")
        self.assertIn("no recipes/none.py yet", self.wait())
        source, _ = self.memory()
        target = shm_name()
        self.cleanup_set(target)
        self.write("bad", "# x\ndef process(x, sr, p):\n    return 1 / 0\n", {})
        self.runner.set_source("bad", source)
        self.runner.set_target("bad", target)
        self.runner.run("bad")
        self.assertIn("process_error \"line 3: ZeroDivisionError", self.wait())
        self.write("bad", "# x\ndef process(x, sr, p):\n    return x\n", {})  # edited: the worker loads it again
        os.utime(os.path.join(self.root, "recipes", "bad.py"), (time.time() + 5, time.time() + 5))
        self.runner.run("bad")
        self.assertIn("processed", self.wait())

    def test_no_source_gives_no_frames(self):
        target = shm_name()
        self.cleanup_set(target)
        self.write("gen", "# x\nimport numpy as np\ndef process(x, sr, p):\n    return np.full((len(x) + 100, 1), 0.1)\n", {})
        self.runner.set_source("gen", shm_name())
        self.runner.set_target("gen", target)
        self.runner.run("gen")
        self.assertIn("processed", self.wait())
        self.assertTrue(any("got 0 frames" in s for s in self.said), self.said)

    def test_stop_ends_a_run(self):
        source, _ = self.memory()
        self.write("slow", "# x\nimport time\ndef process(x, sr, p):\n    time.sleep(30)\n    return x\n", {})
        self.runner.set_source("slow", source)
        self.runner.run("slow")
        deadline = time.time() + 10
        while "slow processing" not in self.said and time.time() < deadline:
            time.sleep(0.01)
        time.sleep(0.3)
        self.runner.stop("slow")
        self.assertEqual(self.wait(), "slow process_stopped")


class ToolTests(Memory):
    """send_buffer_process with the runner as Max's (MaxLike: the patch calls listen on it)."""

    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.root = prepare(self.folder)
        self.said = []
        self.processed = threading.Event()
        self.runner = ProcessRunner(self.say, lambda: self.root, models={}, settle=0.01, timeout=60)
        self.addCleanup(self.runner.close)
        self.mcp, self.bridge = FakeMCP(), MaxLike(self.runner)
        self.addCleanup(self.bridge.close)
        register_buffer_process_tools(self.mcp, self.bridge)
        self.source, buf = self.memory(frames=4800, channels=1)
        buf.array[:, 0] = 0.5
        self.target = shm_name()
        self.cleanup_set(self.target)
        self.runner.set_source("amp", self.source)
        self.runner.set_target("amp", self.target)
        self.runner.set_setting("amp", "variations", ["1"])   # one option: no plans needed (test_plans has them)
        self.runner.set_setting("amp", "listen", ["1"])       # the full listen test: its measures are tested here
        serve_runner(self.runner)
        self.addCleanup(serve_runner, None)
        self.addCleanup(serve_targets, None)

    def say(self, *said):
        self.said.append(line(*said))
        if said[1] in ("processed", "process_error"):
            self.processed.set()

    def send(self, code, params=None, instance_type="buffer", plans=None):
        serve_targets(lambda: Target("amp", instance_type, self.root))
        if plans:
            code, plans = planned(code, plans)
            return self.mcp.tools["send_buffer_process"](code, params, plans=plans)
        return self.mcp.tools["send_buffer_process"](code, params)

    def commit(self):
        """What the patch does on load_buffer_process, as max_runner takes it: load (keeping the listened
        sound), then buffer_process_run, which commits it."""
        self.processed.clear()
        self.assertTrue(self.runner.has_listened("amp"))
        self.assertTrue(self.runner.load("amp", keep_listen=self.runner.has_listened("amp")).get("ok"))
        committed = self.runner.commit("amp")
        self.assertTrue(self.processed.wait(30), self.said)
        return committed

    def test_the_listen_test_audits_each_effect(self):
        code = ("# Darkened, then finished in a room.\nimport audio_plugins as ap\nimport audio_engines as ae\n\n"
                "def process(x, sr, p):\n    y = ap.eq(x, sr, [{\"shape\": \"High Cut\", \"frequency\": p[\"hz\"]}])\n"
                "    return ae.finish(ap.space(y, sr, \"room\", wet=0.3), sr, glue=0.5)\n")
        result = self.send(code, json.dumps({"hz": {"type": "slider", "range": [200, 18000], "value": 800}}))
        self.assertTrue(result.startswith("OK."), result)
        self.assertIn("Effects (each switched off once", result)
        self.assertIn("eq (line 6)", result)
        self.assertIn("space (line 7)", result)

    def test_send_buffer_process_saves_loads_and_runs(self):
        self.assertIsNone(self.runner.set_setting("amp", "variations", [str(VARIATIONS)]))
        self.runner.set_setting("amp", "plans", ["3"])   # plans on (the default is 1)
        plans = recipe_spec.PLANS   # 3 plans for VARIATIONS options: the others are those plans again
        result = self.send(GAIN, json.dumps(GAIN_PARAMS), plans=plans)
        self.assertTrue(result.startswith("OK."), result)
        self.assertIn(f"{3 + plans - 1} runs", result)   # declared, both ends, each other plan
        with open(os.path.join(self.root, "recipes", "amp.json"), encoding="utf-8") as f:
            panel = json.load(f)
        self.assertEqual(panel["description"], "Changes the level and flips the channels.")
        self.assertEqual({k: v for k, v in panel["params"].items() if k != "plan"}, GAIN_PARAMS)
        self.assertEqual(panel["params"]["plan"]["options"], [f"plan {i + 1}" for i in range(plans)])
        self.assertEqual(self.bridge.verbs(), ["load_buffer_process"])
        self.assertEqual(self.bridge.sent[-1], "amp load_buffer_process amp.json")
        self.assertIn("Listen test on the real sound: 4800 frames, 2 ch", result)   # channels 2, the default
        self.assertIn("RESULT (not yet in Max)", result)
        self.assertIn("level rms", result)
        self.assertIn("Max plays this very sound as the first option", result)
        self.assertFalse(any(s.split()[1:2] == ["processed"] for s in self.said), self.said)  # nothing in the target
        with self.assertRaises(NoShmBuffer):                                              # until commit
            PShmBuffer(self.target)
        history = scratch.folder(os.path.join(self.root, "recipes"))
        self.assertFalse(os.path.exists(history), "the draft, request and answer are gone")

        self.assertTrue(self.commit())
        self.assertEqual(len(PShmBuffer(self.target)), VARIATIONS)
        np.testing.assert_allclose(first_of(self.target).array[:, 0], 0.5 * 10 ** (-6 / 20), rtol=1e-5)
        from bach_mcp.audio_processing import overview   # the chat page's look at each option, made after the commit too
        for k in range(1, VARIATIONS + 1):
            path = overview.path_of(scratch.folder(self.root), "amp", k)
            for _ in range(600):
                if os.path.exists(path):
                    break
                threading.Event().wait(0.05)
            self.assertIsNotNone(overview.read(path), f"overview of option {k}")

        self.send(SPECTRAL, SPECTRAL_PARAMS, plans=plans)  # the first version is kept
        self.assertEqual([f for f in os.listdir(os.path.join(self.root, "recipes")) if f.endswith(".py")], ["amp.py"])

    def test_one_send_per_prompt_and_the_panel_when_the_answer_ends(self):
        self.runner.set_goal("amp", "quieter")                       # the hub: a prompt starts
        result = self.send(GAIN, json.dumps(GAIN_PARAMS))
        self.assertTrue(result.startswith("OK."), result)
        self.assertIn("its panel appears when your answer ends", result)
        self.assertEqual(self.bridge.verbs(), [])                     # nothing reaches Max yet
        again = self.send(SPECTRAL, SPECTRAL_PARAMS)
        self.assertTrue(again.startswith("REFUSED"), again)
        with open(os.path.join(self.root, "recipes", "amp.py"), encoding="utf-8") as f:
            self.assertEqual(f.read(), GAIN.rstrip() + "\n")         # the first recipe stays
        self.assertTrue(self.runner.end_prompt("amp"))               # the hub then sends load_buffer_process
        self.assertFalse(self.runner.end_prompt("amp"))
        self.assertTrue(self.send(SPECTRAL, SPECTRAL_PARAMS).startswith("OK."))   # no prompt open: no limit
        self.assertEqual(self.bridge.verbs(), ["load_buffer_process"])

    def test_errors_do_not_use_up_the_send(self):
        self.runner.set_goal("amp", "quieter")
        self.assertTrue(self.send("def process(x, sr, p):\n    return x\n").startswith("ERROR"))
        self.assertTrue(self.send(GAIN, json.dumps(GAIN_PARAMS)).startswith("OK."))

    def test_the_listened_sound_is_not_rendered_again(self):
        patch = mock.patch.dict(os.environ, {"BACH_MCP_LEVEL_MATCH": "0", "BACH_MCP_WORKERS": "1"})   # options as made, in order
        patch.start()
        self.addCleanup(patch.stop)
        counted = ("# Says how many times it ran.\nimport numpy as np\nCALLS = [0]\n\ndef process(x, sr, p):\n"
                   "    CALLS[0] += 1\n    return np.full((100, 1), CALLS[0] / 100.0 * p['scale'], dtype=np.float32)\n")
        self.assertIsNone(self.runner.set_setting("amp", "variations", ["3"]))
        self.runner.set_setting("amp", "plans", ["3"])   # plans on (the default is 1)
        self.assertIsNone(self.runner.set_setting("amp", "explore", ["1"]))   # the listen test's options kept as made
        result = self.send(counted, {"scale": {"type": "slider", "range": [0.5, 1], "value": 1}}, plans=3)
        self.assertTrue(result.startswith("OK."), result)
        self.assertTrue(self.commit())
        # the draft ran 5 times on the test sound (declared, both ends, the 2 other plans), then on the source
        # as options 1, 2 and 3 (with plans the listen test renders every option, worker.plans_check): all
        # three are in the target as they were, none rendered again
        values = [round(float(first_of(self.target, n).array[0, 0]), 4) for n in (1, 2, 3)]
        self.assertEqual(values, [0.06, 0.07, 0.08])
        self.assertIn("amp processed_variations 3", self.said)

    def test_options_that_are_one_sound_are_said(self):
        self.assertIsNone(self.runner.set_setting("amp", "variations", ["2"]))
        self.runner.set_setting("amp", "plans", ["3"])   # plans on (the default is 1)
        result = self.send(GAIN, GAIN_PARAMS, plans=2)   # nothing in it changes with the variation or the plan
        self.assertIn('Options: option 2 (p["variation"] = 2) came out identical to option 1', result)
        noise = ("# Noise, its own in each option.\nimport numpy as np\nimport audio_compose\n\ndef process(x, sr, p):\n"
                 "    return audio_compose.rng(p).uniform(-0.1, 0.1, (len(x), 1)).astype(np.float32)\n")
        varied = self.send(noise, plans=2)
        self.assertNotIn("identical", varied)
        self.assertNotIn("nearly option 1", varied)   # with a database's CLAP: only how far apart they sound

    def test_the_recipe_s_seed_is_the_listen_s_and_max_s(self):
        patch = mock.patch.dict(os.environ, {"BACH_MCP_LEVEL_MATCH": "0", "BACH_MCP_WORKERS": "1"})   # options as made, in order
        patch.start()
        self.addCleanup(patch.stop)
        drawn = ("# One number of its chances.\nimport numpy as np\nimport audio_compose\n\ndef process(x, sr, p):\n"
                 "    return np.full((100, 1), audio_compose.rng(p).uniform(0, 0.5), dtype=np.float32)\n")
        self.assertIsNone(self.runner.set_setting("amp", "variations", ["2"]))
        self.runner.set_setting("amp", "plans", ["3"])   # plans on (the default is 1)
        self.assertIsNone(self.runner.set_setting("amp", "explore", ["1"]))   # options in their order, not chosen
        self.assertTrue(self.send(drawn, plans=2).startswith("OK."))
        panel = os.path.join(self.root, "recipes", "amp.json")
        with open(panel, encoding="utf-8") as f:
            seed = json.load(f)["seed"]
        self.assertTrue(self.commit())   # both options are the listen test's own renders
        expected = [np.random.default_rng([seed, 0, v]).uniform(0, 0.5) for v in (1, 2)]
        listened = [float(first_of(self.target, n).array[0, 0]) for n in (1, 2)]
        np.testing.assert_allclose(listened, expected, rtol=1e-6)
        self.processed.clear()
        self.runner.run("amp")           # rendered again by Max's runner, from the .json's seed: the same sounds
        self.assertTrue(self.processed.wait(30), self.said)
        np.testing.assert_allclose([float(first_of(self.target, n).array[0, 0]) for n in (1, 2)], listened, rtol=1e-6)
        self.assertTrue(self.send(drawn, plans=2).startswith("OK."))
        with open(panel, encoding="utf-8") as f:
            self.assertNotEqual(json.load(f)["seed"], seed)   # sent again: another recipe, other chances

    def test_a_new_recipe_keeps_only_what_it_still_names(self):
        from bach_mcp.tools.buffer_process_tools import _kept
        loud = {"loud": {"ends": ["soft", "loud"], "show": "x", "moves": {"gain_db": [[0, -24], [1, 6]]}}}
        roles = {"hit": {"text": "a hit"}, "rain": {"text": "rain"}}
        panel = os.path.join(self.root, "recipes", "amp.json")
        with open(panel, "w", encoding="utf-8") as f:
            json.dump({"description": "x", "params": GAIN_PARAMS, "qualities": loud, "materials": roles,
                       "negative_prompt": "music", "seed": 5}, f)
        other = {**GAIN_PARAMS, "wet": {"type": "slider", "range": [0, 1], "value": 0}}
        left = []
        kept = _kept(panel, other, "# x\ndef process(x, sr, p):\n    return x\n", left)
        self.assertEqual(left, ["loud"])                       # other params: another recipe, its qualities dropped
        self.assertNotIn("qualities", kept)
        self.assertNotIn("materials", kept)                    # no role named in the code
        self.assertEqual(kept["negative_prompt"], "music")     # what the runner keeps there stays
        hit = "# x\nimport audio_compose\ndef process(x, sr, p):\n    u = audio_compose.material(p, 'hit')\n    return x\n"
        kept = _kept(panel, GAIN_PARAMS, hit)
        self.assertEqual(kept["qualities"], loud)              # the same params: a new version keeps them
        self.assertEqual(list(kept["materials"]), ["hit"])
        by_name = hit.replace("'hit'", "role")                 # a role by a name not written out: all may be read
        self.assertEqual(sorted(_kept(panel, GAIN_PARAMS, by_name)["materials"]), ["hit", "rain"])

    def test_nothing_to_commit_and_another_file_run_instead(self):
        self.assertFalse(self.runner.commit("amp"))                       # nothing listened to
        self.assertTrue(self.send(GAIN, GAIN_PARAMS).startswith("OK."))
        with open(os.path.join(self.root, "recipes", "amp.py"), "a", encoding="utf-8") as f:
            f.write("# edited by hand\n")                                # not the code that was listened to
        self.assertTrue(self.runner.load("amp").get("ok"))
        self.assertFalse(self.runner.commit("amp"))
        self.assertFalse(self.runner.commit("amp"))                       # and it is forgotten

    def test_max_must_answer(self):
        import bach_mcp.tools.buffer_process_tools as tools
        self.bridge.close()                                                     # no runner looks
        old, tools.ACK_SECONDS = tools.ACK_SECONDS, 0.2
        self.addCleanup(setattr, tools, "ACK_SECONDS", old)
        result = self.send(GAIN, GAIN_PARAMS)
        self.assertTrue(result.startswith("ERROR: Max's runner for amp did not answer"), result)
        self.assertFalse(os.path.exists(os.path.join(self.root, "recipes", "amp.py")))
        history = scratch.folder(os.path.join(self.root, "recipes"))
        self.assertFalse(os.path.exists(history), "the draft, request and answer are gone")

    def test_the_checks_read_the_settings_of_max_s_runner(self):
        self.assertIsNone(self.runner.set_setting("amp", "fx_exclude", ["stretch"]))   # set in Max, nowhere else
        refused = self.send("# x\nimport audio_treat as at\ndef process(x, sr, p):\n    return at.stretch(x, sr, 2.0)\n")
        self.assertTrue(refused.startswith("ERROR in amp.py line 4: audio_treat.stretch is excluded"), refused)
        self.assertEqual(self.bridge.sent, [])

    def test_the_real_sound_can_refuse(self):
        stereo_only = "# Swaps the channels.\ndef process(x, sr, p):\n    return x[:, [1, 0]]\n"
        result = self.send(stereo_only)  # passes on the stereo test sound, fails on the mono source
        self.assertTrue(result.startswith("ERROR in amp.py line 3, on the real sound: IndexError"), result)
        self.assertEqual(self.bridge.verbs(), [])   # Max loaded nothing
        self.assertFalse(os.path.exists(os.path.join(self.root, "recipes", "amp.py")))
        with self.assertRaises(NoShmBuffer):
            PShmBuffer(self.target)

    def test_no_source_yet(self):
        self.runner.set_source("amp", shm_name())
        result = self.send(GAIN, GAIN_PARAMS)
        self.assertIn("Not rendered yet: no sound in", result)
        self.assertNotIn("listen test", result.lower())
        self.assertIn("3 runs", result)
        self.assertEqual(self.bridge.verbs(), ["load_buffer_process"])

    def test_refusals_keep_the_old_file(self):
        self.send(GAIN, GAIN_PARAMS)
        result = self.send("# x\ndef process(x, sr, p):\n    return x[0, 0, 0]\n")
        self.assertTrue(result.startswith("ERROR in amp.py line 3"), result)
        self.assertIn("Nothing was loaded", result)
        with open(os.path.join(self.root, "recipes", "amp.py"), encoding="utf-8") as f:
            self.assertEqual(f.read(), GAIN)
        self.assertIn("is a synth instance", self.send(GAIN, GAIN_PARAMS, "synth"))
        self.assertIn("params must be", self.send(GAIN, {"gain_db": 3}))

    def test_qualities_are_checked_kept_and_measured_at_their_ends(self):
        serve_targets(lambda: Target("amp", "buffer", self.root))
        tool = self.mcp.tools["send_buffer_process"]
        loud = {"loud": {"ends": ["soft", "loud"], "show": "x", "moves": {"gain_db": [[0, -24], [1, 6]]}}}
        result = tool(GAIN, GAIN_PARAMS, json.dumps(loud))
        self.assertTrue(result.startswith("OK."), result)
        self.assertIn("Qualities (coloured dials on the panel): loud", result)
        self.assertIn("loud (soft -> loud): ", result)
        self.assertIn("level -", result)                                 # measured between its ends
        with open(os.path.join(self.root, "recipes", "amp.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["qualities"], loud)
        self.assertIn("Qualities (coloured dials on the panel): loud", tool(GAIN, GAIN_PARAMS))   # not sent again: kept
        moved_away = tool(SPECTRAL, SPECTRAL_PARAMS)                                  # they no longer fit: dropped
        self.assertNotIn("Qualities", moved_away)
        self.assertIn("Note: the qualities of the previous version (loud) were dropped", moved_away)
        refused = tool(GAIN, GAIN_PARAMS, {"loud": {"moves": {"volume": [[0, 1]]}}})
        self.assertTrue(refused.startswith("ERROR: quality loud moves volume"), refused)
        self.assertIn("is not valid JSON", tool(GAIN, GAIN_PARAMS, "{nope"))

    def test_material_roles_must_be_declared(self):
        serve_targets(lambda: Target("amp", "buffer", self.root))
        tool = self.mcp.tools["send_buffer_process"]
        code = "# x\nimport audio_compose\ndef process(x, sr, p):\n    u = audio_compose.material(p, 'hit')\n    return x\n"
        refused = tool(code, None, None, {"rain": {"text": "rain"}})
        self.assertTrue(refused.startswith("ERROR in amp.py line 4: material(p, \"hit\"): no such role"), refused)
        self.assertIn("no key txt", tool(code, None, None, {"hit": {"txt": "a hit"}}))


class HubTests(Memory):
    def test_the_hub_renders_nothing_and_tells_the_settings_of_max_s_runner(self):
        from bach_mcp.chat.hub import Hub
        from bach_mcp.config import Config
        from bach_mcp.utilities.status import Status

        class Bridge:
            def __init__(self):
                self.sent, self.handler = [], None

            def send(self, text):
                self.sent.append(text)
                return True

            def on_line(self, handler):
                self.handler = handler

        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        bridge = Bridge()
        hub = Hub(bridge, Status(Config(), bridge, "run"))
        self.addCleanup(hub.close)
        bridge.handler(f"set_playground {folder}")
        for text in ("amp buffer_process_run", "amp buffer_process_param gain_db 0", "amp buffer_settings variations 2",
                     "amp listening 12", "amp listened 12", "amp algo_loaded", "amp run", "amp param gain_db 0"):
            self.assertFalse(bridge.handler(text), text)   # not the hub's: kept for the tools that wait for them
        self.assertFalse(any("processing" in s for s in bridge.sent), bridge.sent)

        max_runner = ProcessRunner(lambda *w: None, lambda: hub.playground)   # Max's: it holds the settings
        self.addCleanup(max_runner.close)
        self.assertIsNone(max_runner.set_setting("amp", "negative_prompt", ["delay,", "music"]))
        max_runner.set_source("amp", "amp-source")
        with mock.patch.object(hub.processes, "prompt_analysis", return_value=""):
            said = hub._with_sound("amp", Target("amp", "buffer", hub.playground), "a door breathing")
        self.assertIn("The user does NOT want: delay; music", said)
        self.assertEqual(hub.processes._get("amp").source, "amp-source")       # described where Max reads
        hub.processes.set_source("amp", "elsewhere")                             # the hub's runner writes nothing
        from bach_mcp.audio_processing.settings import read_memories
        self.assertEqual(read_memories(hub.playground, "amp")["source"], "amp-source")


class WorkerCommitTests(Memory):
    def test_commit_writes_what_was_made_and_renders_nothing(self):
        from bach_mcp.audio_processing import worker
        target = shm_name()
        self.cleanup_set(target)
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        file = os.path.join(folder, "r.py")
        with open(file, "w", encoding="utf-8") as f:
            f.write("# x\ndef process(x, sr, p):\n    return 1 / 0\n")   # never run here

        def made(v):
            return {"y": np.full((10, 1), v, np.float32), "sr": 48000.0, "warnings": [], "ms": 1.0, "manifest": {}}

        def listened():
            worker._pending.clear()
            worker._pending.update(made(0.1), file=file, code=worker._text(file),
                                   options=[made(0.2), made(0.3), made(0.4)], variety=1.0)
        self.addCleanup(worker._pending.clear)

        listened()   # the material check's options are the batch's at variety 1: up to the batch's size
        answer = worker.commit({"target": target, "file": file, "options": 3, "variety": 1.0})
        self.assertEqual([m["member"] for m in answer["members"]], [1, 2, 3])
        self.assertEqual([round(float(first_of(target, n).array[0, 0]), 2) for n in (1, 2, 3)], [0.1, 0.2, 0.3])
        self.assertEqual(len(PShmBuffer(target)), 3)
        self.assertFalse(worker.commit({"target": target, "file": file})["ok"])   # once only

        listened()   # another variety: those options are not this batch's; only the listened sound
        answer = worker.commit({"target": target, "file": file, "options": 6, "variety": 0.5})
        self.assertEqual(len(answer["members"]), 1)
        self.assertEqual(len(PShmBuffer(target)), 1)


class ChanceTests(unittest.TestCase):
    """Every run takes its chances afresh: nothing of an earlier run leaks into the next."""

    def setUp(self):
        from bach_mcp.audio_processing import worker
        import audio_core
        self.worker, self.folder = worker, tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.addCleanup(audio_core.set_recipe_seed, 0)
        self.x = np.random.default_rng(3).uniform(-0.5, 0.5, (24000, 1)).astype(np.float32)

    def file(self, name, body):
        path = os.path.join(self.folder, f"{name}.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write("# x\nimport numpy as np\nimport audio_treat as at\nimport audio_compose\n\n"
                    "def process(x, sr, p):\n    " + body + "\n")
        return path

    def run_it(self, path, variation=1, **more):
        return self.worker._process({"file": path, "spec": {}, "values": {}, "variation": variation, **more},
                                    self.x, 48000.0)[0]

    def test_every_run_takes_its_chances_afresh(self):
        other = self.file("other", "audio_compose.rng(p).uniform(size=9)\n    np.random.uniform(size=3)\n    return x")
        for name, body in (("method", "return audio_compose.source(x, sr).granulate(300, 30, 40)"),
                           ("function", "return at.granulate(x, sr, 300, 30, 40)"),
                           ("numpy", "return x * np.random.uniform(0.1, 1.0)")):
            path = self.file(name, body)
            first = self.run_it(path)
            self.run_it(other, variation=7)               # another run between, which took chances of its own
            np.testing.assert_array_equal(self.run_it(path), first, err_msg=name)
            self.assertFalse(np.array_equal(self.run_it(path, variation=2), first), name)

    def test_a_recipe_s_own_seed(self):
        path = self.file("drawn", "return x * audio_compose.rng(p).uniform(0.1, 1.0)")
        plain = self.run_it(path)
        np.testing.assert_allclose(plain, np.repeat(self.x * np.random.default_rng([0, 1]).uniform(0.1, 1.0), 2, axis=1)[:, :2],
                                   rtol=1e-6)  # none: as before (a mono source made 2 channels: the channels setting)
        mine = self.run_it(path, seed=11)
        np.testing.assert_array_equal(self.run_it(path, seed=11), mine)
        self.assertFalse(np.array_equal(self.run_it(path, seed=12), mine))
        with open(os.path.join(self.folder, "drawn.json"), "w", encoding="utf-8") as f:
            json.dump({"params": {}, "seed": 11}, f)   # none in the request: the .json's
        np.testing.assert_array_equal(self.run_it(path), mine)


LEVELS = """# A tone whose level and length the qualities move.
import numpy as np

def process(x, sr, p):
    n = int(sr * p["length_ms"] / 1000)
    t = np.arange(n) / sr
    return (np.sin(2 * np.pi * 220 * t) * 10 ** (p["level_db"] / 20)).astype(np.float32)[:, None]
"""
LEVELS_ABOUT = {
    "description": "A tone.",
    "params": {"level_db": {"type": "slider", "range": [-40, 0], "value": -6},
               "length_ms": {"type": "slider", "range": [10, 200], "value": 50}},
    "qualities": {"loud": {"ends": ["soft", "loud"], "show": "x", "value": 0.5, "moves": {"level_db": [[0, -40], [1, 0]]}},
                  "long": {"show": "size", "value": 0.0, "moves": {"length_ms": [[0, 10], [1, 200]]}}}}


class PanelRunnerTests(Memory):
    """The panel's verbs through the runner: what it says (buffer_state), units chosen, refusals."""

    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.root = prepare(self.folder)
        self.said = []
        self.states = []
        self.runner = ProcessRunner(self.say, lambda: self.root, settle=0.01, timeout=60)
        self.addCleanup(self.runner.close)
        self.target = shm_name()
        self.cleanup_set(self.target)
        with open(os.path.join(self.root, "recipes", "lv.py"), "w", encoding="utf-8") as f:
            f.write(LEVELS)
        with open(os.path.join(self.root, "recipes", "lv.json"), "w", encoding="utf-8") as f:
            json.dump(LEVELS_ABOUT, f)
        self.runner.set_target("lv", self.target)
        self.runner.set_auto("lv", True)   # a panel change runs (auto_dump 1)
        self.runner.set_setting("lv", "variations", ["1"])   # one sound: batches have their own tests

    def say(self, *said):
        self.said.append(line(*said))
        if said[1] == "buffer_state":
            self.states.append(said[2])

    def state(self, until=lambda s: True):
        """The state the runner said last, once `until` holds of it."""
        deadline = time.time() + 30
        while time.time() < deadline:
            if self.states and until(self.states[-1]):
                return self.states[-1]
            time.sleep(0.02)
        self.fail(f"no such state: {self.said[-5:]}")

    def test_a_recipe_with_qualities_runs_like_any_other(self):
        self.assertTrue(self.runner.load("lv")["ok"])
        self.runner.run("lv")
        first = self.state(lambda s: s["members"] and not s["rendering"])
        self.assertEqual(first["shown"], {"seq": 1, "option": 1, "play": 1})
        self.assertEqual(first["target"], self.target)
        self.assertFalse([w for w in self.said if words(w)[1] == "set"])   # nothing moves the panel's values
        self.assertEqual([f for f in os.listdir(os.path.join(self.root, "recipes")) if f.startswith(".")], [])
        self.runner.run("lv", play=False)                                   # the run on a patch's load
        self.state(lambda s: s["shown"]["seq"] == 2 and s["shown"]["play"] == 0)

    def test_what_the_panel_s_verbs_refuse(self):
        self.runner.panel("lv", "pin", ["hit", "3"])
        self.assertIn("a role of the recipe", self.state()["error"])
        self.runner.panel("lv", "point", ["loud", "0.5"])
        self.assertIn("no verb point", self.state()["error"])
        self.runner.panel("lv", "open", [])
        self.assertEqual(self.state()["error"], "")

    def test_units_chosen_go_with_the_next_run(self):
        with open(os.path.join(self.root, "recipes", "lv.json"), "w", encoding="utf-8") as f:
            json.dump({**LEVELS_ABOUT, "materials": {"hit": {"text": "a hit"}}}, f)
        self.runner.set_auto("lv", False)
        self.runner.panel("lv", "pin", ["hit", "3", "freesound:4"])
        self.assertEqual(self.state()["pins"], {"hit": [3, "freesound:4"]})
        self.runner.run("lv")
        self.state(lambda s: s["members"] and not s["rendering"])
        self.assertEqual(self.runner._get("lv").rendered[1]["request"]["pins"], {"hit": [3, "freesound:4"]})
        self.runner.panel("lv", "unpin", ["hit"])
        self.assertEqual(self.state()["pins"], {})


if __name__ == "__main__":
    unittest.main()
