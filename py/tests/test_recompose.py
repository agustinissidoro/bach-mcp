"""Recompose: the treatments, the database read from Python, sounds that keep their sources, and a
recipe rendered into variations with their manifests."""

import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest

import numpy as np
import soundfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROCESSING = os.path.join(HERE, "..", "bach_mcp", "audio_processing")
sys.path.insert(0, os.path.join(PROCESSING, "library"))
sys.path.insert(0, os.path.join(HERE, ".."))

import audio_compose  # noqa: E402
import audio_core as ac  # noqa: E402
import audio_corpus  # noqa: E402
import audio_treat as at  # noqa: E402
from bach_mcp.audio_processing import recompose, recipe_spec, worker  # noqa: E402
from bach_mcp.utilities import scratch  # noqa: E402

SR = 48000


def tone(hz=220.0, seconds=1.0, channels=1):
    t = np.arange(int(SR * seconds)) / SR
    x = sum(0.25 / k * np.sin(2 * np.pi * hz * k * t) for k in range(1, 8)) * np.exp(-t * 2)
    return np.repeat(x[:, None], channels, axis=1).astype(np.float32)


def noise(seconds=1.0, seed=0):
    return np.random.default_rng(seed).uniform(-0.3, 0.3, (int(SR * seconds), 1)).astype(np.float32)


def peak_hz(x):
    S, f, _ = ac.stft(x, SR)
    return float(f[np.argmax(np.abs(S).mean(axis=(0, 2)))])


def centroid(x):
    S, f, _ = ac.stft(x, SR)
    m = np.abs(S).mean(axis=(0, 2))
    return float((m * f).sum() / m.sum())


def rms_db(x):
    return 20 * float(np.log10(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2)) + 1e-12))


def bin_db(x, hz):
    S, f, _ = ac.stft(x, SR)
    m = np.abs(S).mean(axis=(0, 2))
    return 20 * float(np.log10(m[int(np.argmin(np.abs(f - hz)))] + 1e-12))


def pings(seconds=6.0, every=1.5, seed=0):
    """Short decaying tones every `every` s: a dry sound, and where its direct parts and tails are."""
    rng = np.random.default_rng(seed)
    dry = np.zeros(int(SR * seconds))
    t = np.arange(int(0.25 * SR)) / SR
    starts = np.arange(0.2, seconds - 1.0, every)
    for k, at_s in enumerate(starts):
        burst = np.sin(2 * np.pi * (300 + 150 * k) * t) * np.exp(-t / 0.06) + rng.normal(0, 0.3, len(t)) * np.exp(-t / 0.01)
        dry[int(at_s * SR):int(at_s * SR) + len(t)] += burst
    return dry, starts


def in_a_room(dry, rt, seed=1):
    from scipy.signal import fftconvolve
    rng = np.random.default_rng(seed)
    tt = np.arange(int(rt * 1.2 * SR)) / SR
    ir = rng.normal(0, 1, len(tt)) * np.exp(-3 * np.log(10) * tt / rt)
    ir /= np.sqrt((ir ** 2).sum())
    ir[0] = 0.35
    y = fftconvolve(dry, ir)[:len(dry)]
    return (y / np.abs(y).max() * 0.5).astype(np.float32)[:, None]


def direct_and_tail_db(y, starts):
    y = np.asarray(y)[:, 0].astype(np.float64) ** 2
    near, late = np.zeros(len(y), bool), np.zeros(len(y), bool)
    for at_s in starts:
        i = int(at_s * SR)
        near[i:i + int(0.08 * SR)] = True
        late[i + int(0.4 * SR):i + int(1.4 * SR)] = True
    return 10 * np.log10(y[near].mean()), 10 * np.log10(y[late].mean())


def make_database(folder):
    """A database as bachmcp.database writes it, with the few columns the tests read: three files,
    each a file unit and two events."""
    path = os.path.join(folder, "test.db")
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE files(id INTEGER PRIMARY KEY, path TEXT UNIQUE NOT NULL, name TEXT, state TEXT, duration_ms REAL);
        CREATE TABLE units(id INTEGER PRIMARY KEY, file INTEGER, level TEXT, parent INTEGER, start_ms REAL, end_ms REAL,
                           duration_ms REAL, centroid_mean REAL, pitch REAL, envelope TEXT, mfcc_mean BLOB);
    """)
    db.execute("INSERT INTO meta VALUES ('settings', ?)", (json.dumps({"clap": "none"}),))
    db.execute("INSERT INTO meta VALUES ('vectors', 'float16')")
    unit = 0
    for f, (name, hz) in enumerate((("low.wav", 110.0), ("mid.wav", 220.0), ("high.wav", 880.0)), start=1):
        wav = os.path.join(folder, name)
        soundfile.write(wav, tone(hz, 1.0, 2), SR, subtype="FLOAT")
        db.execute("INSERT INTO files VALUES (?, ?, ?, 'ok', 1000)", (f, wav, name))
        unit += 1
        parent = unit
        mfcc = lambda v: np.full(4, v, dtype="<f2").tobytes()
        db.execute("INSERT INTO units VALUES (?, ?, 'file', NULL, 0, 1000, 1000, ?, ?, NULL, ?)", (unit, f, hz * 3, None, mfcc(f)))
        for k, (a, b) in enumerate(((0, 400), (400, 1000))):
            unit += 1
            db.execute("INSERT INTO units VALUES (?, ?, 'event', ?, ?, ?, ?, ?, ?, ?, ?)",
                       (unit, f, parent, a, b, b - a, hz * (3 + k), 6900 + 1200 * np.log2(hz / 440), "impulse" if k == 0 else "sustained", mfcc(f + k * 0.1)))
    db.commit()
    db.close()
    return path


class TreatTests(unittest.TestCase):
    def check(self, y, frames=None, channels=None):
        self.assertEqual(y.dtype, np.float32)
        self.assertEqual(y.ndim, 2)
        self.assertTrue(np.isfinite(y).all())
        if frames is not None:
            self.assertEqual(len(y), frames)
        if channels is not None:
            self.assertEqual(y.shape[1], channels)

    def test_time_and_pitch(self):
        x = tone(220, 1.0, 2)
        self.check(at.stretch(x, SR, 2.0), SR * 2, 2)
        self.check(at.fit(x, SR, 300), ac.ms(SR, 300), 2)
        self.assertAlmostEqual(peak_hz(at.stretch(x, SR, 2.0)), 220, delta=25)   # the pitch is kept
        self.assertAlmostEqual(peak_hz(at.pitch(x, SR, 1200)), 440, delta=25)
        self.check(at.pitch(x, SR, 1200), SR, 2)                                  # and the length
        self.assertAlmostEqual(peak_hz(at.tune(x, SR, 5700, 6900)), 440, delta=25)
        self.check(at.varispeed(x, SR, -1200), SR * 2, 2)
        self.assertAlmostEqual(peak_hz(at.varispeed(x, SR, -1200)), 110, delta=25)
        self.check(at.glide(x, SR, 0, -1200), SR, 2)
        self.assertTrue(np.array_equal(at.reverse(at.reverse(x)), x))

    def test_formant_moves_the_colour_not_the_pitch(self):
        x = tone(220)
        up, down = at.formant(x, SR, 600), at.formant(x, SR, -600)
        self.check(up, SR)
        self.assertGreater(centroid(up), centroid(x) * 1.1)
        self.assertLess(centroid(down), centroid(x) * 0.9)
        harmonic = peak_hz(up) / 220                                    # its loudest partial is still one of 220 Hz's
        self.assertAlmostEqual(harmonic, round(harmonic), delta=0.12)

    def test_layers(self):
        x = tone(220) + noise() * 0.5
        h, p = at.split(x, SR)
        self.check(h, SR)
        self.check(p, SR)
        self.assertLess(centroid(h), centroid(p))                     # the tone is the harmonic part
        self.assertLess(float(np.abs(h + p - x).max()), 1e-3)         # together they are the sound
        parts = at.layers(x, SR, 3)
        self.assertEqual(len(parts), 3)
        self.assertLess(float(np.abs(sum(parts) - x).max()), 1e-3)
        self.assertLess(centroid(at.band(noise(), SR, None, 1000)), 1000)
        self.check(at.attack(x, SR, 80), ac.ms(SR, 80))
        self.check(at.body(x, SR, 80), SR - ac.ms(SR, 80))

    def test_one_sound_through_another(self):
        t, n = tone(220), noise()
        coloured = at.cross(n, t, SR)                                  # noise with the tone's colour
        self.check(coloured, SR, 1)
        self.assertLess(centroid(coloured), centroid(n) * 0.5)
        self.assertGreater(centroid(at.cross(t, n, SR)), centroid(t) * 2)
        middle = at.morph(t, n, SR, 0.5)
        self.assertTrue(centroid(t) < centroid(middle) < centroid(n))
        self.check(at.convolve(t, n[:4800]), SR + 4800 - 1)
        self.assertLess(centroid(at.match_spectrum(n, t, SR)), centroid(n))
        held = at.freeze(t, SR, 100, 3000)
        self.check(held, ac.ms(SR, 3000))
        self.assertAlmostEqual(peak_hz(held), 220, delta=25)
        self.assertGreater(float(np.abs(held[-SR // 2:]).max()), 0.01)   # it does not die away
        self.check(at.blur(t, SR, 200), SR)

    def test_envelope_and_level(self):
        t, n = tone(220), noise()
        env = at.envelope(t, SR)
        self.assertEqual(env.shape, (SR,))
        shaped = at.match_envelope(n, t, SR)
        self.assertGreater(float(np.abs(shaped[:4800]).max()), 4 * float(np.abs(shaped[-4800:]).max()))
        self.assertLess(float(np.abs(at.decay(n, SR, 200)[-4800:]).max()), 1e-3)
        self.assertLess(float(np.abs(at.swell(n, SR, 500)[:480]).max()), 0.01)
        self.assertAlmostEqual(at.loudness(at.match_loudness(n, SR, -30.0), SR), -30.0, delta=0.5)
        self.assertAlmostEqual(at.loudness(at.match_loudness(t, SR, n * 0.1), SR), at.loudness(n * 0.1, SR), delta=0.5)

    def test_grains_and_space(self):
        x = tone(220)
        cloud = at.granulate(x, SR, 3000, 60, 40, 1.0, 50, 1.0, np.random.default_rng(1))
        self.check(cloud, ac.ms(SR, 3000), 2)
        again = at.granulate(x, SR, 3000, 60, 40, 1.0, 50, 1.0, np.random.default_rng(1))
        self.assertTrue(np.array_equal(cloud, again))                  # the same generator, the same cloud
        self.check(at.loop(x[:SR // 4], SR, 2000, 50), ac.ms(SR, 2000))
        self.check(at.stutter(x, SR, 100, 5), ac.ms(SR, 100) * 5)
        self.assertGreater(len(at.reverb(x, SR, 0.5, 0.3)), SR)
        stereo = np.concatenate([x, noise()], axis=1)
        mono = at.width(stereo, 0)
        self.assertTrue(np.allclose(mono[:, 0], mono[:, 1], atol=1e-6))
        left = at.pan(x, -1)
        self.assertLess(float(np.abs(left[:, 1]).max()), 1e-6)
        import pedalboard
        self.check(at.fx(x, SR, pedalboard.Distortion(drive_db=12)), SR, 1)

    def test_new_layers_parts_and_their_rebuilding(self):
        x = tone(220) + noise() * 0.3
        parts = at.decompose(x, SR, 4)
        self.assertEqual(parts["shapes"].shape, (ac.N_FFT // 2 + 1, 4))
        self.assertEqual(parts["levels"].shape[0], 4)
        self.assertTrue(np.allclose(parts["shapes"].sum(axis=0), 1.0, atol=1e-3))
        again = at.rebuild(x, SR, parts)
        self.check(again, SR, 1)
        self.assertAlmostEqual(rms_db(again), rms_db(x), delta=1.5)            # the sound again, as loud
        stereo = np.concatenate([x, x * 0.25], axis=1)
        wide = at.rebuild(stereo, SR, at.decompose(stereo, SR, 4))
        self.check(wide, SR, 2)
        self.assertGreater(rms_db(wide[:, :1]) - rms_db(wide[:, 1:]), 9)        # each channel keeps its share
        quiet = dict(parts, levels=parts["levels"] * 0.1)
        self.assertLess(rms_db(at.rebuild(x, SR, quiet)), rms_db(x) - 15)
        with self.assertRaises(ValueError):
            at.rebuild(x, SR, {"shapes": np.ones((10, 2)), "levels": np.ones((2, 5))})

    def test_matter_of_another_sound(self):
        t = np.arange(2 * SR) / SR
        bell_ratios = (1.0, 2.76, 5.4, 8.93)
        bell = (sum(np.sin(2 * np.pi * 300 * r * t) * np.exp(-t * (1 + r * 0.5)) for r in bell_ratios) * 0.2).astype(np.float32)[:, None]
        n = noise(2.0)
        ringing = lambda y: np.mean([bin_db(y, 300 * r) - bin_db(y, 300 * r * 1.12) for r in bell_ratios])
        partials = at.cross(n, bell, SR, 1.0, mode="partials")
        self.check(partials, len(n), 1)
        self.assertGreater(ringing(partials), ringing(n) + 15)                 # the noise sounds the bell's partials
        self.assertAlmostEqual(rms_db(partials), rms_db(n), delta=2)
        with self.assertRaises(ValueError):
            at.cross(n, bell, SR, mode="nothing")
        rung = at.imprint(n, SR, bell, 0.8, 600)
        self.check(rung, len(n) + ac.ms(SR, 600) - 1, 1)
        self.assertGreater(ringing(rung), ringing(n) + 8)
        self.assertGreater(centroid(rung), centroid(at.imprint(n, SR, bell, 0.8, 600, whiten=False)))   # whitened: its colour kept
        self.assertTrue(np.allclose(at.imprint(n, SR, bell, 0.0)[:len(n)], n, atol=1e-6))
        gesture = (n[:, 0] * (np.sin(2 * np.pi * 3 * t) > 0.6)).astype(np.float32)[:, None]
        made = at.recompose(gesture, bell, SR, 8)
        self.check(made, len(gesture), 1)
        self.assertGreater(ringing(made), ringing(gesture) + 5)                # of the bell's matter
        self.assertGreater(np.corrcoef(at.envelope(made, SR, 30), at.envelope(gesture, SR, 30))[0, 1], 0.9)   # in the gesture
        self.assertAlmostEqual(rms_db(made), rms_db(gesture), delta=2)

    def test_pressure_and_drive(self):
        t = np.arange(2 * SR) / SR
        x = (np.sin(2 * np.pi * 220 * t) * np.where((t * 2).astype(int) % 2 == 0, ac.db(-3), ac.db(-30))).astype(np.float32)[:, None]
        apart = lambda y: rms_db(y[int(0.1 * SR):int(0.4 * SR)]) - rms_db(y[int(0.75 * SR):int(0.95 * SR)])
        pressed = at.compress(x, SR, -30, 4, 5, 120)
        self.check(pressed, len(x), 1)
        self.assertGreater(apart(x), 25)
        self.assertLess(apart(pressed), 15)
        self.assertAlmostEqual(rms_db(pressed), rms_db(x), delta=1)             # as loud: heard as density
        self.assertLessEqual(float(np.abs(pressed).max()), 1.0)
        self.assertLess(apart(at.compress(x, SR, -30, 20, 0.5, 60)), apart(pressed))   # a limiter, harder
        self.assertTrue(apart(pressed) < apart(at.compress(x, SR, -30, 4, mix=0.5)) < apart(x))
        self.assertLess(rms_db(at.compress(x, SR, -30, 4, makeup_db=0)), rms_db(x) - 6)
        tone440 = (0.5 * np.sin(2 * np.pi * 440 * t[:SR])).astype(np.float32)[:, None]
        over = lambda y, k: bin_db(y, 440 * k) - bin_db(y, 440)
        soft, tube = at.distort(tone440, SR, 18, "soft"), at.distort(tone440, SR, 18, "tube")
        self.check(soft, SR, 1)
        self.assertGreater(over(soft, 3), -25)                                 # odd harmonics
        self.assertLess(over(soft, 2), -50)
        self.assertGreater(over(tube, 2), -40)                                 # and even ones
        self.assertAlmostEqual(rms_db(soft), rms_db(tone440), delta=0.5)        # the level kept
        self.assertGreater(over(at.distort(tone440, SR, 0, "rectify"), 2), 20)  # an octave up
        for kind in at.DRIVES:
            self.check(at.distort(tone440, SR, 24, kind), SR, 1)
        with self.assertRaises(ValueError):
            at.distort(tone440, SR, 12, "fuzzy")
        crushed = at.crush(tone440, SR, 4, 4000)
        self.assertLessEqual(len(np.unique(crushed)), 17)
        self.assertEqual(crushed[1, 0], crushed[0, 0])                         # held

    def test_the_room_measured_and_taken_out(self):
        dry, starts = pings()
        self.assertLess(ac.reverberation_ms(dry, SR), 300)
        for rt in (0.5, 1.5):
            wet = in_a_room(dry, rt)
            self.assertAlmostEqual(ac.reverberation_ms(wet, SR), rt * 1000, delta=rt * 250)
            near, tail = direct_and_tail_db(wet, starts)
            cleaned = at.dereverb(wet, SR)
            self.check(cleaned, len(wet), 1)
            near2, tail2 = direct_and_tail_db(cleaned, starts)
            self.assertLess(tail2 - near2, tail - near - 6)                    # the tail far lower
            self.assertGreater(near2, near - 4)                                # the sound itself kept
            half = direct_and_tail_db(at.dereverb(wet, SR, 0.5), starts)
            self.assertTrue(tail2 - near2 < half[1] - half[0] < tail - near)
        self.assertIsNone(ac.reverberation_ms(noise(3.0), SR))                 # nothing dies away
        self.assertIsNone(ac.reverberation_ms(np.zeros((SR, 1), np.float32), SR))

    def test_no_sound(self):
        empty = np.zeros((0, 1), dtype=np.float32)
        for y in (at.stretch(empty, SR, 2), at.pitch(empty, SR, 100), at.formant(empty, SR, 100), at.reverse(empty),
                  at.cross(empty, tone(), SR), at.split(empty, SR)[0], at.decay(empty, SR, 100), at.match_loudness(empty, SR, -20.0),
                  at.compress(empty, SR), at.distort(empty, SR), at.crush(empty, SR), at.dereverb(empty, SR),
                  at.imprint(empty, SR, tone()), at.recompose(empty, tone(), SR), at.cross(empty, tone(), SR, mode="partials")):
            self.assertEqual(len(y), 0)


class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.corpus = audio_corpus.Corpus(make_database(self.tmp.name))

    def tearDown(self):
        self.corpus.close()
        self.tmp.cleanup()

    def test_where(self):
        find = self.corpus.find
        self.assertEqual(len(find(level="event")), 6)
        self.assertEqual([u.name for u in find(level="file", where={"centroid_mean": [500, None]}, order="centroid_mean")], ["mid.wav", "high.wav"])
        self.assertEqual(len(find(level="event", where={"envelope": "impulse"})), 3)
        self.assertEqual(len(find(level="event", where={"envelope": ["impulse", "sustained"], "duration_ms": {"max": 500}})), 3)
        self.assertEqual({u.name for u in find(where={"name": "low.wav"})}, {"low.wav"})
        self.assertEqual(len(find(level="file", where={"path": "hi"})), 1)
        self.assertEqual(len(find(level=["file", "event"], where={"pitch": [None, None]})), 6)   # the units that have one
        self.assertEqual([u.name for u in find(level="file", order="-centroid_mean", limit=1)], ["high.wav"])
        with self.assertRaises(audio_corpus.CorpusError):
            find(where={"nothing": 1})
        with self.assertRaises(audio_corpus.CorpusError):
            find(level="bar")

    def test_near_and_random(self):
        find = self.corpus.find
        low = find(level="file", where={"name": "low.wav"})[0]
        like = find(level="file", near={"unit": low})
        self.assertEqual([u.name for u in like], ["mid.wav", "high.wav"])            # itself left out, nearest first
        self.assertLess(like[0].distance, like[1].distance)
        self.assertEqual(find(level="event", near={"pitch": 6900 + 1200 * np.log2(880 / 440)}, limit=1)[0].name, "high.wav")
        a = find(level="event", order="random", limit=3, rng=np.random.default_rng(5))
        b = find(level="event", order="random", limit=3, rng=np.random.default_rng(5))
        self.assertEqual([u.id for u in a], [u.id for u in b])
        spread = find(level="event", near={"centroid_mean": 300}, limit=3, per_file=1)
        self.assertEqual(len({u.file for u in spread}), 3)

    def test_a_unit_is_its_sound(self):
        event = self.corpus.find(level="event", where={"name": "mid.wav", "start_ms": 400})[0]
        self.assertEqual(event["envelope"], "sustained")
        self.assertEqual(event["mfcc_mean"].shape, (4,))
        self.assertEqual([c.level for c in self.corpus.unit(event.parent).children()], ["event", "event"])
        s = event.sound(SR)
        self.assertEqual(s.samples.shape, (ac.ms(SR, 600), 2))
        self.assertEqual(s.sources, [{"unit": event.key, "level": "event", "path": event.path, "start_ms": 400.0, "end_ms": 1000.0}])
        self.assertEqual(len(event.sound(24000).samples), ac.ms(24000, 600))             # at another rate
        self.assertEqual(event.sound(SR, before_ms=100).sources[0]["start_ms"], 300.0)

    def test_words_need_a_clap(self):
        with self.assertRaises(audio_corpus.CorpusError):
            self.corpus.find(text="rain")

    def test_words_find_their_files_not_the_one_near_every_caption(self):
        """Every caption shares one direction and every file another (CLAP's two sides); a file near the
        captions' direction comes first for any words unless both sides are centred."""
        dim, g, t0 = 8, np.eye(8)[0], np.eye(8)[1]
        unit = lambda v: (v / np.linalg.norm(v)).astype("<f2").tobytes()
        db = sqlite3.connect(os.path.join(self.tmp.name, "words.db"))
        db.executescript("""CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
            CREATE TABLE files(id INTEGER PRIMARY KEY, path TEXT, name TEXT, state TEXT, duration_ms REAL);
            CREATE TABLE units(id INTEGER PRIMARY KEY, file INTEGER, level TEXT, parent INTEGER, start_ms REAL,
                               end_ms REAL, duration_ms REAL, clap BLOB);""")
        db.execute("INSERT INTO meta VALUES ('settings', ?)", (json.dumps({"clap": "fake"}),))
        db.execute("INSERT INTO meta VALUES ('vectors', 'float16')")
        files = {"hub.wav": g + 0.8 * t0, "rain.wav": g + 0.6 * np.eye(dim)[5], "wind.wav": g + 0.6 * np.eye(dim)[6],
                 "bell.wav": g + 0.6 * np.eye(dim)[7]}
        for i, (name, v) in enumerate(files.items(), start=1):
            db.execute("INSERT INTO files VALUES (?, ?, ?, 'ok', 1000)", (i, "/s/" + name, name))
            db.execute("INSERT INTO units VALUES (?, ?, 'file', NULL, 0, 1000, 1000, ?)", (i, i, unit(v)))
        db.commit()
        db.close()
        corpus = audio_corpus.Corpus(os.path.join(self.tmp.name, "words.db"))
        self.addCleanup(corpus.close)
        topics = {"rain": 5, "wind": 6, "a bell": 7}

        class Clap:
            def embed_text(self, text):
                v = t0 + (0.5 * np.eye(dim)[topics[text]] if text in topics else 0.0)
                return v / np.linalg.norm(v)
        corpus._clap = Clap()
        names = {i: n for i, n in enumerate(files, start=1)}
        raw = lambda text: names[int(np.argmax([np.frombuffer(unit(v), "<f2").astype(float) @ corpus.text_embedding(text) for v in files.values()])) + 1]
        self.assertEqual(raw("rain"), "hub.wav")                               # the trouble, without centring
        for words, name in (("rain", "rain.wav"), ("wind", "wind.wav"), ("a bell", "bell.wav")):
            self.assertEqual(names[corpus.files_like(words, 1)[0][0]], name)
            self.assertEqual(corpus.find(text=words, level="file", limit=1)[0].name, name)
        rain = np.frombuffer(unit(files["rain.wav"]), "<f2").astype(np.float32)
        self.assertEqual(names[corpus.files_like(None, 2, sound=rain)[0][0]], "rain.wav")   # a sound's likeness too
        self.assertEqual(names[corpus.files_like("wind", 1, sound=rain)[0][0]] in ("rain.wav", "wind.wav"), True)


class SoundTests(unittest.TestCase):
    def test_a_sound_remembers(self):
        a = audio_compose.Sound(tone(220), SR, [{"unit": 1, "path": "a.wav"}])
        b = audio_compose.Sound(noise(), SR, [{"unit": 2, "path": "b.wav"}])
        made = a.tune(5700, 6000).stretch(1.5).decay(500)
        self.assertEqual([h["op"] for h in made.history], ["tune", "stretch", "decay"])
        self.assertEqual(made.history[1]["args"], {"factor": 1.5})
        self.assertEqual(made.sources, a.sources)
        self.assertAlmostEqual(made.ms, 1500, delta=1)
        self.assertEqual(a.history, [])                                    # the original is untouched
        crossed = b.cross(a, amount=0.5)
        self.assertEqual([s["unit"] for s in crossed.sources], [2, 1])     # both sounds' sources
        self.assertEqual(crossed.history[0], {"op": "cross", "args": {"b": {"sound": [1]}, "amount": 0.5}})
        h, p = a.split()
        self.assertEqual((h.history[0]["args"]["part"], p.history[0]["args"]["part"]), (0, 1))
        self.assertIsInstance(a.loudness(), float)
        self.assertEqual(a.normalize(-6).history[0]["op"], "normalize")    # audio_core's too
        self.assertAlmostEqual(a.then(b, 100).ms, 1900, delta=1)
        self.assertAlmostEqual(a.slice(200, 500).ms, 300, delta=1)
        with self.assertRaises(AttributeError):
            a.nothing_like_this()

    def test_the_canvas_keeps_what_was_placed(self):
        a = audio_compose.Sound(tone(220), SR, [{"unit": 1, "path": "a.wav"}])
        canvas = audio_compose.Canvas(SR, 2)
        end = canvas.place(a.pitch(700), 500, -6, pan=-1, label="one")
        self.assertAlmostEqual(end, 1500, delta=1)
        canvas.place(a, 0, 20)                                              # far too loud: brought down
        y = canvas.render()
        self.assertEqual(y.shape[1], 2)
        self.assertLessEqual(float(np.abs(y).max()), 1.0)
        m = canvas.manifest()
        self.assertLess(m["trim_db"], 0)
        self.assertEqual(m["files"], ["a.wav"])
        self.assertEqual(m["placed"][0]["label"], "one")
        self.assertEqual(m["placed"][0]["history"][0]["op"], "pitch")
        self.assertEqual(m["placed"][0]["sources"][0]["unit"], 1)
        with self.assertRaises(TypeError):
            canvas.place(tone(), 0)                                         # samples have no sources

    def test_the_canvas_masters_the_mix(self):
        a = audio_compose.Sound(noise(), SR, [{"unit": 1, "path": "a.wav"}])
        canvas = audio_compose.Canvas(SR, 2, length_ms=1500)
        canvas.place(a, 0)
        canvas.place(a.gain(-24), 700)
        canvas.master(lambda y: at.compress(y, SR, -30, 8), "glue")
        canvas.master(lambda y: y[:100] * 0.5)                              # shorter, mono-like: made to fit
        y = canvas.render()
        self.assertEqual(y.shape, (ac.ms(SR, 1500), 2))
        self.assertEqual(float(np.abs(y[100:]).max()), 0.0)
        self.assertEqual(canvas.manifest()["master"], ["glue", "<lambda>"])
        with self.assertRaises(TypeError):
            canvas.master("loud")
        self.assertNotIn("master", audio_compose.Canvas(SR).manifest())


PARAMS = {"gap_ms": {"type": "slider", "range": [0, 1000], "value": 200}, "shift": {"type": "slider", "range": [-1200, 1200], "value": -700},
          "variation": {"type": "slider", "range": [1, 16], "value": 1}, "seed": {"type": "slider", "range": [0, 99], "value": 0}}
ABOUT = {"description": "A low thing, then a high thing through it.", "params": PARAMS,
         "spread": {"gap_ms": [100, 400]}, "prompt": "a low thing then a high thing"}

RECIPE = """# A low thing, then a high thing through it.
import audio_compose
import audio_corpus

def process(x, sr, p):
    rng = audio_compose.rng(p)
    corpus = audio_corpus.corpus()
    events = corpus.find(level="event", where={"envelope": "impulse"}, order="random", limit=2, rng=rng)
    first = events[0].sound(sr).pitch(p["shift"])
    canvas = audio_compose.Canvas(sr)
    end = canvas.place(first, 0)
    canvas.place(events[1].sound(sr).cross(first).space("room", size=0.1, wet=0.2), end + p["gap_ms"], -6)
    if len(x):
        canvas.place(audio_compose.source(x, sr), 0, -12, label="the source")
    return canvas
"""


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["BACHMCP_DATABASE"] = make_database(self.tmp.name)
        self.recipe = os.path.join(self.tmp.name, "pair.py")
        with open(self.recipe, "w", encoding="utf-8") as f:
            f.write(RECIPE)
        with open(os.path.join(self.tmp.name, "pair.json"), "w", encoding="utf-8") as f:
            json.dump(ABOUT, f)

    def tearDown(self):
        for corpus in audio_corpus._open.values():
            corpus.close()
        audio_corpus._open.clear()
        os.environ.pop("BACHMCP_DATABASE", None)
        self.tmp.cleanup()

    def render(self, **kwargs):
        return recompose.render(self.recipe, os.path.join(self.tmp.name, "out"), measure_them=False, say=lambda m: None, **kwargs)

    def test_variations_and_manifests(self):
        result = self.render(n=4, seed=3)
        folder = result["folder"]
        self.assertEqual(sorted(os.listdir(folder)), ["recipe.json", "recipe.py", "set.json"] + sorted(f"v0{i}.{e}" for i in range(1, 5) for e in ("json", "wav")))
        gaps = [v["values"]["gap_ms"] for v in result["variations"]]
        self.assertEqual(len(set(gaps)), 4)                                # each its own value in the spread
        self.assertTrue(all(100 <= g <= 400 and isinstance(g, int) for g in gaps))
        self.assertEqual([v["values"]["variation"] for v in result["variations"]], [1, 2, 3, 4])
        self.assertTrue(all(v["values"]["shift"] == -700 and v["values"]["seed"] == 3 for v in result["variations"]))
        m = json.load(open(os.path.join(folder, "v01.json")))
        self.assertEqual(m["prompt"], "a low thing then a high thing")
        self.assertEqual(len(m["placed"]), 2)
        self.assertEqual([h["op"] for h in m["placed"][1]["history"]], ["cross", "ap.space"])
        self.assertEqual(len(m["placed"][1]["sources"]), 2)                # the crossed sound's two units
        self.assertTrue(all(os.path.isfile(f) for f in m["files"]))        # the original files, for an export
        self.assertEqual((result["variations"][0]["sounds"], result["variations"][0]["units"]), (2, 2))
        x, sr = soundfile.read(os.path.join(folder, "v01.wav"))
        self.assertEqual((sr, x.shape[1]), (SR, 2))
        self.assertAlmostEqual(len(x) / sr * 1000, m["duration_ms"], delta=1)

    def test_the_same_numbers_are_the_same_sound(self):
        a = soundfile.read(os.path.join(self.render(n=2, seed=3)["folder"], "v02.wav"))[0].copy()
        b = soundfile.read(os.path.join(self.render(n=2, seed=3)["folder"], "v02.wav"))[0]
        self.assertTrue(np.array_equal(a, b))
        c = soundfile.read(os.path.join(self.render(n=2, seed=4)["folder"], "v02.wav"))[0]
        self.assertFalse(len(c) == len(a) and np.array_equal(a, c))

    def test_a_value_set_for_all_and_a_source(self):
        result = self.render(n=2, fixed={"gap_ms": 50})
        self.assertEqual([v["values"]["gap_ms"] for v in result["variations"]], [50, 50])
        with self.assertRaises(recompose.RecipeError):
            self.render(n=1, fixed={"nothing": 1})
        source = os.path.join(self.tmp.name, "low.wav")
        m = json.load(open(os.path.join(self.render(n=1, source=source)["folder"], "v01.json")))
        self.assertEqual(m["placed"][2]["sources"], [{"buffer": "source"}])   # the reference, said as such

    def test_an_error_is_one_variation_s(self):
        with open(self.recipe, "w", encoding="utf-8") as f:
            f.write("# Fails half the time.\nimport audio_compose\nimport audio_corpus\n\ndef process(x, sr, p):\n"
                    "    if audio_compose.rng(p).integers(2):\n        raise ValueError('no')\n"
                    "    return audio_corpus.corpus().find(level='event')[0].sound(sr)\n")
        result = self.render(n=8, seed=1)
        errors = [v for v in result["variations"] if "error" in v]
        self.assertTrue(0 < len(errors) < 8)
        self.assertIn("ValueError: no (line 7)", errors[0]["error"])
        self.assertEqual([v["sounds"] for v in result["variations"] if "file" in v][0], 1)   # a Sound returned: one placement


class ProcessFileTests(unittest.TestCase):
    """The same file as a buffer instance runs it: the tool's checks and the worker."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["BACHMCP_DATABASE"] = make_database(self.tmp.name)
        self.file = os.path.join(self.tmp.name, "pair.py")
        with open(self.file, "w", encoding="utf-8") as f:
            f.write(RECIPE)
        with open(os.path.join(self.tmp.name, "pair.json"), "w", encoding="utf-8") as f:
            json.dump(ABOUT, f)
        self.params = recompose.declared(self.file, worker.load(self.file))

    def tearDown(self):
        for corpus in audio_corpus._open.values():
            corpus.close()
        audio_corpus._open.clear()
        os.environ.pop("BACHMCP_DATABASE", None)
        self.tmp.cleanup()

    def test_the_checks_take_it(self):
        from bach_mcp.tools.buffer_process_tools import static_check
        found = static_check(RECIPE, set(self.params))
        self.assertEqual(found, {"ok": True, "description": "A low thing, then a high thing through it."})
        self.assertFalse(static_check(RECIPE.replace("import audio_corpus", "import os"), set(self.params))["ok"])
        checked = worker.check(self.file, self.params)
        self.assertEqual(checked["runs"], 3)          # declared, every slider low, every slider high: it reads a database
        plain = os.path.join(self.tmp.name, "gain.py")
        with open(plain, "w", encoding="utf-8") as f:
            f.write("# Quieter.\ndef process(x, sr, p):\n    return x * p['gain']\n")
        self.assertEqual(worker.check(plain, {"gain": {"type": "slider", "range": [0, 1], "value": 0.5}})["runs"], 3)
        self.assertEqual(worker.check(plain, {"gain": {"type": "slider", "range": [0, 1], "value": 0.5},
                                              "more": {"type": "slider", "range": [0, 1], "value": 0.5}})["runs"], 5)

    def test_a_canvas_is_samples_and_a_manifest(self):
        fn = worker.load(self.file)
        result = worker.call(fn, self.file, np.zeros((0, 1), dtype=np.float32), float(SR), worker.parameters(self.params))
        y, sr, warnings = worker.output(result, float(SR))
        self.assertEqual((y.dtype, y.shape[1], sr), (np.float32, 2, float(SR)))
        made = worker._made_of(worker._made)
        self.assertEqual({k: made[k] for k in ("sounds", "units", "files", "more")}, {"sounds": 2, "units": 2, "files": 2, "more": 0})
        self.assertEqual([n.split("/")[-1] for n in made["names"]], ['mid.wav"', 'high.wav"'])
        worker.output(y, float(SR))                   # plain samples say nothing of what they are made of
        self.assertEqual(worker._made, {})
        self.assertIsNone(worker._made_of({}))
        draft = scratch.draft(os.path.join(self.tmp.name, "pair.py"))
        self.addCleanup(scratch.drop, draft)
        self.assertEqual(worker._manifest_path(draft), os.path.join(self.tmp.name, "pair.manifest.json"))
        worker._keep_manifest(self.file, {"placed": []})
        self.assertTrue(os.path.exists(os.path.join(self.tmp.name, "pair.manifest.json")))
        worker._keep_manifest(self.file, {})
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "pair.manifest.json")))

    def test_likeness_and_timbre(self):
        corpus = audio_corpus.corpus()
        self.assertEqual(corpus.timbre(tone(220), SR)["mfcc_mean"].shape, (4,))   # as many as the database keeps
        with self.assertRaises(audio_corpus.CorpusError):     # no CLAP in this database
            corpus.find(like=tone(220), sr=SR)
        rng_a, rng_b = audio_compose.rng({"seed": 2, "variation": 5}), audio_compose.rng({"seed": 2, "variation": 5})
        self.assertEqual(rng_a.integers(1000), rng_b.integers(1000))
        self.assertNotEqual(audio_compose.rng({"seed": 2, "variation": 6}).integers(10 ** 9), audio_compose.rng({"seed": 2, "variation": 5}).integers(10 ** 9))


class ToolTests(unittest.TestCase):
    """send_buffer_process with a file that makes sound from the database: no source needed, the
    result in the target, what it is made of said in the answer and kept next to the file."""

    def setUp(self):
        import shutil
        sys.path.insert(0, HERE)
        from test_buffer_process import FakeMCP, MaxLike, shm_name
        from bach_mcp.audio_processing.runner import ProcessRunner
        from bach_mcp.bridge.protocol import line
        from bach_mcp.tools.buffer_process_tools import register_buffer_process_tools, serve_runner
        from bach_mcp.tools.playground import prepare
        from bach_mcp.tools.session import Target, serve_targets
        from bach_mcp.utilities.shmbuffer import NoShmBuffer, ShmBuffer
        self.ShmBuffer, self.NoShmBuffer = ShmBuffer, NoShmBuffer
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        os.environ["BACHMCP_DATABASE"] = make_database(self.folder)      # the worker's own process reads it too
        self.addCleanup(os.environ.pop, "BACHMCP_DATABASE", None)
        self.root = prepare(os.path.join(self.folder, "playground"))
        self.said = []
        self.runner = ProcessRunner(lambda *w: self.said.append(line(*w)), lambda: self.root, models={})  # Max's
        self.addCleanup(self.runner.close)
        self.mcp, self.bridge = FakeMCP(), MaxLike(self.runner, ("made",))
        self.addCleanup(self.bridge.close)
        register_buffer_process_tools(self.mcp, self.bridge)
        self.target = shm_name()
        self.addCleanup(self.forget, self.target)
        self.runner.set_source("made", shm_name())                       # a source that does not exist: no sound
        self.runner.set_target("made", self.target)
        self.runner.set_setting("made", "variations", ["1"])   # one option: no plans needed (test_plans has them)
        self.runner.set_setting("made", "listen", ["1"])       # the full listen test: the result described
        serve_runner(self.runner)
        self.addCleanup(serve_runner, None)
        serve_targets(lambda: Target("made", "buffer", self.root))
        self.addCleanup(serve_targets, None)

    def forget(self, name):
        import _posixshmem
        for shm in (name, name + ".1"):  # a target is a pshmbuffer: its index and first memory
            try:
                _posixshmem.shm_unlink("/bachmcp." + shm)
            except FileNotFoundError:
                pass

    def test_a_new_version_keeps_spread_and_prompt(self):
        panel = os.path.join(self.root, "recipes", "made.json")
        os.makedirs(os.path.dirname(panel), exist_ok=True)
        with open(panel, "w", encoding="utf-8") as f:
            json.dump({**ABOUT, "spread": {"gap_ms": [100, 400], "gone": [0, 1]}}, f)
        result = self.mcp.tools["send_buffer_process"](RECIPE, PARAMS)
        self.assertTrue(result.startswith("OK."), result)
        with open(panel, encoding="utf-8") as f:
            about = json.load(f)
        self.assertEqual(about["prompt"], "a low thing then a high thing")
        self.assertEqual(about["spread"], {"gap_ms": [100, 400]})        # only what is still declared
        self.assertEqual(about["params"], PARAMS)

    def test_sound_from_the_database_with_no_source(self):
        result = self.mcp.tools["send_buffer_process"](RECIPE, PARAMS)
        self.assertTrue(result.startswith("OK."), result)
        self.assertIn("Checked: by the run's options themselves", result)   # a database recipe: no test-sound runs (2026-12-08)
        self.assertNotIn("Not listened to", result)
        self.assertIn("Made of 2 sounds placed, from 2 units of 2 files of the database: ", result)
        self.assertRegex(result, r'"[^"/]+/(low|mid|high)\.wav", "[^"/]+/(low|mid|high)\.wav" '
                                 r'\(recipes/made\.manifest\.json lists them once Max has run it\)')
        self.assertIn("RESULT (not yet in Max)", result)
        with self.assertRaises(self.NoShmBuffer):                         # nothing in the target until commit
            self.ShmBuffer(self.target + ".1")

        self.assertTrue(self.runner.load("made", keep_listen=True).get("ok"))   # the patch: call commit
        self.assertTrue(self.runner.commit("made"))                       # the listened sound, then the others
        deadline = time.time() + 60
        while not any(s.startswith("made processed") or "process_error" in s for s in self.said) and time.time() < deadline:
            time.sleep(0.05)
        self.assertTrue(any(s.startswith("made processed") for s in self.said), self.said)
        made = self.ShmBuffer(self.target + ".1")
        self.assertEqual(made.array.shape[1], 2)
        self.assertGreater(float(np.abs(made.array).max()), 0.01)        # the sound is in the target
        made.close()
        with open(os.path.join(self.root, "recipes", "made.manifest.json"), encoding="utf-8") as f:
            manifest = json.load(f)
        self.assertEqual(len(manifest["placed"]), 2)
        self.assertEqual(manifest["values"]["shift"], -700)
        self.assertTrue(all(os.path.isfile(path) for path in manifest["files"]))
        self.assertEqual(self.bridge.verbs(), ["load_buffer_process"])
        self.assertEqual(self.bridge.sent[-1], "made load_buffer_process made.json")

    def test_the_skill_is_for_a_buffer_instance_only(self):
        from bach_mcp.prompt.modes import instance_skill
        from bach_mcp.prompt.skill import read_skill, with_built_in
        text = with_built_in(read_skill())
        mine = instance_skill(text, "buffer", "buffer")
        self.assertIn("sound designer", mine)
        self.assertIn("audio_corpus", mine)
        self.assertNotIn("GenExpr", mine)
        self.assertNotIn("<!--", mine)
        for mode, kind in (("gen", "synth"), ("algo", "generator"), ("score", "score")):
            self.assertNotIn("audio_corpus", instance_skill(text, mode, kind))
        # what the skill names exists
        import audio_engines as ae
        for name in ("stretch", "fit", "reverse", "pitch", "tune", "glide", "varispeed", "formant", "split",
                     "layers", "band", "attack", "body", "convolve", "match_spectrum", "blur", "match_envelope",
                     "decay", "swell", "shape", "width", "widen", "pan", "imprint", "recompose", "dereverb", "duck"):
            self.assertIn(name, at.__all__, name)
            self.assertIn(name + "(", mine, name)
        import audio_plugins as ap
        from bach_mcp.prompt.skill import settings_skill
        vst = settings_skill(text, "buffer", {"vst"}, "buffer")   # the plugins' part: only with allow_vst
        for name in ("saturate", "compress", "eq", "space", "echo", "modulate", "crush", "use"):
            self.assertIn(name, ap.__all__, name)
            self.assertIn("s." + name + "(", vst if name == "use" else mine, name)
        self.assertNotIn("s.use(", mine)
        for name in ("grains", "hold", "morph", "cross", "vocoder", "mosaic", "resonator", "texture", "stutter", "finish"):
            self.assertIn(name, ae.__all__, name)
            self.assertIn(name + "(", mine, name)


class DefaultDatabaseTests(unittest.TestCase):
    """With no database named (none in bachmcp.toml, no BACHMCP_DATABASE): the playground's databases/."""

    def setUp(self):
        from unittest import mock
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        saved = os.environ.pop("BACHMCP_DATABASE", None)
        self.addCleanup(lambda: saved is not None and os.environ.__setitem__("BACHMCP_DATABASE", saved))
        config = mock.Mock()
        config.audio.database = ""
        patcher = mock.patch("bach_mcp.config.load_config", return_value=config)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(setattr, audio_corpus, "_playground", audio_corpus._playground)
        self.addCleanup(audio_corpus.set_scope, None)

    def test_the_playground_s_databases_come_first(self):
        folder = os.path.join(self.tmp.name, "databases")
        os.makedirs(folder)
        open(os.path.join(folder, "one.db"), "w").close()
        audio_corpus.set_scope({"databases": {"": {"in": [], "out": []}}, "playground": self.tmp.name})
        self.assertEqual(audio_corpus.database_path(), os.path.join(folder, "one.db"))
        self.assertEqual(list(audio_corpus._scope), [os.path.join(folder, "one.db")])   # "" resolved there

        open(os.path.join(folder, "two.db"), "w").close()
        with self.assertRaises(audio_corpus.CorpusError) as said:
            audio_corpus.database_path()
        self.assertIn("several databases", str(said.exception))


SPACE_PARAMS = {**PARAMS, "level_db": {"type": "slider", "range": [-24, 0], "value": -3},
                "voices": {"type": "slider", "range": [1, 8], "value": 2, "step": 1},
                "body": {"type": "menu", "options": ["as found", "larger"], "value": "as found"}}
QUALITIES = {
    "distance": {"ends": ["near", "far"], "show": "z", "value": 0.25,
                 "moves": {"gap_ms": [[0, 0], [1, 800]], "level_db": [[0, 0], [0.5, -6], [1, -18]]}},
    "crowd": {"ends": ["one", "many"], "moves": {"voices": [[0, 1], [1, 8]], "body": [[0, "as found"], [0.5, "larger"]]}},
    "shift": {"moves": {"shift": [[0, -1200], [1, 0]]}}}
MATERIALS = {"first": {"level": "event", "where": {"envelope": "impulse"}, "show": {"x": "pitch"}},
             "second": {"level": "event", "where": {"envelope": "sustained"}}}
SPACE_RECIPE = """# A low thing, then a high thing through it, from two roles.
import audio_compose

def process(x, sr, p):
    first = audio_compose.material(p, "first").sound(sr).pitch(p["shift"])
    seconds = audio_compose.material(p, "second", 2)
    canvas = audio_compose.Canvas(sr)
    end = canvas.place(first, 0, p["level_db"])
    for s in seconds:
        canvas.place(s.sound(sr), end + p["gap_ms"], p["level_db"] - 6)
    return canvas
"""


class SpaceTests(unittest.TestCase):
    """The recipe's qualities and materials (recipe_spec.py), audio_compose.material, and points rendered."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["BACHMCP_DATABASE"] = make_database(self.tmp.name)
        # a playground of its own: the real one's freesound.db is one more database when no scope is set
        self.before = (os.environ.get("BACHMCP_PLAYGROUND"), audio_corpus._playground, audio_corpus._scope)
        os.environ["BACHMCP_PLAYGROUND"] = self.tmp.name
        audio_corpus._playground, audio_corpus._scope = "", None
        self.recipe = os.path.join(self.tmp.name, "space.py")
        with open(self.recipe, "w", encoding="utf-8") as f:
            f.write(SPACE_RECIPE)
        self.about = {"description": "Two roles.", "params": SPACE_PARAMS, "qualities": QUALITIES, "materials": MATERIALS}
        with open(os.path.join(self.tmp.name, "space.json"), "w", encoding="utf-8") as f:
            json.dump(self.about, f)

    def tearDown(self):
        for corpus in audio_corpus._open.values():
            corpus.close()
        audio_corpus._open.clear()
        audio_compose.set_materials({})
        os.environ.pop("BACHMCP_DATABASE", None)
        playground, audio_corpus._playground, audio_corpus._scope = self.before
        if playground is None:
            os.environ.pop("BACHMCP_PLAYGROUND", None)
        else:
            os.environ["BACHMCP_PLAYGROUND"] = playground
        self.tmp.cleanup()

    def test_a_point_sets_the_parameters_its_qualities_move(self):
        q = recipe_spec.qualities_of(self.about, SPACE_PARAMS)
        self.assertEqual(recipe_spec.full_point(q), {"distance": 0.25, "crowd": 0.5, "shift": 0.5})   # each quality's value
        at = recipe_spec.values_at(q, SPACE_PARAMS, {"distance": 0.75, "crowd": 0.2})
        self.assertEqual(at["gap_ms"], 600)                  # a whole starting value: a whole number
        self.assertEqual(at["level_db"], -12.0)              # between the breakpoints 0.5 and 1
        self.assertEqual(at["voices"], 2)                    # step 1: whole
        self.assertEqual(at["body"], "as found")             # not a number: held from the breakpoint before
        self.assertEqual(recipe_spec.values_at(q, SPACE_PARAMS, {"crowd": 0.5})["body"], "larger")
        self.assertEqual(at["shift"], -600)                  # shift not named: at its value, 0.5
        self.assertNotIn("variation", at)                    # moved by no quality: the panel's
        self.assertEqual(recipe_spec.values_at(q, SPACE_PARAMS, {"distance": 0})["level_db"], 0)

    def test_what_a_quality_may_not_be(self):
        def refused(qualities, said):
            with self.assertRaises(recipe_spec.SpecError) as caught:
                recipe_spec.qualities_of({"qualities": qualities}, SPACE_PARAMS)
            self.assertIn(said, str(caught.exception))
        refused({"a": {"moves": {"nothing": [[0, 1]]}}}, "does not declare")
        refused({"a": {"moves": {"gap_ms": [[0, 1]]}}, "b": {"moves": {"gap_ms": [[1, 2]]}}}, "belongs to one quality")
        refused({"a": {"moves": {"gap_ms": [[1, 1], [0, 2]]}}}, "must rise")
        refused({"a": {"moves": {}}}, "moves")
        refused({"a": {"moves": {"gap_ms": [[0, 1]]}, "show": "depth"}}, "show is one of")
        refused({"a": {"moves": {"gap_ms": [[0, 1]]}, "colour": 1}}, "no key colour")
        with self.assertRaises(recipe_spec.SpecError):
            recipe_spec.full_point(recipe_spec.qualities_of(self.about, SPACE_PARAMS), {"distance": 2})
        with self.assertRaises(recipe_spec.SpecError):
            recipe_spec.full_point(recipe_spec.qualities_of(self.about, SPACE_PARAMS), {"nowhere": 0.5})
        with self.assertRaises(recipe_spec.SpecError):
            recipe_spec.materials_of({"materials": {"hit": {"txt": "a hit"}}})

    def test_material_chosen_or_picked_by_role(self):
        audio_compose.set_materials(MATERIALS)
        p = {"seed": 4, "variation": 1}
        first = audio_compose.material(p, "first")
        self.assertEqual(first["envelope"], "impulse")
        self.assertEqual(first.role, "first")
        self.assertEqual(first.sound(SR).sources[0]["role"], "first")     # the manifest says which role
        audio_compose.set_materials(MATERIALS)                             # a new run: the same numbers, the same unit
        self.assertEqual(audio_compose.material(p, "first").id, first.id)
        seconds = audio_compose.material(p, "second", 2)
        self.assertEqual(len({u.id for u in seconds}), 2)
        other = next(u for u in audio_compose.candidates("first") if u.id != first.id)
        audio_compose.set_materials(MATERIALS, {"first": other.id})       # chosen: first changes, second does not
        self.assertEqual(audio_compose.material(p, "first").id, other.id)
        self.assertEqual([u.id for u in audio_compose.material(p, "second", 2)], [u.id for u in seconds])
        with self.assertRaises(KeyError):
            audio_compose.material(p, "third")
        audio_compose.set_materials({"none": {"level": "event", "where": {"envelope": "iterative"}}})
        with self.assertRaises(audio_corpus.CorpusError):
            audio_compose.material(p, "none")

    def test_material_called_again_goes_on(self):
        roles = {"any": {"level": "event"}}
        p = {"seed": 4, "variation": 1}
        audio_compose.set_materials(roles)
        a, b = audio_compose.material(p, "any"), audio_compose.material(p, "any")
        self.assertNotEqual(a.id, b.id)                            # the next unit, not the same one again
        more = audio_compose.material(p, "any", 2)
        self.assertFalse({u.id for u in more} & {a.id, b.id})       # a list goes on too
        self.assertEqual(len({u.id for u in more}), 2)
        audio_compose.set_materials(roles)                          # a new run: the same order again
        self.assertEqual([audio_compose.material(p, "any").id for _ in range(2)], [a.id, b.id])
        audio_compose.set_materials(roles)
        everything = audio_compose.material(p, "any", 6)
        self.assertEqual(len({u.id for u in everything}), 6)
        self.assertEqual(audio_compose.material(p, "any").id, everything[0].id)   # all given: from the start again
        audio_compose.set_materials(roles, {"any": a.id})           # a pin first, then the search goes on
        self.assertEqual(audio_compose.material(p, "any").id, a.id)
        self.assertNotEqual(audio_compose.material(p, "any").id, a.id)

    def test_a_role_takes_at_most_two_of_a_file_unless_it_says(self):
        files = lambda units: max(sum(1 for u in units if u.file == f) for f in {u.file for u in units})
        audio_compose.set_materials({"any": {"level": ["file", "event"]}})
        self.assertEqual(files(audio_compose.candidates("any")), 2)
        self.assertEqual(len(audio_compose.candidates("any")), 6)
        audio_compose.set_materials({"any": {"level": ["file", "event"], "per_file": None}})
        self.assertEqual(files(audio_compose.candidates("any")), 3)

    def test_a_batch_gives_each_option_its_own_material(self):
        audio_compose.set_materials(MATERIALS)
        single = audio_compose.material({"seed": 4, "variation": 1}, "first").id

        def options(variety, count=3, role="first", n=None):
            out = []
            for k in range(1, count + 1):
                audio_compose.set_materials(MATERIALS, dict(audio_compose._pins))   # each option its own run (the worker's)
                audio_compose.set_batch(k, count, variety, 1)
                got = audio_compose.material({"seed": 4, "variation": k}, role, n)
                out.append(got.id if n is None else [u.id for u in got])
            audio_compose.set_batch()
            return out
        wide = options(1.0)
        self.assertEqual(wide[0], single)                    # the first option: what a single run takes
        self.assertEqual(len(set(wide)), 3)                  # each its own (three files: one from each)
        self.assertEqual(options(1.0), wide)                 # the same numbers, the same batch
        self.assertEqual(set(options(0.0)), {single})        # variety 0: the first one's for all
        audio_compose.set_materials(MATERIALS, {"first": wide[1]})
        self.assertEqual(set(options(1.0)), {wide[1]})       # chosen in the view: every option has it
        audio_compose.set_materials(MATERIALS)
        pairs = options(1.0, role="second", n=2)
        self.assertEqual(len({ids[0] for ids in pairs}), 3)  # several units: each option leads with its own
        self.assertTrue(all(len(set(ids)) == 2 for ids in pairs))

    def test_a_batch_takes_the_matches_farthest_apart(self):
        """Six files in three families (their CLAP embeddings close inside a family): three options take
        one of each, whatever the order the search gives them in."""
        dim = 8
        path = os.path.join(self.tmp.name, "families.db")
        db = sqlite3.connect(path)
        db.executescript("""CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
            CREATE TABLE files(id INTEGER PRIMARY KEY, path TEXT, name TEXT, state TEXT, duration_ms REAL);
            CREATE TABLE units(id INTEGER PRIMARY KEY, file INTEGER, level TEXT, parent INTEGER, start_ms REAL,
                               end_ms REAL, duration_ms REAL, clap BLOB);""")
        db.execute("INSERT INTO meta VALUES ('settings', ?)", (json.dumps({"clap": "fake"}),))
        db.execute("INSERT INTO meta VALUES ('vectors', 'float16')")
        family = {1: 0, 2: 0, 3: 1, 4: 1, 5: 2, 6: 2}
        for f, fam in family.items():
            v = np.eye(dim)[fam] + 0.05 * np.eye(dim)[3 + f % 2] + 0.2
            db.execute("INSERT INTO files VALUES (?, ?, ?, 'ok', 1000)", (f, f"/s/{f}.wav", f"{f}.wav"))
            db.execute("INSERT INTO units VALUES (?, ?, 'file', NULL, 0, 1000, 1000, ?)",
                       (f, f, (v / np.linalg.norm(v)).astype("<f2").tobytes()))
        db.commit()
        db.close()
        os.environ["BACHMCP_DATABASE"] = path
        audio_compose.set_materials({"any": {"level": "file", "limit": 6}})
        picked = []
        for k in range(1, 4):
            audio_compose.set_batch(k, 3, 1.0, 1)
            picked.append(audio_compose.material({"seed": 0, "variation": k}, "any").file)
        audio_compose.set_batch()
        self.assertEqual(sorted(family[f] for f in picked), [0, 1, 2])
        corpus = audio_corpus.corpus()
        v = corpus.vectors(range(1, 7))
        self.assertGreater(audio_corpus.apart([v[f] for f in picked]), audio_corpus.apart([v[1], v[2], v[3]]))
        self.assertAlmostEqual(audio_corpus.apart([v[1], v[1]]), 0.0, places=5)

    def test_a_walk_and_a_swap(self):
        out = os.path.join(self.tmp.name, "out")
        walk = recompose.plan_points(self.recipe, {"crowd": 0.9}, [], recompose._walk("distance=0:1:3"), None, {})
        self.assertEqual([pt["point"] for pt in walk], [{"crowd": 0.9, "distance": v} for v in (0.0, 0.5, 1.0)])
        result = recompose.render_points(self.recipe, out, walk, seed=2, label="walk", measure_them=False, say=lambda m: None)
        self.assertEqual(os.path.basename(result["folder"]), "space-walk")
        made = result["points"]
        self.assertEqual([m["values"]["gap_ms"] for m in made], [0, 400, 800])
        self.assertTrue(all(m["values"]["voices"] == 7 and m["values"]["seed"] == 2 and m["values"]["variation"] == 1 for m in made))
        self.assertEqual(len({m["materials"]["first"][0] for m in made}), 1)   # the same material all along the walk
        self.assertEqual(len(made[0]["materials"]["second"]), 2)
        with open(os.path.join(result["folder"], "set.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["points"][1]["point"]["distance"], 0.5)
        self.assertIn("distance", recompose.table(result).splitlines()[0])

        swap = recompose.plan_points(self.recipe, {}, [{"distance": 0.2}], None, ("first", 2), {}, seed=1)
        self.assertEqual(len(swap), 2)
        swapped = recompose.render_points(self.recipe, out, swap, label="swap", measure_them=False, say=lambda m: None)
        self.assertNotEqual(swapped["points"][0]["materials"]["first"], swapped["points"][1]["materials"]["first"])
        self.assertEqual([m["materials"]["first"] for m in swapped["points"]], [pt["pins"]["first"] for pt in swap])
        with self.assertRaises(recompose.RecipeError):
            recompose.render_points(self.recipe, out, [{"point": {}, "pins": {"nobody": [1]}}], say=lambda m: None)

    def test_which_measures_follow_a_walk(self):
        made = [{"point": {"d": d}, "measures": {"lufs": l, "centroid_mean": c, "width": 0.1}}
                for d, l, c in ((0, -10, 900), (0.5, -14, 1200), (1, -20, 1000))]
        found = recompose.follows(made, "d")
        self.assertEqual(found, {"lufs": {"rho": -1.0, "from": -10, "to": -20}})   # centroid goes up and down; width does not move

    def test_candidates_are_points_and_sounds(self):
        found = recompose.candidates(self.recipe, "first", os.path.join(self.tmp.name, "out"), say=lambda m: None)
        self.assertEqual(found["show"]["x"], "pitch")                       # the role's own, over SHOW
        self.assertNotIn("size", found["show"])                             # lufs: not in this database
        self.assertEqual(len(found["candidates"]), 3)
        xs = sorted(c["at"]["x"] for c in found["candidates"])
        self.assertEqual((xs[0], xs[-1]), (0.0, 1.0))                       # placed 0..1 over the candidates
        self.assertTrue(os.path.isfile(os.path.join(found["folder"], "c01.wav")))
        self.assertTrue(os.path.isfile(os.path.join(found["folder"], "candidates.json")))

    def test_the_worker_reads_the_roles_from_the_json(self):
        self.assertTrue(worker.uses_corpus(self.recipe))                    # material() reads the database
        checked = worker.check(self.recipe, SPACE_PARAMS)
        self.assertTrue(checked["ok"])
        draft = scratch.draft(os.path.join(self.tmp.name, "space.py"))
        self.addCleanup(scratch.drop, draft)
        self.assertEqual(worker._recipe_json(draft)["materials"], MATERIALS)


if __name__ == "__main__":
    unittest.main()
