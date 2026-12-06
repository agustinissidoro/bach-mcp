"""buffer_reference: the sounds the patch holds as references (bachmcp.soundref), read by recipes
through audio_reference. The Max object is not here: the memories are made from Python, as
bachmcp.shmbuffer~ and bachmcp.pshmbuffer~ make them. The analysis (mirror.py) is stood in for,
to check what is sent to it: only the sounds that changed."""

import json
import os
import shutil
import sys
import tempfile
import types
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import numpy as np  # noqa: E402

import audio_corpus  # noqa: E402
import audio_reference as ar  # noqa: E402
from bach_mcp.utilities.shmbuffer import PShmBuffer, ShmBuffer  # noqa: E402

TAG = f"r{os.getpid() % 100000}"   # memory names of this run only


class FakeMirror:
    """mirror.py as audio_reference uses it: it records what update() was given."""

    DEFAULTS = {"rate": 48000}
    calls = []

    @staticmethod
    def settings_of(path):
        return {"rate": 48000}

    class MirrorDatabase:
        def __init__(self, path, settings):
            self.path = path

        def update(self, sounds, models=True):
            FakeMirror.calls.append([(os.path.basename(p), h) for p, _, _, h in sounds])
            open(self.path, "a").close()


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.playground = tempfile.mkdtemp()
        self.made = []
        ar._kept.clear()
        FakeMirror.calls = []
        mirror = types.ModuleType("bach_mcp.audio_processing.mirror")
        for k in ("DEFAULTS", "settings_of", "MirrorDatabase"):
            setattr(mirror, k, getattr(FakeMirror, k))
        self.patches = [unittest.mock.patch.object(audio_corpus, "_playground", self.playground),
                        unittest.mock.patch.dict(sys.modules, {"bach_mcp.audio_processing.mirror": mirror}),
                        unittest.mock.patch.object(audio_corpus, "corpus", side_effect=audio_corpus.CorpusError("none")),
                        # no momentary sounds of Max's (test_reference_momentary has those): the mirror's path
                        unittest.mock.patch.object(ar, "_momentary_databases", return_value=[])]
        for p in self.patches:
            p.start()
        import bach_mcp.audio_processing as package
        self._had = getattr(package, "mirror", None)
        package.mirror = mirror

    def tearDown(self):
        import bach_mcp.audio_processing as package
        if self._had is None:
            delattr(package, "mirror")
        else:
            package.mirror = self._had
        for p in reversed(self.patches):
            p.stop()
        for m in self.made:
            m.unlink()
        shutil.rmtree(self.playground, ignore_errors=True)

    def single(self, name, x, sr=48000):
        buf = ShmBuffer.create(name, frames=len(x), channels=x.shape[1], sr=sr)
        buf.array[:] = x
        buf.touch()
        self.made.append(buf)
        return buf

    def group(self, name, sounds, sr=48000):
        poly = PShmBuffer.create(name)
        for x in sounds:
            poly.append(x, sr=sr)
        self.made.append(poly)
        return poly

    def test_one_sound(self):
        x = (np.random.default_rng(1).normal(0, 0.1, (4800, 2))).astype(np.float32)
        self.single(f"{TAG}a", x)
        ref = ar.reference(f"{TAG}a")
        self.assertFalse(ref.group)
        self.assertEqual(len(ref), 1)
        s = ref.sound(48000)
        np.testing.assert_allclose(s.samples, x)
        self.assertEqual(s.sources[0]["reference"], f"{TAG}a")
        self.assertNotIn("member", s.sources[0])
        self.assertEqual(ref.sound(24000).samples.shape[0], 2400, "at the rate asked for")

    def test_a_group_from_one(self):
        sounds = [np.full((100 * (k + 1), 1), k / 10, np.float32) for k in range(3)]
        self.group(f"{TAG}g", sounds)
        ref = ar.reference(f"{TAG}g")
        self.assertTrue(ref.group)
        self.assertEqual(len(ref), 3)
        self.assertEqual([len(s.samples) for s in ref.sounds()], [100, 200, 300])
        self.assertEqual(len(ref.first().samples), 100)
        self.assertEqual(len(ref.last().samples), 300)
        self.assertEqual(ref.sound(48000, 2).sources[0]["member"], 2)
        with self.assertRaises(ar.ReferenceError):
            ref.sound(48000, 4)

    def test_no_such_reference_says_which_there_are(self):
        ar.write_names(self.playground, ["pipo", "drums"])
        self.assertEqual(ar.names(), ["pipo", "drums"])
        with self.assertRaises(ar.ReferenceError) as said:
            ar.reference(f"{TAG}none")
        self.assertIn("pipo, drums", str(said.exception))

    def test_only_what_changed_is_analysed_again(self):
        sounds = [np.full((480, 1), 0.1 * (k + 1), np.float32) for k in range(3)]
        poly = self.group(f"{TAG}c", sounds)
        ref = ar.reference(f"{TAG}c")
        ref.analyse()
        first = FakeMirror.calls[-1]
        self.assertEqual([p for p, _ in first], [f"{TAG}c.1.wav", f"{TAG}c.2.wav", f"{TAG}c.3.wav"])
        for k in range(1, 4):
            self.assertTrue(os.path.isfile(os.path.join(ar.folder(f"{TAG}c"), f"{TAG}c.{k}.wav")))
        ref.analyse()
        self.assertEqual(len(FakeMirror.calls), 1, "nothing changed: the mirror is not asked again")
        poly[2].array[:] = 0.7
        poly[2].touch()
        ref.analyse()
        second = FakeMirror.calls[-1]
        self.assertEqual(first[0], second[0])
        self.assertEqual(first[2], second[2])
        self.assertNotEqual(first[1][1], second[1][1], "the changed sound has a new hash")
        with open(os.path.join(ar.folder(f"{TAG}c"), ar.STATE), encoding="utf-8") as f:
            self.assertEqual(len(json.load(f)["members"]), 3)

    def test_summaries_name_unreadable_references(self):
        text = ar.summaries([f"{TAG}gone"])
        self.assertTrue(text.startswith("REFERENCES"))
        self.assertIn(f"{TAG}gone: no reference", text)


if __name__ == "__main__":
    unittest.main()
