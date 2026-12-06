"""A reference analysed by the core in Max (add_momentary memory <name>), read by audio_reference instead
of the mirror: bachmcp_database_check stands in for Max (it joins the database's momentary sounds and
analyses the memories, as the soundref's bachmcp.database does), the memories are made from Python as
bachmcp.pshmbuffer~ makes them. Needs the built checker (sources/bachmcp.database/build)."""

import contextlib
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import types
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import numpy as np  # noqa: E402
import soundfile  # noqa: E402

import audio_corpus  # noqa: E402
import audio_momentary  # noqa: E402
import audio_reference as ar  # noqa: E402
from bach_mcp.utilities.shmbuffer import PShmBuffer  # noqa: E402

CHECK = os.path.join(HERE, "..", "..", "sources", "bachmcp.database", "build", "bachmcp_database_check")
TAG = f"m{os.getpid() % 100000}"
NO_MODELS = '{"tagger": "none", "clap": "none", "pitch": "none"}'


def burst(seed, seconds=0.8, sr=48000):
    rng = np.random.default_rng(seed)
    n = int(seconds * sr)
    env = np.exp(-np.linspace(0, 8, n))[:, None]
    return (rng.normal(0, 0.3, (n, 2)) * env).astype(np.float32)


class FakeMirror:
    DEFAULTS = {"rate": 48000}
    calls = []

    @staticmethod
    def settings_of(path):
        return {"rate": 48000}

    class MirrorDatabase:
        def __init__(self, path, settings):
            self.path = path

        def update(self, sounds, models=True):
            FakeMirror.calls.append([os.path.basename(p) for p, _, _, _ in sounds])
            open(self.path, "a").close()


@unittest.skipUnless(os.path.isfile(CHECK), "the database checker is not built")
class MomentaryReferenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.playground = os.path.join(self.tmp, "playground")
        os.makedirs(self.playground)
        # a database (no models: quick) for the momentary sounds to stand beside
        src = os.path.join(self.tmp, "src")
        os.makedirs(src)
        soundfile.write(os.path.join(src, "a.wav"), burst(9), 48000)
        self.db = os.path.join(self.tmp, "test.db")
        subprocess.run([CHECK, "db", "build", self.db, NO_MODELS, "1", src], check=True, capture_output=True)
        self.name = f"{TAG}g"
        self.poly = PShmBuffer.create(self.name)
        for k in range(2):
            self.poly.append(burst(k), sr=48000)
        self.max = None
        ar._kept.clear()
        FakeMirror.calls = []
        mirror = types.ModuleType("bach_mcp.audio_processing.mirror")
        for k in ("DEFAULTS", "settings_of", "MirrorDatabase"):
            setattr(mirror, k, getattr(FakeMirror, k))
        import bach_mcp.audio_processing as package
        self._had = getattr(package, "mirror", None)
        package.mirror = mirror
        self.patches = [unittest.mock.patch.object(audio_corpus, "_playground", self.playground),
                        unittest.mock.patch.dict(sys.modules, {"bach_mcp.audio_processing.mirror": mirror}),
                        unittest.mock.patch.object(audio_corpus, "corpus", return_value=types.SimpleNamespace(path=self.db)),
                        unittest.mock.patch.object(audio_momentary, "_database_folders", return_value=[])]
        for p in self.patches:
            p.start()

    def tearDown(self):
        self.stop_max()
        for p in reversed(self.patches):
            p.stop()
        import bach_mcp.audio_processing as package
        if self._had is None:
            delattr(package, "mirror")
        else:
            package.mirror = self._had
        while len(self.poly):
            self.poly.pop()
        self.poly.unlink()
        audio_momentary.clear(self.db)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def start_max(self, sounds=2):
        """The checker as Max: add_momentary memory <name>, then it holds them until stopped."""
        self.max = subprocess.Popen([CHECK, "db", "momentary", self.db, f"memory={self.name}", "wait=60"],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(200):
            h = audio_momentary.info(self.db)
            if h and h["sounds"] >= sounds:
                return
            time.sleep(0.05)
        self.fail("the momentary sounds were not published")

    def stop_max(self):
        if self.max is not None:
            self.max.terminate()
            self.max.wait()
            self.max = None

    def test_the_cores_analysis_is_used_and_kept(self):
        self.start_max()
        ref = ar.reference(self.name)
        path = ref.analyse()
        self.assertEqual(FakeMirror.calls, [], "the mirror is not asked")
        with contextlib.closing(sqlite3.connect(path)) as c:
            files = [r[0] for r in c.execute("SELECT path FROM files ORDER BY path")]
            self.assertEqual(files, [ref._wav(1), ref._wav(2)], "the members, at their .wav paths")
            self.assertGreater(c.execute("SELECT count(*) FROM units").fetchone()[0], 2)
            self.assertEqual(c.execute("SELECT value FROM meta WHERE key = 'reference_from'").fetchone()[0],
                             "bachmcp.database (momentary)")
        units = ref.units("file")
        self.assertEqual(len(units), 2)
        # Max gone: the core's analysis of these samples stays
        self.stop_max()   # killed (a crash): its shared memory is left, until cleared
        self.assertTrue(audio_momentary.clear(self.db))
        self.assertIsNone(audio_momentary.info(self.db))
        ar._kept.clear()
        self.assertEqual(ar.reference(self.name).analyse(), path)
        self.assertEqual(FakeMirror.calls, [])

    def test_samples_changed_since_fall_back_to_the_mirror(self):
        self.start_max()
        self.poly[1].write(burst(5))   # after Max analysed it: its serial is not the one analysed
        self.poly.touch()
        ar.reference(self.name).analyse()
        self.assertEqual(len(FakeMirror.calls), 1, "the mirror analyses them")

    def test_no_max_the_mirror(self):
        ar.reference(self.name).analyse()
        self.assertEqual(len(FakeMirror.calls), 1)


if __name__ == "__main__":
    unittest.main()
