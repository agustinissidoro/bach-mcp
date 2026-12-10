"""The look (2026-12-09): the model sees each role's candidates with their measures before it composes, chooses
what goes together ("units": its pool, in its order) or searches once more, refined (twice per role at most).
Run: python -m unittest discover -s py/tests"""

import os
import sys
import types
import unittest
from unittest import mock

import numpy as np

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_compose as C  # noqa: E402
import audio_corpus  # noqa: E402
from bach_mcp.audio_processing import freesound as F  # noqa: E402
from bach_mcp.audio_processing import recipe_spec  # noqa: E402
from bach_mcp.audio_processing import worker as W  # noqa: E402
from bach_mcp.audio_processing.settings import BufferSettings  # noqa: E402
from bach_mcp.tools import buffer_process_tools as B  # noqa: E402

COLUMNS = ("pitch", "pitched", "centroid_mean")
CORPUS = types.SimpleNamespace(path="/fake.db", name="fake", columns=COLUMNS, _fill=lambda units, keys: None,
                               top_labels=lambda f, n: [])


class Unit(audio_corpus.Unit):
    def __init__(self, i, similarity=0.5, **values):   # noqa: D107 - no database
        self.corpus = CORPUS
        self.id, self.file, self.level, self.parent = i, i, "section", None
        self.path, self.name = f"/s/{i}.wav", f"{i}.wav"
        self.start_ms, self.end_ms, self.duration_ms = 0.0, 4000.0, 4000.0
        self.values = dict(values)
        self.similarity, self.distance, self.style, self.role = similarity, None, None, None
        self.prepare, self.preparation, self.becomes, self.potential = None, None, None, None
        self.rank_score = None

    @property
    def key(self):
        return self.id

    def get(self, key, default=None):
        v = self.values.get(key)
        return default if v is None else v


UNITS = {i: Unit(i, pitch=6000.0 + 100 * i, pitched=0.9, centroid_mean=500.0 * i) for i in range(1, 9)}


class Spec(unittest.TestCase):
    def test_units_checked(self):
        recipe_spec.materials_of({"materials": {"a": {"text": "x", "units": [3, "freesound:4"]}}})
        for bad in ([], "3", [True], [None]):
            with self.assertRaisesRegex(recipe_spec.SpecError, "units"):
                recipe_spec.materials_of({"materials": {"a": {"text": "x", "units": bad}}})

    def test_chosen_units_not_searched_on_freesound(self):
        self.assertTrue(F.searches_freesound({"text": "glass"}))
        self.assertFalse(F.searches_freesound({"text": "glass", "units": [1]}))


class ChosenUnits(unittest.TestCase):
    def setUp(self):
        C.set_materials({"strands": {"text": "glass", "units": [5, 2, 7]}})
        C.set_batch(1, 1)
        C.start_run()
        self.patches = [mock.patch.object(audio_corpus, "unit", side_effect=lambda k, fields=None: UNITS[int(k)]),
                        mock.patch.object(audio_corpus, "own_vectors", return_value={})]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        C.set_materials({})

    def test_the_pool_is_the_models_in_its_order(self):
        got = C.candidates("strands")
        self.assertEqual([u.id for u in got], [5, 2, 7])
        taken = C.material({"variation": 1}, "strands", 3)
        self.assertEqual([u.id for u in taken], [5, 2, 7])

    def test_never_outside_the_choice(self):
        for v in range(1, 6):
            C.start_run()
            ids = {u.id for u in C.material({"variation": v}, "strands", 2)}
            self.assertTrue(ids <= {5, 2, 7})

    def test_batch_options_differ_within_the_choice(self):
        firsts = []
        for option in (1, 2, 3):
            C.set_batch(option, 3)
            C.start_run()
            firsts.append(C.material({"variation": option}, "strands").id)
        self.assertEqual(firsts[0], 5)
        self.assertEqual(len(set(firsts)), 3)

    def test_a_key_no_database_has(self):
        C.set_materials({"strands": {"text": "glass", "units": [99]}})
        with mock.patch.object(audio_corpus, "unit", side_effect=audio_corpus.CorpusError("no unit 99")):
            with self.assertRaisesRegex(audio_corpus.CorpusError, "take keys from the look"):
                C.candidates("strands")


class WorkerLook(unittest.TestCase):
    def test_candidates_with_measures_and_neighbours(self):
        found = [UNITS[i] for i in (1, 2, 3)]
        vectors = {1: np.array([1.0, 0.0]), 2: np.array([0.0, 1.0]), 3: np.array([0.9, 0.1])}
        with mock.patch.object(C, "candidates", return_value=found), \
                mock.patch.object(audio_corpus, "corpora", return_value=[CORPUS]), \
                mock.patch.object(audio_corpus, "own_vectors", return_value=vectors):
            got = W.look({"materials": {"strands": {"text": "glass", "rank": {"pitched": 1}}}})
        role = got["roles"]["strands"]
        self.assertEqual(role["found"], 3)
        self.assertEqual(role["units"][0]["values"]["pitch"], 6100.0)
        self.assertEqual(role["units"][0]["near"][0], 3)   # 1 sounds closest to the third
        self.assertEqual(role["units"][2]["near"][0], 1)
        self.assertIn("centroid_mean", role["measures"])


HEARD = {"ok": True, "freesound": ["strands: 4 found"], "roles": {"strands": {
    "found": 30, "measures": ["pitch", "centroid_mean"],
    "units": [{"key": 12, "about": '12 "glass/a.wav" (section, 4.0 s)', "match": 0.41,
               "values": {"pitch": 6702.0, "centroid_mean": 1234.5}, "near": [2, 0.93]},
              {"key": "freesound:5", "about": "...", "match": 0.38, "values": {"pitch": None, "centroid_mean": 300.0},
               "near": [1, 0.93]}]}}}


class LookStep(unittest.TestCase):
    def setUp(self):
        B._looks.clear()
        self.t = types.SimpleNamespace(playground="", processes="/tmp", process_file="/tmp/x.py")
        self.settings = BufferSettings()

    def look(self, materials, heard=HEARD):
        with mock.patch.object(B, "listen_in_max", return_value=heard) as sent, \
                mock.patch.object(BufferSettings, "measure_columns", return_value=frozenset(COLUMNS)):
            return B._look_step(self.t, None, "buf", "goal", self.settings, materials), sent

    def test_answer_reads_as_a_table(self):
        said, sent = self.look({"strands": {"text": "glass"}})
        self.assertEqual(sent.call_args[0][3]["roles"], ["strands"])
        self.assertTrue(sent.call_args[0][3]["look"])
        self.assertIn("Freesound: strands: 4 found", said)
        self.assertIn("#1 12 m0.41 | 6702 1234 | ~#2 0.93", said)
        self.assertIn("#2 freesound:5 m0.38 | - 300 |", said)
        self.assertIn("one more search of it is allowed", said)
        self.assertIn('"units"', said)

    def test_twice_per_role_then_refused(self):
        self.look({"strands": {"text": "glass"}})
        said, _ = self.look({"strands": {"text": "glass bowl", "where": {"pitched": [0.7, None]}}})
        self.assertIn("its last search", said)
        said, sent = self.look({"strands": {"text": "sine"}})
        sent.assert_not_called()
        self.assertIn("searched 2 times already", said)

    def test_unchanged_roles_not_searched_again(self):
        self.look({"strands": {"text": "glass"}})
        said, sent = self.look({"strands": {"text": "glass"}})
        sent.assert_not_called()
        self.assertIn("unchanged", said)

    def test_chosen_units_and_bad_names(self):
        said, sent = self.look({"strands": {"text": "glass", "units": [12]}})
        sent.assert_not_called()
        said, sent = self.look({"strands": {"text": "glass", "rank": {"pitchd": 1}}})
        sent.assert_not_called()
        self.assertIn("pitchd", said)

    def test_a_new_prompt_starts_again(self):
        self.look({"strands": {"text": "glass"}})
        self.look({"strands": {"text": "bowl"}})
        B._looks["buf"]["goal"] = "another"
        said, sent = self.look({"strands": {"text": "sine"}})
        sent.assert_called_once()

    def test_max_not_there(self):
        said, _ = self.look({"strands": {"text": "glass"}}, {"ok": False, "max": True, "error": "no runner"})
        self.assertIn("no runner", said)
        self.assertEqual(B._looks["buf"]["count"], {})   # a failed look does not count


if __name__ == "__main__":
    unittest.main()
