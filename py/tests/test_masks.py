"""Masks (audio_mask): the format's four kinds, what a recipe reads of them, events reading a lane at
their own times in any section, the refusals, the runner reading them from the instance's shmdict, and
the run's length they give.
Run: python -m unittest discover -s py/tests"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import numpy as np  # noqa: E402

import audio_compose as C  # noqa: E402
import audio_core as ac  # noqa: E402
import audio_mask as M  # noqa: E402

SR = 48000


class Lanes(unittest.TestCase):
    def tearDown(self):
        M.set_masks(None)

    def test_points_ramp_range_log(self):
        m = M.parse({"name": "d", "points": [[0, 0], [10000, 1]], "range": [2, 32], "log": True})
        self.assertEqual(m.kind, "lane")
        self.assertEqual(m.span_ms, 10000)
        np.testing.assert_allclose(m.at([0, 5000, 10000, 20000]), [2, 8, 32, 32])   # geometric; held after
        ramp = M.parse({"name": "r", "points": [[0, 0.5]], "ramp": [[0, 0], [0.5, 1], [1, 1]]})
        np.testing.assert_allclose(ramp.at([0, 999]), [1, 1])

    def test_values_every_step(self):
        m = M.parse({"name": "v", "values": [0, 1, 0], "step_ms": 100})
        np.testing.assert_allclose(m.at([0, 50, 100, 200, 500]), [0, 0.5, 1, 0, 0])
        self.assertEqual(m.span_ms, 200)

    def test_a_curve_read_in_ms_from_the_start(self):
        m = M.parse({"name": "v", "points": [[0, 0], [1000, 1]]})
        v = ac.values(m, 2001, 1000.0)          # a treatment reads 2 s of it, one value a ms
        self.assertAlmostEqual(v[500], 0.5)
        self.assertAlmostEqual(v[2000], 1.0)
        w = ac.values(m.window(500), 501, 1000.0)
        self.assertAlmostEqual(w[0], 0.5)
        self.assertAlmostEqual(w[500], 1.0)

    def test_arithmetic_keeps_a_lane(self):
        a = M.parse({"name": "a", "points": [[0, 1], [1000, 0]]})
        b = M.parse({"name": "b", "points": [[0, 0.5]]})
        c = a * b + 1
        self.assertIsInstance(c, M.Lane)
        np.testing.assert_allclose(c.at([0, 1000]), [1.5, 1.0])
        np.testing.assert_allclose(a.invert().at([0, 1000]), [0, 1])
        np.testing.assert_allclose(a.guide(0.0, 0.5).at([0, 1000]), [0.5, 0.0])
        np.testing.assert_allclose(a.fit(500).at([250]), [0.5])

    def test_events_read_it_at_their_own_times(self):
        M.set_masks({"gain": {"points": [[0, -40], [10000, 0]]},
                     "density": {"points": [[0, 0], [4999, 0], [5000, 40], [10000, 40]]}})
        canvas = C.Canvas(SR, length_ms=10000)
        ev = canvas.events(density=ac.mask("density"), start_ms=2000, end_ms=10000, regularity=1.0)
        self.assertTrue(all(e["at_ms"] >= 4990 for e in ev), "no events where the mask says none")
        self.assertGreater(len(ev), 150)
        ev.set("gain_db", ac.mask("gain"))
        for e in ev:   # read at the result's time, not the section's
            self.assertAlmostEqual(e["gain_db"], -40 + 40 * e["at_ms"] / 10000, places=6)
        kept = ev.thin(M.parse({"name": "k", "points": [[0, 1], [7499, 1], [7500, 0]]}))
        self.assertTrue(all(e["at_ms"] < 7500 for e in kept))


def _violin():
    """Out to 5 s, a sharp entrance to 0.7, held to 10 s, thinning to 0.2 over 10 s, held, cut at 25 s."""
    vals = []
    for t in np.arange(0, 30001, 50):
        vals.append(0 if t < 5000 else 0.7 if t < 10000 else 0.7 - 0.5 * (t - 10000) / 10000 if t < 20000
                    else 0.2 if t < 25000 else 0)
    return M.parse({"name": "violin", "step_ms": 50, "values": vals})


class Shape(unittest.TestCase):
    """What the drawing says beyond its values: level (at), slope, sharp steps, held stretches."""

    def test_edges_are_sharp_steps_only(self):
        m = _violin()
        e = m.edges()
        self.assertEqual([(x["rise"], x["from"], x["to"]) for x in e], [(True, 0.0, 0.7), (False, 0.2, 0.0)])
        self.assertAlmostEqual(e[0]["at_ms"], 5000, delta=60)
        self.assertAlmostEqual(e[1]["at_ms"], 25000, delta=60)
        ramp = M.parse({"name": "r", "points": [[0, 0], [1000, 0], [2000, 0.8], [5000, 0.8]]})
        self.assertEqual(ramp.edges(), [], "a gradient over a second is no step")
        soft = M.parse({"name": "s", "points": [[0, 0], [1000, 0], [1150, 0.6], [5000, 0.6]]})
        self.assertEqual([x["rise"] for x in soft.edges()], [True], "a soft brush's step (150 ms) still is")
        small = M.parse({"name": "x", "points": [[0, 0.4], [1000, 0.4], [1010, 0.55], [3000, 0.55]]})
        self.assertEqual(small.edges(), [], "a small step that stays present is not an entrance")

    def test_shape_parts(self):
        kinds = [(p["kind"], p["from_ms"], p["to_ms"]) for p in _violin().shape()]
        self.assertEqual([k for k, _, _ in kinds], ["out", "enter", "hold", "fall", "hold", "cut", "out"])
        for (_, _, end), (_, start, _) in zip(kinds, kinds[1:]):
            self.assertLessEqual(start - end, 20, "the parts meet")

    def test_plateaus_and_active(self):
        m = _violin()
        held = m.plateaus()
        self.assertEqual([round(p[2], 1) for p in held], [0.0, 0.7, 0.2, 0.0])
        self.assertEqual(len(m.active()), 1)
        self.assertAlmostEqual(m.active()[0][0], 5000, delta=60)
        self.assertGreater(float(m.slope().at([15000])[0]), -0.06)
        self.assertLess(float(m.slope().at([15000])[0]), -0.04, "0.5 in 10 s: -0.05 a second")

    def test_mapping(self):
        m = _violin()
        np.testing.assert_allclose(m.gate().at([1000, 7000]), [0, 0.7])
        np.testing.assert_allclose(m.scale(2, 40, log=True).at([1000, 7000]), [2, 2 * 20 ** 0.7], rtol=1e-6)
        dens = m.map([[0.05, 0], [0.05, 1], [1, 30]])
        self.assertEqual(float(dens.at([1000])[0]), 0.0, "out: no events")
        self.assertAlmostEqual(float(dens.at([7000])[0]), 1 + 29 * (0.65 / 0.95), places=5)
        with self.assertRaises(M.MaskError):
            m.scale(0, 10, log=True)

    def test_events_enter_at_the_edges(self):
        m = _violin()
        canvas = C.Canvas(SR, length_ms=30000)
        ev = canvas.events(density=m.map([[0.05, 0], [0.05, 2], [1, 20]]), edges=m, regularity=0.3)
        marked = [e for e in ev if "edge" in e]
        self.assertEqual(len(marked), 1, "the entrance only, not the cut")
        at = marked[0]["at_ms"]
        self.assertAlmostEqual(marked[0]["edge"], 0.7)
        self.assertTrue(all(abs(e["at_ms"] - at) >= 40 for e in ev if "edge" not in e), "one attack there")
        self.assertFalse([e for e in ev if e["at_ms"] < 4900 or e["at_ms"] > 25100], "nothing while it is out")
        later = canvas.events(density=2, start_ms=10000, edges=m)
        self.assertFalse([e for e in later if "edge" in e], "an edge outside the span is not there")
        self.assertEqual([e["at_ms"] for e in canvas.events(density=0, edges=[1000, 2000])], [1000, 2000])


class Prompt(unittest.TestCase):
    """What the model gets: a [Masks] block and the skill's masks part, only when the instance has masks."""

    def setUp(self):
        from bach_mcp.audio_processing import worker
        self.worker = worker

    def tearDown(self):
        M.set_masks(None)
        self.worker.RUN_LENGTH[0] = None

    def violin(self):
        m = _violin()
        return {"name": "violin", "step_ms": 50, "values": [float(x) for x in m.at(np.arange(0, 30001, 50))],
                "about": "the violin's part"}

    def test_the_block_says_shape_and_length(self):
        text = self.worker.masks({"scope": {"masks": {"violin": self.violin()}}})["text"]
        self.assertIn("[The user's masks", text)
        self.assertIn("lasts 30000 ms (the longest mask)", text)
        self.assertIn("enter at 5 s (0 -> 0.7)", text)
        self.assertIn("fall 10 s - 20 s (0.7 -> 0.2)", text)
        self.assertIn('"the violin\'s part"', text)
        self.assertEqual(self.worker.masks({"scope": {}})["text"], "")
        bad = self.worker.masks({"scope": {"masks": {"bad": {"name": "bad", "values": [1, 2]}}}})["text"]
        self.assertIn("cannot be read", bad)

    def test_the_skill_part_only_with_masks(self):
        from bach_mcp.prompt.skill import settings_skill, skill_for
        with open(os.path.join(HERE, "..", "bach_mcp", "prompt", "BUFFER_SKILL.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn("mask", skill_for(text, "buffer", True, "buffer").lower())
        self.assertNotIn("**Masks**", settings_skill(text, "buffer", {"plans", "listen"}, "buffer"))
        part = settings_skill(text, "buffer", {"masks"}, "buffer")
        self.assertIn("**Masks**", part)
        self.assertIn("lane.shape(", part, "the masks' calls, exactly")
        self.assertNotIn("<!--", part)

    def test_the_hub_adds_them_only_with_masks(self):
        from bach_mcp.chat.hub import Hub
        from bach_mcp.config import Config
        from bach_mcp.tools.session import Target
        from bach_mcp.utilities.shmdict import ShmDict
        from bach_mcp.utilities.status import Status

        class Bridge:
            def send(self, text):
                return True

            def on_line(self, handler):
                pass

        hub = Hub(Bridge(), Status(Config(), Bridge(), "run"))
        self.addCleanup(hub.close)
        hub.processes.models = {}
        hub.processes.prompt_analysis = lambda name: ""
        with open(os.path.join(HERE, "..", "bach_mcp", "prompt", "BUFFER_SKILL.md"), encoding="utf-8") as f:
            skill = f.read()
        name = f"tmh{os.getpid() % 100000}"
        plain = hub._with_sound(name, Target(name, "buffer", "/tmp"), "strings", skill)
        self.assertNotIn("mask", plain.lower())
        shm = ShmDict.create(name, {"violin": self.violin()})
        self.addCleanup(shm.unlink)
        said = hub._with_sound(name, Target(name, "buffer", "/tmp"), "the violin mask guides the violin", skill)
        self.assertIn("[The user's masks", said)
        self.assertIn("**Masks**", said)

    def test_length_ms_may_be_read_when_the_run_gives_it(self):
        from bach_mcp.tools.buffer_process_tools import static_check
        code = ("# strings\nimport audio_core as ac\nimport audio_compose\n\ndef process(x, sr, p):\n"
                "    canvas = audio_compose.Canvas(sr, length_ms=p[\"length_ms\"])\n    v = ac.mask(\"violin\")\n"
                "    canvas.events(density=v.scale(1, 20, log=True), edges=v)\n    return canvas\n")
        self.assertIn("length_ms", static_check(code, set()).get("error", ""))
        self.assertTrue(static_check(code, set(), fixed_length=True)["ok"])


class _Unit:
    """A database unit's stand-in: key, measures (get), length."""
    corpus = None

    def __init__(self, key, lufs, attack_ms=50.0, sustain_ms=500.0, duration_ms=1000.0, centroid=1000.0):
        self.key, self.duration_ms = key, duration_ms
        self.values = {"lufs": lufs, "attack_ms": attack_ms, "sustain_ms": sustain_ms, "centroid_mean": centroid}

    def get(self, key, default=None):
        return self.values.get(key, default)


class Material(unittest.TestCase):
    """A role that follows a mask: its sounds spread over the levels the mask reaches; each event the sound
    that fits the mask's level and shape where it is."""

    def setUp(self):
        M.set_masks({"violin": {"step_ms": 50, "values": [float(x) for x in _violin().at(np.arange(0, 30001, 50))]}})
        C._selection.clear()

    def tearDown(self):
        M.set_masks(None)
        C._selection.clear()

    def test_spread_over_the_levels_the_mask_reaches(self):
        units = [_Unit(k, -50 + k) for k in range(40)]     # -50 .. -11 LUFS, in the role's order
        got = C._along("violin", {"follow": "violin"}, units, 4, [])
        ranges = C._follow_ranges["violin"]
        levels = [C.unit_level(u, ranges) for u in got]
        self.assertEqual(len(got), 4)
        self.assertEqual(levels, sorted(levels), "from its lowest level to its highest")
        self.assertAlmostEqual(levels[0], 0.2, delta=0.06)   # the mask is 0.2 .. 0.7 while present
        self.assertAlmostEqual(levels[-1], 0.7, delta=0.06)
        follow = C._selection["violin"]["follow"]
        self.assertEqual(follow["asks"], [0.2, 0.7])
        self.assertEqual(follow["covers"][1], round(levels[-1], 2))

    def test_along_says_what_changes(self):
        units = [_Unit(k, -20, centroid=500 + 100 * k) for k in range(40)]
        got = C._along("violin", {"follow": "violin", "along": {"centroid_mean": [4000, 500]}}, units, 2, [])
        self.assertGreater(got[0].values["centroid_mean"], got[1].values["centroid_mean"], "low: brighter, as asked")
        with self.assertRaises(Exception):
            C._along("violin", {"follow": "viola"}, units, 2, [])

    def test_events_take_the_sound_that_fits(self):
        m = ac.mask("violin")
        pool = [_Unit("soft", -40, attack_ms=300), _Unit("mid", -30, attack_ms=200, sustain_ms=4000),
                _Unit("sharp", -16, attack_ms=5), _Unit("loud", -15, attack_ms=250, sustain_ms=100)]
        for u, level in zip(pool, (0.2, 0.45, 0.7, 0.72)):
            u.mask_level = level
        canvas = C.Canvas(SR, length_ms=30000)
        ev = canvas.events(density=m.map([[0.05, 0], [0.05, 2], [1, 6]]), edges=m).follow(pool, m, rng=1)
        by = {round(e["at_ms"]): pool[e["sound"]].key for e in ev}
        entrance = next(e for e in ev if "edge" in e)
        self.assertEqual(pool[entrance["sound"]].key, "sharp", "the entrance: the sharpest attack near 0.7")
        held_low = [pool[e["sound"]].key for e in ev if 21000 < e["at_ms"] < 24500]
        self.assertTrue(held_low and all(k in ("soft", "mid") for k in held_low), by)
        self.assertTrue(all("mask_level" in e for e in ev))

    def test_levels_of_any_pool(self):
        from audio_events import _pool_levels
        self.assertEqual(_pool_levels([_Unit(1, -30), _Unit(2, -10), _Unit(3, -20)]), [0.0, 1.0, 0.5])

    def test_role_keys(self):
        from bach_mcp.audio_processing import recipe_spec as R
        ok = R.materials_of({"materials": {"violin": {"text": "violin", "follow": "violin",
                                                       "along": {"lufs": [-40, -12]}}}})
        self.assertIn("violin", ok)
        for bad, said in (({"text": "v", "along": {"lufs": [-40, -12]}}, "goes with"),
                          ({"text": "v", "follow": "v", "along": {"lufs": -40}}, '"along" is')):
            with self.assertRaises(R.SpecError) as e:
                R.materials_of({"materials": {"violin": bad}})
            self.assertIn(said, str(e.exception))
        with self.assertRaises(R.SpecError) as e:
            R.materials_of({"materials": {"violin": {"text": "v", "folow": "v"}}})
        self.assertNotIn("follow", str(e.exception), "a model with no masks is never told of them")


class Sheet(unittest.TestCase):
    """Gated by presence: with no masks the sheet the model reads has none of their calls."""

    def test_masks_only_in_their_part(self):
        from bach_mcp.tools import library_api as L
        plain = L.sheet()
        self.assertNotIn("edges", plain)
        self.assertNotIn("mask", plain.lower())
        self.assertNotIn("ev.follow", plain)
        self.assertIn("ev.follow(pool, mask", L.mask_sheet())
        masks = L.mask_sheet()
        for call in ("edges=None", "ac.mask(name)", "lane.shape(", "lane.map(", "field.draw("):
            self.assertIn(call, masks)
        self.assertIn("lane.shape(", L.expand(L.MASK_MARKER))


class Fields(unittest.TestCase):
    def field(self, **more):
        # 3 rows (azimuth -90, 0, 90), 3 columns (0, 1000, 2000 ms): the stroke goes left to right
        return M.parse({"name": "az", "axis": {"name": "azimuth", "unit": "deg", "low": -90, "high": 90},
                        "step_ms": 1000, "values": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], **more})

    def test_at_peak_mean_amount(self):
        f = self.field()
        self.assertEqual(f.kind, "field")
        self.assertAlmostEqual(float(f.at(0, -90)), 1.0)
        self.assertAlmostEqual(float(f.at(500, -45)), 0.5)   # between rows and columns
        np.testing.assert_allclose(f.peak().at([0, 1000, 2000]), [-90, 0, 90])
        np.testing.assert_allclose(f.mean().at([0, 1000, 2000]), [-90, 0, 90])
        np.testing.assert_allclose(f.lane(90).at([0, 2000]), [0, 1])

    def test_draw_follows_the_field(self):
        f = self.field()
        got = np.array(f.draw([2000] * 400, rng=1))
        self.assertTrue(np.all(got >= 45), "all drawn within the strong row's step")

    def test_empty_columns(self):
        f = M.parse({"name": "p", "axis": {"name": "pitch", "unit": "mc", "low": 4800, "high": 8400},
                     "step_ms": 100, "values": [[0, 0, 1], [0, 0, 0]]})
        self.assertEqual(f.draw([0], rng=1), [None])
        np.testing.assert_allclose(f.amount().at([0, 100, 150, 200]), [0, 0, 0.5, 1])
        np.testing.assert_allclose(f.peak().at([0, 200]), [4800, 4800])   # held from the first full column

    def test_log_axis(self):
        f = M.parse({"name": "hz", "axis": {"name": "frequency", "unit": "hz", "low": 100, "high": 10000, "log": True},
                     "step_ms": 100, "values": [[0], [1], [0]]})
        self.assertAlmostEqual(float(f.peak().at([0])[0]), 1000.0)


class Choices(unittest.TestCase):
    def test_weights_go_to_share(self):
        m = M.parse({"name": "material", "lanes": {"water": [[0, 1], [10000, 0]], "glass": [[0, 0], [10000, 1]]}})
        self.assertEqual(m.kind, "choice")
        self.assertEqual(m.at([1000, 9000]), ["water", "glass"])
        segs = m.segments(100)
        self.assertEqual([s[2] for s in segs], ["water", "glass"])
        self.assertAlmostEqual(segs[0][1], 5000, delta=100)
        canvas = C.Canvas(SR, length_ms=10000)
        ev = canvas.events(density=30, start_ms=5000, regularity=1.0).share("sound", m.weights, rng=3)
        late = [e["sound"] for e in ev if e["at_ms"] > 9000]
        self.assertGreater(late.count("glass"), late.count("water") * 3)

    def test_target_and_follow_are_not_read(self):
        """The prompt says what a mask drives and how strictly: keys of the older format change nothing."""
        m = M.parse({"name": "m", "follow": 0.5, "target": "x", "lanes": {"a": [[0, 1]], "b": [[0, 0]]}})
        self.assertAlmostEqual(float(m.weights["b"].at([0])[0]), 0.0)
        self.assertFalse(hasattr(m, "target") or hasattr(m, "follow"))


class Scores(unittest.TestCase):
    def test_notes_onsets_sounding(self):
        m = M.parse({"name": "guide", "score": {"voices": [
            {"chords": [{"onset": 0, "notes": [{"pitch": 6000, "dur": 1000}, {"pitch": 6400, "dur": 500}]},
                        {"onset": 1000, "notes": [{"pitch": 6700, "dur": 1000, "vel": 80}]}]},
            {"chords": [{"onset": 500, "notes": [{"pitch": 4800, "dur": 1000}]}]}]}})
        self.assertEqual(m.kind, "score")
        self.assertEqual(m.span_ms, 2000)
        self.assertEqual(m.onsets(), [0, 500, 1000])
        self.assertEqual(m.sounding(700), [4800, 6000])
        self.assertEqual(m.notes()[-1], {"onset": 1000, "dur": 1000, "pitch": 6700, "vel": 80, "voice": 1})


class Refusals(unittest.TestCase):
    def test_what_is_wrong_is_said(self):
        cases = [
            ({"name": "x"}, "needs its data"),
            ({"name": "x", "values": [1, 2]}, "step_ms"),
            ({"name": "x", "points": [[0, "a"]]}, "not a number"),
            ({"name": "x", "kind": "field", "points": [[0, 1]]}, "its keys make it a lane"),
            ({"name": "x", "points": [[0, 1]], "range": [0, 10], "log": True}, "log needs"),
            ({"name": "x", "axis": {"name": "a", "unit": "mc", "low": 0, "high": 1}, "step_ms": 10,
              "values": [[1, 2], [3]]}, "rows of numbers"),
            ({"name": "x", "axis": {"name": "a", "unit": "parsecs", "low": 0, "high": 1}, "step_ms": 10,
              "values": [[1]]}, "unit"),
            ({"name": "x", "score": {"voices": [{"chords": [{"onset": 0, "notes": [{"pitch": 6000}]}]}]}}, "dur"),
            ({"points": [[0, 1]]}, "needs a name"),
        ]
        for d, said in cases:
            why = M.check(d)
            self.assertIsNotNone(why, d)
            self.assertIn(said, why)

    def test_unknown_name_lists_the_masks(self):
        M.set_masks([{"name": "density", "points": [[0, 1]]}])
        try:
            with self.assertRaises(M.MaskError) as said:
                ac.mask("densty")
            self.assertIn("density", str(said.exception))
        finally:
            M.set_masks(None)
        with self.assertRaises(M.MaskError) as said:
            ac.mask("density")
        self.assertIn("no masks", str(said.exception))


class Describe(unittest.TestCase):
    def test_words_not_values(self):
        values = [[float(i % 7) for i in range(400)] for _ in range(32)]
        text = M.describe({
            "density": {"points": [[0, 0], [30000, 1]], "range": [2, 40], "about": "a swell"},
            "space": {"axis": {"name": "azimuth", "unit": "deg", "low": -180, "high": 180}, "step_ms": 50,
                      "values": values}})
        self.assertIn('"a swell"', text)
        self.assertNotIn("drives", text)
        self.assertIn("32 rows x 400 columns", text)
        self.assertLess(len(text), 2500, "an outline, not the values")


class FromMax(unittest.TestCase):
    """What [bachmcp.mask.1d] sends (bachmcp.gui.mask.js, run in Node): one dictionary of masks, each a mask
    here, and the instance's masks once the runner has it."""

    def test_the_object_and_the_format_agree(self):
        import json
        import shutil
        import subprocess
        node = shutil.which("node") or ("/usr/local/bin/node" if os.path.exists("/usr/local/bin/node") else None)
        if not node:
            self.skipTest("no node")
        module = os.path.join(HERE, "..", "..", "javascript", "GUI_parameters", "bachmcp.gui.mask.js")
        script = """
const {Masks} = require(process.argv[1]);
const k = new Masks(["density"]);
k.size = [606, 66];
const say = (v, a) => k.route(v, a);
say("mask", ["pan"]);
say("density", ["range", 2, 40]); say("density", ["log", 1]);
say("density", ["about", "a", "swell"]); say("density", ["gradient", 0, 1, 5000, 20000]);
k.set("length", [20000]); say("pan", ["noise", 0.4, 3]);
// a stroke, option held, as the mouse paints it on the first lane: it takes some off the top
const r = k.lanes()[0];
k.mouseDown(r.x + r.w, r.y + 5, {alt: true}); k.mouseUp();
console.log(JSON.stringify(k.dict()));
"""
        got = subprocess.run([node, "-e", script, os.path.abspath(module)], capture_output=True, text=True, timeout=30)
        self.assertEqual(got.returncode, 0, got.stderr)
        masks = json.loads(got.stdout)
        self.assertEqual(sorted(masks), ["density", "pan"])
        for d in masks.values():
            self.assertIsNone(M.check(d), d)
            self.assertIn("values", d, "painted: values every step_ms, no breakpoints")
        density = M.parse(masks["density"])
        self.assertEqual(density.span_ms, 20000)
        self.assertFalse({"target", "follow"} & set(masks["density"]))
        self.assertAlmostEqual(float(density.at([5000])[0]), 2.0)    # the ramp starts there
        self.assertAlmostEqual(float(density.at([0])[0]), 2.0)       # 0 before it
        self.assertAlmostEqual(float(density.at([12500])[0]), 2 * 20 ** 0.5, places=2)
        self.assertAlmostEqual(float(density.at([20000])[0]), 2 * 20 ** 0.9, places=2)   # option-drag: 1 → 0.9
        from bach_mcp.audio_processing.runner import instance_masks
        from bach_mcp.utilities.shmdict import ShmDict
        name = f"tmx{os.getpid() % 100000}"
        shm = ShmDict.create(name, masks)   # what [bachmcp.shmdict <instance>] holds after the box's output
        try:
            self.assertEqual(sorted(instance_masks(name)), ["density", "pan"])
        finally:
            shm.unlink()


class FromMax2d(unittest.TestCase):
    """What [bachmcp.mask.2d] sends (bachmcp.gui.mask.js with an axis, run in Node) is a field here, and
    a stroke painted across it comes back as its path (peak)."""

    def test_a_painted_stroke_is_its_path(self):
        import json
        import shutil
        import subprocess
        node = shutil.which("node") or ("/usr/local/bin/node" if os.path.exists("/usr/local/bin/node") else None)
        if not node:
            self.skipTest("no node")
        module = os.path.join(HERE, "..", "..", "javascript", "GUI_parameters", "bachmcp.gui.mask.js")
        script = """
const {Masks} = require(process.argv[1]);
const k = new Masks(["space", "azimuth"], 2); k.size = [646, 326];
k.set("strength", [1]); k.set("hardness", [1]); k.set("radius", [6]);
const r = k.lanes()[0], at = (ms, deg) => [r.x + ms / k.span() * r.w, r.y + r.h - (deg + 180) / 360 * r.h];
k.mouseDown(...at(0, -90), {});                     // a stroke from -90 degrees to +90 over the 30 s
for (let t = 0; t <= 30000; t += 250) k.mouseDrag(...at(t, -90 + 180 * t / 30000));
k.mouseUp();
console.log(JSON.stringify(k.dict()));
"""
        got = subprocess.run([node, "-e", script, os.path.abspath(module)], capture_output=True, text=True, timeout=30)
        self.assertEqual(got.returncode, 0, got.stderr)
        d = json.loads(got.stdout)["space"]
        self.assertIsNone(M.check(d))
        f = M.parse(d)
        self.assertEqual((f.kind, f.unit), ("field", "deg"))
        path = f.peak().at([0, 7500, 15000, 22500, 30000])
        np.testing.assert_allclose(path, [-90, -45, 0, 45, 90], atol=6)   # within about a row (5 degrees)
        drawn = np.array(f.draw([15000] * 200, rng=2), dtype=float)
        self.assertLess(np.abs(drawn).max(), 20, "events drawn where it is painted")


class Runner(unittest.TestCase):
    """The runner reads the instance's masks from [bachmcp.shmdict <instance>] when a run starts: no message,
    no copy of its own."""

    def setUp(self):
        from bach_mcp.audio_processing.runner import ProcessRunner
        from bach_mcp.utilities.shmdict import ShmDict
        self.root = tempfile.mkdtemp()
        self.runner = ProcessRunner(lambda *a: None, lambda: self.root, models={}, settle=0.01, timeout=60)
        self.name = f"tmr{os.getpid() % 100000}"
        self.shm = ShmDict.create(self.name, {})

    def tearDown(self):
        self.shm.unlink()
        self.runner.close()

    def scope(self, name=None):
        r = self.runner
        with r._lock:
            return r._scope(r._get(name or self.name))

    def test_read_when_the_run_starts(self):
        self.assertNotIn("masks", self.scope(), "an empty shmdict: no masks")
        lane = {"kind": "lane", "span_ms": 1000, "step_ms": 500, "values": [0, 0.5, 1]}
        self.shm.write({"violin": lane, "cello": dict(lane, values=[1, 1, 0])})
        masks = self.scope()["masks"]
        self.assertEqual(sorted(masks), ["cello", "violin"])
        self.assertEqual(masks["cello"]["name"], "cello", "named by its key")
        M.set_masks(masks)   # what the worker does with it
        try:
            self.assertAlmostEqual(float(ac.mask("violin").at([500])[0]), 0.5)
        finally:
            M.set_masks(None)
        self.shm.write({"violin": lane})
        self.assertEqual(sorted(self.scope()["masks"]), ["violin"], "as the memory is now")

    def test_no_shmdict_no_masks(self):
        self.assertNotIn("masks", self.scope("nomasks_here"))
        self.assertNotIn("masks", self.scope("a_name_far_too_long_for_a_shmdict"))

    def test_masks_travel_with_the_recipe(self):
        recipes = os.path.join(self.root, "recipes")
        os.makedirs(recipes, exist_ok=True)
        panel = os.path.join(recipes, f"{self.name}.json")
        with open(panel, "w", encoding="utf-8") as f:
            json.dump({"description": "x", "params": {}}, f)
        lane = {"kind": "lane", "span_ms": 1000, "step_ms": 500, "values": [0, 0.5, 1]}
        self.shm.write({"violin": lane})
        self.assertEqual(sorted(self.scope()["masks"]), ["violin"])
        with open(panel, encoding="utf-8") as f:
            about = json.load(f)
        self.assertEqual(about["masks"]["violin"]["values"], [0, 0.5, 1], "the masks sent kept in the recipe")
        self.assertEqual(about["description"], "x", "its other keys kept")
        self.shm.write({})   # the patch reopened: nothing sent
        masks = self.scope()["masks"]
        self.assertEqual(masks["violin"]["values"], [0, 0.5, 1], "the recipe's own")
        self.shm.write({"cello": dict(lane, values=[1, 1, 0])})   # another one sent: it replaces them
        self.assertEqual(sorted(self.scope()["masks"]), ["cello"])
        self.shm.write({})
        self.assertEqual(sorted(self.scope()["masks"]), ["cello"])

    def test_no_mask_messages_left(self):
        self.assertFalse(hasattr(self.runner, "set_masks") or hasattr(self.runner, "set_mask"))
        with open(os.path.join(HERE, "..", "bach_mcp", "audio_processing", "max_runner.py"), encoding="utf-8") as f:
            self.assertNotIn("def buffer_mask", f.read())   # max_runner needs Max's own module to import


class RunLength(unittest.TestCase):
    """The run's length: the length_ms setting, else the longest mask, else the recipe's."""

    def setUp(self):
        from bach_mcp.audio_processing import worker
        self.worker = worker

    def tearDown(self):
        M.set_masks(None)
        self.worker.RUN_LENGTH[0] = None

    def test_setting_then_masks_then_none(self):
        w = self.worker
        self.assertIsNone(w.run_length({}))
        M.set_masks({"a": {"points": [[0, 0], [20000, 1]]}, "b": {"points": [[0, 1]], "span_ms": 30000}})
        self.assertEqual(w.run_length({"masks": {"a": {}}}), 30000.0)
        self.assertEqual(w.run_length({"masks": {"a": {}}, "length_ms": 12000}), 12000.0, "the setting wins")
        self.assertEqual(w.run_length({"length_ms": 5000}), 5000.0)

    def test_a_wrong_mask_stops_the_run(self):
        w = self.worker
        with self.assertRaises(w.ProcessError) as said:
            w.set_scope({"scope": {"masks": {"bad": {"name": "bad", "values": [1, 2]}}}})
        self.assertIn("step_ms", str(said.exception))

    def test_samples_cut_or_filled(self):
        w = self.worker
        y, sr, _ = w.output(np.ones((SR * 2, 2), dtype=np.float32) * 0.1, SR, 1000.0)
        self.assertEqual(len(y), SR)
        self.assertAlmostEqual(float(y[-1, 0]), 0.0, places=3, msg="faded at the cut")
        y, sr, _ = w.output(np.ones((SR // 2, 2), dtype=np.float32) * 0.1, SR, 1000.0)
        self.assertEqual(len(y), SR)
        self.assertEqual(float(np.abs(y[SR // 2 + 10:]).max()), 0.0, "silence after")

    def test_a_canvas_rendered_that_long(self):
        w = self.worker
        w.RUN_LENGTH_SAID[0] = False
        canvas = C.Canvas(SR, length_ms=500)
        canvas.place(C.Sound(np.ones((SR // 10, 2), dtype=np.float32) * 0.1, SR), at_ms=0)
        y, sr, said = w.output(canvas, SR, 2000.0)
        self.assertEqual(len(y), 2 * SR)
        self.assertTrue(any("500 ms" in s and "masks" in s for s in said), said)

    def test_the_setting(self):
        from bach_mcp.audio_processing.settings import BufferSettings
        s = BufferSettings()
        self.assertEqual(s.scope()["length_ms"], 0.0)
        self.assertIsNone(s.set("length_ms", ["30000"]))
        self.assertIn("ms", s.set("length_ms", ["-1"]))
        self.assertEqual(BufferSettings.from_dict(s.as_dict()).length_ms, 30000.0)
        self.assertIn("30000 ms", s.prompt_block())


if __name__ == "__main__":
    unittest.main()
