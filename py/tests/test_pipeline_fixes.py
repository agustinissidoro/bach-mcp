"""The buffer run pipeline's fixes (2026-11-29 review): one batch at a time per instance (commit's and the
loop's), stop ends commit's batch, an older batch never runs after a new load, again asked during a batch
is kept, a failed option still says processed, the trail keeps variety and each option's units, the
listen's measures never refuse a file whose code ran, a refused or reloaded listen is dropped, a declared
variation 0, check() as a single run, no rate inherited from the target.
(Meant for py/tests; the repo path is set below.)"""

import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

PY = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, PY)

import numpy as np  # noqa: E402

from bach_mcp.audio_processing import runner as R  # noqa: E402
from bach_mcp.audio_processing import worker  # noqa: E402

RENDER = 0.15


class FakeWorkerTests(unittest.TestCase):
    """ProcessRunner with its worker replaced (_ask_now): the real locks, the real batch logic."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        os.makedirs(os.path.join(self.root, "recipes"))
        with open(os.path.join(self.root, "recipes", "x.py"), "w") as f:
            f.write("def process(x, sr, p):\n    return x\n")
        with open(os.path.join(self.root, "recipes", "x.json"), "w") as f:
            json.dump({"params": {"gain": {"type": "slider", "range": [0, 1], "value": 0.5}}}, f)
        self.said, self.log, self.fail_at = [], [], None
        self.runner = R.ProcessRunner(lambda *w: self.said.append(w), lambda: self.root, settle=0.01, quiet=0.05,
                                      analysis=False)
        self.addCleanup(self.runner.close)
        self.runner.set_auto("x", True)   # a panel change runs (auto_dump 1)
        self.runner.set_setting("x", "explore", ["1"])   # one option at a time: the batch path these tests are about
        workers = mock.patch.dict(os.environ, {"BACH_MCP_WORKERS": "1"})
        workers.start()
        self.addCleanup(workers.stop)
        self.runner._ask_now = self.fake

    def fake(self, instance, request):
        kind = next(iter(request))
        body = request[kind]
        if kind == "commit":
            self.log.append(("commit", None, None, None))
            return {"ok": True, "members": [{"ok": True, "ms": 1, "frames": 10, "channels": 1, "sr": 48000,
                                             "warnings": [], "member": 1, "materials": {}, "files": []}]}
        if kind in ("load", "forget"):
            self.log.append((kind, None, None, None))
            time.sleep(0.05)
            return {"ok": True}
        if kind == "overview":   # the page's overview after a batch: a run of an option, not a render
            self.log.append(("overview", None, None, body.get("option")))
            return {"ok": True}
        time.sleep(RENDER)
        self.log.append((threading.current_thread().name, body.get("option"), body.get("variation"),
                         body.get("values", {}).get("gain")))
        if self.fail_at == body.get("option"):
            return {"ok": False, "error": "boom"}
        option = body.get("option") or 1
        return {"ok": True, "ms": 1, "frames": 10, "channels": 1, "sr": 48000, "warnings": [],
                "member": body.get("member"), "materials": {"hit": [100 + option]}, "files": []}

    def idle(self, seconds=15):
        end = time.time() + seconds
        while time.time() < end:
            inst = self.runner._get("x")
            if inst.thread is None and not inst.wanted and not inst.busy:
                return
            time.sleep(0.02)
        self.fail("the runner never went idle")

    def renders(self):
        return [entry for entry in self.log if entry[1] is not None]

    def test_stop_ends_commit_s_batch(self):
        t = threading.Thread(target=self.runner.commit, args=("x",))
        t.start()
        time.sleep(RENDER * 1.5)
        self.runner.stop("x")
        t.join(10)
        self.assertLess(len(self.renders()), 3, self.log)
        self.assertIn(("x", "process_stopped"), [w[:2] for w in self.said])

    def test_a_panel_change_during_commit_s_batch_waits_and_supersedes_it(self):
        t = threading.Thread(target=self.runner.commit, args=("x",))
        t.start()
        time.sleep(RENDER * 1.5)
        self.runner.set_param("x", "gain", ["0.9"])
        t.join(10)
        self.idle()
        gains = [entry[3] for entry in self.renders()]
        first_new = gains.index(0.9)
        self.assertTrue(all(g == 0.9 for g in gains[first_new:]), gains)   # never interleaved
        self.assertLess(first_new, 3, gains)                                 # commit's batch ended early
        self.assertEqual(len(gains) - first_new, 6)                          # the new batch whole

    def test_an_older_batch_never_runs_after_a_new_load(self):
        self.runner.run("x")
        time.sleep(RENDER * 1.5)
        self.runner.load("x")
        loaded = self.log.index(("load", None, None, None))
        self.idle()
        self.assertEqual([e for e in self.log[loaded:] if e[1] is not None], [], self.log)
        self.assertEqual([e for e in self.log[loaded:] if e[0] == "overview"], [], self.log)   # nor its overview
        self.assertEqual(self.runner._get("x").rendered, {})   # nothing of the old batch kept

    def test_a_failed_option_still_says_what_was_rendered(self):
        self.fail_at = 3
        self.runner.run("x")
        self.idle()
        words = [w[1] for w in self.said]
        self.assertIn("process_error", words)
        self.assertIn(("x", "processed_variations", 2), self.said)
        self.assertIn("processed", words)

    def test_a_refused_commit_drops_the_listen(self):
        self.runner.set_param("x", "gain", ["0.2"])
        self.assertFalse(self.runner.commit("x"))
        self.assertIn(("forget", None, None, None), self.log)
        self.idle()

    def test_a_load_clears_what_was_rendered(self):
        self.runner.run("x")
        self.idle()
        self.assertTrue(self.runner._get("x").rendered)
        self.runner.load("x")
        self.assertEqual(self.runner._get("x").rendered, {})


class WorkerFixTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.addCleanup(worker._pending.clear)

    def recipe(self, code, name="r"):
        path = os.path.join(self.root, f"{name}.py")
        with open(path, "w") as f:
            f.write(code)
        return path

    def test_a_declared_variation_0_is_the_batch_s_base(self):
        self.assertEqual(worker._base({"spec": {"variation": {"type": "slider", "value": 0}}}), 0)
        self.assertEqual(worker._base({"spec": {}}), 1)

    def test_no_rate_from_the_target(self):
        x, sr = worker._source("no-such-source-memory", "no-such-target")
        self.assertEqual((len(x), sr), (0, worker.TEST_SR))

    def test_check_runs_as_a_single_run(self):
        import audio_compose
        path = self.recipe("import audio_compose\nSEEN = []\ndef process(x, sr, p):\n"
                           "    SEEN.append(audio_compose.batch()['option'])\n    return x\n")
        audio_compose.set_batch(5, 6, 1.0, 1)
        self.addCleanup(audio_compose.set_batch)
        worker.check(path, {})
        fn = worker.load(path)
        self.assertEqual(set(fn.__globals__["SEEN"]), {1})

    def test_a_load_drops_the_listen_unless_commit_s(self):
        path = self.recipe("def process(x, sr, p):\n    return x\n")
        worker._pending.update(y=np.zeros((1, 1), np.float32), file=path)
        worker.load_file({"file": path, "keep_listen": True})
        self.assertIn("y", worker._pending)
        worker.load_file({"file": path})
        self.assertNotIn("y", worker._pending)
        worker._pending.update(y=np.zeros((1, 1), np.float32))
        worker.forget({})
        self.assertNotIn("y", worker._pending)

    def test_the_listen_s_measures_never_refuse_the_file(self):
        path = self.recipe("import numpy as np\ndef process(x, sr, p):\n    return x * 0.5\n")
        sound = (np.sin(np.arange(4800) / 10.0)[:, None] * 0.3).astype(np.float32)
        real = worker._source, worker.material_check, worker.options_check, worker.quality_ends

        def broken(*a, **k):
            raise RuntimeError("no measure today")
        worker._source = lambda source, target: (sound, 48000.0)
        worker.material_check = worker.options_check = worker.quality_ends = broken
        try:
            answer = worker.listen({"file": path, "spec": {}, "values": {}, "source": "s", "target": "t",
                                    "check": False, "batch_options": 3, "qualities": {"q": {}}, "models": {},
                                    "full_listen": True})
        finally:
            worker._source, worker.material_check, worker.options_check, worker.quality_ends = real
        self.assertTrue(answer["ok"], answer)
        self.assertIn("not measured", answer["materials_check"]["line"])
        self.assertIn("not measured", answer["options_check"])
        self.assertIn("not measured", answer["qualities"][0])
        self.assertIn("y", worker._pending)


if __name__ == "__main__":
    unittest.main()
