"""What the runner does so a recipe need not write it: the plan's own function called (no process), the
mix finished once by itself, and a role's "plans" entries giving each plan its own material."""
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import audio_compose as C  # noqa: E402
import audio_engines as ae  # noqa: E402
from bach_mcp.audio_processing import recipe_spec, worker  # noqa: E402
from bach_mcp.tools import recipe_plans  # noqa: E402
from bach_mcp.tools.buffer_process_tools import static_check  # noqa: E402
from test_plans import TWO_PLANS, ToolPlansTests  # noqa: E402

SR = 48000.0

PLAN_FNS = """# Two plans: loud and flipped, or soft and as it is.
import audio_core as ac

def plan_loud_flip(x, sr, p):
    return x[:, ::-1] * ac.db(p["gain_db"])

def plan_soft_still(x, sr, p):
    return x * ac.db(p["gain_db"] - 12)
"""


def _file(text):
    f = tempfile.NamedTemporaryFile("w", suffix=".py", delete=False)
    f.write(text)
    f.close()
    return f.name


def _tone(ms=500):
    t = np.arange(int(SR * ms / 1000)) / SR
    return np.stack([np.sin(2 * np.pi * 440 * t)] * 2, axis=1).astype(np.float32) * 0.3


class PlanFunctionTest(unittest.TestCase):
    def test_names(self):
        self.assertEqual(recipe_spec.plan_function("bell morph"), "plan_bell_morph")
        self.assertEqual(recipe_spec.plan_function("Gong-Mosaic 2"), "plan_gong_mosaic_2")
        self.assertEqual(recipe_spec.plan_function("  Plate melts! "), "plan_plate_melts")

    def test_the_runner_calls_the_plans_own_function(self):
        path = _file(PLAN_FNS)
        self.addCleanup(os.unlink, path)
        fn = worker.load(path)
        x = np.ones((10, 2), np.float32)
        x[:, 1] = 0.5
        loud = fn(x, SR, {"plan": "loud flip", "gain_db": 0.0})
        self.assertTrue(np.allclose(loud[:, 0], 0.5))
        soft = fn(x, SR, {"plan": "soft still", "gain_db": 0.0})
        self.assertAlmostEqual(float(soft[0, 0]), 10 ** (-12 / 20), places=5)
        with self.assertRaisesRegex(worker.ProcessError, "no function plan_other"):
            fn(x, SR, {"plan": "other", "gain_db": 0.0})

    def test_a_file_with_neither_is_refused(self):
        path = _file("# nothing\nimport numpy as np\n\ndef helper(x):\n    return x\n")
        self.addCleanup(os.unlink, path)
        with self.assertRaisesRegex(worker.ProcessError, "no plan_<name>"):
            worker.load(path)

    def test_two_plans_of_one_function_name_are_refused(self):
        a = dict(TWO_PLANS[0], name="Loud flip")
        b = dict(TWO_PLANS[1], name="loud-flip")
        with self.assertRaisesRegex(recipe_spec.SpecError, "plan_loud_flip, as plan Loud flip"):
            recipe_spec.plans_of({"plans": [a, b]}, {"gain_db": {"type": "slider", "range": [-24, 6], "value": 0}}, 2)

    def test_the_checks_find_each_plans_function(self):
        self.assertTrue(static_check(PLAN_FNS, {"gain_db", "plan"})["ok"])
        bad = PLAN_FNS.replace('p["gain_db"] - 12', 'p["level"] - 12')
        self.assertIn("p['level'] is read but not declared", static_check(bad, {"gain_db", "plan"})["error"])
        regions, _ = recipe_plans._regions(__import__("ast").parse(PLAN_FNS), ["loud flip", "soft still"])
        self.assertEqual([len(regions[n]) for n in ("loud flip", "soft still")], [1, 1])


class MixFinishTest(unittest.TestCase):
    def canvas(self):
        cv = C.Canvas(SR, length_ms=500)
        cv.layer("a").place(C.Sound(_tone(), SR), at_ms=0)
        return cv

    def test_a_recipes_mix_is_finished_once_by_itself(self):
        before = ae.FINISHED[0]
        with mock.patch.object(ae, "finish", wraps=ae.finish) as finish:
            worker.output(self.canvas(), SR)
        self.assertEqual(finish.call_count, 1)
        self.assertEqual(finish.call_args.kwargs, ae.MIX_FINISH)
        self.assertEqual(ae.FINISHED[0], before + 1)

    def test_a_master_that_finishes_takes_its_place(self):
        cv = self.canvas()
        cv.master(lambda y: ae.finish(y, SR, glue=0.5))
        with mock.patch.object(ae, "finish", wraps=ae.finish) as finish:
            worker.output(cv, SR)
        self.assertEqual(finish.call_count, 1)
        self.assertEqual(finish.call_args.kwargs, {"glue": 0.5})

    def test_canvas_finish_sets_the_amounts(self):
        cv = self.canvas().finish(glue=0.4, bright=-0.2)
        with mock.patch.object(ae, "finish", wraps=ae.finish) as finish:
            worker.output(cv, SR)
        self.assertEqual(finish.call_args.kwargs, {"glue": 0.4, "bright": -0.2})
        with self.assertRaisesRegex(TypeError, "not lufs"):
            cv.finish(lufs=-14)
        with self.assertRaisesRegex(ValueError, "not on a layer"):
            cv.layer("a").finish(glue=0.3)

    def test_a_canvas_outside_a_run_is_left_as_it_was(self):
        with mock.patch.object(ae, "finish", wraps=ae.finish) as finish:
            self.canvas().render()
        self.assertEqual(finish.call_count, 0)

    def test_a_sound_returned_unfinished_is_finished(self):
        path = _file("# a sound\nimport audio_compose\n\ndef process(x, sr, p):\n"
                     "    return audio_compose.source(x, sr).gain(-3)\n")
        self.addCleanup(os.unlink, path)
        fn = worker.load(path)
        with mock.patch.object(ae, "finish", wraps=ae.finish) as finish:
            worker.output(worker.call(fn, path, _tone(), SR, {}), SR)
        self.assertEqual(finish.call_count, 1)


class PlanRolesTest(unittest.TestCase):
    PLANS = ["bell morph", "gong events", "pipe grains"]
    METAL = {"metal": {"text": "a struck metal", "level": "attack",
                       "plans": {"bell morph": {"text": "a bell strike", "becomes": "a held ring"},
                                 "gong events": {"text": "a gong hit"}}}}

    def test_expanded_into_each_plans_own_role(self):
        out = recipe_spec.expand_plan_roles(self.METAL, self.PLANS)
        self.assertEqual(out["metal_bell_morph"], {"text": "a bell strike", "level": "attack", "becomes": "a held ring",
                                                   "plan": "bell morph", "of": "metal"})
        self.assertEqual(out["metal_gong_events"]["text"], "a gong hit")
        self.assertEqual(out["metal"], {"text": "a struck metal", "level": "attack"})   # pipe grains has no entry
        recipe_spec.materials_of({"materials": out})   # today's format: every key known

    def test_no_shared_role_when_every_plan_has_its_own(self):
        both = {"metal": dict(self.METAL["metal"], plans={**self.METAL["metal"]["plans"], "pipe grains": {"text": "a pipe"}})}
        self.assertNotIn("metal", recipe_spec.expand_plan_roles(both, self.PLANS))

    def test_mistakes_said(self):
        with self.assertRaisesRegex(recipe_spec.SpecError, "not among the plans"):
            recipe_spec.expand_plan_roles({"metal": {"text": "x", "plans": {"other": {}}}}, self.PLANS)
        with self.assertRaisesRegex(recipe_spec.SpecError, "no key layer"):
            recipe_spec.expand_plan_roles({"metal": {"text": "x", "plans": {"bell morph": {"layer": "hit"}}}}, self.PLANS)
        with self.assertRaisesRegex(recipe_spec.SpecError, '"plans" is'):
            recipe_spec.expand_plan_roles({"metal": {"text": "x", "plans": ["bell morph"]}}, self.PLANS)

    def test_material_takes_the_current_plans_role(self):
        C.set_materials(recipe_spec.expand_plan_roles(self.METAL, self.PLANS))
        self.addCleanup(C.set_materials, {})
        self.assertEqual(C.plan_role("metal", {"plan": "bell morph"}), "metal_bell_morph")
        self.assertEqual(C.plan_role("metal", {"plan": "pipe grains"}), "metal")
        self.assertEqual(C.plan_role("metal", {}), "metal")

    def test_the_static_check_takes_the_role_by_what_it_is_of(self):
        code = ('# metal\nimport audio_compose\n\ndef process(x, sr, p):\n'
                '    return audio_compose.material(p, "metal").sound(sr)\n')
        roles = set(recipe_spec.expand_plan_roles(self.METAL, self.PLANS)) - {"metal"}
        self.assertIn('no such role', static_check(code, set(), roles=roles)["error"])
        self.assertTrue(static_check(code, set(), roles=roles, roles_of={"metal"})["ok"])


class ListenTimeTest(unittest.TestCase):
    def test_a_batch_has_time_for_every_option(self):
        from bach_mcp.audio_processing import runner
        self.assertEqual(runner.request_timeout({}), runner.TIMEOUT_SECONDS)
        self.assertEqual(runner.request_timeout({"batch_options": 5}),
                         runner.TIMEOUT_SECONDS + 4 * runner.OPTION_SECONDS)
        self.assertEqual(runner.request_timeout({"listen": {"batch_options": 5}}),   # as the runner sends it
                         runner.TIMEOUT_SECONDS + 4 * runner.OPTION_SECONDS)


class ToolWithPlanFunctions(ToolPlansTests):
    """The tool with a file of plan_ functions (no process), and with a role's "plans"."""

    def test_plan_functions_load(self):
        result = self.mcp.tools["send_buffer_process"](PLAN_FNS, self.params, plans=TWO_PLANS)
        self.assertTrue(result.startswith("OK."), result)

    def test_a_missing_or_stray_plan_function_is_said_before_any_sound(self):
        missing = PLAN_FNS.replace("def plan_soft_still", "def plan_soft")
        result = self.mcp.tools["send_buffer_process"](missing, self.params, plans=TWO_PLANS)
        self.assertIn("no plan_soft_still(x, sr, p) for plan soft still", result)
        self.assertIn("plan_soft: no plan of that name", result)

    def test_a_roles_plans_entries_in_the_plans_step(self):
        materials = {"body": {"text": "a struck metal", "plans": {"loud flip": {"text": "a bell"}, "nope": {}}}}
        result = self.mcp.tools["send_buffer_process"]("", self.params, plans=TWO_PLANS, materials=materials)
        self.assertIn("names nope, not among the plans", result)

    def test_a_process_with_helpers_named_plan_keeps_working(self):
        """Older recipes: their own process, helpers called plan_a ... (not the plans' names)."""
        code = (PLAN_FNS.replace("plan_loud_flip", "plan_a").replace("plan_soft_still", "plan_b")
                + '\ndef process(x, sr, p):\n    return {"loud flip": plan_a, "soft still": plan_b}[p["plan"]](x, sr, p)\n')
        result = self.mcp.tools["send_buffer_process"](code, self.params, plans=TWO_PLANS)
        self.assertTrue(result.startswith("OK."), result)

    # the inherited tests run here too: the old form (process choosing by p["plan"]) keeps working


if __name__ == "__main__":
    unittest.main()
