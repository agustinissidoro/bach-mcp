"""Space: a scene of sounds in a room round a listener, heard through the speakers only at the end.

    import audio_space as sp

Composed as a space, not for speakers: a sound is somewhere (az its direction in degrees clockwise
from the front, el its height, distance in metres, spread how wide), still or moving (each may be a
curve), in a room (sp.Room: walls whose reflections come from each sound's own place, one tail for
all). The layout (sp.set_layout: a ring by default, channel 1 in front; [az, el] pairs: a dome) only
says how the scene is heard: the same scene on 2, 8 or 16 channels.

    sp.place(x, sr, az=0, el=0, distance=2, spread=0, width=None, room=None)   a sound in the space
    sp.Room(kind="room", size_m=None, absorption=None, decay_ms=None)          the space's walls and tail
    sp.parts(s, by="layers", count=4)        a sound taken apart (layers, split, events): place each part
    sp.deinterleave(x, sr, by="layers", count=4, az=None, arc=(0, 360))   the same, placed at once
    sp.orbit(start=0, turns=1) / sp.path([[t, az], ...])   directions that move (curves in degrees)
Rendered straight to the speakers (effects on a sound, not places in the scene):
    sp.upmix(x, sr, arc=(0, 360), ambience="all")   a stereo sound opened over the speakers
    sp.spectral_spread(x, sr, bands=24, mapping="random")   each band from its own moving direction
    sp.room(x, sr, ...) / sp.resonate(x, sr, ...)   a room or a resonance of N channels round a sound
    sp.widen(x, sr) / sp.decorrelate(x, sr, n)       channels made unlike each other

Methods (research 2026-12-08): VBAP 2D/3D + MDAP spread (Pulkki 1997/99), image sources of a shoebox
(Allen & Berkley 1979), Sabine's decay and the critical distance, air absorption and propagation delay
(Doppler) as in object-based renderers (SPAT, ADM), velvet-noise decorrelation (Alary, Politis,
Välimäki 2017), PCA primary-ambient upmix (Goodwin & Jot 2007), spectral spatialisation (Torchia &
Lippe 2004, Normandeau 2009).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

import audio_core as ac

Samples = np.ndarray
CONTROL = 256          # gains are computed every so many samples, then followed sample by sample
SPREAD_STEP = 5.0      # MDAP: a virtual source every so many degrees of the spread
DECORRELATED_FROM = 60.0   # spread wider than this: decorrelated copies take over from the coherent image
N_FFT = 8192           # the spectral verbs (his FFT rule: nothing heard under 4096, 8192 where possible)
VELVET_MS = 30.0       # a decorrelator's length
VELVET_DENSITY = 1500.0   # its pulses a second

_layout: Dict[str, Any] = {"az": None, "el": None}


def _takes_sounds(fn):
    """The call on samples (x, sr, ...) or on a Sound (s, ...) / (s, sr, ...): a Sound comes back a Sound,
    its sources kept, the call in its history."""
    import functools

    @functools.wraps(fn)
    def call(x, *args, **kwargs):
        if not (hasattr(x, "samples") and hasattr(x, "sr") and hasattr(x, "_made")):
            return fn(x, *args, **kwargs)
        kwargs.pop("sr", None)
        if args and isinstance(args[0], (int, float, np.integer, np.floating)) and not isinstance(args[0], bool):
            args = args[1:]   # its rate given again: the Sound's own is used
        y = fn(x.samples, x.sr, *args, **kwargs)
        said = {k: v for k, v in kwargs.items() if isinstance(v, (int, float, str)) and not isinstance(v, bool)}
        return x._made(y, f"sp.{fn.__name__}", said, [])
    return call


# ── The layout ──────────────────────────────────────────────────────────── #

def ring(n: int, first: float = 0.0) -> List[float]:
    """n speakers evenly round, the first at `first` degrees."""
    return [float((first + k * 360.0 / n) % 360.0) for k in range(int(n))]


def set_layout(speakers: Optional[Sequence[Any]]) -> None:
    """The speakers' directions, one per channel in order: degrees round ([0, 45, 90 ...]: a ring), or
    [degrees round, degrees up] each ([[0, 0], ..., [45, 40] ...]: a dome, heard in 3D). None: a ring of
    the canvas's count. Only where the scene is heard: what is composed does not change."""
    _gains3_cache.clear()
    if speakers is None:
        _layout["az"] = _layout["el"] = None
        return
    pairs = [(float(v[0]), float(v[1])) if isinstance(v, (list, tuple)) else (float(v), 0.0) for v in speakers]
    _layout["az"] = [a % 360.0 for a, _ in pairs]
    _layout["el"] = [max(-90.0, min(90.0, e)) for _, e in pairs]


def elevations(n: Optional[int] = None) -> List[float]:
    """The heights of the n channels' speakers (degrees; 0 for a ring)."""
    n = _channels() if n is None else int(n)
    el = _layout["el"]
    return list(el) if el is not None and len(el) == n else [0.0] * n


def _is_3d(n: int) -> bool:
    return any(abs(e) > 1.0 for e in elevations(n))


_gains3_cache: Dict[int, tuple] = {}


def _triangles(n: int):
    """The dome's triangles (VBAP 3D: the convex hull of the speakers' directions) and their inverses."""
    if n in _gains3_cache:
        return _gains3_cache[n]
    from scipy.spatial import ConvexHull
    az, el = np.radians(layout(n)), np.radians(elevations(n))
    vec = np.stack([np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el)], axis=1)
    tri = ConvexHull(vec).simplices
    keep, inv = [], []
    for t in tri:
        L = vec[t]
        if abs(np.linalg.det(L)) > 1e-6:
            keep.append(t)
            inv.append(np.linalg.inv(L))
    _gains3_cache[n] = (np.array(keep), np.array(inv), vec)
    return _gains3_cache[n]


def _gains3(az: np.ndarray, el: np.ndarray, n: int) -> np.ndarray:
    """VBAP 3D gains (m, n), power 1: each direction by the three speakers of the triangle it falls in."""
    tri, inv, vec = _triangles(n)
    a, e = np.radians(np.asarray(az, np.float64)), np.radians(np.asarray(el, np.float64))
    p = np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)], axis=1)
    G = np.einsum("mj,tjk->mtk", p, inv)
    ok = (G >= -1e-6).all(axis=2)
    t = np.where(ok.any(axis=1), np.argmax(ok, axis=1), np.argmax(G.min(axis=2), axis=1))
    g3 = np.maximum(G[np.arange(len(p)), t], 0.0)
    out = np.zeros((len(p), n), np.float64)
    np.add.at(out, (np.arange(len(p))[:, None], tri[t]), g3)
    norm = np.sqrt((out ** 2).sum(axis=1, keepdims=True))
    nearest = np.argmax(p @ vec.T, axis=1)
    out[norm[:, 0] < 1e-9, :] = 0.0
    out[np.flatnonzero(norm[:, 0] < 1e-9), nearest[norm[:, 0] < 1e-9]] = 1.0
    return (out / np.maximum(np.sqrt((out ** 2).sum(axis=1, keepdims=True)), 1e-9)).astype(np.float32)


def layout(n: Optional[int] = None) -> List[float]:
    """The directions of the n channels: the layout set, else a ring of n, channel 1 in front."""
    n = _channels() if n is None else int(n)
    az = _layout["az"]
    if az is not None and len(az) == n:
        return list(az)
    if n == 2:   # a stereo pair: left and right of the front, as a stereo sound is heard
        return [330.0, 30.0]
    return ring(n)


def _channels() -> int:
    import sys
    comp = sys.modules.get("audio_compose")
    return int(comp.CHANNELS[0]) if comp is not None else 2


def _speakers(speakers, n: int) -> np.ndarray:
    """The channel indexes (from 0) a sound may use: all, channel numbers from 1, or an arc (centre, width)."""
    if speakers is None:
        return np.arange(n)
    az = np.array(layout(n))
    if isinstance(speakers, tuple) and len(speakers) == 2 and not isinstance(speakers[0], (list, tuple)):
        centre, width = float(speakers[0]), float(speakers[1])
        off = np.abs(((az - centre) + 180.0) % 360.0 - 180.0)
        chosen = np.flatnonzero(off <= width / 2.0 + 1e-6)
        if len(chosen) == 0:
            chosen = np.array([int(np.argmin(off))])
        return chosen
    chosen = sorted({int(c) - 1 for c in speakers})
    if not chosen or chosen[0] < 0 or chosen[-1] >= n:
        raise ValueError(f"speakers: channel numbers 1 .. {n}, or an arc (centre, width) in degrees")
    return np.array(chosen)


# ── VBAP ────────────────────────────────────────────────────────────────── #

def _pairs(az: np.ndarray, use: np.ndarray):
    """The used speakers sorted round, and whether they close a circle (no gap wider than 180 degrees)."""
    order = use[np.argsort(az[use])]
    a = az[order]
    gaps = np.diff(np.concatenate([a, [a[0] + 360.0]]))   # gap k: from speaker k to the next round
    closed = bool(gaps.max() < 180.0 - 1e-6) if len(order) > 2 else False
    if not closed:   # an open arc: its widest gap last (the pair gains() leaves out), wherever 0 degrees falls
        order = np.roll(order, -(int(np.argmax(gaps)) + 1))
    return order, closed


def gains(directions, n: int, speakers=None) -> np.ndarray:
    """VBAP gains (..., n) of directions (degrees, any shape) over the layout's n speakers, power 1: each
    direction between its two neighbours on the ring; outside an open arc, at its nearer end."""
    d = np.asarray(directions, dtype=np.float64)
    az = np.array(layout(n))
    use = _speakers(speakers, n)
    out = np.zeros(d.shape + (n,), dtype=np.float32)
    if len(use) == 1:
        out[..., use[0]] = 1.0
        return out
    order, closed = _pairs(az, use)
    a = az[order]
    m = len(order)
    flat = (d.reshape(-1) % 360.0)
    # the pair each direction falls in: speaker k and the next round (the last pair only when closed)
    rel = (flat[:, None] - a[None, :]) % 360.0
    span = (np.roll(a, -1) - a) % 360.0
    span[span == 0] = 360.0
    inside = rel < span[None, :] - 1e-9
    if not closed:
        inside[:, -1] = False   # the gap of an open arc: no pair
    k = np.where(inside.any(axis=1), np.argmax(inside, axis=1), -1)
    g = np.zeros((len(flat), n), dtype=np.float64)
    ok = k >= 0
    if ok.any():
        k1, k2 = k[ok], (k[ok] + 1) % m
        t1, t2 = np.radians(a[k1]), np.radians(a[k2])
        p = np.radians(flat[ok])
        det = np.sin(t2 - t1)
        det = np.where(np.abs(det) < 1e-9, 1e-9, det)
        g1 = (np.cos(p) * np.sin(t2) - np.sin(p) * np.cos(t2)) / det
        g2 = (np.sin(p) * np.cos(t1) - np.cos(p) * np.sin(t1)) / det
        g1, g2 = np.maximum(g1, 0.0), np.maximum(g2, 0.0)
        norm = np.sqrt(g1 ** 2 + g2 ** 2)
        norm[norm == 0] = 1.0
        rows = np.flatnonzero(ok)
        g[rows, order[k1]] += g1 / norm
        g[rows, order[k2]] += g2 / norm
    if (~ok).any():   # outside an open arc: the nearer end
        rows = np.flatnonzero(~ok)
        off_first = np.abs(((flat[rows] - a[0]) + 180.0) % 360.0 - 180.0)
        off_last = np.abs(((flat[rows] - a[-1]) + 180.0) % 360.0 - 180.0)
        g[rows, np.where(off_first <= off_last, order[0], order[-1])] = 1.0
    return g.reshape(d.shape + (n,)).astype(np.float32)


def _spread_gains(directions: np.ndarray, spread: np.ndarray, n: int, speakers=None) -> np.ndarray:
    """MDAP: VBAP gains averaged over virtual sources across direction ± spread/2, power 1 again."""
    widest = float(np.max(spread)) if spread.size else 0.0
    if widest < SPREAD_STEP:
        return gains(directions, n, speakers)
    k = int(np.ceil(min(widest, 360.0) / SPREAD_STEP)) + 1
    total = np.zeros(directions.shape + (n,), dtype=np.float32)
    for u in np.linspace(-0.5, 0.5, k):
        total += gains(directions + u * np.minimum(spread, 360.0 * (k - 1) / k), n, speakers)
    norm = np.sqrt((total ** 2).sum(axis=-1, keepdims=True))
    return total / np.maximum(norm, 1e-9)


def _control(amount, frames: int, sr: float) -> np.ndarray:
    """An amount (number or curve) at control rate over `frames` samples."""
    m = frames // CONTROL + 2
    return ac.values(amount, m, sr / CONTROL, length=m)


def _follow(g: np.ndarray, frames: int) -> np.ndarray:
    """Control-rate gains (m, n) followed sample by sample (linear), (frames, n)."""
    # By blocks of CONTROL samples, broadcast: no index nor weight per sample (2026-12-08: the per-sample
    # gather took 7.6 s of a 47 s run, 179 calls on 3.2 M frames x 8 speakers). The same line between
    # rows, and past the last row the same line on (as the gather did).
    blocks = -(-int(frames) // CONTROL)
    g = _extended(g, blocks)   # beyond the rows: the last step continued
    w = (np.arange(CONTROL, dtype=np.float32) / CONTROL)[None, :, None]
    a = g[:blocks, None, :]
    out = a + (g[1:blocks + 1, None, :] - a) * w
    return out.reshape(blocks * CONTROL, g.shape[1])[:frames]


def _unwrap(degrees: np.ndarray) -> np.ndarray:
    return np.degrees(np.unwrap(np.radians(degrees)))


# ── Decorrelation ───────────────────────────────────────────────────────── #

_velvet: Dict[tuple, np.ndarray] = {}


def _velvet_filters(sr: float, n: int, seed: int) -> np.ndarray:
    """n velvet-noise decorrelators (length VELVET_MS, a pulse of random sign at a random place in each
    cell, falling 60 dB over the length), each within 3 dB of flat in third octaves (a coloured one drawn
    again), unit energy: (length, n)."""
    key = (int(sr), int(n), int(seed))
    if key in _velvet:
        return _velvet[key]
    length = max(32, ac.ms(sr, VELVET_MS))
    cell = max(2, int(sr / VELVET_DENSITY))
    rng = np.random.default_rng([20261208, int(seed)])
    env = 10.0 ** (-3.0 * np.arange(length) / length)
    freqs = np.fft.rfftfreq(4096, 1.0 / sr)
    bands = [(lo, lo * 2 ** (1 / 3)) for lo in 100.0 * 2 ** (np.arange(0, 24) / 3.0) if lo * 2 ** (1 / 3) < sr / 2]
    out = np.zeros((length, n), dtype=np.float64)
    for c in range(n):
        best, best_dev = None, np.inf
        for _ in range(24):
            h = np.zeros(length)
            starts = np.arange(0, length, cell)
            where = np.minimum(starts + rng.integers(0, cell, len(starts)), length - 1)
            h[where] = rng.choice([-1.0, 1.0], len(starts)) * env[where]
            h /= np.sqrt((h ** 2).sum())
            mag = np.abs(np.fft.rfft(h, 4096)) ** 2
            levels = [10 * np.log10(mag[(freqs >= lo) & (freqs < hi)].mean() + 1e-12) for lo, hi in bands]
            dev = float(np.max(np.abs(np.array(levels) - np.mean(levels))))
            if dev < best_dev:
                best, best_dev = h, dev
            if dev <= 3.0:
                break
        out[:, c] = best
    _velvet[key] = out.astype(np.float32)
    return _velvet[key]


def _split_low(x: np.ndarray, sr: float, hz: float) -> Tuple[np.ndarray, np.ndarray]:
    """(below hz, above hz), zero-phase: the two add back to x exactly."""
    from scipy.signal import butter, sosfiltfilt
    if not hz or hz <= 0 or hz >= sr * 0.45 or len(x) < 64:
        return np.zeros_like(x), x
    low = sosfiltfilt(butter(4, float(hz), btype="low", fs=sr, output="sos"), x, axis=0).astype(np.float32)
    return low, (x - low).astype(np.float32)


@_takes_sounds
def decorrelate(x, sr: float, n: int, amount: float = 1.0, keep_below: float = 250.0, seed: int = 0) -> Samples:
    """n copies of x (its channels summed) unlike each other and as loud, none coloured: velvet-noise
    filters, one per copy. amount 0..1: how unlike (0 the same, 1 unrelated; the coherence about
    (1 - amount)); below keep_below Hz the copies stay alike (no width there, only phasiness and a thin
    sum). (frames, n)."""
    from scipy.signal import oaconvolve
    mono = ac.as_frames(x).mean(axis=1)
    low, high = _split_low(mono, sr, keep_below)
    h = _velvet_filters(sr, int(n), seed)
    a = float(np.clip(amount, 0.0, 1.0))
    out = np.empty((len(mono), int(n)), dtype=np.float32)
    for c in range(int(n)):
        wet = oaconvolve(high, h[:, c])[:len(mono)]
        out[:, c] = low + np.sqrt(1.0 - a) * high + np.sqrt(a) * wet
    return out


def _as_one(x: np.ndarray) -> np.ndarray:
    """x's channels as one, with all their power (a point on one speaker of 8 is not 8 times quieter)."""
    x = ac.as_frames(x)
    if x.shape[1] == 1:
        return x[:, 0]
    one = x.sum(axis=1)
    want = float(np.sqrt((x.astype(np.float64) ** 2).sum(axis=1).mean()))
    have = float(np.sqrt(np.mean(one.astype(np.float64) ** 2)))
    return (one * (want / have if have > 1e-12 else 1.0)).astype(np.float32)



def directions(count: int, arc: Tuple[float, float] = (0.0, 360.0)) -> List[float]:
    """count directions spread evenly over an arc (centre, width in degrees; 360 all round, evenly
    apart; narrower: from one end to the other)."""
    count, c, w = max(1, int(count)), float(arc[0]), float(arc[1])
    if count == 1:
        return [c % 360.0]
    if w >= 360.0:
        return [float((c + k * 360.0 / count) % 360.0) for k in range(count)]
    return [float((c - w / 2.0 + w * k / (count - 1)) % 360.0) for k in range(count)]


DEINTERLEAVE_FADE_MS = 4.0


def _parts(x: np.ndarray, sr: float, by: str, count: int, seed: int, order: str) -> List[np.ndarray]:
    """x as parts that sum to it: by layers (spectral shapes), split (held | struck), or events (its
    attacks, one after another, dealt round the parts)."""
    import audio_treat as at
    if by == "layers":
        return [ac.as_frames(p) for p in at.layers(x, sr, count, seed)]
    if by == "split":
        return [ac.as_frames(p) for p in at.split(x, sr)]
    if by == "events":
        starts = [int(ac.ms(sr, t)) for t in at.onsets_ms(x, sr)]
        bounds = sorted({0, *[b for b in starts if 0 < b < len(x)], len(x)})
        parts = [np.zeros_like(x) for _ in range(count)]
        shortest = int(np.min(np.diff(bounds))) if len(bounds) > 1 else 2
        f = max(1, min(ac.ms(sr, DEINTERLEAVE_FADE_MS), shortest // 2))
        ramp = ((np.arange(2 * f) + 0.5) / (2 * f)).astype(np.float32)
        rng = np.random.default_rng(int(seed))
        last = -1
        for k, (a, b) in enumerate(zip(bounds[:-1], bounds[1:])):
            if order == "random":   # never the same part twice running
                pick = int(rng.integers(count - 1)) if count > 1 else 0
                pick = pick + (pick >= last) if count > 1 and last >= 0 else pick
            else:
                pick = k % count
            last = pick
            # a crossfade of 2 x fade round each boundary: the one ending falls as the next rises, so they sum to x
            lo, hi = a - (f if a > 0 else 0), b + (f if b < len(x) else 0)
            w = np.ones(hi - lo, np.float32)
            if a > 0:
                w[:2 * f] = ramp
            if b < len(x):
                w[len(w) - 2 * f:] *= 1.0 - ramp
            parts[pick][lo:hi] += x[lo:hi] * w[:, None]
        return parts
    raise ValueError('deinterleave: by "layers", "split" or "events"')


def parts(x, sr: Optional[float] = None, by: str = "layers", count: int = 4, order: str = "round",
          seed: int = 0) -> list:
    """x taken apart into parts that sum to it, to be placed in the space each where it belongs
    (canvas.place(part, az=...)): by "layers" (count spectral shapes, lowest first), "split" (what holds |
    what strikes: 2) or "events" (its attacks one after another dealt to count parts, order "round" or
    "random"). A Sound gives Sounds; samples give samples."""
    sound = x if (hasattr(x, "samples") and hasattr(x, "_made")) else None
    rate = sound.sr if sound is not None else float(sr)
    got = _parts(ac.as_frames(sound.samples if sound is not None else x).astype(np.float32), rate, str(by),
                 2 if by == "split" else max(1, int(count)), seed, str(order))
    if sound is None:
        return got
    return [sound._made(p, "sp.parts", {"by": by, "part": k + 1}, []) for k, p in enumerate(got)]


@_takes_sounds
def deinterleave(x, sr: float, by: str = "layers", count: int = 4, az=None, arc: Tuple[float, float] = (0.0, 360.0),
                 spread=0.0, el=0.0, distance=2.0, room=None, order: str = "round", n: Optional[int] = None,
                 seed: int = 0) -> Samples:
    """x taken apart and each part from its own direction: by "layers" (count spectral shapes, lowest
    first: the low body here, the bright grain there), "split" (what holds | what strikes: 2 parts) or
    "events" (its attacks one after another dealt to count directions, order "round" or "random": a
    line broken up among the speakers). az: the parts' directions (a list, each a number or a curve),
    else spread evenly over arc (centre, width). spread, el, distance, room: as place's, for every part.
    On a canvas, sp.parts and canvas.place of each part keep them in the canvas's room.
    The parts sum to x. (frames, n)."""
    n = _channels() if n is None else int(n)
    x = ac.as_frames(x).astype(np.float32)
    if not len(x):
        return np.zeros((0, n), np.float32)
    parts = _parts(x, sr, str(by), 2 if by == "split" else max(1, int(count)), seed, str(order))
    where = list(az) if az is not None else directions(len(parts), arc)
    if len(where) != len(parts):
        raise ValueError(f"deinterleave: {len(parts)} parts, {len(where)} directions (az)")
    out = np.zeros((len(x), n), np.float32)
    for k, (p, a) in enumerate(zip(parts, where)):
        out = _add(out, place(p, sr, a, el, distance, spread, None, room, n, seed + k))
    return out

# ── A point, wider, nearer or farther ───────────────────────────────────── #

# ── The scene: a space with sounds in it, heard through the speakers only at the end ── #
# Composed as a space, not for speakers (his call 2026-12-08): a sound is somewhere (a direction, a
# height, a distance in metres, a size), still or moving, in a room (walls, a tail) round a listener.
# The speakers are only how the space is heard, worked out last from the layout: the same scene
# sounds on 2, 8 or 16 channels, on a ring or a dome.

SPEED_OF_SOUND = 343.0   # m/s: a sound farther arrives later (and a moving one bends in pitch)
REFERENCE_M = 2.0        # a sound this far keeps its level (nearer louder, farther quieter: 1/r)
NEAREST_M = 0.5          # ... at most so near
AIR_M = 120.0            # the air: its highs lost, most of them over this distance (ISO 9613: little under 20 m)
AIR_HZ = 3000.0
EAR_M = 1.2              # the listener's ears above the floor
IMAGE_SPREAD = 10.0      # a reflection: a little wider than its sound
AZ_WORDS = {"front": 0.0, "right": 90.0, "behind": 180.0, "back": 180.0, "left": 270.0}
EL_WORDS = {"level": 0.0, "above": 60.0, "overhead": 90.0, "below": -30.0}
# a room by its word: width, depth, height (m), how much its walls absorb (0..1), how dark its tail
ROOMS = {"booth": (2.5, 3.0, 2.4, 0.6, 0.7), "room": (5.0, 6.0, 2.8, 0.3, 0.5),
         "studio": (9.0, 12.0, 4.5, 0.3, 0.5), "hall": (25.0, 40.0, 15.0, 0.25, 0.4),
         "church": (20.0, 50.0, 22.0, 0.08, 0.3), "cave": (15.0, 30.0, 10.0, 0.06, 0.6),
         "open": (None, None, None, 0.0, 0.5)}   # open air: only the ground reflects


class Room:
    """The space the sounds are in: a box of walls round the listener (at its middle, ears EAR_M above
    the floor). Each sound's first reflections come from its own position (an image of it behind each
    wall), and every sound feeds one tail, the same for all: farther sounds are more room than sound.
    kind: a word of ROOMS; size_m (width, depth, height), absorption 0..1, decay_ms (default from the
    box: Sabine), damping 0..1 (a darker tail), early 0..1 (the reflections' level), level_db (the tail's)."""

    def __init__(self, kind: str = "room", size_m=None, absorption: Optional[float] = None,
                 decay_ms: Optional[float] = None, damping: Optional[float] = None, early: float = 1.0,
                 level_db: float = 0.0) -> None:
        if kind not in ROOMS:
            raise ValueError(f"a room: one of {', '.join(ROOMS)}")
        w, d, h, a, dark = ROOMS[kind]
        self.kind = kind
        self.open = w is None and size_m is None
        if size_m is not None:
            w, d, h = (float(v) for v in size_m)
        self.size_m = None if self.open else (float(w), float(d), float(h))
        self.absorption = float(np.clip(a if absorption is None else absorption, 0.01, 1.0))
        self.damping = float(np.clip(dark if damping is None else damping, 0.0, 1.0))
        self.early, self.level_db = float(np.clip(early, 0.0, 2.0)), float(level_db)
        if self.open:
            self.decay_ms, self.critical_m = 0.0, np.inf
            return
        volume = w * d * h
        surface = 2.0 * (w * d + w * h + d * h)
        t60 = float(decay_ms) / 1000.0 if decay_ms else 0.161 * volume / (surface * self.absorption)
        self.decay_ms = float(np.clip(t60, 0.08, 15.0) * 1000.0)
        # where a sound is as loud as the room it makes: nearer, more sound; farther, more room
        self.critical_m = 0.057 * float(np.sqrt(volume / (self.decay_ms / 1000.0)))

    def said(self) -> Dict[str, Any]:
        return {"kind": self.kind, "size_m": self.size_m, "absorption": round(self.absorption, 3),
                "decay_ms": round(self.decay_ms, 1), "critical_m": None if self.open else round(self.critical_m, 2)}

    def images(self, pos: np.ndarray) -> List[Tuple[np.ndarray, float]]:
        """[(positions (m, 3) of an image of the sound behind a wall, its reflection's gain)]: the six
        walls (open air: the ground only)."""
        bounce = float(np.sqrt(1.0 - self.absorption)) * self.early
        floor = -EAR_M
        if self.open:
            g = 0.7 * self.early
            return [(pos * np.array([1.0, 1.0, -1.0]) + np.array([0.0, 0.0, 2.0 * floor]), g)] if g > 0 else []
        if bounce <= 0:
            return []
        w, d, h = self.size_m
        out = []
        for axis, wall in ((0, -w / 2), (0, w / 2), (1, -d / 2), (1, d / 2), (2, floor), (2, h + floor)):
            img = pos.copy()
            img[:, axis] = 2.0 * wall - pos[:, axis]
            out.append((img, bounce))
        return out

    def reach_m(self) -> float:
        """The longest way a reflection travels (the box's diagonal and more)."""
        return 0.0 if self.open else 2.0 * float(np.sqrt(sum(v * v for v in self.size_m)))

    def ring(self, feed: np.ndarray, sr: float, n: int, rng=None) -> Optional[np.ndarray]:
        """The tail of everything that fed it (mono, from the start): (frames + tail, n), each speaker its
        own; None in open air."""
        from scipy.signal import oaconvolve
        if self.open or feed is None or not len(feed) or not np.any(feed):
            return None
        rng = ac.chances(rng)
        w, d, h = self.size_m
        first_ms = 1000.0 * min(w, d, h) / SPEED_OF_SOUND
        size = float(np.clip((w * d * h) ** (1.0 / 3.0) / 30.0, 0.0, 1.0))
        imp = _room_impulse(sr, n, self.decay_ms, 0.0, size, self.damping, 0.0, first_ms, None, rng)
        imp = imp / max(float(np.sqrt((imp.astype(np.float64) ** 2).sum())), 1e-12)   # all speakers: energy 1
        level = (REFERENCE_M / self.critical_m) * 10.0 ** (self.level_db / 20.0)
        mono = np.asarray(feed, np.float32).reshape(-1)
        out = np.zeros((len(mono) + len(imp), n), np.float32)
        for c in range(n):
            if np.any(imp[:, c]):
                y = oaconvolve(mono, imp[:, c])
                out[:len(y), c] = y * level
        return out


def _as_room(room) -> Optional[Room]:
    if room is None or isinstance(room, Room):
        return room
    if isinstance(room, str):
        return Room(room)
    raise ValueError("room: a word of sp.ROOMS or sp.Room(...)")


def _degrees(value, frames: int, sr: float, words: Dict[str, float], what: str) -> np.ndarray:
    if isinstance(value, str):
        if value not in words:
            raise ValueError(f"{what}: degrees, a curve, or one of {', '.join(words)}")
        value = words[value]
    c = _control(value, frames, sr)
    return _unwrap(c) if ac.is_curve(value) else c


def _cartesian(az: np.ndarray, el: np.ndarray, r: np.ndarray) -> np.ndarray:
    """x right, y front, z up (m), from degrees clockwise from the front, degrees up, metres."""
    a, e = np.radians(az), np.radians(el)
    return np.stack([r * np.sin(a) * np.cos(e), r * np.cos(a) * np.cos(e), r * np.sin(e)], axis=1)


def _polar(pos: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    r = np.linalg.norm(pos, axis=1)
    az = np.degrees(np.arctan2(pos[:, 0], pos[:, 1])) % 360.0
    el = np.degrees(np.arctan2(pos[:, 2], np.hypot(pos[:, 0], pos[:, 1])))
    return az, el, r


def _rows(g: np.ndarray, frames: int) -> np.ndarray:
    """Control-rate rows enough to follow over `frames` (the last one held)."""
    need = frames // CONTROL + 2
    return g if len(g) >= need else np.concatenate([g, np.repeat(g[-1:], need - len(g), axis=0)])


def _arrive(sig: np.ndarray, dark: np.ndarray, sr: float, pos: np.ndarray, spread: np.ndarray, n: int, seed: int,
            coefficient: float = 1.0) -> np.ndarray:
    """A mono sound from positions pos (control rate, (m, 3) m) as the listener hears it through the
    speakers: 1/r, the air, late by the way (a moving sound bends), from its direction, as wide as spread.
    (frames + the delay, n)."""
    frames = len(sig)
    az, el, r = _polar(pos)
    r = np.maximum(r, NEAREST_M)
    gain = coefficient * REFERENCE_M / r
    air = 1.0 - np.exp(-r / AIR_M)
    delay = np.maximum(r - REFERENCE_M, 0.0) / SPEED_OF_SOUND * sr
    if float(air.max()) > 0.02:
        a = _follow(_rows(air[:, None].astype(np.float32), frames), frames)[:, 0]
        s = sig * (1.0 - a) + dark * a
    else:
        s = sig
    late = int(np.ceil(delay.max())) + 1
    length = frames + late
    if float(np.ptp(delay)) < 0.5:   # still: shifted whole
        y = np.zeros(length, np.float32)
        k = int(round(float(delay.mean())))
        y[k:k + frames] = s
    else:
        d = _follow(_rows(delay[:, None].astype(np.float32), length), length)[:, 0]
        y = np.interp(np.arange(length) - d, np.arange(frames), s, left=0.0, right=0.0).astype(np.float32)
    g = _direction_gains(az, el, spread, n) * gain[:, None].astype(np.float32)
    still = float(np.ptp(g, axis=0).max()) < 1e-4
    wide = np.clip((spread - DECORRELATED_FROM) / (360.0 - DECORRELATED_FROM), 0.0, 1.0)
    if still and float(wide.max()) <= 0.01:
        return (y[:, None] * g[0][None, :]).astype(np.float32)
    rows = _rows(g, length)
    if float(wide.max()) > 0.01:   # the wide part: each speaker its own decorrelated copy, at its gain
        wide_rows = _rows(wide[:, None].astype(np.float32), length)
        copies = decorrelate(y, sr, n, 1.0, seed=seed)
    else:
        wide_rows, copies = None, None
    fused = _pan_compiled()
    if fused is not None:   # one pass, no full-size temporaries (2026-12-08: ~8 of 100 MB each per call, 12 s a run)
        blocks = -(-length // CONTROL)
        out = np.empty((length, rows.shape[1]), np.float32)
        fused(np.ascontiguousarray(y, np.float32),
              np.ascontiguousarray(copies if copies is not None else np.zeros((0, rows.shape[1])), np.float32),
              _extended(rows, blocks), _extended(wide_rows, blocks)[:, 0] if wide_rows is not None
              else np.zeros(0, np.float32), CONTROL, out)
        return out
    G = _follow(rows, length)
    out = y[:, None] * G
    if copies is not None:
        k = _follow(wide_rows, length)[:, 0]
        out = out * np.sqrt(1.0 - k)[:, None] + copies * G * np.sqrt(k)[:, None]
    return out.astype(np.float32)


def _pan_loop(y, copies, g, k, control, out):
    """_arrive's gains followed and applied in one pass (numba): out[i] = y[i] G(i), or with the wide part
    (k given) y[i] G(i) sqrt(1 - k(i)) + copies[i] G(i) sqrt(k(i)); G and k the rows' lines, as _follow."""
    length, n = out.shape
    wide = k.shape[0] > 0
    for b in _prange((length + control - 1) // control):
        for j in range(control):
            i = b * control + j
            if i >= length:
                break
            w = j / control
            dry, wet = 1.0, 0.0
            if wide:
                kk = k[b] + (k[b + 1] - k[b]) * w
                kk = min(max(kk, 0.0), 1.0)
                dry, wet = np.sqrt(1.0 - kk), np.sqrt(kk)
            for c in range(n):
                gain = g[b, c] + (g[b + 1, c] - g[b, c]) * w
                v = y[i] * gain * dry
                if wide:
                    v += copies[i, c] * gain * wet
                out[i, c] = v


_prange = range   # numba.prange when compiled
_PAN: Dict[str, Any] = {}


def _pan_compiled():
    """_pan_loop compiled (numba), or None: the numpy version mixes."""
    if "fn" not in _PAN:
        try:
            import numba
            global _prange
            _prange = numba.prange
            _PAN["fn"] = numba.njit(cache=True, nogil=True, parallel=True, fastmath=False)(_pan_loop)
        except Exception:  # noqa: BLE001 — no numba
            _PAN["fn"] = None
    return _PAN["fn"]


def _extended(g: np.ndarray, blocks: int) -> np.ndarray:
    """Control rows (m, n) as float32 with at least blocks + 1 of them: past the last row its last step
    continued (as _follow follows them)."""
    g = np.asarray(g, dtype=np.float32)
    if g.ndim == 1:
        g = g[:, None]
    if len(g) < 2:
        g = np.repeat(g[:1] if len(g) else np.zeros((1, g.shape[1]), np.float32), 2, axis=0)
    if len(g) < blocks + 1:
        k = np.arange(1, blocks + 2 - len(g), dtype=np.float32)[:, None]
        g = np.concatenate([g, g[-1] + (g[-1] - g[-2]) * k])
    return np.ascontiguousarray(g)


def _add(a: Optional[np.ndarray], b: np.ndarray) -> np.ndarray:
    if a is None:
        return b
    if len(b) > len(a):
        a, b = b, a
    a = a.copy() if not a.flags.writeable else a
    a[:len(b)] += b
    return a


def _source(x, sr: float, az=0.0, el=0.0, distance=2.0, spread=0.0, width=None, room=None,
            n: Optional[int] = None, seed: int = 0, send: float = 1.0) -> Tuple[np.ndarray, Optional[np.ndarray]]:
    """(what the speakers give of x in the scene: its sound and its reflections, (frames + late, n);
    what it gives the room's tail, mono, or None)."""
    from scipy.signal import butter, sosfilt
    n = _channels() if n is None else int(n)
    room = _as_room(room)
    x = ac.as_frames(x)
    frames = len(x)
    if frames == 0:
        return np.zeros((0, n), np.float32), None
    centre = _degrees(az, frames, sr, AZ_WORDS, "az")
    if width is not None and x.shape[1] >= 2:   # a stereo sound: its two sides, each a source
        w = _control(width, frames, sr)
        ya, fa = _source(x[:, 0], sr, ac.as_curve(centre - w / 2), el, distance, spread, None, room, n, seed, send)
        yb, fb = _source(x[:, 1], sr, ac.as_curve(centre + w / 2), el, distance, spread, None, room, n, seed + 1, send)
        return _add(ya, yb), (None if fa is None else _add(fa, fb))
    mono = _as_one(x)
    elev = np.clip(_degrees(el, frames, sr, EL_WORDS, "el"), -90.0, 90.0)
    r = np.maximum(_control(distance, frames, sr), 0.0)
    s = np.clip(_control(spread, frames, sr), 0.0, 360.0)
    pos = _cartesian(centre, elev, r)
    far = float(r.max()) + (room.reach_m() if room is not None else 0.0)
    dark = sosfilt(butter(2, AIR_HZ, btype="low", fs=sr, output="sos"), mono).astype(np.float32) \
        if 1.0 - np.exp(-far / AIR_M) > 0.02 else mono
    y = _arrive(mono, dark, sr, pos, s, n, seed)
    if room is not None:
        for k, (img, g) in enumerate(room.images(pos)):
            y = _add(y, _arrive(mono, dark, sr, img, np.maximum(s, IMAGE_SPREAD), n, seed + 7 + k, g))
    feed = (mono * float(send)).astype(np.float32) if room is not None and not room.open and send else None
    return y, feed


def reach_frames(sr: float, distance=REFERENCE_M, room=None) -> int:
    """How much longer than itself a sound placed so far (in this room) comes out: its way, its reflections'."""
    room = _as_room(room)
    far = float(np.max(ac.values(distance, 64, 1.0, length=64))) if distance is not None else REFERENCE_M
    far += room.reach_m() if room is not None else 0.0
    return int(np.ceil(max(far - REFERENCE_M, 0.0) / SPEED_OF_SOUND * sr)) + 2


@_takes_sounds
def place(x, sr: float, az=0.0, el=0.0, distance=2.0, spread=0.0, width=None, room=None,
          n: Optional[int] = None, seed: int = 0, rng=None) -> Samples:
    """x as a sound in a space, heard through the speakers: az its direction (degrees clockwise from
    the front: 90 right, 180 behind, 270 or -90 left; or "front" "right" "behind" "left"), el its height
    (degrees: 0 level, 90 overhead, negative below; or "above"), distance in metres (REFERENCE_M keeps
    its level; farther quieter, darker and later), spread how wide it is (degrees: 0 a point, 90 a
    quarter round, 360 all round). Each may be a curve: it moves (az unwrapped: [[0, 0], [1, 720]] goes
    round twice; a moving distance bends its pitch, as a passing car does). width: a stereo x keeps its
    two sides, each a source az -/+ width/2. room: a word of ROOMS or a Room: its walls' reflections
    and its tail (a canvas keeps one room for all its sounds: canvas.scene). (frames, n)."""
    room = _as_room(room)
    y, feed = _source(x, sr, az, el, distance, spread, width, room, n, seed)
    if room is not None and feed is not None:
        tail = room.ring(feed, sr, y.shape[1], rng)
        if tail is not None:
            y = _add(tail, y)
    return y.astype(np.float32)


def _direction_gains(az: np.ndarray, el: np.ndarray, spread: np.ndarray, n: int) -> np.ndarray:
    """Gains (m, n) of directions with heights and widths over the layout: a dome's speakers in 3D
    (VBAP over its triangles); a ring's, a sound above it heard wider (overhead: all round)."""
    if _is_3d(n):
        if float(np.max(spread)) < SPREAD_STEP:
            return _gains3(az, el, n)
        k = int(np.ceil(min(float(np.max(spread)), 360.0) / SPREAD_STEP)) + 1
        total = np.zeros((len(az), n), np.float32)
        for u in np.linspace(-0.5, 0.5, k):
            total += _gains3(az + u * np.minimum(spread, 360.0 * (k - 1) / k), el, n)
        return total / np.maximum(np.sqrt((total ** 2).sum(axis=-1, keepdims=True)), 1e-9)
    wider = spread + (360.0 - spread) * (np.abs(el) / 90.0) ** 2
    return _spread_gains(az, wider, n)


def orbit(start: float = 0.0, turns: float = 1.0) -> Any:
    """A direction going round: from start, `turns` times over the sound (negative: the other way)."""
    return ac.curve([[0.0, float(start)], [1.0, float(start) + 360.0 * float(turns)]])


def path(points, ms: bool = False) -> Any:
    """A direction through breakpoints [[position, degrees], ...] (positions 0..1, ms=True: in ms)."""
    return ac.curve(points, ms=ms)


# ── Upmix: a stereo sound opened over the speakers ──────────────────────── #

@_takes_sounds
def upmix(x, sr: float, arc: Tuple[float, float] = (0.0, 360.0), ambience="all", n: Optional[int] = None,
          smooth: float = 0.8, ambience_db: float = 0.0, seed: int = 0) -> Samples:
    """A stereo x over the speakers: each frequency's direct part (PCA of the two channels, bin by bin,
    smoothed over time) where it lies between left and right, mapped onto the arc (centre, width in
    degrees; (0, 360): left-right becomes all round); its ambience (what the two sides do not share)
    decorrelated over `ambience` ("all", channel numbers, or an arc) at ambience_db. Mono x: placed
    whole at the arc's centre, spread over it. (frames, n)."""
    from scipy.signal import oaconvolve
    n = _channels() if n is None else int(n)
    x = ac.as_frames(x)
    if x.shape[1] < 2:
        return place(x, sr, arc[0], spread=min(float(arc[1]), 360.0), n=n, seed=seed)
    L, R = x[:, 0], x[:, 1]
    hop = N_FFT // 4
    SL, _, _ = ac.stft(L, sr, N_FFT, hop)
    SR_, _, _ = ac.stft(R, sr, N_FFT, hop)
    SL, SR_ = SL[0], SR_[0]
    bins, count = SL.shape
    lam = float(np.clip(smooth, 0.0, 0.99))
    rll = np.zeros(bins); rrr = np.zeros(bins); rlr = np.zeros(bins)
    theta = np.empty((bins, count), dtype=np.float32)
    for t in range(count):   # recursive smoothing of the covariances, then the principal angle
        l, r = SL[:, t], SR_[:, t]
        rll = lam * rll + (1 - lam) * (np.abs(l) ** 2)
        rrr = lam * rrr + (1 - lam) * (np.abs(r) ** 2)
        rlr = lam * rlr + (1 - lam) * np.real(l * np.conj(r))
        theta[:, t] = 0.5 * np.arctan2(2.0 * rlr, rll - rrr)
    theta = np.clip(theta, 0.0, np.pi / 2)   # anti-phase pairs: no direction, kept at the sides
    c, s = np.cos(theta), np.sin(theta)
    P = SL * c + SR_ * s                                       # the direct part
    AL, AR = SL - P * c, SR_ - P * s                           # what is left: the ambience
    position = (theta / (np.pi / 2)) * 2.0 - 1.0               # -1 left .. 1 right
    centre, wide = float(arc[0]), float(min(arc[1], 360.0))
    directions = centre + position * (wide / 2.0) * (1.0 if wide < 360.0 else (359.0 / 360.0))
    g = gains(directions, n)                                   # (bins, count, n)
    out = np.zeros((len(L), n), dtype=np.float32)
    for k in range(n):
        if np.any(g[..., k]):
            out[:, k] += ac.istft((P * g[..., k])[None], sr, len(L), N_FFT, hop)[:, 0]
    del g, P
    aL = ac.istft(AL[None], sr, len(L), N_FFT, hop)[:, 0]
    aR = ac.istft(AR[None], sr, len(L), N_FFT, hop)[:, 0]
    use = _speakers(None if ambience == "all" else ambience, n)
    az = np.array(layout(n))
    h = _velvet_filters(sr, n, seed)
    level = ac.db(ambience_db) / np.sqrt(max(1, len(use)) / 2.0)
    for k in use:   # each speaker the ambience of its side, decorrelated from every other
        side = np.sin(np.radians(az[k] - centre))
        src = aL * (0.5 - 0.5 * side) + aR * (0.5 + 0.5 * side)
        out[:, k] += (oaconvolve(src, h[:, k])[:len(L)] * level).astype(np.float32)
    return out


# ── Spectral spread: each band from its own direction ───────────────────── #

MAPPINGS = ("random", "spiral", "rising", "rotate", "swarm")


@_takes_sounds
def spectral_spread(x, sr: float, bands: int = 24, mapping: str = "random", rate: float = 0.05,
                    arc: Tuple[float, float] = (0.0, 360.0), spread: float = 20.0, keep_below: float = 150.0,
                    n: Optional[int] = None, rng=None) -> Samples:
    """x split into `bands` (log-spaced) and each band sent from its own direction: the sound comes apart
    in space by its timbre (fewer bands: it holds together; more: it scatters). mapping: "random" (each
    band a place of its own), "spiral" (round the arc as the frequency rises), "rising" (low at one end
    of the arc, high at the other), "rotate" (the spiral turning, rate turns a second, each band at its
    own speed), "swarm" (each band wandering on its own, rate how fast). arc (centre, width); spread:
    each band's width in degrees; below keep_below Hz one place (the arc's centre). (frames, n)."""
    if mapping not in MAPPINGS:
        raise ValueError(f"spectral_spread: mapping is one of {', '.join(MAPPINGS)}")
    n = _channels() if n is None else int(n)
    rng = ac.chances(rng)
    mono = ac.as_frames(x).mean(axis=1)
    hop = N_FFT // 4
    S = ac.stft(mono, sr, N_FFT, hop)[0][0]
    bins, count = S.shape
    freqs = np.fft.rfftfreq(N_FFT, 1.0 / sr)
    edges = np.geomspace(max(keep_below, 40.0), sr / 2, int(bands) + 1)
    mids = np.sqrt(edges[:-1] * edges[1:])
    centre, wide = float(arc[0]), float(min(arc[1], 360.0))
    t = np.arange(count) * hop / sr
    B = len(mids)
    u = np.linspace(-0.5, 0.5, B) if B > 1 else np.zeros(1)
    if mapping == "random":
        start = centre + rng.uniform(-0.5, 0.5, B) * wide
        paths = np.repeat(start[:, None], count, axis=1)
    elif mapping == "spiral":
        paths = np.repeat((centre + u * wide * (B - 1) / max(B, 1))[:, None], count, axis=1)
    elif mapping == "rising":
        paths = np.repeat((centre + u * wide)[:, None], count, axis=1)
    elif mapping == "rotate":
        speeds = float(rate) * 360.0 * (1.0 + 0.5 * rng.uniform(-1, 1, B))
        paths = (centre + u * wide)[:, None] + speeds[:, None] * t[None, :]
    else:   # swarm: each band a smooth random walk
        from scipy.ndimage import gaussian_filter1d
        steps = rng.normal(0.0, 1.0, (B, count)) * float(rate) * 360.0 * hop / sr * 8.0
        paths = centre + u[:, None] * wide + gaussian_filter1d(np.cumsum(steps, axis=1), 8.0, axis=1)
        if wide < 360.0:   # kept on the arc, folded back at its ends
            half = wide / 2.0
            rel = (paths - centre + half) % (2 * wide)
            paths = centre - half + np.where(rel > wide, 2 * wide - rel, rel)
    # each bin's direction between the bands' (unit vectors interpolated: no jump at 0/360)
    vx, vy = np.cos(np.radians(paths)), np.sin(np.radians(paths))
    logf = np.log(np.maximum(freqs, 1.0))
    where = np.clip(np.interp(logf, np.log(mids), np.arange(B)), 0, B - 1)
    lo = np.minimum(where.astype(int), max(B - 2, 0))
    w = (where - lo)[:, None]
    hi = np.minimum(lo + 1, B - 1)
    bx = vx[lo] * (1 - w) + vx[hi] * w
    by = vy[lo] * (1 - w) + vy[hi] * w
    direction = np.degrees(np.arctan2(by, bx))
    direction[freqs < keep_below] = centre
    s = np.full(direction.shape, float(spread))
    out = np.zeros((len(mono), n), dtype=np.float32)
    for k in range(n):
        gk = _spread_gains(direction, s, n)[..., k] if spread >= SPREAD_STEP else gains(direction, n)[..., k]
        if np.any(gk):
            out[:, k] = ac.istft((S * gk)[None], sr, len(mono), N_FFT, hop)[:, 0]
    return out


# ── Rooms of N channels ─────────────────────────────────────────────────── #

def _room_impulse(sr: float, n: int, decay_ms: float, az: float, size: float, damping: float, early: float,
                  predelay_ms: float, speakers, rng) -> np.ndarray:
    """An impulse of N channels: early reflections, each from its own direction near the source's and
    farther round as they come later, then a tail different in every speaker (velvet noise in octave
    bands, the highs dying sooner with damping), power alike in every used speaker."""
    from scipy.signal import butter, sosfilt
    decay = max(float(decay_ms), 50.0) / 1000.0
    length = int(sr * (predelay_ms / 1000.0 + decay * 1.1)) + 1
    use = _speakers(speakers, n)
    h = np.zeros((length, n), dtype=np.float32)
    pre = ac.ms(sr, predelay_ms)
    count = int(6 + 14 * float(size))
    times = np.sort(rng.uniform(0.004, 0.012 + 0.07 * float(size), count))
    for i, t in enumerate(times):   # early: nearer the source's direction first, all round later
        off = rng.normal(0.0, 25.0 + 120.0 * i / count)
        g = gains(az + off, n, speakers)
        at = pre + int(t * sr)
        if at < length:
            h[at] += g * (0.7 * (1.0 - i / count) + 0.3) * rng.choice([-1.0, 1.0]) * float(early)
    t = np.arange(length) / sr
    start = pre + int((0.012 + 0.04 * float(size)) * sr)
    onset = np.clip((np.arange(length) - start) / max(1, int(0.02 * sr)), 0.0, 1.0)
    octaves = [(lo, min(lo * 2, sr * 0.45)) for lo in (62.5, 125, 250, 500, 1000, 2000, 4000, 8000, 16000) if lo < sr * 0.45]
    for k in use:
        noise = rng.standard_normal(length)
        tail = np.zeros(length)
        for j, (lo, hi) in enumerate(octaves):
            sos = butter(2, [lo, hi], btype="band", fs=sr, output="sos")
            t60 = decay * (1.0 - float(damping) * 0.8 * max(0, j - 3) / max(1, len(octaves) - 4))
            tail += sosfilt(sos, noise) * np.exp(-6.9 * t / max(t60, 0.05))
        h[:, k] += (tail * onset * 0.5).astype(np.float32)
    e = np.sqrt((h.astype(np.float64) ** 2).sum() / max(len(use), 1))
    return (h / max(e, 1e-9)).astype(np.float32)


def heard_from(x) -> float:
    """Where a sound of the layout's channels is heard from, in degrees: its speakers' directions
    weighted by their power (0, in front, when it is all round alike)."""
    x = ac.as_frames(getattr(x, "samples", x))
    power = (x.astype(np.float64) ** 2).mean(axis=0)
    az = np.radians(layout(x.shape[1]))
    s, c = float((power * np.sin(az)).sum()), float((power * np.cos(az)).sum())
    if np.hypot(s, c) < 1e-6 * max(float(power.sum()), 1e-30):
        return 0.0
    return float(np.degrees(np.arctan2(s, c)) % 360.0)


@_takes_sounds
def widen(x, sr: float, amount=1.0, low_hz: float = 200.0, seed: int = 0) -> Samples:
    """Every channel made unlike the others (its own velvet-noise filter, every frequency as loud),
    above low_hz (the lows stay as they are): width all round from the sound itself, its channels and
    level kept. amount 0..1 (a curve: it opens out): 1 as unlike as unrelated channels. (frames, channels)."""
    from scipy.signal import oaconvolve
    x = ac.as_frames(x).astype(np.float32)
    n, count = len(x), x.shape[1]
    if n < 16:
        return x.copy()
    h = _velvet_filters(sr, count, seed)
    a = np.clip(ac.values(amount, n, sr), 0.0, 1.0).astype(np.float32)
    if a.ndim > 1:
        a = a[:, 0]
    out = np.empty_like(x)
    for c in range(count):
        low, high = _split_low(x[:, c], sr, low_hz) if low_hz else (np.zeros(n, np.float32), x[:, c])
        wet = oaconvolve(high, h[:, c])[:n]
        out[:, c] = low + np.sqrt(1.0 - a) * high + np.sqrt(a) * wet
    return out


@_takes_sounds
def room(x, sr: float, decay_ms: float = 2000.0, az=None, size: float = 0.5, damping: float = 0.5,
         early: float = 0.5, predelay_ms: float = 12.0, wet: float = 0.3, speakers=None, n: Optional[int] = None,
         tail_ms: Optional[float] = None, rng=None) -> Samples:
    """A room around x with as many channels as the layout: early reflections from directions round the
    source's (az; None: where x is heard from, in front for fewer channels), a tail different in every speaker (or only in `speakers`: a room on one side). x of n
    channels keeps them as its dry sound; fewer: placed at az. wet 0..1 (a curve: the room comes and goes),
    the room as loud as the dry sound at 1. The result is longer by the tail (tail_ms: cut there, faded).
    Its fine detail from the run's chances (rng). (frames, n)."""
    from scipy.signal import oaconvolve
    n = _channels() if n is None else int(n)
    x = ac.as_frames(x)
    dry = x if x.shape[1] == n else place(x, sr, 0.0 if az is None else az, n=n)
    if len(dry) == 0:
        return dry.copy()
    rng = ac.chances(rng)
    source_az = heard_from(dry) if az is None else float(np.mean(ac.values(az, 8, 1.0, length=8)))
    h = _room_impulse(sr, n, decay_ms, source_az, size, damping, early, predelay_ms, speakers, rng)
    mono = _as_one(dry)
    use = _speakers(speakers, n)
    total = len(dry) + (len(h) if tail_ms is None else ac.ms(sr, max(0.0, float(tail_ms))))
    out = np.zeros((total, n), dtype=np.float32)
    out[:len(dry)] = dry
    k = np.clip(ac.values(wet, total, sr, length=len(dry)), 0.0, 1.0).astype(np.float32)
    out *= (1.0 - k)[:, None]
    share = 1.0 / np.sqrt(max(len(use), 1))   # the room's power over its speakers as the dry sound's in all
    for c in range(n):
        if not np.any(h[:, c]):
            continue
        rung = oaconvolve(mono, h[:, c])[:total]
        out[:len(rung), c] += (rung * k[:len(rung)] * share).astype(np.float32)
    if tail_ms is not None:
        out = ac.fade(out, sr, 0.0, min(50.0, float(tail_ms)))
    top = float(np.max(np.abs(out)))
    return (out / top * 0.999).astype(np.float32) if top > 1.0 else out


# ── Resonance: the space rings ──────────────────────────────────────────── #

SHAPES = ("ring", "random", "bands")


def _source_modes(mono: np.ndarray, sr: float, count: int) -> np.ndarray:
    """The `count` strongest peaks of the sound's long-term spectrum (Hz), at least a semitone apart."""
    from scipy.signal import find_peaks
    hop = N_FFT
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(mono, (0, N_FFT)), N_FFT)[::hop]
    mag = np.sqrt(np.mean(np.abs(np.fft.rfft(frames * np.hanning(N_FFT), axis=1)) ** 2, axis=0))
    freqs = np.fft.rfftfreq(N_FFT, 1.0 / sr)
    keep = (freqs > 40.0) & (freqs < min(12000.0, sr * 0.45))
    peaks, _ = find_peaks(np.where(keep, mag, 0.0))
    chosen: List[float] = []
    for p in peaks[np.argsort(mag[peaks])[::-1]]:
        f = float(freqs[p])
        if all(abs(12 * np.log2(f / c)) >= 1.0 for c in chosen):
            chosen.append(f)
        if len(chosen) >= count:
            break
    return np.array(sorted(chosen)) if chosen else np.array([110.0 * 2 ** (k / 4) for k in range(count)])


@_takes_sounds
def resonate(x, sr: float, midicents=None, hz=None, modes: int = 24, decay_ms=3000.0, shape: str = "ring",
             mix: float = 0.5, speakers=None, n: Optional[int] = None, rng=None) -> Samples:
    """The space rings with x: a bank of resonant modes (the pitches given as midicents or hz, else the
    `modes` strongest of x's own spectrum), each mode heard from its own speakers. shape: "ring" (each mode
    a pattern round the speakers, nodes and bellies, as in a cylinder around the listener), "random" (each
    mode a few speakers of its own), "bands" (low modes in front, rising round the ring). decay_ms: how
    long they ring (high ones shorter). mix 0..1 the ringing against x (placed at the centre of `speakers`,
    or all round). (frames, n), as long as x plus the ring."""
    from scipy.signal import sosfilt
    if shape not in SHAPES:
        raise ValueError(f"resonate: shape is one of {', '.join(SHAPES)}")
    n = _channels() if n is None else int(n)
    rng = ac.chances(rng)
    x = ac.as_frames(x)
    mono = _as_one(x)
    if midicents is not None:
        f = 440.0 * 2.0 ** ((np.atleast_1d(np.asarray(midicents, dtype=np.float64)) - 6900.0) / 1200.0)
    elif hz is not None:
        f = np.atleast_1d(np.asarray(hz, dtype=np.float64))
    else:
        f = _source_modes(mono, sr, int(modes))
    f = f[(f > 20.0) & (f < sr * 0.45)]
    if not len(f):
        raise ValueError("resonate: no mode under the Nyquist frequency")
    decay = float(np.mean(ac.values(decay_ms, 8, 1.0, length=8))) / 1000.0
    total = len(mono) + int(sr * decay)
    src = np.pad(mono.astype(np.float64), (0, total - len(mono)))
    use = _speakers(speakers, n)
    az = np.array(layout(n))
    out = np.zeros((total, n), dtype=np.float32)
    order = np.argsort(f)
    for rank, i in enumerate(order):
        t60 = decay * (1.0 - 0.6 * rank / max(1, len(f) - 1))
        r = np.exp(-6.9 / (t60 * sr))
        w = 2 * np.pi * f[i] / sr
        sos = np.array([[(1 - r) * np.sqrt(1 + r * r - 2 * r * np.cos(2 * w)) / max(np.sin(w), 1e-6) * np.sin(w), 0.0, 0.0,
                         1.0, -2 * r * np.cos(w), r * r]])
        y = sosfilt(sos, src).astype(np.float32)
        a = np.zeros(n, dtype=np.float32)
        if shape == "ring":
            m = 1 + rank % 3
            a[use] = np.cos(m * np.radians(az[use]) + rng.uniform(0, 2 * np.pi))
        elif shape == "random":
            pick = rng.choice(use, size=min(len(use), int(rng.integers(1, 4))), replace=False)
            a[pick] = rng.choice([-1.0, 1.0], len(pick))
        else:
            where = rank / max(1, len(f) - 1) * 360.0 + (np.mean(az[use]) if len(use) < n else 0.0)
            a = gains(where, n, speakers if len(use) < n else None)
        norm = np.sqrt((a ** 2).sum())
        if norm > 0:
            out += y[:, None] * (a / norm)[None, :]
    level_in = float(np.sqrt(np.mean(mono ** 2))) + 1e-12
    level_out = float(np.sqrt(np.mean(out[:len(mono)] ** 2) * n)) + 1e-12   # every channel's power together
    out *= level_in / level_out
    centre = float(np.degrees(np.arctan2(np.sin(np.radians(az[use])).mean(), np.cos(np.radians(az[use])).mean())))
    dry = place(mono, sr, centre, spread=0.0 if len(use) < n else 360.0, n=n)
    k = float(np.clip(mix, 0.0, 1.0))
    out *= k
    out[:len(dry)] += dry * (1.0 - k)
    top = float(np.max(np.abs(out)))
    return (out / top * 0.999).astype(np.float32) if top > 1.0 else out


__all__ = ["Room", "ROOMS", "parts", "elevations", "reach_frames", "ring", "set_layout", "layout", "directions", "gains", "place", "deinterleave", "decorrelate", "widen", "heard_from", "upmix", "spectral_spread", "room",
           "resonate", "orbit", "path"]
