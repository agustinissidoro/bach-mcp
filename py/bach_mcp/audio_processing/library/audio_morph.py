"""audio_morph: one sound becoming another, and one sound speaking through another
(`import audio_morph as am`). PROTOTYPE 2026-12-03, not in the skill yet.

Why a crossfade sounds like a crossfade: at the middle you hear BOTH sounds, each at half. Every
"morph" that mixes magnitudes, blends phases or adds the two fine structures (the old at.morph, the
recipes' own _dissolve) is still two sounds at once. A morph must MOVE energy, not fade it.

- `morph(a, b, sr, position, method="model"|"frames")`: THE morph (ae.morph), at the end of this
  file. "model": partials and noise, no frequency moves, partials dissolve into noise (Loris,
  SMS, Caetano & Rodet). "frames": the in-between shape rebuilt from real frames of a and of b
  (NMF, Let It Bee). 2026-12-04: replaced transport, which was heard as a pitch shift and filtering.
- `transport(a, b, sr, position)` (no longer the engine: moving partials is a pitch shift): displacement interpolation of the spectra (Henderson & Solomon,
  "Audio Transport", DAFx 2019). Each frame of each sound is cut into spectral masses (a partial,
  a band of noise); 1-D optimal transport pairs a's masses with b's; at position t every pair sits at
  (1-t)·its place in a + t·its place in b. A partial of the bell slides to where the rain's energy
  is instead of dying out while the rain fades in. Phases: reassigned frequencies and peak-locked
  phase accumulation (no phasing between frames). position may be a curve (a becoming b over time).
- `cross(a, b, sr)`: cross-synthesis by true envelope (Röbel & Rodet 2005): a's matter (its
  partials, its noise, its time) whitened by its own true envelope, then coloured by b's true
  envelope, read moment by moment. `detail` sets how fine b's colour is (its formants or only its
  tilt); `fill` adds a's own noise where a has no energy, so b's colour is heard even through a pure
  tone (the classic vocoder problem). amount may be a curve.
- `vocoder(a, b, sr)`: a channel vocoder: b's band levels (ERB bands, follower attack/release) laid
  on a's flattened bands. Rougher, rhythmic, robust on transients: speech, drums, gestures.
"""
from __future__ import annotations

import os
from collections import OrderedDict
from typing import Optional

import numpy as np

import audio_core as ac

T_FFT, T_HOP = 4096, 512          # transport: 85 ms windows at 48 kHz, overlap 8
SILENT_DB = -60.0                 # a frame this far under the loudest of both is silence: the other one's


# ── Shared ───────────────────────────────────────────────────────────────── #

def _f64(x) -> np.ndarray:
    return ac.as_frames(x).astype(np.float64)


def _looped(b: np.ndarray, n: int) -> np.ndarray:
    """b repeated to n samples when shorter (its colour goes on, it is not silent)."""
    return b if len(b) >= n or len(b) == 0 else np.tile(b, (int(np.ceil(n / len(b))), 1))[:n]


def _pair(a: np.ndarray, b: np.ndarray, n: int):
    """a and b at n samples and the same channel count (b mixed down or copied to a's)."""
    chans = a.shape[1]
    b = ac.channels(ac.mono(b) if b.shape[1] > chans else b, chans)

    def fit(s):
        out = np.zeros((n, chans))
        m = min(n, len(s))
        out[:m] = s[:m]
        return out
    return fit(a), fit(b)


def _stft_reassigned(x: np.ndarray, sr: float, n_fft: int, hop: int):
    """Spectra (bins, frames) of one channel and each bin's reassigned frequency (Hz)."""
    w = np.hanning(n_fft)
    dw = np.gradient(w) * sr                                    # the window's derivative (per second)
    pad = np.pad(x, (n_fft // 2, n_fft // 2 + hop))
    count = max(1, 1 + (len(pad) - n_fft) // hop)
    idx = np.arange(n_fft)[None, :] + hop * np.arange(count)[:, None]
    fr = pad[idx]
    X = np.fft.rfft(fr * w[None, :], axis=1).T
    Xd = np.fft.rfft(fr * dw[None, :], axis=1).T
    f = np.fft.rfftfreq(n_fft, 1.0 / sr)
    corr = -np.imag(Xd * np.conj(X)) / np.maximum(np.abs(X) ** 2, 1e-20) / (2 * np.pi)
    return X, np.clip(f[:, None] + corr, 0.0, sr / 2.0)


def _istft(S: np.ndarray, n_fft: int, hop: int, length: int) -> np.ndarray:
    w = np.hanning(n_fft)
    frames = np.fft.irfft(S.T, n=n_fft, axis=1) * w[None, :]
    total = n_fft + hop * (len(frames) - 1)
    out, norm = np.zeros(total), np.zeros(total)
    for k, fr in enumerate(frames):
        out[k * hop:k * hop + n_fft] += fr
        norm[k * hop:k * hop + n_fft] += w ** 2
    out /= np.maximum(norm, 1e-8)
    return out[n_fft // 2:n_fft // 2 + length]


def _heard(levels: np.ndarray, loudest: float) -> np.ndarray:
    """0 where a level is SILENT_DB under the loudest, 1 from 20 dB above that."""
    d = 20 * np.log10(np.maximum(levels, 1e-12) / max(loudest, 1e-12))
    return np.clip((d - SILENT_DB) / 20.0, 0.0, 1.0)


# ── Transport ────────────────────────────────────────────────────────────── #

def _masses(mag: np.ndarray, rf: np.ndarray):
    """One frame cut at the local minima of its magnitudes: (starts, ends, peaks, centres Hz, weights
    = each mass's power)."""
    n = len(mag)
    dips = np.flatnonzero((mag[1:-1] <= mag[:-2]) & (mag[1:-1] < mag[2:])) + 1
    starts = np.concatenate([[0], dips])
    ends = np.concatenate([dips, [n]])
    csum = np.concatenate([[0.0], np.cumsum(mag ** 2)])       # power: window sidelobes and the floor weigh nothing
    weights = csum[ends] - csum[starts] + 1e-30
    # the peak of each mass: argmax inside [start, end)
    seg = np.repeat(np.arange(len(starts)), ends - starts)
    order = np.lexsort((mag, seg))                       # by mass, then magnitude: the last of each mass is its peak
    last = np.concatenate([np.flatnonzero(np.diff(seg[order])), [n - 1]])
    peaks = order[last]
    return starts, ends, peaks, rf[peaks], weights


def _plan(wa: np.ndarray, wb: np.ndarray):
    """1-D optimal transport between two ordered distributions (each summing to 1): (i, j, mass)."""
    ca, cb = np.cumsum(wa), np.cumsum(wb)
    ca[-1] = cb[-1] = 1.0
    cuts = np.unique(np.concatenate([[0.0], ca, cb]))
    mids = (cuts[:-1] + cuts[1:]) / 2.0
    m = np.diff(cuts)
    keep = m > 1e-12
    i = np.minimum(np.searchsorted(ca, mids[keep], side="right"), len(wa) - 1)
    j = np.minimum(np.searchsorted(cb, mids[keep], side="right"), len(wb) - 1)
    return i, j, m[keep]


def _place(mag, phase, ms, pair_idx, coef, shift, n_bins):
    """Bins of masses `pair_idx` (one per pair) scaled by coef and moved by shift bins:
    (destination bins, magnitudes, phases relative to the mass's peak)."""
    starts, ends, peaks = ms[0][pair_idx], ms[1][pair_idx], ms[2][pair_idx]
    lengths = ends - starts
    rep = np.repeat(np.arange(len(pair_idx)), lengths)
    offs = np.arange(int(lengths.sum())) - np.repeat(np.cumsum(lengths) - lengths, lengths)
    src = np.repeat(starts, lengths) + offs
    dst = src + np.repeat(shift, lengths)
    ok = (dst >= 0) & (dst < n_bins)
    rel = phase[src] - phase[np.repeat(peaks, lengths)]
    return dst[ok], (mag[src] * np.repeat(coef, lengths))[ok], rel[ok], rep[ok]


def _transport_channel(a: np.ndarray, b: np.ndarray, sr: float, k: np.ndarray) -> np.ndarray:
    A, fa = _stft_reassigned(a, sr, T_FFT, T_HOP)
    B, fb = _stft_reassigned(b, sr, T_FFT, T_HOP)
    bins, frames = A.shape
    df = sr / T_FFT
    PA, PB = np.angle(A), np.angle(B)
    la, lb = np.abs(A).sum(axis=0), np.abs(B).sum(axis=0)
    loudest = max(la.max(initial=0), lb.max(initial=0), 1e-12)
    t = np.interp(np.arange(frames), np.linspace(0, frames - 1, len(k)), k)
    ha, hb = _heard(la, loudest), _heard(lb, loudest)
    wa_, wb_ = (1 - t) * ha, t * hb
    tt = np.where(wa_ + wb_ > 0, wb_ / np.maximum(wa_ + wb_, 1e-12), t)          # one silent: the other's
    level = (1 - t) * la + t * lb                                                  # magnitude sum, a to b
    Y = np.zeros_like(A)
    prev = PA[:, 0].copy()
    bin_hz = np.arange(bins) * df
    for f in range(frames):
        u = float(tt[f])
        if level[f] <= loudest * 1e-6:
            prev = prev + 2 * np.pi * T_HOP * bin_hz / sr
            continue
        ma, mb = np.abs(A[:, f]), np.abs(B[:, f])
        use_a = u < 1 - 1e-4 and la[f] > loudest * 1e-9
        use_b = u > 1e-4 and lb[f] > loudest * 1e-9
        if not use_b:
            u = 0.0
        if not use_a:
            u = 1.0
        parts = []   # (dst, mag, rel, pair, dominant)
        sa = _masses(ma, fa[:, f]) if use_a else None
        sb = _masses(mb, fb[:, f]) if use_b else None
        if use_a and use_b:
            pa, pb = sa[4] / sa[4].sum(), sb[4] / sb[4].sum()
            i, j, m = _plan(pa, pb)
            centres = (1 - u) * sa[3][i] + u * sb[3][j]
        elif use_a:
            i = j = np.arange(len(sa[0]))
            pa = sa[4] / sa[4].sum()
            m, centres = pa, sa[3]
        else:
            i = j = np.arange(len(sb[0]))
            pb = sb[4] / sb[4].sum()
            m, centres = pb, sb[3]
        # each pair's phase moves as its leading sound's peak moves (its own increment, so a sound
        # alone comes back as it was), plus the frequency it has been moved by
        lead_a = u < 0.5
        s_lead = sa if lead_a else sb
        P, idx = (PA, i) if lead_a else (PB, j)
        lead_peaks = s_lead[2][idx]
        moved = centres - s_lead[3][idx]
        inc = (P[lead_peaks, f] - (P[lead_peaks, f - 1] if f else P[lead_peaks, f]))
        out_peak = np.clip(lead_peaks + np.round(moved / df).astype(int), 0, bins - 1)   # where the lead peak lands
        peak_phase = prev[out_peak] + inc + 2 * np.pi * T_HOP * moved / sr
        if f == 0:
            peak_phase = P[lead_peaks, f]
        if use_a:
            sh = np.round((centres - sa[3][i]) / df).astype(int)
            coef = (1 - u) * m / np.maximum((sa[4] / sa[4].sum())[i], 1e-12)
            d, g, r, q = _place(ma / la[f], PA[:, f], sa, i, coef, sh, bins)
            parts.append((d, g, r, q, np.full(len(d), lead_a)))
        if use_b:
            sh = np.round((centres - sb[3][j]) / df).astype(int)
            coef = u * m / np.maximum((sb[4] / sb[4].sum())[j], 1e-12)
            d, g, r, q = _place(mb / lb[f], PB[:, f], sb, j, coef, sh, bins)
            parts.append((d, g, r, q, np.full(len(d), not lead_a)))
        dst, mag, rel, rep, dom = (np.concatenate(z) for z in zip(*parts))
        out = np.bincount(dst, weights=mag, minlength=bins)
        out *= level[f] / max(out.sum(), 1e-12)
        order = np.lexsort((mag, dom))                     # the leading sound's bins win, then the strongest
        phase = prev + 2 * np.pi * T_HOP * bin_hz / sr
        phase[dst[order]] = peak_phase[rep[order]] + rel[order]
        Y[:, f] = out * np.exp(1j * phase)
        prev = phase
    return _istft(Y, T_FFT, T_HOP, len(a))


def transport(a, b, sr: float, position=0.5, millis: Optional[float] = None) -> np.ndarray:
    """a becoming b by moving its energy, not fading it: at `position` t (0 a, 1 b; a number or a
    curve over the result) every part of a's spectrum sits t of the way to the part of b's spectrum
    it is paired with (optimal transport), each moment as loud as (1-t)·a + t·b. Both are read in
    real time from their starts over `millis` (default a's length); where one is silent the moment is
    the other's. (frames, channels) float32."""
    sr = ac.rate(sr)
    a, b = _f64(a), _f64(b)
    n = len(a) if millis is None else ac.ms(sr, millis)
    a, b = _pair(a, b, n)
    frames = 1 + (n + T_HOP) // T_HOP
    k = np.clip(ac.values(position, frames, sr / T_HOP), 0.0, 1.0) if ac.is_curve(position) \
        else np.full(frames, float(np.clip(position, 0.0, 1.0)))
    if ac.is_curve(position):   # a curve is read over the result: frame f is at f·hop samples
        k = np.clip(ac.values(position, n, sr), 0.0, 1.0)[np.minimum(np.arange(frames) * T_HOP, n - 1)]
    y = np.stack([_transport_channel(a[:, c], b[:, c], sr, k) for c in range(a.shape[1])], axis=1)
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    return (y if peak <= 0.999 else y * 0.999 / peak).astype(np.float32)


# ── True envelope ────────────────────────────────────────────────────────── #

def true_envelope(mag: np.ndarray, sr: float, n_fft: int, detail_ms: float = 1.5, iterations: int = 24) -> np.ndarray:
    """The true spectral envelope of magnitudes (bins, frames): the cepstral curve that rests ON the
    partials (Röbel & Rodet), not through the valleys between them as plain cepstral smoothing does.
    detail_ms: the quefrency kept (1.5 ms follows formants; 0.4 ms only the tilt). Only the kept
    quefrencies are computed (two matrix products an iteration, in float32: within 0.001 dB of the
    FFTs' numbers)."""
    log = np.log(np.maximum(mag, 1e-9)).astype(np.float32)
    keep = max(4, int(detail_ms * 1e-3 * sr))
    fwd, back = (m.astype(np.float32) for m in _lifter_matrices(n_fft, keep, log.shape[0]))
    target = log
    env = log
    for _ in range(iterations):
        env = back @ (fwd @ target)          # rfft(lifter · irfft(target)).real
        target = np.maximum(log, env)
    return np.exp(env)


_lifters: dict = {}


def _lifter_matrices(n_fft: int, keep: int, bins: int):
    """(fwd, back): fwd @ log-spectrum = its first `keep` cepstral coefficients (irfft, n_fft);
    back @ those = the liftered log-spectrum (both ends of the cepstrum kept, as the lifter does)."""
    key = (n_fft, keep, bins)
    found = _lifters.get(key)
    if found is None:
        keep = min(keep, n_fft // 2)
        cos = np.cos(2.0 * np.pi * np.outer(np.arange(keep), np.arange(bins)) / n_fft)
        w = np.full(bins, 2.0)
        w[0] = 1.0
        if n_fft % 2 == 0 and bins == n_fft // 2 + 1:
            w[-1] = 1.0
        s = np.full(keep, 2.0)
        s[0] = 1.0
        found = (np.ascontiguousarray(cos * w[None, :] / n_fft), np.ascontiguousarray(cos.T * s[None, :]))
        if len(_lifters) > 16:
            _lifters.clear()
        _lifters[key] = found
    return found


def _threads() -> int:
    """Threads one morph may use: a helper of an explored batch its share (OMP_NUM_THREADS: the
    options already run in parallel processes), else up to 4."""
    own = os.environ.get("OMP_NUM_THREADS", "").strip()
    if own.isdigit() and int(own) > 0:
        return min(4, int(own))
    return max(1, min(4, (os.cpu_count() or 2) // 2))


def _sliding_median_py(db, size, out):
    """out[:, f] = the running median over `size` bins of db[:, f] (edges repeated, as
    median_filter(mode="nearest")): a sorted window, one value out and one in a step."""
    bins, frames = db.shape
    half = size // 2
    win = np.empty(size)
    for f in range(frames):
        for j in range(size):                       # the first window, edges repeated
            win[j] = db[min(max(j - half, 0), bins - 1), f]
        win.sort()
        out[0, f] = win[half]
        for i in range(1, bins):
            old = db[min(max(i - 1 - half, 0), bins - 1), f]
            new = db[min(i + half, bins - 1), f]
            if old != new:
                # remove old (binary search), then insert new, shifting between the two places
                lo, hi = 0, size - 1
                while lo < hi:
                    mid = (lo + hi) // 2
                    if win[mid] < old:
                        lo = mid + 1
                    else:
                        hi = mid
                k = lo
                if new > old:
                    while k + 1 < size and win[k + 1] < new:
                        win[k] = win[k + 1]
                        k += 1
                else:
                    while k > 0 and win[k - 1] > new:
                        win[k] = win[k - 1]
                        k -= 1
                win[k] = new
            out[i, f] = win[half]
    return out


_MEDIAN = None


def _sliding_median(db: np.ndarray, size: int) -> np.ndarray:
    global _MEDIAN
    if _MEDIAN is None:
        try:
            import numba
            _MEDIAN = numba.njit(cache=True, nogil=True)(_sliding_median_py)
        except Exception:   # no numba: scipy's (the same numbers)
            _MEDIAN = False
    if _MEDIAN is False:
        from scipy.ndimage import median_filter
        return median_filter(db, size=(size, 1), mode="nearest")
    db = np.ascontiguousarray(db, dtype=np.float64)
    return _MEDIAN(db, int(size), np.empty_like(db))


def _median_bins(db: np.ndarray, size: int, threads: Optional[int] = None) -> np.ndarray:
    """median_filter(db, size=(size, 1), mode="nearest"), the same numbers: each frame alone (a
    sliding sorted window, numba), the frames split over `threads` (default _threads())."""
    threads = min(_threads() if threads is None else threads, max(1, db.shape[1] // 64))
    if threads <= 1:
        return _sliding_median(db, size)
    from concurrent.futures import ThreadPoolExecutor
    cuts = np.linspace(0, db.shape[1], threads + 1).astype(int)
    with ThreadPoolExecutor(threads) as pool:
        parts = list(pool.map(lambda i: _sliding_median(db[:, cuts[i]:cuts[i + 1]], size), range(threads)))
    return np.concatenate(parts, axis=1)


ENVELOPES = 8   # cross: spectra and true envelopes remembered (~31 MB each for 10 s at 48 kHz), the least used dropped
_envelopes: "OrderedDict[tuple, tuple]" = OrderedDict()


def _spectrum_and_envelope(x: np.ndarray, sr: float, n_fft: int, hop: int, detail_ms: float):
    """(STFT, true envelope) of one channel, made once per content: material's audition crosses many
    candidates with the same reference, and each candidate at two amounts (the same two envelopes)."""
    import zlib
    x = np.ascontiguousarray(x)
    key = (zlib.crc32(x.tobytes()), len(x), float(sr), n_fft, hop, float(detail_ms))
    found = _envelopes.get(key)
    if found is not None:
        try:
            _envelopes.move_to_end(key)   # the reference, used by every candidate, stays
        except KeyError:
            pass
        return found
    X = ac.stft(x, sr, n_fft, hop)[0][0]
    found = (X, true_envelope(np.abs(X), sr, n_fft, detail_ms))
    _envelopes[key] = found
    while len(_envelopes) > ENVELOPES:
        try:
            _envelopes.popitem(last=False)
        except KeyError:
            break
    return found


def cross(a, b, sr: float, amount=1.0, detail_ms: float = 1.5, fill=0.3, level: str = "a",
          follow: bool = True, floor_db: float = -60.0, n_fft: int = 4096, hop: int = 512, rng=None) -> np.ndarray:
    """a's matter in b's colour: a whitened by its own true envelope, coloured by b's, frame by
    frame (b read in real time from its start over a's length, looped when shorter). amount 0..1 (a curve: b's colour
    comes and goes). detail_ms: how fine b's colour is (1.5: formants, resonances; 0.4: only bright
    or dark). fill 0..1: a's flattened noise added under its partials so b's colour has something to
    sound through. level "a" (a's loudness over time), "b" (b's), "both" (their geometric mean).
    follow False: b's colour averaged over its whole length (one colour, not b moment by moment).
    floor_db: where a is that far under its loudest it stays as quiet as it is."""
    sr = ac.rate(sr)
    rng = ac.chances(rng)
    a, b = _f64(a), _f64(b)
    a, b = _pair(a, _looped(b, len(a)), len(a))
    out = np.zeros_like(a)
    for c in range(a.shape[1]):
        A, ea = _spectrum_and_envelope(a[:, c], sr, n_fft, hop, detail_ms)
        B, eb = _spectrum_and_envelope(b[:, c], sr, n_fft, hop, detail_ms)
        frames = A.shape[1]
        k = np.clip(ac.values(amount, max(len(a), 1), sr), 0.0, 1.0)[np.minimum(np.arange(frames) * hop, len(a) - 1)]
        fl = np.clip(ac.values(fill, max(len(a), 1), sr), 0.0, 1.0)[np.minimum(np.arange(frames) * hop, len(a) - 1)]
        if not follow:
            eb = np.repeat(np.exp(np.log(eb).mean(axis=1, keepdims=True)), eb.shape[1], axis=1)
        white = A / ea                                                       # a's matter, flat
        if np.any(fl > 0):   # a's own noise: random phases at a's whitened level, smoothed over bins
            from scipy.ndimage import uniform_filter1d
            wl = uniform_filter1d(np.abs(white), 9, axis=0)
            noise = wl * np.exp(1j * rng.uniform(0, 2 * np.pi, white.shape))
            white = white + fl[None, :] * noise
        la = np.sqrt((np.abs(A) ** 2).sum(axis=0))
        lb = np.sqrt((np.abs(B) ** 2).sum(axis=0))
        # colour: a's envelope towards b's, in log, by amount
        env = np.exp((1 - k)[None, :] * np.log(ea) + k[None, :] * np.log(eb))
        Y = white * env
        ly = np.sqrt((np.abs(Y) ** 2).sum(axis=0))
        target = {"a": la, "b": (1 - k) * la + k * lb, "both": la ** (1 - k / 2) * np.maximum(lb, 1e-12) ** (k / 2)}[level]
        loud = max(float(la.max(initial=0)), 1e-12)
        target = np.where(la < loud * ac.db(floor_db), la, target)
        Y *= (target / np.maximum(ly, 1e-12))[None, :]
        out[:, c] = ac.istft(Y[None], sr, len(a), n_fft, hop)[:, 0]
    peak = float(np.max(np.abs(out))) if out.size else 0.0
    return (out if peak <= 0.999 else out * 0.999 / peak).astype(np.float32)


# ── Channel vocoder ──────────────────────────────────────────────────────── #

def _erb_edges(low: float, high: float, count: int) -> np.ndarray:
    e = lambda f: 21.4 * np.log10(1 + 0.00437 * f)
    inv = lambda v: (10 ** (v / 21.4) - 1) / 0.00437
    return inv(np.linspace(e(low), e(high), count + 1))


def _followed(x: np.ndarray, sr: float, attack_ms: float, release_ms: float) -> np.ndarray:
    """ac.follower (one value a ms) read at every sample, (frames, 1)."""
    env = ac.follower(x, sr, attack_ms, release_ms)
    return np.interp(np.arange(len(x)) * ac.ENVELOPE_RATE / sr, np.arange(len(env)), env)[:, None]


def vocoder(a, b, sr: float, bands: int = 32, attack_ms: float = 5.0, release_ms: float = 60.0,
            amount=1.0, low_hz: float = 60.0, high_hz: float = 16000.0) -> np.ndarray:
    """A channel vocoder: a (the carrier) split into `bands` ERB bands, each flattened by its own
    level and given b's level in that band (follower attack/release). amount 0..1 (a curve): from a
    to a speaking b's band levels. A rich, noisy a carries b best."""
    from scipy.signal import butter, sosfilt
    sr = ac.rate(sr)
    a, b = _f64(a), _f64(b)
    a, b = _pair(a, _looped(b, len(a)), len(a))
    edges = _erb_edges(low_hz, min(high_hz, sr * 0.45), bands)
    k = np.clip(ac.values(amount, max(len(a), 1), sr), 0.0, 1.0)[:, None]
    out = np.zeros_like(a)
    for lo, hi in zip(edges[:-1], edges[1:]):
        sos = butter(3, [lo, hi], btype="band", fs=sr, output="sos")
        ba, bb = sosfilt(sos, a, axis=0), sosfilt(sos, b, axis=0)
        ea = _followed(ba, sr, attack_ms, release_ms)
        eb = _followed(bb, sr, attack_ms, release_ms)
        g = eb / np.maximum(ea, 1e-4)
        out += ba * ((1 - k) + k * g)
    peak = float(np.max(np.abs(out))) if out.size else 0.0
    return (out if peak <= 0.999 else out * 0.999 / peak).astype(np.float32)


# ── Morph by model: partials and noise (the default) ─────────────────────── #
#
# Why not transport: moving a partial's frequency IS a pitch shift, and pairing the spectra anew in
# every frame makes the pairs jump (warble). Here no frequency moves. Each sound is split into its
# partials (tracked peaks: the ring) and its noise (what is left: the rain), as in SMS and Loris
# (Fitz & Haken, the bandwidth-enhanced model; Caetano & Rodet, source-filter morphing):
# - colour: the spectral envelopes are interpolated in the log (cepstral) domain, never the spectra;
# - a's partials keep their frequencies, take the moving colour and DISSOLVE: their bandwidth grows
#   (a sine, then a narrow band of noise, then a wide one) while they fade; b's partials come out of
#   noise the other way. A ring becoming rain turns into noise, it does not glide;
# - the noise: each sound's own noise whitened (its grain: drops, crackle, air) carried by the
#   moving colour;
# - partials by additive synthesis, noise by its own frames: no phase vocoder, no phasing.

P_FFT, P_HOP = 4096, 512          # partials: 85 ms windows, a frame every 10.7 ms at 48 kHz
L_HOP = 256                       # the loudness correction: a level every 5 ms (not an FFT)
# the noise is read from the partials' own spectra (P_FFT, its residual): no FFT under 4096 is ever heard
PEAKS = 80                        # partials at most at one moment
PROMINENCE_DB = 9.0               # a peak this far over its neighbourhood is a partial candidate
RANGE_DB = 70.0                   # ... and no further than this under the frame's loudest
TRACK_CENTS = 50.0                # a partial continues to the next frame within so many cents
TRACK_MS = 60.0                   # a partial shorter than this is noise
_BANK = None


def _bank_py(n, hop, sr, starts, lens, offs, F, A, Bw, phases, seed):
    """Additive synthesis of tracked partials with bandwidth (Fitz & Haken): each partial
    a·(√(1-β) + √(2β)·noise)·cos(phase), the noise low-passed at a width growing with β."""
    np.random.seed(seed)
    out = np.zeros(n)
    two_pi = 2.0 * np.pi
    for t in range(len(starts)):
        s0, L, o = starts[t], lens[t], offs[t]
        phase = phases[t]
        lp = 0.0
        for j in range(-1, L):
            f0 = F[o + max(j, 0)]
            f1 = F[o + min(j + 1, L - 1)]
            a0 = A[o + j] if j >= 0 else 0.0
            a1 = A[o + j + 1] if j + 1 < L else 0.0
            b0 = Bw[o + max(j, 0)]
            b1 = Bw[o + min(j + 1, L - 1)]
            x0 = (s0 + j) * hop
            for i in range(hop):
                r = i / hop
                f = f0 + (f1 - f0) * r
                phase += two_pi * f / sr
                idx = x0 + i
                if idx < 0 or idx >= n:
                    continue
                a = a0 + (a1 - a0) * r
                if a <= 0.0:
                    continue
                b = b0 + (b1 - b0) * r
                if b > 1e-4:
                    width = b * max(150.0, 0.3 * f)
                    c = np.exp(-two_pi * width / sr)
                    lp = c * lp + (1.0 - c) * np.random.standard_normal()
                    noise = lp * np.sqrt((1.0 + c) / max(1.0 - c, 1e-9)) / np.sqrt(2.0)
                    g = np.sqrt(1.0 - b) + np.sqrt(2.0 * b) * noise
                else:
                    g = 1.0
                out[idx] += a * g * np.cos(phase)
    return out


def _bank(*args):
    global _BANK
    if _BANK is None:
        try:
            import numba
            _BANK = numba.njit(cache=True, nogil=True)(_bank_py)
        except Exception:   # no numba: the same loop, slower
            _BANK = _bank_py
    return _BANK(*args)


def _track_py(db, cand, df, gain, most, cents):
    """Peaks and partial tracking of _partials, frame by frame: each frame's candidate peaks (the
    `most` loudest), placed by parabolic interpolation; each continues the nearest open track of the
    frame before within `cents` (closest pairs first), the others start tracks. Returns per peak
    (track, -, freq Hz, amplitude, bin) with per track its first frame, and the tracks in the order
    they ended (the order the phases are drawn in)."""
    bins, frames = db.shape
    total = 0
    for f in range(frames):
        c = 0
        for k in range(bins):
            if cand[k, f]:
                c += 1
        total += min(c, most)
    freq = np.empty(total)
    amp = np.empty(total)
    kbin = np.empty(total, np.int64)
    track_of = np.empty(total, np.int64)
    start = np.empty(total, np.int64)        # per track (at most one per peak)
    order = np.empty(total, np.int64)        # tracks in the order they end
    ended = 0
    tracks = 0
    open_ids = np.empty(0, np.int64)
    open_last = np.empty(0)
    at = 0
    ks = np.empty(bins, np.int64)
    for f in range(frames):
        c = 0
        for k in range(bins):
            if cand[k, f]:
                ks[c] = k
                c += 1
        k_ = ks[:c].copy()
        if c > most:
            v = np.empty(c)
            for i in range(c):
                v[i] = db[k_[i], f]
            k_ = k_[np.argsort(v)[c - most:]]
        p = len(k_)
        pf = np.empty(p)
        for i in range(p):
            k = k_[i]
            al, be, ga = db[k - 1, f], db[k, f], db[k + 1, f]
            den = al - 2 * be + ga
            q = 0.5 * (al - ga) / den if abs(den) > 1e-9 else 0.0
            q = min(max(q, -0.5), 0.5)
            pf[i] = (k + q) * df
            freq[at + i] = pf[i]
            amp[at + i] = 10 ** ((be - 0.25 * (al - ga) * q) / 20) * gain
            kbin[at + i] = k
        used = np.zeros(p, np.bool_)
        m = len(open_ids)
        still = np.empty(m, np.int64)
        still_last = np.empty(m)
        s = 0
        if m > 0 and p > 0:
            pa_ = np.empty(m * p, np.int64)
            pb_ = np.empty(m * p, np.int64)
            dd = np.empty(m * p)
            n = 0
            for i in range(m):                 # pairs in the order np.nonzero gives them
                for j in range(p):
                    d = abs(1200.0 * np.log2(pf[j] / open_last[i]))
                    if d < cents:
                        pa_[n] = i
                        pb_[n] = j
                        dd[n] = d
                        n += 1
            taken = np.zeros(m, np.bool_)
            matched = np.empty(m, np.int64)
            for q in np.argsort(dd[:n]):
                i, j = pa_[q], pb_[q]
                if taken[i] or used[j]:
                    continue
                taken[i] = True
                used[j] = True
                matched[i] = j
            for i in range(m):
                if taken[i]:
                    track_of[at + matched[i]] = open_ids[i]
                    still[s] = open_ids[i]
                    still_last[s] = pf[matched[i]]
                    s += 1
                else:
                    order[ended] = open_ids[i]
                    ended += 1
        else:
            for i in range(m):
                order[ended] = open_ids[i]
                ended += 1
        new = p - used.sum()
        ids = np.empty(s + new, np.int64)
        last = np.empty(s + new)
        ids[:s] = still[:s]
        last[:s] = still_last[:s]
        r = s
        for j in range(p):
            if not used[j]:
                start[tracks] = f
                track_of[at + j] = tracks
                ids[r] = tracks
                last[r] = pf[j]
                tracks += 1
                r += 1
        open_ids, open_last = ids, last
        at += p
    for i in range(len(open_ids)):
        order[ended] = open_ids[i]
        ended += 1
    return track_of, start[:tracks], freq, amp, kbin, order[:ended]


_TRACK = None


def _tracker():
    global _TRACK
    if _TRACK is None:
        try:
            import numba
            _TRACK = numba.njit(cache=True, nogil=True)(_track_py)
        except Exception:   # no numba: the same loop, slower
            _TRACK = _track_py
    return _TRACK


def _partials(x: np.ndarray, sr: float, threads: Optional[int] = None):
    """The partials of one channel and what is left: (tracks, X, residual samples).
    tracks: list of (first frame, freqs Hz, amplitudes) at P_HOP; the residual as spectra (P_FFT, P_HOP)."""
    X, _, _ = ac.stft(x[:, None], sr, P_FFT, P_HOP)
    X = X[0]
    mag = np.abs(X)
    db = 20 * np.log10(np.maximum(mag, 1e-10))
    bins, frames = db.shape
    floor = _median_bins(db, 31, threads)
    top = db.max(axis=0, keepdims=True)
    loud = db.max(initial=-200.0)
    cand = np.zeros_like(db, dtype=bool)
    cand[1:-1] = (db[1:-1] > db[:-2]) & (db[1:-1] >= db[2:])
    cand &= (db - floor > PROMINENCE_DB) & (db > top - RANGE_DB) & (db > loud - 90.0)
    cand[:2] = False
    gain = 2.0 / np.hanning(P_FFT).sum()
    track_of, start, freq, amp, kbin, order = _tracker()(db, cand, float(sr / P_FFT), float(gain), PEAKS, TRACK_CENTS)
    shortest = max(2, int(round(TRACK_MS / 1000 * sr / P_HOP)))
    # the peaks of each track in frame order, the tracks in the order they ended
    by = np.argsort(track_of, kind="stable")           # peaks come frame by frame: stable keeps time order
    cuts = np.concatenate([[0], np.cumsum(np.bincount(track_of, minlength=len(start)))])
    tracks = []
    for t in order:
        a_, b_ = cuts[t], cuts[t + 1]
        if b_ - a_ >= shortest:
            q = by[a_:b_]
            tracks.append((int(start[t]), freq[q], amp[q], kbin[q]))
    # the residual: each partial's main lobe replaced by the floor around it (its phases kept)
    R = X.copy()
    if tracks:
        fi = np.concatenate([np.arange(t[0], t[0] + len(t[3])) for t in tracks])
        ki = np.concatenate([t[3] for t in tracks])
        lobe = np.arange(-3, 4)
        kk = np.clip(ki[:, None] + lobe[None, :], 0, bins - 1).ravel()
        ff = np.repeat(fi, len(lobe))
        fl = 10 ** (floor[kk, ff] / 20)
        R[kk, ff] = np.exp(1j * np.angle(X[kk, ff])) * np.minimum(mag[kk, ff], fl)
    return [(t[0], t[1], t[2]) for t in tracks], X, R


def _cepstral(mag: np.ndarray, n_fft: int, sr: float, detail_ms: float) -> np.ndarray:
    """A smooth spectral envelope (cepstral lifter) of magnitudes (bins, frames)."""
    log = np.log(np.maximum(mag, 1e-9))
    keep = max(4, int(detail_ms * 1e-3 * sr))
    lifter = np.zeros(n_fft)
    lifter[:keep] = 1.0
    lifter[-keep + 1:] = 1.0
    cep = np.fft.irfft(log, n=n_fft, axis=0)
    return np.exp(np.fft.rfft(cep * lifter[:, None], axis=0).real)


def _levels(x: np.ndarray, sr: float, hop: int, frames: int) -> np.ndarray:
    """RMS of x around every frame centre (30 ms)."""
    from scipy.ndimage import uniform_filter1d
    p = uniform_filter1d(x ** 2, max(1, ac.ms(sr, 30.0)), mode="nearest")
    return np.sqrt(np.maximum(p[np.minimum(np.arange(frames) * hop, len(x) - 1)], 0.0) + 1e-20)   # the running sum can dip below 0 on silence


def _side(u: np.ndarray, la: np.ndarray, lb: np.ndarray) -> np.ndarray:
    """u where both sound; where one is silent the moment is the other's."""
    loudest = max(float(la.max(initial=0)), float(lb.max(initial=0)), 1e-12)
    ha, hb = _heard(la, loudest), _heard(lb, loudest)
    wa, wb = (1 - u) * ha, u * hb
    return np.where(wa + wb > 0, wb / np.maximum(wa + wb, 1e-12), u)


def _cos(v):
    """Equal power, gentle at both ends (no jump where a move starts)."""
    return np.cos(np.clip(v, 0.0, 1.0) * np.pi / 2)


def _sin(v):
    return np.sin(np.clip(v, 0.0, 1.0) * np.pi / 2)


def _smoothstep(v):
    v = np.clip(v, 0.0, 1.0)
    return v * v * (3 - 2 * v)


ANALYSES = 4   # morph: analyses remembered (~75 MB each for 30 s at 48 kHz): one stereo morph's two sounds
_analyses: "OrderedDict[tuple, tuple]" = OrderedDict()


def _model_analysis(x, sr, detail_ms, noise_detail_ms=1.0, threads=None):
    """One channel of one sound for morph(method="model"): (partials, frames, residual spectra, the
    log of its true envelope, which rests on the partials). Made once per content: a re-run that
    changes one sound (or only the position) analyses only what changed."""
    import zlib
    x = np.ascontiguousarray(x, dtype=np.float64)
    key = (zlib.crc32(x.tobytes()), len(x), float(sr), float(detail_ms), float(noise_detail_ms), P_FFT, P_HOP)
    found = _analyses.get(key)
    if found is not None:
        try:
            _analyses.move_to_end(key)
        except KeyError:
            pass
        return found
    tracks, X, R = _partials(x, sr, threads)
    env = np.log(true_envelope(np.abs(X), sr, P_FFT, detail_ms, iterations=12))
    # its noise: the residual whitened (each frame at rms 1), its colour (log) and its level per frame
    noise_env = _cepstral(np.abs(R), P_FFT, sr, noise_detail_ms)
    W = R / noise_env
    W /= np.maximum(np.sqrt((np.abs(W) ** 2).mean(axis=0, keepdims=True)), 1e-12)
    level = np.sqrt((np.abs(R) ** 2).mean(axis=0, keepdims=True)) + 1e-12
    found = (tracks, X.shape[1], env.astype(np.float32),
             (W.astype(np.complex64), np.log(noise_env).astype(np.float32), np.log(level)))
    _analyses[key] = found
    while len(_analyses) > ANALYSES:
        try:
            _analyses.popitem(last=False)
        except KeyError:
            break
    return found


def _model_channel(a, b, sr, u_at, dissolve, detail_ms, noise_detail_ms, seed, analysed=None):
    """One channel of morph(method="model"). u_at(hop, frames): position at each frame centre.
    analysed: (a's, b's) _model_analysis, when already made (in parallel)."""
    n = len(a)
    if analysed is None:
        analysed = (_model_analysis(a, sr, detail_ms, noise_detail_ms),
                    _model_analysis(b, sr, detail_ms, noise_detail_ms))
    (ta, frames, ea, (wa, na, ga)), (tb, _, eb, (wb, nb, gb)) = analysed
    la_p, lb_p = _levels(a, sr, P_HOP, frames), _levels(b, sr, P_HOP, frames)
    u = _side(u_at(P_HOP, frames), la_p, lb_p)
    # colour: the true envelopes of each, in the log, by u
    df = sr / P_FFT
    starts, lens, offs, F, A, Bw, ph = [], [], [], [], [], [], []
    rng = np.random.default_rng(seed)

    def add(tracks, own_env, mine):   # mine(u) -> (gain, bandwidth) for this sound's partials
        for f0, fr, am in tracks:
            L = len(fr)
            fi = np.minimum(np.arange(f0, f0 + L), frames - 1)
            k = np.clip(np.round(fr / df).astype(int), 0, len(ea) - 1)
            uu = u[fi]
            env = (1 - uu) * ea[k, fi] + uu * eb[k, fi]
            ratio = np.exp(np.clip(env - own_env[k, fi], np.log(ac.db(-60)), np.log(ac.db(24))))
            g, bw = mine(uu)
            starts.append(f0); lens.append(L); offs.append(len(F))
            F.extend(fr); A.extend(am * ratio * g); Bw.extend(bw)
            ph.append(rng.uniform(0, 2 * np.pi))

    d = float(np.clip(dissolve, 0.0, 1.0))
    add(ta, ea, lambda v: (_cos(v), d * _smoothstep(v / 0.75)))
    add(tb, eb, lambda v: (_sin(v), d * _smoothstep((1 - v) / 0.75)))
    if starts:
        tonal = _bank(n, P_HOP, float(sr), np.asarray(starts, np.int64), np.asarray(lens, np.int64),
                      np.asarray(offs, np.int64), np.asarray(F, np.float64), np.asarray(A, np.float64),
                      np.clip(np.asarray(Bw, np.float64), 0.0, 1.0), np.asarray(ph, np.float64), int(seed))
    else:
        tonal = np.zeros(n)
    # the noise: each one's own grain (whitened), carried by the moving colour
    un = u[None, :].astype(np.float32)
    Y = (_cos(un) * wa + _sin(un) * wb) * np.exp((1 - un) * na + un * nb)
    # each frame's noise as loud as the two noises' levels, in the log, by u
    gy = np.sqrt((np.abs(Y) ** 2).mean(axis=0, keepdims=True)) + 1e-12
    Y *= (np.exp((1 - un) * ga + un * gb) / gy).astype(np.float32)
    noise = ac.istft(Y[None], sr, n, P_FFT, P_HOP)[:, 0].astype(np.float64)
    y = tonal + noise
    # the whole as loud as a and b, in the log, by u (30 ms, at most ±24 dB of correction)
    fr = 1 + n // L_HOP
    ua = _side(u_at(L_HOP, fr), _levels(a, sr, L_HOP, fr), _levels(b, sr, L_HOP, fr))
    target = np.exp((1 - ua) * np.log(_levels(a, sr, L_HOP, fr)) + ua * np.log(_levels(b, sr, L_HOP, fr)))
    gain = np.clip(target / _levels(y, sr, L_HOP, fr), ac.db(-24), ac.db(24))
    return y * np.interp(np.arange(n), np.arange(fr) * L_HOP, gain)


def _positions(position, n: int, sr: float):
    """position (a number or a curve over the result) read at frame centres: u_at(hop, frames)."""
    if ac.is_curve(position):
        v = np.clip(ac.values(position, n, sr), 0.0, 1.0)
        return lambda hop, frames: v[np.minimum(np.arange(frames) * hop, n - 1)]
    c = float(np.clip(position, 0.0, 1.0))
    return lambda hop, frames: np.full(frames, c)


def _frames_morph(a, b, sr, u_at, n, continuity, polyphony, repeat_ms, iterations, rng):
    """morph(method="frames"): every moment of the in-between rebuilt from real frames of a and b."""
    import audio_mosaic as amo
    A, _, _ = ac.stft(ac.mono(a), sr, amo.F_FFT, amo.F_HOP)
    B, _, _ = ac.stft(ac.mono(b), sr, amo.F_FFT, amo.F_HOP)
    mel = amo._mel(sr)
    va, vb = mel @ np.abs(A[0]), mel @ np.abs(B[0])
    frames = va.shape[1]
    u = _side(u_at(amo.F_HOP, frames), va.sum(axis=0), vb.sum(axis=0))
    eps = 1e-9 * max(float(va.max(initial=0)), float(vb.max(initial=0)), 1e-12)
    V = np.exp((1 - u)[None, :] * np.log(va + eps) + u[None, :] * np.log(vb + eps))   # the in-between shape
    us = np.interp(np.arange(n), np.arange(frames) * amo.F_HOP, u)
    one = np.ones((1, n))
    # the same in-between shape twice: once of a's frames only, once of b's; the matter moves from
    # one to the other (equal power), the shape is one
    ya = amo._frames(None, [a], [0], sr, one, continuity, polyphony, repeat_ms, iterations, rng, V=V, length=n)
    yb = amo._frames(None, [b], [0], sr, one, continuity, polyphony, repeat_ms, iterations, rng, V=V, length=n)
    y = _cos(us)[:, None] * ya + _sin(us)[:, None] * yb
    fr = 1 + n // L_HOP
    ua = np.interp(np.arange(fr) * L_HOP, np.arange(n), us)
    la, lb = _levels(ac.mono(a)[:, 0], sr, L_HOP, fr), _levels(ac.mono(b)[:, 0], sr, L_HOP, fr)
    target = np.exp((1 - ua) * np.log(la) + ua * np.log(lb))
    gain = np.clip(target / _levels(ac.mono(y)[:, 0].astype(np.float64), sr, L_HOP, fr), ac.db(-24), ac.db(24))
    return y * np.interp(np.arange(n), np.arange(fr) * L_HOP, gain)[:, None]


MORPH_METHODS = ("model", "frames")


def morph(a, b, sr: float, position=0.5, millis: Optional[float] = None, method: str = "model",
          dissolve: float = 0.8, detail_ms: float = 1.0, noise_detail_ms: float = 1.0,
          continuity: float = 7, polyphony: int = 5, repeat_ms: float = 150.0, iterations: int = 40,
          rng=None) -> np.ndarray:
    """a becoming b. position 0 a, 1 b (a number or a curve over the result). Both read in real time
    from their starts over `millis` (default a's length), b looped when shorter; where one is silent
    the moment is the other's; each moment as loud as a and b in between.
    method "model" (default): no frequency moves. The colour goes from a's to b's; a's partials keep
    their pitch and dissolve into noise (`dissolve` 0..1: 0 they only fade, 1 they become noise
    first) while b's come out of noise; each one's own noise (drops, crackle, air) carried by the
    moving colour. detail_ms: how fine the colour (1.0 resonances, 0.4 only bright or dark).
    method "frames": every moment rebuilt from real frames of a and b (NMF, Let It Bee), drawn from a
    first and from b at the end: no processing heard at all, a's matter rearranged into b's shape.
    continuity, polyphony, repeat_ms, iterations as in mosaic. (frames, channels) float32."""
    if method not in MORPH_METHODS:
        raise ValueError(f"morph: method {method!r}, one of {', '.join(MORPH_METHODS)}")
    sr = ac.rate(sr)
    rng = ac.chances(rng)
    a, b = _f64(a), _f64(b)
    n = len(a) if millis is None else ac.ms(sr, millis)
    a, b = _pair(_looped(a, 0), _looped(b, n), n)
    if n < P_FFT:
        return np.zeros((n, a.shape[1]), dtype=np.float32)
    u_at = _positions(position, n, sr)
    if method == "frames":
        y = _frames_morph(a, b, sr, u_at, n, continuity, polyphony, repeat_ms, iterations, rng)
    else:
        seed = int(rng.integers(0, 2 ** 31 - 1))

        chans, threads = a.shape[1], _threads()
        if threads > 1:   # every channel of both sounds analysed at once, then every channel made at once
            from concurrent.futures import ThreadPoolExecutor
            tasks = [(c, s) for c in range(chans) for s in (a, b)]
            inner = max(1, threads // len(tasks))
            with ThreadPoolExecutor(min(threads, len(tasks))) as pool:
                found = list(pool.map(lambda t: _model_analysis(t[1][:, t[0]], sr, detail_ms, noise_detail_ms, inner),
                                      tasks))
                analysed = [(found[2 * c], found[2 * c + 1]) for c in range(chans)]
                # each channel its own seed: alike however many run at once
                y = np.stack(list(pool.map(lambda c: _model_channel(a[:, c], b[:, c], sr, u_at, dissolve, detail_ms,
                                                                    noise_detail_ms, seed + c, analysed[c]),
                                           range(chans))), axis=1)
        else:
            y = np.stack([_model_channel(a[:, c], b[:, c], sr, u_at, dissolve, detail_ms, noise_detail_ms, seed + c)
                          for c in range(chans)], axis=1)
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    return (y if peak <= 0.999 else y * 0.999 / peak).astype(np.float32)
