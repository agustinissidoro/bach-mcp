"""Layers on the canvas, toward/closeness, spread across a run's options, and the checks of
send_buffer_process that came with them (and its fixes of 2026-11-29).
Run: python -m unittest discover -s py/tests"""

import os
import sys
import unittest

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import numpy as np  # noqa: E402

import audio_compose as C  # noqa: E402
import audio_core as ac  # noqa: E402
import audio_treat as at  # noqa: E402
from bach_mcp.audio_processing import layers as L  # noqa: E402
from bach_mcp.audio_processing import recipe_spec  # noqa: E402
from bach_mcp.audio_processing.settings import BufferSettings  # noqa: E402
from bach_mcp.tools.buffer_process_tools import library_names, static_check  # noqa: E402

SR = 8000


def tone(hz=220.0, ms=1000.0, level=0.3, ch=1, unit=1):
    t = np.arange(int(SR * ms / 1000)) / SR
    y = (level * np.sin(2 * np.pi * hz * t)).astype(np.float32)
    return C.Sound(np.repeat(y[:, None], ch, axis=1), SR, [{"unit": unit}])


def noise(ms=1000.0, level=0.1, unit=2):
    y = level * np.random.default_rng(unit).standard_normal((int(SR * ms / 1000), 2))
    return C.Sound(y.astype(np.float32), SR, [{"unit": unit}])



class LayerPathTests(unittest.TestCase):
    def test_a_path_is_a_layer_of_a_layer(self):
        """canvas.layer("resonance/dust") (a model writes it for a layer inside another): the layer dust of
        the layer resonance, the same one as layer("resonance").layer("dust")."""
        canvas = C.Canvas(48000, length_ms=100)
        dust = canvas.layer("resonance/dust", gain_db=-6)
        self.assertIs(dust, canvas.layer("resonance").layer("dust"))
        self.assertEqual(dust.gain_db, -6.0)
        self.assertEqual(canvas.layer("resonance").gain_db, 0.0)
        self.assertIs(canvas.layer(" resonance / dust "), dust)
        with self.assertRaises(ValueError):
            canvas.layer(" / ")

class CanvasLayerTests(unittest.TestCase):
    def setUp(self):
        ac.start_chances({"seed": 1, "variation": 1})
        C.set_layers({})

    def canvas(self, length_ms=None):
        cv = C.Canvas(SR, length_ms=length_ms)
        hum = cv.layer("hum", text="a low hum")
        hum.place(tone(), 0)
        air = cv.layer("air", gain_db=-6)
        air.place(noise(), 200)
        air.master(lambda y: at.reverb(y, SR, 0.6, 0.4))
        return cv

    def test_layers_mix_and_render_the_same_twice(self):
        cv = self.canvas(1500)
        y = cv.render()
        self.assertEqual(len(y), int(SR * 1.5))
        self.assertTrue(np.array_equal(y, cv.render()))

    def test_mute_takes_a_layer_out_and_keeps_the_others_chances(self):
        cv = self.canvas(1500)
        full = cv.render(peak_db=100)
        no_air = cv.render(peak_db=100, mute={"air"})
        hum = cv.stems(len(full))["hum"]
        self.assertTrue(np.allclose(no_air, hum, atol=1e-6))
        self.assertFalse(np.allclose(full, no_air))

    def test_manifest_says_each_placement_layer(self):
        cv = self.canvas()
        m = cv.manifest()
        self.assertEqual([p.get("layer") for p in m["placed"]], ["hum", "air"])
        self.assertEqual(m["layers"]["hum"]["text"], "a low hum")
        self.assertEqual(m["layers"]["air"]["gain_db"], -6.0)
        self.assertIn("master", m["layers"]["air"])

    def test_text_comes_from_the_recipe_and_layers_nest(self):
        C.set_layers({"sand": {"text": "dry grains sliding"}, "sand/hiss": {"text": "a soft hiss"}})
        cv = C.Canvas(SR)
        sand = cv.layer("sand")
        hiss = sand.layer("hiss")
        hiss.place(noise(), 0)
        cv.place(tone(), 0, layer="sand")
        self.assertEqual(sand.text, "dry grains sliding")
        self.assertEqual(hiss.path, "sand/hiss")
        self.assertEqual(hiss.text, "a soft hiss")
        self.assertEqual([l.path for l in cv.all_layers()], ["sand", "sand/hiss"])
        self.assertEqual(sorted(p.get("layer") for p in cv.placed), ["sand", "sand/hiss"])
        self.assertIs(cv.layer("a/b"), cv.layer("a").layer("b"))   # a path: a layer of a layer

    def test_master_tail_past_a_fixed_length_is_faded_not_cut(self):
        cv = C.Canvas(SR, length_ms=500)
        cv.place(tone(ms=500, level=0.5), 0, fade_out_ms=0)
        cv.master(lambda y: at.delay(y, SR, 120, 0.6, 1.0))
        y = cv.render(peak_db=100)
        self.assertEqual(len(y), SR // 2)
        self.assertLess(float(np.abs(y[-8:]).max()), 0.02)

    def test_master_tail_kept_without_a_length(self):
        cv = C.Canvas(SR)
        cv.place(tone(ms=300, level=0.5), 0)
        cv.master(lambda y: np.concatenate([y, np.full((SR // 2, y.shape[1]), 0.1, np.float32)]))   # a tail of its own
        y = cv.render(peak_db=100)
        self.assertGreater(len(y), int(SR * 0.7))

    def test_then_crossfade_longer_than_the_next_sound(self):
        a = C.Sound(np.ones((1000, 1), np.float32), SR)
        b = C.Sound(np.ones((100, 1), np.float32), SR)
        y = a.then(b, 500).samples[:, 0]
        self.assertEqual(len(y), 1000)
        self.assertGreater(float(y[700]), 0.99)    # a holds until the overlap
        self.assertGreater(float(y[950]), 0.9)     # equal power through it

    def test_pan_curve_reads_the_canvas_rate(self):
        cv = C.Canvas(SR)
        cv.place(tone(ms=1000, level=0.5), 0, pan=ac.curve([[0, -1], [500, 1]], ms=True), fade_in_ms=0, fade_out_ms=0)
        y = cv.render(peak_db=100)
        half = SR // 2
        self.assertGreater(float(np.abs(y[half + 400:, 1]).max()), float(np.abs(y[half + 400:, 0]).max()) * 10)


class LayersReportTests(unittest.TestCase):
    def test_report_without_words(self):
        ac.start_chances({"seed": 1})
        cv = C.Canvas(SR)
        cv.layer("low").place(tone(), 0)
        cv.layer("high").place(noise(level=0.01), 0)
        y = cv.render()
        r = L.report(cv, y, SR, {"low": {"text": "x"}, "never": {"text": "y"}})
        self.assertIn("- low:", r["line"])
        self.assertIn("without it the whole", r["line"])
        self.assertIn("declared, never made: never", r["line"])
        self.assertIn("no words given", r["line"])
        low = next(row for row in r["layers"] if row["layer"] == "low")
        self.assertLess(low["without_lu"], -3)

    def test_report_of_a_flat_result(self):
        r = L.report(C.Sound(np.zeros((10, 1), np.float32), SR), np.zeros((10, 1), np.float32), SR)
        self.assertIn("none on the canvas", r["line"])


class TakenTests(unittest.TestCase):
    def test_taken_in_the_order_given_and_reset_per_run(self):
        C.set_materials({"hit": {"text": "x"}})
        C._taken["hit"] = []
        for k in (5, 7, 1):
            C._taken["hit"].append(k)
        self.assertEqual(C.taken(), {"hit": [5, 7, 1]})
        C.set_materials({"hit": {"text": "x"}})
        self.assertEqual(C.taken(), {})


class SpaceLayersSpreadTests(unittest.TestCase):
    PARAMS = {"room": {"type": "slider", "range": [0, 1], "value": 0.2},
              "size": {"type": "slider", "range": [100, 8000], "value": 400, "step": 1},
              "way": {"type": "menu", "options": ["cross", "freeze", "grains"], "value": "freeze"},
              "dry": {"type": "toggle", "value": False}}

    def test_layers_checked(self):
        about = {"layers": {"sand": {"text": "grains"}, "sand/hiss": "a hiss"}, "materials": {"g": {"text": "x", "layer": "sand"}}}
        self.assertEqual(recipe_spec.layers_of(about)["sand/hiss"], {"text": "a hiss"})
        with self.assertRaises(recipe_spec.SpecError):
            recipe_spec.layers_of({"layers": {"sand": {}}})
        with self.assertRaises(recipe_spec.SpecError):
            recipe_spec.layers_of({"layers": {"sand": {"text": "x"}}, "materials": {"g": {"layer": "air"}}})
        recipe_spec.materials_of(about)   # "layer" is a role key

    def test_spread_checked(self):
        ok = {"spread": {"room": [0.1, 0.9], "way": ["cross", "grains"], "dry": [False, True]}}
        self.assertEqual(set(recipe_spec.spread_of(ok, self.PARAMS)), {"room", "way", "dry"})
        for bad in ({"room": [0, 2]}, {"way": ["melt"]}, {"dry": [0, 1]}, {"nope": [0, 1]}, {"variation": [1, 4]}):
            with self.assertRaises(recipe_spec.SpecError, msg=str(bad)):
                recipe_spec.spread_of({"spread": bad}, self.PARAMS)
        moved = {"spread": {"room": [0, 1]}, "qualities": {"far": {"moves": {"room": [[0, 0], [1, 1]]}}}}
        with self.assertRaises(recipe_spec.SpecError):
            recipe_spec.spread_of(moved, self.PARAMS)

    def test_spread_values(self):
        spread = {"room": [0.1, 0.9], "size": [100, 8000], "way": ["cross", "freeze", "grains"], "dry": [False, True]}
        values = {"way": "freeze", "dry": False}
        self.assertEqual(recipe_spec.spread_values(spread, self.PARAMS, values, 1, [3]), {})
        two = recipe_spec.spread_values(spread, self.PARAMS, values, 2, [3])
        self.assertEqual(two["way"], "grains")
        self.assertEqual(two["dry"], False)                                  # counted, not in step
        self.assertEqual(recipe_spec.spread_values(spread, self.PARAMS, values, 3, [3])["way"], "cross")
        self.assertEqual(recipe_spec.spread_values(spread, self.PARAMS, values, 4, [3])["dry"], True)
        combos = {(o["way"], o["dry"]) for o in ({**values, **recipe_spec.spread_values(spread, self.PARAMS, values, k, [3])}
                                                  for k in range(1, 7))}
        self.assertEqual(len(combos), 6)                                     # every combination in six options
        self.assertTrue(0.1 <= two["room"] <= 0.9)
        self.assertIsInstance(two["size"], int)
        self.assertEqual(two, recipe_spec.spread_values(spread, self.PARAMS, values, 2, [3]))
        self.assertNotEqual(two["room"], recipe_spec.spread_values(spread, self.PARAMS, values, 2, [4])["room"])

    def test_spread_sliders_cover_their_range(self):
        spread = {"aa": [0.0, 1.0], "bb": [0.0, 1.0]}
        options = 7   # options 2 .. 7: six slices of each range
        got = [recipe_spec.spread_values(spread, self.PARAMS, {}, k, [3], options) for k in range(2, options + 1)]
        for name in spread:
            slices = sorted(int(g[name] * 6) for g in got)
            self.assertEqual(slices, [0, 1, 2, 3, 4, 5], name)                 # one option in each slice
        self.assertNotEqual([g["aa"] for g in got], [g["bb"] for g in got])   # shuffled per slider
        again = [recipe_spec.spread_values(spread, self.PARAMS, {"variation": k + 4}, k, [3], options) for k in range(2, 8)]
        self.assertNotEqual([round(g["aa"], 3) for g in got], [round(g["aa"], 3) for g in again])   # another variation


HEAD = "# A test.\nimport audio_compose\nimport audio_treat as at\n\ndef process(x, sr, p):\n"


class StaticCheckFixTests(unittest.TestCase):
    def test_excluded_fx_as_a_sound_method(self):
        s = BufferSettings()
        s.set("fx_exclude", ["stretch"])
        found = static_check(HEAD + "    return audio_compose.source(x, sr).stretch(2.0)\n", set(), s)
        self.assertFalse(found["ok"])
        self.assertIn("stretch", found["error"])
        self.assertTrue(static_check(HEAD + "    return audio_compose.source(x, sr).pitch(200)\n", set(), s)["ok"])

    def test_tuple_assigned_names_are_known(self):
        self.assertIn("HOP", library_names("audio_treat"))

    def test_material_by_keyword_is_checked(self):
        code = HEAD + '    u = audio_compose.material(p, name="nope")\n    return x\n'
        self.assertFalse(static_check(code, set(), None, {"hit"})["ok"])

    def test_material_with_only_freesound(self):
        s = BufferSettings()
        s.set("soundfile_sources", ["freesound"])
        code = HEAD + '    u = audio_compose.material(p, "hit")\n    return x\n'
        self.assertTrue(static_check(code, set(), s, {"hit"})["ok"])


if __name__ == "__main__":
    unittest.main()


class TowardMaterialTests(unittest.TestCase):
    """toward keeps the material's character (hold) and borrows colour from a reference that changes with
    the run, never from the sound's own file."""

    def tearDown(self):
        C._toward.clear()
        ac.start_chances({"seed": 0, "variation": 1})

    def test_hold_keeps_the_material(self):
        from unittest import mock
        own = np.array([1.0, 0.0])
        way = {"formant": (0.70, np.array([0.9, 0.436])), "cross": (0.80, np.array([0.0, 1.0]))}

        def which(sound):
            ops = [h["op"] for h in sound.history]
            return next((k for k in way if k in ops), None)

        def fake_embedding(corpus, sound):
            k = which(sound)
            return own if k is None else way[k][1]

        def fake_closeness(sound, target, e=None):
            k = which(sound)
            return 0.5 if k is None else way[k][0]
        with mock.patch.object(C, "_negative", return_value=([], frozenset())), \
                mock.patch.object(C, "_measurer", return_value=object()), \
                mock.patch.object(C, "_embedding", side_effect=fake_embedding), \
                mock.patch.object(C, "_sorted_against", return_value=np.linspace(-1, 1, 101)), \
                mock.patch.object(C, "_closeness", side_effect=fake_closeness), \
                mock.patch.object(C, "_reference", return_value=tone(hz=440, ms=300, unit=9)):
            held = C.toward(tone(ms=500), "a target", ways=["formant", "cross"], sr=SR).history[-1]["args"]
            C._toward.clear()
            free = C.toward(tone(ms=500), "a target", ways=["formant", "cross"], sr=SR, hold=0).history[-1]["args"]
        self.assertTrue(held["way"].startswith("formant"))     # closer, and still the material
        self.assertLess(held["kept"]["cross with the reference 1.00"], held["kept"][held["way"]])
        self.assertTrue(free["way"].startswith("cross"))       # hold 0: the closest, whatever is left
        self.assertNotIn("kept", free)

    def test_reference_changes_with_the_run_and_never_the_own_file(self):
        from unittest import mock

        class Unit:
            def __init__(self, i):
                self.key, self.path, self.duration_ms = i, f"/s/{i}.wav", 1000.0

            def sound(self, sr):
                return C.Sound(np.zeros((int(sr), 1), np.float32), sr, [{"unit": self.key, "path": self.path}])

        class Corpus:
            def find(self, **query):
                return [Unit(i) for i in range(1, 13)]
        s = C.Sound(np.zeros((SR, 1), np.float32), SR, [{"unit": 1, "path": "/s/1.wav"}])
        picked = set()
        with mock.patch.object(C, "_measurer", return_value=Corpus()):
            for variation in range(1, 13):
                ac.start_chances({"seed": 3, "variation": variation})
                r = C._reference({"text": "a bell"}, s)
                picked.add(r.sources[0]["unit"])
            ac.start_chances({"seed": 3, "variation": 2})
            again = [C._reference({"text": "a bell"}, s).sources[0]["unit"] for _ in range(2)]
        self.assertNotIn(1, picked)                       # never its own
        self.assertGreater(len(picked), 2)                # not always the best match
        self.assertTrue(picked <= set(range(2, 2 + C.REFERENCE_POOL)))   # among the best ones only
        self.assertEqual(again[0], again[1])              # the same run, the same reference


class NegativeTests(unittest.TestCase):
    def test_toward_leaves_out_ways_and_holds_back_tries(self):
        from unittest import mock
        s = tone(ms=500)
        calls = frozenset({"cross", "filter", "band"})
        scores = {"formant": (0.9, 0.95)}   # comes closer to the target, and much closer to the negative

        def fake_closeness(sound, target, sr=None):
            h = [step["op"] for step in getattr(sound, "history", [])]
            if isinstance(target, str) and target == "reverb":
                return 0.95 if "formant" in h else 0.2
            return 0.7 if "formant" in h else (0.6 if "imprint" in h else 0.5)
        with mock.patch.object(C, "_negative", return_value=(["reverb"], calls)), \
                mock.patch.object(C, "_closeness", side_effect=lambda y, t, e=None: fake_closeness(y, t.get("text") or t)), \
                mock.patch.object(C, "_reference", return_value=tone(hz=440, ms=300, unit=9)):
            C._toward.clear()
            r = C.toward(s, "a target", ways=["formant", "tilt", "cross", "imprint"], sr=SR)
        record = r.history[-1]["args"]
        self.assertIn("tilt", record["left out"])
        self.assertIn("cross", record["left out"])
        self.assertFalse(any(k.startswith(("darker", "brighter", "heavier", "cross")) for k in record["tried"]))
        self.assertTrue(record["way"].startswith("reference imprinted"))   # formant came closer to "reverb": held back
        self.assertTrue(record["negative"]["toward it"])
        del scores

    def test_the_answer_says_the_negative(self):
        from bach_mcp.tools.buffer_process_tools import negative_said
        s = BufferSettings()
        self.assertEqual(negative_said(s), "")
        s.set("negative_prompt", ["delay,", "music"])
        said = negative_said(s)
        self.assertIn("does NOT want: delay; music", said)
        self.assertIn("delay", said.split("would")[0])
