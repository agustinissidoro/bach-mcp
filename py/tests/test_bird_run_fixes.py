"""General fixes found on the berg_concerto run (2026-12-12: birds singing a twelve-tone row): the negative prompt
read term by term (no negated or generic words, never the words searched), compound tags by their first word,
the tagger's labels for an animal's voice, slices heard themselves before those heard only beside, pitch heard
above 2 kHz, and score notes the tape tuning cut short refused as not heard."""

import os
import sys
import unittest
from unittest import mock

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_compose as C  # noqa: E402
import audio_corpus as AC  # noqa: E402
from bach_mcp.audio_processing import freesound as F  # noqa: E402
from bach_mcp.audio_processing import settings as S  # noqa: E402

NEGATIVE = "instruments, noise, non-pitched, toy sounds, whistles"


class Negative(unittest.TestCase):
    def test_negated_and_generic_words_drop_nothing(self):
        words = F.negative_words([NEGATIVE])
        for w in ("non", "pitched", "sounds", "sound"):
            self.assertNotIn(w, words)
        for w in ("instruments", "noise", "toy", "whistles"):
            self.assertIn(w, words)

    def test_the_words_searched_are_never_negative(self):
        words = F.negative_words(["music, person singing, human voice"], keep="a nightingale singing, nightingale song")
        self.assertNotIn("song", words)       # music's synonym
        self.assertNotIn("singing", words)    # the role's own verb
        self.assertIn("music", words)
        self.assertIn("person", words)
        self.assertIn("song", F.negative_words(["music"]))   # without the search: as before

    def test_a_compound_tag_is_its_first_word(self):
        bird = {"name": "Morning chorus", "tags": '["bird-song", "nature"]'}
        music = {"name": "Theme", "tags": '["Music-Based-on-Final-Fantasy"]'}
        self.assertFalse(F._named(bird, ["song"]))
        self.assertTrue(F._named(bird, ["bird"]))
        self.assertTrue(F._named(music, ["music"]))

    def test_negated_terms_name_no_call_and_no_conflict(self):
        calls = S.negative_calls(S.negative_terms(NEGATIVE))
        for c in ("pitch", "tune", "varispeed", "glide", "sound"):
            self.assertNotIn(c, calls)
        self.assertIn("toy", calls)
        self.assertEqual(S.negative_in_prompt(S.negative_terms(NEGATIVE), "birds tuned with a pitch-shift, bird sounds"), [])
        self.assertTrue(S.negative_in_prompt(["noise"], "a wall of noise"))

    def test_negated_terms_stay_out_of_the_clap_penalty(self):
        self.assertEqual(AC._terms("music, non-pitched; no reverb, a dog"), ["music", "a dog"])


class Labels(unittest.TestCase):
    NAMES = ["Bird", AC.BIRD_SONG, "Chirp, tweet", "Singing", "Music", "Speech", "Humming", "Field recording", "Wood",
             "Ding", "Truck", "Frog", "Cat", "Choir", "Dog", "Bark"]

    def labels(self, text):
        corpus = mock.Mock()
        corpus.labels.return_value = {n.lower(): n for n in self.NAMES}
        return AC.Corpus.text_labels(corpus, text)

    def test_an_animal_singing_is_the_animal(self):
        for text in ("a songbird singing a clear melodic phrase", "a common blackbird singing, field recording",
                     "a nightingale singing in a hedge", "a cuckoo bird calling in the woods, field recording"):
            got = self.labels(text)
            self.assertEqual(got[:1], ["Bird"], text)
            self.assertIn(AC.BIRD_SONG, got, text)
            for wrong in ("Singing", "Music", "Wood", "Field recording", "Ding"):
                self.assertNotIn(wrong, got, text)

    def test_people_and_things_as_before(self):
        self.assertEqual(sorted(self.labels("a person singing or humming")), ["Humming", "Singing"])
        self.assertEqual(sorted(self.labels("a choir singing")), ["Choir", "Singing"])
        self.assertEqual(self.labels("a dog barking"), ["Dog", "Bark"])
        self.assertEqual(self.labels("a bullfrog croaking"), ["Frog"])
        self.assertNotIn("Truck", self.labels("a metal object struck"))      # only animals end a word
        self.assertEqual(self.labels("field recording of a forest"), ["Field recording"])   # alone, it stays


class HeardItself(unittest.TestCase):
    LABELS = ["Bird", "Wind"]

    class Unit:
        def __init__(self, key, alone, around):
            self.key, self.level, self.path = key, "attack", f"/x/{key}.wav"
            self.start_ms, self.end_ms = 2000.0, 2500.0
            self.scores = (np.asarray(alone, dtype=np.float32), np.asarray(around, dtype=np.float32))

        def samples(self, *a):
            return np.zeros((100, 1), dtype=np.float32)

    def setUp(self):
        for d in (C._heard_cache, C._distinct_said, C._each_said, C._heard_said, C._heard_beside):
            d.clear()
        tagger = mock.Mock(label_names=self.LABELS)
        corpus = mock.Mock()
        corpus.text_labels.return_value = ["Bird"]
        self.corpus = corpus
        self.patches = [mock.patch.object(C, "_tagger", return_value=tagger),
                        mock.patch.object(C, "_heard_trust", return_value=1.0),
                        mock.patch.object(C, "_heard_scores", side_effect=lambda u, m: u.scores)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_slices_with_the_bird_in_them_come_first(self):
        beside = [self.Unit(i, [0.02, 0.3], [0.6, 0.2]) for i in range(5)]     # wind, a bird a second away
        itself = [self.Unit(10 + i, [0.5, 0.1], [0.7, 0.1]) for i in range(5)]
        none = [self.Unit(20, [0.0, 0.9], [0.0, 0.9])]
        kept = C._heard("bird", {}, "a bird", beside + itself + none, [self.corpus])
        self.assertEqual([u.key for u in kept], [10, 11, 12, 13, 14, 0, 1, 2, 3, 4])
        self.assertIn("only with the second around them", C.heard_said("bird"))


class ScoreNotes(unittest.TestCase):
    def test_notes_the_tape_cut_short_are_level_notes(self):
        events = [{"at_ms": 500.0 * i, "pitch": 6700.0, "length_ms": 2200.0} for i in range(12)]
        played = [dict(e, duration_ms=71.0, cents=3697.0) for e in events[:10]]          # 512 ms moved +3 octaves
        played += [dict(e, duration_ms=2200.0, cents=-200.0) for e in events[10:]]       # long enough, kept
        notes = C.score_notes(events, played, "singers")
        self.assertEqual(len(notes), 1)
        self.assertTrue(notes[0].startswith(C.SCORE_LEVEL_NOTE))
        self.assertIn("10 of 12 notes", notes[0])
        self.assertIn("+3697", notes[0])

    def test_a_short_sound_meant_short_is_not_refused(self):
        events = [{"at_ms": 0.0, "pitch": 6000.0, "length_ms": 2000.0}]
        played = [dict(events[0], duration_ms=300.0, cents=100.0)]   # a pluck at its own speed: the composer's choice
        self.assertEqual(C.score_notes(events, played), [])
        blip = [dict(events[0], duration_ms=60.0, cents=100.0)]     # 60 ms of 2 s: heard as no note
        self.assertEqual(len(C.score_notes(events, blip)), 1)

    def test_notes_a_voices_cap_left_out(self):
        events = [{"at_ms": 10.0 * i, "pitch": 6000.0, "length_ms": 500.0} for i in range(6)]
        played = [dict(e, duration_ms=500.0, cents=0.0) for e in events[:4]]
        notes = C.score_notes(events, played, "", voices=4)
        self.assertEqual(len(notes), 1)
        self.assertIn("2 of 6 notes of the score not played", notes[0])


class PitchRange(unittest.TestCase):
    class Unit:
        def __init__(self, key, curve, pitch, pitched):
            self.key, self.rank_score = key, None
            self.values = {"pitch_curve": np.asarray(curve, dtype=np.float32), "pitch": pitch, "pitched": pitched,
                           "pitch_std": 0.0, "pitch_p10": pitch, "pitch_p90": pitch}

        def get(self, key, default=None):
            v = self.values.get(key)
            return default if v is None else v

    def hum_and_bird(self):   # half its pitched points a 50 Hz hum, half a bird at ~3 kHz
        return self.Unit(1, [3100] * 10 + [10200] * 6 + [0] * 4, 3100.0, 0.8)

    def test_the_pitch_is_read_inside_the_range(self):
        u = self.hum_and_bird()
        C.repitch([u], (8400.0, 12000.0))
        self.assertAlmostEqual(u.get("pitch"), 10200.0, delta=5)
        self.assertAlmostEqual(u.get("pitched"), 0.8 * 6 / 16, places=3)
        self.assertEqual(u.values["pitch_stored"], 3100.0)
        C.repitch([u], (2000.0, 4000.0))                 # a second range reads from the stored, not the first
        self.assertAlmostEqual(u.get("pitch"), 3100.0, delta=5)
        C.repitch([u], (5000.0, 6000.0))                 # nothing there: no pitch
        self.assertIsNone(u.values["pitch"])
        self.assertEqual(u.values["pitched"], 0.0)

    def test_where_acts_on_the_pitch_read_again(self):
        bird, hum = self.hum_and_bird(), self.Unit(2, [3100] * 16 + [0] * 4, 3100.0, 0.8)
        kept = C._pitch_ranged({}, [hum, bird], {"pitch": [8400, None]}, (8400.0, 12000.0))
        self.assertEqual([u.key for u in kept], [1])

    def test_pinned_units_are_read_so_too(self):
        u = self.hum_and_bird()
        C._measured_as_found("r", {"pitch_range": [8400, None]}, [u])
        self.assertAlmostEqual(u.get("pitch"), 10200.0, delta=5)
        self.assertIsNone(C.pitch_range_of({"pitch_range": [None, None]}))

    def test_the_spec_checks_it(self):
        from bach_mcp.audio_processing import recipe_spec
        self.assertIn("pitch_range", recipe_spec.ROLE_KEYS)
        role = {"text": "a bird", "level": "attack"}
        recipe_spec.materials_of({"materials": {"b": dict(role, pitch_range=[8400, None])}})
        for wrong in ([9000, 8000], [None, None], [8400], "high", [True, 9000]):
            with self.assertRaises(recipe_spec.SpecError, msg=str(wrong)):
                recipe_spec.materials_of({"materials": {"b": dict(role, pitch_range=wrong)}})


class HighPitch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from bach_mcp.audio_processing import listen
        from bach_mcp.config import load_config
        folder = load_config().audio.model_path("penn")
        if not listen.available(folder):
            raise unittest.SkipTest("PENN is not downloaded")
        cls.pitch = listen.Pitch(folder)

    def test_tones_from_110_hz_to_4_khz(self):
        sr = 48000
        t = np.arange(sr) / sr
        for hz in (110.0, 440.0, 1500.0, 2500.0, 3000.0, 4000.0):   # 55 Hz: PENN's own 30 cents
            y = sum(0.3 / k * np.sin(2 * np.pi * hz * k * t) for k in (1, 2, 3)).astype(np.float32)
            got = self.pitch.describe(y, sr)
            want = 6900.0 + 1200.0 * np.log2(hz / 440.0)
            self.assertIsNotNone(got["pitch"], hz)
            self.assertLess(abs(got["pitch"] - want), 15.0, f"{hz} Hz: {got['pitch']:.0f} for {want:.0f}")


if __name__ == "__main__":
    unittest.main()
