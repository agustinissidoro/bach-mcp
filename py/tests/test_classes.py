"""Classes (2026-12-10): which of several named kinds a sound is, measured (audio_classes): by timbre (MFCC), by
formants (the vowels built in) or by any measures; a role's "classes" gives its candidates class, class_<name>
and class_clarity as measures (where, rank, the look, the Selection). Run: python -m unittest discover -s py/tests"""

import os
import sys
import types
import unittest
from unittest import mock

import numpy as np

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_classes as K  # noqa: E402
import audio_compose as C  # noqa: E402
import audio_corpus  # noqa: E402
from bach_mcp.audio_processing import recipe_spec  # noqa: E402
from bach_mcp.tools import buffer_process_tools as B  # noqa: E402

SR = 16000.0


def vowel(f1, f2, f0=130.0, seconds=0.6, sr=SR):
    """An impulse train at f0 through resonators at f1, f2 and 2600 Hz: a vowel's spectrum."""
    from scipy.signal import lfilter
    n = int(seconds * sr)
    x = np.zeros(n)
    x[::int(sr / f0)] = 1.0
    for f, bw in ((f1, 80.0), (f2, 100.0), (2600.0, 140.0)):
        r = np.exp(-np.pi * bw / sr)
        x = lfilter([1.0 - r], [1.0, -2.0 * r * np.cos(2 * np.pi * f / sr), r * r], x)
    return (x / np.max(np.abs(x)) * 0.5).astype(np.float32)


def sound(samples, sr=SR):
    return types.SimpleNamespace(samples=samples[:, None], sr=sr)


class Formants(unittest.TestCase):
    def test_each_built_in_vowel_found(self):
        for name, (man, woman) in K.VOWELS.items():
            for (f1, f2), f0 in ((man, 120.0), (woman, 220.0)):
                got = C.classify([sound(vowel(f1, f2, f0))], {"by": "formants"})[0]
                if f0 > 200:   # a higher voice: its F1 pulled toward a harmonic; like its vowel, said less surely
                    self.assertGreater(got[f"class_{name}"], 0.5, (name, f0, got))
                    continue
                self.assertEqual(got["class"], name, (name, f0, got))
                if f0 < 150:   # a higher voice's F1 is pulled to a harmonic (an i at 220 Hz reads ~440): the class holds
                    self.assertAlmostEqual(got["formant_f1"], f1, delta=0.25 * f1)
                    self.assertAlmostEqual(got["formant_f2"], f2, delta=0.25 * f2)

    def test_a_high_voice_is_said_less_surely(self):
        a = K.VOWELS["a"][0]
        low = C.classify([sound(vowel(*a, 120.0))], {"by": "formants"})[0]
        high = C.classify([sound(vowel(*a, 420.0))], {"by": "formants"})[0]
        self.assertLess(high["class_clarity"], low["class_clarity"])

    def test_between_two_is_unclear(self):
        (a1, a2), (o1, o2) = K.VOWELS["a"][0], K.VOWELS["o"][0]
        clear = C.classify([sound(vowel(a1, a2))], {"by": "formants"})[0]
        between = C.classify([sound(vowel((a1 * o1) ** 0.5, (a2 * o2) ** 0.5))], {"by": "formants"})[0]   # between a and o
        self.assertGreater(clear["class_clarity"], between["class_clarity"])
        self.assertGreater(clear["class_a"], 0.8)

    def test_noise_has_no_formants(self):
        noise = (np.random.default_rng(1).normal(0, 0.2, int(SR * 0.5))).astype(np.float32)
        got = C.classify([sound(noise)], {"by": "formants"})[0]
        self.assertIsNone(got["formant_f1"])
        self.assertIsNone(got["class"], "no vowel measured: no class (never a guess)")

    def test_some_vowels_only(self):
        got = C.classify([sound(vowel(500, 1800))], {"by": "formants", "of": ["a", "i"]})[0]
        self.assertIn(got["class"], ("a", "i"))
        self.assertNotIn("class_e", got)


class Spec(unittest.TestCase):
    def test_checks(self):
        ok = ({"by": "formants"}, {"by": "formants", "of": ["a", "u"]},
              {"by": "timbre", "of": {"snare": "a snare drum hit", "tom": [3, "freesound:4"]}},
              {"of": {"x": {"name": "kick"}, "y": {"text": "a tom", "units": [2]}}},
              {"by": ["centroid_mean"], "of": {"dark": [1], "bright": [2]}})
        for spec in ok:
            self.assertIsNone(K.check(spec), spec)
        bad = ({"by": "texture", "of": {"a": "x", "b": "y"}}, {"by": "timbre"}, {"of": {"only": "one"}},
               {"by": "formants", "of": ["a", "y"]}, {"of": {"a b": "x", "c": "y"}}, {"of": {"a": 3, "b": "y"}},
               {"by": "timbre", "of": {"a": "x", "b": "y"}, "with": 1}, "snare")
        for spec in bad:
            self.assertIsNotNone(K.check(spec), spec)

    def test_keys(self):
        self.assertEqual(K.keys({"by": "timbre", "of": {"snare": "x", "tom": "y"}}),
                         ["class", "class_clarity", "class_snare", "class_tom"])
        self.assertIn("formant_f2", K.keys({"by": "formants"}))
        self.assertIn("class_u", K.keys({"by": "formants"}))

    def test_role_key_checked(self):
        recipe_spec.materials_of({"materials": {"v": {"text": "a sung vowel", "classes": {"by": "formants"}}}})
        with self.assertRaisesRegex(recipe_spec.SpecError, "classes"):
            recipe_spec.materials_of({"materials": {"v": {"text": "x", "classes": {"by": "colour"}}}})

    def test_passes(self):
        u = {"class": "a", "class_clarity": 0.4, "class_a": 0.9}
        self.assertTrue(K.passes(u, {"class": "a", "class_clarity": [0.3, None]}))
        self.assertTrue(K.passes(u, {"class": ["a", "o"]}))
        self.assertFalse(K.passes(u, {"class": "o"}))
        self.assertFalse(K.passes(u, {"class_clarity": {"min": 0.5}}))
        self.assertFalse(K.passes({"class": None}, {"class_clarity": [0.1, None]}))


COLUMNS = ("mfcc_mean", "mfcc_std", "pitch")
CORPUS = types.SimpleNamespace(path="/fake.db", name="fake", columns=COLUMNS, _fill=lambda units, keys: None)


class Unit(audio_corpus.Unit):
    def __init__(self, i, colour, name=None, motion=None):   # noqa: D107 - no database
        self.corpus = CORPUS
        self.id, self.file, self.level, self.parent = i, i, "attack", None
        self.path, self.name = f"/s/{i}.wav", name or f"{i}.wav"
        self.start_ms, self.end_ms, self.duration_ms = 0.0, 500.0, 500.0
        m = np.zeros(20)
        m[1:13] = colour
        sd = np.ones(20)
        sd[1:13] = 1.0 if motion is None else motion
        self.values = {"mfcc_mean": m, "mfcc_std": sd}
        self.similarity, self.distance, self.style, self.role = 0.5, None, None, None
        self.prepare, self.preparation, self.becomes, self.potential, self.rank_score = None, None, None, None, None

    @property
    def key(self):
        return self.id


def colour(centre, i, spread=0.3):
    return np.asarray(centre, dtype=float) + np.random.default_rng(i).normal(0, spread, 12)


SNARE, TOM = np.linspace(2, -2, 12), np.linspace(-2, 2, 12)
UNITS = {i: Unit(i, colour(SNARE if i < 10 else TOM, i)) for i in range(1, 20)}


class Timbre(unittest.TestCase):
    def setUp(self):
        K._made.clear()
        K._cache.clear()
        self.patch = mock.patch.object(audio_corpus, "unit", side_effect=lambda k, fields=None: UNITS[int(k)])
        self.patch.start()

    def tearDown(self):
        self.patch.stop()

    def test_examples_by_key_decide(self):
        spec = {"by": "timbre", "of": {"snare": [1, 2, 3], "tom": [10, 11, 12]}}
        got = K.classify([UNITS[i] for i in (5, 6, 15, 16)], spec)
        self.assertEqual([g["class"] for g in got], ["snare", "snare", "tom", "tom"])
        self.assertEqual(UNITS[5]["class"], "snare", "a unit's own measure, read as any")
        self.assertEqual(UNITS[15].get("class"), "tom")
        self.assertGreater(got[0]["class_snare"], got[0]["class_tom"])
        self.assertGreater(got[0]["class_clarity"], 0.5)

    def test_words_examples_lose_their_odd_ones_out(self):
        found = [UNITS[i] for i in (1, 2, 3, 4, 5, 6, 7, 8, 9)] + [UNITS[15]] * 0   # snares only, by words
        odd = Unit(99, colour(TOM, 99))
        fake = types.SimpleNamespace(find=lambda **q: found + [odd], path="/fake.db")
        made = K.Classes({"by": "timbre", "of": {"snare": "a snare", "tom": [10, 11, 12]}}, sources=[fake])
        self.assertNotIn(99, [u.id for u in made.examples["snare"]], "the tom the words found is left out")
        self.assertEqual(len(made.examples["snare"]), K.SEEDS)
        self.assertIn("snare", made.about())

    def test_rank_and_where_by_class(self):
        spec = {"by": "timbre", "of": {"snare": [1, 2, 3], "tom": [10, 11, 12]}}
        units = [UNITS[i] for i in (4, 5, 14, 15, 16)]
        K.classify(units, spec)
        ranked = audio_corpus.rank_units(units, {"class_tom": 1, "match": 0})
        self.assertEqual({u.id for u in ranked[:3]}, {14, 15, 16})
        self.assertEqual(audio_corpus.rank_terms({"class_clarity": 1}, COLUMNS)[0][0], "class_clarity")

    def test_role_candidates_keep_the_class(self):
        pool = [UNITS[i] for i in (4, 5, 6, 14, 15, 16)]
        fake = types.SimpleNamespace(find=lambda **q: list(pool), path="/fake.db", name="fake", columns=COLUMNS)
        C.set_materials({"hit": {"text": "a drum hit", "classes": {"by": "timbre", "of": {"snare": [1, 2, 3],
                                                                                            "tom": [10, 11, 12]}},
                                 "where": {"class": "tom"}, "rank": {"class_clarity": 1}}})
        try:
            found = C.candidates("hit", corpus=fake)
        finally:
            C.set_materials({})
        self.assertEqual({u.id for u in found}, {14, 15, 16})


class Faces(unittest.TestCase):
    """A class is its examples, not their average; timbre has motion, colour has not."""

    def setUp(self):
        K._made.clear()
        K._cache.clear()

    def test_a_kind_with_two_faces(self):
        # snares: acoustic ones at A, electronic ones at B; toms between them: an average of the snares would
        # sit on the toms
        A, B, T = np.full(12, 3.0), np.full(12, -3.0), np.zeros(12)
        units = {i: Unit(i, colour(A if i < 5 else B if i < 10 else T, i, 0.2)) for i in range(1, 15)}
        with mock.patch.object(audio_corpus, "unit", side_effect=lambda k, fields=None: units[int(k)]):
            got = K.classify([Unit(50, colour(A, 50, 0.2)), Unit(51, colour(B, 51, 0.2)), Unit(52, colour(T, 52, 0.2))],
                             {"by": "colour", "of": {"snare": [1, 2, 3, 4, 5, 6, 7, 8, 9], "tom": [10, 11, 12, 13, 14]}})
        self.assertEqual([g["class"] for g in got], ["snare", "snare", "tom"])

    def test_motion_tells_what_colour_cannot(self):
        same = np.zeros(12)
        units = {i: Unit(i, colour(same, i, 0.05), motion=0.2 if i < 6 else 3.0) for i in range(1, 11)}
        spec = {"by": "timbre", "of": {"held": [1, 2, 3, 4, 5], "rolled": [6, 7, 8, 9, 10]}}
        with mock.patch.object(audio_corpus, "unit", side_effect=lambda k, fields=None: units[int(k)]):
            got = K.classify([Unit(60, colour(same, 60, 0.05), motion=0.25), Unit(61, colour(same, 61, 0.05), motion=2.8)],
                             spec)
        self.assertEqual([g["class"] for g in got], ["held", "rolled"])


class Build(unittest.TestCase):
    """The model builds its own classes: discovers kinds in what a role finds, checks how well its classes
    separate, keeps them for later recipes."""

    def setUp(self):
        K._made.clear()
        K._cache.clear()
        import tempfile
        self.playground = tempfile.mkdtemp()
        self.env = mock.patch.dict(os.environ, {"BACHMCP_PLAYGROUND": self.playground})
        self.env.start()
        self.old = audio_corpus._playground
        audio_corpus._playground = self.playground
        A, B, T = np.full(12, 3.0), np.full(12, -3.0), np.zeros(12)
        self.units = {i: Unit(i, colour(A if i < 8 else B if i < 15 else T, i, 0.3)) for i in range(1, 22)}
        self.patch = mock.patch.object(audio_corpus, "unit", side_effect=lambda k, fields=None: self.units[
            int(str(k).rpartition(":")[2])])
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.env.stop()
        audio_corpus._playground = self.old
        import shutil
        shutil.rmtree(self.playground, ignore_errors=True)

    def test_auto_finds_the_kinds_of_the_pool(self):
        pool = list(self.units.values())
        got = K.classify(pool, {"by": "colour", "of": {"auto": 3}})
        groups = {}
        for u, g in zip(pool, got):
            groups.setdefault(g["class"], set()).add(0 if u.id < 8 else 1 if u.id < 15 else 2)
        self.assertEqual(len(groups), 3)
        self.assertTrue(all(len(v) == 1 for v in groups.values()), groups)
        self.assertEqual(K.keys({"of": {"auto": 3}})[2:], ["class_kind1", "class_kind2", "class_kind3"])
        with self.assertRaises(K.ClassError):
            K.made({"by": "colour", "of": {"auto": 3}})   # no pool: no kinds to find
        self.assertIsNotNone(K.check({"of": {"auto": 1}}))
        self.assertIsNotNone(K.check({"of": {"auto": 3, "x": "y"}}))

    def test_check_says_a_weak_class(self):
        good = K.made({"by": "colour", "of": {"a": [1, 2, 3, 4], "b": [8, 9, 10, 11]}})
        self.assertEqual(good.check["a"]["own"], 4)
        self.assertNotIn("weak", good.check_words())
        mixed = K.made({"by": "colour", "of": {"a": [1, 2, 3, 4], "b": [5, 6, 8, 9]}})   # b: half a's kind
        self.assertIn("weak", mixed.check_words())

    def test_saved_and_used(self):
        K.made({"by": "colour", "of": {"a": [1, 2, 3], "b": [8, 9, 10]}, "save": "two kinds"})
        kept = K.saved("two kinds")
        self.assertEqual(kept["by"], "colour")
        self.assertEqual(kept["of"]["a"], ["fake:1", "fake:2", "fake:3"], "kept by database: another instance reads them")
        self.assertIn("two kinds", K.saved_rows()[0])
        K._made.clear()
        got = K.classify([self.units[5], self.units[12]], {"use": "two kinds"})
        self.assertEqual([g["class"] for g in got], ["a", "b"])
        self.assertEqual(K.names({"use": "two kinds"}), ["a", "b"])
        with self.assertRaisesRegex(K.ClassError, "no saved class set"):
            K.made({"use": "none such"})
        self.assertIsNotNone(K.check({"use": "../escape"}))

    def test_settings_say_the_saved_ones(self):
        from bach_mcp.audio_processing.settings import BufferSettings
        self.assertFalse(any("Saved classes" in r for r in BufferSettings().measures_rows(self.playground)))
        K.made({"by": "colour", "of": {"a": [1, 2, 3], "b": [8, 9, 10]}, "save": "two kinds"})
        self.assertTrue(any("Saved classes" in r for r in BufferSettings().measures_rows(self.playground)))


class StaticCheck(unittest.TestCase):
    CODE = ("# hits\nimport audio_compose\n\ndef process(x, sr, p):\n"
            "    u = audio_compose.material(p, \"hit\")\n    return u.sound(sr)\n")

    def test_class_measures_need_classes(self):
        with_classes = {"hit": {"text": "x", "where": {"class": "snare"},
                                "classes": {"of": {"snare": "a snare", "tom": "a tom"}}}}
        without = {"hit": {"text": "x", "where": {"class": "snare"}}}
        self.assertTrue(B.static_check(self.CODE, set(), columns={"pitch"}, role_specs=with_classes)["ok"])
        wrong = B.static_check(self.CODE, set(), columns={"pitch"}, role_specs=without)
        self.assertFalse(wrong["ok"])
        self.assertIn("classes", wrong["error"])
        used = {"hit": {"text": "x", "rank": {"class_snare": 1}, "classes": {"use": "drum kinds"}}}
        self.assertTrue(B.static_check(self.CODE, set(), columns={"pitch"}, role_specs=used)["ok"],
                        "a saved set's classes are read at the run")


if __name__ == "__main__":
    unittest.main()
