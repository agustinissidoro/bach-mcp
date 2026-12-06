"""What a buffer instance's panel shows besides its dials: an older recipe's quick variations dropped
(the plans tab replaces them: test_plans), and what each option is made of
(worker.in_use, the runner's buffer_state)."""

import json
import os
os.environ.setdefault("BACH_MCP_OUTPUT_LUFS", "off")   # exact samples here; the output loudness: test_engines.OutputLevelTest
import shutil
import sys
import tempfile
import threading
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bach_mcp", "audio_processing"))

from bach_mcp.audio_processing import recipe_spec  # noqa: E402
from bach_mcp.audio_processing.settings import BufferSettings  # noqa: E402
from bach_mcp.audio_processing.runner import ProcessRunner  # noqa: E402
from bach_mcp.audio_processing.worker import in_use  # noqa: E402
from bach_mcp.bridge.protocol import line  # noqa: E402
from bach_mcp.tools.buffer_process_tools import register_buffer_process_tools, serve_runner  # noqa: E402
from bach_mcp.tools.playground import prepare  # noqa: E402
from bach_mcp.tools.session import Target, serve_targets  # noqa: E402
from bach_mcp.utilities.shmbuffer import PShmBuffer  # noqa: E402
from test_buffer_process import GAIN, GAIN_PARAMS, FakeMCP, MaxLike, Memory, first_of, shm_name  # noqa: E402

PARAMS = {
    "length_ms": {"type": "slider", "range": [100, 8000], "value": 1000, "unit": "ms"},
    "mode": {"type": "menu", "options": ["melt", "shatter"], "value": "melt"},
    "dry": {"type": "toggle", "value": False},
}


class InUseTests(unittest.TestCase):
    def test_each_file_once_where_it_comes_from_what_it_feeds(self):
        manifest = {"files": [], "layers": {"strike": {"text": "a hit", "gain_db": 0.0, "pan": None, "sounds": 2}},
                    "placed": [
                        {"layer": "strike", "sources": [{"unit": 12, "level": "attack", "path": "/s/hits/bell.wav",
                                                         "start_ms": 0.0, "end_ms": 1280.4, "role": "metal"}]},
                        {"layer": "strike", "sources": [{"unit": 12, "level": "attack", "path": "/s/hits/bell.wav",
                                                         "start_ms": 0.0, "end_ms": 1280.4, "role": "metal"},
                                                        {"unit": "other:7", "level": "file", "path": "/s/rain.wav",
                                                         "start_ms": 0, "end_ms": 9000, "role": "rain"}]},
                        {"sources": [{"path": "/s/plain.wav"}]},
                    ]}
        found = in_use(manifest)
        files = {f["name"]: f for f in found["files"]}
        self.assertEqual(list(files), ["bell.wav", "rain.wav", "plain.wav"])
        bell = files["bell.wav"]
        self.assertEqual((bell["origin"], bell["folder"], bell["roles"], bell["layers"], bell["placed"]),
                         ("database", "/s/hits", ["metal"], ["strike"], 2))
        self.assertEqual([{k: v for k, v in u.items() if k not in ("id", "database_path")} for u in bell["units"]],
                         [{"unit": 12, "level": "attack", "start_ms": 0, "end_ms": 1280}])
        self.assertTrue(bell["database"])                                  # the instance's own, by its name
        self.assertEqual((files["rain.wav"]["database"], files["rain.wav"]["layers"]), ("other", ["strike"]))
        self.assertEqual((files["plain.wav"]["origin"], files["plain.wav"]["units"]), ("file", []))
        self.assertEqual(found["layers"]["strike"]["sounds"], 2)
        self.assertEqual(in_use({}), {"files": [], "layers": {}})


class RunnerInUseTests(Memory):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.root = prepare(self.folder)
        self.said, self.states = [], []
        self.done = threading.Event()
        self.runner = ProcessRunner(self.say, lambda: self.root, settle=0.01, timeout=60)
        self.addCleanup(self.runner.close)

    def say(self, *said):
        self.said.append(line(*said))
        if said[1] == "buffer_state":
            self.states.append(said[2])
        if said[1] in ("processed", "process_error", "process_stopped"):
            self.done.set()

    def test_after_each_option_the_panel_is_told_what_the_options_are_made_of(self):
        source, buf = self.memory()
        buf.array[:] = 0.25
        target = shm_name()
        self.cleanup_set(target)
        with open(os.path.join(self.root, "recipes", "amp.py"), "w", encoding="utf-8") as f:
            f.write(GAIN)
        with open(os.path.join(self.root, "recipes", "amp.json"), "w", encoding="utf-8") as f:
            json.dump({"description": "x", "params": GAIN_PARAMS}, f)
        self.runner.set_source("amp", source)
        self.runner.set_target("amp", target)
        self.runner.set_setting("amp", "variations", ["2"])
        self.runner.run("amp")
        self.assertTrue(self.done.wait(30), self.said)
        told = [s for s in self.said if s.split()[1:2] == ["buffer_state"]]
        self.assertEqual(len(told), 2, self.said)                          # one an option
        self.assertLess(self.said.index(told[-1]), self.said.index(next(s for s in self.said if " processed " in s + " ")))
        state = self.states[-1]
        self.assertEqual((state["options"], state["done"], state["rendering"]), (2, 2, 0))
        self.assertEqual([m["option"] for m in state["members"]], [1, 2])
        self.assertEqual(state["members"][0]["files"], [])                 # plain samples: made of no file
        self.assertEqual(state["shown"], {"seq": 1, "option": 1, "play": 1})   # option 1 to be heard
        self.assertFalse(os.path.exists(os.path.join(self.root, "recipes", ".in_use")))   # nothing on disk


LAYERED = """# A hum and a hiss, each its layer.
import numpy as np
import audio_compose as C

def process(x, sr, p):
    cv = C.Canvas(sr, channels=x.shape[1], length_ms=500)
    t = np.arange(int(sr * 0.5)) / sr
    hum = np.repeat((0.4 * np.sin(2 * np.pi * 110 * t))[:, None], x.shape[1], axis=1).astype(np.float32)
    hiss = (np.random.default_rng(1).uniform(-0.3, 0.3, (len(t), x.shape[1]))).astype(np.float32)
    cv.layer("hum").place(C.Sound(hum, sr), 0)
    cv.layer("hiss").place(C.Sound(hiss, sr), 0)
    return cv
"""


class RunnerSoloTests(Memory):
    def setUp(self):
        self.processed = threading.Event()
        RunnerInUseTests.setUp(self)

    def say(self, *said):
        self.said.append(line(*said))
        if said[1] == "buffer_state":
            self.states.append(said[2])
            if said[2].get("solo"):
                self.done.set()
        if said[1] == "processed":
            self.processed.set()

    def test_a_layer_alone_into_its_pshmbuffer(self):
        source, buf = self.memory()
        buf.array[:] = 0.1
        target = shm_name()
        self.cleanup_set(target)
        name = "s" + shm_name()[:12]            # 13 characters: <name>.solo is past a pshmbuffer's 17
        self.cleanup_set(f"{name}.solo")
        with open(os.path.join(self.root, "recipes", f"{name}.py"), "w", encoding="utf-8") as f:
            f.write(LAYERED)
        with open(os.path.join(self.root, "recipes", f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump({"description": "x", "params": {"x": {"type": "slider", "range": [0, 1], "value": 0.5}}}, f)
        self.runner.set_source(name, source)
        self.runner.set_target(name, target)
        self.runner.set_setting(name, "variations", ["1"])
        self.runner.panel(name, "solo", ["hum"])              # nothing rendered yet: said, not raised
        self.assertIn("not rendered", self.states[-1]["error"])
        self.runner.panel(name, "run", [])                    # the panel's render
        self.assertTrue(self.processed.wait(60), self.said)
        mix = float(np.abs(first_of(target, 1).array).max())
        self.runner.panel(name, "solo", ["hum", "1"])
        self.assertTrue(self.done.wait(60), self.said)
        solo = self.states[-1]["solo"]
        self.assertEqual((solo["layer"], solo["member"], solo["target"], solo["seq"]), ("hum", 1, f"{name}.solo", 1))
        self.assertEqual(len(PShmBuffer(f"{name}.solo")), 1)
        member = first_of(f"{name}.solo", 1)
        self.assertEqual(len(member.array), int(member.sr) // 2)
        peak = float(np.abs(member.array).max())
        self.assertLess(peak, 0.45)                              # the hum alone: no hiss on it
        self.assertGreater(peak, 0.2)
        self.assertEqual(float(np.abs(first_of(target, 1).array).max()), mix)   # the target is not touched
        # our sound code says what it is at ("stage"), and says when it is over
        self.runner._stage(name, "layer alone", "hum (option 1)")
        self.assertEqual((self.states[-1]["stage"], self.states[-1]["detail"]), ("layer alone", "hum (option 1)"))
        self.runner._stage(name, "")
        self.assertNotIn("stage", self.states[-1])
        self.assertFalse(os.path.exists(os.path.join(self.root, "recipes", ".solo")))
        self.runner.panel(name, "solo", ["drums", "1"])
        for _ in range(600):
            if any("process_error" in s and "no layer drums" in s for s in self.said):
                break
            threading.Event().wait(0.05)
        self.assertTrue(any("no layer drums" in s for s in self.said), self.said)


LOUD_FX = """import numpy as np
import audio_compose as C

def process(x, sr, p):
    cv = C.Canvas(sr, channels=x.shape[1], length_ms=500)
    t = np.arange(int(sr * 0.5)) / sr
    hum = np.repeat((0.1 * np.sin(2 * np.pi * 110 * t))[:, None], x.shape[1], axis=1).astype(np.float32)
    hiss = (np.random.default_rng(1).uniform(-0.05, 0.05, (len(t), x.shape[1]))).astype(np.float32)
    lay = cv.layer("hum")
    lay.place(C.Sound(hum, sr), 0)
    lay.master(lambda y: y * 4.0, "boost")
    cv.layer("hiss").place(C.Sound(hiss, sr), 0)
    return cv
"""


class RunnerWriteTests(Memory):
    setUp = RunnerSoloTests.setUp
    def say(self, *said):
        self.said.append(line(*said))
        if said[1] == "buffer_state":
            self.states.append(said[2])
        if said[1] == "processed":
            self.processed.set()

    def wait_files(self, folder, count):
        for _ in range(1200):
            names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
            if len(names) >= count:
                return names
            threading.Event().wait(0.05)
        return sorted(os.listdir(folder)) if os.path.isdir(folder) else []

    def test_write_writeall_layers_dry(self):
        import soundfile
        source, buf = self.memory()
        buf.array[:] = 0.1
        target = shm_name()
        self.cleanup_set(target)
        name = "w" + shm_name()[:12]
        with open(os.path.join(self.root, "recipes", f"{name}.py"), "w", encoding="utf-8") as f:
            f.write(LOUD_FX)
        with open(os.path.join(self.root, "recipes", f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump({"description": "x", "params": {"x": {"type": "slider", "range": [0, 1], "value": 0.5}}}, f)
        self.runner.set_source(name, source)
        self.runner.set_target(name, target)
        self.runner.set_setting(name, "variations", ["2"])
        self.runner.panel(name, "write", ["1"])               # nothing rendered yet: said, not raised
        self.assertIn("not rendered", self.states[-1]["error"])
        self.runner.panel(name, "run", [])
        self.assertTrue(self.processed.wait(120), self.said)
        for _ in range(600):
            if self.states and len(self.states[-1].get("members", [])) >= 2 and not self.states[-1].get("rendering"):
                break
            threading.Event().wait(0.05)
        out = os.path.join(self.root, "sounds")
        self.runner.panel(name, "write", ["1"])
        self.assertEqual(self.wait_files(out, 1), [f"{name}.1.wav"])
        self.runner.panel(name, "write", ["dry", "1"])
        self.assertIn(f"{name}.1.dry.wav", self.wait_files(out, 2))
        wet = soundfile.read(os.path.join(out, f"{name}.1.wav"))[0]
        dry = soundfile.read(os.path.join(out, f"{name}.1.dry.wav"))[0]
        self.assertGreater(float(abs(wet).max()), 0.0)
        self.assertNotEqual(wet.shape, ())                     # a sound file
        self.runner.panel(name, "write", ["layers", "dry", "2"])
        names = self.wait_files(out, 4)
        errors = [x for x in self.said if "process_error" in x]
        self.assertIn(f"{name}.2.hum.dry.wav", names, errors)
        self.assertIn(f"{name}.2.hiss.dry.wav", names)
        hum = soundfile.read(os.path.join(out, f"{name}.2.hum.dry.wav"))[0]
        self.assertLess(float(abs(hum).max()), 0.15)           # the hum without its x4 boost
        self.runner.panel(name, "writeall", ["layers"])
        names = self.wait_files(out, 8)
        for n in (1, 2):
            self.assertIn(f"{name}.{n}.hum.wav", names)
            self.assertIn(f"{name}.{n}.hiss.wav", names)
        self.runner.panel(name, "writeall", ["dry"])
        names = self.wait_files(out, 10)
        self.assertIn(f"{name}.2.dry.wav", names)
        self.runner.panel(name, "write", ["9"])
        self.assertIn("not rendered", self.states[-1]["error"])


class ToolOldQuickTests(Memory):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.root = prepare(self.folder)
        self.runner = ProcessRunner(lambda *a: None, lambda: self.root, models={}, settle=0.01, timeout=60)
        self.addCleanup(self.runner.close)
        self.mcp, self.bridge = FakeMCP(), MaxLike(self.runner)
        self.addCleanup(self.bridge.close)
        register_buffer_process_tools(self.mcp, self.bridge)
        source, buf = self.memory(frames=4800, channels=1)
        buf.array[:, 0] = 0.5
        self.runner.set_source("amp", source)
        self.runner.set_setting("amp", "variations", ["1"])   # one option: no plans needed (test_plans has them)
        serve_runner(self.runner)
        self.addCleanup(serve_runner, None)
        self.addCleanup(serve_targets, None)
        serve_targets(lambda: Target("amp", "buffer", self.root))

    def saved(self):
        with open(os.path.join(self.root, "recipes", "amp.json"), encoding="utf-8") as f:
            return json.load(f)

    def test_an_older_recipes_quick_variations_are_dropped(self):
        send = self.mcp.tools["send_buffer_process"]
        self.assertTrue(send(GAIN, GAIN_PARAMS).startswith("OK."))
        path = os.path.join(self.root, "recipes", "amp.json")
        about = self.saved()
        about["quick_variations"] = [{"name": "whisper", "values": {"gain_db": -24}}]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(about, f)
        self.runner.forget("amp")
        self.runner.set_setting("amp", "variations", ["1"])   # forgotten: its settings too
        result = send(GAIN, GAIN_PARAMS)
        self.assertTrue(result.startswith("OK."), result)
        self.assertNotIn("uick variations", result)
        self.assertNotIn("quick_variations", self.saved())


class UseOnlyLayerTests(unittest.TestCase):
    """The panel's use only tab: use_only layer <layer> <files...>, the sounds a layer may take."""

    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.bell = os.path.join(self.folder, "bell.wav")
        self.lid = os.path.join(self.folder, "pan lid.wav")      # a space in its name
        for p in (self.bell, self.lid):
            open(p, "wb").close()

    def test_a_layer_takes_its_files_then_none(self):
        s = BufferSettings()
        self.assertIsNone(s.set("use_only", ["layer", "rain", "bed", self.bell, *self.lid.split(" ")]))
        self.assertEqual(s.only_layers, {"rain bed": [self.bell, self.lid]})   # names and paths split at spaces
        self.assertIsNone(s.set("use_only", ["layer", "strike", self.lid]))
        self.assertEqual(s.scope()["only_layers"]["strike"], [self.lid])
        self.assertEqual(BufferSettings.from_dict(s.as_dict()).only_layers, s.only_layers)
        self.assertIsNone(s.set("use_only", ["layer", "rain", "bed", "none"]))
        self.assertEqual(list(s.only_layers), ["strike"])
        self.assertIn("no file", s.set("use_only", ["layer", "strike", "/no/where.wav"]))
        self.assertEqual(s.only_layers, {"strike": [self.lid]})            # a refusal changes nothing
        self.assertIn("which layer", s.set("use_only", ["layer", self.bell]))
        self.assertIsNone(s.set("use_only", ["layer", "none"]))
        self.assertEqual(s.only_layers, {})
        s.set("use_only", ["layer", "strike", self.bell])
        s.set("use_only", [self.lid])
        self.assertIsNone(s.set("use_only", ["none"]))                    # none: both go
        self.assertEqual((s.only, s.only_layers), ([], {}))

    def test_the_corpus_keeps_to_a_layer_or_a_role_and_browses_free(self):
        import audio_corpus
        self.addCleanup(audio_corpus.set_scope, None)
        audio_corpus.set_scope({"databases": {}, "only": [self.folder], "only_layers": {"strike": [self.bell], "rain": [self.lid]}})
        self.assertEqual(audio_corpus.only_for("strike", "metal"), [self.bell])
        self.assertEqual(audio_corpus.only_for(None, "rain"), [self.lid])  # a role that feeds no layer
        self.assertIsNone(audio_corpus.only_for("bed", "drops"))
        with audio_corpus.only_paths([self.bell]):
            self.assertEqual((audio_corpus._only["paths"], audio_corpus._only["everywhere"]), ([self.bell], True))
        with audio_corpus.only_paths(None):                               # the panel's search: no use_only at all
            self.assertEqual((audio_corpus._only["paths"], audio_corpus._only["everywhere"]), ([], False))
        self.assertEqual(audio_corpus._only["paths"], [self.folder])       # the instance's own back after


if __name__ == "__main__":
    unittest.main()


class RunnerCandidateTests(RunnerSoloTests):
    def test_a_change_with_a_candidate_chosen_renders_only_that_one(self):
        source, buf = self.memory()
        buf.array[:] = 0.1
        target = shm_name()
        self.cleanup_set(target)
        with open(os.path.join(self.root, "recipes", "two.py"), "w", encoding="utf-8") as f:
            f.write(LAYERED)
        with open(os.path.join(self.root, "recipes", "two.json"), "w", encoding="utf-8") as f:
            json.dump({"description": "x", "params": {"x": {"type": "slider", "range": [0, 1], "value": 0.5}}}, f)
        self.runner.set_source("two", source)
        self.runner.set_target("two", target)
        self.runner.set_setting("two", "variations", ["2"])
        self.runner.set_auto("two", True)
        self.runner.panel("two", "run", [])
        self.assertTrue(self.processed.wait(90), self.said)
        instance = self.runner._instances["two"]
        files_before = {m: list(r["files"]) for m, r in instance.rendered.items()}
        self.assertEqual(sorted(instance.rendered), [1, 2])
        # candidate 2 chosen: x moves for it alone
        self.runner.panel("two", "candidate", ["2"])
        state = self.states[-1]
        self.assertEqual(state["focus"], 2)
        self.assertEqual([m["values"]["x"] for m in state["members"]], [0.5, 0.5])
        self.runner.set_param("two", "x", ["0.9"])
        for _ in range(1200):
            if instance.focus_seq:
                break
            threading.Event().wait(0.05)
        self.assertEqual(instance.focus_seq, 1, self.said)
        self.assertEqual(instance.rendered[2]["request"]["values"]["x"], 0.9)
        self.assertNotIn("x", instance.rendered[1]["request"].get("values") or {})   # the other one is as it was
        self.assertEqual(instance.values, {})                                          # and so is the batch's
        self.assertEqual(instance.rendered[1]["files"], files_before[1])
        state = self.states[-1]
        self.assertEqual(state["again"], {"option": 2, "seq": 1})
        self.assertEqual({m["option"]: m["values"]["x"] for m in state["members"]}, {1: 0.5, 2: 0.9})
        # auto_dump 0: edits are tracked per candidate, and the bang renders that one alone
        self.runner.set_auto("two", False)
        self.runner.set_param("two", "x", ["0.7"])
        self.assertEqual(instance.focus_seq, 1, "nothing rendered yet")
        self.assertEqual(instance.rendered[2]["request"]["values"]["x"], 0.7)
        self.runner.run("two")
        for _ in range(1200):
            if instance.focus_seq == 2:
                break
            threading.Event().wait(0.05)
        self.assertEqual(instance.focus_seq, 2, self.said)
        self.assertEqual(instance.rendered[1]["files"], files_before[1])
        self.assertNotIn("x", instance.rendered[1]["request"].get("values") or {})
        # all candidates (the exception): a change is for all again
        self.runner.panel("two", "candidate", ["0"])
        self.runner.set_param("two", "x", ["0.2"])
        self.assertEqual(instance.values, {"x": 0.2})


class RunnerCandidateQualityTests(RunnerSoloTests):
    def test_a_quality_moving_two_parameters_keeps_both_on_a_candidate(self):
        """A quality dial sends one change per parameter it moves, before any render: on a chosen candidate the
        values it ran with become its own once, and do not undo the dial's first parameter under its second."""
        instance = self.runner._get("q")
        instance.rendered = {2: {"request": {"option": 2, "values": {}},
                                 "in_use": {"values": {"start": 0.5, "end": 0.87, "width": 0.51}}}}
        instance.focus = 2
        self.runner.set_param("q", "start", ["0.3"])
        self.runner.set_param("q", "end", ["0.68"])
        self.assertEqual(instance.rendered[2]["request"]["values"], {"start": 0.3, "end": 0.68, "width": 0.51})
        self.assertTrue(instance.rendered[2]["request"]["no_spread"])
