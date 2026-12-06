"""The skill built from a playground's files (prompt/skills.py): profiles, extra skills, markers.
Run: python -m unittest discover -s py/tests"""

import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from bach_mcp.prompt.skill import SKILL_PATH, closed, load_skill, read_skill, skill_for  # noqa: E402
from bach_mcp.prompt.skills import COMPILED, SkillError, build, compile_skill, read_compiled  # noqa: E402
from bach_mcp.tools import playground  # noqa: E402
from bach_mcp.tools.playground import prepare  # noqa: E402


class SkillsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        self.pg = prepare(os.path.join(folder, "pg"))

    def skill(self, name, text):
        with open(os.path.join(self.pg, "context", "skills", name + ".md"), "w", encoding="utf-8") as f:
            f.write(text)

    def profile(self, name, data):
        with open(os.path.join(self.pg, "context", "profiles", name + ".json"), "w", encoding="utf-8") as f:
            json.dump(data, f)

    def test_core_alone_is_the_built_in_skill(self):
        self.profile("default", {"skills": ["core-algorithmic"]})
        compiled = build(self.pg, "default")
        self.assertEqual([name for name, _ in compiled.used], ["core-algorithmic"])
        self.assertEqual(compiled.warnings, [])
        for mode in (None, "score", "algo"):
            for verbose in (True, False):
                self.assertEqual(skill_for(compiled.text, mode, verbose), load_skill(mode, verbose=verbose))

    def test_profile_then_skills_each_once(self):
        self.skill("electronic", "Think in sound objects.")
        self.skill("analysis", "Analyse first.")
        self.profile("electro", {"skills": ["core-algorithmic", "electronic.md"]})
        compiled = compile_skill(self.pg, "electro.json", ["analysis", "electronic"])
        self.assertEqual([name for name, _ in compiled.used], ["core-algorithmic", "electronic", "analysis"])
        self.assertEqual(compiled.warnings, ["skill electronic is chosen twice: used once"])
        self.assertLess(compiled.text.index("sound objects"), compiled.text.index("Analyse first"))

    def test_skills_alone_and_no_core(self):
        self.skill("analysis", "Analyse first.")
        compiled = compile_skill(self.pg, "", ["analysis"])
        self.assertIn("no core skill", compiled.warnings[0])
        self.assertEqual(skill_for(compiled.text).strip(), "Analyse first.")

    def test_nothing_or_missing_files_are_errors(self):
        with self.assertRaisesRegex(SkillError, "no skills chosen"):
            compile_skill(self.pg)
        with self.assertRaisesRegex(SkillError, "no profile nope"):
            compile_skill(self.pg, "nope")
        with self.assertRaisesRegex(SkillError, "no skill nope"):
            compile_skill(self.pg, "", ["core-algorithmic", "nope"])
        with self.assertRaisesRegex(SkillError, "not a name"):
            compile_skill(self.pg, "", ["../core-algorithmic"])
        self.profile("bad", ["core-algorithmic"])
        with self.assertRaisesRegex(SkillError, "expected"):
            compile_skill(self.pg, "bad")

    def test_a_marker_never_runs_into_the_next_file(self):
        self.skill("a", "For all.\n<!-- score -->\nScore only.\n<!-- verbose -->\nTalk a lot.")
        self.skill("b", "Also for all.")
        text = compile_skill(self.pg, "", ["a", "b"]).text
        self.assertIn("Also for all.", skill_for(text, "algo", verbose=False))
        self.assertNotIn("Score only.", skill_for(text, "algo"))
        self.assertNotIn("Talk a lot.", skill_for(text, "score", verbose=False))

    def test_markers_open_and_close(self):
        text = ("All.\n<!-- score -->\nScore.\n<!-- /score -->\nAll again.\n"
                "<!-- algo -->\nAlgo.\n<!-- transformer selector -->\nReads a score.\n"
                "<!-- /transformer selector -->\nAlgo again.\n<!-- /algo -->\nEnd.\n<!-- /score -->\n")
        self.assertEqual(skill_for(text, instance_type="score"), "All.\nScore.\nAll again.\nEnd.\n")
        self.assertEqual(skill_for(text, instance_type="generator"), "All.\nAll again.\nAlgo.\nAlgo again.\nEnd.\n")
        self.assertEqual(skill_for(text, instance_type="selector"),
                         "All.\nAll again.\nAlgo.\nReads a score.\nAlgo again.\nEnd.\n")

    def test_the_older_style_still_reads(self):
        text = "All.\n<!-- algo -->\nAlgo.\n<!-- score -->\nScore.\n<!-- both -->\nAll again.\n"
        self.assertEqual(skill_for(text, "algo"), "All.\nAlgo.\nAll again.\n")
        self.assertEqual(skill_for(text, "score"), "All.\nScore.\nAll again.\n")

    def test_what_a_file_leaves_open_is_closed_at_its_end(self):
        self.assertEqual(closed("A\n<!-- algo -->\nB\n<!-- transformer -->\nC\n<!-- verbose -->\nD\n"),
                         "A\n<!-- algo -->\nB\n<!-- transformer -->\nC\n<!-- verbose -->\nD\n"
                         "<!-- /verbose -->\n<!-- /transformer -->\n<!-- /algo -->\n")
        self.assertEqual(closed("A\n<!-- score -->\nB\n<!-- /score -->\n"), "A\n<!-- score -->\nB\n<!-- /score -->\n")

    def test_the_shipped_skill_closes_what_it_opens(self):
        self.assertEqual(closed(read_skill(SKILL_PATH)), read_skill(SKILL_PATH))
        self.assertNotIn("<!-- both -->", read_skill(SKILL_PATH))

    def test_compiled_file_has_a_header_the_model_never_reads(self):
        self.skill("analysis", "Analyse first.")
        build(self.pg, "", ["core-algorithmic", "analysis"])
        with open(os.path.join(self.pg, COMPILED), encoding="utf-8") as f:
            written = f.read()
        self.assertTrue(written.startswith("<!-- compiled"))
        self.assertIn("analysis", written.split("-->")[0])
        self.assertFalse(read_compiled(self.pg).startswith("<!-- compiled"))
        self.assertTrue(skill_for(read_compiled(self.pg)).startswith(skill_for(read_skill(SKILL_PATH)).strip()))


class CopiedSkillsTest(unittest.TestCase):
    """The playground's copies of the package skills follow the package until the user edits them."""

    def setUp(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        self.shipped = {}
        for attr in ("SKILL_PATH", "GEN_SKILL_PATH", "QUANTIZER_SKILL_PATH"):
            path = os.path.join(folder, attr + ".md")
            self.ship(path, f"{attr} v1")
            self.shipped[attr] = path
            patcher = mock.patch.object(playground, attr, path)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.root = os.path.join(folder, "pg")
        self.core = os.path.join(self.root, playground.CORE)

    @staticmethod
    def ship(path, text):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, path=None):
        with open(path or self.core, encoding="utf-8") as f:
            return f.read()

    def test_an_unedited_copy_follows_the_package(self):
        prepare(self.root)
        self.assertEqual(self.read(), "SKILL_PATH v1")
        self.ship(self.shipped["SKILL_PATH"], "SKILL_PATH v2")
        prepare(self.root)
        self.assertEqual(self.read(), "SKILL_PATH v2")
        self.assertEqual(self.read(os.path.join(self.root, playground.QUANTIZER)), "QUANTIZER_SKILL_PATH v1")

    def test_an_edited_copy_is_the_users(self):
        prepare(self.root)
        self.ship(self.core, "MINE")
        self.ship(self.shipped["SKILL_PATH"], "SKILL_PATH v2")
        prepare(self.root)
        self.assertEqual(self.read(), "MINE")
        os.remove(self.core)  # deleting it brings back the package's
        prepare(self.root)
        self.assertEqual(self.read(), "SKILL_PATH v2")
        self.ship(self.shipped["SKILL_PATH"], "SKILL_PATH v3")
        prepare(self.root)
        self.assertEqual(self.read(), "SKILL_PATH v3")

    def test_a_copy_made_before_the_record(self):
        prepare(self.root)
        os.remove(os.path.join(self.root, playground.COPIED))
        self.ship(self.shipped["SKILL_PATH"], "SKILL_PATH v2")
        prepare(self.root)
        self.assertEqual(self.read(), "SKILL_PATH v1")  # cannot tell whether it was edited: left alone
        self.ship(self.core, "SKILL_PATH v2")  # once it equals the package's, it is recorded
        prepare(self.root)
        self.ship(self.shipped["SKILL_PATH"], "SKILL_PATH v3")
        prepare(self.root)
        self.assertEqual(self.read(), "SKILL_PATH v3")


class ContextLayoutTest(unittest.TestCase):
    """context/: skills, docs and profiles, each recursive; the old layout moved in once."""

    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.root = os.path.join(self.folder, "pg")

    def write(self, rel, text):
        path = os.path.join(self.root, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def test_skills_and_profiles_in_subfolders(self):
        prepare(self.root)
        self.write("context/skills/extras/noteheads.md", "NOTEHEADS")
        self.write("context/profiles/mine/deep.json", json.dumps({"skills": ["core-algorithmic", "noteheads"],
                                                                  "docs": ["instruments/strings"]}))
        compiled = compile_skill(self.root, "deep", ["extras/noteheads"])
        self.assertEqual([n for n, _ in compiled.used], ["core-algorithmic", "noteheads"])
        self.assertEqual(compiled.docs, ["instruments/strings"])
        self.write("context/skills/other/noteheads.md", "TWICE")
        with self.assertRaisesRegex(SkillError, "several folders"):
            compile_skill(self.root, "", ["core-algorithmic", "noteheads"])
        self.assertIn("TWICE", compile_skill(self.root, "", ["core-algorithmic", "other/noteheads"]).text)
        with self.assertRaisesRegex(SkillError, "not a name"):
            compile_skill(self.root, "", ["../secret"])

    def test_a_profile_without_docs_reads_none_and_skills_alone_have_no_profile(self):
        prepare(self.root)
        self.assertEqual(compile_skill(self.root, "minimal-algorithmic-composer").docs, ["instruments"])
        self.assertEqual(compile_skill(self.root, "minimal-sound-designer").docs, [])
        self.assertIsNone(compile_skill(self.root, "", ["core-algorithmic"]).docs)
        self.write("context/profiles/bad.json", json.dumps({"skills": ["core-algorithmic"], "docs": "instruments"}))
        with self.assertRaisesRegex(SkillError, "list of folders"):
            compile_skill(self.root, "bad")

    def test_the_docs_are_copied_and_gated_by_folder(self):
        from bach_mcp.prompt.docs import DocLibrary
        prepare(self.root)
        docs = os.path.join(self.root, "context", "docs")
        self.assertTrue(os.path.isfile(os.path.join(docs, "instruments", "strings", "violin.md")))
        self.write("context/docs/materials/_family.md", "---\naliases: []\n---\n# Materials")
        self.write("context/docs/materials/metal/bells.md", "---\naliases: [bell, bells]\n---\n# Bells")
        both = "a violin and a bell"
        self.assertEqual([d.key for d in DocLibrary(docs, ["materials"]).find(both)],
                         ["materials/_family", "materials/metal/bells"])
        self.assertEqual([d.key for d in DocLibrary(docs, ["instruments"]).find(both)],
                         ["instruments/strings/_family", "instruments/strings/violin"])
        self.assertEqual(DocLibrary(docs, []).find(both), [])

    def test_the_old_layout_is_moved_in_once(self):
        self.write("skills/core-algorithmic.md", "MINE")
        self.write("skills/my-own.md", "OWN")
        self.write("skills/.compiled.md", "old build")
        self.write("skills/.compiled/scales1.md", "old build")
        self.write("skills/profiles/minimal-algorithmic-composer.json", json.dumps({"skills": ["core-algorithmic"]}))
        self.write("skills/profiles/mine.json", json.dumps({"skills": ["my-own"]}))
        self.write("skills/.copied.json", json.dumps({"core-algorithmic.md": "not the hash of MINE"}))
        prepare(self.root)
        self.assertFalse(os.path.exists(os.path.join(self.root, "skills")))
        ctx = os.path.join(self.root, "context")
        with open(os.path.join(ctx, "skills", "core-algorithmic.md"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "MINE")  # edited: still theirs after the move
        self.assertTrue(os.path.isfile(os.path.join(ctx, "skills", "my-own.md")))
        self.assertTrue(os.path.isfile(os.path.join(ctx, "profiles", "mine.json")))
        self.assertFalse(os.path.exists(os.path.join(ctx, ".compiled.md")))
        with open(os.path.join(ctx, "profiles", "minimal-algorithmic-composer.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"skills": ["core-algorithmic"], "docs": ["instruments"]})  # the old default
        with open(os.path.join(ctx, ".copied.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["skills/core-algorithmic.md"], "not the hash of MINE")

    def test_a_file_whose_place_is_taken_stays(self):
        self.write("context/skills/my-own.md", "NEW")
        self.write("skills/my-own.md", "OLD")
        prepare(self.root)
        with open(os.path.join(self.root, "skills", "my-own.md"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "OLD")


if __name__ == "__main__":
    unittest.main()
