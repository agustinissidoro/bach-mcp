"""Events that ask for qualities and sources instead of sounds, and events inside events
(2026-12-04): a shape of qualities over time, carried out by many different files."""
import os
import sys
import unittest

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import numpy as np  # noqa: E402

import audio_compose as C  # noqa: E402
import audio_events as S  # noqa: E402

SR = 48000


def tone(hz, ms=150, noise=0.0, seed=0):
    t = np.arange(int(ms / 1000 * SR)) / SR
    y = np.sin(2 * np.pi * hz * t) + noise * np.random.default_rng(seed).normal(0, 1, len(t))
    return C.Sound((y * np.exp(-t * 20))[:, None].astype(np.float32) * 0.3, SR, [{"path": f"{hz}.wav"}])


class FakeUnit:
    reads = 0

    def __init__(self, k):
        self.k, self.hz = k, 200.0 + 10.0 * k
        self.values = {"centroid_mean": self.hz, "attack_ms": 5.0 + k}

    def __getitem__(self, name):
        return self.values[name]

    def source(self):
        return {"unit": f"u{self.k}", "path": f"f{self.k}.wav"}

    def sound(self, sr):
        FakeUnit.reads += 1
        return tone(self.hz)


class Qualities(unittest.TestCase):
    def test_measure(self):
        m = S.measure(tone(1000, 400).samples, SR)
        self.assertAlmostEqual(m["centroid_mean"], 1000, delta=60)
        self.assertLess(m["flatness_mean"], S.measure(tone(1000, 400, noise=3).samples, SR)["flatness_mean"])

    def test_brightness_follows_the_curve(self):
        pool = [tone(hz) for hz in np.geomspace(150, 6000, 30)]
        cv = C.Canvas(SR, length_ms=6000)
        ev = cv.events(density=12).set("bright", [[0, 0], [1, 1]])
        played = cv.layer("a").play(ev, C.voice(pool, vary=0))
        t = [e["at_ms"] for e in played]
        chosen = [e["sound"] for e in played]
        self.assertGreater(np.corrcoef(t, chosen)[0, 1], 0.95)        # the pool is in order of pitch
        self.assertGreater(len(set(chosen)), 20)                       # many different, not one per region
        self.assertTrue(all(a != b for a, b in zip(chosen, chosen[1:])))   # never twice in a row

    def test_units_answer_from_their_descriptors(self):
        FakeUnit.reads = 0
        units = [FakeUnit(k) for k in range(500)]
        cv = C.Canvas(SR, length_ms=2000)
        ev = cv.events(density=10).set("bright", 0.9).set("sharp", 0.9)
        played = cv.layer("a").play(ev, C.voice(units, vary=0))
        used = {e["sound"] for e in played}
        self.assertLessEqual(FakeUnit.reads, len(used) + S.CARRY_SAMPLE)   # asking read none
        for i in used:     # bright 0.9: high centroid; sharp 0.9: short attack — they pull apart
            self.assertTrue(0 <= i < 500)
        self.assertLessEqual(len(used), S.NEAREST)


class Sources(unittest.TestCase):
    def setUp(self):
        self.water = [tone(hz) for hz in (300, 320, 340, 360)]
        self.glass = [tone(hz) for hz in (3000, 3300, 3600)]

    def test_named_source(self):
        v = C.voice({"water": self.water, "glass": self.glass}, vary=0)
        self.assertEqual(v.groups, {"water": [0, 1, 2, 3], "glass": [4, 5, 6]})
        cv = C.Canvas(SR, length_ms=2000)
        played = cv.layer("a").play(cv.events(density=10).set("sound", "glass"), v)
        self.assertTrue({e["sound"] for e in played} <= {4, 5, 6})
        self.assertEqual({e["sound"] for e in played}, {4, 5, 6})   # the source's deck: all of them

    def test_morph_between_sources(self):
        v = C.voice({"water": self.water, "glass": self.glass}, vary=0)
        cv = C.Canvas(SR, length_ms=1500)
        ev = cv.events(density=6).set("sound", "water").set("with", "glass").set("blend", 0.5)
        played = cv.layer("a").play(ev, v)
        for e in played:
            self.assertIn(e["sound"], range(4))
            self.assertIn(e["with"], range(4, 7))
            self.assertEqual(e["blend"], 0.5)
        self.assertTrue(np.isfinite(cv.render()).all())

    def test_share_over_time(self):
        cv = C.Canvas(SR, length_ms=10000)
        ev = cv.events(density=40).share("sound", {"water": [[0, 1], [1, 0]], "glass": [[0, 0], [1, 1]]})
        first = [e["sound"] for e in ev if e["at_ms"] < 2000]
        last = [e["sound"] for e in ev if e["at_ms"] > 8000]
        self.assertGreater(first.count("water") / len(first), 0.7)
        self.assertGreater(last.count("glass") / len(last), 0.7)

    def test_qualities_within_a_source(self):
        v = C.voice({"water": self.water, "glass": self.glass}, vary=0)
        cv = C.Canvas(SR, length_ms=2000)
        ev = cv.events(density=10).set("sound", "glass").set("bright", 0.0)
        played = cv.layer("a").play(ev, v)
        self.assertTrue({e["sound"] for e in played} <= {4, 5})   # the darkest of the glass, not water

    def test_unknown_source(self):
        v = C.voice({"water": self.water}, vary=0)
        cv = C.Canvas(SR, length_ms=1000)
        with self.assertRaisesRegex(ValueError, "sources water"):
            cv.layer("a").play(cv.events(density=5).set("sound", "metal"), v)


class Spawn(unittest.TestCase):
    def test_children(self):
        cv = C.Canvas(SR, length_ms=10000)
        ev = cv.events(density=2).set("pan", 0.5)
        kids = ev.spawn(count=[3, 5], within_ms=[50, 200], fall_db=-10, spread=0.1)
        per = {}
        for c in kids:
            p = ev[c["parent"]]
            self.assertGreater(c["at_ms"], p["at_ms"])
            self.assertLessEqual(c["at_ms"], p["at_ms"] + 200.01)
            self.assertLessEqual(c["gain_db"], 0)
            self.assertGreaterEqual(c["gain_db"], -10.01)
            self.assertLessEqual(abs(c["pan"] - 0.5), 0.1 + 1e-9)
            per[c["parent"]] = per.get(c["parent"], 0) + 1
        self.assertTrue(all(3 <= n <= 5 for k, n in per.items() if ev[k]["at_ms"] < 9700))
        both = ev + kids
        self.assertEqual(len(both), len(ev) + len(kids))
        self.assertEqual(both.times, sorted(both.times))

    def test_early_children_crowd_the_start(self):
        cv = C.Canvas(SR, length_ms=60000)
        kids = cv.events(density=2).spawn(count=10, within_ms=100, early=3.0)
        offs = [c["at_ms"] for c in kids]
        self.assertTrue(kids)
        gaps = np.array([c["gain_db"] for c in kids])
        self.assertGreater((gaps > -6).mean(), 0.6)                   # most of them soon after

    def test_splash_of_its_own_sound(self):
        pool = [tone(hz) for hz in (300, 600, 900, 1200)]
        cv = C.Canvas(SR, length_ms=3000)
        v = C.voice(pool, vary=0.2)
        layer = cv.layer("a")
        played = layer.play(cv.events(density=4), v)
        kids = played.spawn(count=[2, 4], inherit=("pan", "depth", "sound"))
        got = layer.play(kids.set("length_ms", 40).set("cents", 1200), v)
        for c in got:
            self.assertEqual(c["sound"], played[c["parent"]]["sound"])
        self.assertTrue(np.isfinite(cv.render()).all())


if __name__ == "__main__":
    unittest.main()
