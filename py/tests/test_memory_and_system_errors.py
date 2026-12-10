"""Memory: placed sounds kept at their own channels, freed memory given back, workers within one budget; and
failures that are bach-mcp's own, not the recipe's, said so to the model (2026-12-08)."""
import os
import sys
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bach_mcp.audio_processing import runner as runner_mod  # noqa: E402
from bach_mcp.audio_processing import worker  # noqa: E402
from bach_mcp.tools import buffer_process_tools as tools  # noqa: E402

import audio_compose  # noqa: E402
import audio_core as ac  # noqa: E402
import audio_space as sp  # noqa: E402
import audio_treat as at  # noqa: E402

SR = 48000


class PlacedTest(unittest.TestCase):
    def test_kept_at_its_own_channels_mixed_as_before(self):
        rng = np.random.default_rng(3)
        x = (rng.standard_normal((SR, 2)) * 0.1).astype(np.float32)
        canvas = audio_compose.Canvas(SR, channels=8)
        pan = [[0, -1.0], [1, 0.5]]
        canvas.place(audio_compose.Sound(x, SR), at_ms=100, gain_db=-3, pan=pan, fade_in_ms=20, fade_out_ms=30)
        canvas.place(audio_compose.Sound(x[:, :1], SR), at_ms=0)
        kept = [p for _, p in canvas._own]
        self.assertEqual([k.samples.shape[1] for k in kept], [2, 1], "kept as they came, not spread over 8")
        # the mix as it was made before: each spread over the channels when placed, then added
        before = np.zeros((SR + ac.ms(SR, 100), 8), np.float32)
        first = ac.fade(at.pan(x, pan, sr=SR, channels=8) * ac.db(-3), SR, 20, 30)
        before[ac.ms(SR, 100):ac.ms(SR, 100) + len(first)] += first
        # said nothing on 8 channels: a point in front (audio_space), no longer copied to all 8
        second = sp.place(ac.fade(x[:, :1], SR, 2.0, 10.0), SR, n=8, seed=1)
        before[:len(second)] += second
        mixed = canvas._mix(0, frozenset(), None)
        self.assertEqual(mixed.shape, before.shape)
        self.assertTrue(np.allclose(mixed, before, atol=1e-6))


class MemoryTest(unittest.TestCase):
    def test_freed_memory_given_back(self):
        if not worker._resident_bytes():
            self.skipTest("resident memory not readable here")
        a = np.ones(200_000_000 // 4, np.float32)
        a += 1
        before = worker._resident_bytes()
        del a
        worker.give_back_memory()
        self.assertLess(worker._resident_bytes(), before - 100 * 2 ** 20)

    def test_limit_from_the_runner(self):
        kept = dict(worker._memory)
        try:
            worker._take_memory_limit({"memory_limit_gb": 3})
            self.assertEqual(worker.memory_limit(), 3 * 2 ** 30)
        finally:
            worker._memory.update(kept)

    def test_fewer_workers_for_a_heavy_recipe(self):
        with mock.patch("bach_mcp.utilities.cores.memory_gb", return_value=48), \
             mock.patch("bach_mcp.utilities.cores.strong_cores", return_value=12), \
                mock.patch.dict(os.environ, {"BACH_MCP_WORKERS": ""}):
            R = runner_mod.ProcessRunner
            self.assertEqual(R._slot_count(runner_mod.WORKER_GB), 6)
            self.assertEqual(R._slot_count(4.0), 3)    # 12 GB of budget, 4 GB each
            self.assertEqual(R._slot_count(30.0), 1)
            self.assertEqual(R._slot_count(1.0), runner_mod.MOST_SLOTS)


class SystemErrorTest(unittest.TestCase):
    def test_the_workers_own_failure_is_marked(self):
        try:
            np.zeros(3).reshape(2, 2)
        except ValueError as exc:
            said = worker._failure(exc)
        self.assertTrue(said["system"])
        self.assertIn("where", said)
        self.assertNotIn("system", worker._failure(worker.ProcessError("NameError: x", 3)))

    def test_answer_tells_the_model_to_stop(self):
        said = tools.system_error_answer({"error": "ValueError: Audio must have five channels or less.",
                                          "where": "util.py valid_audio line 30"})
        self.assertIn("not in your recipe", said)
        self.assertIn("do not send the recipe again", said)

    def test_same_error_after_a_change_is_repeated(self):
        tools._last_error.pop("t", None)
        self.assertFalse(tools.repeated_error("t", "6 options fail: 1) ValueError at line 12", "a"))
        self.assertFalse(tools.repeated_error("t", "6 options fail: 1) ValueError at line 12", "a"), "same code")
        self.assertTrue(tools.repeated_error("t", "6 options fail: 1) ValueError at line 14", "b"))
        self.assertFalse(tools.repeated_error("t", "NameError: y", "c"))
        tools._last_error.pop("t", None)


if __name__ == "__main__":
    unittest.main()
