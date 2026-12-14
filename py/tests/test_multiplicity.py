"""Multiplicity and re-renders (2026-12-11, the advanced_mask prompt: "hundreds of voices", heard one per layer):
pinned units keep their class measures (an option rendered again kept 1 layer of 4, 6 sounds), "per_author"
spreads a role over uploaders, a layer says its different sounds (not its calls), a labelled field draws per
label with a focus, and the panel's own moves hold over every option of a batch.
Run: python -m unittest discover -s py/tests"""

import os
import sys
import tempfile
import types
import unittest
from unittest import mock

import numpy as np

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_classes as K  # noqa: E402
import audio_compose as C  # noqa: E402
import audio_mask as M  # noqa: E402
from bach_mcp.audio_processing import recipe_spec  # noqa: E402
from bach_mcp.audio_processing.runner import ProcessRunner  # noqa: E402

import test_classes as T  # noqa: E402

SPEC = {"by": "timbre", "of": {"snare": [1, 2, 3], "tom": [10, 11, 12]}}


class PinnedKeepTheirClass(unittest.TestCase):
    def setUp(self):
        K._made.clear()
        K._cache.clear()
        self.patches = [mock.patch("audio_corpus.unit", side_effect=lambda k, fields=None: T.UNITS[int(k)]),
                        mock.patch("audio_corpus.corpora", return_value=[])]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_measured_as_found(self):
        units = [T.Unit(i, T.colour(T.TOM, i)) for i in (14, 15)]
        for u in units:
            u.values.pop("class", None)
        C._measured_as_found("hit", {"classes": SPEC}, units)
        self.assertEqual([u.get("class") for u in units], ["tom", "tom"])

    def test_material_classifies_its_pins(self):
        for i in (14, 15):
            T.UNITS[i].values.pop("class", None)
        C.set_materials({"hit": {"text": "a drum hit", "classes": SPEC}}, {"hit": [14, 15]})
        try:
            got = C.material({}, "hit", 2)
        finally:
            C.set_materials({})
        self.assertEqual([u.get("class") for u in got], ["tom", "tom"])

    def test_a_role_without_classes_is_not_measured(self):
        with mock.patch.object(K, "classify") as classify:
            C._measured_as_found("hit", {"text": "x"}, [T.UNITS[1]])
        classify.assert_not_called()


class PerAuthor(unittest.TestCase):
    def units(self, n):
        return [types.SimpleNamespace(id=i, path=f"/x/{i}.wav") for i in range(n)]

    def test_at_most_n_of_an_author(self):
        found = self.units(8)
        who = ["a", "a", "a", "b", "b", "c", "a", "d"]
        with mock.patch.object(C, "authors", return_value=who):
            got = C._per_author("r", found, 1, 4)
        self.assertEqual([u.id for u in got], [0, 3, 5, 7])
        self.assertIn("4 authors", C._per_author_said["r"])

    def test_too_few_authors_fill_from_the_same_ones_and_say_it(self):
        found = self.units(5)
        with mock.patch.object(C, "authors", return_value=["a"] * 5):
            got = C._per_author("r", found, 1, 3)
        self.assertEqual(len(got), 3)
        self.assertIn("too few authors", C._per_author_said["r"])

    def test_authors_outside_freesound_are_folders(self):
        got = C.authors([types.SimpleNamespace(path="/a/b/one.wav"), types.SimpleNamespace(path="/a/c/two.wav")])
        self.assertEqual(got, ["/a/b", "/a/c"])

    def test_role_key_checked(self):
        recipe_spec.materials_of({"materials": {"v": {"text": "a voice", "per_author": 2}}})
        for bad in (0, True, 1.5, "2"):
            with self.assertRaises(recipe_spec.SpecError):
                recipe_spec.materials_of({"materials": {"v": {"text": "a voice", "per_author": bad}}})


class LayerSounds(unittest.TestCase):
    def test_a_layer_counts_its_different_sounds(self):
        canvas = C.Canvas(48000.0, length_ms=1000)
        lay = canvas.layer("v")
        placed = [{"layer": "v", "sources": [{"unit": i, "path": f"/f/{i % 3}.wav", "start_ms": 0, "end_ms": 9}
                                             for i in range(k, k + 4)]} for k in (0, 2)]
        with mock.patch.object(type(lay), "placed", new_callable=mock.PropertyMock, return_value=placed):
            self.assertEqual(lay.sounds_placed(), 6)   # units 0..5, not 2 calls
            self.assertEqual(lay.files_placed(), 3)


class LabelledFieldDraw(unittest.TestCase):
    def field(self):
        # two labels painted 1.0 and 0.6 in the first column; one alone in the second
        return M.parse({"name": "voice", "y_axis": {"name": "vowel", "unit": "", "low": 0, "high": 2,
                                                    "labels": ["A", "E", "I"]},
                        "step_ms": 1000, "values": [[1.0, 0.0], [0.6, 0.0], [0.0, 1.0]]})

    def test_focus(self):
        f = self.field()
        share = lambda focus: np.mean(np.array(f.draw([0] * 2000, rng=1, focus=focus)) == "A")
        self.assertAlmostEqual(share(1), 1.0 / 1.6, delta=0.04)   # as painted
        self.assertGreater(share(4), 0.85)                         # the strongest, the other still heard
        self.assertLess(share(4), 1.0)
        self.assertEqual(share("peak"), 1.0)
        self.assertEqual(set(f.draw([1000] * 50, rng=1, focus=1)), {"I"})

    def test_bad_focus(self):
        with self.assertRaises(M.MaskError):
            self.field().draw([0], rng=1, focus=0)


class PanelMovesHold(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.runner = ProcessRunner(lambda *a: None, lambda: self.root, settle=0.01, timeout=60)

    def test_a_move_is_held_a_load_restore_is_not(self):
        r = self.runner
        with r._lock:
            r._get("x").silent = True
        r.set_param("x", "density", ["3"])   # the patch giving back its kept values
        with r._lock:
            r._get("x").silent = False
        r.set_param("x", "focus", ["4"])     # the user's move
        r.set_param("x", "plan", ["b"])
        with r._lock:
            self.assertEqual(r._get("x").held, {"focus"})
        r.loaded("x")
        with r._lock:
            self.assertEqual(r._get("x").held, set())



class RepeatNotes(unittest.TestCase):
    def test_one_sound_standing_out_is_said(self):
        from bach_mcp.audio_processing import worker
        got = worker.repeat_notes({"soprano": {"events": 114, "sounds": 42, "most": 26},
                                   "alto": {"events": 126, "sounds": 65, "most": 5}})
        self.assertEqual(len(got), 1)
        self.assertIn("soprano: one sound comes back 26 times", got[0])
        self.assertEqual(worker.repeat_notes(None), [])


if __name__ == "__main__":
    unittest.main()
