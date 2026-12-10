"""Measures in the code (2026-12-09): the words (CLAP) find the units, the recipe may order, pick, scale and tune
them by the database's analysis: names checked (statically and when run), units without the value said in the
answer, never a silent None. The event qualities noisy/tonal read periodicity and pitched (flatness tells nothing).
Run: python -m unittest discover -s py/tests"""

import os
import sys
import types
import unittest

import numpy as np

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_compose as C  # noqa: E402
import audio_events as E  # noqa: E402
import audio_corpus  # noqa: E402
from bach_mcp.tools.buffer_process_tools import static_check  # noqa: E402

COLUMNS = ("pitch", "pitched", "pitch_std", "lufs", "centroid_mean")
CORPUS = types.SimpleNamespace(path="/fake.db", name="fake", columns=COLUMNS, _fill=lambda units, keys: None)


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


def units():
    return [Unit(1, pitch=6700.0, pitched=0.9, lufs=-20.0, centroid_mean=800.0),
            Unit(2, pitch=None, pitched=0.1, lufs=-14.0, centroid_mean=4000.0),
            Unit(3, pitch=6020.0, pitched=0.95, lufs=-30.0, centroid_mean=1500.0),
            Unit(4, pitch=7190.0, pitched=0.3, lufs=-25.0, centroid_mean=2500.0)]


class MeasureCalls(unittest.TestCase):
    def setUp(self):
        C.start_run()

    def test_order_by_lowest_first_lacking_last_and_said(self):
        got = [u.id for u in C.order_by(units(), "pitch")]
        self.assertEqual(got, [3, 1, 4, 2])
        self.assertEqual([u.id for u in C.order_by(units(), "-pitch")], [4, 1, 3, 2])
        notes = C.measure_notes()
        self.assertEqual(len(notes), 1)
        self.assertIn("1 of 4 units have no pitch", notes[0])
        self.assertIn("2.wav", notes[0])
        self.assertIn("placed last", notes[0])

    def test_order_by_rank_dict(self):
        got = [u.id for u in C.order_by(units(), {"pitched": 1, "match": 0})]
        self.assertEqual(got, [3, 1, 4, 2])

    def test_wrong_name_is_an_error_not_none(self):
        with self.assertRaisesRegex(ValueError, "no measure 'pich'.*pitch"):
            C.order_by(units(), "pich")
        with self.assertRaisesRegex(ValueError, "of units"):
            C.order_by([np.zeros(10)], "pitch")

    def test_pick_by_where_and_fewer_said(self):
        got = C.pick_by(units(), 2, rank={"centroid_mean": 1, "match": 0}, where={"pitched": [0.6, None]})
        self.assertEqual([u.id for u in got], [3, 1])
        got = C.pick_by(units(), 3, where={"pitched": [0.6, None]})
        self.assertEqual(len(got), 2)   # never filled with units outside
        self.assertTrue(any("2 of 4 units pass" in n for n in C.measure_notes()))

    def test_scale_by_rank_and_proportion(self):
        self.assertEqual(C.scale_by(units(), "lufs", to=(0, 3)), [2.0, 3.0, 0.0, 1.0])
        prop = C.scale_by(units(), "lufs", to=(0, 1), rank=False)
        self.assertAlmostEqual(prop[1], 1.0)
        self.assertAlmostEqual(prop[3], 5 / 16)
        self.assertEqual(C.scale_by(units(), "-lufs", to=(0, 3))[1], 0.0)
        middle = C.scale_by(units(), "pitch", to=(-6, 0))
        self.assertEqual(middle[1], -3.0)
        self.assertTrue(any("given the middle" in n for n in C.measure_notes()))

    def test_tune_to_nearest_and_unpitched_left(self):
        cents = C.tune_to(units(), [6000, 6700, 7200])
        self.assertEqual(cents[0], 0.0)
        self.assertEqual(cents[2], -20.0)
        self.assertEqual(cents[1], 0.0)   # no pitch
        self.assertEqual(cents[3], 0.0)   # pitched 0.3: hardly
        self.assertTrue(any("2 of 4 units have no pitch to tune" in n for n in C.measure_notes()))
        self.assertEqual(C.tune_to(units()[3:], 7200, need=0.2), [10.0])

    def test_a_run_starts_without_notes(self):
        C.order_by(units(), "pitch")
        C.start_run()
        self.assertEqual(C.measure_notes(), [])


CODE = '''# test
import audio_compose
def process(x, sr, p):
    strands = audio_compose.material(p, "strands", 6)
    strands = audio_compose.order_by(strands, "-pitchh")
    g = audio_compose.scale_by(strands, "lufs", to=(-6, 0))
    best = audio_compose.pick_by(strands, 2, rank={"pitched": 1}, where={"centroid": [None, 3000]})
    for u in strands:
        a = u["pitch_stdd"] + u.get("pitch", 0)
    d = {"x": 1}
    b = d["whatever"]
    return x
'''


class StaticCheck(unittest.TestCase):
    def test_every_wrong_measure_at_once(self):
        r = static_check(CODE, set(), None, {"strands"}, set(), columns=set(COLUMNS),
                         role_specs={"strands": {"text": "glass", "rank": {"pitchd": 1}, "where": {"pitched": [0.5, None]}}})
        self.assertFalse(r["ok"])
        said = [e["error"] for e in r["problems"]]
        self.assertEqual(len(said), 4, said)
        self.assertTrue(any("material strands \"rank\"" in e and "pitchd" in e for e in said))
        self.assertTrue(any("order_by" in e and "pitchh" in e for e in said))
        self.assertTrue(any("pick_by(where=)" in e and "centroid_mean" in e for e in said))
        self.assertTrue(any("pitch_stdd" in e for e in said))
        self.assertFalse(any("whatever" in e for e in said))   # a dict, not a unit

    def test_nothing_checked_without_columns(self):
        self.assertTrue(static_check(CODE, set(), None, {"strands"}, set())["ok"])

    def test_right_names_pass(self):
        code = CODE.replace("-pitchh", "-pitch").replace('"centroid"', '"centroid_mean"').replace("pitch_stdd", "pitch_std")
        r = static_check(code, set(), None, {"strands"}, set(), columns=set(COLUMNS),
                         role_specs={"strands": {"text": "glass", "rank": {"pitched": 1, "match": 0.5}}})
        self.assertTrue(r["ok"], r)


class EventQualities(unittest.TestCase):
    def test_noisy_and_tonal_read_pitch_not_flatness(self):
        self.assertEqual(E.QUALITIES["noisy"], ("periodicity_mean", -1.0))
        self.assertEqual(E.QUALITIES["tonal"], ("pitched", 1.0))

    def test_measured_on_samples(self):
        sr = 48000
        t = np.arange(sr) / sr
        tone = np.sin(2 * np.pi * 220 * t)
        noise = np.random.default_rng(0).standard_normal(sr) * 0.3
        m_tone = E.measure(np.stack([tone, tone], 1).astype(np.float32), sr)
        m_noise = E.measure(np.stack([noise, noise], 1).astype(np.float32), sr)
        self.assertGreater(m_tone["pitched"], 0.9)
        self.assertLess(m_noise["pitched"], 0.1)
        self.assertGreater(m_tone["periodicity_mean"], m_noise["periodicity_mean"] + 0.5)


if __name__ == "__main__":
    unittest.main()
