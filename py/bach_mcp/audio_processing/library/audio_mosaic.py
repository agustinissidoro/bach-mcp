"""audio_mosaic: one sound's gesture made of other sounds' matter (`import audio_mosaic as amo`).
PROTOTYPE 2026-12-04, not in the skill yet. Not granular: grains are read from a sound by a head
that moves on its own; a mosaic is DRIVEN by a target: at each moment it picks the pieces of the
sources that sound most like the target at that moment.

`mosaic(target, sources, sr, method=...)`:

- method "frames" (Driedger, Prätzlich & Müller, "Let It Bee", ISMIR 2015): every STFT frame of the
  sources is a template; the target's spectrogram is explained as a sum of them (NMF activations,
  the templates fixed), pushed towards runs of consecutive source frames (`continuity`), few at
  once (`polyphony`) and none repeated nearby (`repeat_ms`). Heard with the sources' own complex
  frames, so it keeps their texture and phases. Smooth, fused: the target's line in the
  sources' timbre. Activations are learned on a mel spectrogram (fast, perceptual), the sound
  is made from the full one.
- method "units" (concatenative synthesis, CataRT/AudioGuide family): the target cut into units
  (`unit_ms`, or at its onsets), each replaced by the source unit closest in timbre, brightness and
  level, the path chosen by Viterbi so consecutive units prefer consecutive places in a source
  (`continuity`). Recognisable fragments: drops, syllables, hits.

Both: `sources` one sound or a list; `prefer` one weight (or curve over the result) per source: which
source the mosaic may draw from when (a bell's gesture made first of bells, then of rain).
`pitches` cents: each source also offered transposed (Rubber Band, through at.pitch), so the mosaic
can follow a melody the sources do not have. `follow` 0..1: how closely each moment's level is the
target's (1) or the pieces' own (0).
"""
from __future__ import annotations

from typing import Optional, Sequence

import numpy as np

import audio_core as ac

METHODS = ("frames", "units")
F_FFT, F_HOP = 4096, 512        # frames: 85 ms windows, overlap 8 (at 48 kHz): never an FFT under 4096 heard
MELS = 96
MAX_TEMPLATES = 3000
ONSET_LONGEST_MS = 4000.0   # units cut at onsets: a piece lasts at most so long            # frames: more source frames than this are thinned (evenly) before learning


def _f64(x) -> np.ndarray:
    return ac.as_frames(x).astype(np.float64)


def _list(sources) -> list:
    """The sources, each with as many channels as the widest of them (a mono rain and a stereo ring
    mosaic together: their frames are set side by side)."""
    found = [_f64(s) for s in sources] if isinstance(sources, (list, tuple)) else [_f64(sources)]
    most = max((s.shape[1] for s in found), default=1)
    return [ac.channels(s, most) for s in found]


def _with_pitches(sources: list, sr: float, pitches) -> tuple:
    """Each source, plus each transposition of it: (sounds, which source each came from)."""
    if not pitches:
        return sources, list(range(len(sources)))
    import audio_treat as at
    out, owner = [], []
    for i, s in enumerate(sources):
        for c in [0.0] + [float(p) for p in pitches if float(p) != 0.0]:
            out.append(s if c == 0.0 else at.pitch(s, sr, c).astype(np.float64))
            owner.append(i)
    return out, owner


def _prefer(prefer, count: int, n: int, sr: float) -> np.ndarray:
    """(sources, n) weights at every sample of the result, each at least 1e-3."""
    if prefer is None:
        return np.ones((count, n))
    if len(prefer) != count:
        raise ValueError(f"mosaic: prefer has {len(prefer)} weights for {count} sources")
    return np.stack([np.clip(ac.values(p, n, sr), 1e-3, None) for p in prefer])


def _level_follow(y: np.ndarray, target: np.ndarray, sr: float, follow, window_ms: float = 30.0) -> np.ndarray:
    """y's level moved towards target's, moment by moment (follow 0..1, a curve), at most ±30 dB."""
    from scipy.ndimage import uniform_filter1d
    w = max(1, ac.ms(sr, window_ms))
    ly = np.sqrt(uniform_filter1d((y ** 2).mean(axis=1), w, mode="nearest") + 1e-14)
    lt = np.sqrt(uniform_filter1d((target ** 2).mean(axis=1), w, mode="nearest") + 1e-14)
    k = np.clip(ac.values(follow, len(y), sr), 0.0, 1.0)
    gain = np.clip(lt / ly, ac.db(-30), ac.db(30)) ** k
    loud = float(lt.max())
    gain = np.where(lt < loud * ac.db(-70), np.minimum(gain, lt / np.maximum(ly, 1e-14)), gain)   # target silent: silent
    return y * gain[:, None]


# ── Frames (Let It Bee) ──────────────────────────────────────────────────── #

def _mel(sr: float) -> np.ndarray:
    import librosa
    return librosa.filters.mel(sr=sr, n_fft=F_FFT, n_mels=MELS, fmin=30.0, fmax=min(16000.0, sr / 2))


def _diagonal(H: np.ndarray, c: int) -> np.ndarray:
    """H convolved along its diagonals with c ones: source frame m at target frame n supported by
    m+k at n+k (k within ±c//2), so runs of consecutive source frames grow."""
    if c <= 1:
        return H
    out = np.zeros_like(H)
    M, N = H.shape
    for k in range(-(c // 2), c - c // 2):
        if k >= 0:
            out[:M - k, :N - k] += H[k:, k:]
        else:
            out[-k:, -k:] += H[:M + k, :N + k]
    return out


def _thin(count: int, most: int, run: int) -> np.ndarray:
    """Which of `count` source frames to keep, at most `most`: whole runs of `run` consecutive
    frames spread evenly, so a kept frame's neighbour is its real neighbour (continuity holds)."""
    if count <= most:
        return np.arange(count)
    run = max(1, min(run, most))
    blocks = max(1, most // run)
    starts = np.round(np.linspace(0, count - run, blocks)).astype(int)
    return np.unique(np.concatenate([np.arange(s, s + run) for s in starts]))


def _frames(target, sources, owner, sr, prefer_w, continuity, polyphony, repeat_ms, iterations, rng,
            V=None, length=None):
    """target's (or V's: a mel spectrogram (MELS, frames) at F_HOP) shape made of the sources' frames."""
    from scipy.ndimage import maximum_filter1d
    if V is None:
        T, _, _ = ac.stft(ac.mono(target), sr, F_FFT, F_HOP)
        V = _mel(sr) @ np.abs(T[0])                                          # (mels, N)
        length = len(target)
    N = V.shape[1]
    Xs, Ws, own = [], [], []
    for s, o in zip(sources, owner):
        X, _, _ = ac.stft(s, sr, F_FFT, F_HOP)                               # (ch, bins, frames)
        Xs.append(X)
        Ws.append(_mel(sr) @ np.abs(X.mean(axis=0)))
        own.append(np.full(X.shape[2], o))
    X = np.concatenate(Xs, axis=2)
    W = np.concatenate(Ws, axis=1)
    own = np.concatenate(own)
    if W.shape[1] > MAX_TEMPLATES:                                           # thin in whole runs (continuity holds)
        keep = _thin(W.shape[1], MAX_TEMPLATES, max(32, 6 * int(round(continuity))))
        X, W, own = X[:, :, keep], W[:, keep], own[keep]
    norms = np.maximum(W.sum(axis=0), 1e-12)
    Wn = W / norms                                                           # templates of unit sum
    M = Wn.shape[1]
    frames_at = np.minimum(np.arange(N) * F_HOP, prefer_w.shape[1] - 1)
    # The loop in float32 and in place: in float64, with a new (M, N) array at each step, it was 3/4 of a
    # frames morph (2026-12-05: 32 of 42 s for one plan). The templates are of unit sum, so Wn.T @ ones
    # is 1 everywhere: a column, not an (M, N) product.
    P = prefer_w[own][:, frames_at].astype(np.float32)                       # (M, N) which source when
    H = (rng.uniform(0.5, 1.0, (M, N)) * P).astype(np.float32)
    r = max(1, int(round(repeat_ms / 1000.0 * sr / F_HOP)))
    c = max(1, int(round(continuity)))
    p = max(1, int(polyphony))
    W32, V32 = Wn.astype(np.float32), V.astype(np.float32)
    eps = np.float32(1e-12)
    ones = W32.sum(axis=0)[:, None] + eps
    for it in range(iterations):
        fade = np.float32(1.0 - (it + 1) / iterations)
        if r > 1:   # a source frame used once in a neighbourhood: the others fade
            Hm = maximum_filter1d(H, size=2 * r + 1, axis=1, mode="constant")
            np.multiply(H, fade, out=H, where=H < Hm)
        if p < M:   # at most p templates at once: the p-th largest of each frame, the others fade
            kth = np.partition(H, M - p, axis=0)[M - p:M - p + 1]
            np.multiply(H, fade, out=H, where=H < kth)
        H = _diagonal(H, c)
        H *= P
        WH = W32 @ H
        WH += eps
        np.divide(V32, WH, out=WH)
        R = W32.T @ WH
        R /= ones
        H *= R
    G = H.astype(np.float64) / norms[:, None]                                 # activations on the raw frames
    # the sources' own complex frames, as two real matrix products a channel (BLAS): np.einsum here
    # took 30 s and more a call (87% of a frames morph), the products take well under one
    Y = np.empty((X.shape[0], X.shape[1], G.shape[1]), dtype=np.complex128)
    for ch in range(X.shape[0]):
        Y[ch].real = np.ascontiguousarray(X[ch].real) @ G
        Y[ch].imag = np.ascontiguousarray(X[ch].imag) @ G
    return ac.istft(Y, sr, length, F_FFT, F_HOP)


# ── Units (concatenative) ────────────────────────────────────────────────── #

def _features(seg_mag: np.ndarray, mel: np.ndarray, f: np.ndarray) -> np.ndarray:
    """(units, 16): 12 timbre coefficients (MFCC 1-12), log level, log brightness, flatness, spread."""
    from scipy.fft import dct
    p = mel @ seg_mag                                                        # (mels, units)
    lm = np.log(p + 1e-10)
    mfcc = dct(lm, axis=0, norm="ortho")[1:13].T
    level = np.log(seg_mag.sum(axis=0) + 1e-10)[:, None]
    cen = (f[:, None] * seg_mag).sum(axis=0) / np.maximum(seg_mag.sum(axis=0), 1e-12)
    spread = np.sqrt(((f[:, None] - cen) ** 2 * seg_mag).sum(axis=0) / np.maximum(seg_mag.sum(axis=0), 1e-12))
    flat = np.exp(np.log(seg_mag + 1e-10).mean(axis=0)) / np.maximum(seg_mag.mean(axis=0), 1e-12)
    return np.hstack([mfcc, level, np.log(cen + 20)[:, None], flat[:, None], np.log(spread + 20)[:, None]])


def _unit_spectra(x: np.ndarray, starts: np.ndarray, n: int) -> np.ndarray:
    """Magnitude spectra (bins, units) of n samples from each start (mono, Hann)."""
    m = ac.mono(x)[:, 0]
    m = np.pad(m, (0, n))
    idx = starts[:, None] + np.arange(n)[None, :]
    return np.abs(np.fft.rfft(m[idx] * np.hanning(n)[None, :], axis=1)).T


def _units(target, sources, owner, sr, prefer_w, unit_ms, cut, continuity, weights, follow_unit, candidates, rng):
    import librosa
    n = max(64, ac.ms(sr, unit_ms))
    hop_t = n // 2
    if cut == "onsets":
        import audio_treat as at
        on = (at.onsets_ms(target, sr) * sr / 1000.0).astype(int)
        starts_t = np.unique(np.concatenate([[0], on]))
        ends_t = np.concatenate([starts_t[1:], [len(target)]])
        lengths = np.clip(ends_t - starts_t, ac.ms(sr, 20), ac.ms(sr, ONSET_LONGEST_MS))   # each piece lasts to the next attack
    else:
        starts_t = np.arange(0, max(1, len(target) - hop_t), hop_t)
        lengths = np.full(len(starts_t), n)
    fft_n = int(2 ** np.ceil(np.log2(n)))
    mel = librosa.filters.mel(sr=sr, n_fft=fft_n, n_mels=40, fmin=30.0, fmax=min(16000.0, sr / 2))
    f = np.fft.rfftfreq(fft_n, 1.0 / sr)

    def spectra(x, st):
        return _unit_spectra(np.pad(x, ((0, fft_n), (0, 0))), st, fft_n)

    Ft = _features(spectra(target, starts_t), mel, f)
    cand_start, cand_src, Fs = [], [], []
    step = max(1, ac.ms(sr, 10.0))
    for i, s in enumerate(sources):
        st = np.arange(0, max(1, len(s) - n), step)
        cand_start.append(st)
        cand_src.append(np.full(len(st), i))
        Fs.append(_features(spectra(s, st), mel, f))
    cand_start, cand_src, Fs = np.concatenate(cand_start), np.concatenate(cand_src), np.vstack(Fs)
    silent = Fs[:, 12] < Fs[:, 12].max() - np.log(10 ** 3)                    # 60 dB under the loudest (log magnitude)
    allf = np.vstack([Ft, Fs[~silent]])
    mu, sd = allf.mean(axis=0), allf.std(axis=0) + 1e-9
    wv = np.array([weights.get("timbre", 1.0)] * 12 + [weights.get("level", 0.5), weights.get("brightness", 1.0),
                   weights.get("noise", 0.5), weights.get("spread", 0.5)])
    wv = wv / np.sqrt(np.array([12.0] * 12 + [1.0] * 4))                      # the 12 timbre numbers count as one
    A, B = (Ft - mu) / sd * wv, (Fs - mu) / sd * wv
    owner_of = np.asarray(owner)[cand_src]
    at_samples = np.minimum(starts_t, prefer_w.shape[1] - 1)

    def cost_of(u, js):
        d = ((B[js] - A[u]) ** 2).sum(axis=1)
        return d - np.log(prefer_w[owner_of[js], at_samples[u]]) + np.where(silent[js], 1e6, 0.0)

    from scipy.spatial import cKDTree
    loud_idx = np.flatnonzero(~silent)
    K = int(min(candidates, len(loud_idx)))
    _, near = cKDTree(B[loud_idx]).query(A, k=K)
    near = loud_idx[np.atleast_2d(near).reshape(len(A), -1)]
    # Viterbi over each unit's candidates: its nearest, plus the continuation of the previous unit's
    # candidates (the next place in the same source), so staying in place is always possible
    U = len(starts_t)
    sets, costs, backs = [near[0]], [cost_of(0, near[0])], [None]
    acc = costs[0].copy()
    for u in range(1, U):
        prev = sets[-1]
        adv = int(round((starts_t[u] - starts_t[u - 1]) / step))
        follow = prev + adv
        ok = (follow < len(cand_src)) & (cand_src[np.minimum(follow, len(cand_src) - 1)] == cand_src[prev])
        js = np.unique(np.concatenate([near[u], follow[ok]]))
        c = cost_of(u, js)
        follows = (cand_src[js][None, :] == cand_src[prev][:, None]) & (js[None, :] == prev[:, None] + adv)
        same = (cand_src[js][None, :] == cand_src[prev][:, None]) & (np.abs(cand_start[js][None, :] - cand_start[prev][:, None]) < n)
        trans = np.where(follows, 0.0, continuity) + np.where(same & ~follows, 2.0 * continuity + 1.0, 0.0)
        tot = acc[:, None] + trans
        back = np.argmin(tot, axis=0)
        acc = tot[back, np.arange(len(js))] + c
        sets.append(js)
        backs.append(back)
    k = int(np.argmin(acc))
    chosen = np.zeros(U, dtype=int)
    for u in range(U - 1, -1, -1):
        chosen[u] = sets[u][k]
        if u:
            k = int(backs[u][k])
    chans = max(target.shape[1], max(s.shape[1] for s in sources))
    out = np.zeros((len(target) + int(lengths.max()) * 2, chans))
    wsum = np.zeros(len(out))
    for u in range(U):
        j = chosen[u]
        s = ac.channels(sources[cand_src[j]], chans)
        L = int(lengths[u]) + (hop_t if cut != "onsets" else int(lengths[u]) // 4)   # a little longer: overlap
        seg = s[cand_start[j]:cand_start[j] + L]
        if len(seg) < 16:
            continue
        w = np.hanning(len(seg)) if cut != "onsets" else _onset_window(len(seg), sr)
        g = seg * w[:, None]
        if follow_unit:
            tl = np.sqrt(np.mean(target[starts_t[u]:starts_t[u] + len(seg)] ** 2) + 1e-14)
            sl = np.sqrt(np.mean(seg ** 2) + 1e-14)
            g *= np.clip(tl / sl, ac.db(-30), ac.db(30))
        a = int(starts_t[u])
        out[a:a + len(g)] += g
        wsum[a:a + len(g)] += w
    from scipy.ndimage import uniform_filter1d
    ws = uniform_filter1d(wsum, max(1, n // 2), mode="nearest")
    out = out / np.maximum(ws, 1.0)[:, None]
    return out[:len(target)]


def _onset_window(n: int, sr: float) -> np.ndarray:
    """A unit cut at an onset: 2 ms in, held, the last quarter fading."""
    w = np.ones(n)
    a = min(max(2, ac.ms(sr, 2.0)), n // 4)
    d = max(2, n // 4)
    w[:a] = np.linspace(0, 1, a)
    w[-d:] = 0.5 * (1 + np.cos(np.linspace(0, np.pi, d)))
    return w


# ── The engine ───────────────────────────────────────────────────────────── #

def mosaic(target, sources, sr: float, method: str = "frames", *, prefer: Optional[Sequence] = None,
           pitches=None, follow=0.7, continuity: Optional[float] = None, polyphony: int = 5,
           repeat_ms: float = 150.0, iterations: int = 60, unit_ms: float = 80.0, cut: str = "grid",
           match: Optional[dict] = None, candidates: int = 24, rng=None) -> np.ndarray:
    """target's gesture made of the sources' matter, as long as target.
    method "frames": fused, its line in their timbre. continuity (default 7): how many consecutive
    source frames a run favours (1: any frame anywhere, chaotic; 15: long recognisable stretches);
    polyphony: source frames sounding at once (1 thin and exact, 10 thick); repeat_ms: a frame is
    not reused within so much; iterations of the learning.
    method "units": pieces. unit_ms: their length; cut "grid" (overlapping units) or "onsets" (the
    target's attacks: hits answered by hits, each piece lasting to the next attack); continuity (default 1.0): the cost of jumping to
    another place (0: the closest piece every time; 3: stays in place, longer stretches); match:
    weights {"timbre", "brightness", "level", "noise", "spread"} (default 1, 1, 0.5, 0.5, 0.5);
    candidates per unit considered.
    Both: sources a sound or a list; prefer one weight or curve per source (over the result);
    pitches: cents each source is also offered at (e.g. [-1200, -500, 700]); follow 0..1 (a curve):
    the target's level moment by moment (1) or the pieces' own (0). (frames, channels) float32."""
    if method not in METHODS:
        raise ValueError(f"mosaic: method {method!r}, one of {', '.join(METHODS)}")
    if cut not in ("grid", "onsets"):
        raise ValueError(f"mosaic: cut {cut!r}, one of grid, onsets")
    sr = ac.rate(sr)
    rng = ac.chances(rng)
    target = _f64(target)
    srcs = _list(sources)
    prefer_w = _prefer(prefer, len(srcs), len(target), sr)
    srcs, owner = _with_pitches(srcs, sr, pitches)
    if len(target) < 64 or not srcs:
        return np.zeros_like(target, dtype=np.float32)
    if method == "frames":
        y = _frames(target, srcs, owner, sr, prefer_w, 7 if continuity is None else continuity,
                    polyphony, repeat_ms, iterations, rng)
    else:
        y = _units(target, srcs, owner, sr, prefer_w, unit_ms, cut, 1.0 if continuity is None else continuity,
                   dict(match or {}), True, candidates, rng)
    y = _level_follow(y, ac.channels(target, y.shape[1]), sr, follow)
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    return (y if peak <= 0.999 else y * 0.999 / peak).astype(np.float32)
