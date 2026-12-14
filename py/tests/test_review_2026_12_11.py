"""Fixes of the 2026-12-11 review: numbers the recipe check let through, the closeness window anchored past one
outlier, code becomes without words, and the becomes audition screened by the role's own words.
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

from tests.test_becomes import FakeUnit, fake_closeness, found  # noqa: E402

HEAD = "# probe\nimport numpy as np\nimport audio_core as ac\nimport audio_compose\n\ndef process(x, sr, p):\n"


def check(body: str):
    from bach_mcp.tools.buffer_process_tools import static_check
    return static_check(HEAD + body, {"seed"}, roles={"a"})


class CheckNumbersTests(unittest.TestCase):
    def test_numbers_read_from_a_sound_are_numbers(self):
        for call in ("loud_until(12)", "level_at(500)", "ms"):
            r = check(f"    s = audio_compose.material(p, 'a').sound(sr)\n    t = np.linspace(0, s.{call}, 5)\n"
                      "    return s\n")
            self.assertTrue(r["ok"], (call, r))

    def test_a_sine_over_events_is_numbers(self):
        r = check("    canvas = audio_compose.Canvas(sr, length_ms=20000)\n    ev = canvas.events(density=4)\n"
                  "    k = np.arange(len(ev))\n    ev.set('pan', list(np.sin(k * 0.7)))\n"
                  "    ev.set('gain_db', list(np.sin(np.linspace(0, np.pi, len(ev))) * 12 - 18))\n    return canvas\n")
        self.assertTrue(r["ok"], r)

    def test_a_tone_over_the_samples_is_still_refused(self):
        for body in ("    t = np.arange(len(x)) / sr\n    return np.sin(2 * np.pi * 440 * t)[:, None]\n",
                     "    t = np.arange(ac.ms(sr, 2000)) / sr\n    tone = np.sin(2 * np.pi * 440 * t)\n    return tone[:, None]\n",
                     "    t = np.arange(len(x)) / sr\n    w = np.sin(2 * np.pi * 3 * t)\n    return x\n",
                     "    t = np.arange(len(x)) / sr\n    return x * np.sin(2 * np.pi * 30 * t)[:, None]\n"):
            self.assertFalse(check(body)["ok"], body)


class Corpus:
    def __init__(self, path):
        self.path = path


def unit(key, corpus, sim):
    return types.SimpleNamespace(key=key, corpus=corpus, similarity=sim)


class CloseAnchorTests(unittest.TestCase):
    def test_one_outlier_does_not_empty_the_pool(self):
        db = Corpus("/x/mine.db")
        units = [unit("outlier", db, 0.54)] + [unit(i, db, 0.46 - i * 0.002) for i in range(40)]
        kept = C._close(units)
        self.assertGreater(len(kept), 30)          # was 1: only the outlier within 0.08 of it
        self.assertEqual(kept[0].key, "outlier")

    def test_a_small_pool_keeps_its_best_as_the_anchor(self):
        db = Corpus("/x/mine.db")
        units = [unit(0, db, 0.60), unit(1, db, 0.40), unit(2, db, 0.38)]
        self.assertEqual([u.key for u in C._close(units)], [0])

    def test_the_floor_still_holds(self):
        db = Corpus("/x/mine.db")
        units = [unit(i, db, 0.40 - i * 0.01) for i in range(20)]
        self.assertTrue(all(u.similarity >= C.CLOSE_FLOOR for u in C._close(units)))


class CodeWithoutWordsTests(unittest.TestCase):
    def setUp(self):
        C._auditions.clear()
        C.set_batch()
        C.set_layers({})
        C.set_materials({"glass": {"text": "cutlery in a drawer"}})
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

    def test_code_alone_is_chosen_as_found_and_still_runs(self):
        fn = mock.Mock(side_effect=lambda s: s.gain(-6))
        self.assertEqual(C._becoming(C._role("glass"), fn), (None, fn))
        u = C.material({"seed": 1, "variation": 1}, "glass", becomes=fn)
        self.assertEqual(fn.call_count, 0)              # nothing tried: nothing to measure against
        self.assertIsNone(u.potential)
        self.assertIn('no "becomes" words', C.selection_line())
        u.become(48000)
        self.assertEqual(fn.call_count, 1)              # unit.become still runs the code


class OwnFirstTests(unittest.TestCase):
    def test_those_under_the_floor_are_tried_last(self):
        units = [FakeUnit(k) for k in range(1, 13)]
        own = {k: (0.9 if k % 2 else 0.2) for k in range(1, 13)}   # the even ones: not this material
        with mock.patch.object(C, "_measurer", return_value=object()), \
                mock.patch.object(C, "_stored_closeness", side_effect=lambda c, u, w: own[u.key]):
            got = [u.key for u in C._own_first(units, "cutlery", 4)]
        self.assertEqual(got, [1, 3, 5, 7])

    def test_nothing_stored_tries_as_before(self):
        units = [FakeUnit(k) for k in range(1, 9)]
        with mock.patch.object(C, "_measurer", return_value=object()), \
                mock.patch.object(C, "_stored_closeness", return_value=None):
            self.assertEqual([u.key for u in C._own_first(units, "cutlery", 3)], [1, 2, 3])


if __name__ == "__main__":
    unittest.main()
