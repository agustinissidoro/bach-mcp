"""An explored run (the setting explore): versions rendered on several worker processes, the silent and
those furthest from the words dropped, the most different kept (explore.choose), placed into the target."""

import os
import sys
import threading
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from bach_mcp.audio_processing import explore  # noqa: E402
from bach_mcp.audio_processing.worker import fingerprint  # noqa: E402
from bach_mcp.utilities.shmbuffer import PShmBuffer  # noqa: E402
from tests import test_buffer_process as tbp  # noqa: E402
from tests.test_buffer_process import first_of, shm_name  # noqa: E402


def fp(desc, match=None, clap=None):
    return {"silent": False, "desc": list(desc), "clap": clap, "match": match}


class ChooseTests(unittest.TestCase):

    def test_the_most_different_from_option_one(self):
        anchor = fp([0, 0])
        versions = [(2, fp([0.1, 0])), (3, fp([5, 5])), (4, fp([-5, 5])), (5, fp([0, 0.1]))]
        self.assertEqual(sorted(explore.choose(anchor, versions, 2)["chosen"]), [3, 4])   # not the near ones

    def test_far_from_the_words_and_silent_go_first(self):
        versions = [(k, fp([k, -k], match=0.1 * k)) for k in range(2, 12)] + [(12, {"silent": True})]
        picked = explore.choose(fp([0, 0]), versions, 3)
        self.assertEqual(picked["silent"], 1)
        self.assertEqual(picked["far"], 3)                                  # DROP_FAR of ten
        self.assertTrue(all(k >= 5 for k in picked["chosen"]))

    def test_never_fewer_than_asked(self):
        versions = [(2, {"silent": True}), (3, {"silent": True}), (4, fp([1, 1]))]
        self.assertEqual(len(explore.choose(None, versions, 3)["chosen"]), 3)

    def test_clap_counts_when_everyone_has_it(self):
        a, b = [1.0, 0.0], [0.0, 1.0]
        versions = [(2, fp([0, 0], clap=a)), (3, fp([0, 0], clap=b)), (4, fp([0, 0], clap=a))]
        self.assertEqual(explore.choose(fp([0, 0], clap=a), versions, 1)["chosen"], [3])

    def test_fingerprints_tell_sounds_apart(self):
        sr = 22050
        t = np.arange(sr) / sr
        tone = (0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
        noise = (0.3 * np.random.default_rng(1).standard_normal(sr)).astype(np.float32)
        a, b, c = fingerprint(tone, sr), fingerprint(tone * 0.5, sr), fingerprint(noise, sr)
        self.assertTrue(fingerprint(np.zeros(sr, np.float32), sr)["silent"])
        self.assertEqual(explore.choose(a, [(2, b), (3, c)], 1)["chosen"], [3])
        self.assertFalse(fingerprint(tone[:50], sr)["silent"])               # a very short sound too


class CoresTests(unittest.TestCase):

    def test_strong_cores_leave_out_only_efficiency(self):
        from unittest import mock
        from bach_mcp.utilities import cores
        m5 = {"hw.nperflevels": "2", "hw.perflevel0.name": "Super", "hw.perflevel0.physicalcpu": "6",
              "hw.perflevel1.name": "Performance", "hw.perflevel1.physicalcpu": "12"}
        m1 = {"hw.nperflevels": "2", "hw.perflevel0.name": "Performance", "hw.perflevel0.physicalcpu": "8",
              "hw.perflevel1.name": "Efficiency", "hw.perflevel1.physicalcpu": "2"}
        for table, want in ((m5, 18), (m1, 8)):
            cores._found.clear()
            with mock.patch.object(cores, "_sysctl", lambda key, t=table: t.get(key, "")):
                self.assertEqual(cores.strong_cores(), want)
        cores._found.clear()


SPREAD = ("# Either a tone or noise, chosen by the spread.\nimport numpy as np\nimport audio_compose\n\n"
          "def process(x, sr, p):\n"
          "    rng = audio_compose.rng(p)\n"
          "    n = 4800\n"
          "    if p['kind'] == 'noise':\n"
          "        return (0.2 * rng.standard_normal((n, 1))).astype(np.float32)\n"
          "    t = np.arange(n) / sr\n"
          "    return (0.2 * np.sin(2 * np.pi * rng.uniform(200, 2000) * t))[:, None].astype(np.float32)\n")
KIND = {"kind": {"type": "menu", "options": ["tone", "noise"], "value": "tone"}}


class ExploredRunTests(tbp.Memory):
    setUp, say, write, wait = (tbp.RunnerTests.setUp, tbp.RunnerTests.say, tbp.RunnerTests.write,
                               tbp.RunnerTests.wait)

    def test_an_explored_run(self):
        import json
        source, _ = self.memory(frames=4800, channels=1)
        target = shm_name()
        self.cleanup_set(target)
        self.write("amp", SPREAD, KIND)
        with open(os.path.join(self.root, "recipes", "amp.json"), "w", encoding="utf-8") as f:
            json.dump({"description": "x", "params": KIND, "spread": {"kind": ["tone", "noise"]}}, f)
        self.runner.set_source("amp", source)
        self.runner.set_target("amp", target)
        self.assertIsNone(self.runner.set_setting("amp", "variations", ["3"]))
        self.runner.set_setting("amp", "plans", ["3"])   # plans on (the default is 1)
        self.assertIsNone(self.runner.set_setting("amp", "explore", ["4"]))
        self.runner.run("amp")
        self.assertIn("processed", self.wait())
        self.assertEqual(len(PShmBuffer(target)), 3)
        self.assertEqual([w for w in self.said if "processed" in w and "variations" not in w].__len__(), 1)
        self.assertTrue(any("explored 12 versions" in str(w) for w in self.said), self.said)
        flat = [float(np.mean(np.abs(np.diff(first_of(target, n).array[:, 0])))) for n in (1, 2, 3)]
        self.assertTrue(max(flat) > 0.05, flat)                              # noise among the kept (option 1: a tone)
        self.assertEqual(sorted(self.runner._instances["amp"].rendered), [1, 2, 3])   # each can be written again
        self.assertGreater(len(self.runner._instances["amp"].helpers), 0)    # rendered on more than one process


if __name__ == "__main__":
    unittest.main()
