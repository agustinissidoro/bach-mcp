"""A role's qualities (2026-12-09, ligetian_texture: tonal strands chosen noisy): the words (CLAP) find what a
sound is, the role's "where" and "rank" (the database's measures) decide what it has; Freesound's own
descriptors stand in for ours before the download; the Selection shows each chosen unit's measures.
Run: python -m unittest discover -s py/tests"""

import os
import sqlite3
import sys
import tempfile
import types
import unittest
from unittest import mock

import numpy as np

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_compose as C  # noqa: E402
import audio_core as ac  # noqa: E402
import audio_corpus  # noqa: E402
from bach_mcp.audio_processing import freesound as F  # noqa: E402
from bach_mcp.audio_processing import measures, recipe_spec  # noqa: E402

COLUMNS = ("pitched", "pitch_std", "onset_density", "centroid_mean")
CORPUS = types.SimpleNamespace(path="/fake.db", name="fake", columns=COLUMNS, _fill=lambda units, keys: None)


class Unit(audio_corpus.Unit):
    def __init__(self, i, similarity, **values):   # noqa: D107 - no database
        self.corpus = CORPUS
        self.id, self.file, self.level, self.parent = i, i, "section", None
        self.path, self.name = f"/s/{i}.wav", str(i)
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


# close to the words but noisy (1-4), close and pitched (5-8), pitched but far from the words (9-10)
POOL = ([(i, 0.60 - 0.01 * i, 0.0, None) for i in (1, 2, 3, 4)]
        + [(i, 0.58 - 0.005 * i, 0.95, 5.0 + i) for i in (5, 6, 7, 8)]
        + [(i, 0.30, 1.0, 2.0) for i in (9, 10)] + [(i, 0.25, 0.0, None) for i in (11, 12, 13)])


def found(name, corpus=None, fields=None, limit=None, text=None):
    units = [Unit(i, s, pitched=p, pitch_std=sd) for i, s, p, sd in POOL]
    role = C._roles.get(name) or {}
    return audio_corpus.rank_units(units, role.get("rank")) if role.get("rank") else units


class RankTerms(unittest.TestCase):
    def test_match_added_when_not_named(self):
        terms = audio_corpus.rank_terms({"pitched": 1})
        self.assertIn(("match", audio_corpus.RANK_MATCH, None), terms)
        self.assertEqual(audio_corpus.rank_terms({"pitched": 1, "match": 0})[-1], ("match", 0.0, None))

    def test_near_and_refusals(self):
        self.assertIn(("pitch", 1.0, 7200.0), audio_corpus.rank_terms({"pitch": {"near": 7200}}))
        with self.assertRaisesRegex(audio_corpus.CorpusError, "no descriptor brightness"):
            audio_corpus.rank_terms({"brightness": 1}, COLUMNS)
        with self.assertRaises(audio_corpus.CorpusError):
            audio_corpus.rank_terms({"pitched": "high"})
        with self.assertRaises(audio_corpus.CorpusError):
            audio_corpus.rank_terms([])

    def test_scores(self):
        rows = [{"a": 1.0, "b": 9.0}, {"a": 3.0, "b": 1.0}, {"a": None, "b": 5.0}]
        more_a = audio_corpus.rank_scores(rows, {"a": 1, "match": 0}, lambda r, k: r.get(k))
        self.assertEqual(int(np.argmax(more_a)), 1)
        self.assertEqual(more_a[2], 0.0)   # a value the row lacks: its key's worst
        less_b = audio_corpus.rank_scores(rows, {"b": -1, "match": 0}, lambda r, k: r.get(k))
        self.assertEqual(int(np.argmax(less_b)), 1)
        near = audio_corpus.rank_scores(rows, {"b": {"near": 5.5}, "match": 0}, lambda r, k: r.get(k))
        self.assertEqual(int(np.argmax(near)), 2)

    def test_match_is_compared_within_each_database(self):
        rows = [("a", 0.9), ("a", 0.8), ("b", 0.3), ("b", 0.2)]
        s = audio_corpus.rank_scores(rows, {"match": 1}, lambda r, k: r[1], group=lambda r: r[0])
        self.assertEqual(s[0], s[2])   # each database's best alike

    def test_units_ordered_with_scores(self):
        units = [Unit(i, s, pitched=p, pitch_std=sd) for i, s, p, sd in POOL]
        out = audio_corpus.rank_units(units, {"pitched": 1, "match": 0})
        self.assertGreaterEqual(out[0].values["pitched"], 0.95)
        self.assertTrue(all(u.rank_score is not None for u in out))


class SpecChecksRank(unittest.TestCase):
    def test_rank_is_a_role_key(self):
        roles = recipe_spec.materials_of({"materials": {"s": {"text": "a glass", "rank": {"pitched": 1, "pitch": {"near": 7000}}}}})
        self.assertIn("rank", roles["s"])

    def test_bad_rank_refused(self):
        with self.assertRaisesRegex(recipe_spec.SpecError, "material s: rank pitched"):
            recipe_spec.materials_of({"materials": {"s": {"text": "a glass", "rank": {"pitched": "yes"}}}})


class MaterialByRank(unittest.TestCase):
    def setUp(self):
        C.set_batch()
        C.set_layers({})
        ac.start_chances({"seed": 1, "variation": 1})
        self.patches = [mock.patch.object(C, "candidates", side_effect=found),
                        mock.patch.object(audio_corpus, "own_vectors", return_value={})]
        for m in self.patches:
            m.start()

    def tearDown(self):
        for m in self.patches:
            m.stop()
        C.set_batch()
        C.set_materials({})

    def take(self, role, n=4, seed=1, variation=1):
        C.set_materials({"strand": role})
        C.start_run()
        return C.material({"seed": seed, "variation": variation}, "strand", n)

    def test_ranked_role_takes_the_pitched_ones_close_to_the_words(self):
        got = self.take({"text": "a singing glass", "rank": {"pitched": 1, "match": 0.2}})
        self.assertEqual(sorted(u.key for u in got), [5, 6, 7, 8])   # the pitched ones first, never the far ones
        # rank is soft (the noisy one closest to the words may still come in); where is the hard bound
        got = self.take({"text": "a singing glass", "rank": {"pitched": 1, "match": 1}}, n=6)
        self.assertGreaterEqual(len({5, 6, 7, 8} & {u.key for u in got}), 3)
        self.assertFalse({9, 10, 11, 12, 13} & {u.key for u in got})   # far from the words: never

    def test_unranked_role_is_as_before(self):
        got = self.take({"text": "a singing glass"}, n=8)
        self.assertTrue(any(u.key in (1, 2, 3, 4) for u in got))

    def test_variation_moves_the_order_a_little(self):
        role = {"text": "a singing glass", "rank": {"pitched": 1, "pitch_std": -1, "match": 0.2}}
        firsts = {self.take(role, n=1, variation=v)[0].key for v in range(1, 30)}
        self.assertTrue(firsts <= {5, 6, 7, 8})
        self.assertGreater(len(firsts), 1)

    def test_batch_options_far_apart_among_the_ranked(self):
        role = {"text": "a singing glass", "rank": {"pitched": 1, "match": 0.5}}
        keys = []
        for option in (1, 2, 3):
            C.set_batch(option=option, options=3, variety=1.0, base=1)
            keys.append(self.take(role, n=1, variation=option)[0].key)
        self.assertTrue(set(keys) <= {5, 6, 7, 8}, keys)

    def test_selection_shows_the_measures_and_warns(self):
        got = self.take({"text": "a singing glass", "where": {"pitched": [0.0, None]}}, n=6)
        line = C.selection_line()
        self.assertIn("measures (pitched", line)
        self.assertIn("hardly pitched", line)   # the role asks pitch; some chosen have none
        self.assertEqual(len(got), 6)


class FreesoundProxies(unittest.TestCase):
    def cal(self):
        ours = np.linspace(0, 1, 100)
        return {"pitched": {"key": "pitch_confidence", "rho": 0.7, "pairs": np.stack([ours, 0.2 + 0.6 * ours], 1)},
                "lufs": {"key": "loudness", "rho": 0.97, "pairs": np.stack([-40 + 30 * ours, -40 + 30 * ours], 1)}}

    def test_bounds_keep_most_of_what_passes_ours(self):
        b = F.proxy_bounds({"level": "file", "where": {"pitched": [0.6, 1]}}, self.cal())
        self.assertEqual(len(b), 1)
        key, low, high = b[0]
        self.assertEqual(key, "pitch_confidence")
        self.assertIsNone(high)   # 1 is the edge of what is found: open
        self.assertGreaterEqual(low, 0.2 + 0.6 * 0.6)   # what ours at 0.6 is
        self.assertLess(low, 0.6)                        # ... and not much past it (95% of those kept)

    def test_no_proxy_no_bound(self):
        self.assertEqual(F.proxy_bounds({"where": {"pitch_std": [None, 20]}}, self.cal()), [])
        self.assertEqual(F.proxy_bounds({"where": {"duration_ms": [3000, 9000]}}, self.cal()), [])

    def test_rank_signs(self):
        cal = self.cal()
        cal["pitched"]["rho"] = -0.7
        self.assertEqual(F.proxy_rank({"level": "file", "rank": {"pitched": 1, "match": 0.5}}, cal),
                         {"pitch_confidence": -1.0, "match": 0.5})
        self.assertEqual(F.proxy_rank({"rank": {"match": 1}}, cal), {})

    def test_qualities_change_the_search_key(self):
        self.assertEqual(F.qualities_mark({"where": {"duration_ms": [1, 2]}}), "")
        self.assertNotEqual(F.qualities_mark({"rank": {"pitched": 1}}), "")


class MeasuresSheet(unittest.TestCase):
    def test_sheet_from_a_database(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "mine.db")
            db = sqlite3.connect(path)
            db.execute("CREATE TABLE units(id INTEGER, file INTEGER, level TEXT, pitched REAL, centroid_mean REAL)")
            db.executemany("INSERT INTO units VALUES(?, ?, 'section', ?, ?)",
                           [(i, i, i / 20.0, 100.0 * i) for i in range(21)])
            db.commit()
            db.close()
            rows = measures.sheet_rows([(path, "mine")])
            self.assertEqual(len(rows), 2)
            self.assertIn("flatness_mean", rows[0])
            self.assertIn("mine: pitched 0.10 / 0.50 / 0.90", rows[1])


if __name__ == "__main__":
    unittest.main()
