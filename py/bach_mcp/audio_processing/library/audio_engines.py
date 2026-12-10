"""audio_engines: the sound engines (`import audio_engines as ae`). Each one is a whole instrument,
written and tested once; a recipe calls it and sets its parameters. A recipe never writes its own
granulator, morph, cross-synthesis, mosaic, resonator, texture extender or stutter.

    ae.grains(x, sr, millis, ...)            a granular cloud made of x
    ae.hold(x, sr, millis, scan)             x slowed, sped up or held still, without phasing
    ae.morph(a, b, sr, position)             a becoming b: no pitch moves, its partials dissolve into b
    ae.cross(a, b, sr, amount)               a's matter in b's colour (true envelope)
    ae.vocoder(a, b, sr, bands)              a speaking with b's band levels
    ae.mosaic(target, sources, sr, method)   target's gesture made of the sources' pieces
    ae.resonator(x, sr, model, hz)           x striking a resonant object (bell, bar, string ...)
    ae.texture(x, sr, millis)                a steady sound extended to any length, seamless
    ae.stutter(x, sr, grid_ms, ...)          slices of x repeated: rolls, retriggers, glitches
    ae.finish(x, sr, clean=, glue=, lufs=)   the end of a chain: clean, tone (one EQ), glue, level kept
    (ae.level: the worker's end of every result, loudness and the limiter, once; not for recipes)

All take numpy samples (frames, channels) or, as methods of a Sound, the Sound itself
(s.grains(8000), a.morph(b, curve)). Every number marked "a curve" may change over the result
(ac.curve, ac.lfo, ac.drift, ac.follow). The defaults are a starting point: each engine says how to
move it towards what is asked.

The engines make the sound and are always the library's: the user's plugins (allow_vst 1) never do
an engine's work. Effects (saturate, compress, eq, space, echo, modulate, crush) are audio_plugins'
verbs; ae.finish ends a chain with the user's EQ and compressor when allowed, ae.level (the worker's) with
their limiter.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

import numpy as np

import audio_core as ac
import audio_grain as _grain
import audio_morph as _morph
import audio_mosaic as _mosaic

grains = _grain.grains
hold = _grain.stretch
morph = _morph.morph
cross = _morph.cross
vocoder = _morph.vocoder
mosaic = _mosaic.mosaic


# ── Resonator ────────────────────────────────────────────────────────────── #

# frequency ratios of the modes of real objects (to their lowest mode)
MODELS = {
    "string": [float(k) for k in range(1, 25)],                                   # harmonic
    "bar":    [1.0, 2.756, 5.404, 8.933, 13.344, 18.637, 24.81, 31.87],           # a free bar (glockenspiel, vibraphone bar)
    "marimba": [1.0, 3.99, 10.65, 20.0],                                           # a tuned bar
    "bell":   [0.5, 1.0, 1.183, 1.506, 2.0, 2.514, 2.662, 3.011, 4.166, 5.433, 6.796, 8.215],   # hum, prime, tierce, quint, nominal ...
    "glass":  [1.0, 2.32, 4.25, 6.63, 9.38, 12.5],                                 # a wine glass
    "plate":  [1.0, 1.58, 2.24, 2.92, 3.16, 3.61, 4.06, 4.47, 5.0, 5.39, 5.83, 6.32, 6.71, 7.07],   # dense, inharmonic (a gong, a sheet)
    "tube":   [1.0, 3.0, 5.0, 7.0, 9.0, 11.0, 13.0],                               # closed tube: odd harmonics
    "membrane": [1.0, 1.594, 2.136, 2.296, 2.653, 2.918, 3.156, 3.501, 3.6],        # a drum head
}


def resonator(x, sr: float, model: str = "bell", hz=None, midicents=None, like=None, count: int = 16,
              decay_ms=2500.0, damping: float = 0.5, brightness: float = 0.5, detune_cents: float = 3.0,
              spread: float = 0.0, mix=1.0, method: str = "spectral", attack_ms: float = 25.0) -> np.ndarray:
    """x striking a resonant object: a bank of modes, each ringing after whatever excites it.

    What rings: `model` (string, bar, marimba, bell, glass, plate, tube, membrane: the real ratios
    of that object) on `hz` or `midicents` (its lowest mode; a list: one object per pitch, a chord);
    or `like` = a sound whose own `count` strongest partials ring (a recorded bell's metal on any
    sound). `decay_ms` (a curve): the lowest mode's ring (60 dB down); `damping` 0..1: how much
    shorter the high modes ring (0 all alike, metal; 1 the top dies fast, wood); `brightness` 0..1:
    the level of the high modes (0 dark, 1 bright); `detune_cents`: left and right a little apart
    (beating, width; 0 mono-like); `spread` 0..1: each mode moved at random by up to a quarter of the
    way to its neighbour (a less perfect object); `mix` (a curve): the ringing against x (1 only the
    ringing). The result is longer than x by the longest ring. Level: x's.

    `method`: "spectral" (default: an 8192-point FFT resonator; every mode rings at its own pitch as
    a pure, even tone, what strikes it sets its level and phase, no filter colour; smooth, rich,
    long rings) or "filters" (a bank of two-pole resonators: the ring follows every detail of x,
    rougher, more physical; short rings, wood). `attack_ms`: x's own attacks (each onset, found)
    kept as they were over the ring, so a strike stays a strike (0: only the ring, the attack
    smeared into it).

    How to move it: metal, a bell <- model "bell"/"plate", damping 0.1-0.3, decay 3000-10000;
    wood, a struck bar <- "marimba"/"bar", damping 0.8, decay 300-1200; glass <- "glass", brightness
    0.8; a drone, a sustained string <- "string", decay 8000+, x a noise or a long sound; a harmonic
    field from any noise <- midicents a chord, mix 1; a hit becoming metal <- like=<a metal sound>.
    Excite it with short sounds for strikes (each attack rings), long ones for a sustained colour."""
    from scipy.signal import lfilter
    sr = ac.rate(sr)
    x = ac.as_frames(x).astype(np.float64)
    chans = 2 if detune_cents else x.shape[1]
    x = ac.channels(x, chans) if x.shape[1] != chans else x
    n = len(x)
    if n < 2:
        return x.astype(np.float32)
    if like is not None:
        found = ac.partials(getattr(like, "samples", like), sr, count)
        freqs = [np.asarray(found["hz"], dtype=np.float64)]
        levels = [np.asarray(found["levels"], dtype=np.float64)]
        if not len(freqs[0]):
            raise ValueError("resonator: `like` has no clear partials (a noise?): give a model and a pitch")
    else:
        if model not in MODELS:
            raise ValueError(f"resonator: model {model!r}, one of {', '.join(MODELS)}")
        if midicents is not None:
            roots = 440.0 * 2.0 ** ((np.atleast_1d(np.asarray(midicents, dtype=np.float64)) - 6900.0) / 1200.0)
        elif hz is not None:
            roots = np.atleast_1d(np.asarray(hz, dtype=np.float64))
        else:
            raise ValueError("resonator: give hz or midicents (the lowest mode), or like=<a sound>")
        ratios = np.asarray(MODELS[model][:max(1, count)])
        freqs = [r * ratios for r in roots]
        tilt = (0.25 + 1.5 * (1.0 - float(np.clip(brightness, 0, 1))))           # level ~ 1 / ratio**tilt
        levels = [ratios ** -tilt for _ in roots]
    if method not in RESONATOR_METHODS:
        raise ValueError(f"resonator: method {method!r}, one of {', '.join(RESONATOR_METHODS)}")
    rng = ac.chances(None)
    longest = float(np.max(ac.values(decay_ms, n, sr, log=True)))
    total = n + ac.ms(sr, longest)
    into = np.zeros((total, chans))
    into[:n] = x
    wet = np.zeros_like(into)
    t60_curve = ac.as_curve(decay_ms)
    if method == "spectral":
        modes = []
        for fs, ls in zip(freqs, levels):
            lowest = max(float(np.min(fs)), 20.0)
            if spread:
                gaps = np.diff(np.sort(fs))
                fs = fs + rng.uniform(-1, 1, len(fs)) * float(spread) * 0.25 * np.median(gaps if len(gaps) else [fs[0]])
            modes += [(float(f), float(lv), (f / lowest) ** (-float(np.clip(damping, 0, 1)) * 0.9))
                      for f, lv in zip(fs, ls) if 20.0 < f < sr * 0.45]
        wet = _spectral_ring(into, sr, modes, decay_ms, n, detune_cents, chans)
    for fs, ls in (zip(freqs, levels) if method == "filters" else ()):
        lowest = max(float(np.min(fs)), 20.0)
        if spread:
            gaps = np.diff(np.sort(fs))
            fs = fs + rng.uniform(-1, 1, len(fs)) * float(spread) * 0.25 * np.median(gaps if len(gaps) else [fs[0]])
        for f, lv in zip(fs, ls):
            if not 20.0 < f < sr * 0.45:
                continue
            shorter = (f / lowest) ** (-float(np.clip(damping, 0, 1)) * 0.9)       # high modes ring less long
            for c in range(chans):
                fc = f * 2.0 ** ((detune_cents * (c - (chans - 1) / 2.0)) / 1200.0) if chans > 1 else f
                if t60_curve is None:
                    t60 = max(float(decay_ms) * shorter, 5.0)
                    r = 10.0 ** (-3.0 / (t60 / 1000.0 * sr))
                    w = 2.0 * np.pi * fc / sr
                    wet[:, c] += lv * lfilter([1.0 - r, 0.0, -(1.0 - r)], [1.0, -2.0 * r * np.cos(w), r * r], into[:, c])
                else:   # the ring changing over time: blocks of 256 samples, each with its own pole
                    import audio_treat as at
                    block = 256
                    t60s = np.maximum(ac.values(decay_ms, int(np.ceil(total / block)), sr / block, log=True,
                                                length=int(np.ceil(n / block))) * shorter, 5.0)
                    rr = 10.0 ** (-3.0 / (t60s / 1000.0 * sr))
                    w = 2.0 * np.pi * fc / sr
                    b = np.stack([1.0 - rr, np.zeros_like(rr), -(1.0 - rr)], axis=1)
                    a = np.stack([np.ones_like(rr), -2.0 * rr * np.cos(w), rr * rr], axis=1)
                    wet[:, c:c + 1] += lv * at._through(into[:, c:c + 1], b, a, block)
    got = float(np.sqrt(np.mean(wet[:n] ** 2)))
    want = float(np.sqrt(np.mean(x ** 2)))
    if got > 0:
        wet *= want / got
    k = np.clip(ac.values(mix, total, sr, length=n), 0.0, 1.0)[:, None]
    y = wet * k + into * (1.0 - k)
    fade = min(ac.ms(sr, 200.0), total - n)
    if fade > 0:
        y[-fade:] *= np.linspace(1.0, 0.0, fade)[:, None]
    if attack_ms and attack_ms > 0:   # the strike as it was, the ring after it
        import audio_treat as at
        y = at.keep_attacks(into, y, sr, ms=float(attack_ms), pre_ms=min(5.0, float(attack_ms)))
    return _safe(y)


RESONATOR_METHODS = ("spectral", "filters")
RING_FFT = 8192   # the spectral resonator's frame (the FFT rule: nothing heard under 4096, 8192 where possible)
RING_HOP = 1024


def _spectral_ring(into: np.ndarray, sr: float, modes, decay_ms, n: int, detune_cents: float,
                   chans: int) -> np.ndarray:
    """resonator(method="spectral"): each mode (hz, level, how much shorter it rings) a narrow peak
    of bins. Per frame, a bin's ring is the larger of what strikes it now (x's magnitude there) and
    its ring a frame ago decayed by its t60; where x strikes, x's phase; where it rings on, the phase
    advances at the mode's own frequency, so the ring is the mode's pitch, not the bin's."""
    total = len(into)
    spectra, fbins, _ = ac.stft(into, sr, RING_FFT, RING_HOP)
    count = spectra.shape[2]
    frames_sr = sr / RING_HOP
    if ac.as_curve(decay_ms) is None:
        t60 = np.full(count, max(float(decay_ms), 5.0))
    else:
        t60 = np.maximum(ac.values(decay_ms, count, frames_sr, log=True, length=max(1, int(np.ceil(n / RING_HOP)))), 5.0)
    out = np.zeros_like(spectra)
    bin_hz = fbins[1] - fbins[0]
    for c in range(min(chans, spectra.shape[0])):
        mask = np.zeros(len(fbins))
        fmode = np.zeros(len(fbins))
        shorter = np.ones(len(fbins))
        for f, lv, short in modes:
            fc = f * 2.0 ** ((detune_cents * (c - (chans - 1) / 2.0)) / 1200.0) if chans > 1 else f
            width = max(1.2 * bin_hz, fc * (2.0 ** (6.0 / 1200.0) - 1.0))   # a few bins, wider up high
            g = lv * np.exp(-0.5 * ((fbins - fc) / width) ** 2)
            take = g > mask
            mask[take], fmode[take], shorter[take] = g[take], fc, short
        live = mask > 1e-4 * max(float(mask.max()), 1e-12)
        if not live.any():
            continue
        idx = np.flatnonzero(live)
        mag = np.abs(spectra[c, idx]) * mask[idx, None]
        phase_in = np.angle(spectra[c, idx])
        step = 2.0 * np.pi * fmode[idx] * RING_HOP / sr
        ring = np.zeros(len(idx))
        phase = phase_in[:, 0].copy()
        for t in range(count):
            r = 10.0 ** (-3.0 / (t60[t] * shorter[idx] / 1000.0 * frames_sr))
            decayed = ring * r
            struck = mag[:, t] >= decayed
            phase = np.where(struck, phase_in[:, t], phase + step)
            ring = np.where(struck, mag[:, t], decayed)
            out[c, idx, t] = ring * np.exp(1j * phase)
    return ac.istft(out, sr, length=total, n_fft=RING_FFT, hop=RING_HOP)[:total].astype(np.float64)


# ── Texture ──────────────────────────────────────────────────────────────── #

def texture(x, sr: float, millis: float, segment_ms=800.0, crossfade: float = 0.5, variety: float = 0.7,
            steady: float = 0.5, start_ms: float = 0.0, end_ms: Optional[float] = None, rng=None) -> np.ndarray:
    """A steady sound (rain, wind, a room, a drone, a crowd) extended to `millis`, with no audible
    loop and no seam: pieces of x (between start_ms and end_ms) follow one another, each chosen so its
    beginning sounds like the end of the last one, joined by equal-power crossfades (tonal sources:
    lined up so the waves meet in phase), recently used places avoided.

    segment_ms (a curve): how long each piece is (200-500: busier, the source's events reshuffled;
    1000-3000: long stretches, the source's own motion kept); crossfade 0..1: the share of a piece
    spent joining (0.5 default; 0.8 very smooth, more blurred); variety 0..1: how far apart in x the
    next piece may come from (0 near where the last one ended, almost the source as it goes; 1
    anywhere); steady 0..1: the level evened out (0 the pieces' own, 1 one level throughout).
    Use it for any length a background must last. Not for gestures or hits (it reshuffles them)."""
    sr = ac.rate(sr)
    rng = ac.chances(rng)
    x = ac.as_frames(x).astype(np.float64)
    lo = ac.ms(sr, start_ms)
    hi = len(x) if end_ms is None else min(len(x), ac.ms(sr, end_ms))
    x = x[lo:hi]
    total = max(ac.ms(sr, millis), 0)
    if len(x) < ac.ms(sr, 60) or total <= 0:
        return np.zeros((total, x.shape[1] if x.ndim == 2 else 1), dtype=np.float32)
    chans = x.shape[1]
    hop = ac.ms(sr, 20.0)
    import librosa
    m = ac.mono(x)[:, 0]
    spec = np.log(librosa.feature.melspectrogram(y=m.astype(np.float32), sr=int(sr), n_fft=2048, hop_length=hop,
                                                 n_mels=32) + 1e-9)                     # (32, frames) every 20 ms
    lv = np.sqrt(np.maximum(np.convolve(m ** 2, np.ones(hop) / hop, mode="same"), 1e-20))
    out = np.zeros((total + len(x), chans))
    used = np.zeros(spec.shape[1])
    pos_out = 0
    seg0 = ac.ms(sr, float(ac.values(segment_ms, 1, 1)[0]))
    src = int(rng.integers(0, max(1, len(x) - seg0)))
    target_level = float(np.sqrt(np.mean(m ** 2)))
    last_end = None
    while pos_out < total:
        seg = max(ac.ms(sr, 60), ac.ms(sr, ac.values(segment_ms, total, sr)[min(pos_out, total - 1)]))
        seg = min(seg, len(x) - 1)
        fade = max(ac.ms(sr, 5), int(seg * float(np.clip(crossfade, 0.02, 0.95)) / 2))
        if last_end is not None:
            # the next piece: its start sounds like the last one's end, not used lately, as far as variety lets
            cand = np.arange(0, max(1, len(x) - seg), hop)
            fi = np.minimum(cand // hop, spec.shape[1] - 1)
            here = spec[:, min(last_end // hop, spec.shape[1] - 1)]
            d = np.sqrt(((spec[:, fi] - here[:, None]) ** 2).mean(axis=0))
            dist_in_x = np.abs(cand - last_end) / len(x)
            reach = 0.05 + float(np.clip(variety, 0, 1)) * 0.95
            d = d + np.where(dist_in_x > reach, 1e3, 0.0) + 2.0 * used[fi] + 0.3 * rng.random(len(cand))
            src = int(cand[int(np.argmin(d))])
            if src + fade < len(x):   # tonal joins: line the new piece up with what is sounding
                from scipy.signal import correlate
                tail = ac.mono(out[pos_out:pos_out + fade])[:, 0]
                search = ac.ms(sr, 10.0)
                a = max(0, src - search)
                seg_m = m[a:a + fade + 2 * search]
                if len(seg_m) > fade and np.any(tail):
                    c = correlate(seg_m, tail, mode="valid", method="fft")
                    src = a + int(np.argmax(c))
        piece = x[src:src + seg]
        if len(piece) < 2 * fade + 2:
            break
        t = np.linspace(0, np.pi / 2, fade)
        w = np.ones(len(piece))
        w[:fade] = np.sin(t)
        w[-fade:] = np.cos(t)
        g = piece * w[:, None]
        k = float(np.clip(steady, 0, 1))
        if k:
            pl = float(np.sqrt(np.mean(piece ** 2))) + 1e-12
            g = g * (target_level / pl) ** k
        out[pos_out:pos_out + len(g)] += g
        used *= 0.9
        used[src // hop:(src + seg) // hop] += 1.0
        last_end = src + seg - fade
        pos_out += len(piece) - fade
    y = out[:total]
    edge = min(ac.ms(sr, 20.0), total // 4)
    if edge:
        y[:edge] *= np.linspace(0, 1, edge)[:, None]
        y[-edge:] *= np.linspace(1, 0, edge)[:, None]
    return _safe(y)


# ── Stutter ──────────────────────────────────────────────────────────────── #

def stutter(x, sr: float, grid_ms=125.0, every_ms=1000.0, gate_ms=500.0, chance=1.0, offset_ms: float = 0.0,
            on: str = "grid", roll: float = 0.0, pitch_step=0.0, decay_db=0.0, reverse: float = 0.0,
            grid_jitter: float = 0.0, fade_ms: float = 3.0, rng=None) -> np.ndarray:
    """Slices of x repeated in place (a beat repeat): every `every_ms` (from offset_ms; on="onsets":
    at x's attacks instead), with `chance` 0..1, the slice of `grid_ms` that starts there is played
    again and again for `gate_ms`, replacing what x had; then x goes on. The result is as long as x.

    grid_ms (a curve): the slice (short: a buzz, 20-60 ms; a beat division: 125, 250); roll 0..1: the
    slices shrink as they repeat (a drum roll accelerating, the classic glitch riser; 1: to a quarter
    by the end); pitch_step: cents each repeat moves (−100: falling, a tape stop; +50: rising);
    decay_db: each repeat so much quieter (an echo-like fade); reverse 0..1: the chance a repeat runs
    backwards; grid_jitter 0..1: each stutter takes a slice length at random between grid_ms/4 and
    grid_ms (glitchier); fade_ms: each slice's edges (3: tight, clicks avoided; 10-20: softer).
    How to move it: a glitch fill <- every_ms 2000, gate_ms 400, grid_ms 60, roll 0.7; a stuck
    machine <- grid_ms 40, chance 0.4, grid_jitter 0.6; a tape stop <- gate_ms 600, pitch_step -150,
    roll 0.3; echoing repeats <- decay_db 3, grid_ms 250."""
    sr = ac.rate(sr)
    rng = ac.chances(rng)
    x = ac.as_frames(x).astype(np.float64)
    n = len(x)
    y = x.copy()
    if n < 32:
        return x.astype(np.float32)
    if on == "onsets":
        import audio_treat as at
        starts = (at.onsets_ms(x, sr) * sr / 1000.0).astype(int)
    elif on == "grid":
        starts = np.arange(ac.ms(sr, offset_ms), n, max(1, ac.ms(sr, float(ac.values(every_ms, 1, 1)[0]))))
        if ac.is_curve(every_ms):
            pos, starts = ac.ms(sr, offset_ms), []
            ev = ac.values(every_ms, n, sr)
            while pos < n:
                starts.append(pos)
                pos += max(ac.ms(sr, 10.0), ac.ms(sr, ev[pos]))
            starts = np.asarray(starts)
    else:
        raise ValueError(f"stutter: on {on!r}, one of grid, onsets")
    fade = max(1, ac.ms(sr, fade_ms))
    for s0 in starts:
        if rng.random() >= float(ac.values(chance, n, sr)[min(s0, n - 1)]):
            continue
        g_ms = float(ac.values(grid_ms, n, sr)[min(s0, n - 1)])
        if grid_jitter:
            g_ms = g_ms * (1.0 - 0.75 * float(grid_jitter) * rng.random())
        gate = ac.ms(sr, float(ac.values(gate_ms, n, sr)[min(s0, n - 1)]))
        end = min(n, s0 + gate)
        pos, k = s0, 0
        cents = 0.0
        while pos < end:
            frac = (pos - s0) / max(1, gate)
            size = max(2 * fade + 8, ac.ms(sr, g_ms * (1.0 - 0.75 * float(roll) * frac)))
            piece = x[s0:s0 + size]
            if len(piece) < 2 * fade + 4:
                break
            if cents:
                ratio = 2.0 ** (cents / 1200.0)
                piece = _grain._read(x, float(s0), len(piece), ratio)
            if rng.random() < reverse:
                piece = piece[::-1]
            w = np.ones(len(piece))
            if k:                                    # the first slice is x itself going on: no fade in
                w[:fade] = np.linspace(0, 1, fade)
            w[-fade:] = np.linspace(1, 0, fade)
            seg = piece * w[:, None] * ac.db(-float(ac.values(decay_db, n, sr)[min(s0, n - 1)]) * k)
            m = min(len(seg), n - pos)
            y[pos:pos + m] = seg[:m]
            pos += len(seg)
            k += 1
            cents += float(ac.values(pitch_step, n, sr)[min(s0, n - 1)])
        if end < n:   # x comes back
            back = min(fade, n - end)
            y[end:end + back] = x[end:end + back] * np.linspace(0, 1, back)[:, None]
    return _safe(y)


# ── Finish ───────────────────────────────────────────────────────────────── #

# ── Motion ─────────────────────────────────────────────────────────────── #
# A source moving around the listener. Side (pan) and distance are one path: the listener at the
# centre, the source at an angle (pan -1..1 = -90..90 degrees) and a range (distance 0..1 = 1..41 m).
# The direct sound comes late by its range (doppler: a variable delay read with cubic interpolation,
# its pitch bent by its speed), loses level and highs with distance, narrows, and is panned; the
# room is fed by a send that grows with distance and is not panned (the room is around the listener,
# not at the source). The path is smoothed so that its corners bend the pitch gradually.

NEAR_M, FAR_M = 1.0, 41.0
SOUND_MPS = 343.0


def _cubic_read(x: np.ndarray, at_: np.ndarray) -> np.ndarray:
    """x (n, channels) read at fractional sample positions (Catmull-Rom)."""
    n = len(x)
    i = np.floor(at_).astype(np.int64)
    f = (at_ - i)[:, None]
    p = [x[np.clip(i + k, 0, n - 1)] for k in (-1, 0, 1, 2)]
    out = p[1] + 0.5 * f * (p[2] - p[0] + f * (2.0 * p[0] - 5.0 * p[1] + 4.0 * p[2] - p[3]
                                              + f * (3.0 * (p[1] - p[2]) + p[3] - p[0])))
    out[(at_ < 0) | (at_ > n - 1)] = 0.0
    return out


def move(x, sr: float, pan=0.0, distance=0.3, doppler: float = 0.5, room_ms: float = 1400.0, rng=None) -> np.ndarray:
    """x travelling: pan (-1 left .. 1 right) and distance (0 close .. 1 far) together, each a number
    or a curve. A pass-by: pan [[0, -1], [1, 1]], distance [[0, 0.8], [0.5, 0.05], [1, 0.8]];
    coming from far away: distance [[0, 1], [1, 0.1]]. Distance: quieter, darker, narrower, more of
    the room; doppler 0..1: the pitch bent by its speed toward or away from you (1 as in air: a car
    passing at speed drops about a tone). The path is smoothed (no jumps in pitch at its
    breakpoints). One room, not panned. Stereo, longer by the room's tail; a sound of more channels
    travels across all of them in order (-1 the first, 1 the last) and keeps them."""
    import audio_treat as at
    from scipy.ndimage import gaussian_filter1d
    x = np.asarray(ac.as_frames(x), dtype=np.float32)
    count = max(2, x.shape[1])   # more than two channels: it travels across all of them, in order
    x = ac.channels(x, count)
    n = len(x)
    if n < 4:
        return x.copy()
    m = int(np.ceil(n / sr * 1000.0)) + 1
    p = np.clip(ac.values(pan, m, 1000.0), -1.0, 1.0)
    d = np.clip(ac.values(distance, m, 1000.0), 0.0, 1.0)
    if np.ptp(p) > 0:
        p = gaussian_filter1d(p, 50.0, mode="nearest")
    if np.ptp(d) > 0:
        d = gaussian_filter1d(d, max(60.0, 0.02 * m), mode="nearest")
    at_ms = np.arange(m, dtype=np.float64)
    t_ms = np.arange(n) * 1000.0 / sr
    ranged = NEAR_M + (FAR_M - NEAR_M) * d
    if doppler > 0 and np.ptp(ranged) > 0:   # each sample heard as it left the source range/c earlier
        late = float(np.clip(doppler, 0.0, 1.0)) * (ranged - ranged.min()) / SOUND_MPS * sr
        direct = _cubic_read(x.astype(np.float64), np.arange(n) - np.interp(t_ms, at_ms, late))
    else:
        direct = x.astype(np.float64)
    dd = np.interp(t_ms, at_ms, d)[:, None]
    loss = 10.0 ** (-14.0 * dd / 20.0)
    share = 0.03 + 0.62 * dd
    fed = direct * share * loss
    room = at.room(fed.astype(np.float32), sr, room_ms, size=0.6, damping=0.4, predelay_ms=8.0, early=0.6, wet=1.0,
                   rng=rng).astype(np.float64)
    near = direct * (1.0 - share) * loss
    near = at.filter(near, sr, "lowpass", 18000.0 * (2200.0 / 18000.0) ** d, q=0.5).astype(np.float64)
    if count > 2:   # the direct sound one point travelling over the channels (the room by pairs, all around)
        near = at.pan(near.mean(axis=1, keepdims=True).astype(np.float32), p, sr=sr, channels=count)
    else:
        mid, side = (near[:, :1] + near[:, 1:]) / 2.0, (near[:, :1] - near[:, 1:]) / 2.0 * (1.0 - 0.8 * dd)
        near = at.pan(np.concatenate([mid + side, mid - side], axis=1).astype(np.float32), p, sr=sr)
    out = np.zeros((max(len(room), n), count), dtype=np.float64)
    out[:len(room)] += room
    out[:n] += near
    return at._peak_safe(out)


AUDIT_STAGE = None   # the listen test's effect audit: finish asks it before each step (effect_audit.stage)
LIMIT_DB = 6.0   # level: the most its limiter presses the peaks to reach the loudness
FINISH_ORDER = ("clean", "tone", "glue", "level")


def _peak_levels_db(x: np.ndarray, sr: float, frame_ms: float = 10.0) -> np.ndarray:
    """The peak of every frame_ms, in dBFS, only where x sounds (within 50 dB of its loudest)."""
    n = max(1, int(sr * frame_ms / 1000.0))
    a = np.abs(x).max(axis=1)
    frames = a[:len(a) // n * n].reshape(-1, n).max(axis=1) if len(a) >= n else a[:1]
    db = 20.0 * np.log10(np.maximum(frames, 1e-9))
    return db[db > db.max() - 50.0]


def _mud_hz(x: np.ndarray, sr: float, low: float = 150.0, high: float = 600.0) -> float:
    """Where x's own low-mid build-up is: its loudest region between low and high Hz, against a
    straight line through its spectrum (in dB over log frequency)."""
    mono = x.mean(axis=1)
    n = 8192
    if len(mono) < n:
        mono = np.pad(mono, (0, n - len(mono)))
    hops = range(0, len(mono) - n + 1, max(n, (len(mono) - n) // 32 or n))
    power = np.mean([np.abs(np.fft.rfft(mono[i:i + n] * np.hanning(n))) ** 2 for i in hops], axis=0)
    f = np.fft.rfftfreq(n, 1.0 / sr)
    band = (f >= 60.0) & (f <= 8000.0)
    lf, db = np.log2(f[band]), 10.0 * np.log10(power[band] + 1e-20)
    line = np.polyval(np.polyfit(lf, db, 1), lf)
    inside = (f[band] >= low) & (f[band] <= high)
    excess = (db - line)[inside]
    k = max(5, len(excess) // 20)
    excess = np.convolve(excess, np.ones(k) / k, mode="same")
    return float(f[band][inside][int(np.argmax(excess))])


def _on(step: str) -> bool:
    return AUDIT_STAGE is None or AUDIT_STAGE(step)


def _plugin(step: str, y: np.ndarray, sr: float, **amounts) -> Optional[np.ndarray]:
    """The step by the user's preferred plugin for it (allow_vst 1, audio_plugins.finish_step), else None."""
    try:
        import audio_plugins
    except ImportError:
        return None
    if not audio_plugins.ALLOWED:
        return None
    return audio_plugins.finish_step(step, y, sr, **amounts)


FINISHED = [0]   # how many times finish ran: a mix that ran none gets it from the canvas (Canvas.finish)
MIX_FINISH = {"glue": 0.2}   # what a mix is finished with when its recipe says nothing (canvas.finish(...) does)


def finish(x, sr: float, clean: float = 0.3, bright: float = 0.0, body: float = 0.0, mud: float = 0.0,
           glue: float = 0.0, lufs: Optional[float] = None, ceiling_db: float = -1.0) -> np.ndarray:
    """The end of a chain (a layer's, or the mix's), always in this order:

        clean   0..1   rumble and offset out: a highpass from 20 Hz (0) to 120 Hz (1)
        bright -1..1   a high shelf at 5 kHz, +-8 dB (negative: darker)
        body   -1..1   a low shelf at 180 Hz, +-6 dB (negative: thinner)
        mud     0..1   up to 6 dB out of the sound's OWN low-mid build-up (found between 150 and 600 Hz)
        glue    0..1   compression, its threshold 3 + 12 glue dB under the sound's own loudest peaks,
                       ratio 1.5 + 3.5 glue (glue 0.3: ~2 dB pressed, 0.5: ~6, 1: ~12), its level kept
        lufs           the integrated loudness to end at (None: as loud as it came)
        ceiling_db     no peak over it (turned down, not limited)

    The four tone steps are one equaliser (one pass of the user's EQ with allow_vst 1), measured on the
    sound as it comes; then the glue (the user's compressor). 0 skips a step, so finish(x, sr) only
    cleans. No limiter: the worker brings every result to its loudness at the very end (level, the
    user's limiter), once. Drive, space and width are effects of the chain before it (ap.saturate,
    ap.space, at.widen). None of its amounts takes a curve."""
    import audio_treat as at
    FINISHED[0] += 1
    x = at._f32(x)
    if len(x) < 64 or not np.any(x):
        return x.copy()
    before = at.loudness(x, sr)
    y = x
    bands: List[Dict[str, Any]] = []   # in the user's EQ's words (Pro-Q's): one pass for all of them
    if clean > 0 and _on("clean"):
        bands.append({"shape": "Low Cut", "frequency": 20.0 * 6.0 ** float(np.clip(clean, 0, 1)), "slope": "24 dB/oct"})
    if bright and _on("bright"):
        bands.append({"shape": "High Shelf", "frequency": 5000.0, "gain": 8.0 * float(np.clip(bright, -1, 1)), "q": 0.7})
    if body and _on("body"):
        bands.append({"shape": "Low Shelf", "frequency": 180.0, "gain": 6.0 * float(np.clip(body, -1, 1)), "q": 0.7})
    if mud > 0 and _on("mud"):
        bands.append({"shape": "Bell", "frequency": _mud_hz(y, sr), "gain": -6.0 * float(np.clip(mud, 0, 1)), "q": 1.2})
    if bands:
        got = _plugin("eq", y, sr, bands=bands)
        if got is None:
            kinds = {"Low Cut": "highpass", "High Shelf": "highshelf", "Low Shelf": "lowshelf", "Bell": "peak"}
            for b in bands:
                if b["shape"] == "Low Cut":
                    y = at.filter(y, sr, "highpass", b["frequency"], order=4)
                else:
                    y = at.filter(y, sr, kinds[b["shape"]], b["frequency"], q=b["q"], gain_db=b["gain"])
        else:
            y = got
    if glue > 0 and _on("glue"):
        g = float(np.clip(glue, 0, 1))
        threshold = float(_peak_levels_db(y, sr).max()) - (3.0 + 12.0 * g)   # under its own loudest peak
        got = _plugin("glue", y, sr, threshold_db=threshold, ratio=1.5 + 3.5 * g)
        y = got if got is not None else at.compress(y, sr, threshold_db=threshold, ratio=1.5 + 3.5 * g,
                                                    attack_ms=10.0, release_ms=150.0, knee_db=6.0)
    have = at.loudness(y, sr)
    want = before if lufs is None else float(lufs)
    if have > -119.0 and np.isfinite(want) and _on("level"):
        y = (y * 10.0 ** ((want - have) / 20.0)).astype(np.float32)
    ceiling = 10.0 ** (float(ceiling_db) / 20.0)
    peak = float(np.max(np.abs(y)))
    return (y if peak <= ceiling else y * ceiling / peak).astype(np.float32)


def level(x, sr: float, lufs: float = -16.0, ceiling_db: float = -1.0, most_db: float = LIMIT_DB) -> np.ndarray:
    """x at an integrated loudness, through a limiter (the user's with allow_vst 1) that never presses
    its peaks more than most_db: a louder target is not reached. No peak over ceiling_db. What the
    worker does to every result, once, at its very end."""
    import audio_treat as at
    x = at._f32(x)
    if len(x) < 64 or not np.any(x):
        return x.copy()
    ceiling = 10.0 ** (float(ceiling_db) / 20.0)

    def limited(gain: float) -> np.ndarray:
        y = (x * 10.0 ** (gain / 20.0)).astype(np.float32)
        got = _plugin("limit", y, sr, ceiling_db=float(ceiling_db))
        y = got if got is not None else at.compress(y, sr, threshold_db=float(ceiling_db) - 0.5, ratio=30.0,
                                                    attack_ms=1.0, release_ms=80.0, knee_db=1.0, makeup_db=0.0)
        peak = float(np.max(np.abs(y)))
        return (y if peak <= ceiling else y * ceiling / peak).astype(np.float32)

    have = at.loudness(x, sr)
    if not (have > -119.0 and np.isfinite(lufs)):
        return limited(0.0)
    most = float(ceiling_db) + float(most_db) - 20.0 * np.log10(max(float(np.max(np.abs(x))), 1e-9))
    gain = min(float(lufs) - have, most)
    y = limited(gain)
    miss = float(lufs) - at.loudness(y, sr)   # pressing the peaks took some loudness: once more, as much louder
    if miss > 0.5 and gain < most:
        again = limited(min(gain + miss, most))
        if at.loudness(again, sr) > float(lufs) - miss:   # a very peaky sound can come out quieter: the louder kept
            y = again
    return y


def _safe(y: np.ndarray) -> np.ndarray:
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    return (y if peak <= 0.999 else y * 0.999 / peak).astype(np.float32)


__all__ = ["grains", "hold", "morph", "cross", "vocoder", "mosaic", "resonator", "texture", "stutter", "move", "finish", "MODELS", "FINISH_ORDER", "RESONATOR_METHODS"]
