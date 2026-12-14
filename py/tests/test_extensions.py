"""The user's extensions: found in <playground>/extensions (extensions.py), called safely (audio_ext), the
core's jobs they replace (formants, onsets), the offered ones on a Sound, the template, the playground."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import numpy as np  # noqa: E402

import audio_classes  # noqa: E402
import audio_compose as C  # noqa: E402
import audio_ext as ax  # noqa: E402
import audio_treat as at  # noqa: E402
from bach_mcp.audio_processing import extensions as X  # noqa: E402
from bach_mcp.audio_processing.settings import BufferSettings  # noqa: E402
from bach_mcp.tools import playground as P  # noqa: E402

TEMPLATE = os.path.join(HERE, "..", "bach_mcp", "extensions", "_template.py")
SR = 48000.0


def tone(seconds=1.0, hz=220.0, channels=2):
    t = np.arange(int(SR * seconds)) / SR
    y = (0.3 * np.sin(2 * np.pi * hz * t)).astype(np.float32)
    return np.stack([y] * channels, axis=1)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.playground = os.path.join(self.tmp, "pg")
        self.folder = os.path.join(self.playground, "extensions")
        os.makedirs(self.folder)
        cache = os.path.join(self.tmp, "cache")
        self.saved = {m: {k: getattr(m, k) for k in ("CACHE_DIR", "QUARANTINE") + (("TESTS",) if m is X else ())}
                      for m in (X, ax)}
        X.CACHE_DIR, X.TESTS, X.QUARANTINE = cache, os.path.join(cache, "tests.json"), os.path.join(cache, "quarantine.json")
        ax.CACHE_DIR, ax.QUARANTINE = cache, os.path.join(cache, "quarantine.json")
        ax.configure([])

    def tearDown(self):
        for m, values in self.saved.items():
            for k, v in values.items():
                setattr(m, k, v)
        ax.configure([])
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, name, code):
        path = os.path.join(self.folder, name + ".py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(textwrap.dedent(code))
        return path

    def scanned(self, **kw):
        made = X.scan(self.playground, **kw)
        return made, {e["name"]: e for e in made.found}


GOOD_PROCESS = '''
    CONTRACT = 1
    DESCRIPTION = "half as loud"
    SLOT = "process"
    PARAMS = {"gain": (0.5, 0.0, 1.0, "the gain")}
    def run(x, sr, gain=0.5):
        return x * gain
'''


class ScanTest(Base):
    def test_the_template_is_ready_once_copied_and_never_as_itself(self):
        shutil.copy(TEMPLATE, os.path.join(self.folder, "_template.py"))
        shutil.copy(TEMPLATE, os.path.join(self.folder, "voiced.py"))
        made, by = self.scanned()
        self.assertEqual(list(by), ["voiced"])
        self.assertEqual(by["voiced"]["status"], "ready", by["voiced"].get("status"))
        self.assertTrue(by["voiced"]["test"]["ok"])
        lines = "\n".join(X.sheet_lines(made))
        self.assertIn("s.voiced(min_ms=80.0 (10.0..2000.0), voicing=0.5", lines)
        self.assertIn("the voiced spans", lines)

    def test_what_breaks_the_contract_is_said_and_not_used(self):
        self.write("nodesc", 'CONTRACT = 1\nSLOT = "process"\ndef run(x, sr):\n    return x\n')
        self.write("stretch", GOOD_PROCESS)   # the core's name already
        self.write("wrongslot", 'CONTRACT = 1\nDESCRIPTION = "d"\nSLOT = "process"\nREPLACES = "formants"\n'
                                'def run(x, sr):\n    return x\n')
        self.write("computed", 'CONTRACT = 1\nDESCRIPTION = "d" + "e"\nSLOT = "process"\ndef run(x, sr):\n    return x\n')
        self.write("noparam", 'CONTRACT = 1\nDESCRIPTION = "d"\nSLOT = "process"\nPARAMS = {"k": (1, 0, 2)}\n'
                              'def run(x, sr):\n    return x\n')
        self.write("needs", GOOD_PROCESS.replace('SLOT = "process"', 'SLOT = "process"\n    REQUIRES = ["no_such_module_x"]'))
        self.write("off", GOOD_PROCESS.replace('SLOT = "process"', 'SLOT = "process"\n    ENABLED = False'))
        self.write("Bad", GOOD_PROCESS)
        _, by = self.scanned()
        self.assertIn("DESCRIPTION is missing", by["nodesc"]["status"])
        self.assertIn("the core's already", by["stretch"]["status"])
        self.assertIn("a measure job", by["wrongslot"]["status"])
        self.assertIn("not a plain value", by["computed"]["status"])
        self.assertIn("run has no argument k", by["noparam"]["status"])
        self.assertIn("needs no_such_module_x", by["needs"]["status"])
        self.assertEqual(by["off"]["status"], "ENABLED = False")
        self.assertIn("lowercase", by["Bad"]["status"])

    def test_a_failing_self_test_is_said_and_kept_by_hash(self):
        self.write("boom", GOOD_PROCESS.replace("return x * gain", "raise ValueError('no')"))
        _, by = self.scanned()
        self.assertIn("its self-test failed: ValueError: no", by["boom"]["status"])
        with open(X.TESTS) as f:
            record = json.load(f)
        self.assertEqual(len(record), 1)
        _, again = self.scanned()   # tested once: read back from the record
        self.assertEqual(again["boom"]["test"]["error"], by["boom"]["test"]["error"])

    def test_two_that_replace_one_job_leave_the_core_doing_it(self):
        code = '''
            CONTRACT = 1
            DESCRIPTION = "vowels"
            SLOT = "measure"
            REPLACES = "formants"
            def run(x, sr):
                return {"f1": 700.0, "f2": 1200.0, "f0": 220.0}
        '''
        self.write("one", code)
        self.write("two", code)
        made, by = self.scanned()
        self.assertIn("all replace formants", by["one"]["status"])
        self.assertEqual(made.ready, [])

    def test_a_quarantined_file_waits_for_its_change_or_a_rescan(self):
        path = self.write("ok", GOOD_PROCESS)
        _, by = self.scanned()
        ax._quarantine(by["ok"], "a test")
        _, by = self.scanned()
        self.assertIn("quarantined: a test", by["ok"]["status"])
        X.rescan(self.playground)
        X.current(self.playground)
        self.assertEqual({e["name"]: e["status"] for e in X.current(self.playground).found}, {"ok": "ready"})
        self.assertTrue(path)

    def test_a_folder_extension_imports_its_own_files(self):
        folder = os.path.join(self.folder, "withhelper")
        os.makedirs(folder)
        with open(os.path.join(folder, "helper_mod.py"), "w") as f:
            f.write("GAIN = 0.25\n")
        with open(os.path.join(folder, "extension.py"), "w") as f:
            f.write(textwrap.dedent('''
                import helper_mod
                CONTRACT = 1
                DESCRIPTION = "a quarter as loud"
                SLOT = "process"
                def run(x, sr):
                    return x * helper_mod.GAIN
            '''))
        made, by = self.scanned()
        self.assertEqual(by["withhelper"]["status"], "ready", by["withhelper"].get("status"))
        ax.configure(made.for_worker())
        got = ax.call("withhelper", tone(), SR)
        self.assertAlmostEqual(float(np.max(np.abs(got))), 0.075, places=3)


class CallTest(Base):
    def ready(self, name, code):
        self.write(name, code)
        made, by = self.scanned()
        self.assertEqual(by[name]["status"], "ready", by[name].get("status"))
        ax.configure(made.for_worker())
        return by[name]

    def test_an_offered_process_is_a_sounds_method_with_its_params_clamped(self):
        self.ready("halve", GOOD_PROCESS)
        s = C.source(tone(), SR)
        out = s.halve(gain=5.0)   # clamped to 1.0
        self.assertIsInstance(out, C.Sound)
        self.assertTrue(np.allclose(out.samples, s.samples))
        self.assertTrue(np.allclose(s.halve().samples, s.samples * 0.5))
        with self.assertRaises(TypeError) as said:
            s.halve(amount=1)
        self.assertIn("its arguments: gain", str(said.exception))
        self.assertEqual(ax.notes(), [])

    def test_a_failing_process_leaves_the_sound_and_goes_off_after_two(self):
        self.write("flaky", GOOD_PROCESS.replace("return x * gain", "return x * float('nan') if gain < 0.9 else x"))
        x = tone()
        # the self-test ran at gain 0.5: NaN fails it, so make it ready by hand
        ax.configure([{**X.read("flaky", os.path.join(self.folder, "flaky.py")), "status": "ready"}])
        for _ in range(3):
            self.assertTrue(np.allclose(ax.call("flaky", x, SR), x))
        said = ax.notes()
        self.assertTrue(any("not finite" in n and "the sound left unchanged" in n for n in said), said)
        self.assertTrue(any("off for the rest of this run" in n for n in said), said)

    def test_a_process_that_changes_its_length_or_channels_is_a_failure(self):
        entry = {"name": "e", "slot": "process", "length": "same"}
        y = tone()
        with self.assertRaises(ax.ExtensionFault):
            ax._checked(entry, y[:100], y, SR)
        with self.assertRaises(ax.ExtensionFault):
            ax._checked(entry, np.zeros((len(y), 3), np.float32), y, SR)
        self.assertEqual(ax._checked(entry, y[:, :1], y, SR).shape, y.shape)   # one channel: spread
        with self.assertRaises(ax.ExtensionFault):
            ax._checked(entry, y * 1e6, y, SR)

    def test_segments_are_checked_sorted_and_sliced(self):
        self.ready("halves", '''
            CONTRACT = 1
            DESCRIPTION = "two halves"
            SLOT = "segment"
            def run(x, sr):
                h = 1000.0 * len(x) / sr / 2
                return [{"start_ms": h, "end_ms": 2 * h, "label": "b"}, {"start_ms": 0, "end_ms": h, "label": "a", "confidence": 1}]
        ''')
        got = C.source(tone(), SR).halves()
        self.assertEqual([g["label"] for g in got], ["a", "b"])
        self.assertAlmostEqual(got[0]["sound"].length_ms if hasattr(got[0]["sound"], "length_ms") else
                               1000.0 * len(got[0]["sound"].samples) / SR, 500.0, delta=1.0)
        for bad in ([{"end_ms": 3}], [{"start_ms": 99999}], [{"start_ms": 0, "confidence": 2}], {"start_ms": 0}):
            with self.assertRaises(ax.ExtensionFault):
                ax.checked_segments(bad, 1000.0)

    def test_formants_replaced_used_by_classes_and_given_back_by_the_setting(self):
        self.ready("vowelseg", '''
            CONTRACT = 1
            DESCRIPTION = "always an a"
            SLOT = "measure"
            REPLACES = "formants"
            def run(x, sr):
                return {"f1": 760.0, "f2": 1300.0, "f0": None}
        ''')
        s = C.source(tone(0.5), SR)
        got = audio_classes.classify([s], {"by": "formants"})[0]
        self.assertEqual(got["class"], "a")
        self.assertEqual(got["formant_f1"], 760.0)
        self.assertIn("formants: done by the extension vowelseg", ax.notes())
        made = X.current(self.playground)
        ax.configure(made.for_worker(), {"formants": "core"})
        got = audio_classes.classify([s], {"by": "formants"})[0]
        self.assertNotEqual(got["formant_f1"], 760.0)   # the core's own reading of a plain sine
        self.assertIn("formants: the core's own (extension_use formants core)", ax.notes())

    def test_a_wrong_formants_answer_falls_back_to_the_core(self):
        self.write("badf", '''
            CONTRACT = 1
            DESCRIPTION = "wrong"
            SLOT = "measure"
            REPLACES = "formants"
            def run(x, sr):
                return {"f1": 5000.0, "f2": 100.0}
        ''')
        ax.configure([{**X.read("badf", os.path.join(self.folder, "badf.py")), "status": "ready"}])
        audio_classes.classify([C.source(tone(0.5), SR)], {"by": "formants"})
        self.assertTrue(any("extension badf failed: formants: f1 5000 Hz" in n and "the core's own formants" in n
                            for n in ax.notes()), ax.notes())

    def test_onsets_replaced_and_its_own_core_call_is_the_core(self):
        self.ready("myonsets", '''
            import audio_treat
            CONTRACT = 1
            DESCRIPTION = "the core's onsets and one more at 100 ms"
            SLOT = "segment"
            REPLACES = "onsets"
            def run(x, sr, refractory_ms=25.0):
                return [{"start_ms": t} for t in audio_treat.onsets_ms(x, sr, refractory_ms)] + [{"start_ms": 100.0}]
        ''')
        x = np.zeros((int(SR), 1), np.float32)
        x[int(SR * 0.5):int(SR * 0.6)] = 0.5
        got = at.onsets_ms(x, SR)
        self.assertIn(100.0, list(got))
        self.assertTrue(any(abs(t - 500.0) < 5 for t in got), got)

    def test_an_offered_measure_on_a_unit_is_measured_once_and_kept(self):
        self.ready("loud", '''
            import numpy as np
            CONTRACT = 1
            DESCRIPTION = "its peak"
            SLOT = "measure"
            MEASURES = {"peak": ("", 0, 1)}
            CALLS = []
            def run(x, sr):
                CALLS.append(1)
                return {"peak": float(np.max(np.abs(x)))}
        ''')
        self.assertTrue(ax.is_measure("loud_peak"))

        class Unit:
            id, values = 1, {}
            def samples(self, sr):
                return tone()
        u = Unit()
        self.assertAlmostEqual(ax.unit_measure(u, "loud_peak"), 0.3, places=3)
        self.assertAlmostEqual(ax.unit_measure(u, "loud_peak"), 0.3, places=3)
        self.assertEqual(len(ax._modules["loud"][1].CALLS), 1)

    def test_a_file_changed_after_the_scan_is_not_run(self):
        path = self.write("halve", GOOD_PROCESS)
        made, _ = self.scanned()
        ax.configure(made.for_worker())
        with open(path, "a") as f:
            f.write("\n# changed\n")
        x = tone()
        self.assertTrue(np.allclose(ax.call("halve", x, SR), x))
        self.assertTrue(any("changed since the extensions were scanned" in n for n in ax.notes()))

    def test_a_worker_that_ended_inside_a_call_quarantines_it(self):
        path = self.write("hang", GOOD_PROCESS)
        made, by = self.scanned()
        os.makedirs(ax.CACHE_DIR, exist_ok=True)
        dead = subprocess.Popen([sys.executable, "-c", "pass"])
        dead.wait()
        with open(ax._mark_path(dead.pid), "w") as f:
            json.dump({"name": "hang", "sha": by["hang"]["sha"], "path": path}, f)
        ax._checked_marks[0] = False
        ax.configure(made.for_worker())
        self.assertEqual(ax.names(), [])
        _, again = self.scanned()
        self.assertIn("quarantined", again["hang"]["status"])


class ModelFolderTest(Base):
    def folder_extension(self, name, code, files):
        folder = os.path.join(self.folder, name)
        os.makedirs(os.path.join(folder, "data"), exist_ok=True)
        for rel, content in files.items():
            with open(os.path.join(folder, rel), "wb") as f:
                f.write(content)
        with open(os.path.join(folder, "extension.py"), "w") as f:
            f.write(textwrap.dedent(code))
        return folder

    def test_the_whole_folder_is_the_extension_but_not_its_data(self):
        code = """
            import os
            import numpy as np
            CONTRACT = 1
            DESCRIPTION = "a gain from its own model file"
            SLOT = "process"
            GAIN = float(np.load(os.path.join(os.path.dirname(__file__), "model.npy")))
            def run(x, sr):
                return x * GAIN
        """
        folder = self.folder_extension("modelgain", code, {})
        np.save(os.path.join(folder, "model.npy"), np.float32(0.5))
        _, by = self.scanned()
        self.assertEqual(by["modelgain"]["status"], "ready", by["modelgain"].get("status"))
        first = by["modelgain"]["sha"]
        with open(os.path.join(folder, "data", "corpus.txt"), "w") as f:
            f.write("training data changes nothing")
        self.assertEqual(ax.fingerprint(os.path.join(folder, "extension.py")), first)
        np.save(os.path.join(folder, "model.npy"), np.float32(0.25))   # a new model: a changed extension
        self.assertNotEqual(ax.fingerprint(os.path.join(folder, "extension.py")), first)
        made, _ = self.scanned()
        ax.configure(made.for_worker())
        self.assertAlmostEqual(float(np.max(np.abs(ax.call("modelgain", tone(), SR)))), 0.075, places=3)

    def test_a_vowel_classifier_gives_the_class_and_keeps_the_formants(self):
        self.write("vowelnet", """
            CONTRACT = 1
            DESCRIPTION = "a trained vowel classifier (here: always mostly o)"
            SLOT = "measure"
            REPLACES = "vowels"
            def run(x, sr):
                return {"a": 0.1, "e": 0.0, "i": 0.0, "o": 0.7, "u": 0.2}
        """)
        made, by = self.scanned()
        self.assertEqual(by["vowelnet"]["status"], "ready", by["vowelnet"].get("status"))
        ax.configure(made.for_worker())
        got = audio_classes.classify([C.source(tone(0.5), SR)], {"by": "formants"})[0]
        self.assertEqual(got["class"], "o")
        self.assertEqual(got["class_o"], 0.7)
        self.assertAlmostEqual(got["class_clarity"], 0.5, places=3)
        self.assertIsNotNone(got["formant_f1"])   # the formants are still read (the core's here)
        got = audio_classes.classify([C.source(tone(0.5), SR)], {"by": "formants", "of": ["a", "u"]})[0]
        self.assertEqual(got["class"], "u")       # over the classes asked for only
        self.assertAlmostEqual(got["class_u"], 0.2, places=3)   # its share of the vowel, never made to sum to 1
        self.assertIn("vowels: done by the extension vowelnet", ax.notes())
        with self.assertRaises(ax.ExtensionFault):
            ax.checked_vowels({"a": 1.5})
        self.assertIsNone(ax.checked_vowels({"a": 0.0, "e": None}))


    def test_one_extension_offers_a_call_and_does_a_job(self):
        self.write("vowelish", """
            CONTRACT = 1
            DESCRIPTION = "where each vowel is"
            SLOT = "segment"
            REPLACES = {"vowels": "probabilities"}
            PARAMS = {"min_ms": (40.0, 10.0, 500.0, "shortest vowel")}
            def run(x, sr, min_ms=40.0):
                return [{"start_ms": 0.0, "end_ms": 100.0, "label": "a", "confidence": 0.9}]
            def probabilities(x, sr):
                return {"a": 0.0, "e": 0.0, "i": 0.9, "o": 0.0, "u": 0.1}
        """)
        made, by = self.scanned()
        e = by["vowelish"]
        self.assertEqual(e["status"], "ready", e.get("status"))
        self.assertTrue(e["offered"])
        self.assertEqual(e["jobs"], {"vowels": "probabilities"})
        self.assertIn("vowels:", e["test"]["gave"])
        ax.configure(made.for_worker())
        self.assertEqual(ax.taking("vowels"), "vowelish")
        segs = ax.call("vowelish", tone(), SR, min_ms=60)
        self.assertEqual(segs[0]["label"], "a")
        got = audio_classes.classify([C.source(tone(0.5), SR)], {"by": "formants"})[0]
        self.assertEqual(got["class"], "i")
        self.write("vowelbad", """
            CONTRACT = 1
            DESCRIPTION = "x"
            SLOT = "segment"
            REPLACES = {"vowels": "nowhere"}
            def run(x, sr):
                return []
        """)
        _, by = self.scanned()
        self.assertIn("no function", by["vowelbad"]["status"])


class SettingAndPlaygroundTest(Base):
    def test_extension_use_is_a_setting(self):
        s = BufferSettings()
        self.assertIsNone(s.set("extension_use", ["formants", "core", "onsets", "myonsets"]))
        self.assertEqual(s.scope()["extension_use"], {"formants": "core", "onsets": "myonsets"})
        self.assertEqual(s.as_words()["extension_use"], ["formants", "core", "onsets", "myonsets"])
        self.assertEqual(BufferSettings.from_dict(s.as_dict()).extension_use, s.extension_use)
        self.assertIn("pairs", s.set("extension_use", ["formants"]))
        self.assertIsNone(s.set("extension_use", ["none"]))
        self.assertEqual(s.as_words()["extension_use"], ["none"])

    def test_extensions_0_is_the_core_alone(self):
        self.write("halve", GOOD_PROCESS)
        made, by = self.scanned()
        self.assertEqual(by["halve"]["status"], "ready", by["halve"].get("status"))
        X._scans[self.playground] = made   # as set_playground leaves it
        s = BufferSettings()
        self.assertTrue(s.extensions)
        self.assertIn("s.halve(gain=0.5", s.prompt_block("", self.playground))
        self.assertIn("s.halve(", "\n".join(X.sheet_lines(made)))
        self.assertIsNone(s.set("extensions", ["0"]))
        self.assertNotIn("s.halve(", s.prompt_block("", self.playground))
        self.assertNotIn("user's extensions", s.prompt_block("", self.playground))
        self.assertEqual(s.as_words()["extensions"], [0])
        self.assertFalse(BufferSettings.from_dict(s.as_dict()).extensions)
        self.assertIn("1 or 0", s.set("extensions", ["maybe"]))
        from bach_mcp.tools import library_api
        self.assertNotIn("s.halve(", library_api.sheet())   # never in the shared skill: per instance only

    def test_the_playground_has_the_folder_and_the_template_kept_in_step(self):
        root = P.prepare(os.path.join(self.tmp, "fresh"))
        copy = os.path.join(root, "extensions", "_template.py")
        with open(copy) as f, open(TEMPLATE) as g:
            self.assertEqual(f.read(), g.read())
        with open(os.path.join(root, "context", ".copied.json")) as f:
            self.assertIn("../extensions/_template.py", json.load(f))
        with open(copy, "w") as f:
            f.write("# mine\n")
        P.prepare(root)
        with open(copy) as f:
            self.assertEqual(f.read(), "# mine\n")

    def test_the_js_playground_makes_the_same(self):
        node = shutil.which("node") or "/usr/local/bin/node"
        if not os.path.exists(node):
            self.skipTest("no node")
        script = os.path.join(HERE, "..", "..", "javascript", "server_utilities", "bachmcp.server.playground.js")
        root = os.path.join(self.tmp, "js")
        subprocess.run([node, script, root], check=True, capture_output=True)
        with open(os.path.join(root, "extensions", "_template.py")) as f, open(TEMPLATE) as g:
            self.assertEqual(f.read(), g.read())
        with open(os.path.join(root, "context", ".copied.json")) as f:
            js_record = json.load(f)
        py_root = P.prepare(os.path.join(self.tmp, "py"))
        with open(os.path.join(py_root, "context", ".copied.json")) as f:
            self.assertEqual(json.load(f), js_record)


if __name__ == "__main__":
    unittest.main()
