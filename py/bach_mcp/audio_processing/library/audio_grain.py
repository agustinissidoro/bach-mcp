"""audio_grain: the granular engine (`import audio_grain as ag`). PROTOTYPE 2026-12-04, not in the skill yet.

A recipe calls `ag.grains(x, sr, millis, ...)` instead of writing its own granulator. Its defaults
are THE granular sound: a cloud. Several playheads (`heads`) read inside a `section` of the source,
each jumping back and forth in it, every grain a little different (length, pitch, level, place in
the stereo field), under a bell-shaped window (Gaussian), many grains overlapping at once. Every
other parameter moves it somewhere else:

- where: the section's centre is `position` (0..1 of x, a number or a curve) or moves at `scan`
  (x's ms per result ms; 0 holds it at start_ms) from start_ms; `section_ms` its width (0: every
  head reads at the centre itself); `wander` 0..1: 0 each grain anywhere in the section at random,
  1 each head drifting back and forth through it (a walk), in between both;
- the grains: `grain_ms` (+/- `size_jitter`, a share), `overlap` grains sounding at once (or
  `density` a second), `window_kind` gaussian (default) / hann / tukey (flatter: `shape` 0..1 its
  fading share) / expodec (struck: a sharp rise and a fall) / rexpodec (a swell cut off); `shape`
  for the gaussian is its width (0.5 default);
- each grain: `pitch` cents (+/- `pitch_jitter`, + one of `pitches` at random), `reverse` 0..1 the
  chance it runs backwards, `pan` 0..1 stereo spread, `gain_jitter_db` up to so many dB quieter;
- mode "cloud" (default: random onsets), "sync" (regular onsets per head: rhythm at low density, a
  pitch of its own at audio rates).

Quality points solved once: band-limited reading (windowed sinc, the cut follows each grain's
pitch: no aliasing), sub-sample onsets, grains never read where x is silent (`floor_db`), the
cloud's level kept near x's whatever the overlap (grains from different places add in power).
Every number may be a curve over the result (audio_core.curve / lfo / drift / follow), except mode,
window_kind, heads and edge.

The defaults are a starting point, not an answer: move them towards what is asked.

How to move it (what is heard <- what changes):
- smoother, a pad, a blur      <- grain_ms 150-400, overlap 12-30, shape 0.7-1, pitch_jitter small
- grainier, sand, crackle      <- grain_ms 10-40, overlap 2-6, size_jitter 0.5, gain_jitter_db 8
- sparse, drops, particles     <- overlap 0.2-1 (gaps between grains), window_kind "expodec", heads 2-3
- the source recognisable      <- section_ms 30-100, wander 1, pitch_jitter 0, grain_ms >= 80
- the source dissolved         <- section_ms 1000+ (or the whole sound), wander 0, pitch_jitter 30+
- held, frozen in one place    <- scan 0 (start_ms where), section_ms 50-200
- moving through it, slower    <- scan 0.1-0.5; faster: scan 1-2; backwards: scan < 0
- thicker, a chorus            <- heads 8-16, pitch_jitter 15-40, pan 1
- a chord, a scale, harmonic   <- pitches [0, 700, 1200, ...], pitch_jitter 0-5
- darker / brighter            <- pitch -1200..-300 / +300..+1200 (band-limited, no aliasing)
- swelling, backwards-sounding <- window_kind "rexpodec", reverse 0.3-0.6
- rhythmic, pulsing            <- mode "sync", density 4-16 (grains a second), heads 1-2
- a buzz, a pitch of its own   <- mode "sync", density 60-400 (that many Hz), grain_ms 5-30
- evolving                     <- any of these as a curve: a cloud thinning (overlap 20 -> 1),
                                  grains lengthening, the section widening, pitch drifting

`stretch(x, sr, millis, scan)` is here too but is NOT a granular sound: one head, grains aligned
to what is already sounding (WSOLA), so a sound is slowed down, sped up or held without phasing.
"""
from __future__ import annotations

from typing import List, Optional

import numpy as np

import audio_core as ac

MODES = ("cloud", "sync")
WINDOWS = ("gaussian", "hann", "tukey", "expodec", "rexpodec")
EDGES = ("wrap", "fold", "hold")
SINC_TAPS = 16              # windowed-sinc interpolation, taps per output sample
LEVEL_HOP_MS = 10.0         # where grains may be read: levels measured every so many ms
ALIGN_MS = 12.0             # stretch: a grain may move so far (each way) to line up with the output


# ── Window ───────────────────────────────────────────────────────────────── #

def window(n: int, kind: str = "gaussian", shape: float = 0.5) -> np.ndarray:
    """A grain envelope of n samples, 0 at both ends. gaussian: a bell, shape 0..1 its width (0
    narrow, 1 wide and round); hann; tukey: a flat top, shape its fading share (0.1 nearly square);
    expodec: a 3% rise then an exponential fall (struck); rexpodec: the reverse (a swell cut off)."""
    if kind not in WINDOWS:
        raise ValueError(f"window {kind!r}, one of {', '.join(WINDOWS)}")
    n = max(int(n), 4)
    t = (np.arange(n) + 0.5) / n
    s = float(np.clip(shape, 0.0, 1.0))
    if kind == "gaussian":
        sigma = 0.09 + 0.16 * s                                   # 0.5 -> 0.17: about +/-3 sigma in the grain
        w = np.exp(-0.5 * ((t - 0.5) / sigma) ** 2)
        edge = np.exp(-0.5 * (0.5 / sigma) ** 2)
        return np.clip((w - edge) / (1.0 - edge), 0.0, 1.0)
    if kind == "hann":
        return 0.5 - 0.5 * np.cos(2 * np.pi * t)
    if kind == "tukey":
        a = max(s, 0.02)
        w = np.ones(n)
        lo, hi = t < a / 2, t > 1 - a / 2
        w[lo] = 0.5 * (1 - np.cos(2 * np.pi * t[lo] / a))
        w[hi] = 0.5 * (1 - np.cos(2 * np.pi * (1 - t[hi]) / a))
        return w
    rise = 0.03
    w = np.where(t < rise, 0.5 - 0.5 * np.cos(np.pi * t / rise), np.exp(-(t - rise) / (1 - rise) * 5.0))
    w = w * np.minimum(1.0, (1 - t) / 0.03)                       # reaches 0 at the end
    return w if kind == "expodec" else w[::-1]


# ── Reading ──────────────────────────────────────────────────────────────── #

_TAP_WINDOW = np.blackman(SINC_TAPS + 2)[1:-1]
_READ = {}


def _read_loop(x, start, count, ratio, cut, win):
    """_read's windowed sinc, one output sample at a time (compiled by numba, the samples split over
    its threads in blocks: no (count, taps, channels) arrays): the same numbers as the numpy version."""
    taps = win.shape[0]
    first = -taps // 2 + 1
    n_in, chans = x.shape
    out = np.zeros((count, chans))
    step = np.pi * cut
    cos_step, sin_step = np.cos(step), np.sin(step)
    block = 512
    for blk in _prange((count + block - 1) // block):
        kern = np.empty(taps)
        for i in range(blk * block, min(count, (blk + 1) * block)):
            pos = start + i * ratio
            base = np.floor(pos)
            frac = pos - base
            b = int(base)
            total = 0.0
            angle = np.pi * cut * (first - frac)
            sn, cs = np.sin(angle), np.cos(angle)   # sin(pi z) for each tap, by angle addition: one sin a sample
            for t in range(taps):
                z = cut * ((first + t) - frac)
                sinc = 1.0 if abs(z) < 1e-12 else sn / (np.pi * z)
                kern[t] = cut * sinc * win[t]
                total += kern[t]
                sn, cs = sn * cos_step + cs * sin_step, cs * cos_step - sn * sin_step
            if total < 1e-9:
                total = 1e-9
            for t in range(taps):
                j = b + first + t
                if j < 0 or j >= n_in:
                    continue
                k = kern[t] / total
                for c in range(chans):
                    out[i, c] += k * x[j, c]
    return out


_prange = range   # numba.prange when compiled


def _compiled():
    """_read_loop compiled (numba), or None: the numpy version reads."""
    if "fn" not in _READ:
        try:
            import numba
            global _prange
            _prange = numba.prange
            _READ["fn"] = numba.njit(cache=True, nogil=True, parallel=True)(_read_loop)
        except Exception:  # noqa: BLE001 — no numba
            _READ["fn"] = None
    return _READ["fn"]


def _grains_loop(x, g_on, g_len, g_start, g_ratio, g_rev, g_shape, g_gain, g_pan, g_cos, g_sin, kind, spans, parity,
                 win, out, psum):
    """Every grain of the spans of this parity (0 even, 1 odd) into out and psum: the grain read as _read reads
    it (windowed sinc, the same numbers), backwards when g_rev, under window(), its gain, its pan; spans of one
    parity never overlap, so they are added in parallel without two writing one sample."""
    taps = win.shape[0]
    first = -taps // 2 + 1
    n_in, chans = x.shape
    half = (spans.shape[0] - 1 - parity + 1) // 2
    for h in _prange(half):
        s = 2 * h + parity
        kern = np.empty(taps)
        vals = np.empty(chans)
        for g in range(spans[s], spans[s + 1]):
            n, ratio, start, i0 = g_len[g], g_ratio[g], g_start[g], g_on[g]
            cut = min(1.0, 1.0 / max(abs(ratio), 1e-9))
            plain = ratio == 1.0 and start == np.floor(start)
            step = np.pi * cut
            cos_step, sin_step = np.cos(step), np.sin(step)
            sv = g_shape[g]
            sv = 0.0 if sv < 0.0 else (1.0 if sv > 1.0 else sv)
            sigma = 0.09 + 0.16 * sv
            edge = np.exp(-0.5 * (0.5 / sigma) ** 2)
            a = max(sv, 0.02)
            for j in range(n):
                r = n - 1 - j if g_rev[g] else j
                for c in range(chans):
                    vals[c] = 0.0
                if plain:
                    b = int(start) + r
                    if 0 <= b < n_in:
                        for c in range(chans):
                            vals[c] = x[b, c]
                else:
                    pos = start + r * ratio
                    base = np.floor(pos)
                    frac = pos - base
                    b = int(base)
                    total = 0.0
                    angle = np.pi * cut * (first - frac)
                    sn, cs = np.sin(angle), np.cos(angle)
                    for t in range(taps):
                        z = cut * ((first + t) - frac)
                        sinc = 1.0 if abs(z) < 1e-12 else sn / (np.pi * z)
                        kern[t] = cut * sinc * win[t]
                        total += kern[t]
                        sn, cs = sn * cos_step + cs * sin_step, cs * cos_step - sn * sin_step
                    if total < 1e-9:
                        total = 1e-9
                    for t in range(taps):
                        jj = b + first + t
                        if jj < 0 or jj >= n_in:
                            continue
                        k = kern[t] / total
                        for c in range(chans):
                            vals[c] += k * x[jj, c]
                # window(n, kind, shape) at j
                q = j if kind != 4 else n - 1 - j
                t_ = (q + 0.5) / n
                if kind == 0:
                    w = np.exp(-0.5 * ((t_ - 0.5) / sigma) ** 2)
                    w = (w - edge) / (1.0 - edge)
                    w = 0.0 if w < 0.0 else (1.0 if w > 1.0 else w)
                elif kind == 1:
                    w = 0.5 - 0.5 * np.cos(2 * np.pi * t_)
                elif kind == 2:
                    w = 1.0
                    if t_ < a / 2:
                        w = 0.5 * (1 - np.cos(2 * np.pi * t_ / a))
                    if t_ > 1 - a / 2:
                        w = 0.5 * (1 - np.cos(2 * np.pi * (1 - t_) / a))
                else:
                    if t_ < 0.03:
                        w = 0.5 - 0.5 * np.cos(np.pi * t_ / 0.03)
                    else:
                        w = np.exp(-(t_ - 0.03) / (1 - 0.03) * 5.0)
                    w = w * min(1.0, (1 - t_) / 0.03)
                for c in range(chans):
                    vals[c] = vals[c] * w * g_gain[g]
                if g_pan[g]:
                    m = (vals[0] + vals[1]) / 2.0
                    out[i0 + j, 0] += m * g_cos[g] * np.sqrt(2.0)
                    out[i0 + j, 1] += m * g_sin[g] * np.sqrt(2.0)
                else:
                    for c in range(chans):
                        out[i0 + j, c] += vals[c]
                psum[i0 + j] += w * w


_GRAINS = {}


def _grains_compiled():
    """_grains_loop compiled (numba), or None: the grains are made one by one in numpy."""
    if "fn" not in _GRAINS:
        try:
            import numba
            global _prange
            _prange = numba.prange
            _GRAINS["fn"] = numba.njit(cache=True, nogil=True, parallel=True)(_grains_loop)
        except Exception:  # noqa: BLE001 — no numba
            _GRAINS["fn"] = None
    return _GRAINS["fn"]


def _read(x: np.ndarray, start: float, count: int, ratio: float) -> np.ndarray:
    """count samples of x from `start` (fractional samples), `ratio` per sample, windowed-sinc
    interpolated with its cut at min(1, 1/ratio) (read faster: filtered first). Outside x: silence."""
    if ratio == 1.0 and float(start).is_integer():
        i = int(start)
        out = np.zeros((count, x.shape[1]))
        lo, hi = max(i, 0), min(i + count, len(x))
        if hi > lo:
            out[lo - i:hi - i] = x[lo:hi]
        return out
    cut = min(1.0, 1.0 / max(abs(ratio), 1e-9))
    fast = _compiled()
    if fast is not None:
        return fast(np.ascontiguousarray(x, dtype=np.float64), float(start), int(count), float(ratio), cut, _TAP_WINDOW)
    pos = start + np.arange(count) * ratio
    base = np.floor(pos).astype(np.int64)
    frac = pos - base
    k = np.arange(-SINC_TAPS // 2 + 1, SINC_TAPS // 2 + 1)
    kern = cut * np.sinc(cut * (k[None, :] - frac[:, None])) * np.blackman(SINC_TAPS + 2)[1:-1][None, :]
    kern /= np.maximum(kern.sum(axis=1, keepdims=True), 1e-9)
    idx = base[:, None] + k[None, :]
    inside = (idx >= 0) & (idx < len(x))
    taps = x[np.clip(idx, 0, len(x) - 1)] * inside[:, :, None]
    return np.einsum("nt,ntc->nc", kern, taps)


def _places(x: np.ndarray, sr: float, floor_db: Optional[float]) -> Optional[np.ndarray]:
    """Sample positions (LEVEL_HOP_MS apart) where x sounds within floor_db of its loudest; None: all."""
    if floor_db is None or len(x) < 16:
        return None
    hop = max(1, ac.ms(sr, LEVEL_HOP_MS))
    m = ac.mono(x)[:, 0]
    count = max(1, len(m) // hop)
    lv = np.sqrt(np.mean(m[:count * hop].reshape(count, hop) ** 2, axis=1) + 1e-20)
    keep = lv >= lv.max() * ac.db(-abs(float(floor_db)))
    return None if keep.all() else (np.flatnonzero(keep) * hop + hop // 2).astype(np.float64)


def _snap(pos: float, places: Optional[np.ndarray], hop: int) -> float:
    """pos, or the nearest place where x sounds when pos is in a silence."""
    if places is None or not len(places):
        return pos
    i = int(np.clip(np.searchsorted(places, pos), 0, len(places) - 1))
    near = min((places[i], places[max(i - 1, 0)]), key=lambda p: abs(p - pos))
    return pos if abs(near - pos) <= hop else float(near)


def _edge(pos: float, length: float, edge: str) -> float:
    if length <= 0:
        return 0.0
    if edge == "wrap":
        return pos % length
    if edge == "fold":
        p = pos % (2 * length)
        return p if p < length else 2 * length - p
    return float(np.clip(pos, 0.0, length))


# ── Grains ───────────────────────────────────────────────────────────────── #

OVERLAP_PER_SHAPE = 2.5   # cloud: how evenly grains follow each other, gamma shape = overlap / this, 1 (chance,
MOST_SHAPE = 4.0          # sparse drops clump) .. MOST_SHAPE (a dense cloud with no holes: no gap past ~3 mean gaps)


def _walk(walks: List[float], turns: List[float], h: int, n: int, sr: float, rng) -> float:
    """Head h's place in its section after a grain of n samples: it moves on, and turns back at the
    section's edges or by chance."""
    walks[h] += (n / sr) * 2.0 * turns[h] * rng.uniform(0.3, 1.0)
    if abs(walks[h]) > 1.0 or rng.random() < 0.15:
        turns[h] = -turns[h]
        walks[h] = float(np.clip(walks[h], -1.0, 1.0))
    return walks[h]


def _cloud_onsets(onsets: list, rng, sr: float, total: int, heads: int, at, grain_ms, size_jitter, overlap,
                  density) -> None:
    """A cloud's grains: one stream at the cloud's whole rate (overlap grains sounding at once, or density
    a second), each grain to the next head in turn. The gaps between grains are gamma-distributed, their
    shape from how many overlap: heads each drawing their own chance onsets add up to chance onsets
    (clumps and holes) however many there are; a dense cloud must have no holes, sparse particles may."""
    walks = [rng.uniform(-1, 1) for _ in range(heads)]
    turns = [float(rng.choice([-1.0, 1.0])) for _ in range(heads)]
    t = rng.uniform(0, sr * 0.05 / heads)
    k = 0
    while t < total:
        g0 = at("grain_ms", grain_ms, t, log=True)
        g = max(4.0, g0 * (1.0 + at("size_jitter", size_jitter, t) * rng.uniform(-1, 1)))
        n = max(32, int(round(g * sr / 1000.0)))
        rate = max(at("density", density, t, log=True) if density is not None
                   else at("overlap", overlap, t, log=True) * 1000.0 / g0, 1e-3)
        onsets.append((t, n, _walk(walks, turns, k % heads, n, sr, rng)))
        shape = float(np.clip(rate * g0 / 1000.0 / OVERLAP_PER_SHAPE, 1.0, MOST_SHAPE))
        t += rng.gamma(shape, (sr / rate) / shape)
        k += 1


def grains(x, sr: float, millis: float, *, mode: str = "cloud", heads: int = 6,
           position=None, scan=0.25, start_ms: float = 0.0, edge: str = "fold",
           section_ms=400.0, wander=0.5,
           grain_ms=120.0, size_jitter=0.3, overlap=10.0, density=None,
           window_kind: str = "gaussian", shape=0.5,
           pitch=0.0, pitch_jitter=12.0, pitches=None, reverse=0.0,
           pan=0.7, gain_jitter_db=4.0,
           floor_db: Optional[float] = -45.0, level: bool = True, rng=None) -> np.ndarray:
    """`millis` of a grain cloud made of x (the module text gives every parameter).
    (frames, channels) float32, stereo when pan > 0 or x is stereo."""
    if mode not in MODES:
        raise ValueError(f"grains: mode {mode!r}, one of {', '.join(MODES)}")
    if edge not in EDGES:
        raise ValueError(f"grains: edge {edge!r}, one of {', '.join(EDGES)}")
    if window_kind not in WINDOWS:
        raise ValueError(f"grains: window_kind {window_kind!r}, one of {', '.join(WINDOWS)}")
    rng = ac.chances(rng)
    sr = ac.rate(sr)
    x = ac.as_frames(x).astype(np.float64)
    total = max(ac.ms(sr, millis), 0)
    heads = max(1, int(heads))
    pans = ac.values(pan, max(total, 1), sr)
    chans = 2 if (np.max(pans) > 0 or x.shape[1] >= 2) else 1
    if len(x) < 32 or total <= 0:
        return np.zeros((total, chans), dtype=np.float32)
    x = ac.channels(x, chans) if x.shape[1] != chans else x
    xlen = float(len(x))
    cache = {}

    def at(name, value, i, log=False):
        if name not in cache:
            cache[name] = ac.values(value, total, sr, log=log)
        return float(cache[name][min(int(i), total - 1)])

    places = _places(x, sr, floor_db)
    hop = max(1, ac.ms(sr, LEVEL_HOP_MS))
    pitches = None if pitches is None else [float(c) for c in np.atleast_1d(pitches)]

    # the section's centre at every sample of the result (source samples)
    if position is not None:
        centre = np.clip(ac.values(position, total, sr), 0.0, 1.0) * xlen
    else:
        centre = ac.ms(sr, start_ms) + np.concatenate([[0.0], np.cumsum(ac.values(scan, total, sr))[:-1]])

    onsets = []   # (onset, length, the head's place in the section -1..1)
    if mode == "cloud":   # one stream of onsets for the whole cloud, the heads taking its grains in turn
        _cloud_onsets(onsets, rng, sr, total, heads, at, grain_ms, size_jitter, overlap, density)
    else:   # sync: every head its own pulse, its own walk back and forth through the section
        for _ in range(heads):
            t = rng.uniform(0, sr * 0.05)
            walks, turns = [rng.uniform(-1, 1)], [float(rng.choice([-1.0, 1.0]))]
            while t < total:
                g0 = at("grain_ms", grain_ms, t, log=True)
                g = max(4.0, g0 * (1.0 + at("size_jitter", size_jitter, t) * rng.uniform(-1, 1)))
                n = max(32, int(round(g * sr / 1000.0)))
                rate = (at("density", density, t, log=True) if density is not None
                        else at("overlap", overlap, t, log=True) * 1000.0 / g0)
                rate = max(rate / heads, 1e-3)                                     # each head its share
                onsets.append((t, n, _walk(walks, turns, 0, n, sr, rng)))
                t += (sr / rate) * (1.0 + 0.02 * rng.uniform(-1, 1))
    onsets.sort()

    longest = max(n for _, n, _ in onsets)
    out = np.zeros((total + longest + 8, chans))
    psum = np.zeros(len(out))
    # every grain's numbers first, drawn in the order they always were (a seed gives the same cloud) ...
    count = len(onsets)
    g_on, g_len = np.empty(count, np.int64), np.empty(count, np.int64)
    g_start, g_ratio, g_shape = np.empty(count), np.empty(count), np.empty(count)
    g_gain, g_cos, g_sin = np.ones(count), np.zeros(count), np.zeros(count)
    g_rev, g_pan = np.zeros(count, np.bool_), np.zeros(count, np.bool_)
    for k, (on, n, walk) in enumerate(onsets):
        i = int(on)
        cents = at("pitch", pitch, on) + at("pitch_jitter", pitch_jitter, on) * rng.uniform(-1, 1)
        if pitches:
            cents += pitches[int(rng.integers(len(pitches)))]
        ratio = 2.0 ** (cents / 1200.0)
        w_ = float(np.clip(at("wander", wander, on), 0.0, 1.0))
        offset = (w_ * walk + (1.0 - w_) * rng.uniform(-1, 1)) * ac.ms(sr, at("section_ms", section_ms, on)) / 2.0
        src = _snap(_edge(centre[min(i, total - 1)] + offset, xlen, edge), places, hop)
        reach = n * ratio
        src = float(np.clip(src - reach / 2.0, 0.0, max(0.0, xlen - reach - 1)))   # the place is the grain's middle
        g_on[k], g_len[k], g_ratio[k] = i, n, ratio
        g_start[k] = src + (on - i) * ratio                                # sub-sample onset
        g_rev[k] = rng.random() < at("reverse", reverse, on)
        g_shape[k] = at("shape", shape, on)
        jit = at("gain_jitter_db", gain_jitter_db, on)
        if jit:
            g_gain[k] = ac.db(-abs(jit) * rng.random())
        p = at("pan", pan, on)
        if chans == 2 and p > 0:
            angle = (0.5 + rng.uniform(-0.5, 0.5) * p) * np.pi / 2
            g_pan[k], g_cos[k], g_sin[k] = True, np.cos(angle), np.sin(angle)
    # ... then all of them at once: one compiled pass (2026-12-08: a call per grain was 3.4 s for 60 s of a dense cloud)
    fast = _grains_compiled()
    if fast is not None and count:
        stride = max(longest + 1, -(-total // 64))      # spans this long: grains of span k and k + 2 never meet
        spans = np.searchsorted(g_on, np.arange(0, total + stride, stride)).astype(np.int64)
        for parity in (0, 1):
            fast(np.ascontiguousarray(x), g_on, g_len, g_start, g_ratio, g_rev, g_shape, g_gain, g_pan, g_cos, g_sin,
                 WINDOWS.index(window_kind), spans, parity, _TAP_WINDOW, out, psum)
    else:
        for k in range(count):
            i, n = int(g_on[k]), int(g_len[k])
            g = _read(x, g_start[k], n, g_ratio[k])
            if g_rev[k]:
                g = g[::-1]
            w = window(n, window_kind, g_shape[k])
            g = g * w[:, None]
            if g_gain[k] != 1.0:
                g = g * g_gain[k]
            if g_pan[k]:
                g = g.mean(axis=1, keepdims=True) * np.array([[g_cos[k], g_sin[k]]]) * np.sqrt(2.0)
            out[i:i + n] += g
            psum[i:i + n] += w ** 2

    out = out[:total]
    if level:   # grains from different places add in power: keep the cloud about as loud as x
        from scipy.ndimage import uniform_filter1d
        dens = uniform_filter1d(psum[:total], max(1, ac.ms(sr, 80.0)), mode="nearest")
        out /= np.sqrt(np.maximum(dens, 1.0))[:, None]
    peak = float(np.max(np.abs(out))) if out.size else 0.0
    if peak > 0.999:
        out *= 0.999 / peak
    return out.astype(np.float32)


# ── Stretch (not granular) ───────────────────────────────────────────────── #

def stretch(x, sr: float, millis: float, scan=1.0, start_ms: float = 0.0, grain_ms: float = 100.0,
            overlap: float = 4.0, edge: str = "hold") -> np.ndarray:
    """x read at `scan` (x's ms per result ms: 0.25 four times slower, 0 held at start_ms; a curve)
    for `millis`, by Hann grains that each line up with what is already sounding (WSOLA): no
    phasing, no comb, a tone stays one tone. The time-stretch/freeze, not a cloud."""
    sr = ac.rate(sr)
    x = ac.as_frames(x).astype(np.float64)
    total = max(ac.ms(sr, millis), 0)
    if len(x) < 32 or total <= 0:
        return np.zeros((total, x.shape[1]), dtype=np.float32)
    from scipy.signal import correlate
    from scipy.ndimage import uniform_filter1d
    n = max(64, ac.ms(sr, grain_ms))
    step = n / max(overlap, 1.0)
    centre = ac.ms(sr, start_ms) + np.concatenate([[0.0], np.cumsum(ac.values(scan, total, sr))[:-1]])
    align = ac.ms(sr, ALIGN_MS)
    w = window(n, "hann")
    out = np.zeros((total + n + 8, x.shape[1]))
    wsum = np.zeros(len(out))
    on = 0.0
    while on < total:
        i = int(on)
        src = float(np.clip(_edge(centre[min(i, total - 1)], float(len(x)), edge) - n / 2, 0, max(0, len(x) - n - 1)))
        ahead = n // 2
        have = out[i:i + ahead]
        if i > 0 and len(have) == ahead and np.any(have):
            lo = max(0.0, src - align)
            seg = _read(x, lo, ahead + 2 * align, 1.0)
            h, s = ac.mono(have)[:, 0], ac.mono(seg)[:, 0]
            c = correlate(s, h, mode="valid", method="fft")
            e = np.sqrt(np.convolve(s ** 2, np.ones(ahead), mode="valid") + 1e-12)
            src = lo + int(np.argmax(c / e))
        g = _read(x, src, n, 1.0) * w[:, None]
        out[i:i + n] += g
        wsum[i:i + n] += w
        on += step
    ws = uniform_filter1d(wsum[:total], n, mode="nearest")
    y = out[:total] / np.maximum(ws, 1.0)[:, None]
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    return (y if peak <= 0.999 else y * 0.999 / peak).astype(np.float32)
