"""Python's own layers (audio_corpus.split_layers), without bachmcp.database's core: they add up to the
sound and follow the database's settings; a Corpus offers the levels its database has, and a layer
unit's samples are its layer."""

import json
import os
import sqlite3
import sys
import tempfile
import unittest

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_corpus as ac  # noqa: E402


def sound(sr=48000, seconds=3.0):
    t = np.arange(int(seconds * sr)) / sr
    tone = 0.3 * np.sin(2 * np.pi * 220 * t)
    hits = np.zeros_like(t)
    for k in range(1, 6):
        i = int(k * 0.5 * sr)
        hits[i:i + 2000] += 0.7 * np.random.default_rng(k).standard_normal(2000) * np.exp(-np.arange(2000) / 250)
    return np.stack([tone + hits, 0.7 * tone + hits], 1).astype(np.float32)


class LayersSplit(unittest.TestCase):
    def test_nmf_finds_two_things(self):
        x = sound()   # a held tone and noise hits: two things
        layers = ac.split_layers(x, {})
        self.assertGreaterEqual(len(layers), 2)
        self.assertEqual([l["index"] for l in layers], list(range(1, len(layers) + 1)))
        self.assertLess(float(np.abs(sum(l["y"] for l in layers) - x).max()), 1e-4)
        self.assertEqual(layers, sorted(layers, key=lambda l: -l["share"]))

    def test_nmf_lone_tone_is_one(self):
        t = np.arange(3 * 48000) / 48000
        self.assertEqual(len(ac.split_layers(0.3 * np.sin(2 * np.pi * 220 * t), {})), 1)

    def test_hpss_adds_up_and_separates(self):
        x = sound()
        parts = {l["name"]: l for l in ac.split_layers(x, {"layer_method": "hpss", "layer_margin": 2})}
        total = parts["harmonic"]["y"] + parts["percussive"]["y"] + parts["residual"]["y"]
        self.assertLess(float(np.abs(total - x).max()), 1e-5)
        self.assertGreater(parts["harmonic"]["share"], parts["percussive"]["share"])

    def test_unknown_method_refused(self):
        with self.assertRaises(ac.CorpusError):
            ac.split_layers(sound(), {"layer_method": "sam"})


class CorpusFromItsAnalysis(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.wav = os.path.join(self.dir, "a.wav")
        sf.write(self.wav, sound(), 48000, subtype="FLOAT")
        self.db = os.path.join(self.dir, "a.db")
        c = sqlite3.connect(self.db)
        c.executescript("""
            CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
            CREATE TABLE files(id INTEGER PRIMARY KEY, path TEXT, name TEXT, state TEXT, duration_ms REAL);
            CREATE TABLE units(id INTEGER PRIMARY KEY, file INTEGER, level TEXT, parent INTEGER,
                               start_ms REAL, end_ms REAL, duration_ms REAL, layer TEXT, layer_index REAL, share REAL);""")
        c.execute("INSERT INTO meta VALUES('settings', ?)", (json.dumps({"rate": 48000, "layer_method": "nmf",
                                                                       "layer_margin": 2, "clap": "none"}),))
        c.execute("INSERT INTO meta VALUES('core', '0.6.0')")
        c.execute("INSERT INTO files VALUES(1, ?, 'a.wav', 'ok', 3000)", (self.wav,))
        c.execute("INSERT INTO units VALUES(1, 1, 'file', NULL, 0, 3000, 3000, NULL, NULL, NULL)")
        self.made = ac.split_layers(sound(), {})   # what the database would have made of it
        for l in self.made:
            c.execute("INSERT INTO units VALUES(?, 1, 'layer', 1, 0, 3000, 3000, ?, ?, ?)",
                      (1 + l["index"], l["name"], l["index"], l["share"]))
        c.commit()
        c.close()

    def test_levels_and_analysis(self):
        corpus = ac.Corpus(self.db)
        self.assertEqual(corpus.levels, ["file", "layer"])
        a = corpus.analysis()
        self.assertEqual(a["layer_method"], "nmf")
        self.assertIsNone(a["clap"])
        with self.assertRaises(ac.CorpusError) as caught:
            corpus.find(level="grid")
        self.assertIn("file layer", str(caught.exception))

    def test_layer_samples_are_the_layer(self):
        corpus = ac.Corpus(self.db)
        units = corpus.find(level="layer", limit=10, fields=["layer", "layer_index"])
        self.assertEqual(len(units), len(self.made))
        self.assertGreaterEqual(len(units), 2)
        total = sum(u.samples(48000) for u in units)
        x, _ = sf.read(self.wav, dtype="float32", always_2d=True)
        self.assertLess(float(np.abs(total[:len(x)] - x).max()), 1e-4)


if __name__ == "__main__":
    unittest.main()
