"""A plan's own material (a role with "plan"): checked by space, never chosen for the layer's shared
text, and the same unit for a plan whichever option shows it (audio_compose.material).
Run: python -m unittest discover -s py/tests"""

import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_compose as C  # noqa: E402
import audio_core as ac  # noqa: E402
import audio_corpus  # noqa: E402
from bach_mcp.audio_processing import recipe_spec  # noqa: E402
from test_becomes import found  # noqa: E402
from test_plans import GOOD, PARAMS, QUALITIES  # noqa: E402

PLAN_NAMES = [q["name"] for q in GOOD]


class SpaceChecksPlanRoles(unittest.TestCase):
    def about(self, materials, plans=GOOD):
        return {"qualities": QUALITIES, "plans": plans, "materials": materials,
                "layers": {"hit": {"text": "a struck hit"}, "hold": {"text": "a long hold"}}}

    def test_plan_is_a_role_key(self):
        roles = recipe_spec.materials_of({"materials": {"log": {"text": "a log knock", "plan": "wood freeze"},
                                                  "shared": {"text": "rain", "plan": ["metal grains", "glass bank"]}}})
        self.assertEqual(recipe_spec.role_plans(roles["log"]), ["wood freeze"])
        self.assertEqual(recipe_spec.role_plans(roles["shared"]), ["metal grains", "glass bank"])
        self.assertEqual(recipe_spec.role_plans({"text": "x"}), [])

    def test_plan_of_another_kind_is_refused(self):
        with self.assertRaisesRegex(recipe_spec.SpecError, '"plan"'):
            recipe_spec.materials_of({"materials": {"log": {"text": "a log", "plan": 3}}})

    def test_plans_known(self):
        out = recipe_spec.plans_of(self.about({"log": {"text": "a log knock", "plan": "wood freeze", "layer": "hit"}}), PARAMS)
        self.assertEqual([q["name"] for q in out], PLAN_NAMES)

    def test_a_plan_not_among_the_plans_is_refused(self):
        with self.assertRaisesRegex(recipe_spec.SpecError, "material log.*oak drone"):
            recipe_spec.plans_of(self.about({"log": {"text": "a log knock", "plan": "oak drone"}}), PARAMS)

    def test_a_plan_without_plans_is_refused(self):
        with self.assertRaisesRegex(recipe_spec.SpecError, "no plans"):
            recipe_spec.plans_of({"materials": {"log": {"text": "a log", "plan": "wood freeze"}}}, PARAMS)


class MaterialOfAPlan(unittest.TestCase):
    def setUp(self):
        C.set_batch()
        C.set_layers({"hit": {"text": "a metallic impact ringing"}})
        ac.start_chances({"seed": 1, "variation": 1})
        self.patches = [mock.patch.object(C, "candidates", side_effect=found),
                        mock.patch.object(audio_corpus, "own_vectors", return_value={})]
        for m in self.patches:
            m.start()

    def tearDown(self):
        for m in self.patches:
            m.stop()
        C.set_batch()
        C.set_layers({})
        C.set_materials({})

    def pick(self, role, plan, option, options=4, base=1):
        C.set_batch(option=option, options=options, variety=1.0, base=base)
        C.start_run()
        return C.material({"seed": 1, "variation": base + option - 1, "plan": plan}, role).key

    def test_not_chosen_for_the_layers_shared_text(self):
        role = {"text": "a log knock", "layer": "hit", "plan": "wood freeze"}
        self.assertEqual(C._becoming(role, None), (None, None))
        self.assertEqual(C._becoming({**role, "becomes": "a dark wooden drone"}, None),
                         ("a dark wooden drone", "a dark wooden drone"))
        shared = {"text": "a log knock", "layer": "hit"}   # every plan's role: not the layer's text either
        self.assertEqual(C._becoming(shared, None), (None, None))

    def test_a_plan_gets_the_same_unit_whichever_option_shows_it(self):
        C.set_materials({"log": {"text": "a log knock", "plan": "wood freeze"}})
        alone = self.pick("log", "wood freeze", option=1, options=1)
        got = {self.pick("log", "wood freeze", option=o) for o in (1, 2, 3, 4)}
        self.assertEqual(got, {alone})

    def test_plans_sharing_a_role_take_units_far_apart_each_their_own(self):
        C.set_materials({"rain": {"text": "rain", "plan": ["metal grains", "glass bank", "skin stretch"]}})
        first = self.pick("rain", "metal grains", option=1, options=1)
        by_plan = {}
        for o, plan in enumerate(["glass bank", "skin stretch", "metal grains"], 1):   # the plans as other options
            by_plan[plan] = self.pick("rain", plan, option=o)
        self.assertEqual(by_plan["metal grains"], first)         # the role's first plan: a single run's pick
        self.assertEqual(len(set(by_plan.values())), 3)          # each plan its own unit
        again = {plan: self.pick("rain", plan, option=o)          # the plans in another order: the same units
                 for o, plan in enumerate(["skin stretch", "metal grains", "glass bank"], 1)}
        self.assertEqual(again, by_plan)

    def test_a_role_of_every_plan_still_spreads_by_option(self):
        C.set_materials({"rain": {"text": "rain"}})
        got = [self.pick("rain", PLAN_NAMES[o - 1], option=o) for o in (1, 2, 3, 4)]
        self.assertEqual(len(set(got)), 4)


if __name__ == "__main__":
    unittest.main()
