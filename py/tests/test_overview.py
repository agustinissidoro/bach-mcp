"""overview.py: the chat page's quick look at a rendered option (numpy only), the worker's overview request and
the hub's reading of the file it makes."""

import json
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bach_mcp", "audio_processing"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bach_mcp", "audio_processing", "library"))

from bach_mcp.audio_processing import overview as ov  # noqa: E402

SR = 48000


def tone(hz: float, seconds: float, gain: float = 0.3) -> np.ndarray:
    t = np.arange(int(SR * seconds)) / SR
    return (gain * np.sin(2 * np.pi * hz * t)).astype(np.float32)


class AnalyseTest(unittest.TestCase):
    def test_wave_is_min_max_slices(self):
        w = ov.wave(tone(220, 1.0), 100)
        self.assertEqual(len(w), 100)
        self.assertTrue(all(lo <= hi for lo, hi in w))
        self.assertAlmostEqual(max(hi for _, hi in w), 0.3, places=2)

    def test_spectrogram_puts_a_tone_on_its_row(self):
        one = ov.analyse(tone(1000, 1.0), SR)
        ov._paint(one, 0.0)
        spec = one["spec"]
        data = np.frombuffer(__import__("base64").b64decode(spec["data"]), np.uint8).reshape(spec["bins"], spec["frames"])
        row = int(np.argmax(data.mean(axis=1)))
        freq = SR / 2 * 0.98
        centres = np.geomspace(ov.SPEC_FMIN, min(ov.SPEC_FMAX, freq), spec["bins"] + 2)[1:-1]
        self.assertLess(abs(np.log2(centres[row] / 1000.0)), 0.2)   # within a fifth of an octave

    def test_curves_follow_the_sound(self):
        y = np.concatenate([tone(200, 0.5), tone(4000, 0.5, 0.03)])
        c = ov.analyse(y, SR)["curves"]
        half = len(c["loudness_db"]) // 2
        self.assertGreater(np.mean(c["loudness_db"][:half - 1]), np.mean(c["loudness_db"][half + 1:]) + 10)
        self.assertGreater(np.mean(c["centroid_hz"][half + 1:]), np.mean(c["centroid_hz"][:half - 1]))

    def test_silence_has_no_centroid(self):
        c = ov.analyse(np.zeros(SR, np.float32), SR)["curves"]
        self.assertTrue(all(v is None for v in c["centroid_hz"]))

    def test_very_short_sound_does_not_fail(self):
        self.assertIsNone(ov.analyse(np.zeros(10, np.float32), SR)["spec"])


class BuildTest(unittest.TestCase):
    def test_canvas_layers_events_and_files(self):
        import audio_compose as ac
        canvas = ac.Canvas(SR, 2, 2000)
        sound = ac.Sound(tone(300, 0.4), SR, [{"path": "/x/bell.wav", "role": "metal"}], [{"op": "gain", "args": {"db": -3}}])
        canvas.layer("low", gain_db=-2).place(sound, 100, label="bell")
        canvas.layer("high").place(sound, 900)
        mix = canvas.render()
        layers = {lay.path: canvas.render(mute=[p.path for p in canvas.all_layers() if p.path != lay.path]) for lay in canvas.all_layers()}
        data = ov.build(mix, layers, SR, canvas=canvas, in_use={"files": [{"path": "/x/bell.wav", "name": "bell.wav", "origin": "file",
                                                                         "roles": ["metal"], "layers": ["low", "high"], "placed": 2}]})
        json.dumps(data)   # JSON-able, nothing numpy left
        self.assertEqual([r["path"] for r in data["layers"]], ["low", "high"])
        self.assertAlmostEqual(sum(r["share"] for r in data["layers"]), 1.0, places=1)
        self.assertEqual(len(data["events"]), 2)
        first = data["events"][0]
        self.assertEqual((first["layer"], first["label"], first["kind"]), ("low", "bell", "sound"))
        self.assertEqual(first["ops"][0]["op"], "gain")
        self.assertEqual(first["sources"][0]["role"], "metal")
        self.assertEqual(data["files"][0]["name"], "bell.wav")
        self.assertEqual(data["master"]["spec"]["frames"] * data["master"]["spec"]["bins"],
                         len(__import__("base64").b64decode(data["master"]["spec"]["data"])))

    def test_no_canvas_is_the_mix_only(self):
        data = ov.build(tone(440, 1.0), {}, SR)
        self.assertEqual((data["layers"], data["events"]), ([], []))
        self.assertIsNotNone(data["master"]["spec"])


class FileTest(unittest.TestCase):
    def test_write_read_clear(self):
        with tempfile.TemporaryDirectory() as folder:
            path = ov.path_of(folder, "pepe", 2)
            ov.write(path, {"option": 2})
            self.assertEqual(ov.read(path), {"option": 2})
            ov.write(ov.path_of(folder, "other", 1), {"option": 1})
            ov.making(folder, "pepe", 3, [3, 4])
            self.assertEqual(ov.making_now(folder, "pepe"), {"option": 3, "left": [3, 4]})
            ov.clear(folder, "pepe")
            self.assertIsNone(ov.making_now(folder, "pepe"))
            self.assertIsNone(ov.read(path))
            self.assertEqual(ov.read(ov.path_of(folder, "other", 1)), {"option": 1})
            ov.making(folder, "other", 2, [2])
            ov.making(folder, "other", None, [])
            self.assertIsNone(ov.making_now(folder, "other"))


class RunnerOverviewTest(unittest.TestCase):
    """After a batch the runner has the worker make each option's overview; the hub only reads it."""

    def test_after_a_batch_the_overview_file_is_there(self):
        import threading
        from test_buffer_panel_data import LAYERED, RunnerSoloTests
        from test_buffer_process import shm_name
        from bach_mcp.chat.hub import Hub
        from bach_mcp.utilities import scratch

        class Run(RunnerSoloTests):
            def runTest(self):
                pass

        t = Run()
        t.setUp()
        try:
            source, buf = t.memory()
            buf.array[:] = 0.1
            target = shm_name()
            t.cleanup_set(target)
            name = "o" + shm_name()[:10]
            with open(os.path.join(t.root, "recipes", f"{name}.py"), "w", encoding="utf-8") as f:
                f.write(LAYERED)
            with open(os.path.join(t.root, "recipes", f"{name}.json"), "w", encoding="utf-8") as f:
                json.dump({"description": "x", "params": {"x": {"type": "slider", "range": [0, 1], "value": 0.5}}}, f)
            t.runner.set_source(name, source)
            t.runner.set_target(name, target)
            t.runner.set_setting(name, "variations", ["1"])
            t.runner.panel(name, "run", [])
            self.assertTrue(t.processed.wait(60), t.said)
            path = ov.path_of(scratch.folder(t.root), name, 1)
            for _ in range(1200):
                if os.path.exists(path):
                    break
                threading.Event().wait(0.05)
            data = ov.read(path)
            self.assertIsNotNone(data, t.said)
            self.assertEqual([r["path"] for r in data["layers"]], ["hum", "hiss"])
            self.assertEqual(len(data["events"]), 2)
            hub = Hub.__new__(Hub)
            hub._lock, hub.playground = threading.RLock(), t.root
            self.assertEqual(hub.overview_of(name)["options"], [1])
            self.assertEqual(hub.overview_of(name, 1)["layers"][0]["path"], "hum")
            self.assertTrue(hub.overview_of("nothing", 1)["pending"])
            self.assertNotIn("making", hub.overview_of(name, 1))   # made: no marker left
        finally:
            t.doCleanups()


if __name__ == "__main__":
    unittest.main()
