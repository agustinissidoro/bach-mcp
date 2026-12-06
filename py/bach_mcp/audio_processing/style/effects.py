"""Effects in two separate sets, so a method never gets the exact tools the answer was made with:

- TOOLS: what a method may use, each tool(x, sr, s) with one strength s in 0..1 (0: untouched),
  built on the library (audio_treat, audio_engines; pedalboard only for a chorus and a codec), in a
  fixed chain order. FAMILY names what each tool is. (Until 2026-12-04 they were pedalboard's: its
  Freeverb rang, its distortion aliased; the atlas was measured again then.)
- render_chain(x, sr, chain): the bench's hidden chains, written with audio_treat (another
  compressor, another distortion, another room...), as a list of [kind, {params}].

Both keep the length of x and its level (rms of the sound, as level_like); apply_tools(tail=True)
keeps the tails of rooms, echoes and rings (process() does)."""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from . import profile as _profile  # noqa: F401  (sys.path for the library comes with the package)
import audio_treat as at

Chain = List[List[Any]]   # [[kind, {params}], ...]


# ── level and length ── #

def active_rms(x: np.ndarray) -> float:
    """The rms of the sound itself: frames within 50 dB of the loudest (silence around it does not count)."""
    x = np.asarray(x, np.float32)
    m = x.astype(np.float64) ** 2 if x.ndim == 1 else np.mean(x.astype(np.float64) ** 2, axis=1)
    hop = 512
    n = len(m) // hop
    if n < 1:
        return float(np.sqrt(np.mean(m))) if len(m) else 0.0
    frames = m[: n * hop].reshape(n, hop).mean(axis=1)
    on = frames > frames.max() * 10 ** (-50 / 10)
    return float(np.sqrt(frames[on].mean())) if on.any() else 0.0


def level_like(y: np.ndarray, rms: float, ceiling: float = 0.99) -> np.ndarray:
    """y at the given active rms, then lowered if its peak passes the ceiling."""
    y = np.nan_to_num(np.asarray(y, np.float32))
    r = active_rms(y)
    if r > 0 and rms > 0:
        y = y * (rms / r)
    pk = float(np.max(np.abs(y))) if len(y) else 0.0
    return (y * (ceiling / pk) if pk > ceiling else y).astype(np.float32)


def fit_length(y: np.ndarray, n: int, channels: int = 2) -> np.ndarray:
    y = np.asarray(y, np.float32)
    if y.ndim == 1:
        y = y[:, None]
    if y.shape[1] != channels:
        y = np.repeat(y[:, :1], channels, axis=1) if y.shape[1] == 1 else y[:, :channels]
    return y[:n] if len(y) >= n else np.pad(y, ((0, n - len(y)), (0, 0)))


# ── the method's tools ── #

def _lerp(a: float, b: float, t: float, log: bool = False) -> float:
    return math.exp(math.log(a) + (math.log(b) - math.log(a)) * t) if log else a + (b - a) * t


def _pb(x: np.ndarray, sr: float, *plugins) -> np.ndarray:
    """pedalboard only for what the library has not (a chorus, a codec), through at.fx."""
    return at.fx(np.ascontiguousarray(x, dtype=np.float32), sr, *plugins)


def _hiss(x, sr, s):
    from scipy.signal import lfilter
    rng = np.random.default_rng(12345)
    n = rng.standard_normal(x.shape).astype(np.float32)
    n = lfilter([1, -0.6], [1], n, axis=0)                        # tilted up: tape, not white
    level = active_rms(x) * 10 ** (_lerp(-72, -24, s) / 20)
    return x + n / max(float(np.sqrt(np.mean(n ** 2))), 1e-9) * level


def _room_rng() -> np.random.Generator:
    """The rooms' fine detail from a fixed seed: a tool is the same room every time (the fit compares
    renders, process() renders again from what it kept)."""
    return np.random.default_rng(1234)


def _tools() -> Dict[str, Any]:
    """The tools on the library (audio_treat, audio_engines), the ones a recipe's own calls use: the same
    filters, compressor, distortion (oversampled), rooms and delays, so process() sounds as the library
    does. Each gets the sound at -6 dB peak (apply_tools), so a threshold is under the sound's own peak."""
    import pedalboard as pb
    import audio_engines as ae
    L = _lerp
    return {   # the order is the chain order
        "highpass":    lambda x, sr, s: at.filter(x, sr, "highpass", L(20, 1200, s, True)),
        "lowpass":     lambda x, sr, s: at.filter(x, sr, "lowpass", L(18000, 500, s, True)),
        "ladder lp":   lambda x, sr, s: at.distort(at.filter(x, sr, "lowpass", L(16000, 300, s, True), q=0.707 + 3.3 * s,
                                                             order=4), sr, 9.0 * s, "tube"),
        "pitch down":  lambda x, sr, s: at.pitch(x, sr, -1200.0 * s),
        "transient":   lambda x, sr, s: at.transients(x, sr, attack_db=12.0 * s),
        "gate":        lambda x, sr, s: at.transients(x, sr, attack_db=0.0, sustain_db=-30.0 * s),
        "compress":    lambda x, sr, s: at.compress(x, sr, L(-6, -45, s), 8.0, 1.0, 80.0),
        "squash slow": lambda x, sr, s: at.compress(x, sr, L(-6, -45, s), 10.0, 30.0, 400.0),
        "drive":       lambda x, sr, s: at.distort(x, sr, 36.0 * s, "soft"),
        "clip":        lambda x, sr, s: at.distort(x, sr, 36.0 * s, "hard"),
        "bitcrush":    lambda x, sr, s: at.crush(x, sr, bits=L(16, 3, s)),
        "resample":    lambda x, sr, s: at.filter(x, sr, "lowpass", min(0.45 * L(44100, 3000, s, True), 0.45 * sr), order=8),
        "decimate":    lambda x, sr, s: at.crush(x, sr, bits=24.0, rate_hz=L(sr, 2000, s, True)),
        "mp3":         lambda x, sr, s: _pb(x, sr, pb.MP3Compressor(L(0, 9.5, s))),
        "tremolo":     lambda x, sr, s: at.tremolo(x, sr, 6.0, 0.9 * s),
        "tremolo slow": lambda x, sr, s: at.tremolo(x, sr, 2.5, 0.9 * s),
        "chorus":      lambda x, sr, s: _pb(x, sr, pb.Chorus(1.5, s, 7, 0.3, s)),
        "combs metal": lambda x, sr, s: ae.resonator(x, sr, "string", hz=380.0, decay_ms=L(40, 360, s, True), damping=0.0,
                                                     brightness=0.7, detune_cents=0.0, mix=0.7 * s),
        "slapback":    lambda x, sr, s: at.delay(x, sr, 80.0, 0.3, 0.7 * s),
        "delay":       lambda x, sr, s: at.delay(x, sr, 250.0, 0.4, 0.6 * s),
        "reverb":      lambda x, sr, s: at.room(x, sr, decay_ms=1200.0, size=0.4, damping=0.6, wet=0.6 * s, rng=_room_rng()),
        "reverb big":  lambda x, sr, s: at.room(x, sr, decay_ms=3500.0, size=0.92, damping=0.3, wet=0.75 * s,
                                                rng=_room_rng()),
        "narrow":      lambda x, sr, s: at.width(x, 1.0 - s, sr),
        "width":       lambda x, sr, s: at.widen(x, sr, s),
        "hiss":        _hiss,
    }


TOOLS: Dict[str, Any] = _tools()

# What each tool is, and what its amount 0..1 spans, in a sound designer's words (what a model reads to
# write a process with them).
TOOL_NOTES: Dict[str, str] = {
    "highpass": "low cut, 12 dB/oct: cutoff 20 Hz (0) to 1.2 kHz (1)",
    "lowpass": "high cut, 12 dB/oct: cutoff 18 kHz (0) to 500 Hz (1)",
    "ladder lp": "steep resonant low cut of the highs (24 dB/oct, a synth filter): cutoff 16 kHz to 300 Hz, resonance rising with it",
    "pitch down": "pitch shift down, 0 to 12 semitones (only when the words ask for another pitch)",
    "transient": "attacks made louder: punch, click, up to +12 dB on onsets",
    "gate": "tails and room pushed down, 0 to -30 dB (a transient shaper's sustain): chopped, dry",
    "compress": "fast compression 8:1, threshold from the peak to 39 dB under it: dense, even, sustained",
    "squash slow": "slow compression 10:1 (30 ms attack, 400 ms release), threshold from the peak to 39 dB under it: attacks pass, then it pumps",
    "drive": "saturation, 0 to 36 dB of drive: warm to fuzzy",
    "clip": "hard clipping after 0 to 36 dB of gain: harsh, flat-topped",
    "bitcrush": "bit depth 16 to 3 bits: quantisation grain and noise",
    "resample": "a lower sample rate, 44.1 kHz to 3 kHz, filtered: dull, band-limited",
    "decimate": "sample and hold, 44.1 kHz to 2 kHz, no filter: the metallic aliasing of a cheap sampler",
    "mp3": "codec artefacts, quality 0 to 9.5: swirly, band-limited",
    "tremolo": "level wobble at 6 Hz, depth 0 to 90 %",
    "tremolo slow": "level wobble at 2.5 Hz, depth 0 to 90 %",
    "chorus": "chorus, depth and mix 0 to 1: shimmer, slight detune, wider",
    "combs metal": "a string resonator ringing at 380 Hz (40 to 360 ms, mix up to 70 %): metallic, tube-like",
    "slapback": "one 80 ms echo, mix 0 to 70 %",
    "delay": "250 ms echoes with feedback, mix 0 to 60 %",
    "reverb": "a medium room (1.2 s), wet 0 to 60 %",
    "reverb big": "a big hall (3.5 s), wet 0 to 75 %: far away",
    "narrow": "stereo width down to mono (1: mono)",
    "width": "wider stereo, width made from the middle (low end kept centred)",
    "hiss": "tape-like noise added, -72 dB to -24 dB under the sound",
}
ORDER = list(TOOLS)
# Tools a method reaches for only when asked: they change what the sound is, not how it is treated.
ASKED_ONLY = {"pitch down"}

FAMILY = {   # what kind of processing each is, for comparing a method's choice with a hidden chain
    "highpass": "filter", "lowpass": "filter", "ladder lp": "filter", "eq": "eq", "pitch down": "pitch",
    "transient": "dynamics", "gate": "dynamics", "compress": "dynamics", "squash slow": "dynamics",
    "drive": "distortion", "clip": "distortion", "bitcrush": "digital", "resample": "digital", "decimate": "digital", "mp3": "digital",
    "tremolo": "modulation", "tremolo slow": "modulation", "chorus": "modulation", "combs metal": "resonance", "slapback": "echo",
    "delay": "echo", "reverb": "space", "reverb big": "space", "narrow": "stereo", "width": "stereo",
    "hiss": "noise",
    # the hidden chains' kinds
    "bandpass": "filter", "lowshelf": "eq", "highshelf": "eq", "peak": "eq",
    "distort": "distortion", "crush": "digital", "room": "space", "ring": "resonance", "resonate": "resonance",
    "transients": "dynamics", "mono": "stereo", "pitch": "pitch",
}


TAIL_MAX_S = 8.0       # apply_tools(tail=True): a tail is kept up to so long after the sound
TAIL_FLOOR_DB = -80.0  # ... and cut where it falls this far under the peak, with a fade
TAIL_FADE_MS = 50.0


def apply_tools(x: np.ndarray, sr: float, names: Sequence[str], strengths: Sequence[float],
                eq_db: Optional[np.ndarray] = None, rms: Optional[float] = None, tail: bool = False) -> np.ndarray:
    """x through the named tools at their strengths (in ORDER, whatever order they are given in), then
    the colour EQ eq_db (dB per profile colour band), then at rms (x's own by default). tail: what a room,
    an echo or a ring adds after the sound is kept (up to TAIL_MAX_S, faded where it falls silent);
    otherwise the result is x's length (what the fit and the atlas measure)."""
    n = len(x)
    most = n + int(TAIL_MAX_S * sr) if tail else n
    rms = active_rms(x) if rms is None else rms
    y = np.asarray(x, np.float32)
    pairs = sorted(((ORDER.index(nm), nm, float(s)) for nm, s in zip(names, strengths)), key=lambda t: t[0])
    for _, nm, s in pairs:
        if s > 0.01:
            # every tool sees the sound at -6 dB peak: thresholds, drive and bits act on the sound, not on
            # how loud the file happened to be
            pk = float(np.max(np.abs(y))) or 1.0
            got = TOOLS[nm](y * (0.5 / pk), sr, min(max(s, 0.0), 1.0))
            y = fit_length(got, min(max(len(got), len(y)), most) if tail else n, y.shape[1]) * (pk / 0.5)
    if eq_db is not None and np.any(np.abs(eq_db) > 0.05):
        y = apply_eq(y, sr, eq_db)
    if tail and len(y) > n:
        y = _tail_cut(y, n, sr)
    return level_like(y, rms)


def _tail_cut(y: np.ndarray, n: int, sr: float) -> np.ndarray:
    """y after its first n frames cut where it falls TAIL_FLOOR_DB under its peak, faded out there."""
    level = np.abs(y).max(axis=1)
    floor = float(level.max()) * 10 ** (TAIL_FLOOR_DB / 20)
    loud = np.flatnonzero(level[n:] > floor)
    end = n + (int(loud[-1]) + 1 if len(loud) else 0)
    y = y[:end].copy()
    fade = min(int(TAIL_FADE_MS * sr / 1000), end - n)
    if fade > 1:
        y[end - fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    return y


def apply_eq(x: np.ndarray, sr: float, band_db: np.ndarray, n_fft: int = 4096) -> np.ndarray:
    """A linear-phase-ish EQ by STFT: gains in dB at the profile's colour bands (interpolated on log
    frequency, held past the ends), clipped to +-18 dB."""
    centres = _profile.COLOUR_CENTRES
    hop = n_fft // 4
    win = np.hanning(n_fft).astype(np.float32)
    f = np.fft.rfftfreq(n_fft, 1.0 / sr)
    g_db = np.interp(np.log2(np.maximum(f, 1.0)), np.log2(centres), np.clip(band_db, -18, 18))
    g = (10 ** (g_db / 20)).astype(np.float32)
    x = np.asarray(x, np.float32)
    xp = np.concatenate([np.zeros((n_fft, x.shape[1]), np.float32), x, np.zeros((n_fft, x.shape[1]), np.float32)])
    out = np.zeros_like(xp)
    norm = np.zeros(len(xp), np.float32)
    for s in range(0, len(xp) - n_fft + 1, hop):
        seg = xp[s:s + n_fft] * win[:, None]
        out[s:s + n_fft] += np.fft.irfft(np.fft.rfft(seg, axis=0) * g[:, None], n=n_fft, axis=0) * win[:, None]
        norm[s:s + n_fft] += win ** 2
    return (out / np.maximum(norm, 1e-6)[:, None])[n_fft:n_fft + len(x)]


# ── the hidden chains (the bench's answers), written with audio_treat ── #

def _gate(x, sr, threshold_db=-40.0, release_ms=60.0):
    import pedalboard as pb
    return _pb(x, sr, pb.NoiseGate(threshold_db, 12.0, 0.5, release_ms))


def _add_hiss(x, sr, level_db=-40.0, seed=7):
    rng = np.random.default_rng(seed)
    n = rng.standard_normal(x.shape).astype(np.float32)
    n = at.filter(n, sr, "highpass", 400.0)                         # hiss, a bit of hum-free tape
    return x + n / max(float(np.sqrt(np.mean(n ** 2))), 1e-9) * active_rms(x) * 10 ** (level_db / 20)


def _one(x: np.ndarray, sr: float, kind: str, p: Dict[str, Any]) -> np.ndarray:
    import pedalboard as pb
    if kind in ("lowpass", "highpass"):
        return at.filter(x, sr, kind, p["hz"], p.get("q", 0.707))
    if kind == "bandpass":
        return at.filter(at.filter(x, sr, "highpass", p["low"], 0.707), sr, "lowpass", p["high"], 0.707)
    if kind in ("lowshelf", "highshelf", "peak"):
        return at.filter(x, sr, kind, p["hz"], p.get("q", 0.707), p["gain_db"])
    if kind == "compress":
        return at.compress(x, sr, p["threshold_db"], p["ratio"], p.get("attack_ms", 5.0), p.get("release_ms", 120.0))
    if kind == "distort":
        return at.distort(x, sr, p["drive_db"], p.get("kind", "soft"))
    if kind == "crush":
        return at.crush(x, sr, p["bits"], p.get("rate_hz"))
    if kind == "room":
        return at.room(x, sr, p["decay_ms"], p.get("size", 0.5), p.get("damping", 0.5), p.get("predelay_ms", 12.0),
                       wet=p.get("wet", 0.3), rng=np.random.default_rng(p.get("seed", 3)))
    if kind == "delay":
        return at.delay(x, sr, p["ms"], p.get("feedback", 0.3), p.get("mix", 0.35))
    if kind == "tremolo":
        return at.tremolo(x, sr, p["hz"], p["depth"])
    if kind == "ring":
        return at.ring(x, sr, p["carrier"], p.get("mix", 1.0))
    if kind == "resonate":
        return at.resonate(x, sr, hz=p["hz"], decay_ms=p.get("decay_ms", 1500.0), mix=p.get("mix", 0.5))
    if kind == "transients":
        return at.transients(x, sr, p.get("attack_db", 6.0), p.get("sustain_db", 0.0))
    if kind == "gate":
        return _gate(x, sr, p.get("threshold_db", -40.0), p.get("release_ms", 60.0))
    if kind == "hiss":
        return _add_hiss(x, sr, p.get("level_db", -40.0), p.get("seed", 7))
    if kind == "mono":
        return np.repeat(x.mean(axis=1, keepdims=True), x.shape[1], axis=1)
    if kind == "width":
        return at.width(x, p["amount"], sr)
    if kind == "pitch":
        return at.pitch(x, sr, p["cents"])
    if kind == "mp3":
        return _pb(x, sr, pb.MP3Compressor(p.get("vbr", 8.0)))
    raise ValueError(f"unknown hidden effect {kind!r}")


def render_chain(x: np.ndarray, sr: float, chain: Chain, rms: Optional[float] = None) -> np.ndarray:
    """x through a hidden chain, at x's length and active rms (or rms)."""
    n, chans = len(x), np.asarray(x).shape[1]
    rms = active_rms(x) if rms is None else rms
    y = np.asarray(x, np.float32)
    for kind, p in chain:
        y = fit_length(np.asarray(_one(y, sr, kind, p), np.float32), n, chans)
    return level_like(y, rms)


def families(chain_or_names) -> List[str]:
    out = []
    for item in chain_or_names:
        kind = item[0] if isinstance(item, (list, tuple)) else item
        fam = FAMILY.get(kind, kind)
        if fam not in out:
            out.append(fam)
    return out
