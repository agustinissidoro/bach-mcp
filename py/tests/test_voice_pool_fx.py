"""A voice over thousands of files (read only when an event needs one, within a memory budget) and
effects per event, per section and per file (2026-12-04): each sound with each chain made once."""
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


def tone(hz, ms=200):
    t = np.arange(int(ms / 1000 * SR)) / SR
    return (np.sin(2 * np.pi * hz * t) * np.exp(-t * 15))[:, None].astype(np.float32)


class FakeUnit:
    """A database unit: read (sound()) only when asked; its descriptors there unread."""
    reads = 0

    def __init__(self, k):
        self.k, self.hz = k, 200.0 + 3.0 * k
        self.values = {"centroid_mean": self.hz}

    def __getitem__(self, name):
        return self.values[name]

    def source(self):
        return {"unit": f"u{self.k}", "path": f"f{self.k}.wav"}

    def sound(self, sr):
        FakeUnit.reads += 1
        return C.Sound(tone(self.hz), sr, [self.source()])


class LazyPool(unittest.TestCase):
    def setUp(self):
        FakeUnit.reads = 0
        self.units = [FakeUnit(k) for k in range(3000)]

    def test_thousands_read_only_as_needed(self):
        v = C.voice(self.units, vary=0.3)
        self.assertEqual(FakeUnit.reads, 0)                       # making the voice reads nothing
        cv = C.Canvas(SR, length_ms=3000)
        played = cv.layer("a").play(cv.events(density=10), v)
        used = {e["sound"] for e in played}
        self.assertLessEqual(FakeUnit.reads, len(used) + S.CARRY_SAMPLE)
        self.assertTrue(np.isfinite(cv.render()).all())
        files = {x["path"] for p in cv.placed for x in p["sources"]}
        self.assertEqual(files, {f"f{i}.wav" for i in used})      # sources without reading

    def test_a_small_budget_gives_the_same_sound(self):
        def once(mb):
            C.rng({"seed": 4, "variation": 1})
            cv = C.Canvas(SR, length_ms=4000)
            v = S.Voice(self.units[:300], vary=0.5, memory_mb=mb)
            cv.layer("a").play(cv.events(density=30), v)
            return cv.render(), v
        big, _ = once(1024)
        small, v = once(1)
        np.testing.assert_array_equal(big, small)
        self.assertLessEqual(v.kept.bytes, 2 ** 20 + max(a.nbytes for a in v.kept.items.values()))


class Effects(unittest.TestCase):
    def setUp(self):
        self.pool = [C.Sound(tone(f), SR, [{"path": str(f)}]) for f in (300, 500, 800, 1300)]
        self.calls = []

        def quiet(s):
            self.calls.append("quiet")
            return s.gain(-20)

        def back(s):
            self.calls.append("back")
            return C.Sound(s.samples[::-1].copy(), s.sr, s.sources)
        self.fx = {"quiet": quiet, "back": back}

    def test_per_event_and_per_section(self):
        cv = C.Canvas(SR, length_ms=4000)
        ev = cv.events(times=[100, 900, 1700, 2500, 3300]).set("sound", 0)
        ev.set("fx", "quiet", start_ms=2000)                      # a section
        ev[0]["fx"] = ["back", "quiet"]                           # one event, a chain in order
        played = cv.layer("a").play(ev, C.voice(self.pool, vary=0.0, fx=self.fx), pan=0, steady=0)
        self.assertEqual([e.get("fx") for e in played], [["back", "quiet"], None, None, ["quiet"], ["quiet"]])
        loud = {e["at_ms"]: e for e in played}
        y = cv.render()
        at = lambda ms: float(np.abs(y[int(ms * SR / 1000):int((ms + 150) * SR / 1000)]).max())
        self.assertGreater(at(900), at(2500) * 5)                 # the quiet ones are quieter
        self.assertEqual(self.calls.count("quiet"), 2)            # sound 0 plain chain once, back+quiet once
        self.assertEqual(self.calls.count("back"), 1)
        self.assertTrue(loud)

    def test_per_file(self):
        cv = C.Canvas(SR, length_ms=3000)
        v = C.voice(self.pool, fx=self.fx, fx_of=lambda s, i: "quiet" if i % 2 else None)
        played = cv.layer("a").play(cv.events(density=8), v)
        for e in played:
            self.assertEqual(e.get("fx"), ["quiet"] if e["sound"] % 2 else None)
        self.assertLessEqual(self.calls.count("quiet"), 2)        # once per file that has it

    def test_unknown_name(self):
        cv = C.Canvas(SR, length_ms=1000)
        with self.assertRaises(ValueError):
            cv.layer("a").play(cv.events(times=[10]).set("fx", "ring"), C.voice(self.pool, fx=self.fx))

    def test_set_a_section_only(self):
        ev = S.Events([{"at_ms": t} for t in (0, 500, 1000, 1500)], 2000)
        ev.set("gain_db", [[0, 0], [1, -10]], start_ms=500, end_ms=1500)
        self.assertEqual(["gain_db" in e for e in ev], [False, True, True, False])
        self.assertAlmostEqual(ev[2]["gain_db"], -5.0, places=3)
        ev.set("fx", "shift+ring", start_ms=1000)                 # a chain for all: one string
        self.assertEqual([e.get("fx") for e in ev], [None, None, "shift+ring", "shift+ring"])
        ev.set("fx", ["shift", "ring"], start_ms=1000)            # a list: always one value per event
        self.assertEqual([e.get("fx") for e in ev], [None, None, "shift", "ring"])
        with self.assertRaises(ValueError) as said:               # never read by the number of events
            ev.set("fx", ["shift", "ring", "shift"])
        self.assertIn('ev.set("fx", "shift+ring+shift")', str(said.exception))

    def test_chain_in_one_string(self):
        cv = C.Canvas(SR, length_ms=1000)
        ev = cv.events(times=[0, 300]).set("fx", "quiet+back")
        played = cv.layer("a").play(ev, C.voice(self.pool, fx=self.fx))
        self.assertEqual([e.get("fx") for e in played], [["quiet", "back"]] * 2)

    def test_a_name_drawn_per_event(self):
        """2026-12-06: names drawn per event (repeats, None) were read as one chain of all of them on every event,
        and an event's None fx crashed play's summary ('NoneType' object is not iterable)."""
        ev = S.Events([{"at_ms": t} for t in (0, 200, 400, 600)], 1000)
        ev.set("fx", ["shift", "ring", "shift", "ring"])
        self.assertEqual([e.get("fx") for e in ev], ["shift", "ring", "shift", "ring"])
        cv = C.Canvas(SR, length_ms=1000)
        ev = cv.events(times=[0, 200, 400, 600]).set("fx", ["quiet", None, "back", None])
        self.assertEqual([e.get("fx") for e in ev], ["quiet", None, "back", None])
        cv.layer("a").play(ev, C.voice(self.pool, fx=self.fx))


if __name__ == "__main__":
    unittest.main()
