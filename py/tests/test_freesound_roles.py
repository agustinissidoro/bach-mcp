"""freesound 1: every material role searched on Freesound before a run (freesound.ensure_roles, Freesound
and the CLAP faked, previews analysed by the shipped core), Freesound's share of a role's candidates
(no source minimum without a database_mix, audio_compose._gate), and what a layer is made of (layers.made_of)."""

import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

import numpy as np
import soundfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

from bach_mcp.audio_processing import freesound as fsmod, layers  # noqa: E402
from tests.test_freesound_search import DOG, METAL, FakeFreesound, sound  # noqa: E402

import audio_compose  # noqa: E402
import audio_corpus  # noqa: E402


class RoleSearchTests(unittest.TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.wav = os.path.join(self.root, "tone.mp3")
        t = np.arange(48000) / 48000
        soundfile.write(self.wav, (0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32), 48000, format="MP3")
        self.fs = FakeFreesound([sound(1, "dog bark", DOG), sound(2, "metal hit", METAL)], self.wav)
        self.said = []
        self.roles = {"hit": {"text": "a metal object struck", "level": "attack"},
                      "rain": {"text": "soft rain", "level": "file", "where": {"duration_ms": [3000, 60000]}},
                      "mine": {"text": "my own takes", "from": ["database"]}}

    def ensure(self, **kw):
        kw.setdefault("candidates", 2)   # for the whole run: one each for the two roles that search
        return fsmod.ensure_roles(self.root, self.roles, fs=self.fs, say=self.said.append,
                                  embed=lambda text: METAL if "metal" in text else DOG, **kw)

    def test_each_role_is_searched_once_and_its_finds_analysed(self):
        done = self.ensure()
        self.assertEqual(set(done) - {"_requests"}, {"hit", "rain"})          # "from": ["database"]: not searched
        self.assertGreater(done["_requests"], 0)
        self.assertEqual(done["hit"]["ids"], [2])                             # by the role's words
        self.assertEqual(done["rain"]["ids"], [1])
        db = os.path.join(self.root, "databases", "freesound.db")
        files = sorted(os.path.basename(p) for (p,) in sqlite3.connect(db).execute("SELECT path FROM files"))
        self.assertEqual(files, ["1.mp3", "2.mp3"])                           # previewed and analysed
        self.assertEqual(len([s for s in self.said if "sounds for" in s]), 2)
        self.assertIn("API requests for this run", self.said[-1])
        said, asked = len(self.said), len(self.fs.asked)
        again = self.ensure()                                                 # the same searches: nothing asked
        self.assertEqual(len(self.fs.asked), asked)
        self.assertFalse(again["hit"]["new"])
        self.assertEqual(again["_requests"], 0)
        self.assertEqual(len(self.said), said)

    def test_filters_follow_the_role(self):
        self.assertEqual(fsmod.role_filter(self.roles["rain"]), "duration:[3 TO 60]")
        self.assertEqual(fsmod.role_filter(self.roles["hit"]), "duration:[0 TO 60]")   # cut from inside files
        self.assertEqual(fsmod.role_filter({"text": "x"}), "")
        self.ensure()
        filters = [a.get("filter", "") for a in self.fs.asked if "similar_to" in a]
        self.assertTrue(any("duration:[3 TO 60]" in f for f in filters))

    def test_a_failure_leaves_the_others(self):
        class Broken(FakeFreesound):
            def _get(self, path, **params):
                raise fsmod.FreesoundError("offline")
        self.fs = Broken([], self.wav)
        done = self.ensure()
        self.assertIn("error", done["hit"])
        self.assertTrue(all("not searched" in s for s in self.said if "API requests" not in s))

    def test_all_roles_analysed_in_one_pass(self):
        from unittest import mock
        from bach_mcp.audio_processing import database_core
        real = database_core.add
        with mock.patch.object(database_core, "add", side_effect=real) as add:
            done = self.ensure()
        self.assertEqual(add.call_count, 1)                                   # one core pass for every role
        self.assertEqual(len(add.call_args[0][1]), 2)
        self.assertEqual(done["hit"]["ids"], [2])

    def test_a_failed_download_keeps_no_preview(self):
        class Flaky(FakeFreesound):
            def _request(self, url):
                if "2" in url:
                    raise fsmod.FreesoundError("timed out")
                return super()._request(url)
        self.fs = Flaky([sound(1, "dog bark", DOG), sound(2, "metal hit", METAL)], self.wav)
        done = self.ensure()
        self.assertIn("error", done["hit"])                                   # its preview failed
        self.assertEqual(done["rain"]["ids"], [1])                            # the other role alone, fine
        previews = os.path.join(self.root, "freesound", "previews")
        self.assertEqual(sorted(os.listdir(previews)), ["1.mp3"])

    def test_a_larger_setting_searches_again(self):
        self.ensure(candidates=2)
        asked = len(self.fs.asked)
        self.ensure(candidates=2)                                             # the same size: the search made before
        self.assertEqual(len(self.fs.asked), asked)
        self.ensure(candidates=6)                                             # larger: searched again
        self.assertGreater(len(self.fs.asked), asked)
        asked = len(self.fs.asked)
        self.ensure(candidates=4)                                             # smaller than the last: kept
        self.assertEqual(len(self.fs.asked), asked)

    def test_a_large_search_is_asked_page_by_page(self):
        class Paged:
            def __init__(self):
                self.asked = []

            def _get(self, path, **params):
                self.asked.append(params)
                page, size = int(params.get("page", 1)), int(params["page_size"])
                ids = list(range(1, 401))[(page - 1) * size:page * size]
                return {"count": 400, "results": [{"id": i} for i in ids],
                        "next": "more" if page * size < 400 else None}
        fs = Paged()
        data, got = fsmod._pages(fs, 320, query="x")
        self.assertEqual([g["id"] for g in got], list(range(1, 321)))
        self.assertEqual([p["page_size"] for p in fs.asked], [150, 150, 150])
        self.assertEqual(data["count"], 400)
        fs.asked = []
        _, got = fsmod._pages(fs, 1000, query="x")                            # Freesound has 400: stops there
        self.assertEqual(len(got), 400)
        self.assertEqual(len(fs.asked), 3)

    def test_the_run_shares_the_candidates(self):
        self.assertEqual(fsmod._shares(10, [("a", 5), ("b", 10), ("c", 2)]), {"b": 4, "a": 4, "c": 2})
        self.assertEqual(fsmod._shares(10, [("a", 2), ("b", 1)]), {"a": 2, "b": 1})   # what they miss, no more
        self.assertEqual(fsmod._shares(2, [("a", 4), ("b", 9), ("c", 1)]), {"b": 1, "a": 1})
        self.assertEqual(fsmod._shares(0, [("a", 3)]), {})
        done = self.ensure(candidates=1)                                      # one for the run: one role searched
        searched = [n for n in ("hit", "rain") if done[n]["new"]]
        self.assertEqual(len(searched), 1)
        sizes = [int(a.get("page_size", 0)) for a in self.fs.asked if "similar_to" in a]
        self.assertEqual(sizes, [1])
        self.assertTrue(any("went to other roles" in s for s in self.said))

    def test_freesound_db_first(self):
        self.ensure()                                                         # 1.mp3 and 2.mp3 now in freesound.db
        from unittest import mock
        self.roles = {"bang": {"text": "a metal bang", "level": "attack"}}
        asked = len(self.fs.asked)
        with mock.patch.object(fsmod, "LOCAL_MATCH", 0.5):
            done = self.ensure(candidates=1)
        self.assertEqual(len(self.fs.asked), asked)                           # no request: found at home
        self.assertEqual(done["bang"]["local"], 1)
        self.assertEqual(done["bang"]["ids"], [2])
        self.assertTrue(any("already in freesound.db, not searched" in s for s in self.said))
        with mock.patch.object(fsmod, "LOCAL_MATCH", 0.5):
            done = self.ensure(candidates=2)                                  # 1 at home: the other searched
        self.assertTrue(done["bang"]["new"])
        sizes = [int(a.get("page_size", 0)) for a in self.fs.asked[asked:] if "similar_to" in a]
        self.assertEqual(sizes, [2])                                          # 1 more, asked past its own one
        self.assertEqual(done["bang"]["ids"][0], 2)                           # its own first
        self.assertNotIn(2, done["bang"]["ids"][1:])

    def test_who_searches(self):
        self.assertTrue(fsmod.searches_freesound({"text": "x"}))
        self.assertTrue(fsmod.searches_freesound({"text": "x", "from": ["freesound"]}))
        self.assertFalse(fsmod.searches_freesound({"text": "x", "from": ["database"]}))
        self.assertFalse(fsmod.searches_freesound({"near": {"unit": 1}}))


class FakeCorpus:
    def __init__(self, path):
        self.path = path


class FakeUnit:
    def __init__(self, key, corpus, similarity):
        self.key, self.corpus, self.similarity = key, corpus, similarity


class ShareTests(unittest.TestCase):

    def setUp(self):
        self.mine = FakeCorpus("/x/mydatabase.db")
        self.free = FakeCorpus("/x/" + audio_corpus.FREESOUND_DB)

    def test_no_mix_no_freesound_minimum(self):
        # his rule 2026-12-09: -1 -1 = the best ones; no source has a minimum (the 50% Freesound one is gone)
        self.assertFalse(hasattr(audio_corpus, "_with_freesound"))
        self.assertFalse(hasattr(audio_corpus, "FREESOUND_SHARE"))

    def test_a_roles_own_sound_stays_close_to_the_words(self):
        """_close: within CLOSE_TO_BEST of its database's best and at CLOSE_FLOOR or more (the pad at 0.30
        among rains at 0.43 is out); too few: the closest fill up to the options."""
        units = [FakeUnit("rain", self.mine, 0.425), FakeUnit("pad", self.mine, 0.301), FakeUnit("drizzle", self.mine, 0.36),
                 FakeUnit("freesound:1", self.free, 0.419), FakeUnit("freesound:2", self.free, 0.33)]
        self.assertEqual([u.key for u in audio_compose._close(units)], ["rain", "drizzle", "freesound:1"])
        self.assertEqual([u.key for u in audio_compose._close(units, 4)], ["rain", "drizzle", "freesound:1", "freesound:2"])
        weak = [FakeUnit(i, self.mine, 0.30 - i * 0.01) for i in range(5)]       # nothing reaches the floor
        self.assertEqual([u.key for u in audio_compose._close(weak, 2)], [0, 1])
        none = [FakeUnit(i, self.mine, None) for i in range(3)]                   # found by example: all
        self.assertEqual(len(audio_compose._close(none)), 3)

    def test_each_database_gated_by_its_own_matches(self):
        units = [FakeUnit(i, self.mine, 0.9 - i * 0.01) for i in range(8)] + \
                [FakeUnit(f"freesound:{i}", self.free, 0.3 - i * 0.01) for i in range(8)]
        kept = audio_compose._gate(units, units[0])
        self.assertEqual(sum(1 for u in kept if u.corpus is self.free), 6)    # its own tail out, not all of it
        self.assertEqual(sum(1 for u in kept if u.corpus is self.mine), 6)


class FakeLayer:
    def __init__(self, placed):
        self.placed = placed


class MadeOfTests(unittest.TestCase):

    def test_a_layers_density_is_said(self):
        one = FakeLayer([{"sources": [{"unit": 12}]}, {"sources": [{"unit": 12}]}])
        self.assertEqual(layers.made_of(one), "made of 1 sound, placed 2 times")
        many = FakeLayer([{"sources": [{"unit": 12}]}, {"sources": [{"unit": "freesound:3"}, {"unit": 14}]}])
        self.assertEqual(layers.made_of(many), "made of 3 sounds, placed 2 times")
        self.assertIn("generated", layers.made_of(FakeLayer([{"sources": []}])))


if __name__ == "__main__":
    unittest.main()
