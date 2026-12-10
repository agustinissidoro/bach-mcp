"""audio_core: small helpers for the code of a buffer instance (`import audio_core as ac`).

Samples are always float32 arrays of shape (frames, channels), as process(x, sr, p) gets them
and returns them. Times are in ms, like the score; frequencies in Hz; levels in dB.

    ac.ms(sr, 250)                frames in 250 ms
    ac.mono(x)                    (frames, 1): the mean of the channels
    ac.channels(x, 2)             (frames, 2): mono copied, or extra channels dropped
    ac.db(-6) / ac.to_db(0.5)     dB -> gain, gain -> dB
    ac.normalize(x, -1)           peak at -1 dBFS (silence stays silence)
    ac.fade(x, sr, 10, 50)        10 ms fade-in, 50 ms fade-out
    ac.pad(x, sr, 2000)           2 s of silence added at the end (tails of reverbs and delays)
    ac.mix(a, b, 0.3)             a with 30 % of b, the shorter padded with silence
    S, f, t = ac.stft(x, sr)      complex spectra, shape (channels, bins, frames); bin Hz; frame ms
    y = ac.istft(S, sr, len(x))   back to samples, cut or padded to len(x) frames
    ac.reverberation_ms(x, sr)    how long its sounds take to die away by 60 dB (a room, or a ring); None
    ac.partials(x, sr, 12)        its 12 strongest partials: {"hz": [...], "levels": [...]}

Curves: a value that changes over a sound. Every amount of a treatment (audio_treat) is a number or
a curve, read over the sound it treats; frequencies, times and ratios move geometrically.

    ac.curve([[0, 300], [0.7, 6000], [1, 900]])     breakpoints [position 0..1, value]; ms=True: in ms
    ac.lfo(0.5, 200, 2000, "sine")                  going round: hz (a curve too), low, high, shape
    ac.drift(-0.8, 0.8, 900)                        a slow random walk, its own in each option
    ac.follow(drums, sr)                            another sound's level, 0..1: one sound steering another
    c.scale(200, 5000), c.invert(), c + d, c * 2    a 0..1 curve onto a range, upside down, combined
    c.values(len(x), sr)                            read as numbers, in the code's own numpy
"""

from __future__ import annotations

from typing import Optional, Tuple

import numpy as np

# What is heard is never made with an FFT under 4096 (his rule, 2026-12-04: the artifacts of small FFTs
# are not to be heard): treatments at N_FFT, overlap 8; steady ones (a held spectrum, a fixed filter)
# at STEADY_FFT. MEASURE_FFT only measures (nothing made with it is heard).
N_FFT = 4096
HOP = 512
STEADY_FFT, STEADY_HOP = 8192, 1024
MEASURE_FFT = 2048


def ms(sr: float, millis: float) -> int:
    """Frames in `millis` ms at sr."""
    return int(round(float(millis) * float(sr) / 1000.0))


def as_frames(x) -> np.ndarray:
    """Any samples as float32 (frames, channels): a 1-D array becomes one channel."""
    a = np.asarray(x, dtype=np.float32)
    return a[:, None] if a.ndim == 1 else a


def mono(x) -> np.ndarray:
    x = as_frames(x)
    return x.mean(axis=1, keepdims=True)


def channels(x, n: int) -> np.ndarray:
    """x with n channels: one channel is copied, more than n are dropped, fewer are cycled."""
    x = as_frames(x)
    if x.shape[1] == n:
        return x
    return x[:, [k % x.shape[1] for k in range(n)]]


def all_round(on_speakers):
    """A stereo effect that, on more than two channels, is done all round by on_speakers(**arguments)
    (audio_space: a room of N channels, width from N decorrelated copies) instead of a pair at a time;
    on_speakers gives None to leave it to the stereo one (by pairs). Put it above by_pairs."""
    import functools
    import inspect

    def made(fn):
        sig = inspect.signature(fn)

        @functools.wraps(fn)
        def call(x, sr, *args, **kwargs):
            if as_frames(getattr(x, "samples", x)).shape[1] > 2:
                bound = sig.bind(x, sr, *args, **kwargs)
                bound.apply_defaults()
                got = on_speakers(**bound.arguments)
                if got is not None:
                    return got
            return fn(x, sr, *args, **kwargs)
        return call
    return made


def by_pairs(fn):
    """A stereo effect (fn(x, sr, ...) that gives two channels) made to keep any number of channels: more
    than two go through it a pair at a time (1-2, 3-4 ...; an odd last one alone, its two outputs summed back
    to one), each pair back on its own channels, so a sound spread over 8 channels keeps its 8 (2026-12-08:
    rooms, echoes, widening gave 8 channels back as 2). One or two channels: fn as it is."""
    import functools

    @functools.wraps(fn)
    def kept(x, sr, *args, **kwargs):
        x = as_frames(x)
        count = x.shape[1]
        if count <= 2:
            return fn(x, sr, *args, **kwargs)
        made = []
        for c in range(0, count, 2):
            y = as_frames(fn(np.ascontiguousarray(x[:, c:c + 2]), sr, *args, **kwargs))
            made.append(y if c + 1 < count else y.mean(axis=1, keepdims=True))
        out = np.zeros((max(len(y) for y in made), count), dtype=np.result_type(*made, np.float32))
        for k, y in enumerate(made):
            out[:len(y), 2 * k:2 * k + y.shape[1]] = y
        return out
    return kept


def db(decibels: float) -> float:
    return float(10.0 ** (float(decibels) / 20.0))


def to_db(gain: float, floor: float = -120.0) -> float:
    g = abs(float(gain))
    return floor if g <= 0 else max(floor, 20.0 * float(np.log10(g)))


def normalize(x, peak_db: float = -1.0) -> np.ndarray:
    x = as_frames(x)
    peak = float(np.max(np.abs(x))) if x.size else 0.0
    return x if peak == 0 else (x * (db(peak_db) / peak)).astype(np.float32)


def fade(x, sr: float, in_ms: float = 0.0, out_ms: float = 0.0) -> np.ndarray:
    x = as_frames(x).copy()
    n = len(x)
    a, b = min(ms(sr, in_ms), n), min(ms(sr, out_ms), n)
    if a:
        x[:a] *= np.linspace(0.0, 1.0, a, dtype=np.float32)[:, None]
    if b:
        x[n - b:] *= np.linspace(1.0, 0.0, b, dtype=np.float32)[:, None]
    return x


def pad(x, sr: float, after_ms: float = 0.0, before_ms: float = 0.0) -> np.ndarray:
    x = as_frames(x)
    return np.pad(x, ((ms(sr, before_ms), ms(sr, after_ms)), (0, 0))).astype(np.float32)


def mix(a, b, gain_b: float = 1.0, gain_a: float = 1.0) -> np.ndarray:
    a, b = as_frames(a), as_frames(b)
    n, c = max(len(a), len(b)), max(a.shape[1], b.shape[1])
    out = np.zeros((n, c), dtype=np.float32)
    out[:len(a)] += channels(a, c) * gain_a
    out[:len(b)] += channels(b, c) * gain_b
    return out


# ── Crossfades ───────────────────────────────────────────────────────────── #
# One law for every place two sounds hand over (Sound.then, a scatter's overlapping events, focus
# between layers): a raised-cosine shape, normalised so that the sum keeps its level. Two unrelated
# sounds add in power (equal power: each at -3 dB in the middle); two copies of one sound add in
# amplitude (equal gain: each at -6 dB); between them, as their correlation says. A plain linear or a
# plain equal-power fade is right for one case only and dips or bulges in the other.

def fade_in_curve(n: int, correlation: float = 0.0) -> np.ndarray:
    """n gains rising from 0 to 1, the second half of a crossfade by the law above (its pair: the
    same reversed)."""
    _, rise = crossfade_gains(n, correlation)
    return rise


def crossfade_gains(n: int, correlation: float = 0.0) -> tuple:
    """(falling, rising) gains for an n-frame crossfade that keeps the level of the sum: correlation 0
    (unrelated sounds) equal power, 1 (the same sound) equal gain, in between as measured."""
    n = max(0, int(n))
    if not n:
        return np.zeros(0, np.float32), np.zeros(0, np.float32)
    t = (np.arange(n, dtype=np.float64) + 0.5) / n
    fall = 0.5 + 0.5 * np.cos(np.pi * t)
    rise = 1.0 - fall
    r = float(np.clip(correlation, 0.0, 1.0))
    norm = np.sqrt(fall * fall + rise * rise + 2.0 * r * fall * rise)
    return (fall / norm).astype(np.float32), (rise / norm).astype(np.float32)


def correlation(a, b) -> float:
    """How alike two stretches of sound are, sample by sample: 1 the same, 0 unrelated (below 0 read as
    0 by the crossfades). Over the shorter of the two, channels summed."""
    a, b = as_frames(a), as_frames(b)
    n = min(len(a), len(b))
    if n < 2:
        return 0.0
    x = a[:n].astype(np.float64).sum(axis=1)
    y = b[:n].astype(np.float64).sum(axis=1)
    d = float(np.sqrt(np.dot(x, x) * np.dot(y, y)))
    return float(np.dot(x, y) / d) if d > 0 else 0.0


def crossfade(a, b, sr: float, overlap_ms: float, alike: Optional[float] = None) -> np.ndarray:
    """a, then b, overlapping by overlap_ms (no longer than the shorter): the level kept through the overlap
    whatever the two are (their correlation measured over it, unless alike gives it)."""
    a, b = as_frames(a), as_frames(b)
    c = max(a.shape[1], b.shape[1])
    a, b = channels(a, c).astype(np.float32), channels(b, c).astype(np.float32)
    n = int(min(ms(sr, overlap_ms), len(a), len(b)))
    r = correlation(a[len(a) - n:], b[:n]) if alike is None and n else (alike or 0.0)
    fall, rise = crossfade_gains(n, r)
    out = np.zeros((len(a) + len(b) - n, c), dtype=np.float32)
    out[:len(a)] = a
    if n:
        out[len(a) - n:len(a)] *= fall[:, None]
    out[len(a) - n:] += b * np.concatenate([rise, np.ones(len(b) - n, np.float32)])[:, None]
    return out


def rate(sr) -> float:
    """sr as a number of samples per second, or a TypeError that says what came instead: an array in
    sr's place is mostly arguments in the wrong order (at.cross(a, b, sr, ...), not cross(a, sr, b, ...))."""
    if isinstance(sr, (int, float, np.integer, np.floating)) and not isinstance(sr, bool) and float(sr) > 0:
        return float(sr)
    got = f"an array of shape {np.shape(sr)}" if np.ndim(sr) else repr(sr)
    raise TypeError(f"sr must be a sample rate (a number above 0), got {got}: check the order of the arguments "
                    "(two-sound treatments take (a, b, sr, ...): at.cross(a, b, sr, amount))")


STFT_BLOCK_SAMPLES = 1 << 22   # stft/istft: frames are windowed and transformed in blocks of about this many
                               # samples (16 MB of float32), so a long sound never needs its every frame at once
                               # (2026-12-08: a 62 s stereo sound at 8192/1024 took 1.4 GB, all frames together)


def _block_frames(n_fft: int, chans: int) -> int:
    return max(1, STFT_BLOCK_SAMPLES // max(1, n_fft * chans))


def stft(x, sr: float, n_fft: int = N_FFT, hop: int = HOP) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Complex spectra of every channel, shape (channels, n_fft // 2 + 1, frames), with a Hann
    window; the frequency of each bin (Hz) and the time of each frame (ms)."""
    sr = rate(sr)
    x = as_frames(x)
    window = np.hanning(n_fft).astype(np.float32)
    padded = np.pad(x, ((n_fft // 2, n_fft // 2 + hop), (0, 0)))
    count = max(1, 1 + (len(padded) - n_fft) // hop)
    chans = padded.shape[1]
    block = _block_frames(n_fft, chans)
    spectra = None
    for a in range(0, count, block):   # (block, n_fft, channels) windowed, then transformed: one block at a time
        b = min(count, a + block)
        idx = np.arange(n_fft)[None, :] + hop * np.arange(a, b)[:, None]
        part = np.fft.rfft(padded[idx] * window[None, :, None], axis=1).transpose(2, 1, 0)
        if spectra is None:
            spectra = np.empty((chans, n_fft // 2 + 1, count), dtype=part.dtype)
        spectra[:, :, a:b] = part
    freqs = np.fft.rfftfreq(n_fft, 1.0 / sr)
    times = np.arange(count) * hop * 1000.0 / sr
    return spectra, freqs, times


def istft(spectra: np.ndarray, sr: float, length: Optional[int] = None, n_fft: int = N_FFT,
          hop: int = HOP) -> np.ndarray:
    """Samples from the spectra of stft (overlap-add, window-normalised), (frames, channels)."""
    spectra = np.asarray(spectra)
    if spectra.ndim == 2:
        spectra = spectra[None]
    chans, _, count = spectra.shape
    window = np.hanning(n_fft).astype(np.float32)
    w2 = window.astype(np.float64) ** 2
    total = n_fft + hop * (count - 1)
    out = np.zeros((total, chans), dtype=np.float64)
    norm = np.zeros(total, dtype=np.float64)
    block = _block_frames(n_fft, chans)
    for a in range(0, count, block):   # one block of frames back to samples at a time, added where they lie
        b = min(count, a + block)
        frames = np.fft.irfft(spectra[:, :, a:b].transpose(2, 1, 0), n=n_fft, axis=1) * window[None, :, None]
        if n_fft % hop == 0:   # overlap m: every m-th frame lies end to end, m adds in all
            m = n_fft // hop
            for j in range(min(m, b - a)):
                part = frames[j::m]
                at = (a + j) * hop
                out[at:at + len(part) * n_fft] += part.reshape(-1, chans)
                norm[at:at + len(part) * n_fft] += np.tile(w2, len(part))
        else:
            for k in range(b - a):
                at = (a + k) * hop
                out[at:at + n_fft] += frames[k]
                norm[at:at + n_fft] += w2
    out /= np.maximum(norm, 1e-8)[:, None]
    out = out[n_fft // 2:]
    if length is not None:
        out = out[:length] if len(out) >= length else np.pad(out, ((0, length - len(out)), (0, 0)))
    return out.astype(np.float32)


def reverberation_ms(x, sr: float) -> Optional[float]:
    """How long x's sounds take to die away by 60 dB, in ms: a room's reverberation time, or a
    resonance's own ring. In each band, from each loud peak to the next, the energy integrated
    backwards (Schroeder) and its fall from -5 to -25 dB timed (T20; -15 when events are close).
    None when nothing in x falls that far (a drone, a sound cut short)."""
    x = as_frames(x)
    if len(x) < MEASURE_FFT * 2:
        return None
    spectra, _, _ = stft(x, sr, MEASURE_FFT, HOP)
    return reverberation_of((np.abs(spectra) ** 2).mean(axis=0).astype(np.float64), sr)


def reverberation_of(power: np.ndarray, sr: float, hop: int = HOP) -> Optional[float]:
    """reverberation_ms from a power spectrogram (bins, frames) of stft's frames."""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    f = np.linspace(0.0, sr / 2.0, power.shape[0])
    hop_s = hop / sr
    near = max(3, int(round(0.15 / hop_s)))
    edges = np.geomspace(150, min(8000, sr * 0.45), 9)
    rates = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        band = (f >= lo) & (f < hi)
        if not band.any():
            continue
        e = np.maximum(uniform_filter1d(power[band].sum(axis=0), 3), 0.0)
        level = 10.0 * np.log10(e + 1e-18)
        peaks = np.nonzero((level == maximum_filter1d(level, 2 * near + 1)) & (level > level.max() - 30.0))[0]
        for i, j in zip(peaks, list(peaks[1:]) + [len(e)]):
            seg = e[i:min(j, i + int(6.0 / hop_s))]
            if len(seg) < 8:
                continue
            edc = np.cumsum(seg[::-1])[::-1]
            edc = 10.0 * np.log10(edc / edc[0] + 1e-18)
            for depth in (25.0, 15.0):                         # T20, else T10 (a long room, events close)
                a, b = np.argmax(edc <= -5.0), np.argmax(edc <= -depth)
                if edc[-1] <= -depth and a < b <= 0.7 * len(seg):   # far enough, and not cut short
                    rates.append((depth - 5.0) / ((b - a) * hop_s))
                    break
    if not rates:
        return None
    return float(np.clip(60.0 / float(np.median(rates)) * 1000.0, 80.0, 8000.0))


# ── Chances ──────────────────────────────────────────────────────────────── #
# One generator a run takes its chances from. The worker starts it before every run from the
# parameters seed and variation and from the recipe's own seed (audio_compose.rng(p) gives it to
# the code); the treatments that take chances (granulate, freeze, a search in random order) use it
# when given none. The same numbers give the same sound again; another variation, or another
# recipe, other chances. Not in __all__: no method of a Sound.

_chances: dict = {"recipe": 0, "rng": None, "run": [0]}
_own_chances = __import__("threading").local()   # a thread's own (audio_compose tries candidates in threads)


def set_thread_chances(key: Optional[list], rng_key: Optional[list] = None) -> None:
    """This thread takes its chances from key (run_key gives it; chances a generator from rng_key, else
    from key), not the run's; None: the run's again."""
    if key is None:
        _own_chances.__dict__.clear()
    else:
        _own_chances.run = list(key)
        _own_chances.rng = np.random.default_rng(list(rng_key if rng_key is not None else key))


def set_recipe_seed(seed) -> None:
    """The recipe's own seed (its .json "seed", drawn when it was sent; 0: none): two recipes with
    the same panel values never share their chances."""
    _chances["recipe"] = abs(int(seed or 0))


def seeds(p=None) -> list:
    """A run's seed, as a list: [the recipe's seed, p's seed]; p's alone when the recipe has none."""
    seed = abs(int((p or {}).get("seed", 0) or 0))
    return [_chances["recipe"], seed] if _chances["recipe"] else [seed]


def start_chances(p=None) -> np.random.Generator:
    """The run's generator, started again from its seeds and p's variation (1 when p has none)."""
    key = seeds(p) + [abs(int((p or {}).get("variation", 1) or 0))]
    made = np.random.default_rng(key)
    _chances["rng"], _chances["run"] = made, key
    return made


def run_key() -> list:
    """The numbers the run's chances started from (its seeds and variation; [0] outside a run): a
    choice made from them is the same each time the run is made again, and another variation's
    another one, however many chances the code took before it."""
    own = getattr(_own_chances, "run", None)
    return list(own if own is not None else _chances["run"])


def chances(rng=None) -> np.random.Generator:
    """rng when given (a generator, or a number: a generator seeded with it), else the run's
    generator (outside a run: a fixed one, the same each time)."""
    if rng is not None:
        if isinstance(rng, (int, float, np.integer, np.floating)) and not isinstance(rng, bool):
            return np.random.default_rng(int(rng))   # a seed (rng=7, rng=p["seed"]) is not a crash
        return rng
    own = getattr(_own_chances, "rng", None)
    if own is not None:
        return own
    return _chances["rng"] if _chances["rng"] is not None else np.random.default_rng(0)


# ── Curves ───────────────────────────────────────────────────────────────── #
# A value that changes over a sound. Every amount of a treatment (audio_treat) is a number or a
# curve; the treatment reads the curve over the sound it treats (values). A curve is made from
# breakpoints (curve), goes round (lfo), wanders (drift) or follows another sound (follow).

class Curve:
    """A value that changes over a sound. `values(n, rate)` reads it as n values, `rate` of them a
    second; `length`: how many of them the sound it treats spans (its positions 0..1 are over those;
    after them the last value holds: the tail of a room, of echoes). log: read geometrically, as
    frequencies, times and ratios are (the treatments say it, the code of a recipe need not)."""

    def __init__(self, make, about, timed: bool = False) -> None:
        self._make = make            # (n, rate, log, length) -> n values
        self.about = about           # what it is, for a manifest
        self.timed = timed           # read in time (ms, Hz), not over the sound's length

    def values(self, n: int, rate: float, log: bool = False, length: Optional[int] = None) -> np.ndarray:
        n = max(0, int(n))
        if n == 0:
            return np.zeros(0)
        span = n if length is None else max(1, int(length))
        made = np.asarray(self._make(n, float(rate), bool(log), span), dtype=np.float64).reshape(-1)
        return made[:n] if len(made) >= n else np.pad(made, (0, n - len(made)), mode="edge")

    def scale(self, low: float, high: float) -> "Curve":
        """Its values 0..1 (as follow gives them) from low to high; geometrically where it is read log."""
        lo, hi = float(low), float(high)

        def make(n, rate, log, span):
            v = np.clip(self.values(n, rate, False, span), 0.0, 1.0)
            return lo * (hi / lo) ** v if log and lo > 0 and hi > 0 else lo + (hi - lo) * v
        return Curve(make, {"scale": [lo, hi], "of": self.about}, self.timed)

    def invert(self) -> "Curve":
        """Upside down within its own range: highest where it was lowest."""
        def make(n, rate, log, span):
            v = self.values(n, rate, log, span)
            return v.max() + v.min() - v
        return Curve(make, {"invert": self.about}, self.timed)

    def _with(self, other, op, name: str) -> "Curve":
        if not isinstance(other, Curve) and as_curve(other) is not None:
            other = as_curve(other)

        def make(n, rate, log, span):
            b = other.values(n, rate, log, span) if isinstance(other, Curve) else float(other)
            return op(self.values(n, rate, log, span), b)
        return Curve(make, {name: [self.about, other.about if isinstance(other, Curve) else float(other)]},
                     self.timed or bool(getattr(other, "timed", False)))

    def __add__(self, other):
        return self._with(other, np.add, "+")

    def __radd__(self, other):
        return self._with(other, np.add, "+")

    def __sub__(self, other):
        return self._with(other, np.subtract, "-")

    def __rsub__(self, other):
        return self._with(other, lambda a, b: b - a, "from")

    def __mul__(self, other):
        return self._with(other, np.multiply, "*")

    def __rmul__(self, other):
        return self._with(other, np.multiply, "*")

    def __neg__(self):
        return self._with(-1.0, np.multiply, "*")

    def __repr__(self) -> str:
        return f"Curve({self.about})"


def _positions(n: int, rate: float, span: int, ms: bool) -> np.ndarray:
    """Where each of n values is: in ms from the start, or 0..1 over the span (beyond it: more than 1)."""
    return np.arange(n) / rate * 1000.0 if ms else np.arange(n) / max(span - 1, 1)


def _between(low: float, high: float, u: np.ndarray, log: bool) -> np.ndarray:
    return low * (high / low) ** u if log and low > 0 and high > 0 else low + (high - low) * u


def curve(points, ms: bool = False) -> Curve:
    """Breakpoints [[position, value], ...]: positions 0..1 over the sound it treats (ms=True: ms from
    its start); before the first and after the last the value holds. Straight lines between them,
    geometric ones where it is read log (frequencies, times, ratios)."""
    try:
        pairs = sorted((float(p[0]), float(p[1])) for p in points)
    except (TypeError, ValueError, IndexError):
        raise ValueError("a curve is breakpoints [[position, value], ...]") from None
    if not pairs:
        raise ValueError("a curve needs at least one breakpoint [position, value]")
    at = np.array([p[0] for p in pairs])
    value = np.array([p[1] for p in pairs])

    def make(n, rate, log, span):
        if np.all(value == value[0]):   # held: exactly the number
            return np.full(n, value[0])
        t = _positions(n, rate, span, ms)
        if log and np.all(value > 0):
            return np.exp(np.interp(t, at, np.log(value)))
        return np.interp(t, at, value)
    return Curve(make, {"points": [[round(a, 4), round(v, 4)] for a, v in pairs], **({"ms": True} if ms else {})}, ms)


def _array_curve(a: np.ndarray) -> Curve:
    """A 1-D array of values as a curve: stretched over the sound it treats."""
    a = np.asarray(a, dtype=np.float64).reshape(-1)

    def make(n, rate, log, span):
        if len(a) == 1:
            return np.full(n, a[0])
        return np.interp(np.arange(n) / max(span - 1, 1) * (len(a) - 1), np.arange(len(a)), a)
    return Curve(make, {"array": len(a)})


def as_curve(amount) -> Optional[Curve]:
    """The amount as a Curve: a Curve, breakpoints [[position, value], ...], or a 1-D array of values
    (stretched over the sound); None for a number."""
    if isinstance(amount, Curve):
        return amount
    if isinstance(amount, np.ndarray) and amount.ndim == 1 and amount.size > 1:
        return _array_curve(amount)
    if (isinstance(amount, (list, tuple)) and amount
            and all(isinstance(p, (list, tuple)) and len(p) == 2 for p in amount)):
        return curve(amount)
    return None


def is_curve(amount) -> bool:
    return as_curve(amount) is not None


def values(amount, n: int, rate: float, log: bool = False, length: Optional[int] = None) -> np.ndarray:
    """An amount as n values, `rate` a second: a number held, a curve read over them (Curve.values)."""
    made = as_curve(amount)
    if made is not None:
        return made.values(n, rate, log, length)
    return np.full(max(0, int(n)), float(amount))


LFO_SHAPES = ("sine", "triangle", "square", "saw", "random")


def lfo(hz, low: float = 0.0, high: float = 1.0, shape: str = "sine", phase: float = 0.0, rng=None) -> Curve:
    """A value going round between low and high, hz times a second (hz may be a curve: a wobble that
    speeds up). shape: sine, triangle, square, saw (rising), random (a new value each cycle, from the
    run's chances). It starts at low, phase (0..1) further into its cycle."""
    if shape not in LFO_SHAPES:
        raise ValueError(f"lfo: shape {shape!r}, one of {', '.join(LFO_SHAPES)}")
    seed = int(chances(rng).integers(2 ** 62)) if shape == "random" else 0
    lo, hi = float(low), float(high)

    def make(n, rate, log, span):
        f = np.maximum(values(hz, n, rate, True, span), 0.0)
        cycles = float(phase) + np.concatenate([[0.0], np.cumsum(f[:-1]) / rate])
        frac = cycles % 1.0
        if shape == "sine":
            u = 0.5 - 0.5 * np.cos(2 * np.pi * frac)
        elif shape == "triangle":
            u = 1.0 - np.abs(2.0 * frac - 1.0)
        elif shape == "square":
            u = (frac >= 0.5).astype(np.float64)
        elif shape == "saw":
            u = frac
        else:
            steps = np.floor(cycles).astype(np.int64)
            u = np.random.default_rng(seed).random(int(steps.max()) + 1)[steps]
        return _between(lo, hi, u, log)
    rate_about = hz.about if isinstance(hz, Curve) else as_curve(hz).about if as_curve(hz) else float(hz)
    return Curve(make, {"lfo": rate_about, "low": lo, "high": hi, "shape": shape}, True)


def drift(low: float, high: float, ms: float = 1000.0, rng=None) -> Curve:
    """A slow random walk between low and high, somewhere new every `ms`, reached smoothly. Taken from
    the run's chances: each option of a run drifts its own way; the same values drift the same."""
    seed = int(chances(rng).integers(2 ** 62))
    lo, hi = float(low), float(high)

    def make(n, rate, log, span):
        step = max(1.0, float(ms) * rate / 1000.0)            # values between two places
        u = np.random.default_rng(seed).random(int(np.ceil(n / step)) + 2)
        where = np.arange(n) / step
        i = np.floor(where).astype(np.int64)
        f = 0.5 - 0.5 * np.cos(np.pi * (where - i))
        return _between(lo, hi, u[i] * (1.0 - f) + u[i + 1] * f, log)
    return Curve(make, {"drift": [lo, hi], "ms": float(ms)}, True)


ENVELOPE_RATE = 1000.0   # a followed level: one value a ms


def follower(x, sr: float, attack_ms: float = 5.0, release_ms: float = 150.0) -> np.ndarray:
    """The level of x (its peak over the channels), rising in attack_ms and falling in release_ms, one
    value a ms (ENVELOPE_RATE), not scaled."""
    x = as_frames(x)
    count = int(np.ceil(len(x) * ENVELOPE_RATE / float(sr))) if len(x) else 0
    if count == 0:
        return np.zeros(0)
    peak = np.abs(x).max(axis=1).astype(np.float64)
    # value i: the peak of the samples of ms i, at the real rate (44.1 samples a ms at 44100, not 44)
    starts = np.minimum(np.floor(np.arange(count) * float(sr) / ENVELOPE_RATE).astype(np.int64), len(peak) - 1)
    peak = np.maximum.reduceat(peak, starts)
    up = float(np.exp(-1.0 / max(float(attack_ms), 0.5)))
    down = float(np.exp(-1.0 / max(float(release_ms), 0.5)))
    out = np.empty(count)
    level = 0.0
    for i in range(count):
        p = peak[i]
        level = (up if p > level else down) * level + (1.0 - (up if p > level else down)) * p
        out[i] = level
    return out


def follow(x, sr: float = 48000.0, attack_ms: float = 5.0, release_ms: float = 150.0, fit: bool = False) -> Curve:
    """The level of a sound (samples or a Sound) as a curve, 0..1 (its loudest moment 1), rising in
    attack_ms and falling in release_ms: one sound steering another (a drum opening a filter, a voice
    ducking a drone). Read in time from the start of the sound it steers, 0 once it has ended;
    fit=True: stretched over that sound instead."""
    if hasattr(x, "samples"):
        sr, x = float(getattr(x, "sr", sr)), x.samples
    env = follower(x, float(sr), attack_ms, release_ms)
    top = float(env.max()) if len(env) else 0.0
    env = env / top if top > 0 else env

    def make(n, rate, log, span):
        if not len(env):
            return np.zeros(n)
        if fit:
            return np.interp(np.arange(n) / max(span - 1, 1) * (len(env) - 1), np.arange(len(env)), env)
        return np.interp(np.arange(n) / rate * ENVELOPE_RATE, np.arange(len(env)), env, right=0.0)
    return Curve(make, {"follow": f"{len(env)} ms", "attack_ms": float(attack_ms), "release_ms": float(release_ms)},
                 not fit)


def partials(x, sr: float, count: int = 12, low_hz: float = 40.0, high_hz: Optional[float] = None) -> dict:
    """The strongest partials of a sound (the peaks of its average spectrum, loudest first):
    {"hz": [...], "levels": [...]}, levels 0..1 (the strongest 1). What it rings at; resonate tunes to it."""
    from scipy.signal import find_peaks
    x = mono(x)
    if len(x) < 64:
        return {"hz": [], "levels": []}
    n_fft = 8192 if len(x) >= 8192 else 1 << int(np.log2(len(x)))
    S, f, _ = stft(x, sr, n_fft=n_fft, hop=n_fft // 4)
    mag = np.abs(S).mean(axis=(0, 2))
    db_ = 20.0 * np.log10(np.maximum(mag, 1e-12))
    found, _ = find_peaks(db_, prominence=6.0, distance=max(2, int(n_fft / sr * 8.0)))
    top_hz = min(float(high_hz) if high_hz else sr * 0.45, sr * 0.49)
    found = [i for i in found if 0 < i < len(db_) - 1 and float(low_hz) <= f[i] <= top_hz]
    found.sort(key=lambda i: -mag[i])
    found = found[:max(0, int(count))]
    hz, level = [], []
    for i in found:
        a, b, c = db_[i - 1], db_[i], db_[i + 1]
        shift = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
        hz.append(round(float(f[i] + shift * (f[1] - f[0])), 2))
        level.append(float(mag[i]))
    top = max(level) if level else 1.0
    return {"hz": hz, "levels": [round(v / top, 4) for v in level]}


def mask(name: str):
    """The user's mask of that name (audio_mask): a Lane (a curve in ms from the start of the result),
    a Field (time and one more axis), a Choice (weights per name) or a Score (notes to follow)."""
    import audio_mask
    return audio_mask.mask(name)


__all__ = ["ms", "as_frames", "mono", "channels", "db", "to_db", "normalize", "fade", "pad", "mix", "reverberation_ms",
           "stft", "istft", "N_FFT", "HOP", "STEADY_FFT", "STEADY_HOP", "MEASURE_FFT", "Curve", "curve", "lfo", "drift", "follow", "partials", "values"]
