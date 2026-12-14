"""bachmcp_max and max_runner: the channel [bachmcp.python] speaks, driven as the object
drives it (JSON lines on two pipes named in BACHMCP_PYTHON_CHANNEL), with prints kept apart;
and the buffer runner called from Max with no server."""

import json
import os
os.environ.setdefault("BACH_MCP_OUTPUT_LUFS", "off")   # exact samples here; the output loudness: test_engines.OutputLevelTest
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
import uuid

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FUNCTIONS = os.path.join(ROOT, "examples", "python", "functions.py")
MAX_RUNNER = os.path.join(ROOT, "py", "bach_mcp", "audio_processing", "max_runner.py")
UNTIL_SECONDS = 60.0   # a message awaited from a script: the test fails after so long, never hangs


def drive(script, calls, extra=""):
    """Run script as bachmcp.python would, send calls, close; (messages, stdout, code)."""
    call_r, call_w = os.pipe()
    msg_r, msg_w = os.pipe()
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["BACHMCP_PYTHON_CHANNEL"] = f"{call_r},{msg_w}"
    proc = subprocess.Popen([sys.executable, "-u", script], stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
                            pass_fds=(call_r, msg_w), cwd="/")
    os.close(call_r)
    os.close(msg_w)
    with os.fdopen(call_w, "w") as w:
        for c in calls:
            w.write(json.dumps(c) + "\n")
    with os.fdopen(msg_r) as r:
        messages = [json.loads(line) for line in r]
    stdout, _ = proc.communicate(timeout=30)
    return messages, stdout.decode(), proc.returncode


class Script:
    """A script started as bachmcp.python starts it, called one message at a time."""

    def __init__(self, script):
        call_r, call_w = os.pipe()
        msg_r, msg_w = os.pipe()
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        env["BACHMCP_PYTHON_CHANNEL"] = f"{call_r},{msg_w}"
        self.proc = subprocess.Popen([sys.executable, "-u", script], stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env,
                                     pass_fds=(call_r, msg_w), cwd="/")
        os.close(call_r)
        os.close(msg_w)
        self.calls = os.fdopen(call_w, "w")
        self.messages = os.fdopen(msg_r)

    def call(self, name, *args):
        self.calls.write(json.dumps({"call": name, "args": list(args)}) + "\n")
        self.calls.flush()

    def until(self, *words, seconds=UNTIL_SECONDS):
        """Messages up to the first one holding any of these words (in its first two atoms). A message that
        never comes fails the test after `seconds` (the script is ended) instead of hanging the suite."""
        seen = []
        late = threading.Timer(seconds, self.proc.kill)
        late.daemon = True
        late.start()
        try:
            for line in self.messages:
                m = json.loads(line)
                seen.append(m)
                if any(w in (m.get("out") or [])[:2] for w in words) or m.get("error") in words:
                    return seen
        finally:
            late.cancel()
        raise AssertionError(f"ended before {words} (or nothing for {seconds} s): {seen}")

    def close(self):
        self.calls.close()
        code = self.proc.wait(timeout=30)
        self.messages.close()
        return code


class BachmcpMaxTest(unittest.TestCase):
    def test_calls_types_and_errors(self):
        messages, _, code = drive(FUNCTIONS, [
            {"call": "transpose", "args": [6000, 200]},
            {"call": "chord", "args": [6000, 4, 3]},
            {"call": "describe", "args": ["big world", 2]},
            {"call": "transpose", "args": ["3", 200]},      # "3" stays a str: TypeError
            {"call": "nope", "args": []},
            {"call": "count", "args": []},
        ])
        self.assertEqual(code, 0)                           # eof ends loop()
        self.assertEqual(messages[0], {"out": ["ready"]})
        self.assertEqual(messages[1], {"out": ["transpose", 6200]})
        self.assertEqual(messages[2], {"out": ["chord", 6000, 6400, 6700]})
        self.assertEqual(messages[3]["out"][0], "describe")
        self.assertEqual(messages[3]["out"][1]["words"], 2)
        self.assertEqual(messages[4]["error"], "transpose")
        self.assertIn("TypeError", messages[4]["message"])
        self.assertEqual(messages[5]["error"], "nope")
        self.assertEqual(messages[6], {"out": ["count", 4]})   # the failed call counted before raising

    def test_prints_never_reach_the_channel(self):
        script = os.path.join(ROOT, "py", "bach_mcp", "audio_processing", "_test_noisy.py")
        with open(script, "w") as f:
            f.write('from bachmcp_max import on, loop\n'
                    'print(\'{"out": ["fake"]}\')\n'
                    '@on\ndef echo(*a):\n    print("inside")\n    return list(a)\n'
                    'loop()\n')
        try:
            messages, stdout, code = drive(script, [{"call": "echo", "args": [1, "a b", None]}])
        finally:
            os.remove(script)
        self.assertEqual(code, 0)
        self.assertEqual(messages, [{"out": ["echo", 1, "a b", None]}])
        self.assertIn('{"out": ["fake"]}', stdout)
        self.assertIn("inside", stdout)


GAIN = """# Changes the level.
import audio_core as ac

def process(x, sr, p):
    return x * ac.db(p["gain_db"])
"""


class MaxRunnerTest(unittest.TestCase):
    """The hub's runner, called from Max through bachmcp.python, with no server."""

    def setUp(self):
        sys.path.insert(0, os.path.join(ROOT, "py"))
        from bach_mcp.utilities.shmbuffer import NoShmBuffer, ShmBuffer
        self.ShmBuffer, self.NoShmBuffer = ShmBuffer, NoShmBuffer
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        os.makedirs(os.path.join(self.root, "recipes"))
        with open(os.path.join(self.root, "recipes", "amp.py"), "w") as f:
            f.write(GAIN)
        with open(os.path.join(self.root, "recipes", "amp.json"), "w") as f:
            json.dump({"params": {"gain_db": {"type": "slider", "range": [-24, 6], "value": -6}}}, f)
        self.source, self.target = "t" + uuid.uuid4().hex[:10], "t" + uuid.uuid4().hex[:10]
        buf = ShmBuffer.create(self.source, 4800, 2, 48000.0)
        buf.array[:] = 0.5
        self.addCleanup(buf.unlink)
        self.addCleanup(self.gone, self.target)

    def gone(self, name):
        import _posixshmem
        for shm in (name, name + ".1"):  # a target is a pshmbuffer: its index and first memory
            try:
                _posixshmem.shm_unlink("/bachmcp." + shm)
            except FileNotFoundError:
                pass

    def test_runs_params_and_errors_without_the_server(self):
        script = Script(MAX_RUNNER)
        try:
            script.call("buffer_process_run", "amp")             # no playground yet
            self.assertIn("no playground", script.until("process_error")[-1]["out"][2])
            script.call("set_playground", self.root)
            self.assertEqual(script.until("set_playground")[-1], {"out": ["set_playground", self.root]})
            script.call("buffer_process_source", "amp", self.source)
            script.call("buffer_process_target", "amp", self.target)
            script.call("buffer_process_run", "amp")
            done = script.until("processed", "process_error")
            self.assertEqual(done[0]["out"], ["amp", "processing"], done)        # a run says nothing about loading
            self.assertEqual(done[-1]["out"][1:2] + done[-1]["out"][3:], ["processed", 4800, 2, 48000.0], done)
            self.assertAlmostEqual(float(self.ShmBuffer(self.target + ".1").array[0, 0]), 0.5 * 10 ** (-6 / 20), places=5)

            script.call("buffer_process_param", "amp", "gain_db", 0)     # auto_dump 0 (default): kept, not run
            script.call("buffer_process_run", "amp")                     # ... until the patch's bang
            script.until("processed")
            self.assertAlmostEqual(float(self.ShmBuffer(self.target + ".1").array[0, 0]), 0.5, places=5)

            script.call("auto_dump", "amp", 1)                           # auto_dump 1: a panel change runs
            script.call("buffer_process_param", "amp", "gain_db", -6)
            script.until("processed")
            self.assertAlmostEqual(float(self.ShmBuffer(self.target + ".1").array[0, 0]), 0.5 * 10 ** (-6 / 20), places=5)

            script.call("buffer_settings", "amp", "nonsense", 1)
            self.assertEqual(script.until("error")[-1]["out"][:2], ["amp", "error"])
            script.call("buffer_process_param", "amp")                    # too few: failed, the script goes on
            self.assertEqual(script.until("buffer_process_param")[-1]["error"], "buffer_process_param")
        finally:
            self.assertEqual(script.close(), 0)

    def test_load_is_not_a_run(self):
        script = Script(MAX_RUNNER)
        try:
            script.call("set_name", "amp")
            script.call("playground", self.root)
            script.until("load_buffer_process")
            script.call("buffer_process_source", self.source)
            script.call("buffer_process_target", self.target)
            script.call("load")
            self.assertEqual(script.until("load", "process_error")[-1]["out"], ["load", "amp.py"])
            with self.assertRaises(self.NoShmBuffer):              # loaded, nothing processed
                self.ShmBuffer(self.target + ".1")

            script.call("buffer_process_param", "gain_db", 0)       # a value kept, and a run
            script.until("processed")
            script.call("load")                                     # a load drops it: declared -6 dB again
            script.until("load")
            script.call("buffer_process_run")
            said = script.until("processed", "process_error")
            self.assertNotIn(["load", "amp.py"], [m.get("out") for m in said])
            self.assertAlmostEqual(float(self.ShmBuffer(self.target + ".1").array[0, 0]), 0.5 * 10 ** (-6 / 20), places=5)

            with open(os.path.join(self.root, "recipes", "amp.py"), "w") as f:
                f.write("# Broken.\nimport no_such_module\ndef process(x, sr, p):\n    return x\n")
            script.call("load")
            failed = script.until("process_error")[-1]["out"]
            self.assertEqual(failed[:2], ["amp", "process_error"])
            self.assertIn("line 2", failed[2])
            self.assertIn("no_such_module", failed[2])

            script.call("set_name", "none")
            script.call("load")
            self.assertIn("no recipes/none.py", script.until("process_error")[-1]["out"][2])
            script.call("load", "none.py")                          # <name>.py is <name>
            self.assertIn("no recipes/none.py", script.until("process_error")[-1]["out"][2])
        finally:
            self.assertEqual(script.close(), 0)

    def test_the_listen_test_is_found_and_its_renders_kept(self):
        """send_buffer_process's listen test with nothing through the patch: the runner finds the request in
        the scratch folder itself; then the patch's own load + buffer_process_run (on load_buffer_process)
        put the listened renders into the target instead of rendering them again."""
        patch = mock.patch.dict(os.environ, {"BACH_MCP_LEVEL_MATCH": "0", "BACH_MCP_WORKERS": "1"})   # options as made, in order
        patch.start()
        self.addCleanup(patch.stop)
        counted = ("# Says how many times it ran.\nimport numpy as np\nCALLS = [0]\n\ndef process(x, sr, p):\n"
                   "    CALLS[0] += 1\n    return np.full((100, 1), CALLS[0] / 100.0 * p['scale'], dtype=np.float32)\n")
        params = {"scale": {"type": "slider", "range": [0.5, 1], "value": 1}}
        from bach_mcp.utilities import scratch
        draft = scratch.draft(os.path.join(self.root, "recipes", "amp.py"))
        history = os.path.dirname(draft)
        self.addCleanup(scratch.drop, draft, *(os.path.join(history, f) for f in
                                        (".amp.listening.json", ".amp.listened.json", "amp.shared.pkl")))
        with open(draft, "w") as f:
            f.write(counted)
        # no panel yet: a recipe found with its panel is run at once (the run on a patch's load), and this
        # test needs the target empty until the listened renders are committed
        os.remove(os.path.join(self.root, "recipes", "amp.json"))
        script = Script(MAX_RUNNER)
        try:
            script.call("set_name", "amp")
            script.call("playground", self.root)
            script.until("no_buffer_panel")
            script.call("buffer_process_source", self.source)
            script.call("buffer_process_target", self.target)
            script.call("buffer_settings", "variations", 3)
            script.call("buffer_settings", "explore", 1)   # the listen test's options kept as made, in order
            asked = os.path.join(history, ".amp.listen.json")
            with open(asked + ".tmp", "w") as f:
                json.dump({"id": "77", "file": draft, "spec": params, "materials": {}, "goal": "", "seed": 1}, f)
            os.replace(asked + ".tmp", asked)
            answered = os.path.join(history, ".amp.listened.json")
            for _ in range(600):
                if os.path.exists(answered):
                    break
                time.sleep(0.05)
            with open(os.path.join(history, ".amp.listening.json")) as f:
                self.assertEqual(json.load(f), {"id": "77"})                      # taken at once
            with open(answered) as f:
                answer = json.load(f)
            self.assertTrue(answer["ok"], answer)
            self.assertEqual(answer["id"], "77")
            with self.assertRaises(self.NoShmBuffer):                              # nothing in the target yet
                self.ShmBuffer(self.target + ".1")
            with open(os.path.join(self.root, "recipes", "amp.py"), "w") as f:     # saved, as the tool does
                f.write(counted)
            with open(os.path.join(self.root, "recipes", "amp.json"), "w") as f:
                json.dump({"params": params, "seed": 1}, f)
            script.call("load")                                                    # the patch on load_buffer_process
            script.call("buffer_process_run")
            said = script.until("processed", "process_error")
            self.assertEqual(said[-1]["out"][1], "processed", said)
            # the draft ran 3 times on the test sound, then on the source as every option (listen 0: each
            # rendered once, all kept as they were): nothing rendered again
            values = [round(float(self.ShmBuffer(f"{self.target}.{n}").array[0, 0]), 4) for n in (1, 2, 3)]
            self.assertEqual(values, [0.04, 0.05, 0.06])
            script.call("buffer_process_run")                                      # a run after it: a run
            script.until("processed")
            # the loaded file's own module (counting from 1), not the draft's (0.07 on); the page's overview after
            # the commit may have run it first, once per option at most
            self.assertIn(round(float(self.ShmBuffer(self.target + ".1").array[0, 0]), 4), (0.01, 0.02, 0.03, 0.04))
            os.remove(asked)
        finally:
            self.assertEqual(script.close(), 0)
            for n in (2, 3):
                self.gone(f"{self.target}.{n}")

    def test_try_load_waits_and_stays_silent(self):
        script = Script(MAX_RUNNER)
        try:
            script.call("try_load")                                 # before the name and the playground: kept
            script.call("set_name", "amp")
            script.call("playground", self.root)                    # both known: tried now
            said = script.until("load")
            self.assertEqual(said[-1]["out"], ["load", "amp.py"])

            with open(os.path.join(self.root, "recipes", "amp.py"), "w") as f:
                f.write("# Broken.\ndef process(x, sr, p):\n    return (\n")
            script.call("try_load")                                 # does not load: nothing said
            script.call("set_name", "none")
            script.call("try_load")                                 # no file: nothing said either
            time.sleep(1.5)                                         # the tries answer on threads of their own
            script.call("transpose")                                # a marker: the next thing out is its failure
            said = script.until("transpose")
            self.assertEqual([m for m in said if m.get("out") and m["out"][0] in ("load", "amp", "none")
                              and "load_buffer_process" not in m["out"] and "no_buffer_process" not in m["out"]], [], said)
        finally:
            self.assertEqual(script.close(), 0)

    def test_database_names_paths_and_freesound(self):
        os.makedirs(os.path.join(self.root, "databases"))
        mine = os.path.join(self.root, "databases", "mine.db")
        open(mine, "w").close()
        elsewhere = os.path.join(self.root, "elsewhere.db")
        open(elsewhere, "w").close()
        script = Script(MAX_RUNNER)
        try:
            script.call("set_name", "amp")
            script.call("database", "mine")                             # no playground yet: refused
            self.assertIn("no playground yet", script.until("error")[-1]["out"][2])
            script.call("playground", "Macintosh HD:" + self.root)       # as Max writes a path
            self.assertEqual(script.until("playground")[-1]["out"], ["playground", self.root])
            script.call("database", "mine", "freesound")                # a name: <playground>/databases/
            said = script.until("process_note")
            self.assertEqual([m["out"] for m in said if m["out"][0] == "database" or m["out"][1:2] == ["process_note"]],
                             [["database", mine, "freesound"],
                              ["amp", "process_note", "freesound: nothing found and analysed yet (databases/freesound.db)"]])
            script.call("database", elsewhere)                          # a full path: that file
            self.assertEqual(script.until("database")[-1]["out"], ["database", elsewhere])
            script.call("database", "Macintosh HD:" + elsewhere)        # a full path as Max writes it
            self.assertEqual(script.until("database")[-1]["out"], ["database", elsewhere])
            script.call("database", "no_such_database_here")
            failed = script.until("error")[-1]["out"]
            self.assertEqual(failed[:2], ["amp", "error"])
            self.assertIn("no database no_such_database_here", failed[2])
            self.assertIn(os.path.join(self.root, "databases", "no_such_database_here.db"), failed[2])
            script.call("database", os.path.join(self.root, "recipes"))  # a full path, not a .db
            self.assertIn("is not a database", script.until("error")[-1]["out"][2])
            script.call("database", "amp", "none")                      # the name first is dropped
            self.assertEqual(script.until("database")[-1]["out"], ["database", "none"])
            script.call("database")                                     # no word: no database
            self.assertEqual(script.until("database")[-1]["out"], ["database", "none"])
            script.call("database", "database")                         # bachmcp.toml's, by its word
            self.assertEqual(script.until("database")[-1]["out"], ["database", "database"])
            for first, second in ((("database",), ("buffer_settings", "freesound", "1")),
                                  (("buffer_settings", "freesound", "1"), ("database",))):
                script.call("buffer_settings", "freesound", "0")
                script.call("database", "database")
                script.until("database")
                script.call(*first)                                     # @database empty + @freesound 1,
                script.call(*second)                                    # either order: Freesound alone
                script.call("get_settings")
                words = script.until("settings")[-1]["out"][1]["settings"]
                self.assertEqual(words["soundfile_sources"], ["freesound"], (first, second))
        finally:
            self.assertEqual(script.close(), 0)

    def test_set_name_and_playground_find_the_files(self):
        os.remove(os.path.join(self.root, "recipes", "amp.json"))
        script = Script(MAX_RUNNER)
        try:
            script.call("set_name", "amp")
            self.assertEqual(script.until("set_name")[-1], {"out": ["set_name", "amp"]})  # no playground: no search yet
            script.call("playground", self.root)
            said = script.until("no_buffer_panel", "no_buffer_process", "load_buffer_process")
            self.assertEqual([m["out"] for m in said], [["playground", self.root], ["amp", "no_buffer_panel", "amp.json"]])
            self.assertEqual(script.until("load")[-1]["out"], ["load", "amp.py"])   # the code found: loaded
            with open(os.path.join(self.root, "recipes", "amp.json"), "w") as f:
                json.dump({"params": {"gain_db": {"type": "slider", "range": [-24, 6], "value": -6}}}, f)
            script.call("playground", self.root)
            self.assertEqual(script.until("load_buffer_process")[-1]["out"], ["amp", "load_buffer_process", "amp.json"])
            self.assertEqual(script.until("load")[-1]["out"], ["load", "amp.py"])

            script.call("buffer_process_source", self.source)          # no name: the set one
            script.call("buffer_process_target", "amp", self.target)   # name-first still works
            script.call("buffer_process_run")
            self.assertEqual(script.until("processed", "process_error")[-1]["out"][:2], ["amp", "processed"])
            script.call("buffer_process_param", "gain_db", 0)           # auto_dump 0: kept until the bang
            script.call("buffer_process_run")
            script.until("processed")
            self.assertAlmostEqual(float(self.ShmBuffer(self.target + ".1").array[0, 0]), 0.5, places=5)

            script.call("set_name", "other")                            # a new name: searched at once
            said = script.until("no_buffer_process")
            self.assertEqual([m["out"] for m in said], [["set_name", "other"], ["other", "no_buffer_process", "other.py"]])
        finally:
            self.assertEqual(script.close(), 0)


if __name__ == "__main__":
    unittest.main()
