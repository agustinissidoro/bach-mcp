"""Tests for a buffer instance's settings (audio_processing/settings.py): soundfile_sources, fx,
fx_exclude, variations; the check, the prompt, the freesound refusal and the runs they shape.
Run: python -m unittest discover -s py/tests"""

import os
os.environ.setdefault("BACH_MCP_OUTPUT_LUFS", "off")   # exact samples here; the output loudness: test_engines.OutputLevelTest
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bach_mcp", "audio_processing", "library"))

from test_buffer_process import RunnerTests, shm_name  # noqa: E402
from bach_mcp.audio_processing.settings import DEFAULT_DB, BufferSettings, treatments  # noqa: E402
from bach_mcp.bridge.protocol import words  # noqa: E402
from bach_mcp.tools.buffer_process_tools import static_check  # noqa: E402
from bach_mcp.utilities.shmbuffer import NoShmBuffer, PShmBuffer  # noqa: E402

TREAT = """# Stretches it.
import audio_treat as at

def process(x, sr, p):
    return at.reverse(at.stretch(x, sr, 2.0))
"""
CORPUS = """# From the database.
import audio_corpus

def process(x, sr, p):
    return audio_corpus.corpus().find(text="bell")
"""
VARIES = """# Level by variation.
def process(x, sr, p):
    return x * 0 + 0.1 * p.get("variation", 1)
"""
LOUDER = """# Noise, louder in each option.
import numpy as np

def process(x, sr, p):
    v = p.get("variation", 1)
    return (np.random.default_rng(v).uniform(-1, 1, (len(x), 1)) * 0.05 * v).astype(np.float32)
"""


def no_level_match(test):
    """Options as the recipe made them (BACH_MCP_LEVEL_MATCH=0, read by the worker): for tests that tell
    the options apart by their values."""
    patch = mock.patch.dict(os.environ, {"BACH_MCP_LEVEL_MATCH": "0"})
    patch.start()
    test.addCleanup(patch.stop)


class SettingTests(unittest.TestCase):
    def test_defaults_say_nothing(self):
        s = BufferSettings()
        self.assertEqual(s.prompt_block(), "")
        self.assertEqual(s.refused_fx(), frozenset())
        self.assertIn("granulate", treatments())

    def test_sources(self):
        s = BufferSettings()
        here = os.path.dirname(os.path.abspath(__file__))
        self.assertIsNone(s.set("soundfile_sources", ["freesound", here]))
        self.assertEqual((s.database, s.freesound, s.paths()), (False, True, [here]))
        self.assertIn("Freesound", s.prompt_block())
        self.assertIn("no such", s.set("soundfile_sources", ["/no/where"]))
        self.assertTrue(s.freesound)  # a refusal changes nothing
        self.assertIsNone(s.set("soundfile_sources", ["none"]))
        self.assertIn("none, only x", s.prompt_block())

    def test_fx(self):
        s = BufferSettings()
        self.assertIsNone(s.set("fx", ["stretch", "reverse", "pitch"]))
        self.assertIsNone(s.set("fx_exclude", ["pitch"]))
        self.assertNotIn("stretch", s.refused_fx())
        self.assertIn("pitch", s.refused_fx())
        self.assertIn("granulate", s.refused_fx())
        self.assertIn("not in audio_treat", s.set("fx", ["chorus"]))
        self.assertIsNone(s.set("fx", ["all"]))
        self.assertEqual(s.refused_fx(), frozenset({"pitch"}))

    def test_variations(self):
        s = BufferSettings()
        self.assertIsNone(s.set("variations", ["4"]))
        self.assertIn("Each run makes 4 options", s.prompt_block())
        self.assertIn("variety 1 of 1", s.prompt_block())
        self.assertIsNotNone(s.set("variations", ["0"]))
        self.assertIsNone(s.set("variety", ["0"]))
        self.assertIn("the same units, only the chances differ", s.prompt_block())
        self.assertIsNotNone(s.set("variety", ["1.5"]))
        self.assertIsNone(s.set("variations", ["1"]))
        self.assertIn("one sound, no options", s.prompt_block())
        self.assertIsNotNone(s.set("colour", ["red"]))

    def test_plans(self):
        s = BufferSettings()
        self.assertEqual(s.plans, 1)
        self.assertIsNone(s.set("variations", ["5"]))   # the default 6 alone says nothing: the skill has it
        self.assertEqual(s.plans_wanted(), 0)
        self.assertIn("Write NO plans", s.prompt_block())
        self.assertNotIn("Write exactly", s.prompt_block())
        self.assertIsNone(s.set("plans", ["3"]))
        self.assertEqual(s.plans_wanted(), 3)
        self.assertIn("Write exactly 3 plans", s.prompt_block())
        self.assertIsNone(s.set("plans", ["12"]))
        self.assertEqual(s.plans_wanted(), 5)   # at most variations
        self.assertIsNone(s.set("variations", ["1"]))
        self.assertEqual(s.plans_wanted(), 0)
        self.assertIsNotNone(s.set("plans", ["0"]))
        self.assertIsNotNone(s.set("plans", ["13"]))
        self.assertEqual(BufferSettings.from_dict(s.as_dict()).plans, 12)

    def test_freesound_candidates(self):
        s = BufferSettings()
        self.assertEqual(s.freesound_candidates, 15)
        self.assertIsNone(s.set("freesound_candidates", ["40"]))
        self.assertEqual(s.freesound_candidates, 40)
        self.assertIsNotNone(s.set("freesound_candidates", ["0"]))
        self.assertIsNotNone(s.set("freesound_candidates", ["151"]))
        self.assertIsNotNone(s.set("freesound_candidates", ["many"]))
        self.assertEqual(s.freesound_candidates, 40)   # a refusal changes nothing

    def test_published_by_the_runner_they_come_back_the_same(self):
        from bach_mcp.audio_processing.settings import publish_settings, read_memories, read_settings, retire_settings
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        self.addCleanup(retire_settings, root, "amp")
        here = os.path.dirname(os.path.abspath(__file__))
        s = BufferSettings()
        for key, words_ in (("soundfile_sources", ["database", "freesound", here]), ("fx_exclude", ["stretch"]),
                            ("variations", ["3"]), ("variety", ["0.5"]), ("freesound_candidates", ["40"]),
                            ("use_only", ["12", "freesound:4"]), ("use", ["12"]), ("database_mix", ["0.5", "-1"]), ("negative_prompt", ["delay,", "music"]),
                            ("style_reference", ["Otherworld"])):
            self.assertIsNone(s.set(key, words_))
        self.assertEqual(read_settings(root, "amp"), BufferSettings())   # no runner yet: the defaults
        publish_settings(root, "amp", s, {"source": "amp-in", "target": "amp"})
        back = read_settings(root, "amp")
        self.assertEqual(back, s)
        self.assertEqual(back.prompt_block(), s.prompt_block())
        self.assertEqual(read_memories(root, "amp"), {"source": "amp-in", "target": "amp"})
        s.set("fx", ["stretch", "pitch"])                                  # a set of fx, not all
        publish_settings(root, "amp", s)
        self.assertEqual(read_settings(root, "amp").fx, frozenset({"stretch", "pitch"}))
        self.assertEqual(os.listdir(root), [])                             # nothing on disk
        retire_settings(root, "amp")
        self.assertEqual(read_settings(root, "amp"), BufferSettings())


class DatabaseSourceTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        os.makedirs(os.path.join(self.root, "databases"))
        self.mine = os.path.join(self.root, "databases", "mine.db")
        self.other = os.path.join(self.root, "other.db")
        for p in (self.mine, self.other):
            open(p, "w").close()

    def test_by_name_by_path_and_folders(self):
        s = BufferSettings()
        self.assertIsNone(s.set("soundfile_sources", ["mine.db/perc", self.other, "database"], self.root))
        self.assertIsNone(s.set("soundfile_sources_exclude", ["database", f"{self.other}/takes/bad", "freesound"],
                                self.root))
        self.assertEqual(s.databases(), {self.mine: {"in": ["perc"], "out": []},
                                         self.other: {"in": [], "out": ["takes/bad"]}})
        self.assertFalse(s.freesound)
        block = s.prompt_block()
        self.assertIn("only the sounds under perc", block)
        self.assertIn("not those under takes/bad", block)
        self.assertIn("no database nope.db", s.set("soundfile_sources", ["nope.db"], self.root))
        maxed = BufferSettings()                                   # Max's paths ("Macintosh HD:/..."), read as paths
        self.assertIsNone(maxed.set("soundfile_sources", ["Macintosh HD:" + self.other, "Macintosh HD:" + self.root]))
        self.assertEqual((list(maxed.databases()), maxed.paths()), ([self.other], [self.root]))
        open(os.path.join(self.root, "cwd.db"), "w").close()       # a name is never looked for beside the playground
        self.assertIn("no database cwd.db", s.set("soundfile_sources", ["cwd.db"], self.root))
        self.assertIsNone(s.set("soundfile_sources_exclude", ["none"]))
        self.assertIn(DEFAULT_DB, s.databases())

    def test_corpus_scope(self):
        import audio_corpus
        self.addCleanup(audio_corpus.set_scope, None)
        audio_corpus.set_scope({"databases": {self.other: {"in": [], "out": []}}})
        with self.assertRaises(audio_corpus.CorpusError) as caught:
            audio_corpus.corpus(self.mine)
        self.assertIn("soundfile_sources", str(caught.exception))
        audio_corpus.set_scope({"databases": {}})
        with self.assertRaises(audio_corpus.CorpusError):
            audio_corpus.corpus()


class CheckTests(unittest.TestCase):
    def test_excluded_fx_and_database(self):
        s = BufferSettings()
        self.assertTrue(static_check(TREAT, set(), s)["ok"])
        s.set("fx_exclude", ["stretch"])
        found = static_check(TREAT, set(), s)
        self.assertFalse(found["ok"])
        self.assertIn("stretch", found["error"])
        self.assertEqual(found["line"], 5)
        self.assertTrue(static_check(CORPUS, set(), s)["ok"])
        s.set("soundfile_sources", ["freesound"])
        self.assertIn("soundfile_sources", static_check(CORPUS, set(), s)["error"])
        self.assertIn("excluded", static_check("# x\nfrom audio_treat import stretch\ndef process(x, sr, p):\n    return x\n",
                                               set(), s)["error"])

    def test_variation_may_always_be_read(self):
        self.assertTrue(static_check(VARIES, set())["ok"])


class VariationRunTests(RunnerTests):
    def pshm_target(self):
        target = shm_name()

        def gone():
            try:
                poly = PShmBuffer(target)
                for m in poly:
                    m.unlink()
                poly.unlink()
            except (NoShmBuffer, AttributeError):
                pass
        self.addCleanup(gone)
        return target

    def test_options_are_heard_at_one_loudness(self):
        source, buf = self.memory(frames=4800, channels=1)
        target = self.pshm_target()
        self.write("loud", LOUDER, {})
        self.runner.set_source("loud", source)
        self.runner.set_target("loud", target)
        self.assertIsNone(self.runner.set_setting("loud", "variations", ["3"]))
        self.assertIsNone(self.runner.set_setting("loud", "explore", ["1"]))   # options 1..3 in order
        one = mock.patch.dict(os.environ, {"BACH_MCP_WORKERS": "1"})
        one.start()
        self.addCleanup(one.stop)
        self.runner.run("loud")
        self.assertEqual(words(self.wait())[:2], ["loud", "processed"], self.said)
        poly = PShmBuffer(target)
        rms = [20 * np.log10(np.sqrt(np.mean(poly[n].array.astype(np.float64) ** 2))) for n in (1, 2, 3)]
        self.assertAlmostEqual(rms[0], 20 * np.log10(0.05 / np.sqrt(3)), delta=0.3)   # option 1 as made
        self.assertLess(max(rms) - min(rms), 0.5)                                      # the others brought to it
        self.assertLessEqual(max(float(np.max(np.abs(poly[n].array))) for n in (1, 2, 3)), 10 ** (-1 / 20) + 1e-6)

    def test_variations_go_into_a_pshmbuffer(self):
        no_level_match(self)
        source, buf = self.memory(frames=100, channels=1)
        target = self.pshm_target()
        self.write("var", VARIES, {})
        self.runner.set_source("var", source)
        self.runner.set_target("var", target)
        self.assertIsNone(self.runner.set_setting("var", "variations", ["3"]))
        self.assertIsNone(self.runner.set_setting("var", "explore", ["1"]))   # options 1..3 in order
        one = mock.patch.dict(os.environ, {"BACH_MCP_WORKERS": "1"})
        one.start()
        self.addCleanup(one.stop)
        self.runner.run("var")
        last = self.wait()
        self.assertEqual(words(last)[:2], ["var", "processed"], self.said)
        self.assertIn("var processed_variations 3", self.said)
        poly = PShmBuffer(target)
        self.assertEqual(len(poly), 3)
        self.assertAlmostEqual(float(poly[3].array[0, 0]), 0.3, places=5)

        self.runner.set_setting("var", "variations", ["2"])  # fewer: the pshmbuffer shrinks
        self.runner.run("var")
        self.wait()
        self.assertEqual(len(PShmBuffer(target)), 2)


class ListRunTests(RunnerTests):
    def test_lists_are_saved_with_the_recipe(self):
        import json
        from bach_mcp.tools.buffer_process_tools import _kept
        self.write("lists", VARIES, {})
        panel = os.path.join(self.root, "recipes", "lists.json")
        self.assertTrue(self.runner.load("lists")["ok"])
        self.assertIsNone(self.runner.set_setting("lists", "material_exclude", ["freesound:12", "7"]))
        self.assertIsNone(self.runner.set_setting("lists", "use_only", ["3"]))   # the instance's, not the recipe's
        with open(panel, encoding="utf-8") as f:
            about = json.load(f)
        self.assertEqual(about["material_lists"], {"exclude": ["freesound:12", 7]})
        self.assertIsNone(self.runner.set_setting("lists", "negative_prompt", ["delay,", "music"]))
        with open(panel, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["negative_prompt"], "delay, music")
        self.assertIn("params", about)                                      # the rest of the .json stays
        self.assertEqual(_kept(panel, {})["material_lists"], about["material_lists"])   # a new version keeps them
        self.runner.settings("lists").avoid = []   # a restart
        self.assertTrue(self.runner.load("lists")["ok"])
        self.runner.settings("lists").negative = ""
        self.assertTrue(self.runner.load("lists")["ok"])
        self.assertEqual((self.runner.settings("lists").use, self.runner.settings("lists").avoid,
                          self.runner.settings("lists").negative), ([3], ["freesound:12", 7], "delay, music"))   # use_only kept
        self.assertIsNone(self.runner.set_setting("lists", "style_reference", ["Otherworld", "12"]))
        with open(panel, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["style_reference"], ["Otherworld", 12])
        self.runner.settings("lists").reference = []
        self.assertTrue(self.runner.load("lists")["ok"])
        self.assertEqual(self.runner.settings("lists").reference, ["Otherworld", 12])
        self.runner.set_setting("lists", "style_reference", ["none"])
        self.runner.set_setting("lists", "negative_prompt", ["none"])
        self.runner.set_setting("lists", "use_only", ["none"])
        self.runner.set_setting("lists", "material_exclude", ["none"])
        with open(panel, encoding="utf-8") as f:
            self.assertNotIn("material_lists", json.load(f))                # empty: the key goes


del RunnerTests  # run once, in its own module

if __name__ == "__main__":
    unittest.main()
