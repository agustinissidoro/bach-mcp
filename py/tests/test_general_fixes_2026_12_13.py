"""General fixes from the extensions1 run (2026-12-13): painted quiet by falling masks, a bus layer's material,
materials merged by role, "near" in a rank, extensions not available told to the model, deliberate kills."""
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_mask  # noqa: E402
from bach_mcp.audio_processing import extensions, recipe_spec, runner  # noqa: E402
from bach_mcp.tools import buffer_process_tools as B  # noqa: E402



class PaintedQuiet(unittest.TestCase):
    def tearDown(self):
        audio_mask.set_masks(None)

    def test_masks_falling_to_a_small_part_paint_the_quiet(self):
        # 0.9 until 2 s, then 0.12: above the gate, but fallen to an eighth
        values = [0.9] * 40 + [0.12] * 40
        audio_mask.set_masks({"a": {"kind": "lane", "step_ms": 50, "values": values}})
        self.assertTrue(audio_mask.all_out(2100, 2600))
        self.assertFalse(audio_mask.all_out(500, 1000))   # loud there: a cut there is not theirs


class BusLayer(unittest.TestCase):
    def plans(self, room_material="the four layers sent"):
        def one(name, voice, tech, room_tech):
            return {"name": name, "idea": f"{name} idea {voice} {tech}", "description": "d",
                    "relation": "the room holds the voice",
                    "chain": {"voice": [], "room": ["bus space " + room_tech]},
                    "layers": {"voice": {"material": voice, "technique": tech, "register": "r", "time": "t"},
                               "room": {"material": room_material, "technique": room_tech + " reverb",
                                        "register": "all", "time": "throughout"}}}
        return [one("a", "sung vowels", "chopped onsets", "small"),
                one("b", "spoken syllables", "cut at own onsets", "hall"),
                one("c", "whispered breaths", "granular cloud", "dark plate")]

    def test_a_bus_layer_material_is_not_compared(self):
        about = {"plans": self.plans(), "layers": {"voice": {"text": "v"}, "room": {"text": "r"}}}
        recipe_spec.plans_of(about, {}, 3, 3)
        self.assertEqual(recipe_spec.bus_layers(about["plans"]), {"room"})


class Materials(unittest.TestCase):
    def test_a_look_of_some_roles_changes_those(self):
        before = {"a": {"text": "1"}, "b": {"text": "2"}, "c": {"text": "3"}}
        merged, kept = B.merge_materials(before, {"a": {"text": "x"}, "c": None})
        self.assertEqual(merged, {"a": {"text": "x"}, "b": {"text": "2"}})
        self.assertEqual(kept, ["b"])

    def test_another_set_replaces(self):
        merged, kept = B.merge_materials({"a": {"text": "1"}}, {"z": {"text": "x"}})
        self.assertEqual(merged, {"z": {"text": "x"}})
        self.assertEqual(kept, [])

    def test_near_in_a_rank_says_where_it_goes(self):
        import ast
        wrong = B._unknown_measures(ast.parse(""), {"pitch"}, {"s": {"text": "t", "rank": {"near": 7300}}})
        self.assertIn('{"pitch": {"near": 7300', wrong[0]["error"])


class Extensions(unittest.TestCase):
    def test_a_segment_keeps_the_extension_s_own_fields(self):
        import audio_ext as ax
        got = ax.checked_segments([{"start_ms": 0, "end_ms": 50, "label": "oʊ", "five": "o", "raw": [1, 2]}], 100.0)
        self.assertEqual(got[0]["five"], "o")
        self.assertNotIn("raw", got[0])   # only plain values

    def test_an_extension_not_ready_is_told(self):
        scan = extensions.Scan("", [{"name": "vowelizer", "sha": "s", "status": "quarantined: a test"}])
        with mock.patch.object(extensions, "_read_json", return_value={}):
            lines = extensions.sheet_lines(scan)
        self.assertIn("not available now", lines[0])
        self.assertIn("vowelizer (quarantined: a test)", lines[0])

    def test_a_ready_one_quarantined_since_the_scan_is_told(self):
        scan = extensions.Scan("", [{"name": "v", "sha": "s", "status": "ready", "offered": True, "slot": "segment",
                                     "description": "d", "jobs": {"vowels": "probabilities"}}])
        with mock.patch.object(extensions, "_read_json", return_value={"s": {"why": "stopped"}}):
            lines = extensions.sheet_lines(scan)
        self.assertEqual(len(lines), 1)
        self.assertIn("v (quarantined: stopped)", lines[0])
        with mock.patch.object(extensions, "_read_json", return_value={}):
            lines = "\n".join(extensions.sheet_lines(scan))
        self.assertIn("inside the core", lines)
        self.assertIn("s.v()", lines)

    def test_a_worker_ended_on_purpose_leaves_no_marks(self):
        folder = tempfile.mkdtemp()
        worker = mock.Mock(pid=4242, stdin=None)
        open(os.path.join(folder, "running-4242-1.json"), "w").close()
        open(os.path.join(folder, "running-999-1.json"), "w").close()
        with mock.patch.object(runner, "EXTENSION_MARKS", folder):
            runner._end(worker)
        self.assertEqual(os.listdir(folder), ["running-999-1.json"])


if __name__ == "__main__":
    unittest.main()
