"""mirror: bachmcp.database's analysis in Python, with no core binary. A sound (numpy samples) gets the
same units and descriptors the core gives it (sources/bachmcp.database/source/core: frames.cpp,
levels.cpp, texture.cpp, loudness.cpp, layers.cpp, models.cpp), written into a SQLite file with the
core's schema (store.cpp), so audio_corpus.Corpus reads it as it reads a database made in Max.

    from bach_mcp.audio_processing import mirror
    s = mirror.settings_of(db)                    # a database's own settings (to analyse as it was)
    units = mirror.analyse(x, sr, s)              # [{"level", "parent", "start_ms", "end_ms", "values", ...}]
    with mirror.MirrorDatabase(path, s) as m:     # a .db of references, read by audio_corpus.Corpus
        m.update([(wav_path, x, sr, hash), ...])  # only new or changed sounds analysed; unlisted ones removed

What it is made of:
  frames    librosa's descriptors as the core ported them (in double precision, as the core): the STFT,
            RMS, ZCR, centroid, bandwidth, rolloff, flatness, onset strength and onsets, MFCC and
            deltas, chroma with its tuning, HPSS energy; and the core's own roughness and band envelopes
  levels    the core's own code, line by line: sections (novelty), events, phases, attacks, grid, and
            every unit's summaries, curves, width, loudness (pyloudnorm's Meter, as loudness.cpp) and
            texture descriptors
  layers    audio_corpus.split_layers (Python's own parity of layers.cpp), with the core's gates
  models    listen.py's CED, CLAP and PENN (the same models the core runs through bachmcp.onnx's core):
            tags of the file, CLAP of the clap_levels, pitch of every unit (models.cpp's describe_pitch)

The core resamples with r8brain and reads files with Core Audio; the mirror resamples with soxr (HQ),
so a sound at another rate than the analysis rate differs a little above the highest few kHz. Sounds
already at the analysis rate agree to the FFT's rounding (tests/test_mirror.py compares them).
"""

from __future__ import annotations

import bisect
import datetime
import hashlib
import json
import math
import os
import sqlite3
import sys
import warnings
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

CORE_VERSION = "0.10.0"                         # the core this mirrors (store.cpp: core_version)
VERSION = f"python-mirror {CORE_VERSION}"       # what meta "core" and files.core say
SCHEMA = 2
TINY32 = float(np.finfo(np.float32).tiny)       # numpy's tiny for float32 (internal.h: TINY32)
MFCC_KEPT = 13
LEVELS = ("file", "section", "event", "phase", "grid", "layer", "attack")   # the core's Level enum order

# The core's default settings, flat, as settings_to_json writes them (settings.cpp). Ints are ints and
# doubles floats, so the JSON (and the parts' fingerprints) is the core's to the byte.
DEFAULTS: Dict[str, Any] = {
    "rate": 48000.0, "n_fft": 2048, "hop": 512, "n_mels": 128, "n_mfcc": 20, "roll_percent": 0.85,
    "hpss": 1, "hpss_kernel": 31, "chroma": 1, "roughness": 1, "roughness_fft": 8192, "n_bands": 24,
    "novelty_ms": 4000.0, "section_floor_short": 2.0, "section_floor_long": 1.0, "snap_ms": 500.0, "repeat_similarity": 0.8,
    "silence_db": -60.0, "min_event_ms": 50.0, "sustain_db": 6.0, "decay_db_per_s": 24.0,
    "min_sustain_ms": 100.0, "grid_ms": 100.0, "grid_hop_ms": 100.0, "attack_floor_short": 9.0,
    "attack_floor_long": 5.0, "min_attack_ms": 80.0, "attack_fragment_ms": 250.0, "layer_min_ms": 2000.0, "layer_parts": 32,
    "layer_max": 6, "layer_iterations": 200, "layer_loose_short": 0.45, "layer_loose_long": 0.6,
    "layer_min_share": 0.04, "layer_merge_corr": 0.85, "layer_corr_scale": 0.45, "layer_margin": 2.0,
    "layer_min_harmonic": 0.15, "layer_heard_db": 10.0, "curve_points": 20, "texture_min_ms": 0.0,
    "state_radius": 40.0, "tag_count": 10, "tag_threshold": 0.05, "clap_min_ms": 50.0, "windows": 3,
    "pitch_step_ms": 250.0, "pitch_threshold": 0.1,
    "levels": ["file", "section", "attack", "layer"],
    "extensions": ["wav", "wave", "aif", "aiff", "aifc", "flac", "mp3", "m4a", "caf"],
    "tagger": "ced-base", "clap": "laion-clap-freesound", "pitch": "penn", "layer_method": "nmf",
    "clap_levels": ["file", "section", "attack", "layer"], "light_levels": ["phase", "grid"],
}
_INTS = {"n_fft", "hop", "n_mels", "n_mfcc", "hpss_kernel", "roughness_fft", "n_bands", "layer_parts", "layer_max",
         "layer_iterations", "curve_points", "tag_count", "windows"}
_FLAGS = {"hpss", "chroma", "roughness"}
_LEVEL_ORDER = ("file", "section", "event", "phase", "grid", "attack", "layer")   # settings_to_json's "levels"

# The parts of the analysis (store.cpp: part_specs): name, code, the key naming its model, the settings it reads.
PARTS = (("base", 8, "", ()),
         ("tags", 1, "tagger", ("tagger", "tag_count", "tag_threshold", "windows", "rate")),
         ("clap", 2, "clap", ("clap", "clap_levels", "clap_min_ms", "windows", "rate")),
         ("pitch", 4, "pitch", ("pitch", "pitch_step_ms", "pitch_threshold", "rate", "silence_db", "curve_points",
                                "light_levels")))
PART_COLUMNS = {"tags": ("tag", "tag_score", "tags", "tag_scores"), "clap": ("clap",),
                "pitch": ("periodicity_mean", "pitched", "pitch", "periodicity_std", "periodicity_p10",
                          "periodicity_p90", "pitch_std", "pitch_p10", "pitch_p90", "pitch_slope", "pitch_curve",
                          "periodicity_curve")}


# ── Settings ───────────────────────────────────────────────────────────────── #

def _singular(name: str) -> str:
    name = str(name)
    return name[:-1] if name.endswith("s") else name


def normal_settings(settings: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """`settings` merged over DEFAULTS and written as the core writes them (settings_from_json, then
    settings_to_json): ints as ints, flags 0/1, levels in the core's order, "none" for no model."""
    s = dict(DEFAULTS)
    for key, value in (settings or {}).items():
        if key == "novelty_threshold":   # before 0.10.0 (settings.cpp): an old database's key, read and dropped
            continue
        if key not in DEFAULTS:
            raise ValueError(f"no setting {key!r}")
        s[key] = value
    for key in DEFAULTS:
        v = s[key]
        if key in _FLAGS:
            s[key] = 1 if (v if isinstance(v, bool) else float(v) != 0) else 0
        elif key in _INTS:
            s[key] = int(math.floor(float(v) + 0.5)) if float(v) >= 0 else -int(math.floor(-float(v) + 0.5))
        elif isinstance(DEFAULTS[key], float):
            s[key] = float(v)
    levels = [_singular(l) for l in (s["levels"] if isinstance(s["levels"], (list, tuple)) else [s["levels"]])]
    unknown = [l for l in levels if l not in LEVELS]
    if unknown:
        raise ValueError(f"levels: no level {unknown[0]!r}")
    s["levels"] = [l for l in _LEVEL_ORDER if l == "file" or l in levels]
    light = [_singular(l) for l in (s["light_levels"] if isinstance(s["light_levels"], (list, tuple)) else [s["light_levels"]])]
    s["light_levels"] = [l for l in LEVELS if l in light]
    s["clap_levels"] = [_singular(l) for l in (s["clap_levels"] if isinstance(s["clap_levels"], (list, tuple)) else [s["clap_levels"]])]
    for key in ("tagger", "clap", "pitch"):
        v = s[key][0] if isinstance(s[key], (list, tuple)) and s[key] else s[key]
        v = "none" if v in (None, "", "0", "off", 0, False) else str(v)
        s[key] = v
    if s["layer_method"] not in ("nmf", "hpss"):
        raise ValueError("layer_method: nmf or hpss")
    s["extensions"] = [str(e).lower().lstrip(".") for e in s["extensions"]]
    if "phase" in s["levels"] and "event" not in s["levels"]:
        raise ValueError("levels: phase needs event")
    if s["section_floor_short"] <= 0 or s["section_floor_long"] <= 0:
        raise ValueError("section_floor_short, section_floor_long: above 0")
    return s


def settings_of(db_path: str) -> Dict[str, Any]:
    """A database's own settings (its meta "settings" over DEFAULTS): to analyse a sound as its sounds were."""
    # read-write with query_only, not mode=ro: a read-only connection leaves the -wal and -shm files
    # behind (it can't remove them), a read-write one removes them when it is the last
    c = sqlite3.connect(f"file:{os.path.abspath(db_path)}?mode=rw", uri=True)
    try:
        c.execute("PRAGMA query_only = 1")
        row = c.execute("SELECT value FROM meta WHERE key = 'settings'").fetchone()
    finally:
        c.close()
    return normal_settings(json.loads(row[0]) if row and row[0] else {})


def settings_json(s: Dict[str, Any]) -> str:
    """The settings as the core's JSON (nlohmann's dump: sorted keys, no spaces)."""
    return json.dumps(normal_settings(s), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def fingerprint(s: Dict[str, Any], part: str) -> str:
    """What a part was made with, as store.cpp's part_fingerprint: "<part>.<code>-<FNV-1a of its settings>"."""
    every = normal_settings(s)
    spec = next((p for p in PARTS if p[0] == part), None)
    if spec is None:
        return ""
    name, code, model, keys = spec
    if model:
        j = {model: "none"} if every.get(model, "none") == "none" else {k: every[k] for k in keys}
    else:
        others = {k for p in PARTS for k in p[3]} - {"rate", "silence_db", "curve_points", "light_levels"}
        j = {k: v for k, v in every.items() if k not in others and k != "extensions"}
    h = 1469598103934665603
    for c in json.dumps(j, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8"):
        h = ((h ^ c) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return f"{name}.{code}-{h:016x}"


# ── Small things the core does its own way ─────────────────────────────────── #

def _lround(x: float) -> int:
    """C's lround: halves away from zero."""
    return int(math.floor(x + 0.5)) if x >= 0 else -int(math.floor(-x + 0.5))


def _percentile(v, p: float) -> float:
    v = np.asarray(v, dtype=np.float64)
    return float(np.percentile(v, p)) if v.size else 0.0


def _db(amplitude):
    return 20.0 * np.log10(np.maximum(amplitude, 1e-6))


def _frame_view(y: np.ndarray, n_fft: int, hop: int, count: int) -> np.ndarray:
    """count frames of n_fft samples, centred (n_fft / 2 zeros each side), as librosa.stft(center=True,
    pad_mode="constant") cuts them: (count, n_fft), a view."""
    pad = n_fft // 2
    padded = np.zeros(len(y) + 2 * pad, dtype=np.float64)
    padded[pad:pad + len(y)] = y
    return np.lib.stride_tricks.sliding_window_view(padded, n_fft)[::hop][:count]


def _hann(n: int) -> np.ndarray:
    return 0.5 - 0.5 * np.cos(2.0 * np.pi * np.arange(n) / n)   # periodic, as scipy's get_window("hann")


def _stft(y: np.ndarray, n_fft: int, hop: int) -> np.ndarray:
    """librosa.stft(center=True, pad_mode="constant", window="hann") in double: (frames, n_fft/2 + 1) complex."""
    count = 1 + len(y) // hop
    view = _frame_view(np.asarray(y, dtype=np.float64), n_fft, hop, count)
    window = _hann(n_fft)
    out = np.empty((count, n_fft // 2 + 1), dtype=np.complex128)
    for a in range(0, count, 512):
        out[a:a + 512] = np.fft.rfft(view[a:a + 512] * window, axis=1)
    return out


def fft_frequencies(sr: float, n_fft: int) -> np.ndarray:
    return np.linspace(0.0, sr / 2.0, 1 + n_fft // 2)


_F_SP, _MIN_LOG_HZ = 200.0 / 3.0, 1000.0
_MIN_LOG_MEL, _LOGSTEP = 1000.0 / (200.0 / 3.0), math.log(6.4) / 27.0


def _hz_to_mel(f: float) -> float:
    return _MIN_LOG_MEL + math.log(f / _MIN_LOG_HZ) / _LOGSTEP if f >= _MIN_LOG_HZ else f / _F_SP


def _mel_to_hz(m: np.ndarray) -> np.ndarray:
    return np.where(m >= _MIN_LOG_MEL, _MIN_LOG_HZ * np.exp(_LOGSTEP * (m - _MIN_LOG_MEL)), _F_SP * m)


def mel_filters(sr: float, n_fft: int, n_mels: int) -> np.ndarray:
    """librosa.filters.mel(htk=False, norm="slaney"): (n_mels, n_fft/2 + 1)."""
    fftfreqs = fft_frequencies(sr, n_fft)
    mel_f = _mel_to_hz(np.linspace(_hz_to_mel(0.0), _hz_to_mel(sr / 2.0), n_mels + 2))
    fdiff = np.diff(mel_f)
    lower = -(mel_f[:-2, None] - fftfreqs[None]) / fdiff[:-1, None]
    upper = (mel_f[2:, None] - fftfreqs[None]) / fdiff[1:, None]
    enorm = 2.0 / (mel_f[2:] - mel_f[:-2])
    return np.maximum(0.0, np.minimum(lower, upper)) * enorm[:, None]


def chroma_filters(sr: float, n_fft: int, tuning: float) -> np.ndarray:
    """librosa.filters.chroma(n_chroma=12, ctroct=5, octwidth=2, norm=2, base_c=True): (12, n_fft/2 + 1)."""
    n_chroma, N = 12, n_fft
    a440 = 440.0 * 2.0 ** (tuning / n_chroma)
    frqbins = np.zeros(N)
    frqbins[1:] = n_chroma * np.log2(np.arange(1, N) * (sr / N) / (a440 / 16.0))
    frqbins[0] = frqbins[1] - 1.5 * n_chroma
    binwidth = np.ones(N)
    binwidth[:-1] = np.maximum(np.diff(frqbins), 1.0)
    half = round(n_chroma / 2.0)
    D = np.mod(frqbins[None] - np.arange(n_chroma)[:, None] + half + 10 * n_chroma, n_chroma) - half
    wts = np.exp(-0.5 * (2.0 * D / binwidth[None]) ** 2)
    length = np.sqrt((wts ** 2).sum(0))
    length[length < np.finfo(np.float64).tiny] = 1.0
    wts = wts / length[None] * np.exp(-0.5 * ((frqbins / n_chroma - 5.0) / 2.0) ** 2)[None]
    return np.roll(wts, -3, axis=0)[:, :1 + N // 2]


def estimate_tuning(P: np.ndarray, sr: float, n_fft: int) -> float:
    """librosa.estimate_tuning(S=power) (piptrack inside), as spectrum.cpp: in semitones, -0.5 .. 0.5."""
    freqs = fft_frequencies(sr, n_fft)
    fmax = min(4000.0, sr / 2.0)
    k = np.arange(1, P.shape[1] - 1)
    k = k[(150.0 <= freqs[k]) & (freqs[k] < fmax)]
    if not len(k) or not len(P):
        return 0.0
    s, before, after = P[:, k], P[:, k - 1], P[:, k + 1]
    ref = 0.1 * P.max(axis=1, keepdims=True)
    keep = (s > before) & (s >= after) & (s > ref)
    a = after + before - 2.0 * s
    b = 0.5 * (after - before)
    with np.errstate(divide="ignore", invalid="ignore"):
        shift = np.where(np.abs(b) < np.abs(a), -b / a, 0.0)
    pitches = ((k[None] + shift) * sr / n_fft).astype(np.float32)[keep].astype(np.float64)
    mags = (s + 0.5 * b * shift).astype(np.float32)[keep].astype(np.float64)
    if not len(pitches):
        return 0.0
    positive = pitches > 0
    threshold = float(np.median(mags[positive])) if positive.any() else 0.0
    chosen = pitches[positive & (mags >= threshold)]
    if not len(chosen):
        return 0.0
    octs = np.log2(chosen.astype(np.float32) / np.float32(440.0 / 16.0))
    r = np.float32(12.0) * octs
    r = r - np.floor(r)
    r = np.where(r >= 0.5, r - np.float32(1.0), r).astype(np.float64)
    edges = np.linspace(-0.5, 0.5, 101)
    r = r[(r >= edges[0]) & (r <= edges[-1])]
    i = np.clip(np.searchsorted(edges, r, side="right") - 1, 0, 99)
    return float(edges[int(np.argmax(np.bincount(i, minlength=100)))])


def onset_strength(mel_db: np.ndarray, n_fft: int, hop: int) -> np.ndarray:
    """librosa.onset.onset_strength's envelope from a mel spectrogram in dB (frames, mels)."""
    T = len(mel_db)
    pad = 1 + n_fft // (2 * hop)
    env = np.zeros(T)
    if T > 1:
        diff = np.maximum(0.0, mel_db[1:] - mel_db[:-1]).mean(axis=1)   # frame t (1..T-1) -> t - 1 + pad
        at = np.arange(1, T) - 1 + pad
        keep = at < T
        env[at[keep]] = diff[keep]
    return env


def onset_detect(envelope: np.ndarray, sr: float, hop: int) -> List[int]:
    """librosa.onset.onset_detect(onset_envelope=env, backtrack=True, units="frames") (onsets.cpp)."""
    n = len(envelope)
    if n == 0:
        return []
    x = np.asarray(envelope, dtype=np.float64) - float(np.min(envelope))
    x = x / (float(np.max(x)) + TINY32)
    if not np.all(np.isfinite(x)) or not np.any(x != 0.0):
        return []
    frames = lambda seconds, plus: int(math.ceil((seconds * sr) // hop + plus))   # noqa: E731
    pre_max, post_max, pre_avg, post_avg, wait = frames(0.03, 0), frames(0.0, 1), frames(0.1, 0), frames(0.1, 1), frames(0.03, 0)
    delta = 0.07
    xs = x.tolist()
    peaks = [False] * n
    peaks[0] = xs[0] >= max(xs[0:min(post_max, n)]) and xs[0] >= float(np.mean(x[0:min(post_avg, n)])) + delta
    i = wait + 1 if peaks[0] else 1
    while i < n:
        if xs[i] != max(xs[max(0, i - pre_max):min(i + post_max, n)]):
            i += 1
            continue
        lo, hi = max(0, i - pre_avg), min(i + post_avg, n)
        if not xs[i] >= sum(xs[lo:hi]) / (hi - lo) + delta:
            i += 1
            continue
        peaks[i] = True
        i += wait + 1
    minima = [0] + [k for k in range(1, n - 1) if xs[k] <= xs[k - 1] and xs[k] < xs[k + 1]]
    return [minima[bisect.bisect_right(minima, k) - 1] for k in range(n) if peaks[k]]


def _median_reflect(S: np.ndarray, size: int, axis: int) -> np.ndarray:
    """scipy.ndimage.median_filter along one axis, mode "reflect" (hpss.cpp: median_line), one line at a
    time: scipy's 1-D median is many times faster than its 2-D one with a (size, 1) window."""
    from scipy.ndimage import median_filter
    lines = np.ascontiguousarray(S.T if axis == 0 else S)
    out = np.empty_like(lines)
    for i, line in enumerate(lines):
        out[i] = median_filter(line, size=size, mode="reflect")
    return out.T if axis == 0 else out


# ── Frames (frames.cpp) ────────────────────────────────────────────────────── #

class Frames:
    """Every frame descriptor of a mono sound (one value per frame; matrices frames x values)."""
    sample_rate: float
    hop: int
    n_fft: int
    count: int
    n_mfcc: int
    tuning: float = 0.0
    chroma: Optional[np.ndarray] = None
    harmonic: Optional[np.ndarray] = None
    percussive: Optional[np.ndarray] = None
    roughness: Optional[np.ndarray] = None
    bands: Optional[np.ndarray] = None
    magnitude: Optional[np.ndarray] = None   # the STFT magnitudes (kept for the attacks and the layers' gate)


def _zcr(y: np.ndarray, n_fft: int, hop: int, count: int) -> np.ndarray:
    pad = n_fft // 2
    padded = np.concatenate([np.full(pad, y[0]), y, np.full(pad, y[-1])]).astype(np.float64)
    negative = np.signbit(padded) & ~((-1e-10 <= padded) & (padded <= 1e-10))
    change = np.concatenate([[0], np.cumsum(negative[1:] != negative[:-1])])
    start = np.arange(count) * hop
    return (change[start + n_fft - 1] - change[start]) / n_fft


def _mfcc_deltas(m: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    T = len(m)
    d1, d2 = np.zeros_like(m), np.zeros_like(m)
    if T < 9:
        return d1, d2
    a = np.zeros((T - 8, m.shape[1]))
    b = np.zeros_like(a)
    for k in range(-4, 5):
        v = m[4 + k:T - 4 + k]
        a += k * v
        b += (k * k - 20.0 / 3.0) * v
    c = np.clip(np.arange(T), 4, T - 5) - 4
    return a[c] / 60.0, 2.0 * b[c] / 308.0


def _roughness(y: np.ndarray, n_fft: int, hop: int, count: int, sr: float) -> np.ndarray:
    """Vassilakis roughness of each frame's 30 strongest partials (texture.cpp: frame_roughness)."""
    out = np.zeros(count)
    half = n_fft // 2
    window = _hann(n_fft)
    view = _frame_view(np.asarray(y, dtype=np.float64), n_fft, hop, count)
    bin_hz = sr / n_fft
    for a0 in range(0, count, 256):
        raw = view[a0:a0 + 256]
        any_sound = np.any(raw != 0.0, axis=1)
        X = np.fft.rfft(raw * window, axis=1)
        mags = np.abs(X[:, :half]) * (4.0 / n_fft)
        mags[:, 0] = 0.0
        for i in np.flatnonzero(any_sound):
            mag = mags[i]
            top = float(mag[1:].max())
            if top < 1e-5:
                continue
            least = max(top * 1e-3, 1e-5)
            k = np.arange(2, half - 1)
            m = mag[k]
            k = k[(m >= least) & (m > mag[k - 1]) & (m >= mag[k + 1])]
            if not len(k):
                continue
            a = np.log(np.maximum(mag[k - 1], 1e-12))
            b = np.log(mag[k])
            c = np.log(np.maximum(mag[k + 1], 1e-12))
            den = a - 2 * b + c
            with np.errstate(divide="ignore", invalid="ignore"):
                shift = np.where(den < 0, 0.5 * (a - c) / den, 0.0)
            hz = (k + shift) * bin_hz
            amp = np.exp(b - 0.25 * (a - c) * shift)
            keep = hz >= 20.0
            hz, amp = hz[keep], amp[keep]
            if len(amp) > 30:
                order = np.argsort(-amp, kind="stable")[:30]
                hz, amp = hz[order], amp[order]
            if len(amp) < 2:
                continue
            i1, i2 = np.triu_indices(len(amp), 1)
            a1, a2 = amp[i1], amp[i2]
            f1 = np.minimum(hz[i1], hz[i2])
            df = np.abs(hz[i1] - hz[i2])
            s = 0.24 / (0.0207 * f1 + 18.96)
            lo, hi = np.minimum(a1, a2), np.maximum(a1, a2)
            out[a0 + i] = float(np.sum((a1 * a2) ** 0.1 * 0.5 * (2.0 * lo / (lo + hi)) ** 3.11
                                       * (np.exp(-3.5 * s * df) - np.exp(-5.75 * s * df))))
    return out


def analyse_frames(y: np.ndarray, sr: float, s: Dict[str, Any], S: Optional[np.ndarray] = None) -> Frames:
    """Every frame descriptor of the mono float32 sound `y` at `sr` (frames.cpp: analyse_frames).
    S: its STFT magnitudes when already made."""
    y = np.asarray(y, dtype=np.float32)
    n_fft, hop = int(s["n_fft"]), int(s["hop"])
    F = Frames()
    if S is None:
        S = np.abs(_stft(y, n_fft, hop))
    T, B = S.shape
    F.sample_rate, F.hop, F.n_fft, F.count, F.n_mfcc = float(sr), hop, n_fft, T, int(s["n_mfcc"])
    F.magnitude = S
    y64 = y.astype(np.float64)
    sq = np.concatenate([[0.0], np.cumsum(_frame_pad(y64 * y64, n_fft // 2))])
    start = np.arange(T) * hop
    F.rms = np.sqrt(np.maximum(sq[start + n_fft] - sq[start], 0.0) / n_fft)
    F.zcr = _zcr(y, n_fft, hop, T)

    freq = fft_frequencies(sr, n_fft)
    total = S.sum(axis=1)
    norm = np.where(total < TINY32, 1.0, total)
    w = S / norm[:, None]
    F.centroid = (w * freq[None]).sum(axis=1)
    F.bandwidth = np.sqrt((w * (freq[None] - F.centroid[:, None]) ** 2).sum(axis=1))
    cum = np.cumsum(S.astype(np.float32), axis=1, dtype=np.float32)
    threshold = np.float32(s["roll_percent"]) * cum[:, -1]
    reached = cum >= threshold[:, None]
    F.rolloff = np.where(reached.any(axis=1), freq[np.argmax(reached, axis=1)], freq[B - 1])
    p = np.maximum(1e-10, S * S)
    F.flatness = np.exp(np.log(p).mean(axis=1)) / p.mean(axis=1)

    P = S * S
    M = P @ mel_filters(sr, n_fft, int(s["n_mels"])).T
    if int(s["n_bands"]) > 0:
        F.bands = band_envelopes(M, int(s["n_bands"]))
    M = 10.0 * np.log10(np.maximum(1e-10, M))
    M = np.maximum(M, M.max() - 80.0)
    F.flux = onset_strength(M, n_fft, hop)
    F.onsets = onset_detect(F.flux, sr, hop)
    N = M.shape[1]
    c = np.arange(F.n_mfcc)[:, None]
    dct = np.cos(np.pi * c * (2.0 * np.arange(N)[None] + 1.0) / (2.0 * N)) * np.sqrt(np.where(c == 0, 1.0, 2.0) / N)
    F.mfcc = M @ dct.T
    F.mfcc_delta, F.mfcc_delta2 = _mfcc_deltas(F.mfcc)
    if int(s["chroma"]):
        F.tuning = estimate_tuning(P, sr, n_fft)
        ch = P @ chroma_filters(sr, n_fft, F.tuning).T
        top = np.abs(ch).max(axis=1)
        top = np.where(top < TINY32, 1.0, top)
        F.chroma = ch / top[:, None]
    if int(s["hpss"]):
        k = int(s["hpss_kernel"])
        h, q = _median_reflect(S, k, 0), _median_reflect(S, k, 1)
        z = np.maximum(h, q)
        with np.errstate(divide="ignore", invalid="ignore"):
            mh, mp = (h / z) ** 2, (q / z) ** 2
            mask = np.where(z < TINY32, 0.5, mh / (mh + mp))
        F.harmonic = ((S * mask) ** 2).sum(axis=1)
        F.percussive = ((S * (1.0 - mask)) ** 2).sum(axis=1)
    if int(s["roughness"]):
        F.roughness = _roughness(y, int(s["roughness_fft"]), hop, T, sr)
    return F


def _frame_pad(x: np.ndarray, pad: int) -> np.ndarray:
    return np.concatenate([np.zeros(pad), x, np.zeros(pad)])


def band_envelopes(mel_power: np.ndarray, bands: int) -> np.ndarray:
    N = mel_power.shape[1]
    bands = max(1, min(bands, N))
    out = np.empty((len(mel_power), bands))
    for g in range(bands):
        lo, hi = g * N // bands, (g + 1) * N // bands
        out[:, g] = np.sqrt(np.maximum(mel_power[:, lo:hi].sum(axis=1), 0.0))
    return out


# ── Loudness (loudness.cpp: pyloudnorm's Meter) ────────────────────────────── #

def _high_shelf(G: float, Q: float, fc: float, rate: float):
    A, w0 = 10.0 ** (G / 40.0), 2.0 * math.pi * (fc / rate)
    alpha, c = math.sin(w0) / (2.0 * Q), math.cos(w0)
    sA = 2.0 * math.sqrt(A) * alpha
    b = [A * ((A + 1) + (A - 1) * c + sA), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - sA)]
    a = [(A + 1) - (A - 1) * c + sA, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - sA]
    return np.array(b) / a[0], np.array(a) / a[0]


def _high_pass(Q: float, fc: float, rate: float):
    w0 = 2.0 * math.pi * (fc / rate)
    alpha, c = math.sin(w0) / (2.0 * Q), math.cos(w0)
    b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
    a = [1 + alpha, -2 * c, 1 - alpha]
    return np.array(b) / a[0], np.array(a) / a[0]


_GAINS = (1.0, 1.0, 1.0, 1.41, 1.41)


def _integrated(k: List[np.ndarray], rate: float, T_g: float, overlap: float) -> Tuple[float, np.ndarray]:
    n = len(k[0]) if k else 0
    step = 1.0 - overlap
    T = n / rate
    count = max(0, int(np.rint((T - T_g) / (T_g * step))) + 1)
    z = np.zeros((len(k), count))
    for i, x in enumerate(k):
        for j in range(count):
            l, u = int(T_g * (j * step) * rate), min(int(T_g * (j * step + 1) * rate), n)
            seg = x[l:u]
            z[i, j] = (1.0 / (T_g * rate)) * float(np.dot(seg, seg)) if u > l else 0.0
    g = np.array(_GAINS[:len(k)])

    def loud(power: np.ndarray) -> float:   # -0.691 + 10 log10(sum G_i power_i), NaN and -inf as numpy's
        with np.errstate(divide="ignore", invalid="ignore"):
            return float(-0.691 + 10.0 * np.log10(float((g * power).sum())))

    def gated(keep: np.ndarray) -> np.ndarray:   # each channel's mean power over the kept blocks (NaN: none)
        return np.array([z[i, keep].mean() if keep.any() else np.nan for i in range(len(k))])

    with np.errstate(divide="ignore", invalid="ignore"):
        blocks = -0.691 + 10.0 * np.log10((g[:, None] * z).sum(axis=0))
    gamma_r = loud(gated(blocks >= -70.0)) - 10.0
    v = gated((blocks > gamma_r) & (blocks > -70.0))
    return loud(np.nan_to_num(v)), blocks


def measure_loudness(channels: Sequence[np.ndarray], rate: float) -> Tuple[Optional[float], Optional[float]]:
    """(integrated LUFS, loudness range LU) of the channels, None for what the core leaves out (a sound
    under 400 ms, silence, too short for a range)."""
    from scipy.signal import lfilter
    channels = list(channels)[:5]
    if not channels or len(channels[0]) < 0.4 * rate:
        return None, None
    samples = len(channels[0])
    (sb, sa), (pb, pa) = _high_shelf(4.0, 1.0 / math.sqrt(2.0), 1500.0, rate), _high_pass(0.5, 38.0, rate)
    k = [lfilter(pb, pa, lfilter(sb, sa, np.asarray(c, dtype=np.float64))) for c in channels]
    integrated, _ = _integrated(k, rate, 0.4, 0.75)
    lra = None
    silence = int(1.5 * rate)
    if samples + silence >= 3.0 * rate:
        longer = [lfilter(pb, pa, lfilter(sb, sa, np.concatenate([np.asarray(c, dtype=np.float64), np.zeros(silence)])))
                  for c in channels]
        _, blocks = _integrated(longer, rate, 3.0, 0.97)
        absolute = blocks[blocks >= -70.0]
        if len(absolute):
            stl = 10.0 * math.log10(float(np.sum(10.0 ** (absolute / 10.0))) / len(absolute))
            relative = absolute[absolute >= stl - 20.0]
            if len(relative):
                lra = float(np.percentile(relative, 95) - np.percentile(relative, 10))
    return (integrated if math.isfinite(integrated) else None), lra


def block_loudness(channels: Sequence[np.ndarray], rate: float) -> Optional[float]:
    """LUFS of a sound shorter than BS.1770's 400 ms block, taken as one block of its own length
    (loudness.cpp: block_loudness): K-weighted, the channels' mean square, None under the -70 LUFS gate."""
    from scipy.signal import lfilter
    channels = list(channels)[:5]
    if not channels or not len(channels[0]):
        return None
    (sb, sa), (pb, pa) = _high_shelf(4.0, 1.0 / math.sqrt(2.0), 1500.0, rate), _high_pass(0.5, 38.0, rate)
    total = 0.0
    for c, x in enumerate(channels):
        k = lfilter(pb, pa, lfilter(sb, sa, np.asarray(x, dtype=np.float64)))
        total += _GAINS[c] * float(np.dot(k, k)) / len(k)
    with np.errstate(divide="ignore"):
        l = -0.691 + 10.0 * math.log10(total) if total > 0 else -math.inf
    return l if l >= -70.0 else None


# ── Width and texture (texture.cpp) ────────────────────────────────────────── #

class _Stereo:
    stereo = False
    bands = False
    hop = 1
    blocks = 0
    sums: List[np.ndarray] = []


def _biquad(highpass: bool, hz: float, sr: float):
    w = 2.0 * math.pi * hz / sr
    c, alpha = math.cos(w), math.sin(w) / (2.0 * math.sqrt(0.5))
    a0 = 1 + alpha
    if highpass:
        b0, b1 = (1 + c) / 2 / a0, -(1 + c) / a0
    else:
        b0, b1 = (1 - c) / 2 / a0, (1 - c) / a0
    return np.array([b0, b1, b0]), np.array([1.0, -2 * c / a0, (1 - alpha) / a0])


def stereo_blocks(x: np.ndarray, hop: int, sr: float) -> _Stereo:
    from scipy.signal import lfilter
    st = _Stereo()
    st.hop = hop
    if x.shape[1] < 2 or not len(x):
        return st
    st.stereo = True
    n = len(x)
    st.blocks = (n + hop - 1) // hop
    l, r = x[:, 0].astype(np.float64), x[:, 1].astype(np.float64)

    def sums(a, b):
        out = np.zeros((st.blocks * hop, 3))
        out[:n, 0], out[:n, 1], out[:n, 2] = a * a, b * b, a * b
        return out.reshape(st.blocks, hop, 3).sum(axis=1)

    st.sums = [sums(l, r)]
    st.bands = sr > 6000
    if st.bands:
        lo, hi = _biquad(False, 250, sr), _biquad(True, 2500, sr)
        ll, lr, hl, hr = lfilter(*lo, l), lfilter(*lo, r), lfilter(*hi, l), lfilter(*hi, r)
        st.sums += [sums(ll, lr), sums(l - ll - hl, r - lr - hr), sums(hl, hr)]
    return st


def _describe_width(u: Dict[str, Any], st: _Stereo, light: bool) -> None:
    v = u["values"]
    if not st.stereo:
        v["width"] = 0.0
        if not light:
            v["correlation"], v["balance"] = 1.0, 0.0
        return
    a = min(u["start_sample"] // st.hop, st.blocks - 1)
    b = min(max(a + 1, (u["end_sample"] + st.hop - 1) // st.hop), st.blocks)

    def measure(band):
        ll, rr, lr = st.sums[band][a:b].sum(axis=0)
        if ll + rr < 1e-12:
            return 0.0, 1.0, 0.0
        balance = (rr - ll) / (rr + ll)
        rho = min(1.0, max(-1.0, lr / math.sqrt(ll * rr))) if ll > 1e-14 and rr > 1e-14 else 1.0
        return (1.0 - rho) / 2.0 * (1.0 - abs(balance)), rho, balance

    w, rho, balance = measure(0)
    v["width"] = float(w)
    if light:
        return
    v["correlation"], v["balance"] = float(rho), float(balance)
    if st.bands:
        v["width_low"], v["width_mid"], v["width_high"] = (float(measure(i)[0]) for i in (1, 2, 3))


def _moving_mean(x: np.ndarray, w: int) -> np.ndarray:
    n, h = len(x), w // 2
    c = np.vstack([np.zeros((1, x.shape[1])), np.cumsum(x, axis=0)])
    i = np.arange(n)
    lo, hi = np.maximum(i - h, 0), np.minimum(n, i + h + 1)
    return (c[hi] - c[lo]) / (hi - lo)[:, None]


def _lempel_ziv(s: Sequence[int]) -> int:
    n = len(s)
    if n < 2:
        return n
    c, l, i, k, kmax = 1, 1, 0, 1, 1
    while True:
        if s[i + k - 1] == s[l + k - 1]:
            k += 1
            if l + k > n:
                c += 1
                break
        else:
            kmax = max(kmax, k)
            i += 1
            if i == l:
                c += 1
                l += kmax
                if l + 1 > n:
                    break
                i, k, kmax = 0, 1, 1
            else:
                k = 1
    return c


def _describe_texture(u: Dict[str, Any], F: Frames, a: int, b: int, state_radius: float) -> None:
    n = b - a if b > a else 0
    v = u["values"]
    if F.bands is None:
        return
    NB = F.bands.shape[1]
    fps = F.sample_rate / F.hop
    if n < 16 or NB < 2:
        return
    odd = lambda seconds: max(3, _lround(seconds * fps) | 1)   # noqa: E731
    E = F.bands[a:b]
    energy = (E * E).sum(axis=0)
    peak = float(E.max())
    strongest = float(energy.max())
    if strongest <= 0 or peak <= 0:
        return
    active = np.flatnonzero(energy >= strongest * 1e-4)
    w = energy[active] / energy[active].sum()
    floor_db = 20.0 * math.log10(peak) - 60.0
    e = E[:, active]
    D = np.maximum(20.0 * np.log10(np.maximum(e, 1e-12)), floor_db)
    m1, m2 = e.mean(axis=0), (e * e).sum(axis=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        sparsity = float(np.sum(w * np.where(m1 > 0, np.sqrt(np.maximum(m2 / n - m1 * m1, 0.0)) / m1, 0.0)))
    t2000, t250, t62 = _moving_mean(D, odd(2.0)), _moving_mean(D, odd(0.25)), _moving_mean(D, odd(0.0625))
    msd = lambda p, q: ((p - q) ** 2).mean(axis=0)   # noqa: E731
    slow, mid, fast = float(np.sum(w * msd(t250, t2000))), float(np.sum(w * msd(t62, t250))), float(np.sum(w * msd(D, t62)))
    mod_depth = float(np.sum(w * np.sqrt(msd(D, t2000))))
    X = t62 - t2000
    X = X - X.mean(axis=0)
    sd = np.sqrt((X * X).sum(axis=0) / n)
    on = (D >= D.max(axis=0) - 20.0).astype(np.float64)
    moved = slow + mid + fast
    v["mod_depth"] = mod_depth
    v["mod_slow"] = slow / moved if moved > 1e-9 else 0.0
    v["mod_mid"] = mid / moved if moved > 1e-9 else 0.0
    v["mod_fast"] = fast / moved if moved > 1e-9 else 0.0

    STILL = 1.5
    K = len(active)
    still = sd < STILL
    with np.errstate(divide="ignore", invalid="ignore"):
        C = (X.T @ X) / (n * sd[:, None] * sd[None])
    both = on.T @ on
    either = n - (1.0 - on).T @ (1.0 - on)
    with np.errstate(divide="ignore", invalid="ignore"):
        apart = np.where(either > 0, 1.0 - both / either, 0.0)
    C = np.where(apart > np.abs(C), apart, C)
    C = np.where(still[:, None] & still[None], 1.0, np.where(still[:, None] | still[None], 0.0, C))
    np.fill_diagonal(C, 1.0)
    W = w[:, None] * w[None]
    squares = float((W * C * C).sum())
    off = ~np.eye(K, dtype=bool)
    together, pairs = float((W * C)[off].sum()), float(W[off].sum())
    v["mod_coherence"] = together / pairs if pairs > 1e-12 else 1.0
    v["streams"] = 1.0 / squares if squares > 0 else 1.0
    G = E.T @ E
    trace, frob = float(np.trace(G)), float((G * G).sum())
    v["spectral_shapes"] = trace * trace / frob if frob > 0 else 1.0
    v["sparsity"] = sparsity

    period = 0
    flux = F.flux[a:b]
    mean = float(flux.mean())
    var = float(((flux - mean) ** 2).sum())
    first, last = int(math.ceil(0.1 * fps)), min(int(4.0 * fps), n // 2)
    best = 0.0
    if var / n > 0.01 and last > first + 1:
        f0 = flux - mean
        r = np.zeros(last + 2)
        for lag in range(first - 1, last + 2):
            r[lag] = float(np.dot(f0[:n - lag], f0[lag:])) / var if lag < n else 0.0
        for lag in range(first, last + 1):
            if r[lag] > r[lag - 1] and r[lag] >= r[lag + 1] and r[lag] > best:
                best = float(r[lag])
        if best > 0:
            for lag in range(first, last + 1):
                if r[lag] > r[lag - 1] and r[lag] >= r[lag + 1] and r[lag] >= 0.75 * best:
                    period, best = lag, float(r[lag])
                    break
    v["regularity"] = min(1.0, max(0.0, best))
    if period > 0:
        v["regularity_ms"] = 1000.0 * period / fps
    if best < 0.3:
        period = 0

    Dm = min(12, F.n_mfcc - 1)
    step = max(1, F.n_fft // F.hop)
    a2 = min(b, a + step // 2) if a == 0 else a
    b2 = b - step // 2 if (b >= F.count and b > a2 + step // 2) else b
    steps = (b2 - a2) // step if b2 > a2 else 0
    if Dm >= 1 and steps >= 8:
        y = F.mfcc[a2 + np.arange(steps) * step, 1:1 + Dm]
        from_ = max(2, (period + step - 1) // step if period else 0)
        pulse = period > 0 and steps >= from_ + 8
        k0 = from_ if pulse else 2
        P = 3 if pulse else 2
        residual = variance = 0.0
        for d in range(Dm):
            col = y[:, d]
            mean_d = float(col.mean())
            vd = float(((col - mean_d) ** 2).sum())
            ks = np.arange(k0, steps)
            y0 = col[ks] - mean_d
            regs = [col[ks - 1] - mean_d, col[ks - 2] - mean_d]
            if pulse:
                regs.append(F.mfcc[a2 + ks * step - period, 1 + d] - mean_d)
            A = [[float(np.dot(regs[i], regs[j])) for j in range(P)] for i in range(P)]
            Bv = [float(np.dot(regs[i], y0)) for i in range(P)]
            s00 = float(np.dot(y0, y0))
            M = [[A[i][j] + (1e-3 * A[i][i] + 1e-9 if i == j else 0.0) for j in range(P)] + [Bv[i]] for i in range(P)]
            for i in range(P):
                pivot = i
                for r_ in range(i + 1, P):
                    if abs(M[r_][i]) > abs(M[pivot][i]):
                        pivot = r_
                M[i], M[pivot] = M[pivot], M[i]
                if abs(M[i][i]) < 1e-12:
                    continue
                for r_ in range(P):
                    if r_ == i:
                        continue
                    f = M[r_][i] / M[i][i]
                    for c in range(i, P + 1):
                        M[r_][c] -= f * M[i][c]
            explained = sum(0.0 if abs(M[i][i]) < 1e-12 else M[i][P] / M[i][i] * Bv[i] for i in range(P))
            variance += vd / steps
            residual += min(max(s00 - explained, 0.0), s00) / (steps - k0)
        v["change"] = math.sqrt(variance / Dm)
        v["predictability"] = min(1.0, max(0.0, 1.0 - residual / variance)) if variance > 1e-9 else 1.0
        v["complexity"] = math.sqrt(residual / Dm)
        leaders: List[int] = []
        symbols = []
        for k in range(steps):
            best_d, which = 1e300, -1
            for li, l in enumerate(leaders):
                dist = float(((y[k] - y[l]) ** 2).sum())
                if dist < best_d:
                    best_d, which = dist, li
            if which < 0 or (math.sqrt(best_d) > state_radius and len(leaders) < 64):
                which = len(leaders)
                leaders.append(k)
            symbols.append(which)
        S_ = float(len(leaders))
        v["states"] = S_
        lz = 0.0
        if S_ >= 2:
            lz = min(1.0, _lempel_ziv(symbols) * (math.log(steps) / math.log(S_)) / steps)
        v["sequence_complexity"] = lz


# ── Levels (levels.cpp) ────────────────────────────────────────────────────── #

class _Analysis:
    def __init__(self, F: Frames, x: np.ndarray, s: Dict[str, Any]) -> None:
        self.F, self.x, self.s = F, x, s
        self.samples = len(x)
        self.frame_s = F.hop / F.sample_rate
        self.level = _db(F.rms)
        self.onsets = sorted(set(int(o) for o in F.onsets))
        self.stereo = stereo_blocks(x, F.hop, F.sample_rate)
        self.light = {l: l in s["light_levels"] for l in LEVELS}

    def frame_of(self, sample: int) -> int:
        return min((sample + self.F.hop - 1) // self.F.hop, self.F.count)

    def sample_of(self, frame: int) -> int:
        return min(frame * self.F.hop, self.samples)

    def ms_of(self, sample: int) -> float:
        return 1000.0 * sample / self.F.sample_rate

    def make(self, level: str, parent: int, a: int, b: int) -> Dict[str, Any]:
        s0 = self.sample_of(a)
        s1 = self.samples if b >= self.F.count else self.sample_of(b)
        return {"level": level, "parent": parent, "first_frame": a, "end_frame": b, "start_sample": s0,
                "end_sample": s1, "start_ms": self.ms_of(s0), "end_ms": self.ms_of(s1), "values": {}, "vectors": {},
                "labels": {}}

    def make_samples(self, level: str, parent: int, s0: int, s1: int) -> Dict[str, Any]:
        a = min(self.frame_of(s0), self.F.count - 1)
        b = max(a + 1, self.frame_of(s1))
        u = self.make(level, parent, a, min(b, self.F.count))
        u.update(start_sample=s0, end_sample=s1, start_ms=self.ms_of(s0), end_ms=self.ms_of(s1))
        return u


def _summary(v: Dict[str, float], name: str, x: np.ndarray, frames: np.ndarray, frame_s: float, light: bool) -> None:
    if not len(frames):
        return
    vals = x[frames]
    mean = float(vals.mean())
    v[name + "_mean"] = mean
    if light:
        return
    t = frames * frame_s
    t = t - t.mean()
    den = float((t * t).sum())
    v[name + "_std"] = float(np.sqrt(((vals - mean) ** 2).sum() / len(vals)))
    v[name + "_p10"] = _percentile(vals, 10)
    v[name + "_p90"] = _percentile(vals, 90)
    v[name + "_slope"] = float((t * (vals - mean)).sum()) / den if den > 0 else 0.0


def _curve(x: np.ndarray, a: int, b: int, points: int) -> List[float]:
    n = b - a
    out = [0.0] * points
    if n <= 0:
        return out
    if n >= points:
        for i in range(points):
            lo, hi = a + i * n // points, a + (i + 1) * n // points
            out[i] = float(x[lo:hi].mean())
    else:
        for i in range(points):
            pos = i * (n - 1) / (points - 1) if points > 1 else 0.0
            lo = int(math.floor(pos))
            hi = min(lo + 1, n - 1)
            out[i] = float(x[a + lo] + (x[a + hi] - x[a + lo]) * (pos - lo))
    return out


def _column_stat(m: np.ndarray, kept: int, a: int, b: int, std: bool) -> List[float]:
    if b <= a:
        return [0.0] * kept
    block = m[a:b, :kept]
    return (block.std(axis=0) if std else block.mean(axis=0)).tolist()


def _describe(A: _Analysis, u: Dict[str, Any]) -> None:
    F, s = A.F, A.s
    a = u["first_frame"]
    b = max(u["end_frame"], a + 1)
    light = A.light[u["level"]]
    v: Dict[str, float] = {"duration_ms": u["end_ms"] - u["start_ms"]}
    v.update(u["values"])
    u["values"] = v
    span = A.x[u["start_sample"]:u["end_sample"]].astype(np.float64)
    n = len(span)
    count = A.x.shape[1]
    v["peak_db"] = float(_db(float(np.abs(span).max()) if n else 0.0))
    v["rms_db"] = 10.0 * math.log10(max(float((span * span).sum()) / (n * count), 1e-12)) if n else -120.0
    if n > 0:
        channels = [span[:, c] for c in range(count)]
        measured = n >= 0.4 * F.sample_rate
        lufs, lra = measure_loudness(channels, F.sample_rate)
        if not measured:   # shorter than a block: the unit as its one block (levels.cpp: describe)
            lufs = block_loudness(channels, F.sample_rate)
        if lufs is not None:
            v["lufs"] = lufs
        if measured and lra is not None:
            v["lra"] = lra
        elif lufs is not None and n + int(1.5 * F.sample_rate) < 3.0 * F.sample_rate:   # too short for a range
            v["lra"] = 0.0
    _describe_width(u, A.stereo, light)

    frames = np.arange(a, b)
    lv = A.level[a:b]
    loudest = float(lv.max())
    sounding = frames[lv >= max(float(s["silence_db"]), loudest - 60.0)]
    if not len(sounding):
        sounding = frames
    _summary(v, "level", A.level, frames, A.frame_s, light)
    for name in ("centroid", "bandwidth", "rolloff", "flatness", "zcr"):
        _summary(v, name, getattr(F, name), sounding, A.frame_s, light)
    _summary(v, "flux", F.flux, frames, A.frame_s, light)
    if F.roughness is not None:
        _summary(v, "roughness", F.roughness, sounding, A.frame_s, light)

    e = F.rms[a:b] ** 2
    weight, moment = float(e.sum()), float((e * (frames - a)).sum())
    v["temporal_centroid_ms"] = 1000.0 * A.frame_s * moment / weight if weight > 0 else 0.0
    if F.harmonic is not None:
        h, p = float(F.harmonic[a:b].sum()), float(F.percussive[a:b].sum())
        v["harmonic_share"] = h / (h + p) if h + p > 0 else 0.0
    times = [o * A.frame_s * 1000.0 for o in A.onsets if a <= o < b]
    v["onset_count"] = float(len(times))
    kept = min(MFCC_KEPT, F.n_mfcc)
    vec = u["vectors"]
    if light:
        vec["mfcc_mean"] = _column_stat(F.mfcc, kept, a, b, False)
        if F.chroma is not None:
            vec["chroma_mean"] = _column_stat(F.chroma, 12, a, b, False)
        return
    seconds = (u["end_ms"] - u["start_ms"]) / 1000.0
    v["onset_density"] = len(times) / seconds if seconds > 0 else 0.0
    if len(times) >= 3:
        ioi = np.diff(times)
        mean = float(ioi.mean())
        v["ioi_mean_ms"] = mean
        v["ioi_cv"] = float(np.sqrt(((ioi - mean) ** 2).mean())) / mean if mean > 0 else 0.0
    vec["mfcc_mean"] = _column_stat(F.mfcc, kept, a, b, False)
    vec["mfcc_std"] = _column_stat(F.mfcc, kept, a, b, True)
    vec["mfcc_delta_mean"] = _column_stat(F.mfcc_delta, kept, a, b, False)
    vec["mfcc_delta_std"] = _column_stat(F.mfcc_delta, kept, a, b, True)
    vec["mfcc_delta2_mean"] = _column_stat(F.mfcc_delta2, kept, a, b, False)
    vec["mfcc_delta2_std"] = _column_stat(F.mfcc_delta2, kept, a, b, True)
    if F.chroma is not None:
        vec["chroma_mean"] = _column_stat(F.chroma, 12, a, b, False)
    points = int(s["curve_points"])
    vec["level_curve"] = _curve(A.level, a, b, points)
    vec["centroid_curve"] = _curve(F.centroid, a, b, points)
    vec["flux_curve"] = _curve(F.flux, a, b, points)
    if u["end_ms"] - u["start_ms"] >= float(s["texture_min_ms"]):
        _describe_texture(u, F, a, min(b, F.count), float(s["state_radius"]))
    # the envelope of every level, not only attacks and events: an attack when an onset is in its first 30 ms
    if "envelope" not in u["labels"]:
        end = min(b, F.count)
        near = max(1, _lround(0.03 / A.frame_s))
        i = bisect.bisect_left(A.onsets, a)
        has_attack = i < len(A.onsets) and A.onsets[i] < min(end, a + near)
        if end > a:
            _envelope_values(A, u, a, end, has_attack)


CHROMA_WEIGHT = 10.0    # levels.cpp: a pitch class from absent to loudest weighs as ~1 dB of level
NOVELTY_FLOOR = 100.0   # levels.cpp: added to the sides' spread, so a sound that hardly moves is not cut


def _novelty_blocks(A: _Analysis) -> Tuple[int, np.ndarray]:
    """(frames per block, blocks x features in their own units: MFCC 1-12, level dB, chroma x 10)
    (levels.cpp: novelty_blocks)."""
    F = A.F
    size = max(1, _lround(0.1 / A.frame_s))
    count = (F.count + size - 1) // size
    timbre = max(0, min(12, F.n_mfcc - 1))
    parts = [F.mfcc[:, 1:1 + timbre], np.maximum(A.level, float(A.s["silence_db"]))[:, None]]
    if F.chroma is not None:
        parts.append(CHROMA_WEIGHT * F.chroma)
    feats = np.hstack(parts)
    Bv = np.zeros((count, feats.shape[1]))
    for k in range(count):
        a, b = k * size, min(k * size + size, F.count)
        Bv[k] = (feats[a:b] / (b - a)).sum(axis=0)
    return size, Bv


def _spread(Bv: np.ndarray, first: int, step: int, count: int, weights: Optional[np.ndarray]) -> Tuple[np.ndarray, float]:
    """(weighted mean, weighted mean squared distance to it) of `count` blocks from `first`, `step` apart
    (levels.cpp: spread)."""
    rows = Bv[first + step * np.arange(count)]
    w = np.ones(count) if weights is None else np.asarray(weights[:count], dtype=np.float64)
    total = float(w.sum())
    if total <= 0:
        return np.zeros(Bv.shape[1]), 0.0
    mean = (w[:, None] * rows).sum(axis=0) / total
    return mean, float((w[:, None] * (rows - mean) ** 2).sum()) / total


def _contrast(p: Tuple[np.ndarray, float], q: Tuple[np.ndarray, float]) -> float:
    """How different two stretches are (levels.cpp: contrast)."""
    return float(((p[0] - q[0]) ** 2).sum()) / (p[1] + q[1] + NOVELTY_FLOOR)


def _section_floor(seconds: float, hi: float, lo: float) -> float:
    f = (math.log(max(seconds, 1e-3)) - math.log(8.0)) / (math.log(120.0) - math.log(8.0))
    return hi + (lo - hi) * min(1.0, max(0.0, f))


def _section_boundaries(A: _Analysis, size: int, Bv: np.ndarray) -> List[Tuple[int, float]]:
    """Section boundaries in frames, each with its contrast (levels.cpp: section_boundaries)."""
    out: List[Tuple[int, float]] = []
    n = len(Bv)
    L = max(1, _lround(float(A.s["novelty_ms"]) / 2000.0 / (size * A.frame_s)))
    if n < 2 * L:
        return out
    sigma = L / 2.0
    taper = np.exp(-((np.arange(L) + 0.5) ** 2) / (2 * sigma * sigma))
    nov = np.zeros(n)
    for i in range(L, n - L + 1):
        nov[i] = _contrast(_spread(Bv, i - 1, -1, L, taper), _spread(Bv, i, 1, L, taper))
    floor = _section_floor(A.samples / A.F.sample_rate, float(A.s["section_floor_short"]), float(A.s["section_floor_long"]))
    for i in range(L, n - L + 1):
        if nov[i] < floor:
            continue
        if nov[i] < float(nov[max(0, i - L):min(n - 1, i + L) + 1].max()):
            continue
        if out and out[-1][0] // size >= i - L:
            continue
        out.append((i * size, float(nov[i])))
    return out


def _form_letter(k: int) -> str:
    return chr(ord("A") + k) if k < 26 else "Z" + str(k - 25)


def _envelope(A: _Analysis, a: int, b: int, has_attack: bool) -> Tuple[int, int, int, float]:
    """(attack_end, release_start, reattacks, attack_ms) of frames [a, b) (levels.cpp: envelope)."""
    L = A.level
    p = a + int(np.argmax(L[a:b]))
    M = float(L[p])
    reach = a
    while reach < p and L[reach] < M - 3.0:
        reach += 1
    attack_end = a if (reach == a and not has_attack) else reach + 1
    from20 = a
    while from20 < reach and L[from20] < M - 20.0:
        from20 += 1
    attack_ms = (reach - from20) * A.frame_s * 1000.0
    w = max(1, _lround(0.2 / A.frame_s))
    r = attack_end
    sustain_db, decay = float(A.s["sustain_db"]), float(A.s["decay_db_per_s"])
    while r < b:
        ahead = min(r + w, b - 1)
        slope = (L[ahead] - L[r]) / ((ahead - r) * A.frame_s) if ahead > r else 0.0
        if L[r] < M - sustain_db or slope < -decay:
            break
        r += 1
    if (r - attack_end) * A.frame_s * 1000.0 < float(A.s["min_sustain_ms"]):
        r = attack_end
    reattacks = 0
    high = low = float(L[a])
    fell = False
    for f in range(a, b):
        x = float(L[f])
        if not fell:
            high = max(high, x)
            if x <= high - 6.0:
                fell, low = True, x
        else:
            low = min(low, x)
            if x >= low + 6.0:
                reattacks += 1
                fell, high = False, x
    return attack_end, r, reattacks, attack_ms


def _envelope_values(A: _Analysis, u: Dict[str, Any], a: int, b: int, has_attack: bool) -> None:
    attack_end, release_start, reattacks, attack_ms = _envelope(A, a, b, has_attack)
    ms = A.frame_s * 1000.0
    v = u["values"]
    v["attack_ms"] = attack_ms
    v["log_attack"] = math.log10(max(attack_ms / 1000.0, A.frame_s))
    v["sustain_ms"] = (release_start - attack_end) * ms
    v["release_ms"] = (b - release_start) * ms
    v["reattacks"] = float(reattacks)
    u["labels"]["envelope"] = "iterative" if reattacks >= 2 else "sustained" if release_start > attack_end else "impulse"
    return attack_end, release_start


def analyse_levels(F: Frames, x: np.ndarray, s: Dict[str, Any], levels: Sequence[str],
                   attacks: Optional[List[Tuple[int, int]]] = None) -> List[Dict[str, Any]]:
    """Every unit of a sound, file first, then sections, events, phases, attacks, grid (levels.cpp:
    analyse_levels). x (frames, channels) float32; F the frames of its mono mix."""
    A = _Analysis(F, x, s)
    T = F.count
    units = [A.make("file", -1, 0, T)]
    units[0]["values"]["tuning"] = F.tuning
    sections, events, phases, grid = ("section" in levels), ("event" in levels), ("phase" in levels), ("grid" in levels)
    bounds, strength = [0], [0.0]
    size, Bv = 1, None
    if sections:
        size, Bv = _novelty_blocks(A)
        snap = _lround(float(s["snap_ms"]) / 1000.0 / A.frame_s)
        silence = float(s["silence_db"])
        hush = [f for f in range(1, T) if A.level[f] < silence and A.level[f - 1] >= silence]

        def nearest(at, frame):
            dist, best = snap + 1, frame
            for o in at:
                d = abs(o - frame)
                if d < dist:
                    dist, best = d, o
            return dist <= snap, best

        for frame, nov in _section_boundaries(A, size, Bv):
            ok, best = nearest(A.onsets, frame)
            if not ok:
                ok2, best2 = nearest(hush, frame)
                best = best2 if ok2 else frame
            if bounds[-1] < best < T:
                bounds.append(best)
                strength.append(nov)
    bounds.append(T)
    silence = float(s["silence_db"])
    # the sections: the spans that sound, when two of them sound at least (levels.cpp)
    section_at = [0] * (len(bounds) - 1)
    if sections:
        sounding = [k for k in range(len(bounds) - 1) if float(A.level[bounds[k]:bounds[k + 1]].max()) >= silence]
        if len(sounding) < 2:
            sounding = []
        count = len(Bv)
        spreads = []
        for k in sounding:
            u = A.make("section", 0, bounds[k], bounds[k + 1])
            u["values"]["novelty"] = strength[k]
            section_at[k] = len(units)
            units.append(u)
            a = min(count - 1, bounds[k] // size)
            b = max(a + 1, min(count, (bounds[k + 1] + size - 1) // size))
            spreads.append(_spread(Bv, a, 1, b - a, None))
        letter, letters = [0] * len(spreads), 0
        for k in range(len(spreads)):
            repeats, best = -1, -1.0
            for j in range(k):
                similar = 1.0 / (1.0 + _contrast(spreads[k], spreads[j]))
                if similar > best:
                    best, repeats = similar, j
            u = units[section_at[sounding[k]]]
            u["values"]["repeats"] = float(repeats)
            u["values"]["repeat_similarity"] = best if repeats >= 0 else 0.0
            if repeats >= 0 and best >= float(s["repeat_similarity"]):
                letter[k] = letter[repeats]
            else:
                letter[k], letters = letters, letters + 1
            u["labels"]["form"] = _form_letter(letter[k])

    def section_of(frame: int) -> int:   # the section unit a frame is in, 0 (the file) when none
        k = bisect.bisect_right(bounds, frame) - 1
        return section_at[min(k, len(section_at) - 1)]

    if events:
        cuts = sorted(set(bounds) | set(A.onsets))
        onset_set = set(A.onsets)
        later = []
        for k in range(len(cuts) - 1):
            a, b = cuts[k], cuts[k + 1]
            if a >= T:
                break
            has_attack = a in onset_set
            if not has_attack:
                while a < b and A.level[a] < silence:
                    a += 1
            heard = a
            while heard < b and A.level[heard] < silence:
                heard += 1
            if heard >= b:
                continue
            for f in range(heard + 1, b):
                if A.level[f] < silence:
                    b = f
                    break
            if not has_attack and (b - a) * A.frame_s * 1000.0 < float(s["min_event_ms"]):
                continue
            u = A.make("event", section_of(a), a, b)
            u["values"]["has_attack"] = 1.0 if has_attack else 0.0
            attack_end, release_start = _envelope_values(A, u, a, b, has_attack)
            position = len(units)
            units.append(u)
            if phases:
                for name, (p0, p1) in (("attack", (a, attack_end)), ("sustain", (attack_end, release_start)),
                                       ("release", (release_start, b))):
                    if p1 <= p0:
                        continue
                    ph = A.make("phase", position, p0, p1)
                    ph["labels"]["phase"] = name
                    later.append(ph)
        units.extend(later)

    if "attack" in levels and attacks is not None:
        for a, b in attacks:
            b = min(b, T)
            if a >= b:
                continue
            parent = section_of(a)
            if parent > 0 and b > units[parent]["end_frame"]:
                parent = 0
            u = A.make("attack", parent, a, b)
            _envelope_values(A, u, a, b, True)
            units.append(u)

    if grid and float(s["grid_ms"]) > 0 and float(s["grid_hop_ms"]) > 0:
        duration = A.ms_of(A.samples)
        k = 0
        while True:
            start = k * float(s["grid_hop_ms"])
            k += 1
            if start >= duration:
                break
            s0 = _lround(start * F.sample_rate / 1000.0)
            s1 = _lround(min(start + float(s["grid_ms"]), duration) * F.sample_rate / 1000.0)
            if s1 <= s0:
                break
            g = A.make_samples("grid", 0, s0, min(s1, A.samples))
            hi = min(max(g["end_frame"], g["first_frame"] + 1), len(A.level))
            loudest = float(A.level[g["first_frame"]:hi].max()) if hi > g["first_frame"] else -1e9
            if loudest < silence:
                continue
            units.append(g)

    for u in units:
        _describe(A, u)
    return units


# ── Attacks and layers (layers.cpp) ────────────────────────────────────────── #

def _onsets_of(M: np.ndarray, sr: float, n_fft: int, hop: int, n_mels: int) -> Tuple[np.ndarray, List[int]]:
    """A part's onset strength and onsets as segment.py's features() finds them (log-mel, no top_db)."""
    mel = 10.0 * np.log10(np.maximum((M * M) @ mel_filters(sr, n_fft, n_mels).T, 1e-10))
    flux = onset_strength(mel, n_fft, hop)
    return flux, onset_detect(flux, sr, hop)


def _level_of(M: np.ndarray, n_fft: int) -> np.ndarray:
    """librosa.feature.rms(S=magnitude) in dB."""
    x = M * M
    total = x.sum(axis=1) - 0.5 * x[:, 0] - 0.5 * x[:, -1]
    return _db(np.sqrt(2.0 * total / (float(n_fft) * n_fft)))


def _rises(flux: np.ndarray, onsets: List[int], level: np.ndarray, peak: float, silence: float, sr: float,
           hop: int) -> List[Tuple[int, float]]:
    fps = sr / hop
    w = max(1, int(0.06 * fps))
    T = len(level)
    m = min(T, len(flux))
    sounding = flux[:m][level[:m] >= max(silence, peak - 40)]
    usual = max(float(np.median(sounding)) if len(sounding) else 0.0, 1e-6)

    def span_max(a, b):
        return float(level[a:min(b + 1, T)].max()) if a < T else -1e9

    frames = []
    if T and span_max(0, w) >= max(silence, peak - 20):
        frames.append(0)
    frames += [o for o in onsets if w < o < T]
    out = []
    for o in frames:
        before = silence if o == 0 else float(level[o - w:o + 1].min())
        after = span_max(o, o + w)
        if after < max(silence, peak - 40):
            continue
        rise = after - max(before, silence)
        jump = rise
        if o > 0:
            e = max(0.0, float(flux[o:min(o + 4, len(flux))].max())) if o < len(flux) else 0.0
            jump = 10.0 * math.log10(max(e, 1e-9) / usual)
        out.append((o, max(rise, jump)))
    return out


def _attack_floor(seconds: float, hi: float = 9.0, lo: float = 5.0) -> float:
    f = (math.log(max(seconds, 1e-3)) - math.log(2.0)) / (math.log(60.0) - math.log(2.0))
    return hi + (lo - hi) * min(1.0, max(0.0, f))


FRAGMENT_GAP_S = 0.05   # a tail this near the next attack was cut off by it (layers.cpp)


def attack_spans(M: np.ndarray, samples: int, rate: float, s: Dict[str, Any]) -> List[Tuple[int, int]]:
    """The attack level's spans in frames, from the mono sound's STFT magnitudes M (layers.cpp: attack_spans)."""
    n_fft, hop = int(s["n_fft"]), int(s["hop"])
    flux, onsets = _onsets_of(M, rate, n_fft, hop, int(s["n_mels"]))
    level = _level_of(M, n_fft)
    peak = float(level.max())
    fps, dur, min_s = rate / hop, samples / rate, float(s["min_attack_ms"]) / 1000.0
    silence = float(s["silence_db"])
    cands = [(o / fps, st) for o, st in _rises(flux, onsets, level, peak, silence, rate, hop)]
    floor = _attack_floor(dur, float(s["attack_floor_short"]), float(s["attack_floor_long"]))
    bounds = [0.0, dur]
    for t, st in sorted(cands, key=lambda c: -c[1]):
        if st < floor:
            break
        i = bisect.bisect_left(bounds, t)
        if i == 0 or i >= len(bounds):
            continue
        if t - bounds[i - 1] < min_s or bounds[i] - t < min_s:
            continue
        bounds.insert(i, t)
    strong = [t for t, st in cands if st >= floor]
    if not strong:
        return []
    first = min(strong)
    out = []
    for k in range(len(bounds) - 1):
        a, b = bounds[k], bounds[k + 1]
        if b <= first + 1e-6:
            continue
        a = max(a, first)
        fa = int(a * fps)
        fb = max(fa + 1, int(b * fps))
        before_cut = k + 2 < len(bounds)   # the last frames before a cut already hear the next attack
        if before_cut:
            fb = max(fa + 1, fb - (n_fft // (2 * hop) + 1))
        span = level[fa:min(fb, len(level))]
        if not len(span):
            continue
        under = max(silence, float(span.max()) - 45.0)
        on = np.flatnonzero(span >= under)
        if not len(on):
            continue
        ta, tb = a + on[0] / fps, min(b, a + (on[-1] + 1) / fps)
        if tb - ta < 0.03:
            continue
        cut = before_cut and b - tb < FRAGMENT_GAP_S   # a fragment: the next attack cuts it off
        if cut and (tb - ta) * 1000.0 < float(s["attack_fragment_ms"]):
            continue
        f0 = _lround(ta * fps)
        out.append((f0, max(f0 + 1, _lround(tb * fps))))
    return out


def _corpus_module():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library")
    if here not in sys.path:
        sys.path.insert(0, here)
    import audio_corpus
    return audio_corpus


def split_layers(x: np.ndarray, rate: float, s: Dict[str, Any], mix: Optional[Frames]) -> Tuple[bool, str, List[Dict[str, Any]]]:
    """(kept, why, layers) as layers.cpp's split_layers with a mix (the database's gate): the layers from
    audio_corpus.split_layers (Python's own parity of layers.cpp), each {"index", "name", "share", "y"}."""
    if len(x) / rate * 1000.0 <= float(s["layer_min_ms"]):
        return False, "short", []
    layers = _corpus_module().split_layers(x, s, rate)
    if s["layer_method"] == "nmf":
        return (True, "kept", layers) if len(layers) >= 2 else (False, "one layer", [])
    if mix is None:
        return True, "kept", layers
    if layers[0]["share"] < float(s["layer_min_harmonic"]):
        return False, "hardly any harmonic part", []
    n_fft, hop = int(s["n_fft"]), int(s["hop"])
    pm = np.zeros(len(x), dtype=np.float32)
    for c in range(x.shape[1]):
        pm += layers[1]["y"][:, c] / np.float32(x.shape[1])
    pmag = np.abs(_stft(pm, n_fft, hop))
    flux, onsets = _onsets_of(pmag, rate, n_fft, hop, int(s["n_mels"]))
    lp, lm = _level_of(pmag, n_fft), _level_of(mix.magnitude, n_fft)
    peak = float(lm.max())
    floor = _attack_floor(len(x) / rate)
    w = max(1, int(0.06 * rate / hop))
    heard = 0
    for o, strength in _rises(flux, onsets, lp, peak, float(s["silence_db"]), rate, hop):
        if strength < floor:
            continue
        if float(lp[o:o + w + 1].max()) >= float(lm[o:o + w + 1].max()) - float(s["layer_heard_db"]):
            heard += 1
    if not heard:
        return False, "no hit heard", []
    return True, "kept", layers


def _mono(x: np.ndarray) -> np.ndarray:
    """The channels' mean as the core makes it (each channel / count, summed in float32)."""
    mono = np.zeros(len(x), dtype=np.float32)
    for c in range(x.shape[1]):
        mono += x[:, c] / np.float32(x.shape[1])
    return mono


def layer_units(layers: List[Dict[str, Any]], rate: float, s: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Each layer described as a whole file, level layer, parent the file (layers.cpp: layer_units)."""
    out = []
    for k, l in enumerate(layers):
        y = np.asarray(l["y"], dtype=np.float32)
        F = analyse_frames(_mono(y), rate, s)
        u = analyse_levels(F, y, s, ["file"])[0]
        u["level"], u["parent"] = "layer", 0
        u["labels"]["layer"] = l["name"]
        u["values"]["layer_index"] = float(k + 1)
        u["values"]["share"] = float(l["share"])
        u["values"]["share_db"] = 10.0 * math.log10(max(float(l["share"]), 1e-12))
        out.append(u)
    return out


# ── Models (models.cpp, through listen.py) ─────────────────────────────────── #

_models: Dict[Tuple[str, str], Any] = {}


def _model(kind: str, name: str, warn: List[str]):
    """listen.py's model `name` (a name of models/catalog.toml), loaded once; None (said in warn) when
    it is not downloaded or fails."""
    key = (kind, name)
    if key in _models:
        return _models[key]
    from bach_mcp.audio_processing import listen
    from bach_mcp.config import AudioConfig
    folder = AudioConfig().model_path(name)
    model = None
    if not listen.available(folder):
        warn.append(f"{kind} {name} not loaded (not downloaded): download it with  python py/main.py download {name}")
    else:
        try:
            model = {"tagger": listen.Tagger, "clap": listen.Clap, "pitch": listen.Pitch}[kind](folder)
            if kind == "tagger":
                csv = next((os.path.join(folder, n) for n in ("class_labels_indices.csv", "labels.csv")
                            if os.path.isfile(os.path.join(folder, n))), None) or listen._first(folder, ".csv")
                model.label_names = _label_names(csv)
        except Exception as exc:  # noqa: BLE001 — a model that fails is left out, as the core leaves it
            warn.append(f"{kind} {name} not loaded ({exc})")
    _models[key] = model
    return model


def _tag_scores(tagger, mono: np.ndarray, rate: float, windows: int) -> Optional[np.ndarray]:
    """Every label's score in the model's label order, the highest of up to `windows` windows (as
    bachmcp.onnx's Model::analyse for a tagger)."""
    from bach_mcp.audio_processing import listen
    y = listen._mono(mono, rate, listen.TAGGER_SR)
    if not y.size:
        return None
    scores = np.zeros(len(tagger.label_names), dtype=np.float32)
    for w in _windows(y, int(10.0 * listen.TAGGER_SR), windows):
        w = np.pad(w, (0, max(0, listen.TAGGER_MIN - len(w))))
        stream = tagger.model.create_stream()
        stream.accept_waveform(listen.TAGGER_SR, w)
        for event in tagger.model.compute(stream):
            if 0 <= event.index < len(scores):
                scores[event.index] = max(scores[event.index], np.float32(event.prob))
    return scores


def _label_names(csv: str) -> List[str]:
    """A labels .csv (index,mid,display_name): the display names in index order, as the onnx core reads them."""
    names = []
    with open(csv, encoding="utf-8") as f:
        for line in f.read().splitlines()[1:]:
            if not line:
                continue
            a = line.find(",")
            b = -1 if a < 0 else line.find(",", a + 1)
            name = line if b < 0 else line[b + 1:]
            if len(name) >= 2 and name[0] == '"' and name[-1] == '"':
                name = name[1:-1]
            names.append(name)
    return names


def _windows(y: np.ndarray, size: int, count: int) -> List[np.ndarray]:
    if len(y) <= size or count <= 1:
        return [y[:size] if len(y) > size else y]
    return [y[int((len(y) - size) * i / (count - 1)):int((len(y) - size) * i / (count - 1)) + size] for i in range(count)]


def _clap_embed(clap, mono: np.ndarray, rate: float, windows: int) -> Optional[np.ndarray]:
    """listen.Clap.embed with `windows` windows (the database's setting)."""
    from bach_mcp.audio_processing import listen
    y = listen._mono(mono, rate, clap.sr)
    if not y.size:
        return None
    found = []
    for w in _windows(y, int(clap.seconds * clap.sr), windows):
        if clap.manifest:
            w = np.pad(w, (0, max(0, clap.min_samples - len(w))))
            feeds = {clap.manifest["audio"]["input"]: w[None].astype(np.float32)}
        else:
            features = {"input_features": clap.extractor(w)}
            feeds = {i.name: listen._as(features[i.name], i.type) for i in clap.audio.get_inputs() if i.name in features}
        found.append(listen._unit(listen._embedding(clap.audio, feeds)))   # each window's at unit length
    total = np.sum(found, axis=0)
    return total / max(float(np.linalg.norm(total)), 1e-12)


def _midicents(hz):
    return 6900.0 + 1200.0 * np.log2(np.asarray(hz, dtype=np.float64) / 440.0)


PITCH_HEARD_S = 0.064   # PENN hears 128 ms around each value's time (models.cpp)


def _heard_inside(u: Dict[str, Any], t: Dict[str, Any]) -> bool:
    """Does the file's track hear the unit: a value whose whole window lies inside it (models.cpp)?"""
    at = np.asarray(t["at"], dtype=np.float64)
    lo, hi = u["start_ms"] / 1000.0 + PITCH_HEARD_S, u["end_ms"] / 1000.0 - PITCH_HEARD_S
    i = int(np.searchsorted(at, lo - 1e-9, side="left"))
    return i < len(at) and float(at[i]) <= hi + 1e-9


def _describe_pitch(u: Dict[str, Any], t: Dict[str, Any], s: Dict[str, Any]) -> None:
    hz, per, level, at = t["hz"], t["periodicity"], t["level"], t["at"]
    count = len(hz)
    if count == 0:
        return
    step_ms = float(t["step"])
    a, b = 0, count
    while a < count and at[a] * 1000.0 < u["start_ms"]:
        a += 1
    while b > a and at[b - 1] * 1000.0 >= u["end_ms"]:
        b -= 1
    if a >= b:
        a = min(count - 1, int((u["start_ms"] + u["end_ms"]) / 2 / step_ms))
        b = a + 1
    silence, threshold = float(s["silence_db"]), float(s["pitch_threshold"])
    loudest = float(np.max(level[a:b]))
    floor = max(silence, loudest - 60.0)
    sounding = lambda i: float(level[i]) >= floor   # noqa: E731
    pitched = lambda i: sounding(i) and float(per[i]) >= threshold   # noqa: E731
    periodicity, pitch, when = [], [], []
    for i in range(a, b):
        if loudest >= silence and not sounding(i):
            continue
        periodicity.append(float(per[i]))
        if not pitched(i):
            continue
        pitch.append(float(_midicents(float(hz[i]))))
        when.append(float(at[i]))
    v = u["values"]
    p = np.array(periodicity)
    v["periodicity_mean"] = float(p.mean())
    v["pitched"] = len(pitch) / len(periodicity)
    if pitch:
        v["pitch"] = _percentile(pitch, 50)
    if u["level"] in s["light_levels"]:
        return
    v["periodicity_std"] = float(np.sqrt(((p - p.mean()) ** 2).mean()))
    v["periodicity_p10"] = _percentile(p, 10)
    v["periodicity_p90"] = _percentile(p, 90)
    if pitch:
        pm, tm = np.array(pitch), np.array(when)
        dp, dt = pm - pm.mean(), tm - tm.mean()
        den = float((dt * dt).sum())
        v["pitch_std"] = float(np.sqrt((dp * dp).mean()))
        v["pitch_p10"] = _percentile(pm, 10)
        v["pitch_p90"] = _percentile(pm, 90)
        v["pitch_slope"] = float((dt * dp).sum()) / den if den > 0 else 0.0
    points = int(s["curve_points"])
    n = b - a
    pitch_curve, periodicity_curve = [0.0] * points, [0.0] * points
    for k in range(points):
        lo, hi = a + k * n // points, a + (k + 1) * n // points
        if hi <= lo:
            hi = lo + 1
        here = [float(_midicents(float(hz[i]))) for i in range(lo, hi) if pitched(i)]
        periodicity_curve[k] = float(np.sum(per[lo:hi].astype(np.float64))) / (hi - lo)
        if here:
            pitch_curve[k] = _percentile(here, 50)
    u["vectors"]["pitch_curve"] = pitch_curve
    u["vectors"]["periodicity_curve"] = periodicity_curve


def describe_parts(parts: Sequence[str], units: List[Dict[str, Any]], mono: np.ndarray, rate: float,
                   layer_monos: Dict[int, np.ndarray], s: Dict[str, Any], warn: List[str]) -> List[str]:
    """The model parts (tags, clap, pitch) added to `units` (file first; layer units hear their own
    layer, by index into `layer_monos`). The parts made (a part whose model is "none" counts as made)."""
    made = []
    for part in parts:
        key = {"tags": "tagger", "clap": "clap", "pitch": "pitch"}[part]
        name = s[key]
        if name == "none":
            made.append(part)
            continue
        model = _model(key, name, warn)
        if model is None:
            continue
        if part == "tags":
            scores = _tag_scores(model, mono, rate, int(s["windows"]))
            if scores is not None:
                labels = model.label_names
                order = sorted(range(len(scores)), key=lambda i: -float(scores[i]))   # stable, as the core's
                best = []
                for i in order:
                    if len(best) >= int(s["tag_count"]) or float(scores[i]) < np.float32(s["tag_threshold"]):
                        break
                    best.append((labels[i] if i < len(labels) else str(i), float(scores[i])))
                f = units[0]
                if best:
                    f["labels"]["tag"] = best[0][0]
                    f["values"]["tag_score"] = best[0][1]
                f["labels"]["tags"] = json.dumps([{"label": l, "score": sc} for l, sc in best], separators=(",", ":"),
                                                 ensure_ascii=False)
                f["vectors"]["tag_scores"] = scores.astype(np.float64).tolist()
        elif part == "clap":
            for u in units:
                if u["level"] not in s["clap_levels"] or u["end_ms"] - u["start_ms"] < float(s["clap_min_ms"]):
                    continue
                source = layer_monos.get(int(u["values"].get("layer_index", 0))) if u["level"] == "layer" else mono
                if source is None:
                    continue
                a, b = min(u["start_sample"], len(source)), min(u["end_sample"], len(source))
                if b <= a:
                    continue
                e = _clap_embed(model, source[a:b], rate, int(s["windows"]))
                if e is not None:
                    u["vectors"]["clap"] = e.astype(np.float64).tolist()
        else:
            tracks: Dict[int, Any] = {0: model.track(mono, rate, float(s["pitch_step_ms"]))}
            for u in units:
                index = int(u["values"].get("layer_index", 0)) if u["level"] == "layer" else 0
                if index not in tracks:
                    tracks[index] = model.track(layer_monos[index], rate, float(s["pitch_step_ms"])) if index in layer_monos else None
                t = tracks[index]
                if t is None:
                    continue
                source = mono if index == 0 else layer_monos[index]
                a, b = min(u["start_sample"], len(source)), min(u["end_sample"], len(source))
                if _heard_inside(u, t) or b <= a:
                    _describe_pitch(u, t, s)
                    continue
                # heard on its own: one value in its middle from its own sound (models.cpp)
                own = model.track(source[a:b], rate, 1000.0 * (b - a) / rate)
                if own is None:
                    _describe_pitch(u, t, s)
                    continue
                own = dict(own, at=np.asarray(own["at"], dtype=np.float64) + a / rate)
                _describe_pitch(u, own, s)
        made.append(part)
    return made


# ── The whole analysis ─────────────────────────────────────────────────────── #

def resample(x: np.ndarray, sr: float, rate: float) -> np.ndarray:
    """x (frames, channels) from sr to rate (soxr HQ), llround(frames * rate / sr) long (as the core's)."""
    x = np.asarray(x, dtype=np.float32)
    x = x[:, None] if x.ndim == 1 else x
    if not len(x) or float(sr) == float(rate):
        return np.ascontiguousarray(x)
    import soxr
    y = soxr.resample(x, float(sr), float(rate), quality="HQ").astype(np.float32)
    y = y[:, None] if y.ndim == 1 else y
    n = _lround(len(x) * float(rate) / float(sr))
    if len(y) < n:
        y = np.vstack([y, np.zeros((n - len(y), y.shape[1]), dtype=np.float32)])
    return np.ascontiguousarray(y[:n])


def _analyse(x: np.ndarray, sr: float, s: Dict[str, Any], parts: Sequence[str], warn: List[str]) -> Dict[str, Any]:
    """The whole analysis of x: {"units", "rate", "channels", "duration_ms", "made", "mono", "layers"}."""
    x = np.asarray(x, dtype=np.float32)
    x = x[:, None] if x.ndim == 1 else x
    rate = float(s["rate"]) or float(sr)
    x = resample(x, sr, rate)
    if not len(x):
        raise ValueError("no sound")
    mono = _mono(x)
    F = analyse_frames(mono, rate, s)
    levels = s["levels"]
    spans = attack_spans(F.magnitude, len(mono), rate, s) if "attack" in levels else None
    units = analyse_levels(F, x, s, levels, spans)
    layers: List[Dict[str, Any]] = []
    if "layer" in levels:
        _, _, layers = split_layers(x, rate, s, F)
        lu = layer_units(layers, rate, s)
        units[0]["values"]["layers"] = float(max(1, len(lu)))
        units += lu
    layer_monos = {k + 1: _mono(np.asarray(l["y"], dtype=np.float32)) for k, l in enumerate(layers)}
    made = ["base"] + describe_parts([p for p in parts if p != "base"], units, mono, rate, layer_monos, s, warn)
    return {"units": units, "rate": rate, "channels": x.shape[1], "duration_ms": 1000.0 * len(x) / rate,
            "made": made}


def _public(u: Dict[str, Any]) -> Dict[str, Any]:
    return {"level": u["level"], "parent": u["parent"], "start_ms": u["start_ms"], "end_ms": u["end_ms"],
            "values": dict(u["values"]), "vectors": dict(u["vectors"]), "labels": dict(u["labels"])}


def analyse(x: np.ndarray, sr: float, settings: Optional[Dict[str, Any]] = None, models: bool = True) -> List[Dict[str, Any]]:
    """The units of a sound as bachmcp.database's core makes them: x float32 (frames, channels) at sr,
    analysed at the settings' rate. Each {"level", "parent" (an index in the list, -1 for the file),
    "start_ms", "end_ms", "values", "vectors", "labels"}, in the core's order (file, sections, events,
    phases, attacks, grid, layers). models=False: no tags, CLAP or pitch; a model not downloaded is left
    out with a warning (warnings.warn), as the core leaves it out."""
    s = normal_settings(settings)
    warn: List[str] = []
    done = _analyse(x, sr, s, ["base", "tags", "clap", "pitch"] if models else ["base"], warn)
    for w in warn:
        warnings.warn(w)
    return [_public(u) for u in done["units"]]


# ── The database (store.cpp) ───────────────────────────────────────────────── #

def _whole(k: str) -> bool:
    return k.endswith("_ms") or k in ("pitch", "pitch_p10", "pitch_p90") or k.startswith(("centroid_", "bandwidth_", "rolloff_"))


def _round(v: float) -> float:
    return float(math.floor(abs(v) + 0.5) * (1 if v >= 0 else -1))


def _q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _now() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


class MirrorDatabase:
    """A .db with bachmcp.database's schema, analysed by the mirror: audio_corpus.Corpus reads it as any
    database. update(sounds) keeps it as the list given: new or changed sounds (by hash) analysed, a
    sound moved to another path keeps its analysis, the others stay untouched, unlisted ones go."""

    def __init__(self, path: str, settings: Optional[Dict[str, Any]] = None) -> None:
        self.path = os.path.abspath(path)
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
            CREATE TABLE IF NOT EXISTS sources(path TEXT PRIMARY KEY, folder INTEGER, recursive INTEGER);
            CREATE TABLE IF NOT EXISTS excluded(path TEXT PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS files(
                id INTEGER PRIMARY KEY, path TEXT UNIQUE NOT NULL, name TEXT, size INTEGER, mtime REAL,
                hash TEXT, version INTEGER DEFAULT 0, settings_id INTEGER, core TEXT, state TEXT,
                rate REAL, channels INTEGER, duration_ms REAL, analysed TEXT, error TEXT);
            CREATE INDEX IF NOT EXISTS files_hash ON files(hash);
            CREATE TABLE IF NOT EXISTS units(
                id INTEGER PRIMARY KEY, file INTEGER NOT NULL REFERENCES files(id) ON DELETE CASCADE,
                level TEXT NOT NULL, parent INTEGER, start_ms REAL, end_ms REAL);
            CREATE INDEX IF NOT EXISTS units_file ON units(file);
            CREATE INDEX IF NOT EXISTS units_level ON units(level);
            CREATE INDEX IF NOT EXISTS units_parent ON units(parent);
            CREATE TABLE IF NOT EXISTS parts(
                file INTEGER NOT NULL REFERENCES files(id) ON DELETE CASCADE, part TEXT NOT NULL,
                fingerprint TEXT, seconds REAL, PRIMARY KEY(file, part)) WITHOUT ROWID;
            CREATE TABLE IF NOT EXISTS working(path TEXT PRIMARY KEY, attempts INTEGER NOT NULL DEFAULT 0, started TEXT);
        """)
        meta = dict(self.db.execute("SELECT key, value FROM meta"))
        if not meta.get("schema"):
            self.settings = normal_settings(settings)
            self.settings_id = 1
            with self.db:
                for k, v in (("schema", str(SCHEMA)), ("core", VERSION), ("settings", settings_json(self.settings)),
                             ("settings_id", "1"), ("created", _now()), ("vectors", "float16")):
                    self._meta(k, v)
        else:
            self.settings = normal_settings(json.loads(meta.get("settings") or "{}"))
            self.settings_id = int(meta.get("settings_id") or 1)
            if settings is not None and normal_settings(settings) != self.settings:
                self.settings = normal_settings(settings)
                self.settings_id += 1
                with self.db:
                    self._meta("settings", settings_json(self.settings))
                    self._meta("settings_id", str(self.settings_id))
        self.half = (meta.get("vectors") or "float16") == "float16"
        self.fingerprints = {p[0]: fingerprint(self.settings, p[0]) for p in PARTS}
        with self.db:
            for p, f in self.fingerprints.items():
                self._meta("part_" + p, f)
        self.columns = {r[1] for r in self.db.execute("PRAGMA table_info(units)")}
        self.warnings: List[str] = []

    def __enter__(self) -> "MirrorDatabase":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        if self.db is not None:
            try:
                self.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            finally:
                self.db.close()
                self.db = None

    def _meta(self, key: str, value: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO meta(key, value) VALUES(?, ?)", (key, value))

    def _ensure(self, units: List[Dict[str, Any]]) -> None:
        for u in units:
            for kind, sql in (("values", "REAL"), ("labels", "TEXT"), ("vectors", "BLOB")):
                for k in u[kind]:
                    if k not in self.columns:
                        self.db.execute(f"ALTER TABLE units ADD COLUMN {_q(k)} {sql}")
                        self.columns.add(k)

    def _cells(self, u: Dict[str, Any]) -> Tuple[List[str], List[Any]]:
        names, cells = [], []
        for k, v in u["values"].items():
            names.append(k)
            v = float(v)
            cells.append(_round(v) if _whole(k) and math.isfinite(v) else (v if math.isfinite(v) else None))
        for k, v in u["labels"].items():
            names.append(k)
            cells.append(str(v))
        for k, v in u["vectors"].items():
            names.append(k)
            cells.append(np.asarray(v, dtype=np.float64).astype("<f2" if self.half else "<f4").tobytes())
        return names, cells

    def _wanted(self, models: bool) -> List[str]:
        return ["base", "tags", "clap", "pitch"] if models else ["base"]

    def _stale(self, file_id: int, wanted: Sequence[str]) -> List[str]:
        have = dict(self.db.execute("SELECT part, fingerprint FROM parts WHERE file = ?", (file_id,)))
        stale = [p for p in wanted if have.get(p) != self.fingerprints[p]]
        return list(wanted) if "base" in stale else stale

    def update(self, sounds: Sequence[Tuple[str, np.ndarray, float, Optional[str]]], models: bool = True) -> Dict[str, Any]:
        """The database made to hold exactly `sounds`, each (path, x, sr, hash): x float32 (frames,
        channels) at sr, written at `path` (what Unit.sound() reads back); hash: its content (None: one
        made from the samples). A sound whose hash the database has is not analysed again (only its
        stale model parts are made, when models); another one is; a listed hash at a new path is a move.
        The report: {"analysed", "changed", "unchanged", "parts", "moved", "removed", "warnings"}."""
        report = {"analysed": 0, "changed": 0, "unchanged": 0, "parts": 0, "moved": 0, "removed": 0, "warnings": []}
        warn: List[str] = []
        listed: Dict[str, Tuple[np.ndarray, float, str]] = {}
        for path, x, sr, h in sounds:
            x = np.asarray(x, dtype=np.float32)
            if h is None:
                h = hashlib.sha1(x.tobytes() + str(float(sr)).encode()).hexdigest()[:16]
            listed[os.path.abspath(path)] = (x, float(sr), str(h))
        rows = {r[1]: {"id": r[0], "hash": r[2], "state": r[3], "version": r[4] or 0}
                for r in self.db.execute("SELECT id, path, hash, state, version FROM files")}
        # moved: a listed path the database does not have, with the hash of a file no longer listed
        gone = {p: r for p, r in rows.items() if p not in listed}
        with self.db:
            for path, (_, _, h) in listed.items():
                if path in rows:
                    continue
                old = next((p for p, r in gone.items() if r["hash"] == h), None)
                if old is not None:
                    self.db.execute("UPDATE files SET path = ?, name = ? WHERE id = ?", (path, os.path.basename(path), gone[old]["id"]))
                    rows[path] = gone.pop(old)
                    del rows[old]
                    report["moved"] += 1
            for p, r in gone.items():
                self.db.execute("DELETE FROM files WHERE id = ?", (r["id"],))
                self.db.execute("DELETE FROM sources WHERE path = ?", (p,))
                del rows[p]
                report["removed"] += 1
        wanted = self._wanted(models)
        for path, (x, sr, h) in sorted(listed.items()):
            row = rows.get(path)
            if row is not None and row["hash"] == h and row["state"] == "ok":
                stale = self._stale(row["id"], wanted)
                if not stale:
                    report["unchanged"] += 1
                    continue
                if "base" not in stale:
                    if self._parts_only(row, path, x, sr, h, stale, warn):
                        report["parts"] += 1
                        continue
            done = _analyse(x, sr, self.settings, wanted, warn)
            self._write(path, x, sr, h, row, done)
            report["changed" if row is not None else "analysed"] += 1
        report["warnings"] = list(dict.fromkeys(warn))
        self.warnings = report["warnings"]
        self.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        return report

    def _disk(self, path: str) -> Tuple[int, float]:
        try:
            st = os.stat(path)
            return int(st.st_size), float(st.st_mtime)
        except OSError:
            return 0, 0.0

    def _write(self, path: str, x: np.ndarray, sr: float, h: str, row: Optional[Dict[str, Any]], done: Dict[str, Any]) -> None:
        units = done["units"]
        self._ensure(units)
        size, mtime = self._disk(path)
        incomplete = any(p not in done["made"] for p in self._wanted(True))
        settings_id = -1 if incomplete else self.settings_id
        with self.db:
            if row is not None:
                file_id, version = row["id"], row["version"] + 1
                self.db.execute("DELETE FROM units WHERE file = ?", (file_id,))
                self.db.execute("UPDATE files SET size=?, mtime=?, hash=?, version=?, settings_id=?, core=?, state='ok', "
                                "rate=?, channels=?, duration_ms=?, analysed=?, error=NULL WHERE id=?",
                                (size, mtime, h, version, settings_id, VERSION, float(sr), done["channels"],
                                 done["duration_ms"], _now(), file_id))
            else:
                cur = self.db.execute("INSERT INTO files(path, name, size, mtime, hash, version, settings_id, core, state, "
                                      "rate, channels, duration_ms, analysed) VALUES(?, ?, ?, ?, ?, 1, ?, ?, 'ok', ?, ?, ?, ?)",
                                      (path, os.path.basename(path), size, mtime, h, settings_id, VERSION, float(sr),
                                       done["channels"], done["duration_ms"], _now()))
                file_id = cur.lastrowid
                self.db.execute("INSERT OR REPLACE INTO sources(path, folder, recursive) VALUES(?, 0, 0)", (path,))
            ids: List[int] = []
            for i, u in enumerate(units):
                names, cells = self._cells(u)
                parent = ids[u["parent"]] if 0 <= u["parent"] < i else None
                cols = ["file", "level", "parent", "start_ms", "end_ms"] + names
                cur = self.db.execute(f"INSERT INTO units({', '.join(_q(c) for c in cols)}) VALUES({', '.join('?' * len(cols))})",
                                      [file_id, u["level"], parent, _round(u["start_ms"]), _round(u["end_ms"])] + cells)
                ids.append(cur.lastrowid)
            self.db.execute("DELETE FROM parts WHERE file = ?", (file_id,))
            for p in done["made"]:
                self.db.execute("INSERT OR REPLACE INTO parts(file, part, fingerprint, seconds) VALUES(?, ?, ?, NULL)",
                                (file_id, p, self.fingerprints[p]))

    def _parts_only(self, row: Dict[str, Any], path: str, x: np.ndarray, sr: float, h: str, stale: List[str],
                    warn: List[str]) -> bool:
        """The stale model parts of a file made again on the units it has (their ids and the version
        stay): the base analysis is made again in memory to find the units' sounds, only the parts'
        columns are written. False when the units do not line up (then the caller analyses it whole)."""
        done = _analyse(x, sr, self.settings, ["base"] + stale, warn)
        made = [p for p in done["made"] if p != "base"]
        ids = [r[0] for r in self.db.execute("SELECT id FROM units WHERE file = ? ORDER BY id", (row["id"],))]
        units = done["units"]
        if len(ids) != len(units):
            return False
        if not made:
            return True
        self._ensure(units)
        with self.db:
            clear = [c for p in made for c in PART_COLUMNS[p] if c in self.columns]
            if clear:
                self.db.execute(f"UPDATE units SET {', '.join(_q(c) + ' = NULL' for c in clear)} WHERE file = ?", (row["id"],))
            keep = {c for p in made for c in PART_COLUMNS[p]}
            for uid, u in zip(ids, units):
                part = {"values": {k: v for k, v in u["values"].items() if k in keep},
                        "labels": {k: v for k, v in u["labels"].items() if k in keep},
                        "vectors": {k: v for k, v in u["vectors"].items() if k in keep}}
                names, cells = self._cells(part)
                if names:
                    self.db.execute(f"UPDATE units SET {', '.join(_q(n) + ' = ?' for n in names)} WHERE id = ?", cells + [uid])
            for p in made:
                self.db.execute("INSERT OR REPLACE INTO parts(file, part, fingerprint, seconds) VALUES(?, ?, ?, NULL)",
                                (row["id"], p, self.fingerprints[p]))
            have = {r[0] for r in self.db.execute("SELECT part FROM parts WHERE file = ? AND fingerprint IS NOT NULL", (row["id"],))}
            complete = all(p in have for p in self._wanted(True))
            self.db.execute("UPDATE files SET settings_id = ?, analysed = ? WHERE id = ?",
                            (self.settings_id if complete else -1, _now(), row["id"]))
        return True


__all__ = ["DEFAULTS", "settings_of", "normal_settings", "fingerprint", "analyse", "analyse_frames", "analyse_levels",
           "attack_spans", "measure_loudness", "MirrorDatabase", "VERSION"]
