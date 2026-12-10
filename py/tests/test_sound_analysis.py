"""Tests for the description of sounds (audio_processing/analysis.py, listen.py), its place in the
runner and the hub, the sound models' download and [audio]. Run: python -m unittest discover -s py/tests"""

import os
import shutil
import sys
import tempfile
import unittest
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np  # noqa: E402

from bach_mcp.audio_processing import analysis  # noqa: E402
from bach_mcp.audio_processing.runner import ProcessRunner  # noqa: E402
from bach_mcp.config import AUDIO_MODELS_DIR, Config, ConfigError, load_config  # noqa: E402
from bach_mcp.tools.playground import prepare  # noqa: E402
from bach_mcp.utilities.download import (ModelInfo, Plan, audio_downloaded, audio_files, list_models, load_catalog,  # noqa: E402
                                          sound_entry, use_in_config)
from bach_mcp.utilities.shmbuffer import PShmBuffer, ShmBuffer  # noqa: E402
from bach_mcp.utilities.status import settings  # noqa: E402

SR = 48000.0
AUDIO = Config().audio
MODELS = {"tagger": AUDIO.model_path(AUDIO.tagger_model), "clap": AUDIO.model_path(AUDIO.clap_model)}
CLAP_SMALL = Config().audio.model_path("laion-clap-small")
needs_models = unittest.skipUnless(all(audio_downloaded().values()), "the sound models are not downloaded")


def tone(hz=440.0, ms=1000, sr=SR, channels=2):
    t = np.arange(int(sr * ms / 1000)) / sr
    y = 0.5 * np.sin(2 * np.pi * hz * t) * np.minimum(1, t * 50)
    return np.stack([y] * channels, axis=1).astype(np.float32)


class AnalysisTests(unittest.TestCase):
    def test_a_tone(self):
        f = analysis.features(tone(440), SR)
        self.assertAlmostEqual(f["ms"], 1000)
        self.assertAlmostEqual(f["peak_db"], -6.0, delta=0.2)
        self.assertAlmostEqual(f["partials"][0][0], 6900, delta=5, msg=f["partials"])  # A4 = 6900 midicents
        self.assertGreater(f["harmonic_share"], 0.9)
        self.assertLess(f["flatness"], 0.05)
        self.assertAlmostEqual(f["correlation"], 1.0, places=3)

    def test_noise_is_noisy_and_bright(self):
        noise = np.random.default_rng(1).uniform(-0.5, 0.5, (48000, 1)).astype(np.float32)
        f = analysis.features(noise, SR)
        self.assertGreater(f["flatness"], 0.3)
        self.assertGreater(f["centroid_hz"], 8000)
        self.assertIn("noisy", analysis.describe(noise, SR, "N"))

    def test_the_text_spectrogram(self):
        x = np.concatenate([tone(200, 500), np.zeros((24000, 2), np.float32), tone(5000, 500)])
        text = analysis.spectrogram(x, SR)
        rows = {line.split()[0]: line.split()[1:] for line in text.splitlines()[1:-1]}
        self.assertEqual(len(rows["all"]), analysis.SLICES)
        self.assertGreaterEqual(int(rows["200"][2]), 8)  # the low tone first
        self.assertGreaterEqual(int(rows["4k"][-3]), 8)  # the high tone last
        self.assertIn(rows["4k"][2], ".0123")
        self.assertEqual(rows["all"][12], ".")     # silence in the middle
        self.assertTrue(text.splitlines()[-1].strip().startswith("ms 0"))

    def test_silence_and_nothing(self):
        self.assertIn("silent", analysis.describe(np.zeros((100, 1)), SR, "S"))
        self.assertIn("silent", analysis.describe(np.zeros((0, 1)), SR, "S"))

    def test_a_sound_shorter_than_one_window(self):
        for frames in (1, 100, 960, 2047):
            text = analysis.describe(tone(440)[:frames] + 0.01, SR, "G")
            self.assertIn("spectrogram:", text, frames)
            self.assertAlmostEqual(analysis.features(tone(440)[:frames] + 0.01, SR)["ms"], frames * 1000 / SR)

    def test_describe_takes_features_already_computed(self):
        x = tone(440)
        f = analysis.features(x, SR)
        calls = []
        real, analysis.features = analysis.features, lambda *a: calls.append(a) or real(*a)
        self.addCleanup(setattr, analysis, "features", real)
        self.assertEqual(analysis.describe(x, SR, "T", None, f), analysis.describe(x, SR, "T"))
        self.assertEqual(len(calls), 1)  # only the describe that was given none

    def test_compare(self):
        rows = analysis.compare(analysis.features(tone(440), SR), analysis.features(tone(440)[:24000] * 0.5, SR))
        self.assertIn("duration    1000 ms -> 500 ms", rows)
        self.assertTrue(any(r.startswith("level rms") for r in rows))


class ConfigTests(unittest.TestCase):
    def test_audio_section(self):
        with tempfile.NamedTemporaryFile("w", suffix=".toml", delete=False) as f:
            f.write('[audio]\nclap_model = "laion/clap-htsat-unfused"\nfreesound_api_key = "secret"\nsound_analysis = false\n')
        self.addCleanup(os.remove, f.name)
        config = load_config(f.name)
        self.assertEqual(config.audio.clap_model, "laion/clap-htsat-unfused")
        self.assertTrue(config.audio.model_path(config.audio.clap_model).endswith(os.path.join("models", "audio", "clap-htsat-unfused")))
        rows = dict(settings(config))
        self.assertEqual(rows["audio.freesound_api_key"], "set")  # the key never crosses the bridge
        self.assertEqual(rows["audio.sound_analysis"], 0)
        with open(f.name, "w") as g:
            g.write('[audio]\nclap = "x"\n')
        with self.assertRaises(ConfigError):
            load_config(f.name)

    def test_the_repository_file_reads(self):
        self.assertTrue(load_config().audio.tagger_model)


class DownloadTests(unittest.TestCase):
    def test_one_copy_of_the_weights(self):
        clap = audio_files({"config.json": 1, "onnx/audio_model.onnx": 9, "onnx/audio_model_fp16.onnx": 5,
                            "onnx/audio_model_quantized.onnx": 3, "onnx/model.onnx": 18, "onnx/text_model.onnx": 9,
                            "onnx/text_model_fp16.onnx": 5, "tokenizer.json": 1, "README.md": 1, ".gitattributes": 1})
        self.assertEqual(clap, ["config.json", "onnx/audio_model.onnx", "onnx/text_model.onnx", "tokenizer.json"])
        ced = audio_files({"model.onnx": 9, "model.int8.onnx": 3, "class_labels_indices.csv": 1, "test_wavs/1.wav": 1})
        self.assertEqual(ced, ["class_labels_indices.csv", "model.onnx"])
        self.assertEqual(audio_files({"config.json": 1, "model.safetensors": 9}), [])  # no ONNX: not a sound model

    def test_the_sound_models_are_not_chat_models(self):
        self.assertNotIn("audio", [m.name for m in list_models()])

    def test_named_in_the_catalogue(self):
        catalog = load_catalog()
        for name, kind in (("laion-clap2-m", "clap"), ("laion-clap2-l", "clap"), ("laion-clap-music-speech", "clap"), ("laion-clap-general", "clap"),
                           ("laion-clap-small", "clap"), ("ced-base", "tagger"), ("ced-mini", "tagger")):
            self.assertEqual(catalog[name].format, kind)
            self.assertTrue(catalog[name].sound)
        plan = Plan("laion-clap-small", "clap-htsat-unfused", "clap", 1, repo="Xenova/clap-htsat-unfused")
        self.assertEqual(plan.target(), os.path.join(AUDIO_MODELS_DIR, "clap-htsat-unfused"))
        self.assertEqual(Config().audio.model_path("LAION-CLAP-small"), plan.target())

    def test_a_sound_model_named_by_its_repo(self):
        catalog = load_catalog()
        self.assertEqual(sound_entry("Xenova/clap-htsat-unfused", catalog, Config()).name, "laion-clap-small")  # the catalogue's repo
        self.assertEqual(sound_entry("LAION-CLAP-general", catalog, Config()).format, "clap")
        self.assertIsNone(sound_entry("qwen3-8b", catalog, Config()))                 # a chat model
        self.assertIsNone(sound_entry("someone/some-clap", catalog, Config()))        # a repo nothing names
        config = Config()
        config.audio.tagger_model = "someone/some-tagger"
        entry = sound_entry("someone/some-tagger", catalog, config)                   # the repo [audio] names
        self.assertEqual((entry.format, entry.folder, entry.name), ("tagger", "some-tagger", "someone/some-tagger"))
        self.assertEqual(config.audio.model_path(entry.name), os.path.join(AUDIO_MODELS_DIR, entry.folder))

    def test_a_stopped_download_is_not_downloaded(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        entry = load_catalog()["qwen3-0.6b"]
        model = os.path.join(folder, entry.folder)
        os.makedirs(os.path.join(model, ".cache", "huggingface", "download"))
        self.assertFalse(entry.downloaded(folder))        # a folder with no weights
        part = os.path.join(model, ".cache", "huggingface", "download", "model.safetensors.incomplete")
        for path in (os.path.join(model, "config.json"), os.path.join(model, "model.safetensors"), part):
            open(path, "w").close()
        self.assertFalse(entry.downloaded(folder))        # a part of a file is still there
        os.remove(part)
        self.assertTrue(entry.downloaded(folder))

    def test_use_sets_the_audio_key(self):
        with tempfile.NamedTemporaryFile("w", suffix=".toml", delete=False) as f:
            f.write('[model]\nmodel = "x"\n\n[audio]\nclap_model = "laion-clap-general"   # comment kept\ntagger_model = "ced-base"\n')
        self.addCleanup(os.remove, f.name)
        use_in_config(ModelInfo("laion-clap-small", "clap", 1, ""), f.name)
        with open(f.name) as g:
            text = g.read()
        self.assertIn('clap_model = "laion-clap-small"   # comment kept', text)
        self.assertIn('model = "x"', text)
        self.assertEqual(load_config(f.name).audio.clap_model, "laion-clap-small")


class RunnerAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.root = prepare(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.source, self.target = "t" + uuid.uuid4().hex[:10], "t" + uuid.uuid4().hex[:10]
        buf = ShmBuffer.create(self.source, 48000, 2, SR)
        buf.write(tone(440))
        self.addCleanup(buf.unlink)
        self.said = []
        self.runner = ProcessRunner(lambda *w: self.said.append(w), lambda: self.root, models={})
        self.addCleanup(self.runner.close)
        self.runner.set_source("amp", self.source)
        self.runner.set_target("amp", self.target)
        self.runner.set_setting("amp", "listen", ["1"])   # the full listen test: the analysis is tested here

        def gone(name=self.target):
            import _posixshmem
            for shm in (name, name + ".1"):  # a target is a pshmbuffer: its index and first memory
                try:
                    _posixshmem.shm_unlink("/bachmcp." + shm)
                except FileNotFoundError:
                    pass
        self.addCleanup(gone)

    def write(self, code):
        with open(os.path.join(self.root, "recipes", "amp.py"), "w", encoding="utf-8") as f:
            f.write(code)

    def test_listen_then_commit(self):
        text = self.runner.prompt_analysis("amp")
        self.assertIn("SOURCE (", text)
        self.assertRegex(text, r"partials   \(midicents, dB\) 690\d|partials   \(midicents, dB\) 689\d")
        self.assertNotIn("RESULT", text)
        self.write("# Half as long, an octave up.\nimport numpy as np\ndef process(x, sr, p):\n    return x[::2] * 0.5\n")
        heard = self.runner.listen("amp", os.path.join(self.root, "recipes", "amp.py"), {})
        self.assertTrue(heard["ok"], heard)
        self.assertIn("duration    1000 ms -> 500 ms", heard["changes"])
        self.assertIn("RESULT (not yet in Max)", heard["text"])
        self.assertEqual(self.said, [])                 # nothing said to Max yet
        with self.assertRaises(Exception):
            ShmBuffer(self.target)                      # and the target untouched
        self.runner.commit("amp")
        self.assertEqual(self.said[-1][:2], ("amp", "processed"))
        self.assertEqual(ShmBuffer(self.target + ".1").frames, 24000)
        self.assertIn("RESULT (", self.runner.prompt_analysis("amp"))  # later prompts see both

    def test_a_result_written_by_max_runner_is_described(self):
        self.assertNotIn("RESULT (", self.runner.prompt_analysis("amp"))  # nothing in the target yet
        poly = PShmBuffer.create(self.target)                             # as bachmcp.python's runner leaves it
        poly.append(tone(220)[:24000], sr=SR)
        self.assertIn(f"RESULT ({self.target}.1)", self.runner.prompt_analysis("amp"))

    def test_a_short_result_is_listened_to(self):
        self.write("# A 20 ms grain.\ndef process(x, sr, p):\n    return x[:960]\n")
        heard = self.runner.listen("amp", os.path.join(self.root, "recipes", "amp.py"), {})
        self.assertTrue(heard["ok"], heard)
        self.assertIn("spectrogram:", heard["text"])

    def test_a_failed_analysis_does_not_refuse_the_code(self):
        from bach_mcp.audio_processing import worker

        def broken(*_):
            raise RuntimeError("no such model")
        real, worker._analyse = worker._analyse, broken
        self.addCleanup(setattr, worker, "_analyse", real)
        self.addCleanup(worker._pending.clear)
        self.write("# Half.\ndef process(x, sr, p):\n    return x * 0.5\n")
        heard = worker.listen({"file": os.path.join(self.root, "recipes", "amp.py"), "spec": {}, "values": {},
                               "source": self.source, "target": self.target, "full_listen": True})
        self.assertTrue(heard["ok"], heard)
        self.assertEqual(heard["frames"], 48000)
        self.assertIn("the analysis failed (RuntimeError: no such model)", heard["text"])
        self.assertTrue(worker.commit({"target": self.target})["ok"])  # and the result is still kept

    def test_stop_when_idle_keeps_the_worker_and_what_it_listened_to(self):
        self.write("# Half.\ndef process(x, sr, p):\n    return x * 0.5\n")
        self.assertTrue(self.runner.listen("amp", os.path.join(self.root, "recipes", "amp.py"), {})["ok"])
        worker = self.runner._instances["amp"].worker
        self.runner.stop("amp")
        self.assertIs(self.runner._instances["amp"].worker, worker)
        self.assertTrue(self.runner.commit("amp"))
        self.assertEqual(self.said[-1][:2], ("amp", "processed"))
        said = len(self.said)
        self.assertFalse(self.runner.commit("amp"))       # nothing kept any more: False, nothing said
        self.assertEqual(len(self.said), said)            # (Max's runner then runs the recipe instead)

    def test_forget_ends_an_idle_worker(self):
        self.runner.prompt_analysis("amp")
        worker = self.runner._instances["amp"].worker
        self.assertIsNone(worker.poll())
        self.runner.forget("amp")
        self.assertIsNotNone(worker.poll())

    def test_a_failed_listen_is_said(self):
        self.write("# x\ndef process(x, sr, p):\n    return 1 / 0\n")
        heard = self.runner.listen("amp", os.path.join(self.root, "recipes", "amp.py"), {})
        self.assertFalse(heard["ok"])
        self.assertEqual(heard["line"], 3)
        self.assertIn("ZeroDivisionError", heard["error"])

    def test_analysis_off(self):
        self.runner.analysis = False
        self.assertEqual(self.runner.prompt_analysis("amp"), "")

    def test_no_memory(self):
        self.runner.set_source("amp", "t" + uuid.uuid4().hex[:10])
        self.assertIn("no sound (no bachmcp.shmbuffer~ named", self.runner.prompt_analysis("amp"))

    @needs_models
    def test_the_models_name_the_sound_and_measure_the_prompt(self):
        self.runner.models = MODELS
        self.runner.set_goal("amp", "a pure sine tone")
        text = self.runner.prompt_analysis("amp")
        self.assertRegex(text, r"is \(AudioSet\) \w")
        self.assertRegex(text, r"prompt match \(CLAP\) -?\d\.\d\d")

    def test_a_missing_model_is_named(self):
        self.runner.models = {"clap": os.path.join(AUDIO_MODELS_DIR, "nothing"), "clap_name": "laion-clap-small"}
        self.assertIn("laion-clap-small not downloaded (python py/main.py download laion-clap-small --use)", self.runner.prompt_analysis("amp"))


class HubTests(unittest.TestCase):
    def test_a_buffer_prompt_gets_the_sound(self):
        from bach_mcp.chat.hub import Hub
        from bach_mcp.tools.session import Target
        from bach_mcp.utilities.status import Status

        class Bridge:
            def send(self, text):
                return True

            def on_line(self, handler):
                pass

        hub = Hub(Bridge(), Status(Config(), Bridge(), "run"))
        self.addCleanup(hub.close)
        hub.processes.models = {}
        hub.processes.prompt_analysis = lambda name: "SOURCE: described"
        from bach_mcp.audio_processing.settings import BufferSettings
        said = hub._with_sound("a", Target("a", "buffer", "/tmp"), "into the jungle")   # the placed_time_limit always said
        self.assertEqual(said, "into the jungle\n\n" + BufferSettings().prompt_block() + "\n\nSOURCE: described")
        self.assertEqual(hub.processes._get("a").goal, "into the jungle")
        self.assertEqual(hub._with_sound("g", Target("g", "generator", "/tmp"), "a canon"), "a canon")


if __name__ == "__main__":
    unittest.main()
