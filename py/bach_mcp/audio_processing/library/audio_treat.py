"""audio_treat: what can be done to a sound before it is placed (`import audio_treat as at`).

A sound taken from the corpus is material, not a result: these change its length, pitch, formants,
spectrum, envelope, layers and space, alone or against another sound. Samples are float32 arrays
of shape (frames, channels), as in audio_core; times in ms, intervals in cents (100 = a semitone),
pitches in midicents (C5 = 6000), levels in dB. Every function returns new samples.

Many amounts may be curves instead of numbers (audio_core: ac.curve, ac.lfo, ac.drift, ac.follow),
read over the sound treated: pitch, tune, stretch, cross, imprint, match_spectrum, morph, distort,
crush, granulate, pan, width, reverb's wet, shape, and every amount of the filters, echoes and
modulation below.

Time and pitch
    at.stretch(x, sr, 2.0)             twice as long, the pitch kept (0.5: half as long)
    at.fit(x, sr, 1500)                stretched to 1500 ms exactly
    at.pitch(x, sr, -700)              a fifth lower, the length kept; formants kept (formants=False: moved with it)
    at.tune(x, sr, 5830, 6000)         from the pitch it has (midicents, the database's `pitch`) to the one wanted
    at.formant(x, sr, 300)             the spectral envelope 300 cents up, the pitch kept (a smaller body)
    at.varispeed(x, sr, -1200)         as a tape at half speed: an octave lower and twice as long
    at.glide(x, sr, 0, -1200)          the pitch moving from 0 to -1200 cents over the sound
    at.reverse(x)

Layers (a sound taken apart)
    h, p = at.split(x, sr)             the harmonic (sustained, pitched) and percussive (attacks, noise) parts
    at.harmonic(x, sr) / at.percussive(x, sr)
    at.layers(x, sr, 4)                4 layers that sum to x, each a recurring spectral shape (NMF), lowest first
    parts = at.decompose(x, sr, 8)     x as 8 spectral shapes and when each sounds: parts["shapes"] (bins, 8),
                                       parts["levels"] (8, frames), parts["hz"], parts["ms"]; change them, then
    at.rebuild(x, sr, parts)           the parts heard, with x's length, channels and movement
    at.band(x, sr, 200, 2000)          what is between 200 and 2000 Hz (None: no bound)
    at.attack(x, sr, 80) / at.body(x, sr, 80)    the first 80 ms, and what follows them

Spectrum (one sound through another)
    at.cross(a, b, sr)                 a's pitch and movement with b's spectral envelope: b's colour on a
    at.cross(a, b, sr, mode="partials")   a through b's partials: b's pitches and ringing frequencies on a's matter
    at.imprint(x, sr, body, 0.6)       x through a short resonant sound: its resonances ring under x (a bell's
                                       metal on anything); x keeps its own colour
    at.recompose(a, b, sr, 16)         a's gesture made of b's matter: a rebuilt from b's 16 spectral shapes
    at.morph(a, b, sr, 0.5)            the sound in between a and b (0: a, 1: b): one colour moving from a's to
                                       b's, a's matter giving way to b's (a curve: a becoming b)
    at.dissolve(x, sr, 0.8)            its partials dissolving into noise of its own colour (a curve: breaking up)
    at.convolve(a, b)                  a through b as a space or a resonator (b an impulse, a hit, a room;
                                       wet, predelay_ms)
    at.match_spectrum(x, ref, sr)      x filtered towards ref's average spectrum (amount=1)
    at.freeze(x, sr, 300, 4000)        the spectrum x has at 300 ms, held for 4 s: a resonance, a drone
    at.blur(x, sr, 200)                the spectrum smeared over 200 ms: attacks melt, the colour stays
    at.keep_attacks(x, y, sr)          y (x treated) with x's attacks put back as they were: spectral treatments
                                       smear a hit's first ~40 ms;  at.attacks(x, sr, fn): fn(x), attacks kept

Dynamics and drive
    at.compress(x, sr, -24, 4)         levels over -24 dB pressed 4:1, brought back to x's level (attack_ms,
                                       release_ms, knee_db, makeup_db, mix: below 1 parallel); ratio 20: a limiter
    at.distort(x, sr, 18, "soft")      driven 18 dB into a curve, the level kept: soft, hard, tube, fold, rectify
    at.crush(x, sr, 6, 4000)           6 bits, held at 4000 Hz: grit and aliasing

Envelope and level
    at.envelope(x, sr, 10)             the level over time (one value per sample, linear)
    at.shape(x, env)                   an envelope imposed (any length: stretched over x)
    at.match_envelope(x, ref, sr)      x with the envelope of ref (its attack, its decay)
    at.decay(x, sr, 800)               an exponential fall: 60 dB down after 800 ms
    at.swell(x, sr, 500)               a rise from nothing over 500 ms
    at.loudness(x, sr)                 LUFS;  at.match_loudness(x, sr, -18)  (a number, or samples to match)

Grains and time
    at.granulate(x, sr, 5000, grain_ms=60, density=30, jitter=1.0, pitch_spread=50, rng=rng)
                                       5 s of grains of x: a cloud (jitter 1: from anywhere in x; 0: read in order),
                                       only from where x sounds (floor_db); by="brightness": read dark to bright;
                                       window "hann", "perc" (struck), "tukey"; pitches=[0, 700, 1200]: a chord
    at.loop(x, sr, 6000, crossfade_ms=100)       repeated with crossfades to 6 s
    at.stutter(x, sr, 120, 6)          its first 120 ms six times

Space
    at.dereverb(x, sr, 1.0)            the room taken out of x: its late reverberation subtracted (rt_ms: the
                                       room's reverberation time, else measured from x); 0.5 halfway
    at.reverb(x, sr, size=0.8, wet=0.4)    Freeverb: a plain room
    at.room(x, sr, 1800, size=0.5, damping=0.5, predelay_ms=12, early=0.5, wet=0.3)
                                       a room of its own: an impulse made for it (each option its own)
    at.room(x, sr, 1200, ir=stairwell, wet=0.4)    a recorded space (an impulse response) as the room
    at.distance(x, sr, 0.7)            far away: lower, darker, narrower, more of it a room
    at.width(x, 1.5)                   stereo wider (0: mono, 1: as it is)
    at.widen(x, sr, 0.6)               width made from one channel (or the same on both), as loud; summed to mono, uncoloured
    at.pan(x, -0.5)                    -1 left .. 1 right (equal power)
    at.fx(x, sr, Chorus(), Distortion(drive_db=12))     any pedalboard plugins, in order

Filters, echoes, modulation, steering
    at.filter(x, sr, "lowpass", 800, q=4)   lowpass, highpass, bandpass, notch, peak, lowshelf, highshelf,
                                       allpass; q 0.7 plain, 5 resonant, 20 ringing; gain_db for peak and shelves
    at.delay(x, sr, 350, feedback=0.4, mix=0.35, tone_hz=3000, spread=1.0)
                                       echoes, darker each time, crossing sides; a moving ms: chorus, flanger
    at.tremolo(x, sr, 5, depth=0.5)    the level going round;  at.ring(x, sr, 200): ring modulation
    at.duck(x, sr, other, 12)          x lowered 12 dB where `other` is loud
    at.transients(x, sr, 6, -3)        more attack, less body (whatever the level)
    at.spectral_gate(x, sr, 6, "peaks")    the partials only ("noise": what lies between them)
    at.resonate(x, sr, midicents=[6000, 6700], decay_ms=2000)
                                       x ringing at those pitches (hz: frequencies, or a sound's own partials)

    at.filter(x, sr, "lowpass", ac.curve([[0, 200], [1, 6000]]), q=6)    a curve: the filter opens
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence, Tuple, Union

import numpy as np

import audio_core as ac

N_FFT, HOP = ac.N_FFT, ac.HOP
Samples = np.ndarray


def _f32(x) -> np.ndarray:
    return np.ascontiguousarray(ac.as_frames(x), dtype=np.float32)


def _length(x: np.ndarray, n: int) -> np.ndarray:
    return x[:n] if len(x) >= n else np.pad(x, ((0, n - len(x)), (0, 0)))


def _framewise(amount, frames: int, sr: float, low: Optional[float] = None, high: Optional[float] = None,
               log: bool = False, hop: int = HOP):
    """A number as it is (a float, clipped), a curve as one value per STFT frame, shaped (1, 1, frames)."""
    if ac.is_curve(amount):
        v = ac.values(amount, frames, sr / hop, log)
        return np.clip(v, low, high)[None, None, :] if low is not None or high is not None else v[None, None, :]
    v = float(amount)
    return float(np.clip(v, low, high)) if low is not None or high is not None else v


def _samplewise(amount, n: int, sr: float, log: bool = False, length: Optional[int] = None) -> np.ndarray:
    """An amount (a number or a curve) as n values, one a sample, as a column (n, 1)."""
    return ac.values(amount, n, sr, log, length)[:, None]


def _peak_safe(y) -> Samples:
    """y as float32 with its peak under 0 dBFS."""
    top = float(np.max(np.abs(y))) if np.size(y) else 0.0
    return (y if top <= 1.0 else y / top * 0.999).astype(np.float32)


def _hop_for(n: int, frames: int = 8) -> int:
    """The hop at N_FFT for n samples: HOP, smaller (down to 16) when the sound is too short for
    `frames` frames. The FFT itself is never made smaller for a short sound (its artifacts would be
    heard): a unit of a few ms is zero-padded into N_FFT frames, close together."""
    hop = HOP
    while hop > 16 and 1 + (n + hop) // hop < frames:
        hop //= 2
    return hop


def _measure_fft(n: int, frames: int = 4) -> int:
    """An FFT that only measures (nothing made with it is heard): MEASURE_FFT, smaller (down to 64)
    when the sound is too short for `frames` frames of it."""
    size = ac.MEASURE_FFT
    while size > 64 and n < size * frames // 2:
        size //= 2
    return size


def _tail_fade(y: np.ndarray, sr: float, tail_ms: float) -> np.ndarray:
    """The end of a result whose tail may be cut short (echoes that hold, a ring longer than its
    tail): faded inside it, 10 % of the tail (20 ms to 1 s; 5 ms with no tail), so it never clicks."""
    tail = max(0.0, float(tail_ms))
    return ac.fade(y, sr, 0.0, min(float(np.clip(0.1 * tail, 20.0, 1000.0)), max(tail, 5.0)))


# ── Time and pitch ───────────────────────────────────────────────────────── #

RUBBER_BAND_MODELS = ("r2", "r3")   # settings.RUBBER_BAND_MODELS
RUBBER_BAND = ["r2"]                # the instance's rubber_band_model (the worker sets it with each request)


def set_rubber_band(model) -> None:
    """The Rubber Band engine of every stretch and pitch shift from now on: r2 or r3 (anything else: r2)."""
    model = str(model or "").lower()
    RUBBER_BAND[0] = model if model in RUBBER_BAND_MODELS else "r2"


def _rubber_band(x, sr: float, **options):
    """pedalboard.time_stretch with the instance's engine (rubber_band_model). r2: Rubber Band's faster
    engine with its long window (a 4096-sample FFT at 48 kHz, the FFT rule); r3: its finer engine
    (measured 2026-12-08, 60 s of stereo: a fixed shift 0.7 s against 2.7 s, a 700-cent glide 1.6 s against 3.8 s)."""
    import pedalboard
    if RUBBER_BAND[0] == "r3":
        return pedalboard.time_stretch(x, sr, high_quality=True, **options)
    return pedalboard.time_stretch(x, sr, high_quality=False, use_long_fft_window=True, **options)

def stretch(x, sr: float, factor: float, cents: float = 0.0, formants: bool = True) -> Samples:
    """`factor` times as long (Rubber Band, through pedalboard), the pitch moved by `cents`. Either may
    be a curve over x: a stretch that slows down, a pitch that bends."""
    x = _f32(x)
    if ac.is_curve(factor) or ac.is_curve(cents):   # moving: per sample of x (Rubber Band reads it every 1024)
        if len(x) < 8:
            return x.copy()
        f = np.clip(ac.values(factor, len(x), sr, log=True), 0.02, 100.0)
        semitones = _stepped(ac.values(cents, len(x), sr) / 100.0, sr)
        f = np.exp(_stepped(np.log(f), sr, scale=1200.0 / np.log(2.0)))   # its steps as small as a cent of speed
        y = _rubber_band(x.T, float(sr), stretch_factor=1.0 / f, pitch_shift_in_semitones=semitones,
                                    preserve_formants=bool(formants))
        return _length(_f32(y.T), max(1, int(round(float(np.sum(f))))))
    factor = float(np.clip(factor, 0.02, 100.0))
    if len(x) < 8 or (abs(factor - 1.0) < 1e-6 and abs(cents) < 1e-6):
        return x.copy()
    y = _rubber_band(x.T, float(sr), stretch_factor=1.0 / factor, pitch_shift_in_semitones=float(cents) / 100.0,
                                preserve_formants=bool(formants))
    return _length(_f32(y.T), int(round(len(x) * factor)))


def fit(x, sr: float, millis: float) -> Samples:
    """Stretched to `millis` exactly: beyond stretch's range (100 times, a fiftieth) in steps; a sound
    of a few samples (nothing to stretch) padded with silence or cut."""
    x = _f32(x)
    want = max(0, ac.ms(sr, millis))
    if not len(x):
        return x
    if len(x) < 8:
        return np.ascontiguousarray(_length(x, want), dtype=np.float32).copy()
    factor = want / len(x)
    if factor <= 0:
        return np.zeros((0, x.shape[1]), dtype=np.float32)
    steps = max(1, int(np.ceil(abs(np.log(factor)) / np.log(50.0))))
    y = x
    for _ in range(steps):
        y = stretch(y, sr, factor ** (1.0 / steps))
    return np.ascontiguousarray(_length(y, want), dtype=np.float32)


def pitch(x, sr: float, cents: float, formants: bool = True) -> Samples:
    """The pitch moved by `cents`, the length kept; a curve bends it over the sound."""
    return stretch(x, sr, 1.0, cents, formants)


def tune(x, sr: float, from_midicents: float, to_midicents: float, formants: bool = True) -> Samples:
    """From the pitch it has to the one wanted (midicents); a curve of midicents: a melody, a glide."""
    wanted = ac.as_curve(to_midicents)
    if wanted is not None:
        return pitch(x, sr, wanted - float(from_midicents), formants)
    return pitch(x, sr, float(to_midicents) - float(from_midicents), formants)


def varispeed(x, sr: float, cents: float) -> Samples:
    """Pitch and length together, as a tape: +1200 is an octave up and half as long."""
    x = _f32(x)
    ratio = 2.0 ** (float(cents) / 1200.0)
    n = max(1, int(round(len(x) / ratio)))
    if len(x) < 2:
        return x.copy()
    from scipy.signal import resample_poly
    from fractions import Fraction
    f = Fraction(n, len(x)).limit_denominator(1000)
    return _length(resample_poly(x, f.numerator, f.denominator, axis=0).astype(np.float32), n)


def glide(x, sr: float, start_cents: float, end_cents: float, formants: bool = True) -> Samples:
    """The pitch moving from start_cents to end_cents over the sound, its length kept."""
    x = _f32(x)
    if len(x) < 8:
        return x.copy()
    curve = _stepped(np.linspace(float(start_cents), float(end_cents), len(x)) / 100.0, sr)
    y = _rubber_band(x.T, float(sr), pitch_shift_in_semitones=curve, preserve_formants=bool(formants))
    return _length(_f32(y.T), len(x))


CURVE_STEP_CENTS = 1.0       # a pitch curve given to Rubber Band moves by at most this between its updates
CURVE_FASTEST = 1024         # samples: Rubber Band reads a curve no more often than this
CURVE_SLOWEST_MS = 500.0     # ... and here at least this often


def _stepped(curve: np.ndarray, sr: float, scale: float = 100.0) -> np.ndarray:
    """A curve per sample (semitones; scale 100: cents, a step of CURVE_STEP_CENTS) as steps Rubber Band
    can follow without cost: held for as long as it moves less than a step (from CURVE_FASTEST samples to
    CURVE_SLOWEST_MS), each step the curve's mean there. pedalboard renders a curve in chunks, one at each
    change, and copies what it made at each one: per sample, a 120 s glide took 17.7 s, a constant shift
    6.6 s (2026-12-08: the four Rubber Band passes of 24 strands of 120 s took 16 minutes); in steps 7 s."""
    c = np.asarray(curve, dtype=np.float64).reshape(-1)
    n = len(c)
    if n < 2 * CURVE_FASTEST:
        return c
    slope = float(np.max(np.abs(np.diff(c[::CURVE_FASTEST])))) / CURVE_FASTEST * scale   # cents a sample, at most
    longest = max(CURVE_FASTEST, int(sr * CURVE_SLOWEST_MS / 1000.0))
    hop = longest if slope <= 0 else int(np.clip(CURVE_STEP_CENTS / slope, CURVE_FASTEST, longest))
    hop = max(CURVE_FASTEST, hop // CURVE_FASTEST * CURVE_FASTEST)
    blocks = -(-n // hop)
    padded = np.concatenate([c, np.full(blocks * hop - n, c[-1])])
    return np.repeat(padded.reshape(blocks, hop).mean(axis=1), hop)[:n]


def _shift(x, sr: float, semitones, formants: bool = True) -> Samples:
    """One Rubber Band pass, the length kept: semitones a number, or one per frame of x (several pitch,
    tune and glide calls in a row on a Sound come here as their sum, audio_compose.Sound: one pass, not
    one each; 2026-12-08: a tune then a glide of 60 s took 11.6 s, together 7.9 s)."""
    x = _f32(x)
    if len(x) < 8:
        return x.copy()
    if isinstance(semitones, np.ndarray):
        semitones = np.asarray(semitones, dtype=np.float64).reshape(-1)
        if semitones.size and float(np.ptp(semitones)) < 1e-9:   # a curve that does not move: the faster pass
            semitones = float(semitones[0])
    if not isinstance(semitones, np.ndarray) and abs(float(semitones)) < 1e-9:
        return x.copy()
    shift = _stepped(semitones, sr) if isinstance(semitones, np.ndarray) else float(semitones)
    y = _rubber_band(x.T, float(sr), pitch_shift_in_semitones=shift, preserve_formants=bool(formants))
    return _length(_f32(y.T), len(x))


def reverse(x) -> Samples:
    return _f32(x)[::-1].copy()


def _envelope_of(mag: np.ndarray, sr: float, n_fft: int) -> np.ndarray:
    """The spectral envelope of magnitudes (..., bins, frames): the cepstrum's first 2 ms."""
    log = np.log(np.maximum(mag, 1e-9))
    cep = np.fft.irfft(log, n=n_fft, axis=-2)
    keep = max(8, int(0.002 * sr))
    lifter = np.zeros(n_fft)
    lifter[:keep] = 1.0
    lifter[-keep + 1:] = 1.0
    shape = [1] * cep.ndim
    shape[-2] = n_fft
    return np.exp(np.fft.rfft(cep * lifter.reshape(shape), axis=-2).real)


def formant(x, sr: float, cents: float) -> Samples:
    """The spectral envelope moved by `cents` (up: a smaller body, down: a larger one), the pitch kept."""
    x = _f32(x)
    S, f, _ = ac.stft(x, sr)
    env = _envelope_of(np.abs(S), sr, N_FFT)
    ratio = 2.0 ** (float(cents) / 1200.0)
    bins = np.arange(len(f))
    at = bins / ratio                      # the new envelope at bin k is the old one at k / ratio
    lo = np.clip(np.floor(at).astype(int), 0, len(f) - 1)
    hi = np.clip(lo + 1, 0, len(f) - 1)
    w = (at - np.floor(at))[None, :, None]
    moved = env[:, lo] * (1 - w) + env[:, hi] * w
    return ac.istft(S * (moved / np.maximum(env, 1e-9)), sr, len(x))


# ── Layers ───────────────────────────────────────────────────────────────── #

def split(x, sr: float, margin: float = 1.0) -> Tuple[Samples, Samples]:
    """(harmonic, percussive): what holds over time and what holds over frequency (median filtering).
    margin above 1 leaves what is neither out of both."""
    import librosa
    x = _f32(x)
    S, _, _ = ac.stft(x, sr)
    mag = np.abs(S).mean(axis=0)
    # 31 frames in time; in frequency as many Hz as librosa's 31 bins at 2048
    mh, mp = librosa.decompose.hpss(mag, kernel_size=(31, (31 * N_FFT // 2048) | 1), margin=margin, mask=True)
    return ac.istft(S * mh[None], sr, len(x)), ac.istft(S * mp[None], sr, len(x))


def harmonic(x, sr: float, margin: float = 1.0) -> Samples:
    return split(x, sr, margin)[0]


def percussive(x, sr: float, margin: float = 1.0) -> Samples:
    return split(x, sr, margin)[1]


def layers(x, sr: float, count: int = 4, seed: int = 0) -> list:
    """`count` layers that sum to x: each one spectral shape of the sound with its own level over time
    (non-negative matrix factorization of the spectrogram), ordered from the lowest to the brightest."""
    from sklearn.decomposition import NMF
    x = _f32(x)
    count = max(1, int(count))
    if count == 1:
        return [x.copy()]
    n_fft, hop = N_FFT, _hop_for(len(x), count)   # a short sound: frames closer together, one for every layer
    S, f, _ = ac.stft(x, sr, n_fft, hop)
    mag = np.abs(S).mean(axis=0) + 1e-9
    if min(mag.shape) < count:             # too short even so: x itself, then silent layers (still `count`, still x in sum)
        return [x.copy()] + [np.zeros_like(x) for _ in range(count - 1)]
    model = NMF(n_components=count, init="nndsvda", max_iter=300, random_state=seed)
    W = model.fit_transform(mag)           # (bins, count)
    H = model.components_                  # (count, frames)
    parts = W[:, :, None] * H[None, :, :]  # (bins, count, frames)
    total = parts.sum(axis=1, keepdims=True)
    masks = np.where(total > 1e-12, parts / np.maximum(total, 1e-12), 1.0 / count)   # nothing found there: shared, still x in sum
    order = np.argsort((W * f[:, None]).sum(axis=0) / np.maximum(W.sum(axis=0), 1e-12))
    return [ac.istft(S * masks[None, :, k, :], sr, len(x), n_fft, hop) for k in order]


def _nmf(V: np.ndarray, count: int, seed: int = 0, W: Optional[np.ndarray] = None,
         iterations: int = 120) -> Tuple[np.ndarray, np.ndarray]:
    """V (bins, frames) ~ W (bins, count) @ H (count, frames), all non-negative (Kullback-Leibler,
    multiplicative updates). With W given, only H is found: V told in W's shapes."""
    rng = np.random.default_rng(int(seed))
    V = np.asarray(V, dtype=np.float64) + 1e-9
    learn = W is None
    W = rng.random((V.shape[0], count)) + 0.1 if learn else np.asarray(W, dtype=np.float64)
    W = W / np.maximum(W.sum(axis=0, keepdims=True), 1e-12)
    H = np.full((W.shape[1], V.shape[1]), float(V.mean())) * (0.5 + rng.random((W.shape[1], V.shape[1])))
    for _ in range(int(iterations)):
        H *= (W.T @ (V / (W @ H + 1e-12))) / np.maximum(W.sum(axis=0)[:, None], 1e-12)
        if learn:
            W *= ((V / (W @ H + 1e-12)) @ H.T) / np.maximum(H.sum(axis=1)[None, :], 1e-12)
            norm = np.maximum(W.sum(axis=0), 1e-12)
            W /= norm
            H *= norm[:, None]
    return W, H


def decompose(x, sr: float, count: int = 8, seed: int = 0) -> dict:
    """x as `count` spectral shapes and when each sounds (NMF of its spectrogram), lowest shape first:
    {"shapes": (bins, count), each summing to 1; "levels": (count, frames), how much of each shape
    at each frame; "hz": each bin's frequency; "ms": each frame's time}. Change the levels (move,
    stretch, silence, swap them) or the shapes, then at.rebuild."""
    x = _f32(x)
    S, f, t = ac.stft(x, sr)
    W, H = _nmf(np.abs(S).mean(axis=0), max(1, int(count)), seed)
    order = np.argsort((W * f[:, None]).sum(axis=0))
    return {"shapes": W[:, order].astype(np.float32), "levels": H[order].astype(np.float32), "hz": f, "ms": t}


def rebuild(x, sr: float, parts: dict, iterations: int = 16) -> Samples:
    """parts (from at.decompose, changed or not) heard: their spectrogram with x's length and channels,
    started from x's phases (its movement) and made whole by `iterations` rounds of Griffin-Lim.
    Levels of another length are read over x's frames."""
    x = _f32(x)
    W, H = np.asarray(parts["shapes"], dtype=np.float64), np.asarray(parts["levels"], dtype=np.float64)
    n_fft = 2 * (W.shape[0] - 1)               # the FFT the shapes were found with
    if n_fft < 64 or n_fft > ac.STEADY_FFT or n_fft & (n_fft - 1):
        raise ValueError(f"rebuild: shapes of {W.shape[0]} bins, the spectrum here has {N_FFT // 2 + 1}")
    hop = _hop_for(len(x))
    S, f, _ = ac.stft(x, sr, n_fft, hop)
    if H.shape[1] != S.shape[2]:
        pos = np.linspace(0, H.shape[1] - 1, S.shape[2])
        H = np.stack([np.interp(pos, np.arange(H.shape[1]), h) for h in H]) if H.shape[1] > 1 else np.repeat(H, S.shape[2], axis=1)
    mono = np.maximum(W @ H, 0.0)
    amp = np.abs(S)
    share = (amp + 1e-9) / (amp.mean(axis=0, keepdims=True) + 1e-9)               # each channel's share kept
    middle = S.mean(axis=0)
    offset = np.exp(1j * (np.angle(S) - np.angle(middle)[None]))                    # and its place in the image
    phase = np.exp(1j * np.angle(middle))
    for _ in range(max(0, int(iterations))):                                       # Griffin-Lim, once, in mono
        Y, _, _ = ac.stft(ac.istft(mono * phase, sr, len(x), n_fft, hop), sr, n_fft, hop)
        phase = np.exp(1j * np.angle(Y[0, :, :mono.shape[1]]))
    y = ac.istft(mono[None] * share * phase[None] * offset, sr, len(x), n_fft, hop)
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    return y if peak <= 1.0 else (y / peak * 0.999).astype(np.float32)


def band(x, sr: float, low: Optional[float] = None, high: Optional[float] = None, order: int = 4) -> Samples:
    from scipy import signal
    x = _f32(x)
    nyquist = sr / 2.0
    low = None if low is None or low <= 0 else min(float(low), nyquist * 0.99)
    high = None if high is None or high >= nyquist else max(float(high), 1.0)
    if low is None and high is None or len(x) < 16:
        return x.copy()
    if low is not None and high is not None:
        sos = signal.butter(order, [low, max(high, low * 1.01)], btype="band", fs=sr, output="sos")
    elif low is not None:
        sos = signal.butter(order, low, btype="high", fs=sr, output="sos")
    else:
        sos = signal.butter(order, high, btype="low", fs=sr, output="sos")
    taps = 2 * len(sos) + 1 - min(int((sos[:, 2] == 0).sum()), int((sos[:, 5] == 0).sum()))   # sosfiltfilt's own padlen
    padlen = 3 * taps if len(x) > 3 * taps else len(x) - 1                                  # a very short sound: less padding
    return signal.sosfiltfilt(sos, x, axis=0, padlen=padlen).astype(np.float32)


def attack(x, sr: float, millis: float = 80.0, fade_ms: float = 10.0) -> Samples:
    x = _f32(x)
    return ac.fade(x[:ac.ms(sr, millis)], sr, 0, fade_ms)


def body(x, sr: float, millis: float = 80.0, fade_ms: float = 10.0) -> Samples:
    """What follows the first `millis`; of a sound shorter than that, its last fade_ms (never nothing)."""
    x = _f32(x)
    if not len(x):
        return np.zeros((1, x.shape[1]), dtype=np.float32)
    start = min(ac.ms(sr, millis), max(0, len(x) - max(1, ac.ms(sr, fade_ms))))
    return ac.fade(x[start:], sr, fade_ms, 0)


# ── Spectrum ─────────────────────────────────────────────────────────────── #

def _frames_like(S: np.ndarray, count: int) -> np.ndarray:
    """Spectra (channels, bins, frames) read over `count` frames (the nearest frame of each)."""
    if S.shape[2] == count:
        return S
    idx = np.clip(np.round(np.linspace(0, S.shape[2] - 1, count)).astype(int), 0, S.shape[2] - 1)
    return S[:, :, idx]


CROSS_MODES = ("envelope", "partials")


def _like_channels(b: np.ndarray, chans: int) -> np.ndarray:
    """b with `chans` channels: more than that mixed down (not dropped), fewer copied."""
    return ac.channels(ac.mono(b) if b.shape[1] > chans else b, chans)


def cross(a, b, sr: float, amount: float = 1.0, follow: bool = True, mode: str = "envelope",
          floor_db: float = 60.0) -> Samples:
    """Cross-synthesis. mode "envelope": a's fine structure (its pitch, its noise, its movement) under
    b's spectral envelope, so a speaks with b's colour. mode "partials": the other half: a's energy
    gathered into b's partials (b's spectrum with its envelope flattened), so a sounds b's pitches and
    ringing frequencies, each moment as loud as a. b is read over a's length; follow=False uses b at
    its average instead of b at each moment. amount 0..1: how much of b (a curve: b comes and goes).
    A stereo b on a mono a is mixed down. floor_db: in "envelope", the moments of a more than floor_db
    under its loudest are lowered as much again (its quiet tails and noise stay quiet, not b-loud); in
    "partials", where b is that far under its loudest, a stays as it is."""
    if mode not in CROSS_MODES:
        raise ValueError(f"cross: mode {mode!r}, one of {', '.join(CROSS_MODES)}")
    a, b = _f32(a), _f32(b)
    A, _, _ = ac.stft(a, sr)
    B, _, _ = ac.stft(b if b.shape[1] == a.shape[1] else ac.mono(b), sr)   # other channels: b mixed down
    k = _framewise(amount, A.shape[2], sr, 0.0, 1.0)   # a curve: (1, 1, frames)
    if mode == "partials":
        mag = np.abs(B).mean(axis=0, keepdims=True)                                   # (1, bins, frames)
        mag = _frames_like(mag, A.shape[2]) if follow else np.repeat(mag.mean(axis=2, keepdims=True), A.shape[2], axis=2)
        peaks = mag / np.maximum(_envelope_of(mag, sr, N_FFT), 1e-9)
        gain = peaks ** (2.0 * k)
        level = mag.sum(axis=1)                                                       # (1, frames): b's level
        silent = level <= max(float(level.max()) if level.size else 0.0, 1e-12) * ac.db(-float(floor_db))
        gain = np.where(silent[:, None, :], 1.0, gain)                                # b silent: a as it is
        have = (np.abs(A) ** 2).sum(axis=(0, 1))
        got = (np.abs(A * gain) ** 2).sum(axis=(0, 1))
        gain = gain * np.where(got > 1e-18, np.sqrt(have / np.maximum(got, 1e-18)), 1.0)[None, None, :]
        return _peak_safe(ac.istft(A * gain, sr, len(a)))
    env_a = _envelope_of(np.abs(A), sr, N_FFT)
    env_b = _envelope_of(np.abs(B), sr, N_FFT)
    env_b = _frames_like(env_b, A.shape[2]) if follow else np.repeat(env_b.mean(axis=2, keepdims=True), A.shape[2], axis=2)
    if env_b.shape[0] != env_a.shape[0]:
        env_b = np.repeat(env_b[:1], env_a.shape[0], axis=0)
    gain = (env_b / np.maximum(env_a, 1e-9)) ** k
    level = np.sqrt((np.abs(A) ** 2).sum(axis=(0, 1)))                              # a's level at each frame
    floor = max(float(level.max()) if level.size else 0.0, 1e-12) * ac.db(-float(floor_db))
    gain = gain * (level / np.maximum(level, floor))[None, None, :] ** k              # a's quiet moments stay quiet
    return _peak_safe(ac.istft(A * gain, sr, len(a)))


MORPH_MODES = ("envelope", "magnitudes")
MORPH_SMOOTH_FRAMES = 5   # morph: each part's level is smoothed over so many frames (~50 ms), so it does not pump
MORPH_SILENT_DB = -60.0   # morph: a moment this far under the loudest is silent (fully heard from 20 dB above)
MORPH_RANGE_DB = 60.0     # morph: an envelope reaches at most so far under its loudest band (a pure tone's
                          # envelope falls ~100 dB away from it: the colour in between would be all dark)


def _unit_power(F: np.ndarray) -> np.ndarray:
    """A fine structure (channels, bins, frames) at the same power in every frame."""
    return F / np.sqrt(np.maximum((np.abs(F) ** 2).mean(axis=1, keepdims=True), 1e-24))


def _frame_levels(S: np.ndarray) -> np.ndarray:
    """Each frame's level (the root of its energy over every channel and bin), shape (frames,)."""
    return np.sqrt((np.abs(S) ** 2).sum(axis=(0, 1)))


def _morph_envelope(S: np.ndarray, sr: float) -> np.ndarray:
    env = _envelope_of(np.abs(S), sr, N_FFT)
    top = env.max(axis=1, keepdims=True)
    return np.maximum(env, np.maximum(top * 10.0 ** (-MORPH_RANGE_DB / 20.0), 1e-12))


def morph(a, b, sr: float, position: float = 0.5, mode: str = "envelope") -> Samples:
    """The sounds between a (0) and b (1); b is read over a's length. position may be a curve: a
    turning into b, one sound becoming the other rather than two crossfading.
    mode "envelope": one colour moving from a's spectral envelope to b's (in dB), and inside it a's
    matter (its partials, its noise, its phases) giving way to b's, power for power: at 0.5 half of
    the power is a's matter and half b's, both in the colour between theirs. Nothing is switched at
    once and the middle is as full as the ends; where one of the two is silent the moment is the
    other's. The level goes from a's to b's moment by moment, power for power.
    mode "magnitudes" (before 2026-12-03): magnitudes interpolated in dB, a's phases below the middle
    and b's above it (every bin switches at 0.5, and what only one of them has is hollowed out)."""
    if mode not in MORPH_MODES:
        raise ValueError(f"morph: mode {mode!r}, one of {', '.join(MORPH_MODES)}")
    a, b = _f32(a), _f32(b)
    A, _, _ = ac.stft(a, sr)
    B, _, _ = ac.stft(_like_channels(b, a.shape[1]), sr)
    B = _frames_like(B, A.shape[2])
    k = _framewise(position, A.shape[2], sr, 0.0, 1.0)   # a curve: from one into the other over time
    if mode == "magnitudes":
        mag = np.exp((1 - k) * np.log(np.abs(A) + 1e-9) + k * np.log(np.abs(B) + 1e-9))
        phase = np.where(k < 0.5, np.angle(A), np.angle(B)) if isinstance(k, np.ndarray) else np.angle(A if k < 0.5 else B)
        return ac.istft(mag * np.exp(1j * phase), sr, len(a))
    from scipy.ndimage import uniform_filter1d
    frames = A.shape[2]
    k = np.broadcast_to(np.asarray(k, dtype=np.float64).reshape(-1), (frames,)) if np.ndim(k) else np.full(frames, float(k))
    la, lb = _frame_levels(A), _frame_levels(B)
    pa, pb = (1.0 - k) * la ** 2, k * lb ** 2
    target = np.sqrt(pa + pb)                                  # the level: power for power
    # how much of b at each frame: k where both sound; where one is silent (MORPH_SILENT_DB under the
    # loudest moment of either), the other's
    loudest = max(float(la.max(initial=0.0)), float(lb.max(initial=0.0)), 1e-12)
    heard = lambda lv: np.clip((20.0 * np.log10(np.maximum(lv, 1e-12) / loudest) - MORPH_SILENT_DB) / 20.0, 0.0, 1.0)
    wa, wb = (1.0 - k) * heard(la), k * heard(lb)
    kk = np.where(wa + wb > 0, wb / np.maximum(wa + wb, 1e-12), k)
    env_a, env_b = _morph_envelope(A, sr), _morph_envelope(B, sr)
    w = kk[None, None, :]
    env = np.exp((1.0 - w) * np.log(env_a) + w * np.log(env_b))          # the colour between theirs
    part_a = _unit_power(A / env_a) * env                                 # a's matter in that colour
    part_b = _unit_power(B / env_b) * env
    floor = loudest * 1e-6                                                # 120 dB under the loudest
    gain_a = np.sqrt(1.0 - kk) * target / np.maximum(_frame_levels(part_a), floor)      # each its share of the power
    gain_b = np.sqrt(kk) * target / np.maximum(_frame_levels(part_b), floor)
    gain_a = uniform_filter1d(gain_a, MORPH_SMOOTH_FRAMES, mode="nearest")
    gain_b = uniform_filter1d(gain_b, MORPH_SMOOTH_FRAMES, mode="nearest")
    Y = part_a * gain_a[None, None, :] + part_b * gain_b[None, None, :]
    return _peak_safe(ac.istft(Y, sr, len(a)))


def _smooth_power(power: np.ndarray, octave: float = 1.0 / 3.0) -> np.ndarray:
    """A power spectrum (..., bins, frames) smoothed over `octave` around each bin (at least 5 bins):
    its colour without its partials."""
    bins = power.shape[-2]
    half = np.maximum(2, np.round(np.arange(bins) * (2.0 ** (octave / 2.0) - 1.0))).astype(np.int64)
    lo, hi = np.clip(np.arange(bins) - half, 0, bins - 1), np.clip(np.arange(bins) + half, 0, bins - 1)
    cs = np.concatenate([np.zeros(power.shape[:-2] + (1, power.shape[-1])), np.cumsum(power, axis=-2)], axis=-2)
    return (np.take(cs, hi + 1, axis=-2) - np.take(cs, lo, axis=-2)) / (hi - lo + 1)[:, None]


def _moving_rms(x: np.ndarray, width: int) -> np.ndarray:
    """The level of x (all its channels) over `width` samples around each one, (frames,)."""
    from scipy.ndimage import uniform_filter1d
    return np.sqrt(np.maximum(uniform_filter1d((x.astype(np.float64) ** 2).mean(axis=1), max(1, width), mode="nearest"), 0.0))


def dissolve(x, sr: float, amount: float = 1.0, rng=None) -> Samples:
    """Its partials dissolving into noise of its own colour: at each moment the spectrum loses its peaks
    (smoothed over a third of an octave) and its phases scatter. amount 0: x as it is; 1: a noise with
    x's colour and x's level over time (a ringing metal as a hiss shaped like it). amount may be a curve:
    a resonance breaking up into noise. The scattering takes the run's chances (rng)."""
    rng = ac.chances(rng)
    x = _f32(x)
    if len(x) < 16:
        return x.copy()
    S, _, _ = ac.stft(x, sr)
    k = _framewise(amount, S.shape[2], sr, 0.0, 1.0)
    if not np.any(np.asarray(k) > 0):
        return x.copy()
    mag = np.abs(S)
    smooth = np.sqrt(_smooth_power(mag ** 2))
    scatter = rng.uniform(-np.pi, np.pi, S.shape)
    y = ac.istft(((1.0 - k) * mag + k * smooth) * np.exp(1j * (np.angle(S) + k * scatter)), sr, len(x))
    width = ac.ms(sr, 20)
    gain = _moving_rms(x, width) / np.maximum(_moving_rms(y, width), 1e-9)
    gain = np.where(_moving_rms(x, width) > 1e-9, np.clip(gain, 0.0, 16.0), 0.0)   # its level kept, moment by moment
    return _peak_safe(y * gain[:, None])


def convolve(a, b, normalize: bool = True, wet: float = 1.0, predelay_ms: float = 0.0, sr: float = 48000.0) -> Samples:
    """a through b (b as an impulse response: a room, a resonant hit). The result is as long as both
    (and the predelay). normalize: as loud at its peak as a. wet 0..1 (a curve: the space comes and
    goes): how much of it is the convolved sound, the rest a as it is (1: all of it, as before).
    predelay_ms: silence before b answers (pass sr; a Sound passes its own). A whole room, its decay
    and its stereo: at.room(x, sr, ir=b)."""
    from scipy.signal import fftconvolve
    a, b = _f32(a), _f32(b)
    c = max(a.shape[1], b.shape[1])
    a, b = ac.channels(a, c), ac.channels(b, c)
    if predelay_ms and float(predelay_ms) > 0:
        b = np.pad(b, ((ac.ms(sr, predelay_ms), 0), (0, 0)))
    y = np.stack([fftconvolve(a[:, k], b[:, k]) for k in range(c)], axis=1).astype(np.float32)
    if normalize and y.size:
        peak, want = float(np.max(np.abs(y))), float(np.max(np.abs(a)))
        if peak > 0:
            y = y * (want / peak)
    if not ac.is_curve(wet) and float(wet) >= 1.0:
        return y.astype(np.float32)
    k = np.clip(_samplewise(wet, len(y), sr, length=len(a)), 0.0, 1.0)
    return _peak_safe(y * k + _length(a, len(y)) * (1.0 - k))


def _rms(x) -> float:
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2))) if np.size(x) else 0.0


def _whiten(ir: np.ndarray, sr: float, smooth_ms: float = 3.0) -> np.ndarray:
    """An impulse response with its spectral envelope flattened (cepstrum liftered at smooth_ms): its
    resonances stay, its colour goes."""
    n = 1 << int(np.ceil(np.log2(max(2, 2 * len(ir)))))
    F = np.fft.rfft(ir, n=n, axis=0)
    cep = np.fft.irfft(np.log(np.abs(F) + 1e-9), n=n, axis=0)
    keep = max(4, int(smooth_ms * sr / 1000.0))
    cep[keep:n - keep + 1] = 0.0
    env = np.exp(np.fft.rfft(cep, n=n, axis=0).real)
    return np.fft.irfft(F / np.maximum(env, 1e-9), n=n, axis=0)[:len(ir)].astype(np.float32)


def imprint(x, sr: float, body, amount: float = 0.6, length_ms: float = 600.0, whiten: bool = True) -> Samples:
    """x through `body` as a resonator: the body's first length_ms from its loudest moment (faded out),
    convolved with x and mixed in at x's level. whiten: the body's colour flattened, so x keeps its own
    colour and gains the body's resonances (a bell's metal on rain); False: the body's colour too.
    amount 0: x, 1: only what rings. The result is longer by the body's length."""
    from scipy.signal import fftconvolve
    x, b = _f32(x), _f32(body)
    if not len(x) or len(b) < 8:
        return x.copy()
    m = ac.mono(b)[:, 0]
    start = max(0, int(np.argmax(np.abs(m))) - ac.ms(sr, 2))
    ir = m[start:start + max(8, ac.ms(sr, length_ms))].astype(np.float64)
    ir *= np.linspace(1.0, 0.0, len(ir)) ** 2                                       # rings out, no edge
    if not np.any(np.abs(ir) > 1e-9):                                               # a silent body: nothing rings, x as it is
        return x.copy()
    if whiten:
        ir = _whiten(ir, sr) * np.linspace(1.0, 0.0, len(ir)) ** 0.5
    wet = np.stack([fftconvolve(x[:, c], ir) for c in range(x.shape[1])], axis=1)
    level = _rms(wet[:len(x)])
    if level > 0:
        wet *= _rms(x) / level
    if ac.is_curve(amount):   # over x; the ringing after it holds the last value
        k = np.clip(_samplewise(amount, len(wet), sr, length=len(x)), 0.0, 1.0)
        y = wet * k
        y[:len(x)] += x * (1.0 - k[:len(x)])
        return _peak_safe(y)
    k = float(np.clip(amount, 0.0, 1.0))
    y = wet * k
    y[:len(x)] += x * (1.0 - k)
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    return (y if peak <= 1.0 else y / peak * 0.999).astype(np.float32)


def recompose(a, b, sr: float, count: int = 16, iterations: int = 100, seed: int = 0) -> Samples:
    """a's gesture made of b's matter: b taken apart into `count` spectral shapes, a told in those
    shapes only (when and how much of each, NMF with b's shapes fixed), and heard with a's length,
    channels and movement (at.rebuild). More shapes: closer to a; fewer: more of b."""
    a, b = _f32(a), _f32(b)
    if len(a) < 16 or len(b) < 16:
        return a.copy()
    A, _, _ = ac.stft(a, sr, N_FFT, _hop_for(len(a)))   # short sounds: frames closer, never a smaller FFT
    B, _, _ = ac.stft(b, sr, N_FFT, _hop_for(len(b)))
    W, _ = _nmf(np.abs(B).mean(axis=0), max(1, int(count)), seed, iterations=iterations)
    V = np.abs(A).mean(axis=0)
    _, H = _nmf(V, W.shape[1], seed, W=W, iterations=iterations)
    have, got = (V.astype(np.float64) ** 2).sum(axis=0), ((W @ H) ** 2).sum(axis=0)
    H = H * np.sqrt(have / np.maximum(got, 1e-18))[None, :]                        # each moment as strong as a's
    return rebuild(a, sr, {"shapes": W, "levels": H})


def match_spectrum(x, ref, sr: float, amount: float = 1.0, smooth_bins: int = 9) -> Samples:
    """x filtered so that its average spectrum goes towards ref's (a static filter, at most 24 dB).
    smooth_bins: the smoothing, in bins of a 2048 FFT (~23 Hz each at 48 kHz); the filter itself at
    STEADY_FFT."""
    from scipy.ndimage import uniform_filter1d
    x, ref = _f32(x), _f32(ref)
    n_fft, hop = ac.STEADY_FFT, ac.STEADY_HOP
    X, _, _ = ac.stft(x, sr, n_fft, hop)
    R, _, _ = ac.stft(ref, sr, n_fft, hop)
    width = max(1, int(smooth_bins) * n_fft // 2048)
    px = uniform_filter1d((np.abs(X) ** 2).mean(axis=(0, 2)), width)
    pr = uniform_filter1d((np.abs(R) ** 2).mean(axis=(0, 2)), width)
    gain_db = np.clip(5.0 * np.log10(np.maximum(pr, 1e-12) / np.maximum(px, 1e-12)), -24.0, 24.0)
    if ac.is_curve(amount):   # the filter coming and going
        return ac.istft(X * 10.0 ** (gain_db[None, :, None] * _framewise(amount, X.shape[2], sr, hop=hop) / 20.0),
                        sr, len(x), n_fft, hop)
    gain_db = gain_db * float(amount)
    return ac.istft(X * (10.0 ** (gain_db / 20.0))[None, :, None], sr, len(x), n_fft, hop)


def freeze(x, sr: float, at_ms: float, millis: float, spread_ms: float = 60.0, rng=None, fade_ms: float = 10.0) -> Samples:
    """The spectrum x has around at_ms held for `millis`: every bin a steady partial, so a hit becomes
    its own resonance and a moment becomes a drone. fade_ms in and out, so it does not click."""
    rng = ac.chances(rng)   # none given: the run's (seed and variation)
    x = _f32(x)
    n_fft, hop = ac.STEADY_FFT, ac.STEADY_HOP                        # a held spectrum: the finest bins
    S, _, t = ac.stft(x, sr, n_fft, hop)
    near = np.abs(t - float(at_ms)) <= max(float(spread_ms), hop * 1000.0 / sr)
    if not near.any():
        near[np.argmin(np.abs(t - float(at_ms)))] = True
    mag = np.abs(S[:, :, near]).mean(axis=2)                         # (channels, bins)
    count = max(2, ac.ms(sr, millis) // hop + 1)
    advance = 2 * np.pi * np.arange(mag.shape[1]) * hop / n_fft      # each bin's own frequency
    start = rng.uniform(0, 2 * np.pi, mag.shape)
    # alive, not a held tone (the same drift a second as at 2048 / 512)
    drift = np.cumsum(rng.normal(0, 0.15 * np.sqrt(hop / HOP), (mag.shape[0], mag.shape[1], count)), axis=2)
    phase = start[:, :, None] + advance[None, :, None] * np.arange(count)[None, None, :] + drift
    y = ac.istft(mag[:, :, None] * np.exp(1j * phase), sr, ac.ms(sr, millis), n_fft, hop)
    edge = min(float(fade_ms), len(y) * 1000.0 / sr / 4.0)
    return ac.fade(y, sr, edge, edge)


def blur(x, sr: float, millis: float) -> Samples:
    """The magnitudes averaged over `millis`, the phases kept: attacks soften into the colour."""
    from scipy.ndimage import uniform_filter1d
    x = _f32(x)
    S, _, _ = ac.stft(x, sr)
    width = max(1, int(round(float(millis) * sr / 1000.0 / HOP)))
    mag = uniform_filter1d(np.abs(S), width, axis=2, mode="nearest")
    return ac.istft(mag * np.exp(1j * np.angle(S)), sr, len(x))


# ── Envelope and level ───────────────────────────────────────────────────── #

def envelope(x, sr: float, millis: float = 10.0) -> np.ndarray:
    """The level of x over time: the RMS over `millis`, one value per sample (linear)."""
    from scipy.ndimage import uniform_filter1d
    x = _f32(x)
    if not len(x):
        return np.zeros(0, dtype=np.float32)
    power = (x.astype(np.float64) ** 2).mean(axis=1)
    return np.sqrt(np.maximum(uniform_filter1d(power, max(1, ac.ms(sr, millis)), mode="nearest"), 0.0)).astype(np.float32)


def shape(x, env, sr: float = 48000.0) -> Samples:
    """x multiplied by an envelope of any length (stretched over x), or by a curve (ac.curve ...)."""
    x = _f32(x)
    if isinstance(env, ac.Curve) or (isinstance(env, (list, tuple)) and ac.is_curve(env)):
        return (x * _samplewise(env, len(x), sr)).astype(np.float32)
    env = np.asarray(env, dtype=np.float64).reshape(-1)
    if not len(x) or not len(env):
        return x.copy()
    if len(env) != len(x):
        env = np.interp(np.linspace(0, len(env) - 1, len(x)), np.arange(len(env)), env)
    return (x * env[:, None]).astype(np.float32)


def match_envelope(x, ref, sr: float, millis: float = 10.0, floor_db: float = -50.0) -> Samples:
    """x with ref's envelope (read over x's length): x is levelled, then ref's level is imposed."""
    x = _f32(x)
    own = envelope(x, sr, millis).astype(np.float64)
    want = envelope(ref, sr, millis).astype(np.float64)
    if not len(own) or not len(want):
        return x.copy()
    want = np.interp(np.linspace(0, len(want) - 1, len(x)), np.arange(len(want)), want)
    floor = max(float(own.max()) * ac.db(floor_db), 1e-9)
    y = x * (want / np.maximum(own, floor))[:, None]
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    return (y / peak * min(1.0, float(want.max()) * 3)).astype(np.float32) if peak > 1.0 else y.astype(np.float32)


def decay(x, sr: float, millis: float, start_ms: float = 0.0) -> Samples:
    """An exponential fall from start_ms on: 60 dB down after `millis`."""
    x = _f32(x)
    t = np.maximum(0.0, np.arange(len(x)) / sr * 1000.0 - float(start_ms))
    return (x * (10.0 ** (-3.0 * t / max(float(millis), 1.0)))[:, None]).astype(np.float32)


def swell(x, sr: float, millis: float, curve: float = 2.0) -> Samples:
    """A rise from nothing over `millis` (curve above 1: slow at first)."""
    x = _f32(x)
    n = min(len(x), ac.ms(sr, millis))
    env = np.ones(len(x))
    env[:n] = np.linspace(0.0, 1.0, n) ** float(curve)
    return (x * env[:, None]).astype(np.float32)


def loudness(x, sr: float) -> float:
    """Integrated loudness in LUFS (BS.1770); the RMS level in dB for less than 400 ms. Any number of
    channels: up to five weighted as pyloudnorm weighs them (1.41 for the 4th and 5th), more each weighted 1
    (BS.1770 for a channel that is no surround), summed before the gates."""
    x = _f32(x)
    if len(x) >= int(0.4 * sr) + 1:
        value = _loudness_many(x, sr)
        if np.isfinite(value):
            return value
    rms = float(np.sqrt(np.mean(x.astype(np.float64) ** 2))) if x.size else 0.0
    return ac.to_db(rms)


_K_SOS: Dict[int, np.ndarray] = {}   # pyloudnorm's K-weighting as one filter, by rate


def _loudness_many(x: np.ndarray, sr: float) -> float:
    """BS.1770 integrated loudness: pyloudnorm's K-weighting and gates (400 ms blocks, 75% overlap, -70 LUFS
    absolute, -10 LU relative), the channels' powers summed, weighted. The K-weighting's two filters in one
    pass, the power summed without a squared copy (2026-12-08: 0.31 s -> 0.11 s for 60 s of 8 channels, the
    same value; a run measures 20 to 30 times)."""
    from scipy.signal import sosfilt, tf2sos
    rate = int(sr)
    if rate not in _K_SOS:
        import pyloudnorm
        meter = pyloudnorm.Meter(rate)
        _K_SOS[rate] = np.concatenate([tf2sos(f.passband_gain * f.b, f.a) for f in meter._filters.values()])
    x = ac.as_frames(x)
    k = sosfilt(_K_SOS[rate], x, axis=0)   # the high shelf, then the high pass
    weights = np.ones(k.shape[1])
    if k.shape[1] <= 5:
        weights[3:5] = 1.41   # pyloudnorm's surround channels
    block, step = int(round(0.4 * sr)), int(round(0.1 * sr))
    power = np.concatenate([[0.0], np.cumsum((k * k) @ weights)])
    starts = np.arange(0, len(k) - block + 1, step)
    z = (power[starts + block] - power[starts]) / block
    with np.errstate(divide="ignore"):
        blocks = -0.691 + 10.0 * np.log10(z)
    kept = z[blocks >= -70.0]
    if not len(kept):
        return -np.inf
    relative = -0.691 + 10.0 * np.log10(kept.mean()) - 10.0
    kept = z[(blocks >= -70.0) & (blocks > relative)]
    return float(-0.691 + 10.0 * np.log10(kept.mean())) if len(kept) else -np.inf


def match_loudness(x, sr: float, target: Union[float, np.ndarray], limit_db: float = 30.0) -> Samples:
    """x at `target` LUFS, or as loud as the samples given (peaks kept under 0 dBFS)."""
    x = _f32(x)
    want = float(target) if np.isscalar(target) else loudness(target, sr)
    have = loudness(x, sr)
    if have <= -119.0 or not np.isfinite(want):
        return x.copy()
    y = x * ac.db(float(np.clip(want - have, -limit_db, limit_db)))
    peak = float(np.max(np.abs(y)))
    return (y / peak * 0.999).astype(np.float32) if peak > 0.999 else y.astype(np.float32)


# ── Dynamics and drive ───────────────────────────────────────────────────── #

def _smooth_gain(target, attack, release):
    """The gain reduction (dB, <= 0) followed with an attack (falling) and a release (rising)."""
    out = np.empty_like(target)
    y = target[0] if target.shape[0] else 0.0          # a sound that starts loud is pressed from its start
    for i in range(target.shape[0]):
        g = target[i]
        if g < y:
            y = attack * y + (1.0 - attack) * g
        else:
            y = release * y + (1.0 - release) * g
        out[i] = y
    return out


_SMOOTH = None


def _smoother():
    global _SMOOTH
    if _SMOOTH is None:
        try:
            import numba
            _SMOOTH = numba.njit(cache=False, nogil=True)(_smooth_gain)
        except Exception:   # no numba: the same loop, slower
            _SMOOTH = _smooth_gain
    return _SMOOTH


def compress(x, sr: float, threshold_db: float = -24.0, ratio: float = 4.0, attack_ms: float = 5.0,
             release_ms: float = 120.0, knee_db: float = 6.0, makeup_db: Optional[float] = None,
             mix: float = 1.0) -> Samples:
    """Levels over threshold_db (dBFS) pressed down ratio:1, the channels together (ratio 20 or more:
    a limiter). The gain falls in attack_ms when the level rises over it (looking that far ahead, so
    peaks do not pass) and comes back in release_ms.
    makeup_db None: brought back to x's own level, so the compression is heard as density and pressure,
    not as a drop. mix below 1: parallel compression, the untouched sound under the pressed one."""
    x = _f32(x)
    if len(x) < 2:
        return x.copy()
    from scipy.ndimage import maximum_filter1d
    ahead = max(1, ac.ms(sr, max(float(attack_ms), 0.1) * 2))                       # the gain is down before the peak
    peak = maximum_filter1d(np.abs(x).max(axis=1).astype(np.float64), ahead, origin=-(ahead // 2))
    level = 20.0 * np.log10(np.maximum(peak, 1e-9))
    over = level - float(threshold_db)
    slope = 1.0 - 1.0 / max(float(ratio), 1.0)
    knee = max(float(knee_db), 0.0)
    if knee > 0:
        target = np.where(over <= -knee / 2, 0.0,
                          np.where(over >= knee / 2, -slope * over, -slope * (over + knee / 2) ** 2 / (2 * knee)))
    else:
        target = np.where(over > 0, -slope * over, 0.0)
    attack = float(np.exp(-1.0 / max(float(attack_ms) * sr / 1000.0, 1.0)))
    release = float(np.exp(-1.0 / max(float(release_ms) * sr / 1000.0, 1.0)))
    gain = _smoother()(np.ascontiguousarray(target, dtype=np.float64), attack, release)
    y = x * (10.0 ** (gain / 20.0)).astype(np.float32)[:, None]
    if makeup_db is None:
        have, got = _rms(x), _rms(y)
        y = y * (have / got if got > 0 else 1.0)
    else:
        y = y * ac.db(makeup_db)
    k = float(np.clip(mix, 0.0, 1.0))
    y = y * k + x * (1.0 - k)
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    return (y if peak <= 1.0 else y / peak * 0.999).astype(np.float32)


DRIVES = ("soft", "hard", "tube", "fold", "rectify")


def distort(x, sr: float, drive_db: float = 12.0, kind: str = "soft", tone_hz: Optional[float] = None,
            mix: float = 1.0) -> Samples:
    """x driven drive_db (from its own peak) into a curve, 4 times oversampled, its level kept:
    soft (tanh: warm, rounded), hard (clipped: harsh, buzzing), tube (uneven: even harmonics, thick),
    fold (folded back: bright ringing overtones that multiply with the drive), rectify (folded to
    positive: an octave up, a ring; the drive does nothing). tone_hz: a lowpass after it. mix below
    1: the clean sound under it. drive_db and mix may be curves (the level then kept moment by moment)."""
    from scipy.signal import butter, resample_poly, sosfilt
    if kind not in DRIVES:
        raise ValueError(f"distort: kind {kind!r}, one of {', '.join(DRIVES)}")
    x = _f32(x)
    peak = float(np.max(np.abs(x))) if x.size else 0.0
    if len(x) < 16 or peak <= 0:
        return x.copy()
    moving = ac.is_curve(drive_db) or ac.is_curve(mix)
    if ac.is_curve(drive_db):   # per sample of x, read 4 times as often
        drive = 10.0 ** (ac.values(drive_db, len(x), sr) / 20.0)
        u = resample_poly(x / peak, 4, 1, axis=0).astype(np.float64)
        u = u * np.interp(np.arange(len(u)) / 4.0, np.arange(len(x)), drive)[:, None]
    else:
        u = resample_poly(x / peak, 4, 1, axis=0).astype(np.float64) * ac.db(drive_db)
    if kind == "soft":
        u = np.tanh(u)
    elif kind == "hard":
        u = np.clip(u, -1.0, 1.0)
    elif kind == "tube":
        u = np.tanh(u + 0.4) - np.tanh(0.4)
    elif kind == "fold":
        u = np.sin(u * np.pi / 2)
    else:
        u = np.abs(u)
    y = resample_poly(u, 1, 4, axis=0)[:len(x)]
    y = sosfilt(butter(2, 20.0, "high", fs=sr, output="sos"), y, axis=0)            # no offset left
    if tone_hz:
        y = sosfilt(butter(2, min(float(tone_hz), sr * 0.45), "low", fs=sr, output="sos"), y, axis=0)
    if moving:   # the level kept moment by moment (50 ms), not as a whole
        have = envelope(x, sr, 50.0).astype(np.float64)
        got = envelope(y, sr, 50.0).astype(np.float64)
        floor = max(float(have.max()) * 1e-3, 1e-9)
        y = y * (np.maximum(have, floor) / np.maximum(got, floor))[:, None]
        k = np.clip(_samplewise(mix, len(x), sr), 0.0, 1.0)
        return _peak_safe(y * k + x * (1.0 - k))
    got = _rms(y)
    y = y * (_rms(x) / got if got > 0 else 0.0)
    k = float(np.clip(mix, 0.0, 1.0))
    y = y * k + x * (1.0 - k)
    top = float(np.max(np.abs(y))) if y.size else 0.0
    return (y if top <= 1.0 else y / top * 0.999).astype(np.float32)


def crush(x, sr: float, bits: float = 8.0, rate_hz: Optional[float] = None) -> Samples:
    """Fewer levels (bits) and, with rate_hz, each value held as at that sample rate: grit, aliasing.
    Both may be curves."""
    x = _f32(x)
    if ac.is_curve(bits) or ac.is_curve(rate_hz):   # moving: the grit grows, the rate falls
        steps = 2.0 ** (np.maximum(1.0, _samplewise(bits, len(x), sr)) - 1.0)
        y = np.round(x * steps) / steps
        if rate_hz is not None and len(y):
            rate = np.clip(ac.values(rate_hz, len(y), sr, log=True), 1.0, sr)
            held = np.floor(np.cumsum(rate / sr) - rate[0] / sr)
            change = np.concatenate([[True], held[1:] != held[:-1]])
            y = y[np.maximum.accumulate(np.where(change, np.arange(len(y)), 0))]
        return y.astype(np.float32)
    steps = 2.0 ** (max(1.0, float(bits)) - 1.0)
    y = np.round(x * steps) / steps
    if rate_hz and 0 < float(rate_hz) < sr and len(y):
        step = sr / float(rate_hz)
        y = y[(np.floor(np.arange(len(y)) / step) * step).astype(int)]
    return y.astype(np.float32)


# ── Grains and time ──────────────────────────────────────────────────────── #

GRAIN_WINDOWS = ("hann", "perc", "tukey")
GRAIN_ORDERS = ("brightness", "level")
GRAIN_HOP_MS = 10.0   # granulate: the places grains may be read from, measured every so many ms


def _grain_window(kind: str, n: int, sr: float) -> np.ndarray:
    """A grain's envelope, n samples: hann (soft, round), perc (a rise of 2 ms, then a fall to about
    -40 dB: crackle, drops, ticks), tukey (a flat top, a quarter of it fading at each end)."""
    if kind == "hann":
        return np.hanning(n)
    if kind == "tukey":
        from scipy.signal.windows import tukey
        return tukey(n, 0.5)
    w = np.exp(-np.arange(n) / max(n / 4.6, 1.0))
    rise = int(min(max(2, ac.ms(sr, 2.0)), max(n // 4, 1)))
    w[:rise] *= np.linspace(0.0, 1.0, rise)
    return w


def _window_power(kind: str) -> float:
    """The share of a grain's power its window keeps (hann 3/8)."""
    return 0.375 if kind == "hann" else float(np.mean(_grain_window(kind, 4800, 48000.0) ** 2))


def _grain_places(x: np.ndarray, sr: float, floor_db: Optional[float], by: Optional[str]) -> Optional[np.ndarray]:
    """Where grains may be read from (the centres, in samples, of GRAIN_HOP_MS steps of x), in the order
    the reading goes through them: by time, or by brightness (spectral centroid) or level, lowest
    first; only the places within floor_db of the loudest (None: every one). None: the old reading
    (anywhere in x, in time)."""
    if floor_db is None and by is None:
        return None
    hop = max(1, ac.ms(sr, GRAIN_HOP_MS))
    n_fft = _measure_fft(len(x), 2) if len(x) < 2048 else (1024 if sr <= 50000 else 2048)   # measures only
    S, f, _ = ac.stft(ac.mono(x), sr, n_fft, hop)
    mag = np.abs(S[0])
    centres = np.arange(mag.shape[1]) * hop
    inside = centres < len(x)
    mag, centres = mag[:, inside], centres[inside]
    level = np.sqrt((mag ** 2).mean(axis=0))
    keep = np.ones(len(level), dtype=bool)
    if floor_db is not None and len(level) and level.max() > 0:
        keep = level >= level.max() * ac.db(-abs(float(floor_db)))
    idx = np.flatnonzero(keep) if keep.any() else np.arange(len(level))
    if by == "brightness":
        value = (mag * f[:, None]).sum(axis=0) / np.maximum(mag.sum(axis=0), 1e-12)
        idx = idx[np.argsort(value[idx], kind="stable")]
    elif by == "level":
        idx = idx[np.argsort(level[idx], kind="stable")]
    return centres[idx].astype(np.float64) if len(idx) else None


def _grain(x: np.ndarray, sr: float, at: float, total: int, grain: int, j: float, spread: float, rng,
           places: Optional[np.ndarray], window: str, pitches, draw_pitch: bool) -> Optional[np.ndarray]:
    """One grain of `grain` samples for the place `at` of a result `total` long: where it is read
    (jitter j), its pitch (spread, and one of pitches), under its window. None: too short to sound."""
    anywhere = rng.uniform(0, max(1, len(x) - grain))
    cents = rng.uniform(-spread, spread) if draw_pitch else 0.0
    if pitches:
        cents += float(pitches[int(rng.integers(len(pitches)))])
    ratio = 2.0 ** (cents / 1200.0)
    if places is None:   # the old reading: in time, or anywhere
        ordered = at / max(total, 1) * max(1, len(x) - grain)
        source = (1 - j) * ordered + j * anywhere
    else:
        frac = (1 - j) * min(1.0, at / max(total - grain, 1)) + j * anywhere / max(1, len(x) - grain)
        centre = places[int(round(float(np.clip(frac, 0.0, 1.0)) * (len(places) - 1)))]
        reach = grain * ratio
        source = float(np.clip(centre - reach / 2.0, 0.0, max(0.0, len(x) - 1 - reach)))
    positions = source + np.arange(grain) * ratio
    positions = positions[positions < len(x) - 1]
    if len(positions) < 8:
        return None
    lo = positions.astype(int)
    w = (positions - lo)[:, None]
    return (x[lo] * (1 - w) + x[lo + 1] * w) * _grain_window(window, len(positions), sr)[:, None]


def _grain_options(floor_db, by, window, pitches) -> Optional[list]:
    if by is not None and by not in GRAIN_ORDERS:
        raise ValueError(f"granulate: by {by!r}, one of {', '.join(GRAIN_ORDERS)} (or None: in time)")
    if window not in GRAIN_WINDOWS:
        raise ValueError(f"granulate: window {window!r}, one of {', '.join(GRAIN_WINDOWS)}")
    if pitches is None:
        return None
    values = [float(c) for c in (np.atleast_1d(np.asarray(pitches, dtype=np.float64)))]
    return values or None


def granulate(x, sr: float, millis: float, grain_ms: float = 60.0, density: float = 30.0, jitter: float = 1.0,
              pitch_spread: float = 0.0, pan_spread: float = 0.0, rng=None, level: bool = True,
              floor_db: Optional[float] = -40.0, by: Optional[str] = None, window: str = "hann",
              pitches=None) -> Samples:
    """`millis` of grains of x: `density` grains a second, each `grain_ms` long under a window.
    jitter 0 reads x in order over the result, 1 takes each grain from anywhere in it; pitch_spread:
    each grain off by up to so many cents; pan_spread 0..1: grains spread over two channels.
    floor_db: grains only from where x sounds, within so many dB of its loudest moment (None:
    anywhere, silences too). by: the order the reading goes through x, "brightness" (darkest first)
    or "level" (quietest first) instead of time: with jitter 0 and a curve the cloud moves from dark
    grains to bright ones. window: "hann" (soft), "perc" (struck: a sharp rise and a fall, for
    crackle, drops, ticks), "tukey" (a flat top: grains that keep their body). pitches: cents each
    grain is moved by, one of them at random (a chord [0, 700, 1200], a scale), pitch_spread around it.
    Any of grain_ms, density, jitter, pitch_spread, pan_spread may be a curve over the result: the
    cloud thins, the grains lengthen, the reading wanders. Every grain ends inside the result (none is
    cut). level: a dense cloud (many grains over each other) brought down to about x's level."""
    rng = ac.chances(rng)   # none given: the run's (seed and variation)
    x = _f32(x)
    pitches = _grain_options(floor_db, by, window, pitches)
    places = _grain_places(x, sr, floor_db, by) if len(x) >= 16 else None
    if any(ac.is_curve(v) for v in (grain_ms, density, jitter, pitch_spread, pan_spread)):
        return _granulate_moving(x, sr, millis, grain_ms, density, jitter, pitch_spread, pan_spread, rng, level,
                                 places, window, pitches)
    total = max(ac.ms(sr, millis), 0)
    grain = min(max(16, ac.ms(sr, grain_ms)), max(total, 1))   # every grain ends inside the result: none is cut
    jitter = float(np.clip(jitter, 0.0, 1.0))
    chans = 2 if pan_spread > 0 else x.shape[1]
    out = np.zeros((total + grain * 2, chans), dtype=np.float32)
    if len(x) < 16 or total <= 0:
        return out[:total]
    count = max(1, int(round(float(density) * millis / 1000.0)))
    starts = np.sort(rng.uniform(0, max(total - grain, 0) + 1e-9, count))
    gain = _grain_gain(float(density), grain / sr * 1000.0, _window_power(window)) if level else 1.0
    for at in starts:
        g = _grain(x, sr, at, total, grain, jitter, float(pitch_spread), rng, places, window, pitches, bool(pitch_spread))
        if g is None:
            continue
        if pan_spread > 0:
            angle = (0.5 + rng.uniform(-0.5, 0.5) * float(pan_spread)) * np.pi / 2
            g = ac.mono(g) * np.array([[np.cos(angle), np.sin(angle)]]) * np.sqrt(2.0)
        i = int(at)
        out[i:i + len(g)] += (g * gain).astype(np.float32)
    return _peak_safe(out[:total])


def _grain_gain(density, grain_ms, power: float = 0.375):
    """How much a grain is lowered so that a cloud of `density` grains a second, each grain_ms long,
    is about as loud as what it is made of: grains over each other add in power (a Hann window keeps
    3/8 of it: power, the window's share); a sparse cloud (gaps between its grains) is left as it is."""
    over = np.maximum(np.asarray(density, dtype=np.float64), 0.0) * np.asarray(grain_ms, dtype=np.float64) / 1000.0
    return 1.0 / np.sqrt(np.maximum(1.0, float(power) * over))


def _granulate_moving(x: np.ndarray, sr: float, millis: float, grain_ms, density, jitter, pitch_spread, pan_spread,
                      rng, level: bool = True, places: Optional[np.ndarray] = None, window: str = "hann",
                      pitches=None) -> Samples:
    """granulate with curves, read over the result: each grain takes the values where it falls."""
    total = ac.ms(sr, millis)
    if len(x) < 16 or total <= 0:
        return np.zeros((max(total, 0), x.shape[1]), dtype=np.float32)
    expected = np.cumsum(np.maximum(ac.values(density, total, sr, log=True), 0.0)) / sr   # grains so far
    count = int(round(float(expected[-1])))
    pans_all = np.clip(ac.values(pan_spread, total, sr), 0.0, 1.0)
    chans = 2 if pans_all.max() > 0 else x.shape[1]
    if count < 1:
        return np.zeros((total, chans), dtype=np.float32)
    starts = np.minimum(np.searchsorted(expected, np.sort(rng.uniform(0, expected[-1], count))), total - 1)
    grains_ms = ac.values(grain_ms, total, sr, log=True)[starts]
    lengths = np.minimum(np.maximum(16, np.round(grains_ms * sr / 1000.0)), total).astype(int)
    starts = np.minimum(starts, total - lengths)                    # every grain ends inside the result: none is cut
    gains = (_grain_gain(ac.values(density, total, sr, log=True)[starts], lengths / sr * 1000.0, _window_power(window))
             if level else np.ones(len(starts)))
    jitters = np.clip(ac.values(jitter, total, sr)[starts], 0.0, 1.0)
    spreads = np.abs(ac.values(pitch_spread, total, sr)[starts])
    out = np.zeros((total + int(lengths.max()) * 2 + 16, chans), dtype=np.float32)
    for at, grain, j, ps, pn, gain in zip(starts, lengths, jitters, spreads, pans_all[starts], gains):
        g = _grain(x, sr, at, total, int(grain), float(j), float(ps), rng, places, window, pitches, True)
        if g is None:
            continue
        if chans == 2 and pans_all.max() > 0:
            angle = (0.5 + rng.uniform(-0.5, 0.5) * float(pn)) * np.pi / 2
            g = ac.mono(g) * np.array([[np.cos(angle), np.sin(angle)]]) * np.sqrt(2.0)
        out[int(at):int(at) + len(g)] += (g * gain).astype(np.float32)
    return _peak_safe(out[:total])


def loop(x, sr: float, millis: float, crossfade_ms: float = 50.0) -> Samples:
    """x repeated to `millis`, each repeat crossfaded into the next (a short x: crossfades of at most
    half of it); the end, where the last repeat is cut, faded out."""
    x = _f32(x)
    total = max(0, ac.ms(sr, millis))
    end_ms = min(10.0, total * 1000.0 / sr / 4.0) if sr > 0 else 0.0
    if len(x) < 4 or total <= len(x):
        y = _length(x, total).copy()
        return ac.fade(y, sr, 0.0, end_ms) if total < len(x) else y
    fade = int(np.clip(ac.ms(sr, crossfade_ms), 0, len(x) // 2))
    step = len(x) - fade
    piece = x.copy()
    if fade:   # the fades as long as the overlap: in and out add up to 1
        ramp = np.linspace(0.0, 1.0, fade + 2, dtype=np.float32)[1:-1, None]
        piece[:fade] *= ramp
        piece[len(x) - fade:] *= ramp[::-1]
    out = np.zeros((total + len(x), x.shape[1]), dtype=np.float32)
    for at in range(0, total, max(1, step)):
        out[at:at + len(piece)] += piece
    out[:fade] = x[:fade]   # the first repeat begins as the sound does
    return ac.fade(out[:total], sr, 0.0, end_ms)


def stutter(x, sr: float, millis: float, times: int, fade_ms: float = 3.0) -> Samples:
    x = _f32(x)
    piece = ac.fade(x[:max(8, ac.ms(sr, millis))], sr, fade_ms, fade_ms)
    return np.concatenate([piece] * max(1, int(times)), axis=0)


# ── Space ────────────────────────────────────────────────────────────────── #

def fx(x, sr: float, *plugins) -> Samples:
    """x through pedalboard plugins, in order. Not the user's own (VST3, AU): those go through
    audio_plugins (ap.use and the job verbs), which keeps the instance's allow_vst and the plugin files."""
    import pedalboard
    external = tuple(getattr(pedalboard, n) for n in ("ExternalPlugin", "VST3Plugin", "AudioUnitPlugin")
                     if hasattr(pedalboard, n))
    for plugin in plugins:
        if external and isinstance(plugin, external):
            raise TypeError("at.fx takes pedalboard's own plugins; the user's plugins go through ap: "
                            "ap.use(x, sr, \"<plugin>\", preset=) or the job verbs")
    x = _f32(x)
    return _f32(pedalboard.Pedalboard(list(plugins))(x.T, float(sr)).T) if len(x) else x


def dereverb(x, sr: float, amount: float = 1.0, rt_ms: Optional[float] = None, floor_db: float = -30.0) -> Samples:
    """The room taken out of x: at each moment, what is left of what sounded 50 ms before (decaying at
    the room's rate, rt_ms, measured from x when None) is subtracted from the spectrum. amount 1: the
    tail about 10 dB lower, the sound itself about 2 dB; 0.5 halfway, 2 harder. floor_db: how far a
    frequency may be lowered. Long sustained sounds lose a little of their body too."""
    from scipy.ndimage import uniform_filter
    x = _f32(x)
    if len(x) < 16:
        return x.copy()
    n_fft, hop = N_FFT, _hop_for(len(x))   # a short sound: frames closer, never a smaller FFT
    S, _, _ = ac.stft(x, sr, n_fft, hop)
    power = (np.abs(S) ** 2).mean(axis=0).astype(np.float64)
    rt = float(rt_ms) if rt_ms else (ac.reverberation_of(power, sr, hop) or 400.0)
    hop_s = hop / sr
    delay = max(1, int(round(0.05 / hop_s)))
    decay = np.exp(-2.0 * 3.0 * np.log(10.0) / (rt / 1000.0) * delay * hop_s)
    smooth = np.maximum(uniform_filter(power, (9, 5)), 0.0)                   # a noisy tail's power, steadied
    late = np.zeros_like(power)
    late[:, delay:] = decay * smooth[:, :-delay]
    # 2.5 times what is expected: a tail's power swings around its mean, and what is above it would stay
    gain = 1.0 - 2.5 * float(max(amount, 0.0)) * late / np.maximum(smooth, 1e-18)
    gain = uniform_filter(np.clip(gain, 10.0 ** (float(floor_db) / 10.0), 1.0), (3, 3))
    return ac.istft(S * np.sqrt(gain)[None], sr, len(x), n_fft, hop)


def _reverb_all_round(x, sr, size, wet, damping, tail_ms):
    import audio_space as sp
    tail = 500.0 + 5500.0 * float(size) if tail_ms is None else float(tail_ms)
    return sp.room(x, sr, decay_ms=0.8 * tail, size=float(size), damping=float(damping), wet=wet,
                   n=ac.as_frames(x).shape[1], tail_ms=tail)


@ac.all_round(_reverb_all_round)
@ac.by_pairs
def reverb(x, sr: float, size: float = 0.6, wet: float = 0.3, damping: float = 0.5, tail_ms: Optional[float] = None) -> Samples:
    """A room around x (Freeverb: the plain one; room() has a character of its own); the result is
    longer by the tail (tail_ms, by default from the size). wet may be a curve. More than 2 channels: a
    room all round (audio_space.room)."""
    import pedalboard
    x = ac.channels(_f32(x), 2)
    tail = 500.0 + 5500.0 * float(size) if tail_ms is None else float(tail_ms)
    if ac.is_curve(wet):   # the room coming and going: all of it, mixed in moment by moment
        dry = ac.pad(x, sr, tail)
        room_only = fx(dry, sr, pedalboard.Reverb(room_size=float(np.clip(size, 0, 1)), damping=float(damping),
                                                  wet_level=1.0, dry_level=0.0, width=1.0))
        k = np.clip(_samplewise(wet, len(dry), sr, length=len(x)), 0.0, 1.0)
        return _tail_fade(_peak_safe(room_only * k + dry * (1.0 - k)), sr, tail)   # a long room cut: faded, not chopped
    return _tail_fade(fx(ac.pad(x, sr, tail), sr, pedalboard.Reverb(room_size=float(np.clip(size, 0, 1)), damping=float(damping),
                                                                    wet_level=float(wet), dry_level=1.0 - float(wet), width=1.0)),
                      sr, tail)


def width(x, amount: float, sr: float = 48000.0) -> Samples:
    """Stereo width: 0 mono, 1 unchanged, above 1 wider (the side signal scaled). Mono stays mono, and
    a sound the same on both sides stays narrow whatever the amount: widen() makes width from one
    channel. amount may be a curve (pass sr for one in ms)."""
    x = _f32(x)
    if x.shape[1] < 2:
        return x.copy()
    mid, side = (x[:, :1] + x[:, 1:2]) / 2, (x[:, :1] - x[:, 1:2]) / 2
    if ac.is_curve(amount):
        amount = _samplewise(amount, len(x), sr)
    y = x.copy()
    y[:, :1], y[:, 1:2] = mid + side * amount, mid - side * amount
    return y


WIDEN_MS = 15.0   # widen: the decorrelating filter's length
_widen_cache: dict = {}


def _decorrelator(sr: float) -> np.ndarray:
    """A filter that leaves every frequency as loud as it was and scatters its phases over WIDEN_MS
    (random phases under a fast-falling envelope, unit energy): the sound made unlike itself, not
    coloured. Always the same one (a fixed seed): the same width every run."""
    key = int(sr)
    if key not in _widen_cache:
        n = max(16, ac.ms(sr, WIDEN_MS))
        rng = np.random.default_rng(20261203)
        spectrum = np.exp(1j * rng.uniform(-np.pi, np.pi, n // 2 + 1))
        spectrum[0], spectrum[-1] = 1.0, 1.0
        ir = np.fft.irfft(spectrum, n) * np.exp(-np.arange(n) / (n / 3.0))
        _widen_cache[key] = (ir / max(float(np.sqrt((ir ** 2).sum())), 1e-12)).astype(np.float64)
    return _widen_cache[key]


def _widen_all_round(x, sr, amount, low_hz):
    import audio_space as sp
    return sp.widen(x, sr, amount, low_hz)


@ac.all_round(_widen_all_round)
@ac.by_pairs
def widen(x, sr: float, amount: float = 1.0, low_hz: float = 200.0) -> Samples:
    """Width made from the sound itself, for one channel or a sound the same on both sides (what
    width() cannot widen), or more width on stereo: a decorrelated copy of the middle (a filter that
    scatters its phases over WIDEN_MS, every frequency as loud) added as the side, above low_hz (the
    lows stay in the middle). Left = middle + side, right = middle - side, each as loud as before:
    summed to mono it is the sound as it was, only quieter (about 3 dB at amount 1), never coloured.
    amount 0: as it is (two channels); 0.5 wide; 1 as wide as two unrelated channels above low_hz.
    amount may be a curve: the sound opening out. The result is stereo (more channels: each channel
    made unlike the others, audio_space.widen, every channel kept)."""
    from scipy.signal import fftconvolve
    x = _f32(x)
    n = len(x)
    if n < 16:
        return ac.channels(x, 2).copy()
    mid = x.mean(axis=1).astype(np.float64)
    side = (x[:, 0] - x[:, 1]).astype(np.float64) / 2.0 if x.shape[1] >= 2 else np.zeros(n)
    other = fftconvolve(mid, _decorrelator(sr))[:n]
    if low_hz and 0 < float(low_hz) < sr * 0.49:   # a causal high-pass: nothing sounds before the sound does
        from scipy.signal import butter, sosfilt
        other = sosfilt(butter(4, float(low_hz), btype="high", fs=sr, output="sos"), other)
    k = np.clip(ac.values(amount, n, sr), 0.0, None)
    before = float(np.mean(mid ** 2) + np.mean(side ** 2))
    added = float(np.mean(other ** 2))
    keep = np.sqrt(before / (before + k ** 2 * added)) if before > 0 and added > 0 else np.ones(n)   # as loud as it was
    side = side + k * other
    return _peak_safe(np.stack([mid + side, mid - side], axis=1) * keep[:, None])


# ── Attacks kept ──────────────────────────────────────────────────────────── #
# The spectral treatments (formant, cross, match_spectrum, morph, blur, freeze, dissolve) work on
# frames of N_FFT samples (4096, ~85 ms at 48 kHz) every HOP: a hit's first ~80 ms come out smeared,
# softened, with a little of it before it begins. keep_attacks puts the attacks back as they were.

ONSET_RISE_DB = 6.0     # an attack: the level over 1 ms this much above the level of the 30 ms before it
ONSET_FLOOR_DB = -40.0  # ... and within this much of the loudest moment


def onsets_ms(x, sr: float, refractory_ms: float = 25.0) -> np.ndarray:
    """Where x's attacks begin, in ms: the level of a ms ONSET_RISE_DB above the 30 ms before it and
    within ONSET_FLOOR_DB of the loudest; one at most every refractory_ms. A user's extension that
    REPLACES "onsets" (audio_ext) finds them instead, when there is one."""
    x = _f32(x)
    import audio_ext
    got = audio_ext.replaced("onsets", x, sr, refractory_ms=refractory_ms)
    if got is not audio_ext.CORE:
        return np.unique(np.array([s["start_ms"] for s in got], dtype=np.float64))
    step = max(1, ac.ms(sr, 1.0))
    count = len(x) // step
    if count < 2:
        return np.zeros(0)
    power = (x[:count * step].astype(np.float64) ** 2).mean(axis=1).reshape(count, step).mean(axis=1)
    before = np.convolve(power, np.ones(30) / 30.0)[:count]                    # the 30 ms up to this one
    before = np.concatenate([[0.0], before[:-1]])                                # ... not counting it
    loud = power >= float(power.max()) * 10.0 ** (ONSET_FLOOR_DB / 10.0)
    rising = power >= np.maximum(before, 1e-20) * 10.0 ** (ONSET_RISE_DB / 10.0)
    out, last = [], -np.inf
    for i in np.flatnonzero(loud & rising):
        if i - last >= refractory_ms:
            out.append(float(i))
            last = i
    return np.array(out) * step * 1000.0 / sr


def keep_attacks(x, y, sr: float, ms: float = 25.0, pre_ms: float = 20.0) -> Samples:
    """y (x treated, in the same time) with x's attacks put back as they were: from pre_ms before each
    attack of x (where a treatment smears the hit backwards) to ms after it, x itself, then back into
    y over ms / 2. The rest is y. A spectral treatment of a hit keeps its strike:
    at.keep_attacks(x, at.formant(x, sr, -400), sr). y may be longer (a tail) or have more channels."""
    x, y = _f32(x), _f32(y)
    n, c = len(y), max(x.shape[1], y.shape[1])
    x, y = ac.channels(_length(x, n), c), ac.channels(y, c)
    if n < 16:
        return y.copy()
    gate = np.zeros(n)
    rise, length, fall = max(1, ac.ms(sr, 2.0)), ac.ms(sr, pre_ms + ms), max(1, ac.ms(sr, ms / 2.0))
    shape = np.concatenate([0.5 - 0.5 * np.cos(np.linspace(0, np.pi, rise)), np.ones(length),
                            0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fall))])
    for t in onsets_ms(x, sr, ms):
        a = ac.ms(sr, t - pre_ms) - rise
        lo, hi = max(0, a), min(n, a + len(shape))
        if hi > lo:
            gate[lo:hi] = np.maximum(gate[lo:hi], shape[lo - a:hi - a])
    return _peak_safe(y * (1.0 - gate[:, None]) + x * gate[:, None])


def attacks(x, sr: float, fn, ms: float = 25.0) -> Samples:
    """fn(x) (a function of samples giving samples: a treatment) with x's attacks kept as they were
    (keep_attacks): at.attacks(x, sr, lambda y: at.cross(y, glass, sr)). On a Sound:
    s.attacks(lambda y: at.blur(y, s.sr, 200))."""
    x = _f32(x)
    made = fn(x)
    made = made.samples if hasattr(made, "samples") else made
    return keep_attacks(x, _f32(made), sr, ms)


def pan(x, position: float, sr: float = 48000.0, channels: int = 2) -> Samples:
    """Two channels: -1 left, 0 the middle, 1 right (equal power; a stereo sound is balanced).
    position may be a curve: the sound moves (pass sr for one in ms).
    channels more than 2: the sound (its channels summed) across them in order, -1 the first, 1 the
    last, equal power between the two it falls between (the stereo pan's level at each end);
    channels 1: the channels summed, position ignored."""
    channels = int(channels)
    if channels == 1:
        return np.mean(ac.as_frames(_f32(x)), axis=1, keepdims=True).astype(np.float32)
    if channels > 2:
        return _pan_across(np.mean(ac.as_frames(_f32(x)), axis=1, keepdims=True), position, sr, channels)
    x = ac.channels(_f32(x), 2)
    if ac.is_curve(position):
        angle = (np.clip(_samplewise(position, len(x), sr), -1, 1) + 1) * np.pi / 4
        return (x * np.concatenate([np.cos(angle), np.sin(angle)], axis=1) * np.sqrt(2.0)).astype(np.float32)
    angle = (float(np.clip(position, -1, 1)) + 1) * np.pi / 4
    return (x * np.array([[np.cos(angle), np.sin(angle)]], dtype=np.float32) * np.sqrt(2.0)).astype(np.float32)


def _pan_across(mono: np.ndarray, position, sr: float, channels: int) -> Samples:
    """mono (frames, 1) across channels in order: -1 the first, 1 the last (pan's channels > 2)."""
    n = len(mono)
    if ac.is_curve(position):
        where = (np.clip(_samplewise(position, n, sr)[:, 0], -1, 1) + 1) * 0.5 * (channels - 1)
    else:
        where = np.full(n, (float(np.clip(position, -1, 1)) + 1) * 0.5 * (channels - 1))
    low = np.minimum(np.floor(where).astype(int), channels - 2)
    part = (where - low) * np.pi / 2
    gains = np.zeros((n, channels), dtype=np.float32)
    rows = np.arange(n)
    gains[rows, low] = np.cos(part)
    gains[rows, low + 1] = np.sin(part)
    return (mono * gains * np.sqrt(2.0)).astype(np.float32)


# ── Filters, echoes, modulation, steering ────────────────────────────────── #
# Every amount here may be a curve (audio_core: ac.curve, ac.lfo, ac.drift, ac.follow).

FILTERS = ("lowpass", "highpass", "bandpass", "notch", "peak", "lowshelf", "highshelf", "allpass")


def _biquad_loop(x, b, a, block):
    """x (n, channels) through biquads that change every `block` samples (transposed direct form II,
    as lfilter: the state carried across)."""
    n, chans = x.shape
    y = np.empty_like(x)
    for c in range(chans):
        z1, z2 = 0.0, 0.0
        for i in range(n):
            k = i // block
            v = x[i, c]
            out = b[k, 0] * v + z1
            z1 = b[k, 1] * v - a[k, 1] * out + z2
            z2 = b[k, 2] * v - a[k, 2] * out
            y[i, c] = out
    return y


_BIQUAD: list = []


def _biquad_runner():
    """The loop compiled (numba, as compress's), or None: then lfilter a block at a time."""
    if not _BIQUAD:
        try:
            import numba
            _BIQUAD.append(numba.njit(cache=False, nogil=True)(_biquad_loop))
        except Exception:
            _BIQUAD.append(None)
    return _BIQUAD[0]


def _block() -> int:
    """How often a moving filter takes its settings again: every 16 samples, compiled or not (lfilter a
    block at a time is slower, but it sounds the same as the compiled loop)."""
    return 16


def _biquads(kind: str, hz: np.ndarray, q: np.ndarray, gain_db: np.ndarray, sr: float):
    """The coefficients (b, a), each (count, 3) with a0 = 1, of a biquad for each value of hz, q and
    gain_db (Robert Bristow-Johnson's cookbook)."""
    w = 2.0 * np.pi * hz / sr
    cos, sin = np.cos(w), np.sin(w)
    alpha = sin / (2.0 * q)
    A = 10.0 ** (gain_db / 40.0)
    one, zero = np.ones_like(w), np.zeros_like(w)
    poles = [1 + alpha, -2 * cos, 1 - alpha]
    if kind == "lowpass":
        b, a = [(1 - cos) / 2, 1 - cos, (1 - cos) / 2], poles
    elif kind == "highpass":
        b, a = [(1 + cos) / 2, -(1 + cos), (1 + cos) / 2], poles
    elif kind == "bandpass":
        b, a = [alpha, zero, -alpha], poles
    elif kind == "notch":
        b, a = [one, -2 * cos, one], poles
    elif kind == "allpass":
        b, a = [1 - alpha, -2 * cos, 1 + alpha], poles
    elif kind == "peak":
        b, a = [1 + alpha * A, -2 * cos, 1 - alpha * A], [1 + alpha / A, -2 * cos, 1 - alpha / A]
    else:
        root = 2 * np.sqrt(A) * alpha
        if kind == "lowshelf":
            b = [A * ((A + 1) - (A - 1) * cos + root), 2 * A * ((A - 1) - (A + 1) * cos), A * ((A + 1) - (A - 1) * cos - root)]
            a = [(A + 1) + (A - 1) * cos + root, -2 * ((A - 1) + (A + 1) * cos), (A + 1) + (A - 1) * cos - root]
        else:
            b = [A * ((A + 1) + (A - 1) * cos + root), -2 * A * ((A - 1) + (A + 1) * cos), A * ((A + 1) + (A - 1) * cos - root)]
            a = [(A + 1) - (A - 1) * cos + root, 2 * ((A - 1) - (A + 1) * cos), (A + 1) - (A - 1) * cos - root]
    b, a = np.stack(b, axis=1), np.stack(a, axis=1)
    return b / a[:, :1], a / a[:, :1]


def _through(x: np.ndarray, b: np.ndarray, a: np.ndarray, block: int) -> np.ndarray:
    """x (float64) through biquads that change every `block` samples (b, a: one row a block, the
    state carried across); one pass when they do not change."""
    from scipy.signal import lfilter
    if np.all(b == b[0]) and np.all(a == a[0]):
        return lfilter(b[0], a[0], x, axis=0)
    compiled = _biquad_runner()
    if compiled is not None:
        return compiled(np.ascontiguousarray(x, dtype=np.float64), np.ascontiguousarray(b), np.ascontiguousarray(a), int(block))
    y = np.empty_like(x)
    state = np.zeros((2, x.shape[1]))
    for k in range(len(b)):
        s = k * block
        if s >= len(x):
            break
        y[s:s + block], state = lfilter(b[k], a[k], x[s:s + block], axis=0, zi=state)
    return y


def filter(x, sr: float, kind: str = "lowpass", hz: float = 1000.0, q: float = 0.707, gain_db: float = 0.0,
           order: int = 2) -> Samples:
    """x through a resonant filter: lowpass, highpass, bandpass, notch, peak, lowshelf, highshelf or
    allpass. hz: its frequency; q: 0.7 plain, 2 to 5 a resonant peak, 20 and more a ringing tone;
    gain_db: how much a peak or a shelf raises (negative: lowers). Each may be a curve: a sweep, a wah,
    a resonance that opens. order 4, 6, 8: steeper (lowpass, highpass: so many in a row, the resonance
    on the last). The level is not kept: a resonance can be loud (the peak stays under 0 dBFS)."""
    if kind not in FILTERS:
        raise ValueError(f"filter: kind {kind!r}, one of {', '.join(FILTERS)}")
    x = _f32(x)
    if len(x) < 2:
        return x.copy()
    block = _block()
    blocks = int(np.ceil(len(x) / block))
    rate = sr / block
    f = np.clip(ac.values(hz, blocks, rate, log=True), 10.0, sr * 0.49)
    qs = np.clip(ac.values(q, blocks, rate, log=True), 0.1, 60.0)
    g = np.clip(ac.values(gain_db, blocks, rate), -48.0, 48.0)
    y = x.astype(np.float64)
    stages = max(1, int(order) // 2) if kind in ("lowpass", "highpass") else 1
    for stage in range(stages):
        b, a = _biquads(kind, f, qs if stage == stages - 1 else np.full_like(qs, 0.7071), g, sr)
        y = _through(y, b, a, block)
    return _peak_safe(y)


def _soft(v: np.ndarray, knee: float) -> np.ndarray:
    """Untouched below knee, then bent towards twice the knee: a loop that builds stays bounded."""
    a = np.abs(v)
    return np.where(a <= knee, v, np.sign(v) * (knee + knee * np.tanh((a - knee) / knee)))


def delay(x, sr: float, ms: float = 350.0, feedback: float = 0.4, mix: float = 0.35, tone_hz: Optional[float] = None,
          spread: float = 0.0, tail_ms: Optional[float] = None) -> Samples:
    """Echoes: x again after `ms`, and again: feedback is how much of each echo the next one keeps (1
    and more: it builds and holds, bent before it clips); mix of the echoes over the dry sound (dry:
    1 - mix). tone_hz: a lowpass in the loop, each echo darker than the one before; spread 0..1: the
    echoes cross from side to side (ping-pong; the result is stereo). A moving ms (a curve, ac.lfo)
    bends the pitch of what is in the line: 5 to 15 ms with no feedback is a chorus, 1 to 5 ms with
    feedback a flanger, a slow drift a tape. Every amount may be a curve. The result is longer by the
    tail (tail_ms; by default until the echoes are 60 dB down, at most 12 s)."""
    from scipy.signal import butter, lfilter
    x = _f32(x)
    n = len(x)
    if n == 0:
        return x.copy()
    crossing = ac.is_curve(spread) or float(spread) > 0
    if crossing:
        x = ac.channels(x, 2)
    chans = x.shape[1]
    if tail_ms is None:
        longest = float(np.max(np.clip(ac.values(ms, n, sr, log=True), 0.5, 30000.0)))
        most = float(np.max(np.abs(ac.values(feedback, n, sr))))
        tail = (longest if most < 1e-3 else 12000.0 if most >= 0.999
                else min(12000.0, longest * (np.log(1e-3) / np.log(most) + 1.0)))
    else:
        tail = max(0.0, float(tail_ms))
    total = n + ac.ms(sr, tail)
    d = np.clip(ac.values(ms, total, sr, log=True, length=n), 0.5, 30000.0) * sr / 1000.0   # in samples
    fb = ac.values(feedback, total, sr, length=n)[:, None]
    k = np.clip(ac.values(mix, total, sr, length=n), 0.0, 1.0)[:, None]
    dry = np.zeros((total, chans))
    dry[:n] = x
    into, sp = dry, None   # what enters the line: with spread, one side first, so that the echoes cross
    if crossing:
        sp = np.clip(ac.values(spread, total, sr, length=n), 0.0, 1.0)[:, None]
        mid = dry.mean(axis=1, keepdims=True)
        into = np.concatenate([(1 - sp) * dry[:, :1] + sp * mid, (1 - sp) * dry[:, 1:2]], axis=1)
    line = np.zeros((total, chans))
    heard = np.zeros((total, chans))     # the line through the tone filter: what an echo reads
    echoes = np.zeros((total, chans))
    tone = butter(1, min(float(tone_hz), sr * 0.45), "low", fs=sr) if tone_hz else None
    state = np.zeros((1, chans))
    knee = max(float(np.max(np.abs(x))), 1e-3)
    s = 0
    while s < total:   # in blocks no longer than the shortest delay in them: an echo reads only what is done
        size = int(max(1, min(2048, np.floor(d[s:s + 2048].min()))))
        e = min(total, s + size)
        where = np.arange(s, e) - d[s:e]
        lo = np.floor(where).astype(np.int64)
        fr = (where - lo)[:, None]
        inside = (lo >= 0)[:, None]
        lo = np.clip(lo, 0, total - 2)
        read = np.where(inside, heard[lo] * (1 - fr) + heard[lo + 1] * fr, 0.0)
        echoes[s:e] = read
        back = read
        if sp is not None:
            c = sp[s:e]
            back = np.concatenate([(1 - c) * read[:, :1] + c * read[:, 1:2], (1 - c) * read[:, 1:2] + c * read[:, :1]],
                                  axis=1)
        line[s:e] = into[s:e] + fb[s:e] * _soft(back, knee)
        if tone is not None:
            heard[s:e], state = lfilter(tone[0], tone[1], line[s:e], axis=0, zi=state)
        else:
            heard[s:e] = line[s:e]
        s = e
    return _tail_fade(_peak_safe(dry * (1 - k) + echoes * k), sr, tail)   # echoes that hold, or a short tail: faded


def tremolo(x, sr: float, hz: float = 5.0, depth: float = 0.5, shape: str = "sine") -> Samples:
    """The level going round hz times a second, down by depth (0..1; 1: to silence) at the bottom of
    each cycle; shape as ac.lfo's (sine, triangle, square, saw, random). hz and depth may be curves."""
    x = _f32(x)
    if not len(x):
        return x.copy()
    wave = ac.lfo(hz, 0.0, 1.0, shape).values(len(x), sr, length=len(x))
    k = np.clip(ac.values(depth, len(x), sr), 0.0, 1.0)
    return (x * (1.0 - k * wave)[:, None]).astype(np.float32)


def _sound_or_none(value, sr: float) -> Optional[np.ndarray]:
    """Samples when the value is a sound (an array of samples, or a Sound at this rate), else None."""
    if hasattr(value, "samples"):
        return value.at_rate(sr) if hasattr(value, "at_rate") else ac.as_frames(value.samples)
    if isinstance(value, np.ndarray) and value.ndim == 2:
        return ac.as_frames(value)
    return None


def ring(x, sr: float, carrier=200.0, mix: float = 1.0) -> Samples:
    """x multiplied by a carrier: a sine of `carrier` Hz (a number, or a curve: it glides), or another
    sound (samples or a Sound, repeated over x). Every partial of x splits into its sum and its
    difference with the carrier: metallic, inharmonic, a bell, a robot. mix below 1: x under it (a
    curve too). The level is x's."""
    x = _f32(x)
    n = len(x)
    if not n:
        return x.copy()
    other = _sound_or_none(carrier, sr)
    if other is not None:
        c = ac.mono(other)[:, 0].astype(np.float64)
        if not len(c):
            return x.copy()
        c = np.resize(c, n)
        top = float(np.max(np.abs(c)))
        c = c / top if top > 0 else c
    else:
        f = ac.values(carrier, n, sr, log=True)
        c = np.sin(2.0 * np.pi * np.concatenate([[0.0], np.cumsum(f[:-1])]) / sr)
    wet = x * c[:, None]
    got = _rms(wet)
    wet = wet * (_rms(x) / got if got > 0 else 0.0)
    k = np.clip(_samplewise(mix, n, sr), 0.0, 1.0)
    return _peak_safe(wet * k + x * (1.0 - k))


def pieces(x, sr: float, min_ms: float = 40.0, max_ms: float = 1500.0, limit: int = 64, refractory_ms: float = 25.0) -> list:
    """x cut into its own events: one piece from each attack (onsets_ms, a few ms before it) to the
    next or max_ms, its silent end trimmed, faded so it never clicks; pieces shorter than min_ms
    left out; at most limit, taken evenly over x. A long recording becomes a pool for a voice:
    audio_compose.voice(s.pieces(), pick="hybrid"). A sound without attacks is one piece."""
    x = _f32(x)
    n = len(x)
    if n < 2:
        return [x.copy()]
    on = onsets_ms(x, sr, refractory_ms)
    if not len(on):
        return [x.copy()]
    starts = [max(0, ac.ms(sr, float(t) - 3.0)) for t in on]
    cuts = []
    for k, a in enumerate(starts):
        b = starts[k + 1] if k + 1 < len(starts) else n
        b = min(b, a + ac.ms(sr, max_ms))
        y = x[a:b]
        if not len(y):
            continue
        level = np.abs(y).max(axis=1)
        top = float(level.max())
        if top <= 0:
            continue
        loud = np.nonzero(level > top * ac.db(-60.0))[0]
        y = y[:loud[-1] + 1]
        if len(y) * 1000.0 / sr < min_ms:
            continue
        out_ms = min(30.0, len(y) * 100.0 / sr)
        f = min(len(y), ac.ms(sr, out_ms))
        y = y.copy()
        if f:
            y[len(y) - f:] *= ac.fade_in_curve(f)[::-1][:, None]
        g = min(len(y) // 2, ac.ms(sr, 1.5))
        if g:
            y[:g] *= ac.fade_in_curve(g)[:, None]
        cuts.append(y)
    if not cuts:
        return [x.copy()]
    if len(cuts) > int(limit):
        cuts = [cuts[int(i)] for i in np.linspace(0, len(cuts) - 1, int(limit))]
    return cuts


def frequency_shift(x, sr: float, hz=50.0, mix=1.0, stereo_hz: float = 0.0) -> Samples:
    """Every partial moved by the same hz (single sideband, the Bode shifter), not multiplied as a
    pitch is: a harmonic sound becomes inharmonic, a voice or a string turns to metal, bells, a
    detuned radio; a few Hz make a slow beating phase, 50 to 300 Hz metal, more a strange new
    spectrum. Negative hz moves down (what passes 0 Hz folds back). hz and mix may be curves (a
    sweep: the partials spread and gather). stereo_hz: the right channel moved by hz + stereo_hz (a
    slow beating width; makes it stereo). Unlike ring (two sidebands, a mirror) only one image. The
    level is x's."""
    from scipy.signal import hilbert
    from scipy.fft import next_fast_len
    x = _f32(x)
    n = len(x)
    if n < 4:
        return x.copy()
    if stereo_hz and x.shape[1] == 1:
        x = ac.channels(x, 2)
    analytic = hilbert(x.astype(np.float64), N=next_fast_len(n + 2048), axis=0)[:n]   # padded: no wrap at the ends
    f = ac.values(hz, n, sr)
    y = np.empty((n, x.shape[1]), dtype=np.float64)
    for c in range(x.shape[1]):
        fc = f + (float(stereo_hz) if c == 1 else 0.0)
        phase = 2.0 * np.pi * np.concatenate([[0.0], np.cumsum(fc[:-1])]) / sr
        y[:, c] = np.real(analytic[:, c] * np.exp(1j * phase))
    if np.min(f) < 0 or (stereo_hz and np.min(f) + float(stereo_hz) < 0):   # what folded near 0 Hz: no rumble, no offset
        y = filter(y, sr, "highpass", 20.0, q=0.707).astype(np.float64)
    got = _rms(y)
    y = y * (_rms(x) / got if got > 0 else 0.0)
    k = np.clip(_samplewise(mix, n, sr), 0.0, 1.0)
    return _peak_safe(y * k + ac.channels(x, y.shape[1]) * (1.0 - k))


def duck(x, sr: float, by, depth_db: float = 12.0, attack_ms: float = 10.0, release_ms: float = 250.0) -> Samples:
    """x lowered by depth_db wherever `by` (another sound: samples or a Sound, read from x's start) is
    loud, coming back in release_ms: a voice making room in a drone, a kick pumping a pad. depth_db
    may be a curve. Any other amount can follow a sound too: ac.follow(by, sr)."""
    x = _f32(x)
    if not len(x):
        return x.copy()
    level = ac.follow(by, sr, attack_ms, release_ms).values(len(x), sr, length=len(x))
    down = ac.values(depth_db, len(x), sr) * level
    return (x * (10.0 ** (-down / 20.0))[:, None]).astype(np.float32)


def transients(x, sr: float, attack_db: float = 6.0, sustain_db: float = 0.0, ms: float = 20.0) -> Samples:
    """More or less attack, more or less body, whatever the level: the first `ms` of each onset raised
    by attack_db (negative: softened, a hit turned into a swell), the rest by sustain_db (negative:
    drier and shorter; positive: the ring brought up). Both may be curves."""
    x = _f32(x)
    if len(x) < 2:
        return x.copy()
    fast, slow = ac.follower(x, sr, 0.5, ms), ac.follower(x, sr, ms, ms)
    floor = max(float(fast.max()) * 1e-4, 1e-9)
    rise = 20.0 * np.log10(np.maximum(fast, floor) / np.maximum(slow, floor))   # dB above what came just before
    onset = np.interp(np.arange(len(x)) / sr * ac.ENVELOPE_RATE, np.arange(len(rise)), np.clip(rise / 6.0, 0.0, 1.0))
    gain_db = ac.values(attack_db, len(x), sr) * onset + ac.values(sustain_db, len(x), sr) * (1.0 - onset)
    return _peak_safe(x * (10.0 ** (gain_db / 20.0))[:, None])


def spectral_gate(x, sr: float, threshold_db: float = 6.0, keep: str = "peaks", reduction_db: float = -60.0,
                  smooth_ms: float = 30.0) -> Samples:
    """Each moment's spectrum split into its partials (what stands threshold_db above its surroundings)
    and what lies between them (noise, breath, the room): keep "peaks" keeps the partials (a tone
    stripped of its air), "noise" what lies between (the breath without the note). What goes is
    lowered reduction_db. threshold_db may be a curve."""
    from scipy.ndimage import uniform_filter
    if keep not in ("peaks", "noise"):
        raise ValueError(f"spectral_gate: keep {keep!r}, \"peaks\" or \"noise\"")
    x = _f32(x)
    if len(x) < 16:
        return x.copy()
    n_fft, hop = N_FFT, _hop_for(len(x))   # a short sound: frames closer, never a smaller FFT
    S, _, _ = ac.stft(x, sr, n_fft, hop)
    frames = max(1, int(round(float(smooth_ms) / 1000.0 * sr / hop)))
    power = uniform_filter((np.abs(S) ** 2).mean(axis=0), size=(1, frames), mode="nearest")   # noise steadied, partials kept
    level = 10.0 * np.log10(np.maximum(power, 1e-24))                                          # (bins, frames)
    around = _median_over_bins(level, (31 * n_fft // 2048) | 1)   # ~730 Hz, as at 2048
    threshold = _framewise(threshold_db, S.shape[2], sr, hop=hop)
    partial = (level - around) > (threshold[0] if isinstance(threshold, np.ndarray) else threshold)
    gain = np.where(partial if keep == "peaks" else ~partial, 1.0, 10.0 ** (float(reduction_db) / 20.0))
    gain = uniform_filter(gain, size=(3, frames), mode="nearest")
    return ac.istft(S * gain[None], sr, len(x), n_fft, hop)


def _median_bins_loop(level, size, out):
    """Each frame's running median over `size` bins (odd), the ends repeated (scipy's median_filter with
    mode "nearest" along the bins): a sorted window, one value out and one in at each bin (numba)."""
    bins, frames = level.shape
    h = size // 2
    for f in _prange_treat(frames):
        win = np.empty(size, np.float64)
        for j in range(size):
            win[j] = level[min(max(j - h, 0), bins - 1), f]
        win.sort()
        out[0, f] = win[h]
        for i in range(1, bins):
            gone = level[min(max(i - 1 - h, 0), bins - 1), f]
            came = level[min(max(i + h, 0), bins - 1), f]
            if gone != came:
                lo, hi = 0, size - 1   # the value that leaves
                while lo < hi:
                    mid = (lo + hi) // 2
                    if win[mid] < gone:
                        lo = mid + 1
                    else:
                        hi = mid
                k = lo
                if came > gone:   # the new value in its place, the others shifted
                    while k + 1 < size and win[k + 1] < came:
                        win[k] = win[k + 1]
                        k += 1
                else:
                    while k > 0 and win[k - 1] > came:
                        win[k] = win[k - 1]
                        k -= 1
                win[k] = came
            out[i, f] = win[h]


_prange_treat = range   # numba.prange when compiled
_MEDIAN: Dict[str, Any] = {}


def _median_over_bins(level: np.ndarray, size: int) -> np.ndarray:
    """median_filter(level, size=(size, 1), mode="nearest"), exact, compiled and over frames at once
    (2026-12-08: scipy's took 0.44 s for a 6 s sound, 4.4 s of a run's 47 s); scipy's without numba."""
    if "fn" not in _MEDIAN:
        try:
            import numba
            global _prange_treat
            _prange_treat = numba.prange
            _MEDIAN["fn"] = numba.njit(cache=True, nogil=True, parallel=True)(_median_bins_loop)
        except Exception:  # noqa: BLE001 — no numba
            _MEDIAN["fn"] = None
    level = np.ascontiguousarray(level, dtype=np.float64)
    if _MEDIAN["fn"] is None or level.ndim != 2 or size < 1 or size % 2 == 0:
        from scipy.ndimage import median_filter
        return median_filter(level, size=(size, 1), mode="nearest")
    out = np.empty_like(level)
    _MEDIAN["fn"](level, int(size), out)
    return out


def resonate(x, sr: float, hz=None, decay_ms: float = 1500.0, mix: float = 1.0, midicents=None, levels=None,
             count: int = 16, tail_ms: Optional[float] = None) -> Samples:
    """x ringing through a bank of resonators, each a partial that rings decay_ms (60 dB down) after
    whatever strikes it: modal synthesis, a struck object made of any sound. Tuned by hz (frequencies,
    or a sound: samples or a Sound, its `count` strongest partials, ac.partials) or by midicents (a
    chord: [6000, 6400, 6700]). levels: one for each (by default the sound's own, else equal). mix:
    how much rings against x (1: only the ringing). decay_ms and mix may be curves. The level is x's;
    the result is longer by tail_ms (by default the longest decay)."""
    from scipy.signal import lfilter
    x = _f32(x)
    n = len(x)
    other = _sound_or_none(hz, sr)
    own = None
    if midicents is not None:
        freqs = 440.0 * 2.0 ** ((np.atleast_1d(np.asarray(midicents, dtype=np.float64)) - 6900.0) / 1200.0)
    elif other is not None:
        found = ac.partials(other, sr, count)
        freqs, own = np.asarray(found["hz"], dtype=np.float64), np.asarray(found["levels"], dtype=np.float64)
    elif hz is not None:
        freqs = np.atleast_1d(np.asarray(hz, dtype=np.float64))
    else:
        raise ValueError("resonate: give hz (frequencies, or a sound to take its partials from) or midicents")
    given = levels if levels is not None else own
    level = np.ones(len(freqs)) if given is None else np.atleast_1d(np.asarray(given, dtype=np.float64))
    if len(level) != len(freqs):
        raise ValueError(f"resonate: {len(level)} levels for {len(freqs)} frequencies")
    inside = (freqs > 0) & (freqs < sr * 0.45)
    freqs, level = freqs[inside], level[inside]
    if not n or not len(freqs):
        return x.copy()
    longest = float(np.max(ac.values(decay_ms, n, sr, log=True)))
    total = n + ac.ms(sr, longest if tail_ms is None else max(0.0, float(tail_ms)))
    into = np.zeros((total, x.shape[1]))
    into[:n] = x
    block = _block() * 4
    if ac.is_curve(decay_ms):
        t60 = ac.values(decay_ms, int(np.ceil(total / block)), sr / block, log=True, length=int(np.ceil(n / block)))
    else:
        t60 = np.array([float(decay_ms)])
    r = 10.0 ** (-3.0 / (np.clip(t60, 5.0, 60000.0) / 1000.0 * sr))     # each sample 60 dB / decay down
    wet = np.zeros_like(into)
    for f, gain in zip(freqs, level):
        w = 2.0 * np.pi * f / sr
        b = np.stack([1.0 - r, np.zeros_like(r), -(1.0 - r)], axis=1)   # unit gain at the partial
        a = np.stack([np.ones_like(r), -2.0 * r * np.cos(w), r * r], axis=1)
        wet += gain * (lfilter(b[0], a[0], into, axis=0) if len(r) == 1 else _through(into, b, a, block))
    got = _rms(wet[:n])
    wet *= _rms(x) / got if got > 0 else 0.0
    k = np.clip(_samplewise(mix, total, sr, length=n), 0.0, 1.0)
    return _tail_fade(_peak_safe(wet * k + into * (1.0 - k)), sr, (total - n) * 1000.0 / sr)   # a ring cut short: faded


def _room_impulse(sr: float, decay_ms: float, size: float, damping: float, predelay_ms: float, early: float,
                  rng: np.random.Generator) -> np.ndarray:
    """A stereo impulse response: predelay, early reflections spread over a window that grows with
    size, then a dense tail falling 60 dB in decay_ms, in three bands, its highs dying sooner with
    damping. Its fine detail (where the reflections fall, the tail's grain) is drawn from rng."""
    from scipy.signal import butter, sosfilt
    size, damping, early = (float(np.clip(v, 0.0, 1.0)) for v in (size, damping, early))
    decay = max(float(decay_ms), 50.0) / 1000.0
    pre = ac.ms(sr, max(0.0, float(predelay_ms)))
    window = max(1, ac.ms(sr, 5.0 + 75.0 * size))
    length = pre + window + int(decay * sr)
    reflections = np.zeros((length, 2))
    taps = int(6 + 18 * size)
    for c in range(2):   # each side its own walls
        at = pre + np.sort(rng.uniform(0, window, taps)).astype(np.int64)
        gains = rng.uniform(0.4, 1.0, taps) * np.where(rng.uniform(size=taps) < 0.5, -1.0, 1.0)
        np.add.at(reflections[:, c], at, gains * (1.0 - 0.6 * np.arange(taps) / taps))
    reflections = sosfilt(butter(1, 500.0 + 16000.0 * (1.0 - 0.8 * damping), "low", fs=sr, output="sos"), reflections, axis=0)
    t = np.arange(length) / sr
    starts = (pre + window / 3.0) / sr
    noise = rng.standard_normal((length, 2))
    low = sosfilt(butter(2, 400.0, "low", fs=sr, output="sos"), noise, axis=0)
    high = sosfilt(butter(2, 4000.0, "high", fs=sr, output="sos"), noise, axis=0)
    tail = np.zeros_like(noise)
    for part, longer in ((low, 1.15), (noise - low - high, 1.0), (high, max(0.15, 1.0 - 0.75 * damping))):
        tail += part * (10.0 ** (-3.0 * np.maximum(t - starts, 0.0) / (decay * longer)))[:, None]
    tail *= (np.clip((np.arange(length) - pre) / window, 0.0, 1.0) ** 2)[:, None]   # thickening after the first walls
    share = 0.6 * early                                                               # of the energy, the reflections'
    reflections /= np.sqrt((reflections ** 2).sum()) or 1.0
    tail /= np.sqrt((tail ** 2).sum()) or 1.0
    return np.sqrt(share) * reflections + np.sqrt(1.0 - share) * tail


ROOM_DECAY_MS = 1800.0   # room: the generated room's decay when none is given
IR_WIDTH = 0.7           # room(ir=...): a one-channel recording's room made this wide (widen)


def _recorded_impulse(ir, sr: float, decay_ms: Optional[float], predelay_ms: float) -> Tuple[np.ndarray, bool]:
    """A recorded impulse response made ready as a room: from its loudest moment (its direct sound,
    time 0), predelay_ms of silence before it, its tail made to fall 60 dB in decay_ms when it rings
    longer (never longer than it is), two channels, as much energy in all as the generated rooms
    (_room_impulse: 1). Also whether it had one channel (its room is then widened)."""
    r = _f32(ir)
    if not len(r) or not np.any(np.abs(r) > 1e-12):
        raise ValueError("room: the ir is silent")
    mono = r.shape[1] == 1
    r = r[:, :2].astype(np.float64)
    top = int(np.argmax(np.abs(r).max(axis=1)))
    r = r[max(0, top - ac.ms(sr, 0.5)):]
    if decay_ms is not None and float(decay_ms) > 0:
        decay = max(float(decay_ms), 20.0)
        own = ac.reverberation_ms(r, sr) if len(r) >= 2 * ac.MEASURE_FFT else None
        if own is None or own > decay:
            extra = 60.0 / (decay / 1000.0) - (60.0 / (own / 1000.0) if own else 0.0)   # dB a second more
            t = np.arange(len(r)) / sr
            r = r * (10.0 ** (-extra * t / 20.0))[:, None]
            r = r[:ac.ms(sr, decay * 1.25)]
            r = ac.fade(r.astype(np.float32), sr, 0.0, min(decay * 0.1, 200.0)).astype(np.float64)
    pre = ac.ms(sr, max(0.0, float(predelay_ms)))
    r = np.pad(ac.channels(r, 2), ((pre, 0), (0, 0)))
    energy = float((r ** 2).sum())
    return (r / np.sqrt(energy) if energy > 0 else r), mono


def _room_all_round(x, sr, decay_ms, size, damping, predelay_ms, early, wet, tail_ms, rng, ir):
    if ir is not None:   # a recorded space: a pair at a time
        return None
    import audio_space as sp
    return sp.room(x, sr, decay_ms=ROOM_DECAY_MS if decay_ms is None else decay_ms, size=size, damping=damping,
                   early=early, predelay_ms=predelay_ms, wet=wet, n=ac.as_frames(x).shape[1], tail_ms=tail_ms, rng=rng)


@ac.all_round(_room_all_round)
@ac.by_pairs
def room(x, sr: float, decay_ms: Optional[float] = None, size: float = 0.5, damping: float = 0.5,
         predelay_ms: float = 12.0, early: float = 0.5, wet: float = 0.3, tail_ms: Optional[float] = None, rng=None,
         ir=None) -> Samples:
    """A room around x, by convolution with an impulse made for it: predelay_ms of silence, early
    reflections (size 0: a small room, 1: a hall), then a tail falling 60 dB in decay_ms (default
    ROOM_DECAY_MS), its highs dying sooner with damping (0: bright stone, 1: soft and dark); early
    0..1: how much of the reflections against the tail. Its fine detail is drawn from the run's
    chances (rng), so each option has a room of its own.
    ir: a recording of a real space instead (an impulse response, a hit in a stairwell: samples, or
    a Sound on a Sound): from its loudest moment, after predelay_ms, its tail shortened to decay_ms
    when one is given and it rings longer (size, damping and early are the recording's own); one
    channel is made stereo (widen). The database holds many: find them, measure them with
    ac.reverberation_ms.
    wet 0..1 (a curve: the room comes and goes), dry 1 - wet, the room as loud as the dry sound. The
    result is longer by the tail (tail_ms; by default the whole decay). More than 2 channels: a room all
    round, its reflections from where the sound is (audio_space.room); a recorded one a pair at a time."""
    from scipy.signal import fftconvolve
    x = ac.channels(_f32(x), 2)
    n = len(x)
    if not n:
        return x.copy()
    if ir is None:
        imp, mono = _room_impulse(sr, ROOM_DECAY_MS if decay_ms is None else decay_ms, size, damping, predelay_ms, early,
                                  ac.chances(rng)), False
    else:
        imp, mono = _recorded_impulse(ir, sr, decay_ms, predelay_ms)
    total = n + (len(imp) if tail_ms is None else ac.ms(sr, max(0.0, float(tail_ms))))
    rung = _length(np.stack([fftconvolve(x[:, c].astype(np.float64), imp[:, c]) for c in range(2)], axis=1), total)
    if mono:   # one channel recorded: its room opened out, as loud as before
        before = float((rung ** 2).sum())
        rung = widen(rung, sr, IR_WIDTH).astype(np.float64)
        after = float((rung ** 2).sum())
        rung = rung * (np.sqrt(before / after) if after > 0 else 1.0)
    if tail_ms is not None and total < n + len(imp):   # cut short: faded, not chopped
        rung = ac.fade(rung, sr, 0.0, min(50.0, float(tail_ms)))
    k = np.clip(_samplewise(wet, total, sr, length=n), 0.0, 1.0)
    return _peak_safe(_length(x.astype(np.float64), total) * (1.0 - k) + rung * k)


def _distance_all_round(x, sr, amount, decay_ms, rng):
    import audio_space as sp
    x = _f32(x)
    n = len(x)
    if not n:
        return x.copy()
    far = sp.room(x, sr, decay_ms=decay_ms, size=0.6, damping=0.4, predelay_ms=8.0, early=0.6, wet=1.0,
                  n=x.shape[1], rng=rng).astype(np.float64)
    total = len(far)
    a = np.clip(ac.values(amount, total, sr, length=n), 0.0, 1.0)
    a = a[:, 0] if a.ndim > 1 else a
    share = (0.03 + 0.62 * a)[:, None]
    y = _length(x.astype(np.float64), total) * (1.0 - share) + far * share
    y = filter(y, sr, "lowpass", 18000.0 * (2200.0 / 18000.0) ** a, q=0.5)
    return _peak_safe(y * (10.0 ** (-14.0 * a / 20.0))[:, None])


@ac.all_round(_distance_all_round)
@ac.by_pairs
def distance(x, sr: float, amount: float = 0.5, decay_ms: float = 1400.0, rng=None) -> Samples:
    """How far away: 0 close and dry, 1 far behind the air: lower, its highs lost, its image narrower,
    more of it a room (room(), decay_ms) and less of it direct. amount may be a curve: the sound
    comes near or goes away. The result is stereo (more channels: kept, the room all round,
    audio_space.room), longer by the room's tail."""
    x = ac.channels(_f32(x), 2)
    n = len(x)
    if not n:
        return x.copy()
    far = room(x, sr, decay_ms, size=0.6, damping=0.4, predelay_ms=8.0, early=0.6, wet=1.0, rng=rng).astype(np.float64)
    total = len(far)
    a = np.clip(ac.values(amount, total, sr, length=n), 0.0, 1.0)
    share = (0.03 + 0.62 * a)[:, None]
    y = _length(x.astype(np.float64), total) * (1.0 - share) + far * share
    mid, side = (y[:, :1] + y[:, 1:]) / 2.0, (y[:, :1] - y[:, 1:]) / 2.0 * (1.0 - 0.8 * a)[:, None]
    y = filter(np.concatenate([mid + side, mid - side], axis=1), sr, "lowpass", 18000.0 * (2200.0 / 18000.0) ** a, q=0.5)
    return _peak_safe(y * (10.0 ** (-14.0 * a / 20.0))[:, None])


__all__ = ["stretch", "fit", "pitch", "tune", "formant", "varispeed", "glide", "reverse",
           "split", "harmonic", "percussive", "layers", "decompose", "rebuild", "band", "attack", "body",
           "cross", "imprint", "recompose", "morph", "convolve", "match_spectrum", "freeze", "blur",
           "envelope", "shape", "match_envelope", "decay", "swell", "loudness", "match_loudness",
           "compress", "distort", "crush",
           "granulate", "loop", "stutter", "fx", "dereverb", "reverb", "width", "pan",
           "filter", "delay", "tremolo", "ring", "frequency_shift", "pieces", "duck", "transients", "spectral_gate", "resonate", "room", "distance",
           "dissolve", "widen", "keep_attacks", "attacks"]
