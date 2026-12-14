"""Material chosen for what it becomes (audio_compose: becomes, prepare, the Selection block).
Run: python -m unittest discover -s py/tests"""

import os
import sys
import types
import unittest
from unittest import mock

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import numpy as np  # noqa: E402

import audio_compose as C  # noqa: E402
import audio_core as ac  # noqa: E402
import audio_corpus  # noqa: E402

FOUND = {1: 0.97, 2: 0.95, 3: 0.93, 4: 0.91, 5: 0.89, 6: 0.87, 7: 0.85, 8: 0.83}   # closeness as found (all
                                                                                   # that material: over OWN_FLOOR)
AFTER = {1: 0.4, 2: 0.35, 3: 0.3, 4: 0.25, 5: 0.9, 6: 0.85, 7: 0.8, 8: 0.75}    # ... after the treatment


class FakeUnit(audio_corpus.Unit):
    def __init__(self, i, similarity=None):   # noqa: D107 — no database: the Unit's own sound() and become()
        self.corpus = types.SimpleNamespace(path="/fake.db", name="fake")
        self.id, self.file, self.level, self.parent = i, i, "attack", None
        self.path, self.name = f"/s/{i}.wav", str(i)
        self.start_ms, self.end_ms, self.duration_ms = 0.0, 600.0, 600.0
        self.values = {}
        self.similarity, self.distance, self.style, self.role = similarity, None, None, None
        self.prepare, self.preparation, self.becomes, self.potential = None, None, None, None

    @property
    def key(self):
        return self.id

    def source(self):
        return {"unit": self.id, "path": self.path}

    def samples(self, sr=48000, before_ms=0.0, after_ms=0.0):
        n = int(sr * 0.6)
        y = np.zeros((n, 1), np.float32)
        t = np.arange(int(sr * 0.4)) / sr
        y[int(sr * 0.1):int(sr * 0.1) + len(t), 0] = 0.3 * np.sin(2 * np.pi * (200 + 10 * self.id) * t)
        return y


def found(name, corpus=None, fields=None, limit=None, text=None):
    keys = [1, 2, 3, 4, 5, 6, 7, 8] if text is None else [8, 7, 6, 5]
    return [FakeUnit(k, FOUND[k]) for k in keys]


def unit_of(sound):
    return next((s.get("unit") for s in sound.sources if s.get("unit") is not None), None)


def fake_closeness(sound, target, e=None):
    ops = [h["op"] for h in sound.history]
    k = unit_of(sound)
    if "split" in ops or k is None:
        return 0.0
    return AFTER[k] if ("gain" in ops or "toward" in ops) else FOUND[k]


class BecomesTests(unittest.TestCase):
    def setUp(self):
        C._auditions.clear()
        C.set_batch()
        C.set_layers({})
        C.set_materials({"glass": {"text": "cutlery in a drawer", "becomes": "a shimmering bell"}})
        ac.start_chances({"seed": 1, "variation": 1})
        self.patches = [mock.patch.object(C, "candidates", side_effect=found),
                        mock.patch.object(C, "_measurer", return_value=object()),
                        mock.patch.object(C, "_closeness", side_effect=fake_closeness)]
        for m in self.patches:
            m.start()

    def tearDown(self):
        for m in self.patches:
            m.stop()
        C._auditions.clear()
        C.set_materials({})

    def test_chosen_for_what_it_becomes_not_as_found(self):
        u = C.material({"seed": 1, "variation": 1}, "glass", becomes=lambda s: s.gain(0))
        self.assertIn(u.key, {5, 6, 7, 8})            # the code decides: the better half of what it makes
        self.assertEqual(u.potential["after"], AFTER[u.key])
        self.assertEqual(u.potential["found"], FOUND[u.key])
        line = C.selection_line()
        self.assertIn("glass", line)
        self.assertIn(f"chosen {u.key} ", line)
        self.assertIn("the closest as found was 1", line)

    def test_every_variation_among_the_best_after(self):
        picked = set()
        for v in range(1, 9):
            C.start_run()
            picked.add(C.material({"seed": 1, "variation": v}, "glass", becomes=lambda s: s.gain(0)).key)
        self.assertTrue(picked <= {5, 6, 7, 8})
        self.assertGreater(len(picked), 1)

    def test_a_batch_spreads_over_what_they_become(self):
        got = []
        with mock.patch.object(audio_corpus, "own_vectors", return_value={}):
            for o in range(1, 5):
                C.set_batch(option=o, options=4, variety=1.0, base=1)
                C.start_run()
                got.append(C.material({"seed": 1, "variation": o}, "glass", becomes=lambda s: s.gain(0)).key)
        C.set_batch()
        self.assertEqual(len(set(got)), 4)             # each option its own
        self.assertTrue(set(got) <= {5, 6, 7, 8})      # all of them among the best after

    def test_far_from_its_own_words_is_left_out(self):
        # a door slam is not a struck bar, however close the treatment brings it
        far = {**FOUND, 5: 0.3, 6: 0.25, 7: 0.2, 8: 0.15}
        with mock.patch.dict(FOUND, far):
            picked = set()
            for v in range(1, 9):
                C.start_run()
                picked.add(C.material({"seed": 1, "variation": v}, "glass", becomes=lambda s: s.gain(0)).key)
        self.assertTrue(picked <= {1, 2, 3, 4})
        self.assertIn("left out as not this material", C.selection_line())

    def test_words_alone_choose_as_found_and_become_toward_them(self):
        """Words only: nothing measures what a sound can become, so the role is chosen as found, by its own
        text alone (not searched by the words, not a looser pool); unit.become goes toward them."""
        C.set_materials({"glass": {"text": "cutlery in a drawer", "becomes": "a shimmering bell"}})
        calls = []

        def toward(s, words, hold=C.HOLD, **kw):
            calls.append((words, hold))
            return C.Sound(s.samples, s.sr, s.sources, s.history + [{"op": "toward", "args": {"way": "spectrum"}}])
        picked, plain = set(), set()
        with mock.patch.object(C, "toward", side_effect=toward):
            for v in range(1, 17):
                C.start_run()
                u = C.material({"seed": 1, "variation": v}, "glass")
                picked.add(u.key)
                self.assertIsNone(u.potential)
            self.assertEqual(calls, [])
            texts = [c.kwargs.get("text") for c in C.candidates.call_args_list]
            self.assertNotIn("a shimmering bell", texts)   # found by what it is
            u.become(48000)
        self.assertEqual(calls, [("a shimmering bell", C.HOLD)])
        C.set_materials({"glass": {"text": "cutlery in a drawer"}})
        for v in range(1, 17):
            C.start_run()
            plain.add(C.material({"seed": 1, "variation": v}, "glass").key)
        self.assertEqual(picked, plain)                    # as without becomes
        line = C.selection_line()
        C.set_materials({"glass": {"text": "cutlery in a drawer", "becomes": "a shimmering bell"}})
        C.start_run()
        C.material({"seed": 1, "variation": 1}, "glass")
        self.assertIn('becomes "a shimmering bell" in words: nothing tried', C.selection_line())
        self.assertIn("no becomes", line)

    def test_a_layers_text_is_not_what_its_role_becomes(self):
        C.set_layers({"shine": {"text": "a high glassy ring"}})
        C.set_materials({"glass": {"text": "cutlery in a drawer", "layer": "shine"}})
        self.assertEqual(C._becoming(C._role("glass"), None), (None, None))   # chosen as found
        self.assertEqual(C._becoming({"text": "x"}, None), (None, None))   # nothing to become: as found

    def test_the_trial_is_remembered(self):
        fn = mock.Mock(side_effect=lambda s: s.gain(0))
        C.material({"seed": 1, "variation": 1}, "glass", becomes=fn)
        n = fn.call_count
        C.start_run()
        C.material({"seed": 1, "variation": 1}, "glass", becomes=fn)
        self.assertEqual(fn.call_count, n)

    def test_trying_leaves_the_runs_chances_alone(self):
        ac.start_chances({"seed": 1, "variation": 1})
        expected = np.random.default_rng(ac.run_key()).random()
        ac.start_chances({"seed": 1, "variation": 1})
        C.material({"seed": 1, "variation": 1}, "glass",
                   becomes=lambda s: s.gain(float(ac.chances().random())))
        self.assertEqual(ac.chances().random(), expected)

    def test_a_treatment_that_fails_on_every_candidate_is_said(self):
        def broken(s):
            raise ValueError("my treatment")
        with self.assertRaises(ValueError):
            C.material({"seed": 1, "variation": 1}, "glass", becomes=broken)

    def test_without_becomes_nothing_is_tried(self):
        u = C.material({"seed": 1, "variation": 1}, "glass")
        self.assertIsNone(u.potential)
        self.assertIn("chosen as found", C.selection_line())


class PrepareTests(unittest.TestCase):
    def test_silence_trimmed_and_rumble_cut(self):
        u = FakeUnit(3)
        steps = C.preparation(u.sound(48000, raw=True))
        self.assertEqual([s["op"] for s in steps], ["slice", "band", "level"])
        self.assertAlmostEqual(steps[0]["start_ms"], 95.0, delta=1.0)
        self.assertAlmostEqual(steps[0]["end_ms"], 505.0, delta=1.0)

    def test_a_given_unit_comes_prepared_raw_as_found(self):
        C.set_batch()
        C.set_materials({"glass": {"text": "x"}})
        ac.start_chances({"seed": 1, "variation": 1})
        with mock.patch.object(C, "candidates", side_effect=found):
            u = C.material({"seed": 1, "variation": 1}, "glass")
            plain = C.material({"seed": 1, "variation": 1}, "glass", prepare=False)
        s = u.sound(48000)
        self.assertAlmostEqual(s.ms, 410.0, delta=2.0)
        self.assertIn("band", [h["op"] for h in s.history])
        self.assertAlmostEqual(u.sound(48000, raw=True).ms, 600.0, delta=1.0)
        self.assertAlmostEqual(plain.sound(48000).ms, 600.0, delta=1.0)
        C.set_materials({})

    def test_a_part_taken_only_when_clearly_closer(self):
        def closeness(sound, target, e=None):
            parts = [h.get("args", {}).get("part") for h in sound.history if h["op"] == "split"]
            return {0: 0.8, 1: 0.3}.get(parts[0] if parts else None, 0.5)
        with mock.patch.object(C, "_closeness", side_effect=closeness):
            steps = C.preparation(FakeUnit(2).sound(48000, raw=True), None, "a ringing tone")
        self.assertIn("harmonic", [s["op"] for s in steps])
        with mock.patch.object(C, "_closeness", side_effect=lambda s, t, e=None: 0.5):
            steps = C.preparation(FakeUnit(2).sound(48000, raw=True), None, "a ringing tone")
        self.assertNotIn("harmonic", [s["op"] for s in steps])

    def test_steps_from_the_role(self):
        self.assertIsNone(C._how({"prepare": False}))
        self.assertIsNone(C._how({}, prepare=False))
        how = C._how({"prepare": {"low_hz": 60, "dereverb": 0.5}})
        self.assertEqual((how["low_hz"], how["dereverb"], how["trim"]), (60, 0.5, True))


if __name__ == "__main__":
    unittest.main()


class CostTests(unittest.TestCase):
    """What keeps the becomes stage cheap: tried once per treatment (A), embeddings made once (B), two
    stages for words (C), parts only for the chosen (D), toward measured once per batch (E), candidates
    tried at once (F)."""

    def setUp(self):
        C._auditions.clear()
        C._preparations.clear()
        C._embeddings.clear()
        C.set_batch()
        C.set_layers({})
        C.set_materials({"glass": {"text": "cutlery in a drawer", "becomes": "a shimmering bell"}})
        ac.start_chances({"seed": 1, "variation": 1})

    def tearDown(self):
        C._auditions.clear()
        C.set_batch()
        C.set_materials({})
        C.AUDITION_WORKERS = None

    def test_a_slider_moved_is_not_tried_again(self):
        def make(p):
            return lambda s: s.gain(p["level"])
        self.assertEqual(C._treatment_key(make({"level": 0})), C._treatment_key(make({"level": -6})))
        calls = []
        with mock.patch.object(C, "candidates", side_effect=found), \
                mock.patch.object(C, "_measurer", return_value=object()), \
                mock.patch.object(C, "_closeness", side_effect=fake_closeness):
            for level in (0, -3, -6):
                C.start_run()
                p = {"seed": 1, "variation": 1, "level": level}
                C.material(p, "glass", becomes=lambda s: calls.append(1) or s.gain(p["level"]))
        self.assertEqual(len(calls), 8)   # the 8 candidates once, not once per value

    def test_an_embedding_is_made_once_per_sound(self):
        corpus = mock.Mock()
        corpus.path = "/db"
        corpus.sound_embedding.return_value = np.ones(4, np.float32)
        corpus.centred.side_effect = lambda e: e
        s = C.Sound(np.ones((800, 1), np.float32), 8000, [{"unit": 1}])
        C._embedding(corpus, s)
        C._embedding(corpus, C.Sound(s.samples.copy(), 8000, [{"unit": 1}]))
        self.assertEqual(corpus.sound_embedding.call_count, 1)
        C._embedding(corpus, s.gain(-6))
        self.assertEqual(corpus.sound_embedding.call_count, 2)

    def test_words_are_not_tried(self):
        """Words only: no candidate goes toward them, none is auditioned (no rows)."""
        C.set_materials({"glass": {"text": "cutlery in a drawer", "becomes": "a shimmering bell"}})
        ways_by_unit = {}

        def toward(s, words, hold=C.HOLD, ways=None, **kw):
            ways_by_unit.setdefault(unit_of(s), []).append(ways)
            return s
        with mock.patch.object(C, "candidates", side_effect=found), \
                mock.patch.object(C, "_measurer", return_value=object()), \
                mock.patch.object(C, "_closeness", side_effect=fake_closeness), \
                mock.patch.object(C, "toward", side_effect=toward):
            C.material({"seed": 1, "variation": 1}, "glass")
        self.assertEqual(ways_by_unit, {})
        self.assertFalse(C.selection()["glass"].get("rows"))

    def test_parts_only_for_the_chosen_and_once(self):
        splits = []

        def closeness(sound, target, e=None):
            ops = [h["op"] for h in sound.history]
            if "split" in ops:
                splits.append(1)
            return fake_closeness(sound, target)
        with mock.patch.object(C, "candidates", side_effect=found), \
                mock.patch.object(C, "_measurer", return_value=object()), \
                mock.patch.object(C, "_closeness", side_effect=closeness):
            u = C.material({"seed": 1, "variation": 1}, "glass", becomes=lambda s: s.gain(0))
            self.assertEqual(splits, [])               # no candidate's parts looked at
            u.sound(48000)
            n = len(splits)
            self.assertGreater(n, 0)                   # the chosen unit's, when its sound is taken
            C.start_run()
            C.material({"seed": 1, "variation": 1}, "glass", becomes=lambda s: s.gain(0)).sound(48000)
            self.assertEqual(len(splits), n)           # and remembered

    def test_toward_measured_once_per_batch(self):
        refs = {}

        def reference(t, s, key=None):
            k = tuple(ac.run_key() if key is None else key)
            return refs.setdefault(k, C.Sound(np.full((800, 1), 0.1 * (len(refs) + 1), np.float32), 8000,
                                              [{"unit": 100 + len(refs)}]))
        measured = []

        def closeness(sound, t, e=None):
            measured.append(1)
            return 0.9 if any(h["op"] == "match_spectrum" for h in sound.history) else 0.5
        s = C.Sound(np.random.default_rng(0).standard_normal((800, 1)).astype(np.float32) * 0.1, 8000, [{"unit": 1}])
        with mock.patch.object(C, "_negative", return_value=([], frozenset())), \
                mock.patch.object(C, "_measurer", return_value=None), \
                mock.patch.object(C, "_closeness", side_effect=closeness), \
                mock.patch.object(C, "_reference", side_effect=reference):
            C.set_batch(option=1, options=3, base=1)
            ac.start_chances({"seed": 2, "variation": 1})
            first = C.toward(s, "a bell", ways=["spectrum"], hold=0).history[-1]["args"]
            n = len(measured)
            C.set_batch(option=2, options=3, base=1)
            ac.start_chances({"seed": 2, "variation": 2})
            second = C.toward(s, "a bell", ways=["spectrum"], hold=0).history[-1]["args"]
        self.assertEqual(len(measured), n)                       # not measured again
        self.assertEqual(first["way"], second["way"])
        self.assertNotEqual(first["reference"], second["reference"])   # each option its own colour
        self.assertEqual(second["measured with"], first["reference"])
        self.assertNotIn("measured with", first)

    def test_workers_from_the_cores(self):
        C._cores.clear()
        C._cores["fast"] = 6
        self.assertEqual(C._workers(), 2)   # MOST_WORKERS: more at once is slower (CLAP and the FFT take two cores each)
        C._cores["fast"] = 4
        self.assertEqual(C._workers(), 2)
        C._cores["fast"] = 2
        self.assertEqual(C._workers(), 1)
        C._cores["fast"] = 16
        self.assertEqual(C._workers(), C.MOST_WORKERS)
        C.AUDITION_WORKERS = 3
        self.assertEqual(C._workers(), 3)
        C._cores.clear()

    def test_trials_alike_however_many_at_once(self):
        units = [FakeUnit(k) for k in range(1, 9)]
        ac.start_chances({"seed": 1, "variation": 1})
        main = ac.chances().bit_generator.state

        def job(u):
            return (ac.run_key(), float(ac.chances().random()))
        got = {}
        for workers in (1, 4):
            C.AUDITION_WORKERS = workers
            got[workers] = C._trials(units, job, float("inf"), [7, 1])
        self.assertEqual([r for _, r in got[1]], [r for _, r in got[4]])
        self.assertTrue(all(r[0] == [7, 1] for _, r in got[4]))
        self.assertEqual(len({r[1] for _, r in got[4]}), 8)     # each unit its own chances
        self.assertEqual(ac.chances().bit_generator.state, main)   # the run's own untouched


class BecomeModeTests(unittest.TestCase):
    """buffer_settings become_mode 1 | 0: the trial on (default) or off."""

    def tearDown(self):
        C.set_become(True)
        C._auditions.clear()
        C.set_materials({})

    def test_the_setting(self):
        from bach_mcp.audio_processing.settings import BufferSettings
        s = BufferSettings()
        self.assertTrue(s.become)
        self.assertTrue(s.scope()["become"])
        self.assertIsNone(s.set("become_mode", ["0"]))
        self.assertFalse(s.scope()["become"])
        self.assertFalse(BufferSettings.from_dict(s.as_dict()).become)
        self.assertIn("become_mode is 0", s.prompt_block())
        self.assertIsNotNone(s.set("become_mode", ["maybe"]))
        self.assertIsNone(s.set("become_mode", ["1"]))
        self.assertTrue(s.is_default())

    def test_off_chooses_as_found_and_still_becomes(self):
        C.set_batch()
        C.set_layers({})
        C.set_materials({"glass": {"text": "cutlery in a drawer", "becomes": "a shimmering bell"}})
        ac.start_chances({"seed": 1, "variation": 1})
        fn = mock.Mock(side_effect=lambda s: s.gain(-6))
        C.set_become(False)
        with mock.patch.object(C, "candidates", side_effect=found), \
                mock.patch.object(C, "_measurer", return_value=object()), \
                mock.patch.object(C, "_closeness", side_effect=fake_closeness):
            u = C.material({"seed": 1, "variation": 1}, "glass", becomes=fn)
        self.assertEqual(fn.call_count, 0)              # nothing tried
        self.assertIsNone(u.potential)
        self.assertIn(u.key, {1, 2, 3, 4, 5, 6})        # the one loose gate: all but the search's tail
        self.assertIn("become_mode 0", C.selection_line())
        u.become(48000)
        self.assertEqual(fn.call_count, 1)              # still its treatment

    def test_the_worker_sets_it_from_the_scope(self):
        from bach_mcp.audio_processing import worker
        with mock.patch("audio_corpus.set_scope"):
            worker.set_scope({"scope": {"become": False}})
            self.assertFalse(C._become["on"])
            worker.set_scope({"scope": {}})
            self.assertTrue(C._become["on"])
