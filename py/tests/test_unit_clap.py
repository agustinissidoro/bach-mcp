"""audio_corpus ranking units by their own CLAP embeddings (clap_levels, core 0.9.0): a unit is heard
itself, not by its file; units without one fall back to their file's match; a database with none
searches by files as before; find_all and own_vectors (the batch's spread) use the units' own too."""

import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import audio_corpus  # noqa: E402

A, B = np.array([1, 0, 0, 0], np.float32), np.array([0, 1, 0, 0], np.float32)
C = np.array([0, 0, 1, 0], np.float32)
WORDS = {"like a": A, "like b": B}


def build(path, files):
    """files: [(file vector, [event vector or None, ...])]: a file unit, then its events (10 ms each)."""
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE files(id INTEGER PRIMARY KEY, path TEXT UNIQUE NOT NULL, name TEXT, state TEXT,
                           duration_ms REAL, hash TEXT);
        CREATE TABLE units(id INTEGER PRIMARY KEY, file INTEGER, level TEXT, parent INTEGER, start_ms REAL,
                           end_ms REAL, duration_ms REAL, lufs REAL, clap BLOB);
        CREATE INDEX units_file ON units(file);
        CREATE INDEX units_level ON units(level);
    """)
    db.execute("INSERT INTO meta VALUES ('settings', ?)", (json.dumps({"clap": "fake"}),))
    unit = 0
    for f, (vec, events) in enumerate(files, start=1):
        db.execute("INSERT INTO files VALUES (?, ?, ?, 'ok', 1000, ?)", (f, f"/s/{path[-6:]}/{f}.wav", f"{f}.wav", f"h{f}"))
        unit += 1
        parent = unit
        db.execute("INSERT INTO units VALUES (?, ?, 'file', NULL, 0, 1000, 1000, -20, ?)",
                   (unit, f, np.asarray(vec, "<f4").tobytes()))
        for e, ev in enumerate(events):
            unit += 1
            db.execute("INSERT INTO units VALUES (?, ?, 'event', ?, ?, ?, 10, -20, ?)",
                       (unit, f, parent, e * 10.0, e * 10.0 + 10,
                        None if ev is None else np.asarray(ev, "<f4").tobytes()))
    db.commit()
    db.close()
    return path


class Base(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        real = audio_corpus.Corpus.text_embedding
        audio_corpus.Corpus.text_embedding = lambda self, text: WORDS.get(text, np.full(4, 0.5, np.float32))
        self.addCleanup(setattr, audio_corpus.Corpus, "text_embedding", real)
        self.addCleanup(self._close)

    def _close(self):
        audio_corpus.set_scope(None)
        for c in audio_corpus._open.values():
            c.close()
        audio_corpus._open.clear()

    def corpus(self, name, files):
        c = audio_corpus.Corpus(build(os.path.join(self.root, name), files))
        self.addCleanup(c.close)
        return c


def mixed(rng, n=8):
    """Files that sound like B as a whole, each with one event like A among events like B; and files that
    sound like A whose events are all like C: by files the A files' events come first, by units the A events."""
    files = []
    for _ in range(n):
        events = [B + rng.normal(0, 0.05, 4) for _ in range(3)]
        events.insert(int(rng.integers(0, 4)), A + rng.normal(0, 0.05, 4))
        files.append((B + rng.normal(0, 0.05, 4), events))
    for _ in range(n):
        files.append((A + rng.normal(0, 0.05, 4), [C + rng.normal(0, 0.05, 4) for _ in range(3)]))
    return files


class OwnRanking(Base):
    def test_units_heard_themselves(self):
        rng = np.random.default_rng(1)
        c = self.corpus("own.db", mixed(rng))
        found = c.find(text="like a", level="event", limit=8)
        vectors = dict(c.db.execute("SELECT id, clap FROM units WHERE level = 'event'").fetchall())
        best = [int(np.argmax(np.frombuffer(vectors[u.id], "<f4"))) for u in found]
        self.assertEqual(best, [0] * 8, "the events like A, though their files are like B")
        self.assertEqual([u.similarity for u in found], sorted((u.similarity for u in found), reverse=True))
        self.assertEqual(len({u.file for u in found}), 8)

    def test_per_file_and_where(self):
        rng = np.random.default_rng(2)
        c = self.corpus("per.db", mixed(rng))
        found = c.find(text="like b", level="event", limit=20, per_file=2)
        counts = {}
        for u in found:
            counts[u.file] = counts.get(u.file, 0) + 1
        self.assertLessEqual(max(counts.values()), 2)
        none = c.find(text="like a", level="event", where={"lufs": [0, None]}, limit=5)
        self.assertEqual(none, [])

    def test_without_own_by_file(self):
        rng = np.random.default_rng(3)
        files = mixed(rng)
        files.append((A + rng.normal(0, 0.01, 4), [None, None]))   # a file like A whose events have none
        c = self.corpus("fallback.db", files)
        found = c.find(text="like a", level="event", limit=50)
        last = len(files)
        theirs = [u for u in found if u.file == last]
        self.assertEqual(len(theirs), 2, "units without their own embedding are still found")
        file_sim = dict(c.files_like("like a", 100))[last]
        self.assertAlmostEqual(theirs[0].similarity, file_sim, places=4)

    def test_no_own_embeddings_searches_by_files(self):
        rng = np.random.default_rng(4)
        files = [(vec, [None] * len(ev)) for vec, ev in mixed(rng)]
        c = self.corpus("files.db", files)
        self.assertIsNone(c._units_like("like a", None, "event", []))
        found = c.find(text="like a", level="event", limit=6, per_file=1)
        self.assertEqual(len(found), 6)
        file_sim = dict(c.files_like("like a", 100))
        self.assertTrue(all(abs(u.similarity - file_sim[u.file]) < 1e-6 for u in found))

    def test_scope_and_order_keep_the_file_path(self):
        rng = np.random.default_rng(5)
        c = self.corpus("order.db", mixed(rng))
        loud = c.find(text="like a", level="event", order="-lufs", limit=5)
        self.assertEqual(len(loud), 5)
        self.assertTrue(all(u.similarity is not None for u in loud))


class AcrossDatabases(Base):
    def test_find_all_and_spread_use_own(self):
        rng = np.random.default_rng(6)
        one = self.corpus("one.db", mixed(rng))
        two = self.corpus("two.db", mixed(rng))
        both = audio_corpus.find_all([one, two], text="like a", level="event", limit=10)
        self.assertEqual({u.corpus.name for u in both}, {"one", "two"})
        for u in both:
            row = u.corpus.db.execute("SELECT clap FROM units WHERE id = ?", (u.id,)).fetchone()[0]
            self.assertEqual(int(np.argmax(np.frombuffer(row, "<f4"))), 0)
        own = audio_corpus.own_vectors(both, ref=one)
        self.assertEqual(set(own), {u.key for u in both})
        a = [u for u in both if u.corpus is one][0]
        self.assertGreater(float(own[a.key] @ one.own_vector(a.id)), 0.99)


if __name__ == "__main__":
    unittest.main()
