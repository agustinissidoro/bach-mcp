"""audio_space (sp.): sounds placed, taken apart and made to ring among N speakers (2026-12-08: an 8-channel
buffer was filled by copying stereo round as L R L R; not every sound has to come out of every speaker).
Also the canvas's and the events' placement on more than 2 channels, the recipe check knowing sp, and the
cache every worker shares (one CLAP text vector, one copy of a database's matrices)."""
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bach_mcp.audio_processing import worker  # noqa: E402,F401  (puts the library on the path)

import audio_compose as C  # noqa: E402
import audio_corpus  # noqa: E402
import audio_space as sp  # noqa: E402

SR = 48000


def _tone(seconds=1.0, hz=440.0, level=0.1, channels=1):
    t = np.arange(int(SR * seconds)) / SR
    x = (level * np.sin(2 * np.pi * hz * t)).astype(np.float32)[:, None]
    return np.repeat(x, channels, axis=1)


def _rms(y):
    return np.sqrt((np.asarray(y, np.float64) ** 2).mean(axis=0))


def _total(y):
    return float(np.sqrt((_rms(y) ** 2).sum()))


class Layout(unittest.TestCase):
    def tearDown(self):
        sp.set_layout(None)

    def test_ring_and_stereo(self):
        self.assertEqual(sp.layout(8), [0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0])
        self.assertEqual(sp.layout(2), [330.0, 30.0])   # a stereo pair, not front and back
        sp.set_layout([0, 60, 120, 180, 240, 300])
        self.assertEqual(sp.layout(6)[1], 60.0)
        self.assertEqual(len(sp.layout(8)), 8)           # a layout of another count: the ring

    def test_directions(self):
        self.assertEqual(sp.directions(3), [0.0, 120.0, 240.0])
        self.assertEqual(sp.directions(4, (0, 90)), [315.0, 345.0, 15.0, 45.0])
        self.assertEqual(sp.directions(1, (90, 30)), [90.0])


class Panning(unittest.TestCase):
    def test_gains_keep_power_everywhere(self):
        g = sp.gains(np.arange(0, 360, 7.0), 8)
        np.testing.assert_allclose((g ** 2).sum(axis=-1), 1.0, atol=1e-5)

    def test_a_point_on_a_speaker(self):
        y = sp.place(_tone(), SR, az=90, n=8)
        r = _rms(y)
        self.assertEqual(int(np.argmax(r)), 2)            # channel 3 is at 90 degrees
        self.assertLess(np.delete(r, 2).max(), 1e-4)

    def test_between_two_speakers(self):
        r = _rms(sp.place(_tone(), SR, az=22.5, n=8))
        self.assertAlmostEqual(r[0], r[1], places=4)
        self.assertLess(np.delete(r, [0, 1]).max(), 1e-4)

    def test_a_height(self):
        r = _rms(sp.place(_tone(), SR, az=0, el=90, n=8))
        np.testing.assert_allclose(r, r.mean(), rtol=0.05)     # overhead on a ring: all round alike

    def test_moving_round(self):
        y = sp.place(_tone(2.0), SR, az=sp.orbit(0, 1), n=8)
        quarter = len(y) // 4
        loudest = [int(np.argmax(_rms(y[k * quarter:k * quarter + SR // 20]))) for k in range(4)]
        self.assertEqual(loudest, [0, 2, 4, 6])

    def test_spread_and_width_keep_the_level(self):
        x = _tone()
        point = _total(sp.place(x, SR, az=0, n=8))
        for y in (sp.place(x, SR, az=0, spread=90, n=8), sp.place(x, SR, az=0, spread=360, n=8)):
            self.assertAlmostEqual(_total(y), point, delta=point * 0.2)
        stereo = np.concatenate([x, 0.5 * x], axis=1)
        r = _rms(sp.place(stereo, SR, az=0, width=90, n=8))
        self.assertGreater(r[7], r[1])                    # left at -45, louder than right at +45

    def test_far_is_quieter(self):
        self.assertLess(_total(sp.place(_tone(), SR, distance=1.0, n=8)),
                        _total(sp.place(_tone(), SR, distance=0.0, n=8)))

    def test_a_sound_in_a_sound_out(self):
        s = sp.place(C.source(_tone(), SR), az=45, n=8)
        self.assertIsInstance(s, C.Sound)
        self.assertEqual(s.samples.shape[1], 8)
        self.assertEqual(s.history[-1]["op"], "sp.place")


class Decorrelation(unittest.TestCase):
    def test_copies_unlike_and_as_loud(self):
        rng = np.random.default_rng(1)
        x = (0.1 * rng.standard_normal((SR, 1))).astype(np.float32)
        y = sp.decorrelate(x, SR, 4, keep_below=0)
        r = _rms(y)
        np.testing.assert_allclose(r, r.mean(), rtol=0.15)
        c = np.corrcoef(y.T)
        self.assertLess(np.abs(c[np.triu_indices(4, 1)]).max(), 0.3)
        same = sp.decorrelate(x, SR, 2, amount=0.0)
        np.testing.assert_allclose(same[:, 0], same[:, 1], atol=1e-6)


class TakenApart(unittest.TestCase):
    def _clicks(self):
        rng = np.random.default_rng(0)
        x = np.zeros((SR * 2, 1), np.float32)
        for k in range(12):
            a = int(k * SR / 6)
            x[a:a + 4000, 0] += rng.standard_normal(4000) * np.exp(-np.arange(4000) / 600) * 0.3
        return x + _tone(2.0, 110, 0.05)

    def test_parts_sum_to_the_sound(self):
        x = self._clicks()
        for by, count in (("events", 4), ("split", 2), ("layers", 3)):
            parts = sp._parts(x, SR, by, count, 0, "round")
            self.assertEqual(len(parts), count)
            np.testing.assert_allclose(sum(parts), x, atol=1e-5, err_msg=by)

    def test_events_dealt_round(self):
        y = sp.deinterleave(self._clicks(), SR, by="events", count=4, n=8)
        r = _rms(y)
        self.assertTrue(all(r[[0, 2, 4, 6]] > 0.01), r)   # 4 directions round: 0 90 180 270
        self.assertTrue(all(r[[1, 3, 5, 7]] < 1e-3), r)

    def test_directions_given(self):
        y = sp.deinterleave(self._clicks(), SR, by="split", az=[0, 180], n=8)
        r = _rms(y)
        self.assertLess(np.delete(r, [0, 4]).max(), 1e-4)
        with self.assertRaises(ValueError):
            sp.deinterleave(self._clicks(), SR, by="split", az=[0, 90, 180], n=8)


class Spaces(unittest.TestCase):
    def test_upmix_and_spectral_spread(self):
        rng = np.random.default_rng(2)
        stereo = (0.1 * rng.standard_normal((SR, 2))).astype(np.float32)
        for y in (sp.upmix(stereo, SR, n=8), sp.spectral_spread(stereo, SR, n=8)):
            self.assertEqual(y.shape, (SR, 8))
            self.assertTrue(np.all(np.isfinite(y)))
            self.assertGreater(_rms(y).min(), 1e-3)       # all round

    def test_room_and_resonance_keep_the_level(self):
        x = _tone(0.5)
        x = np.concatenate([x, np.zeros((SR // 2, 1), np.float32)])
        for y in (sp.room(x, SR, decay_ms=600, n=8, wet=0.5, rng=np.random.default_rng(0)),
                  sp.resonate(x, SR, midicents=[6000, 6700], decay_ms=600, n=8, rng=np.random.default_rng(0))):
            self.assertEqual(y.shape[1], 8)
            self.assertGreater(_rms(y).min(), 1e-4)       # every speaker its own part
            self.assertAlmostEqual(_total(y), _total(x), delta=_total(x) * 0.6)

    def test_room_on_some_speakers(self):
        y = sp.room(_tone(0.3), SR, decay_ms=400, speakers=[1, 2], n=8, rng=np.random.default_rng(0))
        self.assertLess(_rms(y)[2:].max(), 1e-6)


class RoutedAllRound(unittest.TestCase):
    """The stereo rooms on more than 2 channels: a room all round from where the sound is, not a pair at a
    time (his call 2026-12-08); a recorded space still a pair at a time; 2 channels as before."""

    def _point(self):
        x = np.zeros((SR, 1), np.float32)
        x[:SR // 4] = _tone(0.25)
        return x, sp.place(x, SR, az=90, n=8)

    def test_heard_from(self):
        _, y = self._point()
        self.assertAlmostEqual(sp.heard_from(y), 90.0, places=3)
        self.assertEqual(sp.heard_from(np.ones((100, 8), np.float32)), 0.0)

    def test_rooms_all_round(self):
        import audio_plugins as ap
        import audio_treat as at
        _, y = self._point()
        for name, made in (("at.room", lambda: at.room(y, SR, 800, wet=0.4)),
                           ("at.reverb", lambda: at.reverb(y, SR, 0.3)),
                           ("at.distance", lambda: at.distance(y, SR, 0.6)),
                           ("ap.space", lambda: ap.space(y, SR, "hall", 0.3, 0.3)),
                           ("s.space", lambda: C.source(y, SR).space("plate", wet=0.3).samples)):
            r = _rms(made())
            self.assertEqual(len(r), 8, name)
            self.assertGreater(r.min(), 1e-4, f"{name}: every speaker rings {r}")
            self.assertEqual(int(np.argmax(r)), 2, f"{name}: loudest where the sound is {r}")

    def test_recorded_space_and_stereo_as_before(self):
        import audio_plugins as ap
        import audio_treat as at
        x, y = self._point()
        r = _rms(ap.space(y, SR, "room", ir=np.random.default_rng(0).standard_normal((4800, 1)).astype(np.float32)
                          * np.exp(-np.arange(4800) / 800.0)[:, None]))
        self.assertLess(np.delete(r, [2, 3]).max(), 1e-6)   # a pair at a time: only the pair 3-4 sounds
        self.assertEqual(at.room(np.repeat(x, 2, 1), SR, 800).shape[1], 2)

    def test_users_plugin_kept_by_pairs(self):
        import audio_plugins as ap
        from unittest import mock
        _, y = self._point()
        calls = []

        def plugin(x, sr, *a, **k):
            calls.append(np.asarray(x).shape[1])
            return np.asarray(x) * 0.5

        with mock.patch.object(ap, "_preferred_entry", return_value={"name": "his verb"}), \
                mock.patch.object(ap, "_by_plugin", side_effect=lambda job, ch, x, sr, *a: plugin(x, sr)):
            out = ap.space(y, SR, "hall", 0.3, 0.3)
        self.assertEqual(calls, [2, 2, 2, 2])                  # his stereo plugin, a pair at a time
        self.assertEqual(out.shape[1], 8)
        with mock.patch.object(ap, "_preferred_entry", return_value=None):
            self.assertEqual(int(np.argmax(_rms(ap.space(y, SR, "hall", 0.3, 0.3)))), 2)   # none: all round

    def test_widen_keeps_channels(self):
        import audio_treat as at
        rng = np.random.default_rng(4)
        same = np.repeat((0.1 * rng.standard_normal((SR, 1))).astype(np.float32), 8, axis=1)
        y = at.widen(same, SR, 1.0)
        self.assertEqual(y.shape, (SR, 8))
        self.assertLess(abs(np.corrcoef(y[:, 0], y[:, 1])[0, 1]), 0.5)
        np.testing.assert_allclose(_rms(y), _rms(same), rtol=0.15)


class OnTheCanvas(unittest.TestCase):
    def setUp(self):
        self.kept = C.CHANNELS[0]
        C.CHANNELS[0] = 8

    def tearDown(self):
        C.CHANNELS[0] = self.kept

    def test_said_nothing(self):
        c = C.Canvas(SR, length_ms=1000)
        c.place(C.source(np.concatenate([_tone(), 0.5 * _tone()], 1), SR))
        r = _rms(c.render())
        self.assertLess(r[2:7].max(), 1e-4)              # in front, not copied round as L R L R
        self.assertGreater(r[7], r[1])                    # left at -30, right at +30
        c = C.Canvas(SR, length_ms=1000)
        c.place(C.source(_tone(channels=8), SR))
        self.assertGreater(_rms(c.render()).min(), 0.01)  # already 8 channels: as it is

    def test_place_and_layer(self):
        c = C.Canvas(SR, length_ms=1000)
        c.place(C.source(_tone(), SR), az=90)
        self.assertEqual(int(np.argmax(_rms(c.render()))), 2)
        c = C.Canvas(SR, length_ms=1000)
        c.layer("back", az="behind", spread=90).place(C.source(_tone(), SR))
        r = _rms(c.render())
        self.assertLess(np.delete(r, [3, 4, 5]).max(), 1e-4)
        space = c.layers["back"].placed[0]["space"]
        self.assertEqual((space["az"], space["spread"]), ("behind", 90))

    def test_two_channels_as_before(self):
        C.CHANNELS[0] = 2
        c = C.Canvas(SR, length_ms=1000)
        c.place(C.source(_tone(), SR))
        r = _rms(c.render())
        self.assertAlmostEqual(r[0], r[1], places=5)
        c = C.Canvas(SR, length_ms=1000)
        c.place(C.source(_tone(), SR), az=-30)
        self.assertLess(_rms(c.render())[1], 1e-4)

    def test_events_by_direction(self):
        import audio_events
        ev = audio_events.Events([{"at_ms": 0.0, "az": 90.0}, {"at_ms": 300.0, "pan": 1.0}], 1000.0)
        voice = C.voice([C.source(_tone(0.2), SR)])
        y, _, played, _ = audio_events.play(ev, voice, SR, channels=8, steady=0.0)
        first, second = y[:SR // 10], y[int(SR * 0.3):int(SR * 0.4)]
        self.assertEqual(int(np.argmax(_rms(first))), 2)      # az 90: channel 3
        self.assertEqual(int(np.argmax(_rms(second))), 4)     # pan 1: 180 degrees, behind


class TheScene(unittest.TestCase):
    """Composed as a space, heard through the speakers last (his call 2026-12-08)."""

    def setUp(self):
        self.kept = C.CHANNELS[0]
        C.CHANNELS[0] = 8

    def tearDown(self):
        C.CHANNELS[0] = self.kept
        sp.set_layout(None)

    def _burst(self, seconds=1.0):
        x = np.zeros((int(SR * seconds), 1), np.float32)
        k = min(SR // 4, len(x))
        x[:k] = (0.1 * np.random.default_rng(0).standard_normal((k, 1))).astype(np.float32)
        return x

    def test_distance_in_metres(self):
        near, far = sp.place(self._burst(), SR, distance=2.0, n=8), sp.place(self._burst(), SR, distance=8.0, n=8)
        self.assertAlmostEqual(_total(far) / _total(near), 0.25, delta=0.03)   # 1/r (a little darker too)
        late = np.flatnonzero(np.abs(far).max(axis=1) > 1e-6)[0]
        self.assertAlmostEqual(late, round(6.0 / sp.SPEED_OF_SOUND * SR), delta=2)   # 6 m more of air: later

    def test_moving_away_bends_down(self):
        tone = _tone(2.0, 1000.0)
        y = sp.place(tone, SR, distance=[[0, 2.0], [1, 100.0]], n=8)[:, 0]
        spectrum = np.abs(np.fft.rfft(y[SR // 2:SR * 3 // 2] * np.hanning(SR)))
        self.assertLess(np.argmax(spectrum) * SR / len(spectrum) / 2, 990.0)   # going away: lower (Doppler)

    def test_rooms(self):
        for kind in sp.ROOMS:
            room = sp.Room(kind)
            self.assertIn("decay_ms", room.said())
        hall = sp.Room("hall")
        self.assertGreater(hall.decay_ms, 1500.0)
        self.assertGreater(hall.critical_m, sp.Room("room").critical_m)
        y = sp.place(self._burst(), SR, az=90, room="hall", n=8)
        r = _rms(y)
        self.assertEqual(int(np.argmax(r)), 2)
        self.assertGreater(r.min(), 1e-3)                        # the room all round
        self.assertGreater(len(y), SR * 2)                       # its tail
        with self.assertRaises(ValueError):
            sp.Room("kitchen")

    def test_farther_is_more_room(self):
        def ratio(d):
            dry = _total(sp.place(self._burst(), SR, distance=d, n=8))
            wet = _total(sp.place(self._burst(), SR, distance=d, room="hall", n=8))
            return dry / wet
        self.assertGreater(ratio(2.0), ratio(20.0))

    def test_one_room_for_the_canvas(self):
        c = C.Canvas(SR, length_ms=3000)
        c.scene("hall")
        c.layer("near").place(C.source(self._burst(), SR), az=90)
        c.layer("far", distance=20).place(C.source(self._burst(), SR), at_ms=1000, az=-90)
        y = c.render()
        self.assertGreater(_rms(y).min(), 1e-3)                  # the tail in every speaker
        quiet = C.Canvas(SR, length_ms=3000)
        quiet.layer("near").place(C.source(self._burst(), SR), az=90)
        self.assertLess(_rms(quiet.render())[6], 1e-6)           # no room: nothing behind on the left

    def test_events_feed_the_room(self):
        import audio_events
        c = C.Canvas(SR, length_ms=2000)
        c.scene("church")
        ev = audio_events.Events([{"at_ms": 0.0, "az": 180.0, "distance": 4.0}], 500.0)
        c.play(ev, C.voice([C.source(self._burst(0.2), SR)]))
        y = c.render()
        self.assertGreater(_rms(y[SR:]).min(), 1e-4)             # a second later: the church still rings

    def test_same_scene_any_layout(self):
        def scene():
            c = C.Canvas(SR, length_ms=1500)
            c.scene("studio")
            c.place(C.source(self._burst(), SR), az=-90, distance=3.0)
            return c.render()
        for n in (2, 8, 16):
            C.CHANNELS[0] = n
            y = scene()
            self.assertEqual(y.shape[1], n)
            self.assertTrue(np.all(np.isfinite(y)))
        C.CHANNELS[0] = 8
        sp.set_layout([[0, 0], [90, 0], [180, 0], [270, 0], [45, 45], [135, 45], [225, 45], [315, 45]])
        self.assertTrue(sp._is_3d(8))
        r = _rms(sp.place(_tone(), SR, az=0, el=90, n=8))
        self.assertLess(r[:4].max(), 1e-4)                        # overhead: the upper ring only
        self.assertEqual(int(np.argmax(_rms(sp.place(_tone(), SR, az=270, n=8)))), 3)

    def test_parts_in_the_space(self):
        s = C.source(self._burst(2.0), SR)
        got = sp.parts(s, by="split")
        self.assertEqual(len(got), 2)
        self.assertIsInstance(got[0], C.Sound)
        np.testing.assert_allclose(got[0].samples + got[1].samples, s.samples, atol=1e-5)
        c = C.Canvas(SR, length_ms=2000)
        for part, az in zip(got, (0, 180)):
            c.place(part, az=az)
        r = _rms(c.render())
        self.assertLess(np.delete(r, [0, 4]).max(), 1e-4)


class TheRecipeCheck(unittest.TestCase):
    def test_sp_is_known(self):
        from bach_mcp.tools.buffer_process_tools import static_check
        fine = ("# a tone round the room\nimport audio_compose\nimport audio_space as sp\n\n"
                "def process(x, sr, p):\n    s = audio_compose.source(x, sr)\n"
                "    canvas = audio_compose.Canvas(sr)\n    canvas.scene(\"hall\", decay_ms=3000)\n"
                "    canvas.place(s, az=sp.orbit(0, 1), el=30, distance=6.0, spread=40)\n"
                "    canvas.place(sp.place(s, az=90, room=sp.Room(\"cave\")), _as_is=False)\n"
                "    return canvas\n")
        self.assertTrue(static_check(fine, set())["ok"], static_check(fine, set()))
        wrong = fine.replace("sp.place(s, az=", "sp.plase(s, az=")
        found = static_check(wrong, set())
        self.assertFalse(found["ok"])
        self.assertIn("plase", found["error"])

    def test_in_the_sheet(self):
        from bach_mcp.tools import library_api
        text = library_api.space_sheet()   # only in the speakers part: a stereo sheet has no sp
        self.assertIn("import audio_space as sp", text)
        self.assertIn("sp.deinterleave(", text)
        self.assertNotIn("import audio_space", library_api.sheet())

    def test_skill_part_only_with_speakers(self):
        from bach_mcp.audio_processing.settings import BufferSettings
        self.assertNotIn("speakers", BufferSettings().skill_conditions())
        self.assertIn("speakers", BufferSettings(channels=8).skill_conditions())


class SharedCache(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.kept = audio_corpus.SHARED_CACHE
        audio_corpus.SHARED_CACHE = self.folder.name

    def tearDown(self):
        audio_corpus.SHARED_CACHE = self.kept
        self.folder.cleanup()

    def test_arrays_made_once_and_mapped(self):
        made = []

        def build():
            made.append(1)
            return {"m": np.arange(12, dtype=np.float32).reshape(3, 4)}

        a = audio_corpus.shared_arrays("test", "one", build)
        b = audio_corpus.shared_arrays("test", "one", build)
        self.assertEqual(len(made), 1)
        np.testing.assert_array_equal(a["m"], b["m"])
        self.assertIsInstance(b["m"], np.memmap)
        audio_corpus.shared_arrays("test", "two", build)   # a new stamp: made again, the old ones dropped
        self.assertEqual(len(made), 2)
        self.assertEqual(len([d for d in os.listdir(os.path.join(self.folder.name, "arrays"))
                              if os.path.isdir(os.path.join(self.folder.name, "arrays", d))]), 1)

    def test_text_vector_computed_once(self):
        calls = []

        def compute():
            calls.append(1)
            return np.ones(4, np.float32)

        a = audio_corpus.shared_text_vector("m", "glass", compute)
        b = audio_corpus.shared_text_vector("m", "glass", compute)
        self.assertEqual(len(calls), 1)
        np.testing.assert_array_equal(a, b)


if __name__ == "__main__":
    unittest.main()
