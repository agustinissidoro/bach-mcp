"""General fixes found on the advance_mask runs (2026-12-10): each found slice heard by the tagger, Freesound's
whole-file descriptors only for whole files, its request line kept short, voice blends that keep the recordings,
silences painted in the masks are not cuts, the negative setting and the prompt disagreeing."""

import os
import sys
import unittest
import urllib.parse
from unittest import mock

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_compose as C  # noqa: E402
import audio_events  # noqa: E402
import audio_mask  # noqa: E402
from bach_mcp.audio_processing import freesound as F  # noqa: E402
from bach_mcp.audio_processing import worker  # noqa: E402
from bach_mcp.audio_processing.settings import BufferSettings, negative_in_prompt  # noqa: E402

LABELS = ["Speech", "Male speech, man speaking", "Music", "Drum", "Snare drum", "Glass"]


class Tagger:
    label_names = LABELS


class Unit:
    def __init__(self, key, alone, around, level="attack"):
        self.key, self.level, self.path = key, level, f"/x/{key}.wav"
        self.start_ms, self.end_ms = 2000.0, 2300.0
        self.scores = (np.asarray(alone, dtype=np.float32), np.asarray(around, dtype=np.float32))

    def samples(self, *a):
        return np.zeros((100, 1), dtype=np.float32)


class Corpus:
    def text_labels(self, text):
        return [l for l in LABELS if l.split(",")[0].lower() in text.lower()]

    def analysis(self):
        return {"tagger": "ced-base"}


def scores(**named):
    v = np.zeros(len(LABELS))
    for k, x in named.items():
        v[LABELS.index({"male": "Male speech, man speaking", "snare": "Snare drum"}.get(k, k.capitalize()))] = x
    return v


class Heard(unittest.TestCase):
    trust = None

    def setUp(self):
        self.trust = None
        C._heard_cache.clear()
        C._distinct_said.clear()
        C._each_said.clear()
        C._heard_said.clear()
        self.patches = [mock.patch.object(C, "_tagger", return_value=Tagger()),
                        mock.patch.object(C, "_heard_trust", side_effect=lambda *a: self.trust),
                        mock.patch.object(C, "_heard_scores", side_effect=lambda u, m: u.scores)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def pool(self, good, bad, other=0):
        units = [Unit(i, scores(speech=0.02), scores(speech=0.6)) for i in range(good)]
        units += [Unit(100 + i, scores(music=0.2), scores(music=0.3)) for i in range(bad)]            # absent
        units += [Unit(200 + i, scores(music=0.8), scores(speech=0.7)) for i in range(other)]         # alone: else
        return units

    def test_left_out_where_most_are_heard(self):
        found = self.pool(16, 3, 1)
        kept = C._heard("r", {}, "a man talking, speech", found, [Corpus()])
        self.assertEqual(len(kept), 16)
        self.assertIn("4 not, left out", C.heard_said("r"))

    def test_first_where_half_are_heard(self):
        found = self.pool(6, 3, 0)[3:] + self.pool(6, 3, 0)[:3]
        kept = C._heard("r", {}, "speech", found, [Corpus()])
        self.assertEqual(len(kept), len(found), "nothing left out")
        self.assertTrue(all(u.key >= 100 for u in kept[-3:]), "those not heard after the others")

    def test_nothing_where_the_tagger_does_not_know_the_kind(self):
        found = self.pool(3, 9)
        self.assertEqual(C._heard("r", {}, "speech", found, [Corpus()]), found)
        self.assertIn("too unsure to judge by", C.heard_said("r"))

    def test_words_naming_no_label_and_whole_files_untouched(self):
        found = self.pool(3, 9)
        self.assertEqual(C._heard("r", {}, "a wooden thing", found, [Corpus()]), found)
        self.assertIsNone(C.heard_said("r"))
        files = [Unit(i, scores(), scores(), level="file") for i in range(12)]
        self.assertEqual(C._heard("r", {}, "speech", files, [Corpus()]), files)

    def test_the_databases_own_examples_decide_not_the_pool(self):
        found = self.pool(3, 12)   # a search full of the wrong material
        self.trust = 0.94          # the tagger hears it in 94% of real examples' slices
        kept = C._heard("r", {}, "speech", found, [Corpus()])
        self.assertEqual(len(kept), 3)
        self.assertIn("94% of the slices of the files it labels so", C.heard_said("r"))
        self.trust = 0.1           # a kind it does not hear in slices: nothing done, however the pool is
        many = self.pool(16, 3)
        self.assertEqual(C._heard("r", {}, "speech", many, [Corpus()]), many)

    def test_the_broader_label_counts(self):
        self.assertEqual(C._with_heads(["Male speech, man speaking", "Snare drum"], LABELS),
                         ["Male speech, man speaking", "Snare drum", "Speech", "Drum"])


class FreesoundRequests(unittest.TestCase):
    def test_descriptors_stand_in_only_for_whole_files(self):
        cal = {"pitched": {"key": "pitch_confidence", "rho": 0.6,
                           "pairs": np.column_stack([np.linspace(0, 1, 60), np.linspace(0, 1, 60)])}}
        role = {"where": {"pitched": [0.4, None]}, "rank": {"pitched": 1}}
        self.assertTrue(F.proxy_bounds({**role, "level": "file"}, cal))
        self.assertTrue(F.proxy_rank({**role, "level": "file"}, cal))
        for level in ("attack", "event", ["file", "attack"], None):
            self.assertEqual(F.proxy_bounds({**role, "level": level}, cal), [], level)
            self.assertEqual(F.proxy_rank({**role, "level": level}, cal), {}, level)

    def test_the_filter_fits_beside_the_vector(self):
        avoid = [f"word{i}" for i in range(40)]
        vector = "[" + ",".join("0.123" for _ in range(512)) + "]"
        made = F._fitted_filter("duration:[0.2 TO 30]", ("cc0", "by"), "false", avoid, len(vector))
        self.assertLessEqual(len(vector) + len(urllib.parse.quote_plus(made)) + F.URL_OTHER, F.URL_ROOM)
        self.assertIn("duration:[0.2 TO 30]", made)
        self.assertGreater(made.count("-tag:word"), 0, "as many as fit")
        self.assertLess(made.count("-tag:word"), 80, "each word and its plural: not all of them")
        short = F._fitted_filter("", ("cc0",), "false", avoid[:3], 0)
        self.assertEqual(short.count("-tag:word"), 6, "all fit without a vector (each and its plural)")


class VoiceMix(unittest.TestCase):
    def test_mix_keeps_both_recordings(self):
        sr = 48000
        a = np.ones((4800, 2), dtype=np.float32) * 0.5
        b = np.ones((2400, 2), dtype=np.float32) * -0.5
        v = C.voice([C.Sound(a, sr), C.Sound(b, sr)], vary=0.0, morph="mix").prepare(sr) \
            if hasattr(audio_events.Voice, "prepare") else None
        voice = audio_events.Voice([C.Sound(a, sr), C.Sound(b, sr)], vary=0.0, morph="mix")
        with self.assertRaises(ValueError):
            audio_events.Voice([C.Sound(a, sr)], morph="melt")
        self.assertEqual(voice.morph, "mix")
        self.assertEqual(audio_events.Voice([C.Sound(a, sr)]).morph, "model", "the default is unchanged")
        del v


class PaintedSilence(unittest.TestCase):
    def tearDown(self):
        audio_mask.set_masks(None)

    def falls(self):
        sr = 8000
        y = np.random.default_rng(0).normal(0, 0.3, (sr * 10, 1)).astype(np.float32)
        y[sr * 4:sr * 5] = 0.0   # a hole at 4-5 s
        return worker.level_falls(y, sr)

    def lane(self, off):
        pts = [[0, 1.0], [off[0] - 10, 1.0], [off[0], 0.0], [off[1], 0.0], [off[1] + 10, 1.0], [10000, 1.0]]
        return {"kind": "lane", "span_ms": 10000, "points": pts}

    def test_a_hole_is_a_cut_unless_the_masks_are_out(self):
        self.assertTrue(self.falls(), "no masks: the hole is a cut")
        audio_mask.set_masks({"a": self.lane((3950, 5000))})
        self.assertEqual(self.falls(), [], "every mask out there: the user's silence")
        audio_mask.set_masks({"a": self.lane((3950, 5000)), "b": self.lane((7000, 8000))})
        self.assertTrue(self.falls(), "one mask still on there: a cut")
        field = {"y_axis": {"name": "vowel", "unit": "", "low": 0, "high": 1}, "step_ms": 500,
                 "values": [[1.0, 0.5] for _ in range(20)]}
        audio_mask.set_masks({"a": self.lane((3950, 5000)), "vowel": field})
        self.assertEqual(self.falls(), [], "a field there all the time (which vowel) does not keep it on")


class NegativeAndPrompt(unittest.TestCase):
    def test_a_term_the_prompt_asks_for(self):
        terms = ["noise", "pitch-shift", "instruments"]
        got = negative_in_prompt(terms, "Pitch them to match registers, and no instruments please.")
        self.assertEqual(got, [("pitch-shift", "pitch")])
        self.assertEqual(negative_in_prompt(terms, "without noise, a quiet piece"), [])

    def test_said_in_the_settings_block(self):
        s = BufferSettings()
        s.negative = "pitch-shift"
        block = s.prompt_block("pitch them to match registers")
        self.assertIn("The prompt itself speaks of \"pitch\" (pitch-shift)", block)
        self.assertNotIn("speaks of", s.prompt_block("a quiet texture"))


if __name__ == "__main__":
    unittest.main()


class Distinct(unittest.TestCase):
    def test_copies_count_once(self):
        class Db:
            path = "db"
            def file_hashes(self, ids):
                return {1: "h", 2: "h", 3: "k"}
        db = Db()
        units = []
        for k, f in enumerate([1, 2, 3, 2]):
            u = mock.Mock(corpus=db, file=f, start_ms=0.0 if k < 3 else 500.0, end_ms=300.0 if k < 3 else 800.0)
            units.append(u)
        kept = C._distinct("r", units)
        self.assertEqual(kept, [units[0], units[2], units[3]], "file 2 is file 1 copied; another place of it counts")
        self.assertIn("1 of 4 found were copies", C.heard_said("r"))


class Each(unittest.TestCase):
    def test_every_class_first_then_the_rest(self):
        units = [mock.Mock(values={"class": c}) for c in "aaaaaaeia"]
        got = C._each("r", units, {"by": "formants", "of": ["a", "e", "i", "o"]}, 2, 6)
        self.assertEqual([u.values["class"] for u in got[:4]], ["a", "a", "e", "i"])
        self.assertIn("too few in the databases: e 1, i 1, o 0", C.heard_said("r"))


class WordsFirst(unittest.TestCase):
    def test_measures_rank_within_the_closest(self):
        import audio_corpus as A
        class Db:
            path = "db"
        db = Db()
        far = mock.Mock(corpus=db, similarity=0.1, values={"pitched": 1.0})
        near = [mock.Mock(corpus=db, similarity=0.5 + i / 10, values={"pitched": 0.2 + i / 10}) for i in range(3)]
        self.assertEqual(A._match_tiers(near + [far], {"pitched": 1}), [1, 0, 0, 1])
        self.assertEqual(A._match_tiers(near + [far], {"pitched": 1, "match": 0}), [0, 0, 0, 0])


class Repeats(unittest.TestCase):
    def test_the_manifest_says_how_often_sounds_come_back(self):
        sr = 48000
        sounds = [C.Sound(np.random.default_rng(i).normal(0, 0.1, (4800, 2)).astype(np.float32), sr) for i in range(3)]
        canvas = C.Canvas(sr, length_ms=3000)
        lay = canvas.layer("a")
        ev = lay.events(density=6, end_ms=2500)
        lay.play(ev, C.voice(sounds, vary=0.0))
        r = canvas.manifest()["repeats"]["a"]
        self.assertEqual(r["sounds"], 3)
        self.assertEqual(r["events"], len(ev))
        self.assertGreaterEqual(r["most"], len(ev) // 3)
