"""The profile of a sound: what a sound designer listens for, each dimension in real units, read from
the sound alone (no before / after copy). One STFT and one envelope, numpy only: about 20-40 ms for 5 s
at 44.1 kHz, so a method can measure every render it tries without "listening" (no CLAP, no model, no
database analysis).

    p = profile(x, sr)          # Profile: p.values (len(NAMES)), p.colour (COLOUR_N bands, dB of the whole)
    p["decay"], p.as_dict()

Every dimension is level-free (a sound and the same sound 20 dB quieter read the same)."""
from __future__ import annotations

import math
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional, Sequence

import numpy as np

N_FFT, HOP, ENV_WIN, ENV_HOP, PEAK_BLOCK = 2048, 512, 512, 256, 64
FLOOR_DB = -100.0
ACTIVE_DB = 50.0                      # frames within this of the loudest are "the sound"
EDGE_DB = 45.0                        # top / bottom: the outer bands within this of the loudest band
COLOUR_LOW, COLOUR_HIGH, COLOUR_N = 40.0, 18000.0, 24
COLOUR_FLOOR_DB = -45.0               # a band this far under the whole is "nothing there", however far under
COLOUR_EDGES = np.geomspace(COLOUR_LOW, COLOUR_HIGH, COLOUR_N + 1)
COLOUR_CENTRES = np.sqrt(COLOUR_EDGES[:-1] * COLOUR_EDGES[1:])

# name: (unit, what moves it). The order is the order of Profile.values.
DIMS: Dict[str, tuple] = {
    "centroid": ("octaves (log2 Hz)", "brightness: EQ, filters, drive"),
    "tilt":     ("dB per octave, 100 Hz-10 kHz, third-octave bands (pink noise 0)", "spectral slope: shelves, filters, drive"),
    "lows":     ("dB of the whole, 30-250 Hz (-45: nothing there)", "weight: low shelf, highpass"),
    "highs":    ("dB of the whole, 4-16 kHz (-45: nothing there)", "air, fizz: high shelf, lowpass, drive, crush"),
    "high_edge": ("octaves (log2 Hz): where the band ends, the frequency under which 95 % of the energy lies", "lowpass, high shelf, small speaker, telephone, muffling"),
    "low_edge":  ("octaves (log2 Hz): where the band starts, the frequency under which 5 % of the energy lies", "highpass, low shelf, small speaker, telephone"),
    "top":      ("octaves (log2 Hz): where the spectrum ends at all, its highest sixth-octave band within 45 dB of the loudest: only a steep cut moves it (codec, resampling, sample rate), a gentle filter hardly does", "resample, mp3, steep lowpass"),
    "bottom":   ("octaves (log2 Hz): where the spectrum starts at all, its lowest sixth-octave band within 45 dB of the loudest: only a steep cut moves it", "steep highpass"),
    "noise":    ("dB of spectral flatness (0 white noise, -40 a pure tone)", "tonal or noisy: drive, crush, hiss"),
    "peaks":    ("dB: narrow peaks over the third-octave-smoothed spectrum", "resonance: resonators, combs, ring, filters with q"),
    "crest":    ("dB: peak over the sound's rms", "punch: compression, clipping, transients"),
    "dyn":      ("dB: loud frames over quiet frames of the sound (p95 - p10)", "macro dynamics: compression, gate"),
    "attack":   ("octaves (log2 ms): rise from 10 to 90 % before the loudest moment", "attack: transient shaper, slow compressor, reverb"),
    "decay":    ("octaves (log2 ms): from the loudest moment to the last frame 30 dB under it", "length: reverb, room, delay, gate"),
    "early":    ("share of the energy within 50 ms after onsets", "dry (high) or wet (low): reverb, room, delay"),
    "floor":    ("dB under the loudest that the sound stays above, inside it (p10 of its frames, silence around it left out)", "noise floor, tails: hiss, reverb, compression up; gate down"),
    "bits":     ("effective bits (distinct sample values)", "bit depth: crush"),
    "clip":     ("log10 share of samples flat at the peak", "hard clipping"),
    "side":     ("dB side under mid (-40 mono)", "width: stereo, mono, reverb"),
    "wobble":   ("dB: the strongest level modulation between 2 and 20 Hz, over the envelope's own unevenness", "tremolo, beating, chorus"),
}
NAMES: List[str] = list(DIMS)
INDEX = {n: i for i, n in enumerate(NAMES)}


class Profile:
    __slots__ = ("values", "colour")

    def __init__(self, values: np.ndarray, colour: np.ndarray) -> None:
        self.values, self.colour = values, colour

    def __getitem__(self, name: str) -> float:
        return float(self.values[INDEX[name]])

    def as_dict(self) -> Dict[str, float]:
        return {n: round(float(v), 3) for n, v in zip(NAMES, self.values)}

    def vector(self) -> np.ndarray:
        return np.concatenate([self.values, self.colour])


def _db(p, floor: float = FLOOR_DB):
    return np.maximum(10.0 * np.log10(np.maximum(p, 1e-30)), floor)


def _frames(m: np.ndarray, size: int, hop: int) -> np.ndarray:
    if len(m) < size:
        m = np.pad(m, (0, size - len(m)))
    return np.lib.stride_tricks.sliding_window_view(m, size)[::hop]


_WINDOW = np.hanning(N_FFT).astype(np.float32)
_THIRD = 100.0 * 2.0 ** (np.arange(0, 21) / 3.0)            # 100 Hz .. 10.2 kHz, the tilt's bands
_SIXTH = 20.0 * 2.0 ** (np.arange(0, 61) / 6.0)              # 20 Hz .. 20.5 kHz, top and bottom


def _band_power(ltas: np.ndarray, freqs: np.ndarray, centres: np.ndarray, fraction: float) -> np.ndarray:
    """Summed power of bands centre * 2^(+-fraction/2); bands past Nyquist are 0."""
    half = 2.0 ** (fraction / 2.0)
    cum = np.concatenate([[0.0], np.cumsum(ltas)])
    lo = np.searchsorted(freqs, centres / half)
    hi = np.searchsorted(freqs, centres * half)
    return cum[hi] - cum[lo]


def profile(x, sr: float) -> Optional[Profile]:
    """The profile of x ((frames, channels) or (frames,)), None for silence."""
    x = np.asarray(x, dtype=np.float32)
    if x.ndim == 1:
        x = x[:, None]
    if not len(x) or not np.any(x):
        return None
    sr = float(sr)
    peak = float(np.max(np.abs(x)))
    if peak <= 0:
        return None
    v = np.zeros(len(NAMES))

    # ── the spectrum ── #
    # powers averaged over the channels (a mono sum would cancel what is wide: a room, a chorus)
    chans = [x[:, c] / peak for c in range(min(x.shape[1], 2))]
    P = np.mean([np.abs(np.fft.rfft(_frames(c, N_FFT, HOP) * _WINDOW, axis=1)) ** 2 for c in chans], axis=0)
    freqs = np.fft.rfftfreq(N_FFT, 1.0 / sr)
    frame_db = _db(P.sum(axis=1))
    active = frame_db > frame_db.max() - ACTIVE_DB
    ltas = P[active].mean(axis=0)
    audible = freqs >= 20.0
    total = max(float(ltas[audible].sum()), 1e-30)

    v[INDEX["centroid"]] = math.log2(max(float((freqs[audible] * ltas[audible]).sum() / total), 20.0))
    third = _db(_band_power(ltas, freqs, _THIRD, 1 / 3))
    usable = third > third.max() - 60.0
    octs = np.log2(_THIRD / 100.0)
    v[INDEX["tilt"]] = float(np.polyfit(octs[usable], third[usable], 1)[0]) if usable.sum() >= 3 else 0.0
    v[INDEX["lows"]] = float(_db(ltas[(freqs >= 30) & (freqs < 250)].sum() / total, COLOUR_FLOOR_DB))
    v[INDEX["highs"]] = float(_db(ltas[(freqs >= 4000) & (freqs < 16000)].sum() / total, COLOUR_FLOOR_DB))
    share = np.cumsum(ltas[audible]) / total
    v[INDEX["low_edge"]] = math.log2(max(float(freqs[audible][min(np.searchsorted(share, 0.05), share.size - 1)]), 20.0))
    v[INDEX["high_edge"]] = math.log2(max(float(freqs[audible][min(np.searchsorted(share, 0.95), share.size - 1)]), 20.0))
    sixth = _db(_band_power(ltas, freqs, _SIXTH, 1 / 6))
    inside = np.nonzero((sixth > sixth.max() - EDGE_DB) & (_SIXTH < sr / 2))[0]
    v[INDEX["top"]] = math.log2(_SIXTH[inside[-1]]) if inside.size else math.log2(sr / 2)
    v[INDEX["bottom"]] = math.log2(_SIXTH[inside[0]]) if inside.size else math.log2(20.0)

    band = (freqs >= 50) & (freqs <= min(16000.0, sr / 2))
    Pa = P[active][:, band] + 1e-20
    flat = np.exp(np.mean(np.log(Pa), axis=1)) / np.mean(Pa, axis=1)
    v[INDEX["noise"]] = float(_db(float(np.mean(flat)), -60.0))

    grid = np.geomspace(100.0, min(10000.0, sr / 2 * 0.95), 480)
    curve = np.interp(grid, freqs, _db(ltas))
    k = 25                                                         # a third of an octave on the grid
    smooth = np.convolve(np.pad(curve, (k // 2, k // 2), mode="edge"), np.ones(k) / k, mode="valid")
    above = np.sort(curve - smooth)[::-1]
    v[INDEX["peaks"]] = float(np.mean(above[: max(1, len(above) // 20)]))

    # ── the envelope ── #
    ms = np.mean([np.mean(_frames(c, ENV_WIN, ENV_HOP) ** 2, axis=1) for c in chans], axis=0)
    env = _db(ms)
    env = env - env.max()
    on = env > -ACTIVE_DB
    # the crest against the sound's own rms (the silence around it does not count)
    v[INDEX["crest"]] = float(-_db(float(np.mean(ms[on]))))           # the channels were scaled to the peak
    v[INDEX["dyn"]] = float(np.percentile(env[on], 95) - np.percentile(env[on], 10)) if on.sum() > 2 else 0.0
    to_ms = ENV_HOP * 1000.0 / sr

    loud = np.max(np.abs(x), axis=1) / peak
    blocks = len(loud) // PEAK_BLOCK
    pe = loud[: blocks * PEAK_BLOCK].reshape(blocks, PEAK_BLOCK).max(axis=1) if blocks else loud
    top = int(np.argmax(pe))
    low_ = np.nonzero(pe[: top + 1] < 0.1 * pe[top])[0]
    i10 = int(low_[-1]) + 1 if low_.size else 0
    hi_ = np.nonzero(pe[i10: top + 1] >= 0.9 * pe[top])[0]
    i90 = i10 + (int(hi_[0]) if hi_.size else top - i10)
    v[INDEX["attack"]] = math.log2(max((i90 - i10 + 1) * PEAK_BLOCK * 1000.0 / sr, 0.5))

    loudest = int(np.argmax(env))
    after = np.nonzero(env[loudest:] >= -30.0)[0]
    v[INDEX["decay"]] = math.log2(max((int(after[-1]) + 1) * to_ms, 5.0))

    p_env = 10.0 ** (env / 10.0)
    onsets = [int(np.argmax(on))] if on.any() else [0]
    look = 5                                                       # a rise of 10 dB within ~30 ms is an onset
    for i in range(look, len(env)):
        if env[i] > -35.0 and env[i] - env[i - look: i].min() >= 10.0 and (i - onsets[-1]) * to_ms > 100.0:
            onsets.append(i)
    window = int(round(50.0 / to_ms))
    mask = np.zeros(len(env), bool)
    for o in onsets:
        mask[o: o + window] = True
    v[INDEX["early"]] = float(p_env[mask].sum() / max(p_env.sum(), 1e-30))
    inside = np.nonzero(env > -ACTIVE_DB)[0]                        # from the sound's first to its last moment
    span_env = env[inside[0]: inside[-1] + 1] if inside.size else env
    v[INDEX["floor"]] = float(max(np.percentile(span_env, 10), FLOOR_DB))

    ch = x[:, 0] / peak
    ch = ch[np.abs(ch) > 1e-6]
    if len(ch) > 200000:
        ch = ch[:200000]
    distinct = len(np.unique(np.round(ch.astype(np.float64) * 2.0 ** 20))) if len(ch) else 1
    v[INDEX["bits"]] = float(min(16.0, math.log2(max(distinct, 2))))

    a = np.abs(x / peak)
    at_peak = a >= 0.9999
    flat_run = at_peak[1:] & at_peak[:-1]
    sounding = max(int((a > 1e-3).sum()), 1)
    v[INDEX["clip"]] = math.log10(max(float(flat_run.sum()) / sounding, 1e-6))

    if x.shape[1] >= 2:
        mid, side = (x[:, 0] + x[:, 1]) / 2.0, (x[:, 0] - x[:, 1]) / 2.0
        v[INDEX["side"]] = float(np.clip(_db(np.mean(side ** 2)) - _db(np.mean(mid ** 2)), -40.0, 6.0))
    else:
        v[INDEX["side"]] = -40.0

    span = np.nonzero(env > -40.0)[0]
    rate = sr / ENV_HOP
    if span.size and (span[-1] - span[0]) / rate >= 0.4:
        seg = env[span[0]: span[-1] + 1]
        t = np.linspace(-1, 1, len(seg))
        seg = seg - np.polyval(np.polyfit(t, seg, 3), t)
        w = np.hanning(len(seg))
        spec = np.abs(np.fft.rfft(seg * w)) * 2.0 / max(w.sum(), 1e-9)
        hz = np.fft.rfftfreq(len(seg), 1.0 / rate)
        sel, around = (hz >= 2.0) & (hz <= 20.0), (hz >= 1.0) & (hz <= 40.0)
        # a steady modulation stands out of the envelope's own unevenness (noise, a room's tail)
        v[INDEX["wobble"]] = float(max(0.0, spec[sel].max() - 2.0 * np.median(spec[around]))) if sel.any() else 0.0
    else:
        v[INDEX["wobble"]] = 0.0

    colour = _db(np.array([ltas[(freqs >= a_) & (freqs < b_)].sum() for a_, b_ in zip(COLOUR_EDGES[:-1], COLOUR_EDGES[1:])]) / total,
                 COLOUR_FLOOR_DB)
    return Profile(v, colour)


_POOL: Optional[ThreadPoolExecutor] = None


def profiles(sounds: Sequence[np.ndarray], sr: float, workers: int = 4) -> List[Optional[Profile]]:
    """profile() of many sounds, in threads (numpy lets go of the GIL in the FFTs)."""
    global _POOL
    if _POOL is None:
        _POOL = ThreadPoolExecutor(workers)
    return list(_POOL.map(lambda s: profile(s, sr), sounds))
