"""The user's plugins: scan logic, catalogue, what the model is told, allow_vst. No real plugin needed."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bach_mcp", "audio_processing", "library"))

from bach_mcp.audio_processing import plugins  # noqa: E402
from bach_mcp.audio_processing.settings import BufferSettings  # noqa: E402
from bach_mcp.tools.buffer_process_tools import static_check  # noqa: E402


def entry(name, job, offered=True, **kw):
    return {"path": f"/x/{name}.vst3", "name": name, "job": job, "offered": offered, "realtime": 200.0,
            "version": plugins.VERSION, "channels": [1, 2], "params": {"mix": {"range": [0, 100], "default": "50"}},
            "moves": {"mix": {"low": "4 dB louder", "high": "about the same"}}, **kw}


class JobTest(unittest.TestCase):
    def test_category_and_name_not_maker(self):
        self.assertEqual(plugins.guess_job("Saturn 2", "FabFilter", "Fx|Distortion", []), "saturate")
        self.assertEqual(plugins.guess_job("Pro-L 2", "FabFilter", "Fx|Dynamics", []), "limit")
        self.assertEqual(plugins.guess_job("Pro-C 3", "FabFilter", "Fx|Dynamics", []), "compress")
        self.assertEqual(plugins.guess_job("ValhallaSupermassive", "Valhalla DSP", "Fx|Reverb", []), "reverb")
        self.assertEqual(plugins.guess_job("sparta_ambiBIN", "", "", []), "spatial")
        self.assertEqual(plugins.guess_job("Mystery", "", "", ["threshold", "ratio"]), "compress")
        # clear words of the name before the plugin's own category (filed as Dynamics, they are not compressors)
        self.assertEqual(plugins.guess_job("Pro-G", "FabFilter", "Fx|Dynamics", []), "gate")
        self.assertEqual(plugins.guess_job("Neutron 5 Gate", "iZotope", "Fx|Dynamics", []), "gate")
        self.assertEqual(plugins.guess_job("Ozone Imager 2", "iZotope", "Fx|Filter", []), "stereo")

    def test_main_params_leave_the_plumbing_out(self):
        params = {k: {"range": [0, 1]} for k in ("bypass", "xlfo_1_step_3_glide", "band_2_gain", "meter_scale",
                                                   "drive", "mix", "band_1_frequency", "receive_midi")}
        self.assertEqual(sorted(plugins.main_params(params)), ["band_1_frequency", "drive", "mix"])

    def test_heard(self):
        a = {"level_db": -20, "centroid_hz": 1000, "tail_ms": 0, "width_db": -10, "crest_db": 15}
        self.assertEqual(plugins.heard(a, dict(a)), "")
        said = plugins.heard(a, {"level_db": -14, "centroid_hz": 2000, "tail_ms": 1500, "width_db": -2, "crest_db": 9})
        for w in ("6 dB louder", "brighter", "tail 0.0 -> 1.5 s", "wider", "denser"):
            self.assertIn(w, said)


class CatalogueTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, "plugins"))
        data = {"plugins": {"a": entry("kHs Distortion", "saturate"), "b": entry("Saturn 2", "saturate"),
                            "c": entry("Pro-R 2", "reverb", offered=False, why="not the same sound twice"),
                            "d": entry("kHs Chorus", "modulation"), "e": entry("Pro-C 3", "compress")}}
        with open(plugins.catalogue_path(self.root), "w") as f:
            json.dump(data, f)
        self._ensure = plugins.ensure_scan
        plugins.ensure_scan = lambda playground: {}   # no real scan in a test
        self.file = lambda name: plugins.plugin_file(self.root, name)   # <playground>/plugins/<name>.json

    def tearDown(self):
        plugins.ensure_scan = self._ensure

    def _edit(self, name, change, when):
        with open(self.file(name)) as f:
            data = json.load(f)
        change(data)
        with open(self.file(name), "w") as f:
            json.dump(data, f)
        os.utime(self.file(name), (when, when))   # a new mtime: read again

    def test_one_file_per_working_plugin(self):
        got = plugins.write_config(self.root)
        self.assertEqual(sorted(got), ["Pro-C 3", "Saturn 2", "kHs Chorus", "kHs Distortion"])
        files = sorted(f for f in os.listdir(os.path.join(self.root, "plugins")) if not f.startswith("."))
        self.assertEqual(files, ["Pro-C 3.json", "Saturn 2.json", "kHs Chorus.json", "kHs Distortion.json"])   # nothing else
        with open(self.file("Saturn 2")) as f:   # exactly what the model is shown, and the switch
            data = json.load(f)
        self.assertEqual(list(data), ["name", "use", "job", "description", "params", "presets"])
        self.assertTrue(data["params"]["drive"].startswith("0..100 %"))   # never the plugin's own band_1_drive
        self.assertNotIn("band_1", json.dumps(data))
        self._edit("Saturn 2", lambda d: d.update(use=False), 1)
        got = plugins.write_config(self.root)
        self.assertFalse(got["Saturn 2"]["use"])        # the user's switch kept
        self.assertEqual(plugins.preferred(self.root)["saturate"]["name"], "kHs Distortion")
        self.assertNotIn("Saturn 2", [e["name"] for e in plugins.offered(self.root)])

    def test_only_what_works_has_a_file(self):
        plugins.write_config(self.root)
        with open(self.file("Pro-R 2"), "w") as f:    # not offered by the scan
            json.dump({"name": "Pro-R 2", "use": True}, f)
        plugins.write_config(self.root)
        self.assertFalse(os.path.exists(self.file("Pro-R 2")))
        os.remove(plugins.catalogue_path(self.root))  # no scan to judge by: nothing removed
        plugins.write_config(self.root)
        self.assertTrue(os.path.exists(self.file("Saturn 2")))

    def test_old_bare_switch_read(self):
        os.makedirs(os.path.dirname(self.file("Saturn 2")), exist_ok=True)
        with open(self.file("Saturn 2"), "w") as f:
            json.dump(False, f)
        self.assertIs(plugins.enabled_in_config("Saturn 2", self.root), False)
        self.assertFalse(plugins.write_config(self.root)["Saturn 2"]["use"])   # filled in, its switch kept

    def test_what_the_model_reads_is_the_file(self):
        plugins.write_config(self.root)

        def saturn(d):
            d["description"] = "my own words"
            d["params"] = {"heat": "how hot, 0..100", "drive": "my drive words", "band_2_mix": "a second band"}
        self._edit("Saturn 2", saturn, 2)
        self._edit("kHs Distortion", lambda d: d.update(description="now described"), 2)
        text = plugins.prompt_block("saturate it, kHs Distortion too", self.root)
        self.assertIn("**Saturn 2** (saturate): my own words", text)
        self.assertIn("heat: how hot, 0..100", text)
        self.assertIn("drive: my drive words", text)
        self.assertIn("**kHs Distortion** (saturate): now described", text)
        prof = plugins.profile_for("Saturn 2", self.root)
        self.assertEqual(prof["params"]["drive"][0], "band_1_drive")    # its own name, from plugin_profiles.py
        self.assertEqual(prof["params"]["band_2_mix"][0], "band_2_mix")  # a key the profile has not: its own name
        self.assertEqual(prof["amount"][0], "drive")   # what is not in the file stays from plugin_profiles.py

    def test_one_per_name(self):
        data = plugins.read_catalogue(self.root)
        data["plugins"]["f"] = dict(entry("Saturn 2", "saturate"), path="/x/Saturn 2.component")
        plugins._write_catalogue(self.root, data)
        names = [e["name"] for e in plugins.offered(self.root)]
        self.assertEqual(names.count("Saturn 2"), 1)
        self.assertTrue([e for e in plugins.offered(self.root) if e["name"] == "Saturn 2"][0]["path"].endswith(".vst3"))

    def test_startup_once(self):
        calls = []
        plugins.ensure_scan = lambda playground: calls.append(playground) or {}
        off = os.environ.pop("BACHMCP_PLUGIN_SCAN", None)   # set by the hub's tests in this process
        self.addCleanup(lambda: off is not None and os.environ.__setitem__("BACHMCP_PLUGIN_SCAN", off))
        plugins.startup(self.root, "once")           # a catalogue exists: no scan
        self.assertEqual(calls, [])
        self.assertTrue(os.path.isfile(self.file("Saturn 2")))
        empty = tempfile.mkdtemp()
        plugins.startup(empty, "once")               # a new installation: scanned
        self.assertEqual(calls, [empty])
        plugins.startup(self.root, "start")          # looked at again
        plugins.startup(self.root, "off")
        self.assertEqual(calls, [empty, self.root])
        data = plugins.read_catalogue(self.root)   # a catalogue from before channels were tried: only that done
        next(e for e in data["plugins"].values() if e.get("offered")).pop("channels")
        plugins._write_catalogue(self.root, data)
        plugins.startup(self.root, "once")
        self.assertEqual(calls, [empty, self.root, self.root])

    def test_profile_ranks_first_and_unoffered_left_out(self):
        best = plugins.preferred(self.root)
        self.assertEqual(best["saturate"]["name"], "Saturn 2")
        self.assertNotIn("reverb", best)
        self.assertEqual(plugins.preferred(self.root), best)   # the same catalogue, the same choice

    def test_prompt_block(self):
        text = plugins.prompt_block("a lush chorus on the voice", self.root)
        self.assertIn("PREFERRED", text)
        self.assertIn("ap.saturate: warm (Saturn 2)", text)
        self.assertIn("ap.modulate: chorus (kHs Chorus)", text)
        self.assertIn("space: room (library)", text)
        self.assertIn("rate: 0.05..10 Hz", text)        # chorus asked: in full, by its short names
        self.assertNotIn("band_1_drive", text)          # Saturn not asked: one line, never its own names
        self.assertNotIn("Pro-R 2", text)

    def test_settings(self):
        s = BufferSettings()
        self.assertIsNone(s.set("allow_vst", ["1"]))
        self.assertTrue(BufferSettings.from_dict(s.as_dict()).allow_vst)
        self.assertTrue(s.scope()["allow_vst"])
        self.assertIn("[Your plugins, allow_vst 1", s.prompt_block("saturate it", self.root))
        self.assertNotIn("Your plugins", BufferSettings().prompt_block("x", self.root))
        self.assertIsNotNone(s.set("allow_vst", ["maybe"]))


class RecipeTest(unittest.TestCase):
    CODE = "# t\nimport audio_plugins as ap\ndef process(x, sr, p):\n    return ap.saturate(x, sr, 'tape', 0.3)\n"

    def test_never_refused(self):   # allow_vst 0: the library does the jobs, the same code runs
        self.assertTrue(static_check(self.CODE, set(), BufferSettings())["ok"])
        on = BufferSettings()
        on.set("allow_vst", ["1"])
        self.assertTrue(static_check(self.CODE, set(), on)["ok"])

    def test_off_the_library_does_the_job(self):
        import numpy as np
        import audio_plugins as ap
        import audio_engines as ae
        ap.configure(False)
        x = (np.random.default_rng(0).standard_normal((48000, 1)) * 0.1).astype(np.float32)
        y = ap.use(x, 48000, "Saturn 2", preset="tape", drive=40)
        self.assertEqual(len(y), len(x))
        self.assertTrue(any("allow_vst 0" in n for n in ap.report()))
        for f in (lambda: ap.saturate(x, 48000, "broken", 0.6), lambda: ap.compress(x, 48000, "punch", 0.5),
                  lambda: ap.space(x, 48000, "plate", 0.4, 0.2), lambda: ap.echo(x, 48000, "dub", 200, 0.5, 0.3),
                  lambda: ap.modulate(x, 48000, "phaser"), lambda: ap.crush(x, 48000, 6),
                  lambda: ap.eq(x, 48000, [{"shape": "Low Cut", "frequency": 90}]), lambda: ap.limit(x, 48000)):
            y = f()
            self.assertTrue(np.all(np.isfinite(y)) and len(y) >= len(x))
        with self.assertRaises(ap.PluginError):
            ap.saturate(x, 48000, "shiny")             # characters are a fixed vocabulary
        self.assertIsNone(ap.preferred("saturate"))
        self.assertEqual(ae.finish(x, 48000, glue=0.5).shape, x.shape)   # the library, as before

    def test_on_but_missing_the_library_does_the_job(self):
        import numpy as np
        import audio_plugins as ap
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "plugins"))
        with open(plugins.catalogue_path(root), "w") as f:   # offered, but the file is not there
            json.dump({"plugins": {"b": entry("Saturn 2", "saturate")}}, f)
        try:
            ap.configure(True, root)
            x = (np.random.default_rng(0).standard_normal((4800, 2)) * 0.1).astype(np.float32)
            y = ap.saturate(x, 48000, "warm", 0.4)
            self.assertEqual(len(y), len(x))
            self.assertTrue(any("library" in n for n in ap.report()))
        finally:
            ap.configure(False)


if __name__ == "__main__":
    unittest.main()
