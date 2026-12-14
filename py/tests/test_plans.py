"""Plans (recipe_spec.plans_of ...): the options of a run pre-composed, and each option at a quality point of
its own (recipe_spec.option_values)."""

import json
import os
os.environ.setdefault("BACH_MCP_OUTPUT_LUFS", "off")
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bach_mcp", "audio_processing"))

from bach_mcp.audio_processing import explore, recipe_spec  # noqa: E402
from bach_mcp.audio_processing.runner import ProcessRunner  # noqa: E402
from bach_mcp.tools.buffer_process_tools import register_buffer_process_tools, serve_runner  # noqa: E402
from bach_mcp.tools.playground import prepare  # noqa: E402
from bach_mcp.tools.session import Target, serve_targets  # noqa: E402
from test_buffer_process import GAIN, GAIN_PARAMS, FakeMCP, MaxLike, Memory  # noqa: E402

PARAMS = {"room": {"type": "slider", "range": [0, 1], "value": 0.3},
          "bright": {"type": "slider", "range": [0, 1], "value": 0.5},
          "hit_pitch": {"type": "slider", "range": [4800, 9600], "value": 7200, "step": 1}}
QUALITIES = {"distance": {"ends": ["near", "far"], "moves": {"room": [[0, 0.0], [1, 1.0]]}},
             "light": {"ends": ["dark", "bright"], "moves": {"bright": [[0, 0.0], [1, 1.0]]}}}
QUALITIES = recipe_spec.qualities_of({"qualities": QUALITIES}, PARAMS)


def _plan(name, idea, hit, hold, relation, **more):
    return {"name": name, "idea": idea, "relation": relation, "description": f"heard: {idea}",
            "chain": {"hit": [hit[1]], "hold": [hold[1]], "mix": ["finish"]},
            "layers": {"hit": dict(zip(recipe_spec.PLAN_ASPECTS, hit)), "hold": dict(zip(recipe_spec.PLAN_ASPECTS, hold))}, **more}


GOOD = [
    _plan("metal grains", "a struck plate torn into sparse grains",
          ("struck metal plate", "plain attack", "high", "one hit at the start"),
          ("the plate's ring", "granular sparse grains", "the hit's pitch", "swells then breaks up"),
          "the hold grows out of the hit", values={"hit_pitch": 8400}),
    _plan("wood freeze", "a log knock frozen into a dark drone",
          ("wooden log knock", "pitched down tape", "low", "three knocks slowing"),
          ("frozen spectrum of the knock", "spectral freeze", "an octave under", "steady, fades late"),
          "the knocks feed the drone"),
    _plan("glass bank", "glass taps ringing through tuned resonators",
          ("glass tap", "bright transient doubled", "very high", "scattered taps"),
          ("resonator bank tuned to a chord", "resonant filter bank", "a chord around 7900", "rings under every tap"),
          "each tap excites the bank", qualities={"distance": 0.9}),
    _plan("skin stretch", "a drum skin hit stretched into a long breath",
          ("drum skin thud", "compressed hard", "middle", "a hit at the end"),
          ("the thud time stretched", "time stretch x20", "falls a fifth", "comes first, the hit closes it"),
          "the hold comes before the hit it is made of"),
]


class PlansTest(unittest.TestCase):
    def about(self, plans, **more):
        return {"qualities": QUALITIES, "plans": plans, **more}

    def test_good_plans_pass(self):
        found = recipe_spec.plans_of(self.about(GOOD), PARAMS, 4)
        self.assertEqual([p["name"] for p in found], [p["name"] for p in GOOD])

    def test_too_few(self):
        with self.assertRaisesRegex(recipe_spec.SpecError, "4 given; pre-compose 6 to 12"):
            recipe_spec.plans_of(self.about(GOOD), PARAMS, 6)

    def test_exactly_three(self):
        """A prompt pre-composes recipe_spec.PLANS plans (3): more is refused when most is given."""
        self.assertEqual(recipe_spec.plans_wanted(6), 3)
        self.assertEqual(recipe_spec.plans_wanted(2), 2)
        with self.assertRaisesRegex(recipe_spec.SpecError, "4 given; pre-compose exactly 3"):
            recipe_spec.plans_of(self.about(GOOD), PARAMS, 3, 3)
        self.assertEqual(len(recipe_spec.plans_of(self.about(GOOD[:3]), PARAMS, 3, 3)), 3)

    def test_same_technique_refused(self):
        alike = [_plan(p["name"], p["idea"], tuple(p["layers"]["hit"].values()),
                       (p["layers"]["hold"]["material"], "granular grains", p["layers"]["hold"]["register"],
                        p["layers"]["hold"]["time"]), p["relation"]) for p in GOOD]
        with self.assertRaisesRegex(recipe_spec.SpecError, "hold technique"):
            recipe_spec.plans_of(self.about(alike), PARAMS, 4)

    def test_same_register_and_time_everywhere_pass(self):
        """The request often fixes them (the hit at the start): only material and technique are checked."""
        alike = []
        for p in GOOD:
            hit = dict(p["layers"]["hit"], register="tuned to 7200", time="at 0")
            alike.append({**p, "layers": {"hit": hit, "hold": p["layers"]["hold"]}})
        self.assertEqual(len(recipe_spec.plans_of(self.about(alike), PARAMS, 4)), 4)

    def test_missing_aspect_and_relation(self):
        bad = [dict(GOOD[0], layers={"hit": {"material": "x", "technique": "y", "register": "z"},
                                     "hold": GOOD[0]["layers"]["hold"]})] + GOOD[1:]
        with self.assertRaisesRegex(recipe_spec.SpecError, "give time"):
            recipe_spec.plans_of(self.about(bad), PARAMS, 4)
        bad = [{k: v for k, v in GOOD[0].items() if k != "relation"}] + GOOD[1:]
        with self.assertRaisesRegex(recipe_spec.SpecError, "relation"):
            recipe_spec.plans_of(self.about(bad), PARAMS, 4)

    def test_values_checked(self):
        bad = [dict(GOOD[0], values={"room": 0.5})] + GOOD[1:]
        with self.assertRaisesRegex(recipe_spec.SpecError, "moved by a quality"):
            recipe_spec.plans_of(self.about(bad), PARAMS, 4)
        bad = [dict(GOOD[0], values={"hit_pitch": 20000})] + GOOD[1:]
        with self.assertRaisesRegex(recipe_spec.SpecError, "outside its range"):
            recipe_spec.plans_of(self.about(bad), PARAMS, 4)

    def test_option_values(self):
        plans = recipe_spec.plans_of(self.about(GOOD), PARAMS, 4)
        params = {**PARAMS, "plan": recipe_spec.plan_param(plans)}
        panel = {"room": 0.3, "bright": 0.5, "hit_pitch": 7200, "plan": "wood freeze", "variation": 1}
        self.assertEqual(recipe_spec.option_values(QUALITIES, plans, params, panel, 1, [7], 6), {})
        made = [recipe_spec.option_values(QUALITIES, plans, params, panel, k, [7], 6) for k in range(2, 7)]
        self.assertEqual([m["plan"] for m in made],
                         ["glass bank", "skin stretch", "metal grains", "wood freeze", "glass bank"])
        self.assertEqual(made[0]["room"], 0.9)          # the plan's own quality position
        self.assertEqual(made[2]["hit_pitch"], 8400)    # the plan's values
        rooms = sorted(m["room"] for m in made[1:2] + made[2:4])
        self.assertEqual(len(set(rooms)), len(rooms))
        brights = [m["bright"] for m in made]
        self.assertEqual(len(set(brights)), 5)          # every option its own quality point
        self.assertTrue(all(0.1 <= b <= 0.9 for b in brights))

    def test_qualities_spread_without_plans(self):
        made = [recipe_spec.option_values(QUALITIES, [], PARAMS, {"variation": 1}, k, [3], 5) for k in range(2, 6)]
        self.assertTrue(all("plan" not in m for m in made))
        self.assertEqual(len({m["room"] for m in made}), 4)

    def test_plan_cards(self):
        plans = recipe_spec.plans_of(self.about(GOOD), PARAMS, 4)
        cards = recipe_spec.plan_cards(plans, QUALITIES, PARAMS)
        self.assertEqual(cards[2]["values"], {"room": 0.9, "plan": "glass bank"})
        self.assertEqual(cards[0]["values"], {"hit_pitch": 8400, "plan": "metal grains"})
        self.assertEqual(cards[0]["description"], "heard: a struck plate torn into sparse grains")
        self.assertEqual(cards[1]["chain"]["hold"], ["spectral freeze"])

    def test_a_plan_has_qualities_of_its_own(self):
        tear = {"ends": ["whole", "torn to grains"], "moves": {"hit_pitch": [[0, 6000], [1, 9000]]}, "value": 0.25}
        own = [dict(GOOD[0], values={}, qualities={"tear": tear, "distance": 0.2})] + GOOD[1:]
        plans = recipe_spec.plans_of(self.about(own), PARAMS, 4)
        self.assertEqual(list(recipe_spec.plan_qualities(plans, PARAMS, QUALITIES)), ["metal grains"])
        self.assertEqual(list(recipe_spec.qualities_for(QUALITIES, plans, PARAMS, "metal grains")), ["distance", "light", "tear"])
        self.assertEqual(list(recipe_spec.qualities_for(QUALITIES, plans, PARAMS, "wood freeze")), ["distance", "light"])
        cards = recipe_spec.plan_cards(plans, QUALITIES, PARAMS)
        self.assertEqual(cards[0]["values"], {"room": 0.2, "hit_pitch": 6750, "plan": "metal grains"})
        self.assertEqual(list(cards[0]["qualities"]), ["tear"])
        self.assertNotIn("qualities", cards[1])
        params = {**PARAMS, "plan": recipe_spec.plan_param(plans)}
        panel = {"room": 0.3, "bright": 0.5, "hit_pitch": 7200, "plan": "skin stretch", "variation": 1}
        made = recipe_spec.option_values(QUALITIES, plans, params, panel, 2, [7], 4)   # option 2: the plan after
        self.assertEqual(made["plan"], "metal grains")
        self.assertTrue(6000 + 0.1 * 3000 <= made["hit_pitch"] <= 6000 + 0.9 * 3000)   # its own quality, spread
        self.assertEqual(made["room"], 0.2)                                             # where it starts on a shared one

    def test_the_listen_tests_qualities_hold_the_panel_plans_own(self):
        # the hub sends shared + the panel plan's own (qualities_for); the worker must not take them all for shared
        from bach_mcp.audio_processing import worker
        tear = {"ends": ["whole", "torn"], "moves": {"hit_pitch": [[0, 6000], [1, 9000]]}, "value": 0.25}
        plans = recipe_spec.plans_of(self.about([dict(GOOD[0], values={}, qualities={"tear": tear})] + GOOD[1:]),
                                     PARAMS, 4)
        params = {**PARAMS, "plan": recipe_spec.plan_param(plans)}
        request = {"spec": params, "plans": plans, "options": 4,
                   "qualities": recipe_spec.qualities_for(QUALITIES, plans, params, "metal grains")}
        panel = {"room": 0.3, "bright": 0.5, "hit_pitch": 7200, "plan": "metal grains", "variation": 1}
        made = [worker.option_values(request, "", dict(panel), k) for k in range(2, 6)]   # option 5: metal grains again
        self.assertEqual([m["plan"] for m in made], ["wood freeze", "glass bank", "skin stretch", "metal grains"])

    def test_a_plans_own_qualities_are_checked(self):
        for qualities, says in (
                ({"distance": {"ends": ["a", "b"], "moves": {"hit_pitch": [[0, 6000], [1, 9000]]}}}, "is a shared quality"),
                ({"wet": {"ends": ["a", "b"], "moves": {"room": [[0, 0], [1, 1]]}}}, "which the shared quality distance moves"),
                ({"tear": {"ends": ["a", "b"], "moves": {"nothing": [[0, 0], [1, 1]]}}}, "does not declare"),
                ({"tear": {"ends": ["a", "b"], "moves": {"hit_pitch": [[0, 6000], [1, 9000]]}}}, "moved by a quality")):
            bad = [dict(GOOD[0], qualities=qualities)] + GOOD[1:]   # GOOD[0] sets hit_pitch in its values
            if says != "moved by a quality":
                bad[0] = dict(bad[0], values={})
            with self.assertRaisesRegex(recipe_spec.SpecError, says):
                recipe_spec.plans_of(self.about(bad), PARAMS, 4)
        tear = {"ends": ["a", "b"], "moves": {"hit_pitch": [[0, 6000], [1, 9000]]}}
        about = self.about([dict(GOOD[0], values={}, qualities={"tear": tear})] + GOOD[1:], spread={"hit_pitch": [5000, 9000]})
        with self.assertRaisesRegex(recipe_spec.SpecError, "a quality moves it"):
            recipe_spec.spread_of(about, PARAMS)

    def test_description_and_chain_asked(self):
        for drop, says in (("description", 'give "description"'), ("chain", 'give "chain"')):
            bad = [{k: v for k, v in GOOD[0].items() if k != drop}] + GOOD[1:]
            with self.assertRaisesRegex(recipe_spec.SpecError, says):
                recipe_spec.plans_of(self.about(bad), PARAMS, 4)
        for chain, says in (({"hit": ["x"]}, "chain has no hold"), ({"hit": [], "hold": [], "bed": []}, "chain names bed"),
                            ({"hit": "grains", "hold": []}, "list of steps")):
            bad = [dict(GOOD[0], chain=chain)] + GOOD[1:]
            with self.assertRaisesRegex(recipe_spec.SpecError, says):
                recipe_spec.plans_of(self.about(bad), PARAMS, 4)


class ExploreByPlanTest(unittest.TestCase):
    def test_a_plan_not_kept_comes_first(self):
        def fp(*desc):
            return {"desc": list(desc), "clap": [1.0, 0.0], "match": 0.5}
        anchor = fp(0, 0)
        versions = [(2, fp(9, 9)), (3, fp(8, 9)), (4, fp(1, 1)), (5, fp(9, 8))]
        plans = {1: "a", 2: "b", 3: "b", 4: "c", 5: "b"}
        got = explore.choose(anchor, versions, 2, plans=plans)
        self.assertEqual(sorted(plans[o] for o in got["chosen"]), ["b", "c"])
        self.assertEqual(got["far"], 0)


TWO = """# Two plans: loud and flipped, or soft and as it is.
import audio_core as ac

def loud(x, sr, p):
    return x[:, ::-1] * ac.db(p["gain_db"])

def soft(x, sr, p):
    return x * ac.db(p["gain_db"] - 12)

def process(x, sr, p):
    return {"loud flip": loud, "soft still": soft}[p["plan"]](x, sr, p)
"""
TWO_PLANS = [
    {"name": "loud flip", "idea": "the sound pushed forward with its sides swapped",
     "description": "the sound closer, its sides swapped", "chain": {"body": []},
     "layers": {"body": {"material": "the source itself", "technique": "channels flipped",
                         "register": "as recorded", "time": "unchanged length"}}, "values": {"gain_db": 0}},
    {"name": "soft still", "idea": "a distant quiet trace of the original",
     "description": "a faint trace far behind", "chain": {"body": []},
     "layers": {"body": {"material": "a faint echo", "technique": "attenuated only",
                         "register": "octave lower feel", "time": "held back"}}},
]


class ToolPlansTests(Memory):
    def setUp(self):
        self.gain, self.params = GAIN, GAIN_PARAMS
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.root = prepare(self.folder)
        self.runner = ProcessRunner(lambda *a: None, lambda: self.root, models={}, settle=0.01, timeout=60)
        self.addCleanup(self.runner.close)
        self.mcp, self.bridge = FakeMCP(), MaxLike(self.runner)
        self.addCleanup(self.bridge.close)
        register_buffer_process_tools(self.mcp, self.bridge)
        source, buf = self.memory(frames=4800, channels=2)
        buf.array[:, 0], buf.array[:, 1] = 0.5, 0.1
        self.runner.set_source("amp", source)
        self.runner.set_setting("amp", "variations", ["2"])
        self.runner.set_setting("amp", "plans", ["3"])   # plans on (the default is 1)
        serve_runner(self.runner)
        self.addCleanup(serve_runner, None)
        self.addCleanup(serve_targets, None)
        serve_targets(lambda: Target("amp", "buffer", self.root))

    def saved(self):
        with open(os.path.join(self.root, "recipes", "amp.json"), encoding="utf-8") as f:
            return json.load(f)

    def test_no_plans_refused(self):
        result = self.mcp.tools["send_buffer_process"](self.gain, self.params)
        self.assertTrue(result.startswith("ERROR: no plans"), result)

    def test_plans_1_one_process_no_plans(self):
        """plans 1 (the default): no plans step, plans and plan_ functions refused, one process loads."""
        send = self.mcp.tools["send_buffer_process"]
        self.runner.set_setting("amp", "plans", ["1"])
        step = send("", self.params, plans=json.dumps(TWO_PLANS))
        self.assertTrue(step.startswith("ERROR"), step)
        self.assertIn("plans setting is 1", step)
        refused = send(TWO, self.params, plans=json.dumps(TWO_PLANS))
        self.assertIn("plans setting is 1", refused)
        result = send(self.gain, self.params)
        self.assertTrue(result.startswith("OK."), result)
        self.assertNotIn("plans", self.saved())

    def test_plans_sent_kept_and_the_menu_made(self):
        send = self.mcp.tools["send_buffer_process"]
        result = send(TWO, self.params, plans=json.dumps(TWO_PLANS))
        self.assertTrue(result.startswith("OK."), result)
        self.assertIn("Plans (option 1 the panel's", result)
        about = self.saved()
        self.assertEqual(about["params"]["plan"]["options"], ["loud flip", "soft still"])
        self.assertEqual([q["name"] for q in about["plans"]], ["loud flip", "soft still"])
        self.assertEqual([q["name"] for q in about["plan_cards"]], ["loud flip", "soft still"])
        self.assertEqual(about["plan_cards"][1]["description"], "a faint trace far behind")
        self.assertNotIn("quick_variations", about)
        self.runner.forget("amp")
        self.runner.set_setting("amp", "variations", ["2"])               # forgotten: its settings too
        self.runner.set_setting("amp", "plans", ["3"])   # plans on (the default is 1)
        result = send(TWO, self.params)                                  # not sent again: kept
        self.assertTrue(result.startswith("OK."), result)
        self.assertIn("loud flip", self.saved()["params"]["plan"]["options"])

    def test_a_plan_the_code_does_not_make(self):
        code = TWO.replace('"soft still": soft', '"soft": soft')
        result = self.mcp.tools["send_buffer_process"](code, self.params, plans=TWO_PLANS)
        self.assertTrue(result.startswith("ERROR: the code does not make every plan"), result)
        self.assertIn("missing: soft still", result)

    def test_a_chain_its_code_does_not_make_is_refused(self):
        lying = [dict(TWO_PLANS[0], chain={"body": ["grains scan 0", "my own words"]}), TWO_PLANS[1]]
        result = self.mcp.tools["send_buffer_process"](TWO, self.params, plans=lying)
        self.assertTrue(result.startswith("ERROR"), result)
        self.assertIn('loud flip, body: "grains scan 0"', result)
        self.assertNotIn("my own words", result)

    def test_listen_0_renders_every_plan_once_and_says_the_times(self):
        result = self.mcp.tools["send_buffer_process"](TWO, self.params, plans=TWO_PLANS)
        self.assertTrue(result.startswith("OK."), result)
        self.assertIn("Not measured (the instance's listen is 0)", result)
        self.assertIn("1 loud flip, 2 soft still", result)
        self.assertIn("Times: check", result)
        self.assertNotIn("Options (rendered here", result)               # no table: nothing measured
        self.assertIn("Rendered on the real sound:", result)
        self.assertNotIn("listen test", result.lower())                   # nothing listens with listen 0

    def test_listen_0_a_plan_that_fails_on_the_real_sound_is_an_error(self):
        # fails only on the real sound (4800 frames here; the test sound has 96000)
        broken = TWO.replace('    return x * ac.db(p["gain_db"] - 12)',
                             '    if len(x) < 10000:\n        raise ValueError("no soft today")\n    return x')
        result = self.mcp.tools["send_buffer_process"](broken, self.params, plans=TWO_PLANS)
        self.assertTrue(result.startswith("ERROR"), result)
        self.assertIn("option 2 (plan 'soft still') fails", result)
        self.assertIn("rendering the options on the real sound", result)
        self.assertNotIn("listen test", result.lower())
        self.assertIn("no soft today", result)
        self.assertIn("Nothing was loaded", result)

    def test_every_plan_on_the_test_sound_every_failure_said_together(self):
        """listen 0 too: each plan runs on the test sound first, and all that fail come back in one answer."""
        broken = (TWO.replace('    return x * ac.db(p["gain_db"] - 12)', '    raise ValueError("no soft today")')
                  .replace('    return x[:, ::-1] * ac.db(p["gain_db"])', '    raise KeyError("no loud either")'))
        result = self.mcp.tools["send_buffer_process"](broken, self.params, plans=TWO_PLANS)
        self.assertIn("on the two-second test sound: 2 runs fail, every one tried", result)
        self.assertIn("no soft today", result)
        self.assertIn("no loud either", result)

    def test_two_plans_failing_on_the_real_sound_said_together(self):
        broken = (TWO.replace('    return x * ac.db(p["gain_db"] - 12)',
                              '    if len(x) < 10000:\n        raise ValueError("no soft today")\n    return x')
                  .replace('    return x[:, ::-1] * ac.db(p["gain_db"])',
                           '    if len(x) < 10000:\n        raise KeyError("no loud either")\n    return x'))
        result = self.mcp.tools["send_buffer_process"](broken, self.params, plans=TWO_PLANS)
        self.assertIn("2 options fail, every one rendered", result)
        self.assertIn("option 1 (plan 'loud flip') fails", result)
        self.assertIn("option 2 (plan 'soft still') fails", result)

    def test_the_file_takes_what_the_plans_step_passed(self):
        """The file's send without layers/materials: the plans step's are used, not an older version's."""
        materials = {"body": {"text": "a struck metal", "plans": {"loud flip": {"text": "a bell"}}}}
        ok = self.mcp.tools["send_buffer_process"]("", self.params, plans=TWO_PLANS, materials=materials)
        self.assertTrue(ok.startswith("PLANS OK"), ok)
        self.assertIn("plans, materials, params sent here are kept: leave them out", ok)
        result = self.mcp.tools["send_buffer_process"](TWO, self.params)
        self.assertTrue(result.startswith("OK."), result)
        with open(os.path.join(self.root, "recipes", "amp.json"), encoding="utf-8") as f:
            saved = json.load(f)
        self.assertIn("body_loud_flip", saved["materials"])
        self.assertEqual([q["name"] for q in saved["plans"]], ["loud flip", "soft still"])

    def test_listen_0_option_1_that_fails_names_its_plan(self):
        broken = TWO.replace('    return x[:, ::-1] * ac.db(p["gain_db"])',
                             '    if len(x) < 20000:   # the real source is short, the test sound is not\n'
                             '        raise ValueError("no loud today")\n    return x')
        result = self.mcp.tools["send_buffer_process"](broken, self.params, plans=TWO_PLANS)
        self.assertIn("rendering option 1 on the real sound: option 1 (plan 'loud flip') fails", result)
        self.assertNotIn("listen test", result.lower())

    def test_listen_0_a_silent_plan_is_an_error(self):
        silent = TWO.replace('    return x * ac.db(p["gain_db"] - 12)', '    return x * 0.0')
        result = self.mcp.tools["send_buffer_process"](silent, self.params, plans=TWO_PLANS)
        self.assertTrue(result.startswith("ERROR"), result)
        self.assertIn("option 2 (plan 'soft still') is silent", result)

    def test_plans_step_ok_writes_nothing_and_the_file_still_goes(self):
        send = self.mcp.tools["send_buffer_process"]
        result = send("", self.params, plans=TWO_PLANS)
        self.assertTrue(result.startswith("PLANS OK: 2 plans"), result)
        self.assertIn("Now write the whole file", result)
        self.assertFalse(os.path.exists(os.path.join(self.root, "recipes", "amp.py")))
        self.assertFalse(self.runner.already_sent("amp"))
        self.assertTrue(send(TWO, self.params, plans=TWO_PLANS).startswith("OK."))

    def test_plans_step_refuses_alike_plans_before_any_file(self):
        alike = [dict(TWO_PLANS[0]), dict(TWO_PLANS[1], layers=TWO_PLANS[0]["layers"])]
        result = self.mcp.tools["send_buffer_process"]("", self.params, plans=alike)
        self.assertTrue(result.startswith("ERROR"), result)
        self.assertIn("one composition", result)
        self.assertIn("send them again alone (code empty)", result)

    def test_plans_step_refuses_plans_whose_chains_name_the_same_ways(self):
        same = {"body": ["resonator filters", "hold scan 0", "saturate 0.3", "morph frames"]}
        plans = [dict(TWO_PLANS[0], chain=same), dict(TWO_PLANS[1], chain=same)]
        result = self.mcp.tools["send_buffer_process"]("", self.params, plans=plans)
        self.assertIn("will be built by the same calls (their chains)", result)
        self.assertIn("hold, morph:frames, resonator:filters, saturate", result)

    def test_plans_step_without_params_leaves_values_for_the_file(self):
        result = self.mcp.tools["send_buffer_process"]("", plans=TWO_PLANS)
        self.assertTrue(result.startswith("PLANS OK"), result)
        self.assertIn("values and qualities are checked with the file", result)

    def test_plans_step_counts_and_layers(self):
        send = self.mcp.tools["send_buffer_process"]
        self.assertIn("1 given", send("", self.params, plans=TWO_PLANS[:1]))
        result = send("", self.params, plans=TWO_PLANS, layers={"hit": {"text": "a metal strike"}})
        self.assertIn("layer body is not among the layers (hit)", result)

    def test_empty_code_without_plans_is_still_an_error(self):
        self.assertIn("code is empty", self.mcp.tools["send_buffer_process"](""))

    def test_params_or_layers_alone_are_kept_for_the_file(self):
        kept = self.mcp.tools["send_buffer_process"]("", self.params)
        self.assertTrue(kept.startswith("KEPT: params"), kept)

    def test_a_refused_plans_step_keeps_its_layers_and_materials(self):
        """2026-12-13: plans refused, then sent alone: the layers and materials of the refused send stay."""
        layers = {"body": {"text": "a sound"}}
        materials = {"body": {"text": "a struck metal", "plans": {"loud flip": {"text": "a bell"}}}}
        alike = [dict(TWO_PLANS[0]), dict(TWO_PLANS[1], layers=TWO_PLANS[0]["layers"])]
        refused = self.mcp.tools["send_buffer_process"]("", self.params, plans=alike, layers=layers,
                                                         materials=materials)
        self.assertTrue(refused.startswith("ERROR"), refused)
        ok = self.mcp.tools["send_buffer_process"]("", plans=TWO_PLANS)
        self.assertTrue(ok.startswith("PLANS OK"), ok)
        self.assertIn("layers, materials, params sent here are kept", ok)

    def test_a_whole_file_refused_for_its_plans_points_to_the_plans_step(self):
        alike = [dict(TWO_PLANS[0]), dict(TWO_PLANS[1], layers=TWO_PLANS[0]["layers"])]
        result = self.mcp.tools["send_buffer_process"](TWO, self.params, plans=alike)
        self.assertIn("Next time send the plans alone first", result)

    def test_alike_plans_refused(self):
        alike = [dict(TWO_PLANS[0]), dict(TWO_PLANS[1], layers=TWO_PLANS[0]["layers"])]
        result = self.mcp.tools["send_buffer_process"](TWO, self.params, plans=alike)
        self.assertTrue(result.startswith("ERROR"), result)
        self.assertIn("one composition", result)

    def test_every_problem_found_before_sound_comes_in_one_answer(self):
        alike = [dict(TWO_PLANS[0]), dict(TWO_PLANS[1], layers=TWO_PLANS[0]["layers"])]
        code = TWO.replace('"soft still": soft', '"soft": soft').replace("import audio_core as ac",
                                                                          "import audio_core as ac\nimport random")
        result = self.mcp.tools["send_buffer_process"](code, self.params, plans=alike)
        self.assertTrue(result.startswith("ERROR: 3 problems"), result)
        self.assertIn("one composition", result)
        self.assertIn("missing: soft still", result)
        self.assertIn("import random", result)

    def test_the_previous_versions_layers_give_way_to_the_plans(self):
        send = self.mcp.tools["send_buffer_process"]
        layers = {"body": {"text": "the source as it is"}}
        self.assertTrue(send(TWO, self.params, plans=TWO_PLANS, layers=layers).startswith("OK."))
        self.runner.forget("amp")
        self.runner.set_setting("amp", "variations", ["2"])
        self.runner.set_setting("amp", "plans", ["3"])   # plans on (the default is 1)
        renamed = [dict(q, layers={"whole": q["layers"]["body"]}, chain={"whole": []}) for q in TWO_PLANS]
        code = TWO.replace("import audio_core as ac", 'import audio_core as ac\nOLD = "body"')   # still named
        result = send(code, self.params, plans=renamed)
        self.assertTrue(result.startswith("OK."), result)
        self.assertIn("the layers of the previous version (body) were dropped", result)

    def test_a_plan_named_with_spaces_made_by_its_function(self):
        # "loud flip" made by def loud_flip: the function found by its normalised name (it crashed the tool)
        code = TWO.replace("def loud(", "def loud_flip(").replace('"loud flip": loud,', '"loud flip": loud_flip,')
        from bach_mcp.tools import recipe_plans
        self.assertIsNone(recipe_plans.construction_refusal(code, ["loud flip", "soft still"]))
        result = self.mcp.tools["send_buffer_process"](code, self.params, plans=TWO_PLANS)
        self.assertTrue(result.startswith("OK."), result)

    def test_a_fault_of_the_tool_is_said_as_the_tools(self):
        from unittest import mock
        with mock.patch.object(recipe_spec, "materials_of", side_effect=AttributeError("boom")):
            result = self.mcp.tools["send_buffer_process"](TWO, self.params, plans=TWO_PLANS)
        self.assertTrue(result.startswith("ERROR of bach-mcp itself, not of your file"), result)
        self.assertIn("do not send again", result)


class SkillAdvertisesNoRefusedCall(unittest.TestCase):
    def test_no_refused_sound_method_in_the_skill(self):
        import re
        from bach_mcp.tools import buffer_process_tools as b
        with open(os.path.join(os.path.dirname(__file__), "..", "bach_mcp", "prompt", "BUFFER_SKILL.md"),
                  encoding="utf-8") as f:
            skill = f.read()
        for name in b.REPLACED_ON_SOUND:
            self.assertIsNone(re.search(r"s\." + name + r"\(", skill), f"the skill offers s.{name}(), which is refused")
        from bach_mcp.tools import recipe_plans
        import inspect
        self.assertNotIn("freeze,", inspect.getsource(recipe_plans.construction_refusal))


if __name__ == "__main__":
    unittest.main()
