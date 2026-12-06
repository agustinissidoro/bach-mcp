"""Plans made by their own ways (recipe_plans), sibling plan roles never sharing a sound, the hit check
(layers.attack_db) and the resonator's spectral method with the strike kept.
Run: python -m unittest discover -s py/tests"""

import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import numpy as np  # noqa: E402

import audio_compose as C  # noqa: E402
import audio_engines as ae  # noqa: E402
from bach_mcp.audio_processing.layers import attack_db, names_hit  # noqa: E402
from bach_mcp.tools.recipe_plans import construction_refusal  # noqa: E402

SR = 48000


class ConstructionTests(unittest.TestCase):
    def test_rows_of_one_table_are_refused(self):
        code = '''
CFG = {"a": dict(model="bell", mc=5500), "b": dict(model="glass", mc=6600), "c": dict(model="tube", mc=3600)}
def build(x, sr, p, name):
    c = CFG[name]
    return s.resonator(c["model"]).hold(1000).morph(r, 0.5)
def process(x, sr, p):
    return build(x, sr, p, p["plan"])
'''
        said = construction_refusal(code, ["a", "b", "c"])
        self.assertIn("rows of one table", said)

    def test_the_same_chain_is_refused(self):
        code = '''
def chain(s, r, n): return s.resonator("bell").hold(n).morph(r, 0.5).widen(1)
def process(x, sr, p):
    if p["plan"] == "a": return chain(1, 2, 3)
    elif p["plan"] == "b": return chain(2, 3, 4)
    return chain(3, 4, 5)
'''
        self.assertIn("a and b", construction_refusal(code, ["a", "b"]))

    def test_ways_of_one_call_count_apart(self):
        code = '''
def a(x, sr, p): return s.resonator("bell").morph(r, 0.5).widen(1)
def b(x, sr, p): return s.freeze(10, 1000).morph(r, 0.5, method="frames").widen(1)
def c(x, sr, p): return s.stretch(1000, scan=0).cross(r, mode="partials").widen(1)
def process(x, sr, p): return {"a": a, "b": b, "c": c}[p["plan"]](x, sr, p)
'''
        self.assertIsNone(construction_refusal(code, ["a", "b", "c"]))
        same = code.replace('method="frames"', 'method="model"').replace("s.freeze(10, 1000)", 's.resonator("glass")')
        self.assertIn("a and b", construction_refusal(same, ["a", "b", "c"]))


class SiblingRoleTests(unittest.TestCase):
    def tearDown(self):
        C.set_materials({})
        C._claims.clear()

    def test_plan_roles_of_one_kind_never_share_a_unit(self):
        C.set_materials({"metal_a": {"text": "a bell", "level": "attack", "plan": "a"},
                         "metal_b": {"text": "a plate", "level": "attack", "plan": "b"},
                         "rain_a": {"text": "rain", "level": "section", "plan": "a"}})
        pools = {"metal_a": [1, 2, 3, 4], "metal_b": [1, 2, 5, 6]}   # their searches overlap

        def recall(name, role, target, skip):
            return [mock.Mock(key=k) for k in pools[name] if k not in skip]
        with mock.patch.object(C, "_recall", side_effect=recall):
            a = C._claimed_by_others("metal_a", C._roles["metal_a"])
            b = C._claimed_by_others("metal_b", C._roles["metal_b"])
            self.assertEqual(C._claimed_by_others("rain_a", C._roles["rain_a"]), set())   # alone of its kind
        self.assertEqual(a & b, set())
        mine_a = set(pools["metal_a"]) - a
        mine_b = set(pools["metal_b"]) - b
        self.assertEqual(mine_a & mine_b, set())
        self.assertIn(1, mine_a)   # the first plan keeps its best match
        self.assertIn(2, mine_b)   # the next one its best one not taken


class HitTests(unittest.TestCase):
    def test_a_strike_has_an_attack_a_swell_none(self):
        t = np.arange(SR * 2) / SR
        hit = np.exp(-t * 3) * np.sin(2 * np.pi * 440 * t)
        swell = np.minimum(t / 0.3, 1) * np.sin(2 * np.pi * 440 * t)
        self.assertGreater(attack_db(hit, SR), 15)
        self.assertLess(attack_db(swell, SR), 15)
        self.assertTrue(names_hit("a strong resonant metal hit"))
        self.assertFalse(names_hit("soft wide rain"))


class ResonatorTests(unittest.TestCase):
    def strike(self):
        rng = np.random.default_rng(0)
        x = np.zeros((SR // 2, 1), np.float32)
        x[:2000, 0] = rng.standard_normal(2000) * np.exp(-np.arange(2000) / 300)
        return x

    def test_spectral_rings_at_its_pitch(self):
        y = ae.resonator(self.strike(), SR, "bell", hz=300, decay_ms=4000, damping=0.1, method="spectral", attack_ms=0)
        seg = y[SR:2 * SR].mean(axis=1)
        spectrum = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        freqs = np.fft.rfftfreq(len(seg), 1 / SR)
        top = freqs[np.argsort(spectrum)[-8:]]
        ratios = np.asarray(ae.MODELS["bell"]) * 300
        self.assertTrue(all(np.min(np.abs(ratios - f)) < 6 for f in top))   # every peak a mode
        self.assertGreater(np.sqrt(np.mean(seg ** 2)), 1e-3)                 # still ringing a second on

    def test_the_strike_is_kept(self):
        x = self.strike()
        kept = ae.resonator(x, SR, "plate", hz=200, decay_ms=6000, attack_ms=25)
        smeared = ae.resonator(x, SR, "plate", hz=200, decay_ms=6000, attack_ms=0)
        self.assertGreater(np.max(np.abs(kept[:SR // 50])), np.max(np.abs(smeared[:SR // 50])))

    def test_unknown_method(self):
        with self.assertRaises(ValueError):
            ae.resonator(self.strike(), SR, "bell", hz=300, method="nope")


if __name__ == "__main__":
    unittest.main()


class ChainWaysTest(unittest.TestCase):
    """The same comparison as the code's, on the plans' chains: before any file is written."""

    def test_step_ways(self):
        from bach_mcp.tools.recipe_plans import step_way
        self.assertEqual(step_way("morph frames 0.5"), "morph:frames")
        self.assertEqual(step_way('s.morph(rain, method="model")'), "morph:model")
        self.assertEqual(step_way("grains scan 0"), "grains:cloud")
        self.assertEqual(step_way("resonator bell filters"), "resonator:filters")
        self.assertEqual(step_way("saturate 0.3"), "saturate")
        self.assertIsNone(step_way("pan left"))
        self.assertIsNone(step_way("events dense"))   # placing, not a way

    def test_way_values_are_the_librarys(self):
        from bach_mcp.tools.recipe_plans import way_values
        import audio_morph, audio_engines, audio_grain, audio_mosaic
        self.assertEqual(way_values(), {"morph": audio_morph.MORPH_METHODS,
                                        "resonator": audio_engines.RESONATOR_METHODS,
                                        "grains": audio_grain.MODES, "mosaic": audio_mosaic.METHODS})

    def test_placing_shared_by_every_plan_is_not_alike(self):
        """A shared placing helper (events, play, voice) made plans with other ways "alike" in the code."""
        from bach_mcp.tools.recipe_plans import construction_refusal
        code = ('''import audio_compose as acomp
def place(s, p):
    return s.events(4).play().voice()
def one(x, sr, p):
    return place(x.resonator(method="filters").hold(scan=0), p)
def two(x, sr, p):
    return place(x.grains(200, mode="sync").morph(x, method="frames"), p)
def process(x, sr, p):
    return {"one": one, "two": two}[p["plan"]](x, sr, p)
''')
        self.assertIsNone(construction_refusal(code, ["one", "two"]))

    def test_a_chain_may_name_placing_made_in_a_helper(self):
        from bach_mcp.tools.recipe_plans import chain_refusal
        code = ('''def place(s, p):
    return s.events(4).play()
def one(x, sr, p):
    return place(x.resonator(method="filters"), p)
def two(x, sr, p):
    return place(x.grains(200), p)
def process(x, sr, p):
    return {"one": one, "two": two}[p["plan"]](x, sr, p)
''')
        plans = [{"name": "one", "chain": {"a": ["resonator filters", "events play"]}},
                 {"name": "two", "chain": {"a": ["grains", "events play"]}}]
        self.assertIsNone(chain_refusal(code, plans))
        plans[1]["chain"]["a"].append("voice hybrid")
        self.assertIn("voice is not called", chain_refusal(code, plans))
