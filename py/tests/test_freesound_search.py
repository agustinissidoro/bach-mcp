"""The freesound tool's Python side with no network: filters, the shared store, a search by a caption
(Freesound and the CLAP faked), and previews analysed by the shipped bachmcp.database core."""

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

from bach_mcp.audio_processing import database_core, freesound as fsmod  # noqa: E402


def unit(v):
    v = np.asarray(v, dtype=np.float32)
    return v / np.linalg.norm(v)


DOG, METAL = unit([1, 0.1, 0, 0]), unit([0, 0.1, 1, 0])


def sound(i, name, vector, license="http://creativecommons.org/licenses/by/4.0/"):
    return {"id": i, "name": name, "tags": [name], "description": "", "license": license, "username": "someone",
            "duration": 1.0, "previews": {"preview-hq-mp3": f"https://cdn.example/{i}.mp3"}, "pitch": 440.0,
            "note_midi": 69, "brightness": 50.0, "sim_laion_clap": [float(x) for x in vector]}


class FakeFreesound:
    """_get as Freesound's search answers it; _request gives a preview's bytes."""

    def __init__(self, sounds, wav):
        self.sounds, self.wav, self.asked = {s["id"]: s for s in sounds}, wav, []

    def _get(self, path, **params):
        self.asked.append(params)
        if "similar_to" in params:   # by vector: ids only, nearest first
            target = np.array(json.loads(params["similar_to"]), dtype=np.float32)
            order = sorted(self.sounds.values(), key=lambda s: -float(np.dot(s["sim_laion_clap"], target)))
            return {"count": len(order), "results": [{"id": s["id"]} for s in order]}
        if params.get("filter", "").startswith("id:("):
            ids = [int(x) for x in params["filter"][4:-1].split(" OR ")]
            return {"count": len(ids), "results": [self.sounds[i] for i in ids]}
        return {"count": len(self.sounds), "results": list(self.sounds.values())}

    def _request(self, url):
        with open(self.wav, "rb") as f:
            return f.read()


class FilterTests(unittest.TestCase):

    def test_licenses_and_reverb(self):
        self.assertEqual(fsmod.license_filter(["cc0", "by"]), 'license:("Creative Commons 0" OR "Attribution")')
        self.assertEqual(fsmod.license_filter(["all"]), "")
        self.assertEqual(fsmod.reverb_filter("false"), "reverbness:false")
        self.assertEqual(fsmod.reverb_filter("any"), "")
        self.assertEqual(fsmod.reverb_filter("false", "reverbness:true tag:x"), "")
        self.assertEqual(fsmod.license_name("https://creativecommons.org/publicdomain/zero/1.0/"), "Creative Commons 0")


class StoreTests(unittest.TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.wav = os.path.join(self.root, "tone.mp3")   # a preview is an mp3
        t = np.arange(48000) / 48000
        soundfile.write(self.wav, (0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32), 48000, format="MP3")
        self.fs = FakeFreesound([sound(1, "dog bark", DOG), sound(2, "metal hit", METAL)], self.wav)
        self.store = fsmod.Store(self.root)
        self.addCleanup(self.store.close)
        self._vector = fsmod.text_vector
        fsmod.text_vector = lambda text: METAL if "metal" in text else DOG   # the CLAP, faked
        self.addCleanup(setattr, fsmod, "text_vector", self._vector)

    def test_a_caption_finds_by_vector_and_keeps_what_it_found(self):
        found = fsmod.find(self.fs, self.store, text="a metal object struck")
        self.assertEqual([r["id"] for r in found["results"]], [2, 1])        # nearest first
        self.assertGreater(found["results"][0]["match"], 0.9)
        self.assertIn("license:(", self.fs.asked[0]["filter"])
        self.assertIn("reverbness:false", self.fs.asked[0]["filter"])
        self.assertEqual(self.fs.asked[0]["fields"], "id")                   # the vector leaves no room for more
        row = self.store.row(2)
        self.assertEqual(row["license"], "Attribution")
        analysis = json.loads(row["analysis"])
        self.assertEqual((analysis["pitch_mc"], analysis["note_mc"]), (6900, 6900))
        self.assertEqual(len(row["clap"]), 4 * 4)                            # the vector, float32
        again = fsmod.find(self.fs, self.store, text="a metal object struck")
        self.assertEqual(len(self.fs.asked), 3)                              # the store had both: no second fetch

    def test_a_negative_leaves_out_what_it_names(self):
        self.assertEqual(fsmod.negative_words(["a dog barking, music"])[:4], ["dog", "bark", "barking", "music"])
        self.assertIn("song", fsmod.negative_words(["music"]))
        self.assertEqual(fsmod.negative_filter(["dog", "bass"]), "-tag:dog -tag:dogs -tag:bass")
        found = fsmod.find(self.fs, self.store, text="a metal object struck", page_size=5, negative=["cat, dog"])
        self.assertEqual([r["id"] for r in found["results"]], [2])                  # "dog bark" dropped
        self.assertEqual(found["negative"]["dropped"], 1)
        self.assertIn("-tag:dog", self.fs.asked[0]["filter"])
        self.assertEqual(self.fs.asked[0]["page_size"], 10)                          # twice as many asked

    @unittest.skipUnless(os.path.isfile(database_core.CORE), "no shipped bachmcp.database core")
    def test_previews_are_analysed_into_the_freesound_database(self):
        fsmod.find(self.fs, self.store, query="anything")
        done = fsmod.preview(self.fs, self.store, [1])
        self.assertTrue(os.path.isfile(done[0]["path"]))
        db = os.path.join(self.root, "databases", "freesound.db")
        files = sqlite3.connect(db).execute("SELECT path FROM files").fetchall()
        self.assertEqual([os.path.basename(p) for (p,) in files], ["1.mp3"])
        gone = fsmod.trim(self.store, limit_mb=0)                            # analysed: never trimmed, stays in the db
        self.assertEqual(gone, [])
        self.assertTrue(os.path.isfile(done[0]["path"]))
        self.assertEqual(sqlite3.connect(db).execute("SELECT count(*) FROM files").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
