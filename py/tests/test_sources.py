"""Repetition held by code (2026-12-11): a role's "sources" {count, distinct, new, wider}; material() gives at least /
at most so many different sounds (different files by default), widens its search when the databases have too
few, a voice uses as many sounds as "repeat" says (growing or narrowing its pool) in runs as "consecutive" says, the
panel's repetition / consecutivity dials move every role at render time, the answer says asked vs placed. The model
decides the contract; words of the prompt are only pointed out to it (prompt_row), never a refusal.
Run: python -m unittest discover -s py/tests"""

import os
import sys
import types
import unittest
from unittest import mock

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_compose as C  # noqa: E402
import audio_core as ac  # noqa: E402
import audio_corpus  # noqa: E402
import audio_events as E  # noqa: E402
import audio_sources as S  # noqa: E402
from bach_mcp.audio_processing import freesound as F  # noqa: E402
from bach_mcp.audio_processing import recipe_spec  # noqa: E402

CORPUS = types.SimpleNamespace(path="/fake.db", name="fake", columns=(), _fill=lambda units, keys: None,
                               file_hashes=lambda files: {})
FILES = [60]   # how many files the fake database has (3 units each)
HALF = [False]   # the search gives half its limit (as when heard / unwanted / sanity leave some out)


class Unit(audio_corpus.Unit):
    def __init__(self, i, similarity, extra=False):   # noqa: D107 - no database
        self.corpus = CORPUS
        self.id, self.file, self.level, self.parent = i, i // 3, "attack", None
        self.path, self.name = f"/s/{'w' if extra else 'f'}{i // 3}.wav", str(i)
        self.start_ms, self.end_ms, self.duration_ms = 100.0 * (i % 3), 100.0 * (i % 3) + 90, 90.0
        self.values = {}
        self.similarity, self.distance, self.style, self.role = similarity, None, None, None
        self.prepare, self.preparation, self.becomes, self.potential = None, None, None, None
        self.rank_score = None

    @property
    def key(self):
        return self.id

    def get(self, key, default=None):
        return default


def fake_candidates(name, corpus=None, fields=None, limit=None, text=None, own_only=True, spec=None):
    """A database of FILES[0] files of 3 units each, best first; per_file and limit as the real search."""
    role = C._sourced(spec if spec is not None else C._roles[name])
    want = int(limit or C._role_limit(role))
    per_file = role.get("per_file", C.ROLE_PER_FILE) if "per_file" in role else C.ROLE_PER_FILE
    extra = text is not None and text != role.get("text")
    base = 10000 if extra else 0
    units = [Unit(base + i, 0.6 - 0.0005 * i, extra) for i in range(FILES[0] * 3)]
    out, count = [], {}
    for u in units:
        count[u.path] = count.get(u.path, 0) + 1
        if per_file and count[u.path] > per_file:
            continue
        out.append(u)
    return out[:want // 2] if HALF[0] else out[:want]


class Contract(unittest.TestCase):
    def test_check_and_plain(self):
        self.assertIsNone(S.check({"count": [50, None], "repeat": 0, "consecutive": 1}))
        self.assertIn("different files", S.check({"distinct": "unit"}))
        self.assertIsNone(S.check({"count": 4}))
        for bad in ({}, {"count": 0}, {"count": [5, 2]}, {"count": [None, None]}, {"repeat": 2}, {"consecutive": -1}, {"new": 1},
                    {"wider": "x"}, {"other": 1}):
            self.assertIsNotNone(S.check(bad), bad)
        c = S.contract({"sources": {"count": 4}})
        self.assertEqual((c["min"], c["max"], c["repeat"]), (4, 4, None))
        self.assertIsNone(S.contract({"text": "x"}))
        need = lambda spec, events: S.need(S.contract({"sources": spec}), events)
        self.assertEqual(need({"repeat": 0}, 60), 60)
        self.assertEqual(need({"repeat": 0.5}, 400), 20)
        self.assertEqual(need({"repeat": 1}, 60), 2)                       # alternating
        self.assertEqual(need({"repeat": 1, "consecutive": 1}, 60), 1)     # one sound looping
        self.assertEqual(need({"repeat": 1, "count": [10, None]}, 60), 10)
        self.assertEqual(need({"repeat": 0, "count": [None, 8]}, 60), 8)

    def test_dials_move_every_role(self):
        try:
            S.set_dials(0.5, 0.5)
            self.assertEqual(S.contract({"sources": {"repeat": 0.4}})["repeat"], 0.4)
            S.set_dials(0.0, 1.0)
            c = S.contract({"sources": {"repeat": 0.4, "consecutive": 0.2}})
            self.assertEqual((c["repeat"], c["consecutive"]), (0.0, 1.0))
            S.set_dials(0.75, 0.5)
            self.assertAlmostEqual(S.contract({"sources": {"repeat": 0.4}})["repeat"], 0.7)
            self.assertAlmostEqual(S.contract({"text": "x"})["repeat"], 0.75)   # no sources: from 0.5
            self.assertEqual(set(S.dial_params()), {"repetition", "consecutivity"})
        finally:
            S.set_dials()

    def test_spec_takes_sources(self):
        self.assertIn("sources", recipe_spec.materials_of({"materials": {"a": {"text": "x", "sources": {"repeat": 0}}}})["a"])
        with self.assertRaises(recipe_spec.SpecError):
            recipe_spec.materials_of({"materials": {"a": {"text": "x", "sources": {"count": -1}}}})


class Prompt(unittest.TestCase):
    def test_reads_counts_and_phrases(self):
        a = S.prompt_asks("a texture of at least 50 different files, always new material")
        self.assertEqual((a["min"], a["noun"], a["new"]), (50, "file", "always"))
        a = S.prompt_asks("use only 4 samples and repeat the materials")
        self.assertEqual((a["min"], a["max"], a["new"]), (4, 4, "repeat"))
        self.assertEqual(S.prompt_asks("al menos 150 muestras distintas")["min"], 150)
        self.assertEqual(S.prompt_asks("solo cuatro sonidos")["max"], 4)
        self.assertEqual(S.prompt_asks("more than 20 sounds")["min"], 21)
        self.assertEqual(S.prompt_asks("never repeat a sound")["new"], "always")
        self.assertEqual(S.prompt_asks("un sonido de campana bajo la lluvia"), {})   # "un": an article, not a count
        self.assertEqual(S.prompt_asks("a quiet drone for 30 seconds"), {})

    def test_prompt_row_is_a_hint(self):
        row = S.prompt_row("at least 50 different files")
        self.assertIn("may be about repetition", row)
        self.assertIn("Decide", row)
        self.assertIsNone(S.prompt_row("a soft bell"))
        self.assertFalse(hasattr(S, "refusal"))   # the model decides: no send refused by words


class Material(unittest.TestCase):
    def setUp(self):
        FILES[0] = 60
        HALF[0] = False
        C.set_batch()
        C.set_layers({})
        ac.start_chances({"seed": 1, "variation": 1})
        self.patches = [mock.patch.object(C, "candidates", side_effect=fake_candidates),
                        mock.patch.object(audio_corpus, "own_vectors", return_value={})]
        for m in self.patches:
            m.start()

    def tearDown(self):
        for m in self.patches:
            m.stop()
        C.set_batch()
        C.set_materials({})

    def take(self, role, n=4):
        C.set_materials({"r": role})
        C.start_run()
        return C.material({"seed": 1, "variation": 1}, "r", n)

    def test_no_sources_is_as_before(self):
        got = self.take({"text": "x"}, n=6)
        self.assertEqual(len(got), 6)
        self.assertEqual(C.sources_notes({"placed": []}), [])

    def test_at_least_gives_that_many_different_files(self):
        got = self.take({"text": "x", "sources": {"count": [50, None]}}, n=10)
        self.assertGreaterEqual(len(got), 50)
        self.assertEqual(len({u.path for u in got}), len(got))   # files differ (the default)

    def test_exact_count_held_and_sounds_come_back(self):
        got = self.take({"text": "x", "sources": {"count": 4}}, n=10)
        self.assertEqual(len(got), 10)
        self.assertEqual(len({u.key for u in got}), 4)
        again = C.material({"seed": 1, "variation": 1}, "r", 3)   # the role at its count: its own again
        self.assertTrue({u.key for u in again} <= {u.key for u in got})
        one = C.material({"seed": 1, "variation": 1}, "r")
        self.assertIn(one.key, {u.key for u in got})

    def test_widens_when_the_search_finds_too_few(self):
        HALF[0] = True
        got = self.take({"text": "x", "limit": 10, "sources": {"count": [40, None]}}, n=40)
        self.assertEqual(len({u.path for u in got}), 40)
        note = C.sources_notes({"placed": [{"sources": [u.source() for u in got]}]})[0]
        self.assertIn("widened: search widened to 120", note)
        self.assertNotIn("SHORT", note)

    def test_short_said_and_wider_words(self):
        FILES[0] = 20
        got = self.take({"text": "x", "sources": {"count": [30, None]}}, n=30)
        self.assertEqual(len({u.path for u in got}), 20)   # never one file twice to fill it
        placed = [{"sources": [u.source() for u in got]}]
        note = C.sources_notes({"placed": placed})[0]
        self.assertIn("SHORT by 10", note)
        self.assertIn("databases have only 20", note)
        got = self.take({"text": "x", "sources": {"count": [30, None], "wider": ["y"]}}, n=30)
        self.assertEqual(len({u.path for u in got}), 30)
        note = C.sources_notes({"placed": [{"sources": [u.source() for u in got]}]})[0]
        self.assertIn('by "y"', note)
        self.assertNotIn("SHORT", note)

    def voice_keys(self, spec, events=40, n=3, dials=None, enforced=None):
        if dials:
            S.set_dials(*dials)
        if enforced:
            S.set_enforced(*enforced)
        try:
            units = self.take({"text": "x", **({"sources": spec} if spec else {})}, n=n)
            voice = C.voice(units).bind(48000.0, ac.chances(None))
            ev = E.make_events(10000.0, 0.0, 4.0, 0.0, 1, (60.0, 150.0), [i * 200.0 for i in range(events)])
            return voice, [k[1] for k in voice.keys(ev, ac.chances(None))]
        finally:
            S.set_dials()
            S.set_enforced()

    @staticmethod
    def longest_run(seq):
        best = run = 1
        for a, b in zip(seq, seq[1:]):
            run = run + 1 if a == b else 1
            best = max(best, run)
        return best

    def test_repeat_0_grows_every_event_new(self):
        voice, keys = self.voice_keys({"repeat": 0})
        self.assertEqual(len(set(keys)), 40)
        self.assertEqual(len({voice.sounds[i].path for i in keys}), 40)

    def test_repeat_1_alternates_a_few(self):
        voice, keys = self.voice_keys({"repeat": 1}, n=8)
        self.assertEqual(len(set(keys)), 2)
        self.assertEqual(self.longest_run(keys), 1)   # consecutive 0: never twice in a row

    def test_repeat_1_consecutive_1_loops_one(self):
        voice, keys = self.voice_keys({"repeat": 1, "consecutive": 1}, n=8)
        self.assertEqual(len(set(keys)), 1)

    def test_consecutive_makes_runs(self):
        _, keys = self.voice_keys({"repeat": 0.5, "consecutive": 1}, events=36)
        self.assertEqual(len(set(keys)), 6)
        self.assertEqual(self.longest_run(keys), 6)   # each sound its whole share in one run
        _, keys = self.voice_keys({"repeat": 0.5, "consecutive": 0}, events=36)
        self.assertEqual(self.longest_run(keys), 1)
        _, keys = self.voice_keys({"repeat": 0.5, "consecutive": 0.6}, events=36)
        self.assertGreater(self.longest_run(keys), 1)

    def test_count_caps_the_pool(self):
        voice, _ = self.voice_keys({"repeat": 0, "count": [None, 12]})
        self.assertEqual(len(voice.sounds), 12)

    def test_dials_change_the_render_not_the_code(self):
        _, keys = self.voice_keys({"repeat": 0.5}, n=8, dials=(1.0, 1.0))
        self.assertEqual(len(set(keys)), 1)   # repetition 1, consecutivity 1: one sound looping
        _, keys = self.voice_keys({"repeat": 0.5}, n=8, dials=(0.0, 0.5))
        self.assertEqual(len(set(keys)), 40)


class Enforced(Material):
    def test_settings_hold_every_role(self):
        # the recipe says repeat 1 (alternating few) and the dials push it up: the user's 0 wins, every event new
        voice, keys = self.voice_keys({"repeat": 1}, dials=(1.0, 1.0), enforced=(0.0, None))
        self.assertEqual(len(set(keys)), 40)
        self.assertEqual(len({voice.sounds[i].path for i in keys}), 40)   # different files
        _, keys = self.voice_keys(None, n=8, enforced=(1.0, 1.0))   # a role with no "sources": held too
        self.assertEqual(len(set(keys)), 1)
        _, keys = self.voice_keys(None, n=8, enforced=(-1, -1))     # -1: the model's (none here): as before
        self.assertGreater(len(set(keys)), 1)

    def test_setting_parsed(self):
        from bach_mcp.audio_processing import settings as ST
        b = ST.BufferSettings()
        self.assertIsNone(b.set("material_repeat", ["0.2"]))
        self.assertIsNone(b.set("repeat_consecutive", ["-1"]))
        self.assertIsNotNone(b.set("material_repeat", ["2"]))
        self.assertEqual((b.scope()["repeat"], b.scope()["consecutive"]), (0.2, -1.0))
        again = ST.BufferSettings.from_dict(b.as_dict())
        self.assertEqual((again.repeat, again.consecutive), (0.2, -1.0))
        self.assertIn("enforced on every role", b.prompt_block("a bell"))
        self.assertFalse(ST.BufferSettings().repeat_row())


class FreesoundBudget(unittest.TestCase):
    def test_a_count_passes_the_budget(self):
        self.assertEqual(F.role_wants({"text": "x"}, 15), 15)
        self.assertEqual(F.role_wants({"text": "x", "sources": {"count": [100, None]}}, 15), 150)
        self.assertEqual(F.role_wants({"text": "x", "sources": {"count": [4, None]}}, 15), 15)


if __name__ == "__main__":
    unittest.main()
