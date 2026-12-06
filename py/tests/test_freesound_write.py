"""write <member>: a result made from Freesound previews is rendered again from their originals in the
same member, then write_buffer; one made of anything else is written as it is. No network: the
original is already in the store (search.db), as bachmcp.server.freesound.js leaves it."""

import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time
import unittest

import numpy as np
import soundfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROCESSING = os.path.join(HERE, "..", "bach_mcp", "audio_processing")
sys.path.insert(0, os.path.join(PROCESSING, "library"))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

SR = 48000
RECIPE = '''import audio_corpus

def process(x, sr, p):
    unit = audio_corpus.corpus().find(level="file", limit=1)[0]
    return unit.sound(sr)
'''


def tone(hz, seconds=1.0):
    t = np.arange(int(SR * seconds)) / SR
    return np.stack([0.5 * np.sin(2 * np.pi * hz * t)] * 2, axis=1).astype(np.float32)


def peak_hz(x):
    spectrum = np.abs(np.fft.rfft(x[:, 0]))
    return float(np.argmax(spectrum) * SR / len(x))


def database(path, sound):
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE files(id INTEGER PRIMARY KEY, path TEXT UNIQUE NOT NULL, name TEXT, state TEXT, duration_ms REAL);
        CREATE TABLE units(id INTEGER PRIMARY KEY, file INTEGER, level TEXT, parent INTEGER, start_ms REAL, end_ms REAL,
                           duration_ms REAL);
    """)
    db.execute("INSERT INTO meta VALUES ('settings', ?)", (json.dumps({"clap": "none"}),))
    db.execute("INSERT INTO files VALUES (1, ?, ?, 'ok', 1000)", (sound, os.path.basename(sound)))
    db.execute("INSERT INTO units VALUES (1, 1, 'file', NULL, 0, 1000, 1000)")
    db.commit()
    db.close()


class WriteTests(unittest.TestCase):

    def setUp(self):
        from test_buffer_process import shm_name
        from bach_mcp.audio_processing.runner import ProcessRunner
        from bach_mcp.bridge.protocol import line
        from bach_mcp.utilities.shmbuffer import ShmBuffer
        self.ShmBuffer = ShmBuffer
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.root = os.path.join(self.folder, "playground")
        os.makedirs(os.path.join(self.root, "recipes"))
        with open(os.path.join(self.root, "recipes", "made.py"), "w", encoding="utf-8") as f:
            f.write(RECIPE)
        self.said = []
        self.runner = ProcessRunner(lambda *w: self.said.append(line(*w)), lambda: self.root, models={})
        self.addCleanup(self.runner.close)
        self.target = shm_name()
        self.addCleanup(self.forget, self.target)
        self.runner.set_source("made", shm_name())
        self.runner.set_target("made", self.target)

    def forget(self, name):
        import _posixshmem
        for shm in (name, name + ".1"):
            try:
                _posixshmem.shm_unlink("/bachmcp." + shm)
            except FileNotFoundError:
                pass

    def use(self, sound):
        db = os.path.join(self.folder, "sounds.db")
        database(db, sound)
        os.environ["BACHMCP_DATABASE"] = db
        self.addCleanup(os.environ.pop, "BACHMCP_DATABASE", None)

    def wait(self, start):
        deadline = time.time() + 60
        while time.time() < deadline:
            if any(s.startswith(start) for s in self.said) or any("process_error" in s for s in self.said):
                break
            time.sleep(0.05)
        self.assertTrue(any(s.startswith(start) for s in self.said), self.said)

    def member(self):
        made = self.ShmBuffer(self.target + ".1")
        x = np.array(made.array)
        made.close()
        return x

    def test_previews_are_rendered_again_from_their_originals(self):
        previews = os.path.join(self.root, "freesound", "previews")
        os.makedirs(previews)
        preview = os.path.join(previews, "101.mp3")
        soundfile.write(preview, tone(220), SR, format="MP3")
        original = os.path.join(self.root, "freesound", "101-plate.wav")
        soundfile.write(original, tone(880), SR, subtype="FLOAT")
        store = sqlite3.connect(os.path.join(self.root, "freesound", "search.db"))
        store.execute("CREATE TABLE sounds(id INTEGER PRIMARY KEY, original_path TEXT)")
        store.execute("INSERT INTO sounds VALUES (101, ?)", (original,))
        store.commit()
        store.close()
        self.use(preview)

        self.runner.run("made")
        self.wait("made processed")
        self.assertAlmostEqual(peak_hz(self.member()), 220, delta=5)     # what was heard: the preview

        self.said.clear()
        self.runner.write("made", 1)
        self.wait("made write_buffer 1")
        self.assertTrue(any(s.startswith("made processed") for s in self.said), self.said)
        self.assertAlmostEqual(peak_hz(self.member()), 880, delta=5)     # what is written: the original

    def test_anything_else_is_written_as_it_is(self):
        sound = os.path.join(self.folder, "mine.wav")
        soundfile.write(sound, tone(330), SR, subtype="FLOAT")
        self.use(sound)
        self.runner.run("made")
        self.wait("made processed")
        self.said.clear()
        self.runner.write("made", 1)
        self.wait("made write_buffer 1")
        self.assertFalse(any(s.startswith("made processed") for s in self.said), self.said)   # not rendered again
        self.assertAlmostEqual(peak_hz(self.member()), 330, delta=5)


if __name__ == "__main__":
    unittest.main()
