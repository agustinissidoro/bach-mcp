"""The composing modules around the calls: one crossfade law, the event list (time), the voice (what
each event is), play (space and one room), scatter (the three joined), focus, frequency_shift and move. Each test checks the quality the call promises, not only
that it runs: levels kept, no repeats, physics right."""
import os
import sys
import unittest

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "bach_mcp", "audio_processing", "library"))

import numpy as np  # noqa: E402

import audio_compose as C  # noqa: E402
import audio_core as ac  # noqa: E402
import audio_engines as ae  # noqa: E402
import audio_events as S  # noqa: E402
import audio_treat as at  # noqa: E402

SR = 48000


def rms_db(y) -> float:
    return ac.to_db(float(np.sqrt(np.mean(np.asarray(y, dtype=np.float64) ** 2))))


def drop(hz: float) -> C.Sound:
    t = np.arange(int(0.08 * SR)) / SR
    return C.Sound((np.sin(2 * np.pi * hz * t) * np.exp(-t * 60))[:, None].astype(np.float32), SR, [{"path": f"{hz}"}])


class Crossfade(unittest.TestCase):
    def test_level_kept_for_alike_and_unrelated(self):
        rng = np.random.default_rng(0)
        a, b = rng.normal(0, 0.1, (SR, 1)), rng.normal(0, 0.1, (SR, 1))
        for other in (a, b):   # the same sound: equal gain; another: equal power
            y = ac.crossfade(a, other, SR, 500)
            mid = y[int(0.75 * SR) - 2000:int(0.75 * SR) + 2000]
            self.assertAlmostEqual(rms_db(mid), rms_db(a), delta=0.5)

    def test_then_uses_it(self):
        s = C.Sound(np.ones((1000, 1), np.float32) * 0.5, SR)
        y = s.then(s, crossfade_ms=10).samples
        self.assertAlmostEqual(float(y[:, 0].min()), 0.5, places=3)   # a constant stays constant


class Scatter(unittest.TestCase):
    def setUp(self):
        ac._chances["rng"] = np.random.default_rng(1)
        self.drops = [drop(f) for f in (800, 1200, 1500, 2100)]

    def test_density_follows_the_curve(self):
        on = S.onsets(10000, [[0, 2], [1, 40]], rng=np.random.default_rng(0))
        first = sum(1 for t, _ in on if t < 2000)
        last = sum(1 for t, _ in on if t >= 8000)
        self.assertGreater(last, first * 5)

    def test_regularity_one_is_a_grid(self):
        on = [t for t, _ in S.onsets(1000, 10, regularity=1, rng=np.random.default_rng(0))]
        self.assertTrue(np.allclose(np.diff(on), 100.0, atol=1.01))

    def test_bursts(self):
        on = S.onsets(10000, 4, bursts=[3, 6], burst_ms=[70, 150], rng=np.random.default_rng(0))
        self.assertTrue(any(i >= 2 for _, i in on))

    def test_shuffle_never_repeats(self):
        p = S.picks(200, 4, "shuffle", rng=np.random.default_rng(0))
        self.assertTrue(all(a != b for a, b in zip(p, p[1:])))
        self.assertEqual(sorted(p[:4]), [0, 1, 2, 3])

    def test_steady_keeps_the_heard_level(self):
        cv = C.Canvas(SR, length_ms=10000)
        cv.layer("rain").scatter(self.drops, density=[[0, 3], [0.3, 3], [0.7, 200], [1, 200]], steady=1,
                                 gain_spread_db=0)
        y = cv.render(peak_db=60)
        w = int(0.1 * SR)

        def loudest(a, b):
            return max(rms_db(y[i:i + w]) for i in range(int(a * SR), int(b * SR) - w, w // 4))
        self.assertAlmostEqual(loudest(0, 3), loudest(7, 10), delta=2.0)

    def test_times_and_sources(self):
        cv = C.Canvas(SR, length_ms=5000)
        ev = cv.layer("a").scatter(self.drops, density=5, start_ms=500)
        self.assertTrue(all(e["at_ms"] >= 500 for e in ev))
        again = cv.layer("b").scatter(self.drops[0], times=ev)
        self.assertEqual([e["at_ms"] for e in again], [e["at_ms"] for e in ev])
        placed = cv.manifest()["placed"]
        self.assertEqual(placed[0]["events"], len(ev))
        self.assertTrue(placed[0]["sources"])

    def test_voices_limit(self):
        ev = C.Canvas(SR, length_ms=3000).layer("a").scatter(self.drops, density=300, voices=2)
        live = [sum(1 for e in ev if e["at_ms"] <= t < e["at_ms"] + e["duration_ms"]) for t in range(0, 3000, 5)]
        self.assertLessEqual(max(live), 2)

    def test_needs_a_length(self):
        with self.assertRaises(ValueError):
            C.Canvas(SR).layer("a").scatter(self.drops)


class EventList(unittest.TestCase):
    def setUp(self):
        ac._chances["rng"] = np.random.default_rng(4)
        self.cv = C.Canvas(SR, length_ms=10000)

    def test_set_thin_every(self):
        ev = self.cv.events(density=20, regularity=1)
        ev.set("depth", [0.2, 0.6]).set("cents", [[0, -200], [1, 200]]).set("gain_db", -3)
        self.assertTrue(all(0.2 <= e["depth"] <= 0.6 for e in ev))
        self.assertLess(ev[0]["cents"], -150)
        self.assertGreater(ev[-1]["cents"], 150)
        dying = ev.thin([[0, 1], [0.5, 1], [1, 0]])
        self.assertLess(len(dying), len(ev))
        self.assertGreater(sum(1 for e in dying if e["at_ms"] < 5000), 3 * sum(1 for e in dying if e["at_ms"] >= 8000))
        self.assertEqual(len(ev.every(4)), len(ev[::4]))
        self.assertIsInstance(ev[:5], S.Events)

    def test_thinning_gets_quieter_density_does_not(self):
        t = np.arange(int(0.05 * SR)) / SR
        tick = C.Sound((np.sin(2 * np.pi * 900 * t) * np.exp(-t * 80))[:, None].astype(np.float32), SR)
        cv = C.Canvas(SR, length_ms=10000)
        ev = cv.events(density=80).thin([[0, 1], [0.5, 1], [1, 0.05]])
        cv.layer("a").play(ev, C.voice(tick, vary=0), steady=1, pan=0, voices=None)
        y = cv.render(peak_db=60)
        self.assertGreater(rms_db(y[1 * SR:4 * SR]), rms_db(y[8 * SR:10 * SR]) + 6)

    def test_times_from_another_list(self):
        a = self.cv.events(density=5)
        b = self.cv.events(times=a.every(2))
        self.assertEqual(b.times, a.every(2).times)


class VoiceTests(unittest.TestCase):
    def setUp(self):
        ac._chances["rng"] = np.random.default_rng(5)
        t = np.arange(int(0.4 * SR)) / SR
        self.bell = C.Sound((np.sin(2 * np.pi * 660 * t) * np.exp(-t * 8))[:, None].astype(np.float32), SR, [{"path": "b"}])
        self.noise = C.Sound((np.random.default_rng(0).normal(0, 0.2, len(t)) * np.exp(-t * 8))[:, None].astype(np.float32),
                             SR, [{"path": "n"}])

    def test_variants_differ_and_never_repeat(self):
        v = C.voice(self.bell, vary=0.5, variants=6).bind(SR)
        made = [v._variant(("s", 0), j) for j in range(6)]
        self.assertGreater(len({(len(m), round(float(np.abs(m).max()), 4)) for m in made}), 3)
        rng = np.random.default_rng(0)
        chosen = [v.render({"at_ms": 0}, ("s", 0), rng)[1]["variant"] for _ in range(50)]
        self.assertTrue(all(a != b for a, b in zip(chosen, chosen[1:])))

    def test_vary_zero_is_the_recording(self):
        v = C.voice(self.bell, vary=0.0).bind(SR)
        y = v._variant(("s", 0), 3)
        self.assertTrue(np.allclose(y, v.raw[0]))

    def test_position_blends_by_morph(self):
        cv = C.Canvas(SR, length_ms=4000)
        ev = cv.events(density=10, regularity=1).set("position", [[0, 0], [1, 1]])
        v = C.voice([self.bell, self.noise], pick="position")
        played = cv.layer("a").play(ev, v)
        between = [e for e in played if "with" in e and 0 < e["blend"] < 1]
        self.assertTrue(between)                       # events made between the two
        self.assertTrue(np.isfinite(cv.render()).all())

    def test_room_is_shared_and_longer(self):
        dry = C.Canvas(SR, length_ms=None)
        dry.layer("a").play(C.Canvas(SR, length_ms=2000).events(density=5), C.voice(self.bell))
        wet = C.Canvas(SR, length_ms=None)
        wet.layer("a").play(C.Canvas(SR, length_ms=2000).events(density=5), C.voice(self.bell), room=0.4, room_size=0.6)
        self.assertGreater(len(wet.render(silence_db=-90)), len(dry.render(silence_db=-90)))
        self.assertEqual(len(wet.manifest()["placed"]), 1)    # one placement, one room


class ManySources(unittest.TestCase):
    def setUp(self):
        ac._chances["rng"] = np.random.default_rng(6)
        t = np.arange(int(0.25 * SR)) / SR
        self.pool = [C.Sound((np.sin(2 * np.pi * f * t) * np.exp(-t * 12))[:, None].astype(np.float32), SR,
                             [{"path": str(f)}]) for f in (400, 700, 1100, 1700, 2500)]

    def test_hybrids_are_many_pairs(self):
        v = C.voice(self.pool, pick="hybrid", blend=[0.2, 0.8], hybrids=8).bind(SR)
        self.assertEqual(len(v.pool), 8)
        self.assertTrue(all(k[0] == "m" for k in v.pool))
        self.assertEqual(len({tuple(sorted(k[1:3])) for k in v.pool}), 8)    # never the same pair twice
        cv = C.Canvas(SR, length_ms=3000)
        played = cv.layer("a").play(cv.events(density=10), v)
        self.assertTrue(all("with" in e for e in played))
        self.assertTrue(np.isfinite(cv.render()).all())

    def test_an_event_says_what_it_is(self):
        cv = C.Canvas(SR, length_ms=2000)
        ev = cv.events(times=[100, 600, 1100])
        ev[0].update({"sound": 4})
        ev[1].update({"sound": 0, "with": 3, "blend": 0.5, "tone": -6, "decay_ms": 80})
        ev[2].update({"sound": 2, "variant": 3})
        played = cv.layer("a").play(ev, C.voice(self.pool, vary=0.5))
        self.assertEqual((played[0]["sound"], "with" in played[0]), (4, False))
        self.assertEqual((played[1]["sound"], played[1]["with"], played[1]["blend"]), (0, 3, 0.5))
        self.assertEqual((played[2]["sound"], played[2]["variant"]), (2, 3))
        with self.assertRaises(ValueError):
            cv.layer("b").play(cv.events(times=[10]).set("sound", 9), C.voice(self.pool))

    def test_treat_runs_once_per_pool_sound(self):
        calls = []
        v = C.voice(self.pool[:2], vary=0.4, treat=lambda s: calls.append(1) or s.gain(-6))
        cv = C.Canvas(SR, length_ms=3000)
        cv.layer("a").play(cv.events(density=20), v)
        self.assertEqual(len(calls), 2)

    def test_same_seed_same_sound(self):
        def once():
            C.rng({"seed": 3, "variation": 1})
            cv = C.Canvas(SR, length_ms=2000)
            cv.layer("a").play(cv.events(density=15), C.voice(self.pool, pick="hybrid", hybrids=4, vary=0.5))
            return cv.render()
        self.assertTrue(np.array_equal(once(), once()))

    def test_pieces_of_one_recording(self):
        long = np.concatenate([np.pad(p.samples, ((0, SR // 10), (0, 0))) for p in self.pool])
        got = C.Sound(long, SR, [{"path": "long"}]).pieces()
        self.assertEqual(len(got), 5)
        self.assertTrue(all(abs(g.ms - 250) < 60 for g in got))
        self.assertEqual(got[0].sources, [{"path": "long"}])


class Buses(unittest.TestCase):
    def setUp(self):
        ac._chances["rng"] = np.random.default_rng(7)
        t = np.arange(int(0.1 * SR)) / SR
        self.tick = C.Sound((np.sin(2 * np.pi * 1000 * t) * np.exp(-t * 50))[:, None].astype(np.float32), SR)

    def make(self, mute=()):
        import audio_plugins as ap
        cv = C.Canvas(SR)
        cv.bus("hall", lambda y: ap.space(y, SR, "room", 0.7, wet=1.0))
        a = cv.layer("a")
        a.place(self.tick, 0)
        a.send("hall", -6)
        b = cv.layer("b")
        b.play(C.Canvas(SR, length_ms=1000).events(times=[500]), C.voice(self.tick), room=0.5, send="hall")
        return cv

    def test_layers_share_one_room(self):
        cv = self.make()
        dry = C.Canvas(SR)
        dry.layer("a").place(self.tick, 0)
        self.assertGreater(len(cv.render(silence_db=-90)), len(dry.render(silence_db=-90)) + SR // 4)
        man = cv.manifest()["buses"]["hall"]
        self.assertEqual(sorted(man["fed_by"]), ["a", "b"])

    def test_muting_a_layer_mutes_its_send(self):
        cv = self.make()
        alone_b = cv.render(mute=["a"], silence_db=-90)
        cv2 = self.make()
        both = cv2.render(silence_db=-90)
        n = min(len(alone_b), len(both))
        self.assertLess(rms_db(alone_b[:n]), rms_db(both[:n]))

    def test_unknown_bus(self):
        cv = C.Canvas(SR)
        cv.layer("a").place(self.tick, 0)
        cv.layer("a").send("nowhere")
        with self.assertRaises(ValueError):
            cv.render()


class Focus(unittest.TestCase):
    def test_level_kept_through_changes(self):
        rng = np.random.default_rng(2)
        ac._chances["rng"] = rng
        cv = C.Canvas(SR, length_ms=8000)
        for n in "abc":
            cv.layer(n).place(C.Sound(rng.normal(0, 0.1, (8 * SR, 2)).astype(np.float32), SR), 0)
        plan = cv.focus(list("abc"), changes=5, glide=0.6, floor_db=-20)
        self.assertEqual(len(plan), 6)
        self.assertTrue(all(a[1] != b[1] for a, b in zip(plan, plan[1:])))
        y = cv.render()
        r = [rms_db(y[i:i + SR // 10]) for i in range(0, len(y) - SR // 10, SR // 10)]
        self.assertLess(max(r) - min(r), 1.0)
        self.assertIn("focus", cv.manifest())


class FrequencyShift(unittest.TestCase):
    def test_every_partial_moves_by_the_same_hz(self):
        t = np.arange(2 * SR) / SR
        h = sum(0.2 / k * np.sin(2 * np.pi * 200 * k * t) for k in range(1, 4))[:, None].astype(np.float32)
        y = at.frequency_shift(h, SR, 70)
        f = np.fft.rfftfreq(len(y), 1 / SR)
        peaks = sorted(np.round(f[np.argsort(np.abs(np.fft.rfft(y[:, 0])))[-3:]]))
        self.assertEqual(peaks, [270.0, 470.0, 670.0])
        self.assertAlmostEqual(rms_db(y), rms_db(h), delta=0.2)

    def test_curves_and_stereo(self):
        x = np.random.default_rng(0).normal(0, 0.1, (SR, 1)).astype(np.float32)
        y = at.frequency_shift(x, SR, [[0, -80], [1, 200]], stereo_hz=3)
        self.assertEqual(y.shape, (SR, 2))
        self.assertTrue(np.isfinite(y).all())


class Move(unittest.TestCase):
    def test_pass_by(self):
        ac._chances["rng"] = np.random.default_rng(0)
        t = np.arange(4 * SR) / SR
        tone = (0.3 * np.sin(2 * np.pi * 440 * t))[:, None].astype(np.float32)
        y = ae.move(tone, SR, pan=[[0, -1], [1, 1]], distance=[[0, 0.8], [0.5, 0.02], [1, 0.8]], doppler=1)

        def pitch(seg):
            S_ = np.abs(np.fft.rfft(seg[:, 0] * np.hanning(len(seg)), n=1 << 18))
            return np.fft.rfftfreq(1 << 18, 1 / SR)[S_.argmax()]
        self.assertGreater(pitch(y[int(0.3 * SR):SR]), 450)          # coming: higher
        self.assertLess(pitch(y[3 * SR:int(3.7 * SR)]), 430)         # going: lower
        self.assertGreater(rms_db(y[:SR, 0]), rms_db(y[:SR, 1]))     # from the left
        self.assertGreater(rms_db(y[3 * SR:4 * SR, 1]), rms_db(y[3 * SR:4 * SR, 0]))   # to the right
        self.assertGreater(len(y), len(tone))                        # its room's tail

    def test_a_method_of_a_sound(self):
        s = C.Sound(np.random.default_rng(0).normal(0, 0.1, (SR, 1)).astype(np.float32), SR)
        self.assertEqual(s.move(pan=0.5, distance=0.2).samples.shape[1], 2)
        self.assertEqual(s.frequency_shift(30).history[-1]["op"], "frequency_shift")


if __name__ == "__main__":
    unittest.main()
