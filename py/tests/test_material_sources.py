"""Material from several databases: unit keys across databases (12, "freesound:12"), a role's search over
every allowed database ranked together (audio_corpus.find_all), a role's "from", and the instance's
use_only / material_exclude lists, use and database_mix (settings.py -> audio_corpus.set_scope)."""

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

import audio_compose  # noqa: E402
import audio_corpus  # noqa: E402
from bach_mcp.audio_processing.runner import _unit_word  # noqa: E402
from bach_mcp.audio_processing.settings import BufferSettings  # noqa: E402

SR = 48000
DOG, WIND, WATER, METAL = np.eye(4, dtype=np.float32)
WORDS = {"metal struck": METAL, "a dog": DOG, "an animal": (DOG + 0.9 * METAL) / np.linalg.norm(DOG + 0.9 * METAL)}


def make_db(path, sounds, folder):
    """A database of the given (name, CLAP vector) files: each a file unit and one event, CLAP "fake"."""
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE files(id INTEGER PRIMARY KEY, path TEXT UNIQUE NOT NULL, name TEXT, state TEXT, duration_ms REAL);
        CREATE TABLE units(id INTEGER PRIMARY KEY, file INTEGER, level TEXT, parent INTEGER, start_ms REAL, end_ms REAL,
                           duration_ms REAL, centroid_mean REAL, clap BLOB);
    """)
    db.execute("INSERT INTO meta VALUES ('settings', ?)", (json.dumps({"clap": "fake"}),))
    unit = 0
    os.makedirs(folder, exist_ok=True)
    for f, (name, vector) in enumerate(sounds, start=1):
        wav = os.path.join(folder, name)
        soundfile.write(wav, np.zeros((SR // 10, 1), dtype=np.float32), SR)
        db.execute("INSERT INTO files VALUES (?, ?, ?, 'ok', 100)", (f, wav, name))
        unit += 1
        db.execute("INSERT INTO units VALUES (?, ?, 'file', NULL, 0, 100, 100, ?, ?)",
                   (unit, f, 100.0 * f, np.asarray(vector, dtype="<f4").tobytes()))
        unit += 1
        db.execute("INSERT INTO units VALUES (?, ?, 'event', ?, 0, 100, 100, ?, NULL)", (unit, f, unit - 1, 100.0 * f))
    db.commit()
    db.close()
    return path


class MaterialSourcesTests(unittest.TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        os.makedirs(os.path.join(self.root, "databases"))
        self.main = make_db(os.path.join(self.root, "databases", "main.db"),
                            [("dog.wav", DOG), ("wind.wav", WIND), ("water.wav", WATER)], os.path.join(self.root, "mine"))
        self.fs = make_db(os.path.join(self.root, "databases", "freesound.db"),
                          [("1-metal.mp3", METAL), ("2-bark.mp3", 0.9 * DOG + 0.1 * WIND)],
                          os.path.join(self.root, "freesound", "previews"))
        saved = os.environ.get("BACHMCP_DATABASE")
        os.environ["BACHMCP_DATABASE"] = self.main
        self.addCleanup(lambda: os.environ.__setitem__("BACHMCP_DATABASE", saved) if saved is not None
                        else os.environ.pop("BACHMCP_DATABASE", None))
        real = audio_corpus.Corpus.text_embedding
        audio_corpus.Corpus.text_embedding = lambda self, text: WORDS.get(text, np.full(4, 0.5, dtype=np.float32))
        self.addCleanup(setattr, audio_corpus.Corpus, "text_embedding", real)
        self.addCleanup(self._close)
        self.scope()

    def _close(self):
        audio_corpus.set_scope(None)
        audio_compose.set_materials({})
        audio_compose.set_batch()
        for c in audio_corpus._open.values():
            c.close()
        audio_corpus._open.clear()

    def scope(self, **lists):
        audio_corpus.set_scope({"databases": {self.main: {"in": [], "out": []}}, "freesound": True,
                                "playground": self.root, **lists})

    def test_units_are_named_by_their_database(self):
        dog = audio_corpus.corpus().find(level="file", where={"name": "dog.wav"})[0]
        metal = audio_corpus.freesound().find(level="file", where={"name": "1-metal.mp3"})[0]
        self.assertEqual((dog.key, metal.key), (dog.id, f"freesound:{metal.id}"))
        self.assertEqual(audio_corpus.unit(metal.key).path, metal.path)
        self.assertEqual(audio_corpus.unit(dog.id).path, dog.path)
        self.assertEqual(metal.sound(SR).sources[0]["unit"], metal.key)          # what a manifest keeps
        self.assertEqual([c.name for c in audio_corpus.corpora()], ["main", "freesound"])
        self.assertEqual([c.name for c in audio_corpus.corpora(["freesound"])], ["freesound"])
        self.assertEqual([c.name for c in audio_corpus.corpora(["database"])], ["main"])
        with self.assertRaises(audio_corpus.CorpusError):
            audio_corpus.unit("elsewhere:3")

    def test_a_role_searches_both_ranked_together(self):
        audio_compose.set_materials({"hit": {"text": "metal struck", "level": "file", "limit": 5},
                                     "bark": {"text": "a dog", "level": "file", "limit": 2},
                                     "fs": {"text": "a dog", "level": "file", "from": ["freesound"]}})
        hit = audio_compose.candidates("hit")
        self.assertEqual(hit[0].name, "1-metal.mp3")                               # Freesound's, first
        self.assertEqual(len(hit), 5)
        self.assertEqual({u.corpus.name for u in hit}, {"main", "freesound"})
        bark = audio_compose.candidates("bark")
        self.assertEqual({u.name for u in bark}, {"dog.wav", "2-bark.mp3"})        # the two dogs, one of each
        self.assertTrue(all(u.corpus.name == "freesound" for u in audio_compose.candidates("fs")))
        picked = audio_compose.material({"seed": 3}, "hit", 5)
        self.assertEqual(len({u.key for u in picked}), 5)
        audio_compose.set_materials({"hit": {"text": "metal struck", "level": "file"}}, {"hit": ["freesound:1"]})
        self.assertEqual(audio_compose.material({}, "hit").name, "1-metal.mp3")    # a pin by its key

    def test_no_mix_the_best_ones_whatever_database(self):
        # his rule 2026-12-09: database_mix -1 -1 = every sound equally eligible, the best first
        audio_compose.set_materials({"any": {"text": "an animal", "level": "file", "limit": 5}})
        found = audio_compose.candidates("any")
        sims = [u.similarity for u in found]
        self.assertEqual(sims, sorted(sims, reverse=True), [(u.key, u.similarity) for u in found])
        every = audio_corpus.find_all(audio_corpus.corpora(), text="an animal", level="file", limit=50)
        best = sorted(every, key=lambda u: -u.similarity)[:2]
        self.assertEqual([u.key for u in audio_corpus.find_all(audio_corpus.corpora(), text="an animal", level="file",
                                                                limit=2)], [u.key for u in best])

    def test_database_mix_shares_what_a_run_places(self):
        roles = {"any": {"text": "an animal", "level": "file", "per_file": 1}}
        audio_compose.set_materials(roles)
        free = [u.corpus.name for u in audio_compose.material({"seed": 1}, "any", 4)]
        self.scope(mix=[["", 1.0], ["freesound", 0.0]])                          # all from the main database
        audio_compose.set_materials(roles)
        self.assertEqual({u.corpus.name for u in audio_compose.material({"seed": 1}, "any", 2)}, {"main"})
        audio_compose.set_materials(roles)   # a third: the main database has no more (its gate), so Freesound
        self.assertEqual([u.corpus.name for u in audio_compose.material({"seed": 1}, "any", 3)][2], "freesound")
        self.scope(mix=[["", 0.5], ["freesound", 0.5]])                          # half and half
        audio_compose.set_materials(roles)
        names = [u.corpus.name for u in audio_compose.material({"seed": 1}, "any", 4)]
        self.assertEqual(sorted(names), ["freesound", "freesound", "main", "main"])
        self.assertEqual(len(free), 4)
        self.scope(mix=[["", 0.0], ["freesound", 1.0]])   # best effort: Freesound has 2, the main database the rest
        audio_compose.set_materials(roles)
        names = [u.corpus.name for u in audio_compose.material({"seed": 1}, "any", 4)]
        self.assertEqual(names[:2], ["freesound", "freesound"])
        self.assertEqual(names.count("main"), 2)

    def test_database_mix_over_the_whole_run(self):
        self.scope(mix=[["", 0.5], ["freesound", 0.5]])
        audio_compose.set_materials({"dog": {"text": "a dog", "level": "file", "from": ["database"]},
                                     "other": {"text": "an animal", "level": "file"}})
        self.assertEqual(audio_compose.material({}, "dog").corpus.name, "main")   # only the main database here
        self.assertEqual(audio_compose.material({}, "other").corpus.name, "freesound")   # made up in the next role

    def test_use_is_always_placed(self):
        dog = os.path.join(self.root, "mine", "dog.wav")
        self.scope(place=[dog, os.path.join(self.root, "mine", "nowhere.wav")])
        open(os.path.join(self.root, "mine", "nowhere.wav"), "wb").close()
        audio_compose.set_materials({"hit": {"text": "metal struck", "level": "file"},
                                     "bark": {"text": "a dog", "level": "file"}})
        self.assertEqual(audio_compose.material({}, "hit").name, "1-metal.mp3")
        self.assertEqual(audio_compose.material({}, "bark").name, "dog.wav")      # placed in the role it fits
        notes = audio_compose.placed_notes()
        self.assertTrue(any("nowhere.wav" in n for n in notes))
        self.scope(place=["freesound:3"])   # a unit by key: the role whose words it is
        audio_compose.set_materials({"hit": {"text": "metal struck", "level": "file"},
                                     "bark": {"text": "a dog", "level": "file"}})
        self.assertEqual(audio_compose.material({}, "bark").name, "2-bark.mp3")
        self.assertEqual(audio_compose.placed_notes(), [])

    def test_a_batch_spreads_across_databases(self):
        audio_compose.set_materials({"hit": {"text": "metal struck", "level": "file", "limit": 5}})
        keys = []
        for option in (1, 2, 3):
            audio_compose.set_batch(option, 3, 1.0, 1)
            keys.append(audio_compose.material({"seed": 0, "variation": option}, "hit").key)
        self.assertEqual(len(set(keys)), 3)

    def test_a_batch_with_a_database_mix_keeps_each_option_s_own_unit(self):
        # 2026-12-09, metal2rain: database_mix 0.5 0.5 gave all 6 options the one main-database bell
        self.scope(mix=[["", 0.5], ["freesound", 0.5]])
        main = [u.key for u in audio_corpus.corpus().find(level="file")]
        for roles in ({"any": {"text": "an animal", "level": "file", "per_file": 1}},
                      {"any": {"text": "an animal", "level": "file", "units": [main[0], "freesound:1", "freesound:2"]}}):
            audio_compose.set_materials(roles)
            keys = []
            for option in (1, 2, 3, 4):
                audio_compose.set_batch(option, 4, 1.0, 1)
                audio_compose.set_materials(roles)   # a new run: what the last option took is forgotten
                keys.append(audio_compose.material({"seed": 0, "variation": option}, "any").key)
            names = [audio_corpus.source_of(k) for k in keys]
            self.assertGreaterEqual(len(set(keys)), 3, keys)                   # their own units, not one for all
            self.assertTrue(any(n == self.main for n in names) and any(n != self.main for n in names), keys)

    def test_use_and_exclude_lists(self):
        audio_compose.set_materials({"any": {"level": "file", "limit": 10}, "hit": {"text": "metal struck", "level": "file"}})
        metal = audio_corpus.freesound().find(level="file", where={"name": "1-metal.mp3"})[0]
        self.scope(exclude=[metal.key])
        self.assertNotIn("1-metal.mp3", [u.name for u in audio_compose.candidates("any")])
        self.assertNotIn("1-metal.mp3", [u.name for u in audio_compose.candidates("hit")])
        self.scope(exclude=[os.path.join(self.root, "mine")])                       # a folder: every file under it
        self.assertEqual({u.corpus.name for u in audio_compose.candidates("any")}, {"freesound"})
        self.scope(use=[metal.key, 1])                                              # 1: main's dog file unit
        self.assertEqual(sorted(u.name for u in audio_compose.candidates("any")), ["1-metal.mp3", "dog.wav"])
        events = audio_corpus.corpus().find(level="event", limit=10)
        self.assertEqual([u.name for u in events], ["dog.wav"])                    # a file unit is its whole file
        self.scope(use=["freesound:" + str(metal.id)])
        self.assertEqual(audio_corpus.corpus().find(level="file"), [])            # a use list naming nothing here
        audio_compose.set_materials({"hit": {"level": "file"}}, {"hit": [2]})
        self.assertEqual(audio_compose.material({}, "hit").id, 2)                  # a pin, whatever the lists


class NegativeTests(MaterialSourcesTests):
    """The negative prompt in searches by words: the instance's (scope "negative") and a role's "not"."""

    def test_the_negative_ranks_away(self):
        c = audio_corpus.corpus()
        dog = c.find("an animal", level="file", limit=1)[0]
        self.assertEqual(dog.name, "dog.wav")
        self.scope(negative="a dog")
        self.assertEqual(audio_corpus.negative(), ["a dog"])
        after = {u.name: u.similarity for u in c.find("an animal", level="file", limit=3)}
        self.assertLess(after["dog.wav"], dog.similarity - 0.5)                    # its match to "a dog" taken off
        audio_compose.set_materials({"animal": {"text": "an animal", "level": "file", "limit": 5}})
        both = [u.name for u in audio_compose.candidates("animal")]
        self.assertEqual(both[0], "1-metal.mp3")                                   # across both databases too
        self.assertGreater(both.index("2-bark.mp3"), both.index("1-metal.mp3"))
        self.scope()
        audio_compose.set_materials({"animal": {"text": "an animal", "level": "file", "limit": 5, "not": "a dog"}})
        self.assertEqual(audio_compose.candidates("animal")[0].name, "1-metal.mp3")   # a role's own "not"

    test_units_are_named_by_their_database = test_a_role_searches_both_ranked_together = None
    test_a_batch_spreads_across_databases = test_use_and_exclude_lists = None


class SettingTests(unittest.TestCase):

    def test_negative_prompt(self):
        from bach_mcp.tools.buffer_process_tools import negative_calls
        s = BufferSettings()
        self.assertIsNone(s.set("negative_prompt", ["delay,", "music;", "a", "dog", "barking"]))
        self.assertEqual(s.negative_terms(), ["delay", "music", "a dog barking"])
        self.assertEqual(s.scope()["negative"], "delay, music, a dog barking")
        block = s.prompt_block()
        self.assertIn("does NOT want: delay; music; a dog barking", block)
        self.assertIn("audio_treat.stutter", block)                                # what makes a delay
        code = "# x\nimport audio_treat as at\nfrom pedalboard import Delay\ndef process(x, sr, p):\n    return at.fx(x, sr, Delay(0.3))\n"
        notes = negative_calls(code, s)
        self.assertEqual(len(notes), 1)
        self.assertIn("Delay (line 5)", notes[0])
        self.assertEqual(negative_calls(code.replace("Delay(0.3)", "x"), s), [])
        self.assertIsNone(s.set("negative_prompt", ["none"]))
        self.assertEqual((s.negative, s.prompt_block()), ("", BufferSettings().prompt_block()))

    def test_the_listen_line(self):
        from bach_mcp.audio_processing.worker import effect_terms, effects_heard, negative_line, negative_match
        self.assertIn("the result has delay", negative_line(None, {"delay": (True, "[delay heard, probability] 0.9")}))
        self.assertEqual(negative_line(None, None), "")
        self.assertEqual(effect_terms("delay, chorus, music, compressed, reversed, pitched"),
                         {"delay": "delay", "chorus": "", "compressed": "", "reversed": "reverse", "pitched": ""})
        self.assertIsNone(negative_match(np.zeros(100, np.float32), 16000, "delay, chorus", {}))   # effects: never CLAP
        x = np.random.default_rng(0).standard_normal(16000).astype(np.float32) * 0.1
        heard = effects_heard(x, 16000, "chorus, a dog", {})
        self.assertEqual(list(heard), ["chorus"])
        self.assertIn("not measured", heard["chorus"][1])

    def test_lists(self):
        s = BufferSettings()
        here = os.path.dirname(os.path.abspath(__file__))
        self.assertIsNone(s.set("material_exclude", ["freesound:12", "7", here]))
        self.assertEqual(s.avoid, ["freesound:12", 7, here])
        self.assertIsNone(s.set("material_exclude", ["add", "9", "7"]))
        self.assertIsNone(s.set("material_exclude", ["remove", "freesound:12"]))
        self.assertEqual(s.avoid, [7, here, 9])
        self.assertIn("no unit or file", s.set("material_exclude", ["add", "/no/where"]))
        self.assertEqual(s.avoid, [7, here, 9])                                    # a refusal changes nothing
        self.assertIsNone(s.set("use_only", ["freesound:3", here]))   # units and paths, one list
        self.assertEqual((s.scope()["use"], s.scope()["only"]), (["freesound:3"], [here]))
        self.assertEqual(BufferSettings.from_dict(s.as_dict()), s)
        self.assertEqual(BufferSettings.from_dict({"material_use": [5]}).use, [5])   # an older instance's
        self.assertIsNone(s.set("use_only", ["remove", "freesound:3"]))
        self.assertEqual((s.use, s.only), ([], [here]))
        self.assertEqual(s.scope()["exclude"], [7, here, 9])
        self.assertIn("never draw these", s.prompt_block())
        self.assertIsNone(s.set("material_exclude", ["none"]))
        self.assertEqual(s.avoid, [])

    def test_database_mix_setting(self):
        s = BufferSettings()
        self.assertIsNone(s.set("database_mix", ["0.5", "0.5", "0.3"]))
        self.assertEqual(s.mix_by_source(), [["", 0.5], ["freesound", 0.5]])      # one past the databases: ignored
        self.assertIsNone(s.set("soundfile_sources", ["database"]))
        self.assertEqual(s.mix_by_source(), [])                                   # one database: nothing
        self.assertIsNone(s.set("soundfile_sources", ["database", "freesound"]))
        self.assertIsNone(s.set("database_mix", ["0.7"]))
        self.assertEqual(s.scope()["mix"], [["", 0.7], ["freesound", -1.0]])      # missing: -1
        self.assertIn("database_mix", s.prompt_block())
        self.assertIsNotNone(s.set("database_mix", ["2"]))
        self.assertIsNotNone(s.set("database_mix", ["half"]))
        self.assertIsNone(s.set("database_mix", ["-1", "-1"]))
        self.assertEqual((s.mix, s.mix_by_source()), ([], []))                    # -1 -1: the default
        self.assertIsNone(s.set("use", [HERE]))
        self.assertEqual(s.scope()["place"], [HERE])
        self.assertEqual(BufferSettings.from_dict(s.as_dict()), s)

    def test_a_unit_word_from_max(self):
        self.assertEqual((_unit_word("12"), _unit_word(12.0), _unit_word("freesound:4")), (12, 12, "freesound:4"))
        for bad in ("Macintosh HD:/x", "freesound:", "x"):
            with self.assertRaises(ValueError):
                _unit_word(bad)


if __name__ == "__main__":
    unittest.main()
