"""Where the material choice listens (2026-12-04): toward by ONE rule-chosen way, not every way measured;
the options spread over materials by MFCC and descriptors ("very different bells"), not CLAP."""

import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bach_mcp", "audio_processing"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bach_mcp", "audio_processing", "library"))

import audio_compose as C  # noqa: E402

SR = 48000.0


def tone(hz, ms=400):
    t = np.arange(int(SR * ms / 1000)) / SR
    return C.Sound(0.3 * np.sin(2 * np.pi * hz * t)[:, None].astype(np.float32), SR)


class FakeUnit:
    COLUMNS = ("mfcc_mean", "pitch", "centroid_mean", "flatness_mean", "attack_ms", "duration_ms")

    def __init__(self, key, file, values):
        self.key, self.file, self.values = key, file, values
        self.corpus = SimpleNamespace(columns=self.COLUMNS, path="db")
        self.similarity = None

    def get(self, name, default=None):
        return self.values.get(name, default)


def bell(key, mfcc, pitch, centroid, attack=5.0):
    return FakeUnit(key, key, {"mfcc_mean": np.array(mfcc, dtype=np.float32), "pitch": pitch,
                               "centroid_mean": centroid, "flatness_mean": 0.05, "attack_ms": attack,
                               "duration_ms": 2000.0})


class RuleWayTests(unittest.TestCase):
    def test_one_way_by_rule(self):
        dark, bright = tone(200), tone(3000)
        far = C._rule_ways(dark, {"text": "x"}, bright, 1.0, C.WAYS)
        self.assertEqual(len(far), 1)
        self.assertTrue(far[0][0].startswith("formant +"))          # the reference is brighter: up
        near = C._rule_ways(dark, {"text": "x"}, tone(210), 1.0, C.WAYS)
        self.assertEqual([w[0][:8] for w in near], ["spectrum"])
        self.assertEqual(C._rule_ways(dark, {"text": "x"}, None, 1.0, C.WAYS), [])
        refused = C._rule_ways(dark, {"text": "x"}, tone(210), 1.0, ["formant", "tilt"])   # spectrum refused
        self.assertEqual(len(refused), 1)
        self.assertIn("highshelf", refused[0][0])

    def test_toward_measures_one_way_and_keeps_it_only_when_heard(self):
        scores = iter([0.5, 0.53])   # as found, after its one way: +0.03, under KEEP_GAIN

        def closeness(s, t, e=None):
            return next(scores)
        ref = tone(3000)
        with mock.patch.object(C, "_measurer", return_value=None), \
                mock.patch.object(C, "_closeness", side_effect=closeness), \
                mock.patch.object(C, "_reference", return_value=ref), \
                mock.patch.object(C, "_negative", return_value=([], frozenset())):
            C._toward.clear()
            out = C.toward(tone(200), "a bell")
        args = out.history[-1]["args"]
        self.assertEqual(len(args["tried"]), 2)                     # as found + one way
        self.assertEqual(args["way"], "as found")


class SpreadByDescriptorsTests(unittest.TestCase):
    def test_different_bells_by_mfcc_and_register(self):
        start = bell("a", [1, 0, 0], 7200, 2000)
        twin = bell("b", [1.01, 0, 0], 7210, 2010)                  # nearly the same bell
        low = bell("c", [0, 1, 0], 4800, 800, attack=40)            # another bell entirely
        high = bell("d", [0, 0, 1], 9600, 5000, attack=1)
        units = [start, twin, low, high]
        v = C._descriptor_vectors(units)
        self.assertLess(np.linalg.norm(v["a"] - v["b"]), np.linalg.norm(v["a"] - v["c"]) / 3)
        taken = C._far_apart(units, 3, start)
        self.assertEqual([u.key for u in taken][0], "a")
        self.assertNotIn("b", [u.key for u in taken])               # the twin is never the next option

    def test_no_descriptors_falls_back(self):
        plain = [FakeUnit(k, k, {}) for k in ("a", "b")]
        for u in plain:
            u.corpus = SimpleNamespace(columns=(), path="db")
        self.assertEqual(C._descriptor_vectors(plain), {})


class CallCacheTests(unittest.TestCase):
    """The calls' cache (audio_compose._cached_call): a re-run from it is the run without it."""

    def setUp(self):
        C.clear_call_cache()
        self.addCleanup(C.clear_call_cache)
        os.environ.pop("BACH_MCP_CALL_CACHE", None)

    def run_twice(self, cache: bool):
        os.environ["BACH_MCP_CALL_CACHE"] = "1" if cache else "0"
        self.addCleanup(os.environ.pop, "BACH_MCP_CALL_CACHE", None)
        out = []
        for _ in range(2):
            C.ac.start_chances({"seed": 3, "variation": 1})
            s = tone(220, ms=1500)
            a = s.grains(1500, heads=4, pitch_jitter=30)      # draws chances
            b = s.grains(1500, heads=4, pitch_jitter=30)      # draws the next ones
            out.append((a.samples, b.samples, C.ac.chances().random()))
        return out

    def test_cached_is_the_same_and_leaves_the_chances_where_they_were(self):
        with mock.patch.object(C, "CALL_CACHE_MIN_S", 0.0):
            cached = self.run_twice(True)
            plain = self.run_twice(False)
        for (a, b, r), (pa, pb, pr) in zip(cached, plain):
            np.testing.assert_array_equal(a, pa)
            np.testing.assert_array_equal(b, pb)
            self.assertEqual(r, pr)                                  # later draws as without the cache
        self.assertFalse(np.array_equal(cached[0][0], cached[0][1]))  # two calls, two draws: not one kept for both
        self.assertTrue(C._calls)

    def test_handed_out_as_copies(self):
        with mock.patch.object(C, "CALL_CACHE_MIN_S", 0.0):
            s = tone(220)
            first = s.formant(300)
            first.samples[:] = 0                                     # what a caller does to it
            again = s.formant(300)
        self.assertGreater(float(np.abs(again.samples).max()), 0.01)

    def test_off_during_the_effect_audit(self):
        audit = SimpleNamespace(_state=SimpleNamespace(mode="bypass"))
        # both names: the package's module is looked up first (another test may have imported it)
        with mock.patch.dict(sys.modules, {"effect_audit": audit, "bach_mcp.audio_processing.effect_audit": audit}):
            self.assertFalse(C._cache_on())
        self.assertTrue(C._cache_on())


if __name__ == "__main__":
    unittest.main()
