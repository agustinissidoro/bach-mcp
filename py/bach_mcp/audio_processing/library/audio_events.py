"""audio_events: composing with events. The modules of a sound-design algorithm, each one job, joined
by one object, the event list (a score: onsets in ms, and fields per event):

    time     canvas.events(density, regularity, bursts ...) -> Events; events.set / thin / every
    voice    audio_compose.voice(sounds, vary, blend ...): what each event is, never twice alike
    space    layer.play(events, voice, pan, depth, room ...): where each sits, one room for all
    focus    canvas.focus(layers ...): attention passing between layers

layer.scatter(...) is the three first joined with defaults, in one call. A recipe never writes the loop
of chances, onsets, gains and pans these replace.

Onsets. Events follow a density (events a second, a number or a curve) by time rescaling: the
density's running sum is the expected count, and events are drawn in that count, so a curve that
doubles makes events twice as close exactly where it does. regularity is one number from chance to
clockwork: the gaps in the count are gamma-distributed with shape k = 1 / (1 - r)^2 (r 0: Poisson,
clumps and holes as rain falls; 0.5: k 4, even but alive; 1: a grid). bursts groups events into
clusters (taps, a bird's calls): the clusters follow the density divided by their mean size.

Level. Unrelated events heard together add in power: as many heard together (the events a second
around each x the longer of what an event carries and the ear's 100 ms) make 10 log10 of it more
dB. steady takes that much of it out (1: the texture thickens and stays as loud; 0: it grows as a
crowd grows), so the density changes the texture, the layer's gain its level.

Focus. Several layers, one in front at a time, the others behind (floor_db) and darker (dim): the
order is a deck over the layers, the changes fall where the chances say (none shorter than a third
of the mean), and each change glides over a part of the shorter of its two stretches. Gains are
normalised to equal power, the layers being different sounds: the whole keeps its level through the
changes.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

import sys
import zlib

import numpy as np

import audio_core as ac
import audio_treat as at

CONTROL = 1000.0          # the onsets and focus are computed on a 1 ms grid
CLICK_IN_MS, CLICK_OUT_MS = 2.0, 10.0   # an event's fades when none are asked: against clicks only
FAR_DB = -12.0            # depth 1: so much quieter,
FAR_HZ = 2500.0           # this dark (a lowpass from 18 kHz down to it, geometrically),
FAR_WIDTH = 0.2           # and this much of its width left
HEARING_MS = 100.0        # the ear sums loudness over about so long: events closer than that are heard
                          # together (their power adds), farther apart each alone at its own level
PITCH_STEP = 10.0         # cents: events within so much share one tape-speed rendering
VOICE_MEMORY_MB = 1024.0  # a voice keeps at most so much of its sounds, morphs, effects and variants in
                          # memory (least recently used out first, remade the same when needed again):
                          # a pool of thousands of files is read only as events ask for them
CARRY_SAMPLE = 16         # how many of a pool's sounds say how long its events carry


def _range(value, name: str) -> tuple:
    """A number or a [low, high] pair as (low, high)."""
    if isinstance(value, (list, tuple)) and not ac.is_curve(value):
        if len(value) != 2:
            raise ValueError(f"{name}: a number or [low, high]")
        lo, hi = float(value[0]), float(value[1])
        return (min(lo, hi), max(lo, hi))
    v = float(value)
    return (v, v)


def _draw(r: tuple, rng) -> float:
    return r[0] if r[0] == r[1] else float(rng.uniform(r[0], r[1]))


def _at(amount, t_ms: np.ndarray, span_ms: float, log: bool = False, start_ms: float = 0.0) -> np.ndarray:
    """A number or a curve (positions 0..1 over the span, or ms) read at the times t_ms from the span's start.
    A mask's lane (audio_mask: absolute) is read at the events' own times, from the result's start (start_ms:
    where the span starts in it)."""
    if getattr(amount, "absolute", False):
        return np.asarray(amount.at(float(start_ms) + np.asarray(t_ms, dtype=np.float64)), dtype=np.float64)
    m = int(np.ceil(span_ms)) + 1
    grid = ac.values(amount, m, CONTROL, log=log)
    return np.interp(np.clip(t_ms, 0, m - 1), np.arange(m), grid)


# ── Onsets ─────────────────────────────────────────────────────────────── #

def onsets(span_ms: float, density=4.0, regularity: float = 0.0, bursts=1, burst_ms=(60.0, 150.0),
           rng=None) -> List[tuple]:
    """[(ms from the span's start, place in its burst 0, 1 ...)], in time order. density: events a
    second (a curve: thicker and thinner); regularity 0 chance .. 1 a grid; bursts: events in a
    cluster (a number or [low, high]), burst_ms: the gap between a cluster's events ([low, high])."""
    rng = ac.chances(rng)
    span_ms = max(0.0, float(span_ms))
    m = int(np.ceil(span_ms)) + 1
    if m < 2:
        return []
    size = _range(bursts, "bursts")
    size = (max(1.0, size[0]), max(1.0, size[1]))
    mean_size = (size[0] + size[1]) / 2.0
    lam = np.clip(ac.values(density, m, CONTROL), 0.0, None) / CONTROL / mean_size   # clusters a ms
    count = np.concatenate([[0.0], np.cumsum((lam[:-1] + lam[1:]) / 2.0)]) + np.arange(m) * 1e-12
    total = float(count[-1])
    if total <= 0:
        return []
    r = float(np.clip(regularity, 0.0, 1.0))
    targets: List[float] = []
    if r >= 0.999:
        k = float(rng.uniform(0, 1))
        while k < total:
            targets.append(k)
            k += 1.0
    else:
        shape = 1.0 / (1.0 - r) ** 2
        k = float(rng.gamma(shape, 1.0 / shape)) * float(rng.uniform(0, 1))   # a stationary start
        while k < total:
            targets.append(k)
            k += float(rng.gamma(shape, 1.0 / shape))
    starts = np.interp(targets, count, np.arange(m, dtype=np.float64))
    gaps = _range(burst_ms, "burst_ms")
    out: List[tuple] = []
    for t in starts:
        n = int(round(_draw(size, rng))) if size[0] != size[1] else int(round(size[0]))
        at_ms = float(t)
        for i in range(max(1, n)):
            if at_ms >= span_ms:
                break
            out.append((at_ms, i))
            at_ms += _draw(gaps, rng)
    out.sort(key=lambda e: e[0])
    return out


# ── Which sound ────────────────────────────────────────────────────────── #

def picks(count: int, n: int, choose="shuffle", positions: Optional[np.ndarray] = None, span_ms: float = 1.0,
          rng=None) -> List[int]:
    """Which of n sounds each of count events plays. "shuffle": a deck (all before any again, never
    the same twice in a row); "random": any but the last; "order": round and round; a curve (0..1
    over the span): where in the list, the neighbours mixed in as it moves."""
    rng = ac.chances(rng)
    if n <= 1:
        return [0] * count
    if ac.is_curve(choose) or isinstance(choose, (int, float)):
        where = _at(choose, positions if positions is not None else np.zeros(count), span_ms)
        idx = np.clip(np.round(np.clip(where, 0, 1) * (n - 1) + rng.uniform(-0.5, 0.5, count)), 0, n - 1)
        return [int(i) for i in idx]
    if choose == "order":
        return [i % n for i in range(count)]
    out: List[int] = []
    if choose == "random":
        for _ in range(count):
            i = int(rng.integers(n - 1))
            out.append(i + 1 if out and i >= out[-1] else i)
        return out
    if choose != "shuffle":
        raise ValueError('choose: "shuffle", "random", "order" or a curve 0..1 over the list')
    deck: List[int] = []
    for _ in range(count):
        if not deck:
            deck = [int(i) for i in rng.permutation(n)]
            if out and deck[-1] == out[-1]:   # the deck is drawn from its end
                deck[0], deck[-1] = deck[-1], deck[0]
        out.append(deck.pop())
    return out


def _faded(y: np.ndarray, sr: float, in_ms: float, out_ms: float) -> np.ndarray:
    """Fades of the crossfade law (unrelated sounds: equal power where events overlap)."""
    y = y.copy()
    n = len(y)
    a = min(ac.ms(sr, in_ms), n // 2 if out_ms else n)
    b = min(ac.ms(sr, out_ms), n - a)
    if a:
        y[:a] *= ac.fade_in_curve(a)[:, None]
    if b:
        y[n - b:] *= ac.fade_in_curve(b)[::-1][:, None]
    return y


def _carrying_ms(y: np.ndarray, sr: float) -> float:
    """How long a sound carries its energy, in ms: its energy over its loudest 20 ms's power. A drop
    of 80 ms that dies in 15 carries about 15; a steady sound its whole length. The overlap of events
    is counted in this, not in their file length."""
    e = np.asarray(y, dtype=np.float64)
    if not len(e):
        return 0.0
    p = (e * e).sum(axis=1)
    w = max(1, ac.ms(sr, 20.0))
    if len(p) <= w:
        return len(p) * 1000.0 / sr
    run = np.convolve(p, np.ones(w) / w, mode="valid")
    top = float(run.max())
    return float(p.sum() / top * 1000.0 / sr) if top > 0 else 0.0




# ── Time: the event list ───────────────────────────────────────────────── #

FOLLOW_NEAREST = 3   # Events.follow: the shape chooses among so many sounds closest to the mask's level


def _measure(item, key: str, default):
    try:
        x = item.get(key) if hasattr(item, "get") and hasattr(item, "corpus") else None
    except Exception:  # noqa: BLE001 - a measure its database lacks
        x = None
    return default if x is None or isinstance(x, (str, bytes, bool)) else float(x)


def _length(item) -> float:
    ms = getattr(item, "duration_ms", None)
    if ms is None and hasattr(item, "samples") and hasattr(item, "sr"):
        ms = len(item.samples) * 1000.0 / float(item.sr)
    return float(ms or 0.0)


def _pool_levels(items: Sequence[Any]) -> List[float]:
    """The mask level each sound of a pool stands for: its own (mask_level, a following role's), else its
    loudness's place in the pool (lufs), else its place in the list."""
    own = [getattr(u, "mask_level", None) for u in items]
    if all(x is not None for x in own):
        return [float(x) for x in own]
    loud = [_measure(u, "lufs", None) for u in items]
    known = [x for x in loud if x is not None]
    n = len(items)
    if len(known) >= 2 and max(known) > min(known):
        lo, hi = min(known), max(known)
        return [float(own[i]) if own[i] is not None else
                (loud[i] - lo) / (hi - lo) if loud[i] is not None else 0.5 for i in range(n)]
    return [float(own[i]) if own[i] is not None else (i / (n - 1) if n > 1 else 0.5) for i in range(n)]


class Events(list):
    """The event list: what time, density and form decide, before any sound. Each event a dict:
    "at_ms" (from the canvas's start) and any fields the other modules read: "position" 0..1 (where
    in the voice's list, or between two of its sounds: a morph), "cents", "gain_db", "pan",
    "depth" 0..1, "length_ms", "reverse". A field left out is the voice's or play's to decide."""

    def __init__(self, items=(), span_ms: float = 0.0, start_ms: float = 0.0) -> None:
        super().__init__(dict(e) for e in items)
        self.span_ms, self.start_ms = float(span_ms), float(start_ms)

    def _like(self, items) -> "Events":
        return Events(items, self.span_ms, self.start_ms)

    def __getitem__(self, k):
        got = super().__getitem__(k)
        return self._like(got) if isinstance(k, slice) else got

    @property
    def times(self) -> List[float]:
        return [e["at_ms"] for e in self]

    def _local(self) -> np.ndarray:
        return np.array([e["at_ms"] - self.start_ms for e in self], dtype=np.float64)

    def set(self, field: str, value, rng=None, start_ms: Optional[float] = None,
            end_ms: Optional[float] = None) -> "Events":
        """Give every event a value of field: a number (all alike), [low, high] (each its own, by
        chance), a curve (read at each event's time over the span: the field moves), a list (one per
        event) or a function of (event, index). start_ms / end_ms (from the canvas's start): only the
        events of that section. Returns the list, so calls chain."""
        rng = ac.chances(rng)
        lo_ms = -np.inf if start_ms is None else float(start_ms)
        hi_ms = np.inf if end_ms is None else float(end_ms)
        which = [k for k, e in enumerate(self) if lo_ms <= e["at_ms"] < hi_ms]
        if not which:
            return self
        items = [self[k] for k in which]   # the events themselves, not copies
        if field == "fx" and isinstance(value, (list, tuple, np.ndarray)):
            # fx: a list is ALWAYS one value per event, as for every field; a chain for all is ONE string "a+b".
            # Never read by the number of events (2026-12-06: names drawn per event were read as one chain of
            # all 40 on every event, the sounds grew until the worker died)
            if len(value) != len(items):
                raise ValueError(f"set fx: {len(value)} values for {len(items)} events. A list gives one value "
                                 f"per event (a name, None, or a chain 'a+b'); one chain for all is one string: "
                                 f"ev.set(\"fx\", \"{'+'.join(str(v) for v in value if v)}\")")
            vals = [v if v is None or isinstance(v, str) else list(v) for v in value]
        elif callable(value) and not isinstance(value, ac.Curve):
            vals = [value(e, k) for k, e in zip(which, items)]
        elif ac.is_curve(value):
            vals = list(_at(value, self._local()[which], self.span_ms, start_ms=self.start_ms))
        elif isinstance(value, (list, tuple)) and len(value) == 2 and all(isinstance(v, (int, float)) for v in value) \
                and len(items) != 2:
            lo, hi = sorted(float(v) for v in value)
            vals = list(rng.uniform(lo, hi, len(items)))
        elif isinstance(value, (list, tuple, np.ndarray)) and not isinstance(value, str):
            if len(value) != len(items):
                raise ValueError(f"set {field}: {len(value)} values for {len(items)} events")
            vals = list(value)
        else:
            vals = [value] * len(items)
        for e, v in zip(items, vals):
            e[field] = float(v) if isinstance(v, (int, float, np.floating, np.integer)) and not isinstance(v, bool) else v
        return self

    def follow(self, pool, mask, rng=None) -> "Events":
        """Each event the sound of the pool that fits the mask where it is (its "sound": the pool's index, as
        voice(pool) reads it; "mask_level" the mask there). By level: a sound of a role that follows a mask
        carries the level it stands for (mask_level), others are spread by loudness within the pool. Among the
        FOLLOW_NEAREST closest, the drawing's shape there decides: at an entrance (an "edge" event, or an
        enter) the sharpest attack, in a held stretch of a second or more the longest sound, in a rise or a
        fall the softest attack; elsewhere one of the two closest, by chance."""
        import audio_mask
        rng = ac.chances(rng)
        items = list(pool.values())[0] if isinstance(pool, dict) and len(pool) == 1 else pool
        items = list(items) if isinstance(items, (list, tuple)) else [items]
        if not items or not len(self):
            return self
        if isinstance(mask, audio_mask.Field):
            mask = mask.amount()
        levels = _pool_levels(items)
        times = np.array([e["at_ms"] for e in self], dtype=np.float64)
        here = mask.at(times)
        parts = mask.shape()

        def kind_at(t: float, e: Dict[str, Any]) -> str:
            if "edge" in e or any(q["kind"] == "enter" and abs(q["from_ms"] - t) <= 60.0 for q in parts):
                return "enter"
            for q in parts:
                if q["from_ms"] <= t <= q["to_ms"] and q["kind"] not in ("enter", "cut"):
                    return "hold" if q["kind"] == "hold" and q["to_ms"] - q["from_ms"] >= 1000.0 else q["kind"]
            return ""
        for e, t, v in zip(self, times, here):
            near = sorted(range(len(items)), key=lambda i: abs(levels[i] - float(v)))[:FOLLOW_NEAREST]
            kind = kind_at(float(t), e)
            if kind == "enter":
                pick = min(near, key=lambda i: _measure(items[i], "attack_ms", 1e9))
            elif kind == "hold":
                pick = max(near, key=lambda i: _measure(items[i], "sustain_ms", None) or _length(items[i]))
            elif kind in ("rise", "fall"):
                pick = max(near, key=lambda i: _measure(items[i], "attack_ms", -1.0))
            else:
                pick = near[int(rng.integers(0, min(2, len(near))))]
            e["sound"], e["mask_level"] = int(pick), round(float(v), 3)
        return self

    def thin(self, keep, rng=None) -> "Events":
        """Only some of them: keep is the chance each stays (a number, or a curve over the span: a
        stream that dies away by thinning, as rain stops, instead of fading). Form, not texture: what
        is thinned out gets quieter (steady evens out the density, not the thinning)."""
        rng = ac.chances(rng)
        k = _at(keep, self._local(), self.span_ms, start_ms=self.start_ms) if ac.is_curve(keep) else np.full(len(self), float(keep))
        draw = rng.uniform(0, 1, len(self))
        return self._like([e for e, p, d in zip(self, k, draw) if d < p])

    def every(self, n: int, offset: int = 0) -> "Events":
        """One event in n (from offset): an accent, an echo on some of them."""
        return self[int(offset)::max(1, int(n))]

    def __add__(self, other) -> "Events":
        """Two lists as one, in time order (a stream and what it spawned; two sections)."""
        items = sorted(list(self) + list(other), key=lambda e: e["at_ms"])
        span = max(self.span_ms, getattr(other, "span_ms", 0.0))
        return Events(items, span, self.start_ms)

    def share(self, field: str, weights: Dict[str, Any], rng=None, start_ms: Optional[float] = None,
              end_ms: Optional[float] = None) -> "Events":
        """Give each event one of several names, by chance in proportion to their weights at its time
        (each a number or a curve over the span): ev.share("sound", {"water": [[0, 1], [1, 0.2]],
        "glass": [[0, 0], [1, 0.8]]}) is rain turning to glass, drop by drop. Returns the list."""
        rng = ac.chances(rng)
        if not weights:
            raise ValueError("share: {name: weight (a number or a curve)}")
        names = list(weights)
        lo_ms = -np.inf if start_ms is None else float(start_ms)
        hi_ms = np.inf if end_ms is None else float(end_ms)
        which = [k for k, e in enumerate(self) if lo_ms <= e["at_ms"] < hi_ms]
        if not which:
            return self
        local = self._local()[which]
        w = np.stack([np.clip(_at(weights[n], local, self.span_ms, start_ms=self.start_ms), 0.0, None) for n in names],
                     axis=1)
        total = w.sum(axis=1)
        draw = rng.uniform(0, 1, len(which))
        for k, row, t, d in zip(which, w, total, draw):
            if t <= 0:
                continue   # no weight there: the event keeps what it had
            self[k][field] = names[int(np.searchsorted(np.cumsum(row) / t, d, side="right").clip(0, len(names) - 1))]
        return self

    def spawn(self, count=(2, 6), within_ms=(40.0, 300.0), fall_db: float = -12.0, spread: float = 0.15,
              early: float = 2.0, inherit=("pan", "depth", "send"), rng=None) -> "Events":
        """Events inside events: each event's own small cloud (a drop splashing, a hit's debris, a
        call's echoes). count: children each ([low, high]); within_ms: how long after it they fall
        ([low, high]: each cloud its own); early > 1: more of them soon after (2: the density falling
        as a decay); fall_db: the last of a cloud so much quieter than the first (by time); spread:
        how far around the parent's pan; inherit: the parent's fields each child has (of played
        events: "sound", "with", "blend", "fx" too: the splash made of the drop's own sound). Each
        child says its "parent" (an index of this list). Returns the children: play them with
        another voice, or join them (ev + kids)."""
        rng = ac.chances(rng)
        n_r, w_r = _range(count, "count"), _range(within_ms, "within_ms")
        kids: List[Dict[str, Any]] = []
        for k, e in enumerate(self):
            n = int(round(_draw(n_r, rng)))
            if n <= 0:
                continue
            span = max(1.0, _draw(w_r, rng))
            offs = np.sort(span * rng.uniform(0, 1, n) ** max(0.1, float(early)))
            for o in offs:
                child = {f: e[f] for f in inherit if f in e}
                child["at_ms"] = round(float(e["at_ms"] + max(o, 1.0)), 2)
                child["parent"] = k
                child["gain_db"] = round(float(fall_db) * float(o) / span, 2)
                if "pan" in e:
                    child["pan"] = float(np.clip(float(e["pan"]) + rng.uniform(-1, 1) * float(spread), -1, 1))
                elif spread:
                    child["pan"] = float(np.clip(rng.uniform(-1, 1) * float(spread), -1, 1))
                kids.append(child)
        kids.sort(key=lambda c: c["at_ms"])
        end = self.start_ms + self.span_ms
        return Events([c for c in kids if c["at_ms"] < end], self.span_ms, self.start_ms)


EDGE_CLEAR_MS = 40.0   # an event at an edge: the chance ones this close to it go (one attack, not two)


def edge_times(edges) -> List[tuple]:
    """[(ms, jump)] of the entrances asked for: a mask's lane (its rising edges), its edges() (the rising
    ones), or times in ms (jump 1)."""
    if edges is None:
        return []
    if hasattr(edges, "edges") and callable(edges.edges):
        edges = edges.edges()
    out = []
    for e in edges:
        if isinstance(e, dict):
            if e.get("rise", True):
                out.append((float(e["at_ms"]), round(float(e.get("to", 1.0)) - float(e.get("from", 0.0)), 3)))
        else:
            out.append((float(e), 1.0))
    return sorted(out)


def vel_db(vel: float) -> float:
    """A bach/MIDI velocity (1..127) as dB: 40 log10(vel / 127) (100: -4.2 dB, 64: -11.9 dB)."""
    return round(40.0 * float(np.log10(max(1.0, min(127.0, float(vel))) / 127.0)), 2)


def score_event(note: Dict[str, Any]) -> Dict[str, Any]:
    """An event of a score's note: at its onset, at its "pitch" (mc), as long as it ("length_ms"), as loud as its
    velocity ("gain_db", vel_db), and its "vel" and "voice"."""
    return {"at_ms": round(float(note["onset"]), 2), "pitch": float(note["pitch"]), "length_ms": float(note["dur"]),
            "gain_db": vel_db(note.get("vel", 100)), "vel": float(note.get("vel", 100)), "voice": int(note.get("voice", 1))}


def make_events(span_ms: float, start_ms: float = 0.0, density=4.0, regularity: float = 0.0, bursts=1,
                burst_ms=(60.0, 150.0), times=None, rng=None, edges=None) -> Events:
    """The events of a span: from onsets() (density, regularity, bursts), or at given times (ms from
    the canvas's start, or another list's events), or a score mask's notes (times=ac.mask("<score>"): each
    note an event with its pitch, length and velocity, score_event). edges (edge_times: a mask's lane, its edges(), or ms):
    an event exactly at each entrance, "edge" its jump (0..1), the chance events next to it gone."""
    rng = ac.chances(rng)
    if hasattr(times, "notes") and callable(times.notes):   # a score: its notes, all they say (onset, pitch, dur, vel)
        items = [score_event(n) for n in times.notes() if start_ms <= n["onset"] < start_ms + span_ms]
    elif times is not None:
        got = sorted(float(e["at_ms"]) if isinstance(e, dict) else float(e) for e in times)
        items = [{"at_ms": round(t, 2)} for t in got if start_ms <= t < start_ms + span_ms]
    else:
        # a mask's lane is in ms from the result's start: onsets reads it from this span's start
        here = density.window(start_ms) if getattr(density, "absolute", False) else density
        made = onsets(span_ms, here, regularity, bursts, burst_ms, rng)
        born = _at(density, np.array([m[0] for m in made]), span_ms, start_ms=start_ms) if made else []
        items = [{"at_ms": round(start_ms + t, 2), "density": round(float(d), 3), **({"burst": i} if i else {})}
                 for (t, i), d in zip(made, born)]
    marks = [(t, j) for t, j in edge_times(edges) if start_ms <= t < start_ms + span_ms]
    if marks:
        items = [e for e in items if all(abs(e["at_ms"] - t) >= EDGE_CLEAR_MS for t, _ in marks)]
        items += [{"at_ms": round(t, 2), "edge": j} for t, j in marks]
        items.sort(key=lambda e: e["at_ms"])
    return Events(items, span_ms, start_ms)


# ── Voice: what each event is ──────────────────────────────────────────── #
# A sampler plays one recording again and again; an instrument never sounds twice alike. A voice
# is a pool of sounds (many files, or the attacks of one big file) and makes each event a new
# instance of it:
#   - every sound of the pool exists as `variants` round-robin variants (vary: a little faster or
#     slower, brighter or darker, struck a few ms later, cut a little shorter, softer or louder);
#   - pick "hybrid": the pool is `hybrids` true morphs of random pairs of its sounds, each at its
#     own amount (blend [low, high]): every event a sound no recording has;
#   - pick "position": events along the list, one between two sounds a morph of the two;
#   - an event can say exactly what it is: "sound" (an index of the pool), "with" and "blend" (a
#     morph of the two at that amount), "variant", and its own "cents", "tone" (dB brighter or
#     darker), "decay_ms", "length_ms", "reverse", "gain_db", "pan", "depth".
# treat(Sound) -> Sound runs once on every sound of the pool (and every hybrid) before the
# variants: a resonator, a cross with something, a formant shift, any chain of calls. Morphs,
# treatments and variants are made once and kept; per event only cheap steps remain.
# fx {name: Sound -> Sound}: effects some events have and others not. An event's "fx" (a name or a
# list of names, or "a+b", applied in order; ev.set("fx", list): always one value per event, a chain for all
# is one string ev.set("fx", "a+b")) or fx_of(sound, index) (the pool's item: a unit can be asked its
# descriptors without being read) chooses them; each sound with each chain is made once, after
# treat and before the variants (so a file's ring varies as the file does).
# The pool is read lazily: a sound is read when an event first needs it, and everything made from
# it is kept within VOICE_MEMORY_MB (least recently used out first): thousands of files are fine.


VOICES_MEMORY_MB = 384.0   # every voice's kept arrays together, in one worker: past it, the largest voice gives up its
                           # oldest (2026-12-08: 1 GB for each voice, several voices in a recipe, every worker)


class _Kept:
    """Arrays by key, at most so many bytes, the least recently used given up first; and every _Kept together
    within VOICES_MEMORY_MB."""
    _every: "weakref.WeakSet" = None   # type: ignore[assignment]

    def __init__(self, mb: float) -> None:
        import weakref
        from collections import OrderedDict
        self.items: "OrderedDict[Any, np.ndarray]" = OrderedDict()
        self.budget, self.bytes = int(min(float(mb), VOICES_MEMORY_MB) * 2 ** 20), 0
        if _Kept._every is None:
            _Kept._every = weakref.WeakSet()
        _Kept._every.add(self)

    @classmethod
    def _total(cls) -> int:
        return sum(k.bytes for k in cls._every) if cls._every is not None else 0

    def get(self, key, default=None):
        got = self.items.get(key)
        if got is None:
            return default
        self.items.move_to_end(key)
        return got

    def __contains__(self, key) -> bool:
        return key in self.items

    def __setitem__(self, key, value: np.ndarray) -> None:
        old = self.items.pop(key, None)
        if old is not None:
            self.bytes -= old.nbytes
        self.items[key] = value
        self.bytes += value.nbytes
        while self.bytes > self.budget and len(self.items) > 1:
            _, gone = self.items.popitem(last=False)
            self.bytes -= gone.nbytes
        while _Kept._total() > VOICES_MEMORY_MB * 2 ** 20:   # all voices together: the largest gives way
            largest = max(_Kept._every, key=lambda k: k.bytes)
            if len(largest.items) <= 1:
                break
            _, gone = largest.items.popitem(last=False)
            largest.bytes -= gone.nbytes

    def __len__(self) -> int:
        return len(self.items)


class _Pool:
    """The voice's sounds as stereo float32 at its rate, each read when first asked for."""

    def __init__(self, sounds: Sequence[Any], sr: float, kept: _Kept) -> None:
        self.sounds, self.sr, self.kept = sounds, sr, kept
        self.reads = 0

    def __len__(self) -> int:
        return len(self.sounds)

    def __getitem__(self, i: int) -> np.ndarray:
        got = self.kept.get(("raw", i))
        if got is None:
            s = self.sounds[i]
            if not hasattr(s, "at_rate") and hasattr(s, "sound"):   # a database unit: read now
                s = s.sound(48000.0)
            got = ac.channels(ac.as_frames(s.at_rate(self.sr) if hasattr(s, "at_rate") else s), 2).astype(np.float32)
            self.kept[("raw", i)] = got
            self.reads += 1
        return got

# The fields an event may carry, besides the QUALITIES below: what Voice and play read of it (the
# skill's sheet of the library lists them from here: a field added to what they read goes here too).
EVENT_FIELDS = ("at_ms", "sound", "position", "with", "blend", "variant", "cents", "pitch", "tone", "decay_ms", "length_ms",
                "reverse", "gain_db", "pan", "az", "el", "distance", "spread", "depth", "send", "fx")
BLEND_STEPS = 8   # a morph's amount: one of so many steps between the two
# An event's qualities: a value 0..1 is a place among the candidates (its source, or the whole pool),
# by rank: bright 0.9 is brighter than nine in ten of them, whatever the pool. Each quality is a
# descriptor of the database (a unit is not read to know it), or measured on a Sound's samples.
QUALITIES = {
    "bright": ("centroid_mean", 1.0),     # the spectral centroid
    "noisy": ("periodicity_mean", -1.0),  # the less periodic, the noisier (the database's flatness tells nothing)
    "rough": ("roughness_mean", 1.0),
    "sharp": ("attack_ms", -1.0),         # the shorter the attack, the sharper
    "tonal": ("pitched", 1.0),            # how much of its sounding time has a pitch
    "long": ("duration_ms", 1.0),
    "loud": ("lufs", 1.0),
    "wide": ("width", 1.0),
    "busy": ("onset_density", 1.0),       # attacks a second inside it
    "high": ("pitch", 1.0),               # its pitch (unpitched sounds: the middle)
}
PERIODIC = 0.5   # measure(): a frame this periodic or more is pitched
PITCHED_SHARE = 0.4   # an event's "pitch" moves only a sound pitched this much of its time (audio_compose.PITCHED_HARDLY)
NEAREST = 8   # an event asking for qualities gets one of the nearest tenth of the candidates, 2 to so
              # many of them (not the same twice in a row)
VARY_CENTS, VARY_TILT_DB, VARY_GAIN_DB = 60.0, 5.0, 1.5   # vary 1: so much speed, colour and level apart
VARY_LATE_MS, VARY_SHORTER = 25.0, 0.35   # and struck up to so late, cut up to so much shorter
PICKS = ("shuffle", "random", "order", "position", "hybrid")
MORPHS = ("model", "mix")   # what a blend of two sounds is: resynthesised between them, or both recordings mixed


def _paths(sound: Any) -> set:
    """The files a voice's sound comes from (a unit's, a Sound's sources'), as real paths."""
    import os
    found = [getattr(sound, "path", None)] + [x.get("path") for x in getattr(sound, "sources", None) or []
                                              if isinstance(x, dict)]
    return {os.path.realpath(str(p)) for p in found if p}


def _role_of(sound: Any) -> Optional[str]:
    """The material role a voice's sound came from (a unit's role, a Sound's one source's), else None."""
    r = getattr(sound, "role", None)
    if r:
        return str(r)
    roles = {x.get("role") for x in getattr(sound, "sources", None) or [] if isinstance(x, dict) and x.get("role")}
    return roles.pop() if len(roles) == 1 else None


class Voice:
    def __init__(self, sounds: Sequence[Any], pick="shuffle", blend=True, vary: float = 0.3, variants: int = 6,
                 pitch_spread: float = 0.0, gain_spread_db: float = 2.0, reverse: float = 0.0, length_ms=None,
                 fade_ms=None, hybrids: int = 24, treat=None, fx=None, fx_of=None,
                 memory_mb: float = VOICE_MEMORY_MB, groups: Optional[Dict[str, List[int]]] = None,
                 morph: str = "model") -> None:
        if not sounds:
            raise ValueError("voice: no sound")
        if pick not in PICKS:
            raise ValueError(f"voice: pick one of {', '.join(PICKS)}")
        if pick == "hybrid" and len(sounds) < 2:   # the material had one piece (s.pieces() of a ringing body):
            pick = "shuffle"                        # that sound, varied, rather than a failed option
            print('voice: pick "hybrid" got one sound: it plays that one, varied (no pairs to morph)',
                  file=sys.stderr, flush=True)
        self.sounds = list(sounds)          # Sounds (audio_compose), or samples
        self.pick, self.vary = pick, float(np.clip(vary, 0.0, 1.0))
        # blend: True/False (morph between neighbours by position), or the range of a hybrid's amount
        self.blend = bool(blend) if isinstance(blend, bool) else True
        self.amounts = (0.25, 0.75) if isinstance(blend, bool) else _range(blend, "blend")
        self.variants, self.hybrids = max(1, int(variants)), max(1, int(hybrids))
        if morph not in MORPHS:
            raise ValueError(f"voice: morph one of {', '.join(MORPHS)}")
        self.morph = morph
        self.pitch_spread, self.gain_spread_db, self.reverse = float(pitch_spread), abs(float(gain_spread_db)), float(reverse)
        self.cut = None if length_ms is None else _range(length_ms, "length_ms")
        self.fades = (CLICK_IN_MS, CLICK_OUT_MS) if fade_ms is None else _range(fade_ms, "fade_ms")
        self.treat = treat
        self.fx = dict(fx or {})
        self.fx_ops: Dict[str, List[Dict[str, Any]]] = {}
        self.treat_ops: List[Dict[str, Any]] = []   # fx name -> what it did (ops and args), once run
        for name, fn in self.fx.items():
            if not callable(fn):
                raise TypeError(f"voice: fx {name!r} is not a function of a Sound")
        if fx_of is not None and not callable(fx_of):
            raise TypeError("voice: fx_of is a function of (sound, index) giving fx names")
        self.fx_of, self.memory_mb = fx_of, float(memory_mb)
        self.groups = {str(k): [int(i) for i in v] for k, v in (groups or {}).items()}
        for name, idx in self.groups.items():
            if not idx or min(idx) < 0 or max(idx) >= len(self.sounds):
                raise ValueError(f"voice: the source {name!r} names sounds the voice has not")
        self.sr: Optional[float] = None

    # made once per run and rate
    def bind(self, sr: float, rng=None) -> "Voice":
        sr = float(sr)
        if self.sr != sr:
            self.sr = sr
            self.kept = _Kept(self.memory_mb)
            self.raw = _Pool(self.sounds, sr, self.kept)
            self._carry: Optional[float] = None
            self._fx_for: Dict[int, tuple] = {}
            self.seed = int(ac.chances(rng).integers(2 ** 31))
            self.last: Dict[tuple, int] = {}
            self._values: Dict[str, np.ndarray] = {}     # quality -> its raw value per sound
            self._ranks: Dict[tuple, np.ndarray] = {}    # (source, quality) -> 0..1 per candidate
            self._decks: Dict[str, List[int]] = {}
            self._near_last: Dict[tuple, int] = {}
            self._uses: Dict[int, int] = {}     # how often each sound was chosen by its qualities
            self._caps: Dict[int, int] = {}     # a role's "sources": each sound's share of its events (_fit)
            self._consec: Dict[int, float] = {}   # ... the chance the next event keeps it (consecutive)
            self._allowed: Optional[List[int]] = None   # ... the sounds its repeat plays (None: all)
            self._run: Dict[tuple, int] = {}    # how many events in a row the last chosen sound has had
            self.pool: List[tuple] = []
            if self.pick == "hybrid":   # random pairs, each at its own amount, never the same pair twice
                r = np.random.default_rng([self.seed, 7])
                n, seen = len(self.raw), set()
                for _ in range(self.hybrids * 4):
                    if len(self.pool) >= self.hybrids:
                        break
                    i, j = (int(v) for v in r.choice(n, 2, replace=False))
                    if (i, j) in seen or (j, i) in seen:
                        if len(seen) >= n * (n - 1) // 2:
                            seen.clear()   # every pair used: again, at other amounts
                        continue
                    seen.add((i, j))
                    q = int(round(r.uniform(*self.amounts) * BLEND_STEPS))
                    self.pool.append(self._key(i, j, q))
        return self

    def carrying_ms(self) -> float:
        """How long its events carry: of all its sounds, or of CARRY_SAMPLE spread over a big pool."""
        if self._carry is None:
            n = len(self.raw)
            idx = range(n) if n <= CARRY_SAMPLE else np.unique(np.linspace(0, n - 1, CARRY_SAMPLE).round().astype(int))
            got = [_carrying_ms(r, self.sr) for r in (self.raw[int(i)] for i in idx) if len(r)]
            if not got:
                raise ValueError("voice: only empty sounds")
            self._carry = float(np.mean(got))
        return self._carry

    def sources(self, i: int) -> List[Dict[str, Any]]:
        """Where sound i comes from, without reading it."""
        s = self.sounds[i]
        if hasattr(s, "sources"):
            return list(s.sources)
        return [s.source()] if hasattr(s, "source") else []

    def chain(self, event: Dict[str, Any], key: tuple) -> tuple:
        """The event's effects: its own "fx", else fx_of of its (first) sound, as a tuple of names."""
        if "fx" in event:
            names = event["fx"]
        elif self.fx_of is not None:
            i = key[1]
            if i not in self._fx_for:
                self._fx_for[i] = self._names(self.fx_of(self.sounds[i], i))
            return self._fx_for[i]
        else:
            return ()
        return self._names(names)

    def _names(self, names) -> tuple:
        if names is None or names == "" or (isinstance(names, float) and np.isnan(names)):
            return ()
        if isinstance(names, str):
            names = names.split("+")   # "shift+ring": a chain in one string
        got = tuple(str(n).strip() for n in names if n and str(n).strip())
        for n in got:
            if n not in self.fx:
                raise ValueError(f"event fx {n!r}: the voice has fx {', '.join(self.fx) or 'none'} (voice(fx={{...}}))")
        return got

    @staticmethod
    def _key(i: int, j: Optional[int] = None, q: int = 0) -> tuple:
        """("s", i): sound i; ("m", i, j, q): i becoming j, q / BLEND_STEPS of the way."""
        if j is None or j == i or q <= 0:
            return ("s", int(i))
        if q >= BLEND_STEPS:
            return ("s", int(j))
        return ("m", int(i), int(j), int(q))

    def _treated(self, y: np.ndarray) -> np.ndarray:
        if self.treat is None:
            return y
        import audio_compose
        made = self.treat(audio_compose.Sound(y, self.sr))
        if getattr(made, "history", None):   # what treat does, for the maquette (the same for every sound)
            self.treat_ops = list(made.history)
        made = made.samples if hasattr(made, "samples") else made
        return ac.channels(ac.as_frames(np.nan_to_num(made)), 2).astype(np.float32)

    def _base(self, key: tuple, fx: tuple = ()) -> np.ndarray:
        if fx:   # the treated sound through the chain, once per sound and chain
            got = self.kept.get(("f", key, fx))
            if got is None:
                got = self._base(key)
                import audio_compose
                for name in fx:
                    made = self.fx[name](audio_compose.Sound(got, self.sr))
                    if getattr(made, "history", None):
                        self.fx_ops[name] = list(made.history)
                    made = made.samples if hasattr(made, "samples") else made
                    got = ac.channels(ac.as_frames(np.nan_to_num(made)), 2).astype(np.float32)
                self.kept[("f", key, fx)] = got
            return got
        if key[0] == "s" and self.treat is None:
            return self.raw[key[1]]           # kept once, as read
        got = self.kept.get(key)
        if got is None:
            if key[0] == "s":
                got = self.raw[key[1]]
            else:
                import audio_engines as ae
                a, b = self.raw[key[1]], self.raw[key[2]]
                n = max(len(a), len(b), 4096)   # both as long, silence after: never a looped tail
                pad = lambda x: np.pad(x, ((0, n - len(x)), (0, 0)))
                if self.morph == "mix":   # both recordings heard as they are, the blend their balance
                    q = key[3] / BLEND_STEPS
                    got = pad(a) * np.float32(np.cos(q * np.pi / 2)) + pad(b) * np.float32(np.sin(q * np.pi / 2))
                else:
                    got = ae.morph(pad(a), pad(b), self.sr, position=key[3] / BLEND_STEPS,
                                   rng=np.random.default_rng([self.seed, key[1], key[2], key[3]]))
                got = np.nan_to_num(got).astype(np.float32)
                loud = np.nonzero(np.abs(got).max(axis=1) > ac.db(-70.0))[0]
                got = got[:loud[-1] + 1] if len(loud) else got[:1]
            got = self._treated(got)
            self.kept[key] = got
        return got

    def _variant(self, key: tuple, j: int, fx: tuple = ()) -> np.ndarray:
        vkey = ("v", key, j, fx)
        got = self.kept.get(vkey)
        if got is None:
            y = self._base(key, fx)
            v = self.vary
            if v > 0 and len(y) > 64:
                r = np.random.default_rng([self.seed, zlib.crc32(repr(key).encode()), j])   # stable across processes
                ms_ = len(y) * 1000.0 / self.sr
                late = r.uniform(0, 1) * v * min(VARY_LATE_MS, 0.08 * ms_)
                y = y[ac.ms(self.sr, late):]
                if ms_ > 150.0:   # long enough to end a little sooner
                    keep = ac.ms(self.sr, (ms_ - late) * (1.0 - v * r.uniform(0, VARY_SHORTER)))
                    y = y[:max(64, keep)]
                    y = _faded(y, self.sr, 0.0, len(y) * 250.0 / self.sr)
                cents = r.uniform(-1, 1) * v * VARY_CENTS
                if abs(cents) >= 1 and len(y) > 4:
                    y = at.varispeed(y, self.sr, cents)
                tilt = r.uniform(-1, 1) * v * VARY_TILT_DB
                if abs(tilt) >= 0.25:
                    y = at.filter(y, self.sr, "highshelf", 2500.0, q=0.707, gain_db=tilt)
                y = _faded(y, self.sr, 1.5 if late else 0.0, 0.0) * ac.db(r.uniform(-1, 1) * v * VARY_GAIN_DB)
            got = np.ascontiguousarray(y, dtype=np.float32)
            self.kept[vkey] = got
        return got

    # ── sources and qualities ── #
    def _candidates(self, source: Optional[str]) -> List[int]:
        if source is None:
            every = list(range(len(self.sounds)))
        elif source not in self.groups:
            have = ", ".join(self.groups) or "none: voice({name: sounds, ...}) names them"
            raise ValueError(f"event source {source!r}: the voice has sources {have}")
        else:
            every = self.groups[source]
        allowed = getattr(self, "_allowed", None)
        if allowed is None:
            return every
        kept = set(allowed)
        return [i for i in every if i in kept] or every   # a role's repeat: the sounds it plays

    def _value(self, quality: str) -> np.ndarray:
        """The raw descriptor of quality for every sound of the voice (nan where it has none)."""
        got = self._values.get(quality)
        if got is None:
            column, sign = QUALITIES[quality]
            got = np.full(len(self.sounds), np.nan)
            for i, snd in enumerate(self.sounds):
                v, known = None, False
                if hasattr(snd, "corpus"):   # a database unit: its descriptor, the unit not read
                    known = column in getattr(snd.corpus, "columns", ())
                    v = snd.get(column) if known else None
                elif not hasattr(snd, "samples") and hasattr(snd, "__getitem__"):
                    try:
                        v, known = snd[column], True
                    except (KeyError, IndexError, TypeError):
                        pass
                if not known:
                    v = self._measured(i).get(column)
                if v is not None and np.isfinite(float(v)):
                    got[i] = sign * float(v)
            self._values[quality] = got
        return got

    def _measured(self, i: int) -> Dict[str, float]:
        """The descriptors QUALITIES names, measured on sound i's samples (a Sound, not a unit)."""
        key = ("q", i)
        if not hasattr(self, "_measures"):
            self._measures: Dict[tuple, Dict[str, float]] = {}
        got = self._measures.get(key)
        if got is None:
            got = measure(self.raw[i], self.sr)
            self._measures[key] = got
        return got

    def _rank(self, source: Optional[str], quality: str) -> np.ndarray:
        """0..1 per candidate of the source: its place by the quality (ties and the unknown: the middle)."""
        key = (source, quality)
        got = self._ranks.get(key)
        if got is None:
            v = self._value(quality)[self._candidates(source)]
            got = np.full(len(v), 0.5)
            known = np.isfinite(v)
            if known.sum() > 1:
                from scipy.stats import rankdata
                got[known] = (rankdata(v[known]) - 1.0) / (known.sum() - 1.0)
            self._ranks[key] = got
        return got

    def _choose(self, source: Optional[str], asked: Dict[str, float], rng, tag: str) -> int:
        """A sound of the source: the nearest to the qualities asked (one of NEAREST, never the same
        twice in a row), or the next of the source's deck when none is asked."""
        cand = self._candidates(source)
        last = self._near_last.get((tag, source))
        if last is not None and last in cand and self._consec.get(last, 0.0) > 0:   # a role's consecutive: kept
            run = self._run.get((tag, source), 1)
            c = self._consec[last]
            if run < self._caps.get(last, 1 << 30) and (c >= 0.999 or float(rng.uniform()) < c):
                self._run[(tag, source)] = run + 1
                self._uses[last] = self._uses.get(last, 0) + 1
                return last
        self._run[(tag, source)] = 1
        if len(cand) == 1:
            return cand[0]
        if not asked:
            deck = self._decks.get(source or "")
            if not deck:
                deck = [cand[int(k)] for k in rng.permutation(len(cand))]
                last = self._near_last.get((tag, source))
                if last is not None and deck[-1] == last:
                    deck[0], deck[-1] = deck[-1], deck[0]
                self._decks[source or ""] = deck
            i = deck.pop()
            self._near_last[(tag, source)] = i
            return i
        d = np.zeros(len(cand))
        for q, want in asked.items():
            d += (self._rank(source, q) - float(np.clip(want, 0.0, 1.0))) ** 2
        k = int(np.clip(round(0.1 * len(cand)), 2, NEAREST))
        ranked = np.argsort(d + rng.uniform(0, 1e-9, len(d)))
        if self._caps:   # a role's repeat: the nearest of those not yet played their share
            free = [int(o) for o in ranked if self._uses.get(cand[int(o)], 0) < self._caps.get(cand[int(o)], 1 << 30)]
            ranked = np.array(free or [int(o) for o in ranked])
        order = ranked[:k]
        last = self._near_last.get((tag, source))
        near = [cand[int(k)] for k in order]
        if len(near) > 1 and last in near:
            near.remove(last)
        i = near[int(rng.integers(len(near)))]
        self._near_last[(tag, source)] = i
        self._uses[i] = self._uses.get(i, 0) + 1
        return i

    def _index(self, value, name: str) -> int:
        i = int(value)
        if not 0 <= i < len(self.raw):
            raise ValueError(f"event {name} {i}: the voice has sounds 0..{len(self.raw) - 1}")
        return i

    def keys(self, events: Events, rng=None) -> List[tuple]:
        """Each event's sound (a key of _base): what the event says, else the voice's pick. A voice of a role
        with "sources" first fits its pool to it (_fit): as many sounds as its repeat says, in runs as its
        consecutive says."""
        rng = ac.chances(rng)
        self._fit(events, rng)
        return self._keys(events, rng)

    def _fit(self, events: Events, rng) -> None:
        """For each role with "sources" (audio_compose.contract_of, the panel's dials in it): how many events
        play its sounds (tried first on a copy of the chances), so how many different sounds they use
        (audio_sources.need: events^(1-repeat), its count's bounds). More than it has: the role asked for more
        (audio_compose.more, widened when the databases have few), joining the role's source when the voice
        has named sources. Fewer: only its first so many play. Each sound's share of the events (its cap) and
        the chance the next event keeps it (consecutive) are set for _keys and _choose."""
        compose = sys.modules.get("audio_compose")
        self._caps, self._consec, self._allowed = {}, {}, None
        if compose is None or self.pick == "hybrid" or not len(events):
            return
        import audio_sources
        roles: Dict[str, List[int]] = {}
        for i, snd in enumerate(self.sounds):
            r = _role_of(snd)
            if r:
                roles.setdefault(r, []).append(i)
        wants = {r: compose.contract_of(r) for r in roles}
        wants = {r: c for r, c in wants.items() if c}
        if not wants:
            return
        import copy
        import math
        saved = (copy.deepcopy(self._decks), dict(self._near_last), dict(self._uses), dict(self._run))
        probe = self._keys(events, copy.deepcopy(rng))
        self._decks, self._near_last, self._uses, self._run = saved
        where = {i: r for r, idx in roles.items() for i in idx}
        count = {r: 0 for r in wants}
        for key in probe:
            for r in {where.get(i) for i in self.used(key)}:
                if r in count:
                    count[r] += 1
        grew, shrank = False, False
        playing: List[int] = []
        for r, idx in roles.items():
            c = wants.get(r)
            if c is None:
                playing += idx
                continue
            n = audio_sources.need(c, count[r]) or len(idx)
            have = idx
            if n > len(have):
                known = {getattr(self.sounds[i], "key", None) for i in have} - {None}
                files = {p for i in have for p in _paths(self.sounds[i])}   # different sounds: different files
                got = []
                for u in compose.more(r, n - len(have)):
                    mine = _paths(u)
                    if getattr(u, "key", None) in known or (mine and mine & files):
                        continue
                    files |= mine
                    got.append(u)
                if got:
                    start = len(self.sounds)
                    self.sounds.extend(got)   # the pool reads the same list: read when an event needs them
                    added = list(range(start, len(self.sounds)))
                    have = have + added
                    for name, members in self.groups.items():   # into the source its role's sounds are in
                        if set(members) & set(idx):
                            members.extend(added)
                            break
                    grew = True
            if n < len(have):   # as few as its repeat says: its first ones (the role's order, best first)
                shrank = True
            have = have[:max(1, n)]
            playing += have
            share = max(1, int(math.ceil(count[r] / max(1, len(have)))))
            self._caps.update({i: share for i in have})
            k = float(c.get("consecutive") or 0.0)
            if k > 0:
                self._consec.update({i: k for i in have})
        playing += [i for i in range(len(self.sounds)) if i not in where]   # sounds of no role, and added ones
        if shrank:
            self._allowed = sorted(set(playing))
        if grew or shrank:   # what was known of the sounds by index is known again
            self._values.clear()
            self._ranks.clear()
            self._decks.clear()
            self._carry = None

    def _runs(self, picked: List[int], count: int, rng) -> List[int]:
        """The picks with each sound kept for a run (consecutive: geometric, mean 1/(1-c); 1: its whole share),
        as many as count."""
        if not self._consec:
            return picked[:count]
        out: List[int] = []
        for i in picked:
            if len(out) >= count:
                break
            c = self._consec.get(i, 0.0)
            share = self._caps.get(i, count)
            run = 1 if c <= 0 else share if c >= 0.999 else min(share, int(rng.geometric(1.0 - c)))
            out += [i] * max(1, run)
        return out[:count]

    def _keys(self, events: Events, rng) -> List[tuple]:
        index = list(self._allowed) if getattr(self, "_allowed", None) is not None else list(range(len(self.raw)))
        n = len(index)
        if self.pick == "hybrid":
            chosen = [self.pool[i] for i in picks(len(events), len(self.pool), "shuffle", rng=rng)]
        elif self.pick == "position":
            chosen, local = [], events._local()
            for k, e in enumerate(events):
                pos = e.get("position")
                pos = (local[k] / max(events.span_ms, 1.0)) if pos is None else float(pos)
                x = float(np.clip(pos, 0.0, 1.0)) * (n - 1)
                i = min(int(np.floor(x)), max(0, n - 2))
                if n == 1 or not self.blend:
                    chosen.append(("s", index[int(round(x))]))
                else:
                    chosen.append(self._key(index[i], index[i + 1], int(round((x - i) * BLEND_STEPS))))
        else:
            chosen = [("s", i) for i in self._runs([index[k] for k in picks(len(events), n, self.pick, rng=rng)],
                                                   len(events), rng)]
        out = []
        for e, key in zip(events, chosen):   # the event's own word wins
            asked = {q: float(e[q]) for q in QUALITIES if q in e and e[q] is not None}
            s, w = e.get("sound"), e.get("with")
            if s is None and w is None and not asked:
                out.append(key)
                continue
            if isinstance(s, str) or (s is None and asked):
                i = self._choose(s, asked, rng, "sound")
            else:
                i = self._index(s if s is not None else key[1], "sound")
            if w is None:
                j = None
            elif isinstance(w, str):
                j = self._choose(w, asked, rng, "with")
            else:
                j = self._index(w, "with")
            q = int(round(float(np.clip(e.get("blend", 0.5), 0, 1)) * BLEND_STEPS)) if j is not None else 0
            out.append(self._key(i, j, q))
        return out

    def render(self, event: Dict[str, Any], key: tuple, rng) -> tuple:
        """(stereo samples, what was decided) of one event, before its level, depth and side."""
        if "variant" in event:
            j = int(event["variant"]) % self.variants
        else:
            j = int(rng.integers(self.variants))
            if self.variants > 1 and self.last.get(key) == j:
                j = (j + 1 + int(rng.integers(self.variants - 1))) % self.variants
        self.last[key] = j
        cents = float(event.get("cents", 0.0)) + (float(rng.uniform(-1, 1)) * self.pitch_spread if self.pitch_spread else 0.0)
        untuned = False
        if event.get("pitch") is not None:   # midicents: the sound moved so that its own pitch lands there
            own = self.own_pitch(key[1])
            if own is None:
                untuned = True
            else:
                cents += float(event["pitch"]) - own
        fx = self.chain(event, key)
        ckey = ("c", key, j, int(round(cents / PITCH_STEP)), fx)
        y = self.kept.get(ckey)
        if y is None:
            y = self._variant(key, j, fx)
            if ckey[3] and len(y) > 4:
                y = at.varispeed(y, self.sr, ckey[3] * PITCH_STEP).astype(np.float32)
            self.kept[ckey] = y
        backwards = bool(event["reverse"]) if "reverse" in event else (
            bool(self.reverse) and float(rng.uniform(0, 1)) < self.reverse)
        if backwards:
            y = y[::-1]
        cut = event.get("length_ms")
        cut = _draw(self.cut, rng) if cut is None and self.cut is not None else cut
        if cut is not None and ac.ms(self.sr, float(cut)) < len(y):
            y = y[:max(1, ac.ms(self.sr, float(cut)))]
        y = np.ascontiguousarray(y, dtype=np.float32)
        if event.get("decay_ms"):   # its own decay: falling 60 dB in decay_ms
            t = np.arange(len(y)) / self.sr
            y = y * (10.0 ** (-3.0 * t / (float(event["decay_ms"]) / 1000.0)))[:, None].astype(np.float32)
        if event.get("tone"):       # dB brighter (+) or darker (-), around 2.5 kHz
            y = at.filter(y, self.sr, "highshelf", 2500.0, q=0.707, gain_db=float(np.clip(event["tone"], -24, 24)))
        n_ms = len(y) * 1000.0 / self.sr
        f_in = min(self.fades[0], n_ms * 0.5)
        y = _faded(y, self.sr, f_in, max(0.0, min(self.fades[1], n_ms - f_in)))
        spread = float(np.clip(rng.normal(0, self.gain_spread_db / 2.0), -self.gain_spread_db, self.gain_spread_db)) \
            if self.gain_spread_db else 0.0
        said = {"sound": key[1], "variant": j, "cents": round(cents, 1), "spread_db": spread,
                **({"with": key[2], "blend": round(key[3] / BLEND_STEPS, 3)} if key[0] == "m" else {}),
                **({"reverse": True} if backwards else {}), **({"fx": list(fx)} if fx else {}),
                **({"untuned": True} if untuned else {})}
        return y, said

    def own_pitch(self, i: int) -> Optional[float]:
        """Sound i's own pitch (mc) when it has one (pitched at least PITCHED_SHARE of its time), else None:
        what an event's "pitch" moves it from."""
        p = float(self._value("high")[int(i)])
        tonal = float(self._value("tonal")[int(i)])
        if not np.isfinite(p) or (np.isfinite(tonal) and tonal < PITCHED_SHARE):
            return None
        return p

    def used(self, key: tuple) -> List[int]:
        return [key[1]] if key[0] == "s" else [key[1], key[2]]


def measure(y: np.ndarray, sr: float) -> Dict[str, float]:
    """The descriptors QUALITIES reads, measured on samples (named as the database's columns):
    centroid, flatness, periodicity, pitched and pitch (an autocorrelation's, near the database's pitch model,
    not equal to it; pitch only with periodic frames), attack, duration, loudness, width (frames of 4096)."""
    y = ac.channels(ac.as_frames(np.asarray(y, dtype=np.float32)), 2).astype(np.float64)
    if not len(y) or not np.any(y):
        return {}
    mono = y.mean(axis=1)
    n_fft = 4096
    hop = n_fft // 4
    if len(mono) < n_fft:
        mono = np.pad(mono, (0, n_fft - len(mono)))
    frames = np.lib.stride_tricks.sliding_window_view(mono, n_fft)[::hop] * np.hanning(n_fft)
    mag = np.abs(np.fft.rfft(frames, axis=1)) + 1e-12
    power = (mag ** 2).sum(axis=1)
    w = power / power.sum()
    freqs = np.fft.rfftfreq(n_fft, 1.0 / sr)
    centroid = float(((mag ** 2 * freqs).sum(axis=1) / power) @ w)
    flat = float((np.exp(np.log(mag).mean(axis=1)) / mag.mean(axis=1)) @ w)
    # periodicity: each sounding frame's normalised autocorrelation peak between 40 Hz and 2 kHz (the
    # window's own autocorrelation divided out); pitched: the share of them at PERIODIC or more
    win = np.hanning(n_fft)
    r = np.fft.irfft(mag ** 2, axis=1)
    rw = np.fft.irfft(np.abs(np.fft.rfft(win)) ** 2)
    lo_lag, hi_lag = int(sr / 2000.0), min(int(sr / 40.0), n_fft // 2)
    norm = r[:, lo_lag:hi_lag] / np.maximum(r[:, :1], 1e-20) / np.maximum(rw[lo_lag:hi_lag] / rw[0], 1e-3)
    per = np.clip(norm.max(axis=1), 0.0, 1.0) if hi_lag > lo_lag else np.zeros(len(power))
    sounding = power >= power.max() * 1e-6   # 60 dB under the loudest frame
    periodicity = float(per[sounding].mean()) if sounding.any() else 0.0
    pitched = float((per[sounding] >= PERIODIC).mean()) if sounding.any() else 0.0
    periodic = sounding & (per >= PERIODIC)
    pitch = None   # the median pitch of the periodic frames (mc, A5 = 440 Hz = 6900), from their autocorrelation peak
    if periodic.any() and hi_lag > lo_lag:
        lags = np.argmax(norm[periodic], axis=1) + lo_lag
        pitch = float(6900.0 + 1200.0 * np.log2(sr / float(np.median(lags)) / 440.0))
    env = np.abs(y).max(axis=1)
    step = max(1, int(sr / 1000))
    env_ms = env[:len(env) // step * step].reshape(-1, step).max(axis=1) if len(env) >= step else env
    attack = float(np.argmax(env_ms)) if len(env_ms) else 0.0
    mid, side = (y[:, 0] + y[:, 1]) / 2.0, (y[:, 0] - y[:, 1]) / 2.0
    e_mid, e_side = float((mid ** 2).sum()), float((side ** 2).sum())
    return {"centroid_mean": centroid, "flatness_mean": flat, "periodicity_mean": periodicity, "pitched": pitched,
            **({"pitch": pitch} if pitch is not None else {}), "attack_ms": attack,
            "duration_ms": len(y) * 1000.0 / sr, "lufs": ac.to_db(float(np.sqrt(np.mean(y ** 2)))),
            "width": e_side / max(e_mid + e_side, 1e-20)}


# ── Space: where each event sits ───────────────────────────────────────── #

def _far(y: np.ndarray, sr: float, d: float) -> np.ndarray:
    """Farther: darker and narrower (its level is play's)."""
    y = at.filter(y, sr, "lowpass", 18000.0 * (FAR_HZ / 18000.0) ** d, q=0.5)
    mid, side = (y[:, :1] + y[:, 1:]) / 2.0, (y[:, :1] - y[:, 1:]) / 2.0 * (1.0 - (1.0 - FAR_WIDTH) * d)
    return np.concatenate([mid + side, mid - side], axis=1).astype(np.float32)


def play(events: Events, voice: Voice, sr: float, *, steady: float = 0.5, pan: float = 0.6, pan_center=0.0, depth=0.0,
         send: float = 0.0, voices: Optional[int] = None, burst_db: float = -1.5, rng=None, channels: int = 2,
         scene=None, scene_feed=None) -> tuple:
    """(dry samples of so many channels from the canvas's start (pan across them in order), what each event sends to a room (or None), the
    events as played, the indexes of the voice's sounds used): see Canvas.play. Each event's
    fields win over the arguments; an event's "send" (0..1) over the depth's.
    More than 2 channels, or a scene (an audio_space.Room): each event a sound in the space, its pan -1..1
    read as -180..180 degrees round (0 in front), its depth 0..1 as 2..16 m, or its own "az", "el" (degrees),
    "distance" (m), "spread" (degrees); its reflections from where it is, what it gives the room's tail
    added to scene_feed (a mono _Bus)."""
    rng = ac.chances(rng)
    voice.bind(sr, rng)
    if not events:
        return np.zeros((0, int(channels)), np.float32), None, Events([], events.span_ms, events.start_ms), []
    keys = voice.keys(events, rng)
    local = events._local()
    t = np.array([e["at_ms"] for e in events])
    # events a second around each: the density each was born with (texture: steady evens it out),
    # not what thin() left (form: a stream thinning out gets quieter, as rain stopping does)
    rate = np.array([float(e["density"]) if "density" in e else np.sum(np.abs(t - x) < 1000.0) / 2.0
                     for e, x in zip(events, t)])
    heard = np.maximum(1.0, rate * max(voice.carrying_ms(), HEARING_MS) / 1000.0)
    steady_db = -10.0 * np.log10(heard) * float(np.clip(steady, 0.0, 1.0))
    centre = _at(pan_center, local, events.span_ms, start_ms=events.start_ms)
    spread = _at(pan, local, events.span_ms, start_ms=events.start_ms)   # a number or a curve: narrow first, wide later (2026-12-05: a curve crashed)
    deep = None if ac.is_curve(depth) else _range(depth, "depth")
    deep_at = _at(depth, local, events.span_ms, start_ms=events.start_ms) if deep is None else None
    s_amount = float(np.clip(send, 0.0, 1.0))

    played: List[Dict[str, Any]] = []
    dry, fed = _Bus(int(channels)), _Bus(int(channels))   # each event added where it starts, kept nowhere else
    ends: List[float] = []
    used = set()
    for k, (e, key) in enumerate(zip(events, keys)):
        if voices is not None:
            ends = [x for x in ends if x > e["at_ms"]]
            if len(ends) >= int(voices):
                continue
        y, said = voice.render(e, key, rng)
        d = float(np.clip(e["depth"] if "depth" in e else (deep_at[k] if deep_at is not None else _draw(deep, rng)), 0, 1))
        in_space = int(channels) > 2 or scene is not None   # a sound in the space: its distance does what depth did
        if d >= 0.05 and not in_space:
            y = _far(y, sr, d)
        g = float(e.get("gain_db", 0.0)) + float(steady_db[k]) + float(e.get("burst", 0)) * float(burst_db) \
            + (0.0 if in_space else FAR_DB * d) + said.pop("spread_db")
        side = float(np.clip(e["pan"] if "pan" in e else centre[k] + float(rng.uniform(-1, 1)) * float(spread[k]), -1, 1))
        if in_space:   # by where it is (2026-12-08: no longer across the speakers in order)
            import audio_space as sp
            y, gave = sp._source(y * ac.db(g), sr, az=e["az"] if "az" in e else side * 180.0, el=e.get("el", 0.0),
                                 distance=float(e["distance"]) if "distance" in e else sp.REFERENCE_M * (1.0 + 7.0 * d * d),
                                 spread=float(e.get("spread", 0.0)), room=scene, n=int(channels), seed=k)
            if gave is not None and scene_feed is not None:
                scene_feed.add(ac.ms(sr, e["at_ms"]), gave[:, None])
        else:
            y = at.pan(y * ac.db(g), side, sr=sr, channels=channels)
        sent = float(np.clip(e["send"], 0, 1)) if "send" in e else (s_amount * (0.4 + 1.6 * d) if s_amount else 0.0)
        dry.add(ac.ms(sr, e["at_ms"]), y)
        if sent:
            fed.add(ac.ms(sr, e["at_ms"]), y * sent)
        n_ms = len(y) * 1000.0 / sr
        ends.append(e["at_ms"] + n_ms)
        used.update(voice.used(key))
        played.append({**e, "duration_ms": round(n_ms, 2), "gain_db": round(g, 2), "pan": round(side, 3),
                       "depth": round(d, 2), **({"send": round(sent, 3)} if sent else {}), **said})
    out = dry.samples()
    sent_out = fed.samples(len(out)) if fed.used else None
    return out, sent_out, Events(played, events.span_ms, events.start_ms), sorted(used)


class _Bus:
    """Samples added where they start, the buffer grown as needed (play's mix: one array, not every event kept
    until the end; 2026-12-08: 250 events on 8 channels held 1.8 GB before they were summed)."""

    def __init__(self, channels: int) -> None:
        self.data = np.zeros((0, channels), np.float32)
        self.end, self.used = 0, False

    def add(self, at: int, y: np.ndarray) -> None:
        need = at + len(y)
        if need > len(self.data):
            grown = np.zeros((max(need, int(len(self.data) * 1.5)), self.data.shape[1]), np.float32)
            grown[:self.end] = self.data[:self.end]
            self.data = grown
        self.data[at:need] += y
        self.end, self.used = max(self.end, need), True

    def samples(self, length: Optional[int] = None) -> np.ndarray:
        n = self.end if length is None else length
        if n == len(self.data):
            return self.data
        if n < len(self.data):   # a copy: the grown buffer's spare end is given back
            return self.data[:n].copy()
        return np.pad(self.data, ((0, n - len(self.data)), (0, 0)))


# ── Focus ──────────────────────────────────────────────────────────────── #

def focus_plan(names: Sequence[str], span_ms: float, changes: int = 4, order=None, at_ms=None, rng=None) -> List[tuple]:
    """[(start ms, the layer in front)], the first at 0."""
    rng = ac.chances(rng)
    names = list(names)
    if len(names) < 2:
        raise ValueError("focus: two layers or more")
    if at_ms is not None:
        starts = [0.0] + sorted(float(a) for a in at_ms if 0 < float(a) < span_ms)
    else:
        parts = max(1, int(changes) + 1)
        share = rng.dirichlet(np.full(parts, 4.0))           # no stretch much shorter than the others
        share = np.maximum(share, 1.0 / (3.0 * parts))
        share = share / share.sum()
        starts = [0.0] + list(np.cumsum(share)[:-1] * span_ms)
    if order is not None:
        unknown = [o for o in order if o not in names]
        if unknown:
            raise ValueError(f"focus: order names {unknown}, not among the layers {names}")
        front = [order[k % len(order)] for k in range(len(starts))]
    else:
        idx = picks(len(starts), len(names), "shuffle", rng=rng)
        front = [names[i] for i in idx]
    return [(round(float(s), 2), f) for s, f in zip(starts, front)]


def focus_weights(names: Sequence[str], plan: Sequence[tuple], span_ms: float, glide: float = 0.5,
                  floor_db: float = -18.0) -> Dict[str, np.ndarray]:
    """{layer: its gain on the 1 ms grid}, equal power over the layers at every moment, and
    {layer + "#front": how much it is in front, 0..1} for the dimming."""
    m = int(np.ceil(span_ms)) + 1
    starts = [p[0] for p in plan] + [span_ms]
    front = {n: np.zeros(m) for n in names}
    for k, (s, name) in enumerate(plan):
        a, b = int(round(s)), int(round(starts[k + 1]))
        front[name][a:b + 1] = 1.0
    g = float(np.clip(glide, 0.0, 1.0))
    for k in range(1, len(plan)):   # each change glides, centred on it, over a part of its shorter neighbour
        s = plan[k][0]
        shorter = min(s - plan[k - 1][0], starts[k + 1] - s)
        w = max(20.0, g * shorter)
        a, b = int(round(s - w / 2)), int(round(s + w / 2))
        a, b = max(0, a), min(m - 1, b)
        if b - a < 2:
            continue
        rise = 0.5 - 0.5 * np.cos(np.pi * np.linspace(0, 1, b - a + 1))
        old, new = plan[k - 1][1], plan[k][1]
        if old == new:
            continue
        front[new][a:b + 1] = rise
        front[old][a:b + 1] = 1.0 - rise
    floor = ac.db(floor_db) if floor_db > -100 else 0.0
    raw = {n: floor + (1.0 - floor) * front[n] for n in names}
    power = np.sqrt(sum(v * v for v in raw.values()))
    out: Dict[str, np.ndarray] = {}
    for n in names:
        out[n] = (raw[n] / np.maximum(power, 1e-9)).astype(np.float32)
        out[n + "#front"] = front[n].astype(np.float32)
    return out


def apply_focus(y: np.ndarray, sr: float, gain: np.ndarray, front: np.ndarray, dim: float) -> np.ndarray:
    """A layer's bus under its focus: its gain, and darker where it is behind (dim 0..1: the lowpass
    behind, from 18 kHz down to 1.5 kHz; dry and dark mixed in amplitude, being the same sound)."""
    n = len(y)
    if not n:
        return y
    t = np.arange(n) * CONTROL / sr
    grid = np.arange(len(gain))
    k = np.interp(t, grid, gain)[:, None]
    if dim > 0:
        f = np.interp(t, grid, front)[:, None]
        dark = at.filter(y, sr, "lowpass", 18000.0 * (1500.0 / 18000.0) ** float(np.clip(dim, 0, 1)), q=0.5)
        y = y * f + dark * (1.0 - f)
    return (y * k).astype(np.float32)
