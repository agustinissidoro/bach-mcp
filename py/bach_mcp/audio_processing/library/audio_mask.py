"""audio_mask: masks, the user's drawing of how something is spread over the result (as a grading
mask in Blender, a control image in AI imaging). A recipe reads them with ac.mask("<name>"); the
values are exact, the code applies them, the model never copies them. What a mask drives, and how
strictly, the user says in the prompt, by its name: the mask holds only the drawing.

The format: one mask is one JSON object (a dictionary from Max, a dict in Python). Time is always
in ms from the start of the result, the units are bach's (midicents, degrees, dB, Hz).

    {"name": "density",            what the code asks for (ac.mask("density"))
     "span_ms": 30000,             its length (default: its last time); after it, its last values hold
     "about": "sparse, a burst at two thirds",   the user's words on it, for the model
     "ramp": [[0, 0], [1, 1]],     what the drawn 0..1 becomes, still 0..1 (Blender's colour ramp):
                                   breakpoints, straight lines between; left out, as drawn
     "range": [2, 40],             then 0..1 becomes low..high in some units (log: true,
     "log": true,                  geometrically: densities, Hz, times); left out, as drawn
     <one of the four kinds:>}

    lane     a value over time (1-D): density, loudness, brightness, attacks, width ...
             "points": [[ms, value], ...]           breakpoints, straight lines between
             "values": [v, v, ...], "step_ms": 50   or sampled, one value every step_ms from 0
    field    a value over time and one more axis (2-D): how much at each pitch, azimuth, frequency
             "axis": {"name": "pitch", "unit": "mc", "low": 3600, "high": 9600, "log": false},
             "values": [[...], [...], ...], "step_ms": 50
                                   one row per axis step, the first row the axis's low end, the last
                                   its high end; one column every step_ms from 0 (an image: time
                                   to the right, the axis upwards). Units: mc, deg, hz, db, m, or ""
    choice   which of several things, over time: weights per name, each a lane (its points, or
             {"values": [...], "step_ms": 50}); where several weigh, each event draws by them
             "lanes": {"water": [[0, 1], [20000, 0]], "glass": [[0, 0], [20000, 1]]}
    score    notes to follow: a bach score as read_score gives it, voices > chords > notes,
             onset (ms) on the chord, pitch (midicents), dur (ms) and vel on the note
             "score": {"voices": [{"chords": [{"onset": 0, "notes": [{"pitch": 6000, "dur": 500}]}]}]}

"kind" may be given ("lane", "field", "choice", "score"); left out, it is the one the keys say.
ramp and range turn a lane's values, a field's amounts and a choice's weights; a score's notes are
as written.

In a recipe:
    d = ac.mask("density")                      a lane is a curve, read in ms from the result's start
    ev = canvas.events(density=d)               (events read it at their own times, in any section)
    ev.set("gain_db", ac.mask("loudness"))
    ev.set("pan", ac.mask("azimuth").peak())    a field's axis value where it is strongest, as a lane
    ev.set("pitch", ac.mask("pitches").draw(ev.times, rng))   each event a value drawn by the field
    ev.share("sound", ac.mask("material").weights)            a choice's weights
    ac.mask("guide").notes()                    a score's notes, [{onset, dur, pitch, vel, voice}]
    d.guide(own, 0.5)                           own (a number or curve) moved toward the mask, by 0.5
    d.window(start_ms)                          a curve that starts at start_ms (a treatment's sound
                                                placed there reads the mask where it sits)
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

import audio_core as ac

KINDS = ("lane", "field", "choice", "score")
UNITS = ("mc", "deg", "hz", "db", "m", "ms", "")
MAX_CELLS = 4_000_000       # a field's rows x columns at most (32 MB of float64)
_UNITS_SAID = ", ".join(u or '""' for u in UNITS)
OUTLINE = 16                # points a description shows of a lane
GATE = 0.05                 # under it a mask is out (the voice silent there): gate, active, shape
SHAPE_STEP_MS = 10.0        # the shape is read on this grid
SLOPE_MS = 100.0            # slope: smoothed over about so long (a painted lane's cells are 50 ms)
EDGE_JUMP = 0.25            # a sharp step: at least this change ...
EDGE_MS = 250.0             # ... within so long (a gradient painted over a second is not one)
HOLD_TOLERANCE = 0.05       # a plateau: within this of its level ...
HOLD_MS = 500.0             # ... for so long at least
EDGE_ON_OFF = 0.1           # a step into or out of silence (across GATE) is sharp from this much on ...
EDGE_ON_OFF_MS = 100.0      # ... within so long (a fade in over a second is a rise, not an entrance)
RISE_PER_S = 0.02           # shape: a rise or fall changes at least this much a second, else it holds
                            # (0 to 1 over 50 s still rises)
SHAPE_MIN_MS = 200.0        # shape: shorter parts join the one before


class MaskError(ValueError):
    """A mask that does not follow the format: the message says what and where."""


def _num(v, where: str) -> float:
    try:
        f = float(v)
    except (TypeError, ValueError):
        raise MaskError(f"{where}: {v!r} is not a number") from None
    if not np.isfinite(f):
        raise MaskError(f"{where}: {v!r} is not a finite number")
    return f


# ── The value transform: ramp, then range ──────────────────────────────── #

class _Turn:
    """What a drawn value becomes: through the ramp (0..1 -> 0..1), then to low..high (log: geometric)."""

    def __init__(self, d: Dict[str, Any], where: str) -> None:
        self.ramp: Optional[Tuple[np.ndarray, np.ndarray]] = None
        if d.get("ramp") is not None:
            pts = _points(d["ramp"], f"{where} ramp")
            self.ramp = (np.array([p[0] for p in pts]), np.array([p[1] for p in pts]))
        self.range: Optional[Tuple[float, float]] = None
        self.log = bool(d.get("log", False))
        if d.get("range") is not None:
            r = d["range"]
            if not isinstance(r, (list, tuple)) or len(r) != 2:
                raise MaskError(f"{where} range: [low, high]")
            lo, hi = _num(r[0], f"{where} range"), _num(r[1], f"{where} range")
            if self.log and (lo <= 0 or hi <= 0):
                raise MaskError(f"{where} range: log needs both ends above 0")
            self.range = (lo, hi)

    def __call__(self, v: np.ndarray) -> np.ndarray:
        v = np.asarray(v, dtype=np.float64)
        if self.ramp is not None:
            v = np.interp(v, self.ramp[0], self.ramp[1])
        if self.range is not None:
            lo, hi = self.range
            u = np.clip(v, 0.0, 1.0)
            v = lo * (hi / lo) ** u if self.log else lo + (hi - lo) * u
        return v

    def about(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        if self.ramp is not None:
            out["ramp"] = [[round(float(a), 4), round(float(b), 4)] for a, b in zip(*self.ramp)]
        if self.range is not None:
            out["range"] = list(self.range)
            if self.log:
                out["log"] = True
        return out


def _points(pts, where: str) -> List[Tuple[float, float]]:
    if not isinstance(pts, (list, tuple)) or not pts:
        raise MaskError(f"{where}: breakpoints [[ms, value], ...], at least one")
    out = []
    for i, p in enumerate(pts):
        if not isinstance(p, (list, tuple)) or len(p) != 2:
            raise MaskError(f"{where}: breakpoint {i} is {p!r}, not [ms, value]")
        out.append((_num(p[0], f"{where} breakpoint {i}"), _num(p[1], f"{where} breakpoint {i}")))
    out.sort(key=lambda p: p[0])
    return out


def _sampled(d: Dict[str, Any], where: str) -> Tuple[np.ndarray, np.ndarray]:
    """A lane's data as (times ms, values): points, or values every step_ms."""
    if "points" in d:
        pts = _points(d["points"], where)
        return np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
    vals = d.get("values")
    if not isinstance(vals, (list, tuple, np.ndarray)) or len(vals) == 0:
        raise MaskError(f"{where}: points [[ms, value], ...] or values [...] with step_ms")
    step = _num(d.get("step_ms"), f"{where} step_ms") if "step_ms" in d else None
    if step is None or step <= 0:
        raise MaskError(f"{where}: values need step_ms, a number above 0 (one value every step_ms from 0)")
    try:
        v = np.asarray(vals, dtype=np.float64)
    except (TypeError, ValueError):
        raise MaskError(f"{where}: values must be numbers") from None
    if v.ndim != 1:
        raise MaskError(f"{where}: values of a lane are one list of numbers")
    if not np.all(np.isfinite(v)):
        raise MaskError(f"{where}: values must be finite numbers")
    return np.arange(len(v)) * step, v


# ── The kinds ──────────────────────────────────────────────────────────── #

class Mask:
    """What every mask has: its name, kind, span, the user's words."""
    kind = ""

    def __init__(self, d: Dict[str, Any], name: str, span_ms: float) -> None:
        self.name = name
        self.span_ms = float(span_ms)
        self.about_text = _about(d)

    def head(self) -> str:
        return f"{self.name}: {self.kind}, {_ms(self.span_ms)}" + (f'. "{self.about_text}"' if self.about_text else "")

    def describe(self) -> str:
        return self.head()


def _about(d: Dict[str, Any]) -> str:
    """The user's words on a mask (its "about"). Keys of the older format (target, follow) are not read:
    the prompt says what a mask drives and how strictly."""
    return str(d.get("about") or "")


def _ms(v: float) -> str:
    return f"{v / 1000:g} s" if v >= 1000 else f"{v:g} ms"


class Lane(ac.Curve, Mask):
    """A value over time. A curve (ac.Curve) read in ms from the start of the result: events read it
    at their own times wherever their section starts; a treatment reads it from the start of the sound
    it treats (window(start_ms) for a sound placed later). at(ms): the values at those times."""
    kind = "lane"
    absolute = True   # audio_events reads it at the events' own times (from the result's start)

    def __init__(self, at, span_ms: float, about: Any, name: str = "", about_text: str = "") -> None:
        self._at_fn = at
        self.name, self.span_ms, self.about_text = name, float(span_ms), about_text
        super().__init__(self._make, about, timed=True)

    @classmethod
    def from_dict(cls, d: Dict[str, Any], name: str, where: str = "") -> "Lane":
        where = where or f"mask {name}"
        t, v = _sampled(d, where)
        turn = _Turn(d, where)
        span = float(d["span_ms"]) if d.get("span_ms") is not None else float(t[-1])

        def at(ms):   # drawn values between the breakpoints, then turned (a log range: geometric between them)
            ms = np.asarray(ms, dtype=np.float64)
            return turn(v[0] + 0 * ms if len(t) == 1 else np.interp(ms, t, v))
        return cls(at, span, {"mask": name, **turn.about()}, name, _about(d))

    def _make(self, n, rate, log, span):
        return self._at_fn(np.arange(n) / rate * 1000.0)

    def at(self, ms) -> np.ndarray:
        """Its values at these times (ms from the result's start)."""
        return np.asarray(self._at_fn(np.asarray(ms, dtype=np.float64)), dtype=np.float64)

    def _like(self, at, about) -> "Lane":
        return Lane(at, self.span_ms, about, self.name, self.about_text)

    def window(self, start_ms: float) -> ac.Curve:
        """A curve that reads the mask from start_ms on: for a sound placed at start_ms."""
        s = float(start_ms)
        return ac.Curve(lambda n, rate, log, span: self._at_fn(s + np.arange(n) / rate * 1000.0),
                        {"window": s, "of": self.about}, True)

    def fit(self, length_ms: float) -> "Lane":
        """The same shape over another length (the mask drawn over 30 s, the result 20 s)."""
        k = self.span_ms / max(float(length_ms), 1e-9)
        return Lane(lambda ms: self._at_fn(np.asarray(ms) * k), float(length_ms), {"fit": float(length_ms), "of": self.about},
                    self.name, self.about_text)

    def guide(self, own, amount: float = 1.0) -> "Lane":
        """own (a number or a curve read in ms from the start) moved toward the mask by amount: 1 the
        mask, 0 own (how strictly: what the prompt says)."""
        f = float(np.clip(amount, 0.0, 1.0))
        own_c = ac.as_curve(own)

        def at(ms):
            ms = np.asarray(ms, dtype=np.float64)
            if own_c is None:
                o = np.full(ms.shape, float(own))
            else:
                o = _read_at(own_c, ms)
            return o + f * (self._at_fn(ms) - o)
        return self._like(at, {"guide": f, "of": self.about})

    def scale(self, low: float, high: float, log: bool = False) -> "Lane":
        """0..1 as low..high (log: geometrically, as densities, Hz and times are heard)."""
        lo, hi = float(low), float(high)
        if log:
            if lo <= 0 or hi <= 0:
                raise MaskError(f"mask {self.name} scale: log needs low and high above 0")
            return self._like(lambda ms: lo * (hi / lo) ** np.clip(self._at_fn(ms), 0.0, 1.0),
                              {"scale": [lo, hi], "log": True, "of": self.about})
        return self._like(lambda ms: lo + (hi - lo) * np.clip(self._at_fn(ms), 0.0, 1.0),
                          {"scale": [lo, hi], "of": self.about})

    def map(self, table: Sequence[Sequence[float]], log: bool = False) -> "Lane":
        """The mapping a prompt asks for, as breakpoints [[mask value, becomes], ...]: straight lines between
        them (log: geometrically, every becomes above 0), the first and last held outside. E.g. a voice's
        density: m.map([[0.05, 0], [0.05, 1], [1, 30]], log=False)."""
        pts = sorted((_num(a, f"mask {self.name} map"), _num(b, f"mask {self.name} map")) for a, b in table)
        if not pts:
            raise MaskError(f"mask {self.name} map: [[mask value, becomes], ...]")
        xs, ys = np.array([a for a, _ in pts]), np.array([b for _, b in pts])
        if log:
            if np.any(ys <= 0):
                raise MaskError(f"mask {self.name} map: log needs every value above 0")
            return self._like(lambda ms: np.exp(np.interp(self._at_fn(ms), xs, np.log(ys))),
                              {"map": [list(p) for p in pts], "log": True, "of": self.about})
        return self._like(lambda ms: np.interp(self._at_fn(ms), xs, ys), {"map": [list(p) for p in pts], "of": self.about})

    def gate(self, threshold: float = GATE) -> "Lane":
        """0 where the mask is under threshold (the voice is out there), the mask elsewhere."""
        th = float(threshold)
        return self._like(lambda ms: np.where(self._at_fn(ms) < th, 0.0, self._at_fn(ms)),
                          {"gate": th, "of": self.about})

    # ── Its shape: what the drawing says beyond its values ── #

    def _grid(self, step_ms: float = SHAPE_STEP_MS) -> Tuple[np.ndarray, np.ndarray]:
        t = np.arange(0.0, self.span_ms + step_ms * 0.5, float(step_ms))
        return t, self.at(t)

    def slope(self) -> "Lane":
        """How fast it changes, in mask units a second (+ rising, - falling), smoothed over SLOPE_MS."""
        t, v = self._grid()
        if len(t) < 2:
            d = np.zeros_like(v)
        else:
            k = max(1, int(round(SLOPE_MS / SHAPE_STEP_MS)))
            smooth = np.convolve(np.pad(v, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
            d = np.gradient(smooth, t / 1000.0)
        return self._like(lambda ms: np.interp(ms, t, d), {"slope": self.about})

    def edges(self, jump: float = EDGE_JUMP, within_ms: float = EDGE_MS) -> List[Dict[str, float]]:
        """The sharp steps: where it changes by at least jump within within_ms (by EDGE_ON_OFF when it goes
        into or out of silence, across GATE). [{"at_ms", "from", "to", "rise"}], rise True going up (an
        entrance: an attack or an onset there), False going down (a cut), at_ms where the step is steepest."""
        t, v = self._grid()
        w = max(1, int(round(float(within_ms) / SHAPE_STEP_MS)))
        if len(t) <= w:
            return []
        change = v[w:] - v[:-w]                    # change[i]: from t[i] to t[i + w]
        q = max(1, min(w, int(round(EDGE_ON_OFF_MS / SHAPE_STEP_MS))))
        quick = np.zeros_like(change)              # into or out of silence: the change within EDGE_ON_OFF_MS
        cross = ((v[:-q] < GATE) != (v[q:] < GATE))
        quick[:len(change)] = np.where(cross, v[q:] - v[:-q], 0.0)[:len(change)]
        out: List[Dict[str, float]] = []
        for sign in (1.0, -1.0):
            hot = (change * sign >= float(jump)) | (quick * sign >= EDGE_ON_OFF)
            i = 0
            while i < len(hot):
                if not hot[i]:
                    i += 1
                    continue
                j = i
                while j + 1 < len(hot) and hot[j + 1]:
                    j += 1
                lo, hi = i, min(j + w, len(v) - 1)
                steps = np.diff(v[lo:hi + 1]) * sign
                at = lo + int(np.argmax(steps)) + 1 if len(steps) else lo
                out.append({"at_ms": round(float(t[at]), 1), "from": round(float(v[lo]), 3),
                            "to": round(float(v[hi]), 3), "rise": sign > 0})
                i = j + 1
        return sorted(out, key=lambda e: e["at_ms"])

    def plateaus(self, min_ms: float = HOLD_MS) -> List[List[float]]:
        """The held stretches: [[start_ms, end_ms, level], ...], the shape's holds and silences of min_ms or
        more (level 0 where it is out)."""
        t, v = self._grid()
        out: List[List[float]] = []
        for q in self.shape():
            if q["kind"] in ("hold", "out") and q["to_ms"] - q["from_ms"] >= float(min_ms):
                inside = (t >= q["from_ms"]) & (t <= q["to_ms"])
                level = 0.0 if q["kind"] == "out" else float(np.mean(v[inside])) if inside.any() else q["from"]
                out.append([q["from_ms"], q["to_ms"], round(level, 3)])
        return out

    def active(self, threshold: float = GATE) -> List[List[float]]:
        """Where it is present: [[start_ms, end_ms], ...] where it is at or above threshold."""
        t, v = self._grid()
        on = v >= float(threshold)
        out: List[List[float]] = []
        for k in range(len(t)):
            if on[k] and (k == 0 or not on[k - 1]):
                out.append([round(float(t[k]), 1), round(float(t[k]), 1)])
            if on[k]:
                out[-1][1] = round(float(t[k]), 1)
        return out

    def shape(self, threshold: float = GATE) -> List[Dict[str, Any]]:
        """The drawing as parts, in time order: {"from_ms", "to_ms", "kind", "from", "to"}, kind "out" (under
        threshold), "hold" (held), "rise" / "fall" (a gradient: grows / thins out), "enter" / "cut" (a
        sharp step: an instant, from_ms = to_ms). What a description shows, what a recipe can compose by."""
        t, v = self._grid()
        if not len(t):
            return []
        d = self.slope().at(t)
        kind = np.where(v < float(threshold), "out",
                        np.where(d > RISE_PER_S, "rise", np.where(d < -RISE_PER_S, "fall", "hold"))).astype(object)
        steps = self.edges()
        for e in steps:   # the step itself is an instant, not a gradient
            kind[np.abs(t - e["at_ms"]) <= EDGE_MS / 2] = "edge"
        runs: List[List[Any]] = []          # [kind, first index, last index]
        for k in range(len(t)):
            if runs and runs[-1][0] == kind[k]:
                runs[-1][2] = k
            else:
                runs.append([kind[k], k, k])
        merged: List[List[Any]] = []        # a part shorter than SHAPE_MIN_MS joins the one before
        for r in runs:
            short = r[0] != "edge" and t[r[2]] - t[r[1]] < SHAPE_MIN_MS
            if merged and merged[-1][0] != "edge" and (short or merged[-1][0] == r[0]):
                merged[-1][2] = r[2]
            elif merged and r[0] != "edge" and merged[-1][0] == "edge" and short and len(merged) > 1 \
                    and merged[-2][0] == r[0]:
                merged[-1][2] = r[2]
            else:
                merged.append(list(r))
        out: List[Dict[str, Any]] = []
        edge_at = iter(steps)
        for n, (kd, i, j) in enumerate(merged):
            if kd == "edge":
                e = next(edge_at, None)
                if e is None:
                    continue
                out.append({"from_ms": e["at_ms"], "to_ms": e["at_ms"], "kind": "enter" if e["rise"] else "cut",
                            "from": e["from"], "to": e["to"]})
                continue
            start = out[-1]["to_ms"] if out and out[-1]["kind"] in ("enter", "cut") else float(t[i])
            end = float(t[j])
            if n + 1 < len(merged) and merged[n + 1][0] == "edge":
                end = float(next((e["at_ms"] for e in steps if e["at_ms"] >= t[j]), t[j]))
            out.append({"from_ms": round(start, 1), "to_ms": round(end, 1), "kind": kd,
                        "from": round(float(v[i]), 3), "to": round(float(v[j]), 3)})
        return out

    def invert(self) -> "Lane":
        grid = self.at(np.linspace(0.0, self.span_ms, 512))
        top, bottom = float(grid.max()), float(grid.min())
        return self._like(lambda ms: top + bottom - self._at_fn(ms), {"invert": self.about})

    def _with(self, other, op, name: str):
        if isinstance(other, Lane):
            return self._like(lambda ms: op(self._at_fn(ms), other._at_fn(ms)), {name: [self.about, other.about]})
        if isinstance(other, (int, float, np.integer, np.floating)) and not isinstance(other, bool):
            o = float(other)
            return self._like(lambda ms: op(self._at_fn(ms), o), {name: [self.about, o]})
        return super()._with(other, op, name)   # with another curve: a plain curve

    def outline(self, n: int = OUTLINE) -> List[List[float]]:
        """n points along it, [[ms, value], ...]: what a description shows."""
        t = np.linspace(0.0, self.span_ms, max(2, int(n)))
        return [[round(float(a), 1), round(float(b), 3)] for a, b in zip(t, self.at(t))]

    def describe(self) -> str:
        v = self.at(np.linspace(0.0, self.span_ms, 512))
        return (f"{self.head()}\n  values {float(v.min()):.4g} .. {float(v.max()):.4g}; outline [ms, value]: "
                f"{self.outline()}\n  shape: {shape_words(self.shape())}")

    def __repr__(self) -> str:
        return f"Lane({self.name!r}, {_ms(self.span_ms)})"


def shape_words(parts: Sequence[Dict[str, Any]]) -> str:
    """A shape() as the model reads it: "out 0-5 s; enter at 5 s (0 -> 0.7); hold 5-10 s at 0.7; ..."."""
    out = []
    for q in parts:
        a, b = (_ms(round(q[k] / 100.0) * 100.0) for k in ("from_ms", "to_ms"))   # to 0.1 s: read, not measured
        if q["kind"] in ("enter", "cut"):
            out.append(f"{q['kind']} at {a} ({q['from']:g} -> {q['to']:g})")
        elif q["kind"] == "out":
            out.append(f"out {a} - {b}")
        elif q["kind"] == "hold":
            out.append(f"hold {a} - {b} at {q['from']:g}")
        else:
            out.append(f"{q['kind']} {a} - {b} ({q['from']:g} -> {q['to']:g})")
    return "; ".join(out)


def _read_at(c: ac.Curve, ms: np.ndarray) -> np.ndarray:
    """A plain curve read at these times: timed ones in ms from 0, the others over the mask's times."""
    if getattr(c, "absolute", False):
        return c.at(ms)
    top = float(np.max(ms)) if ms.size else 0.0
    m = int(np.ceil(top)) + 2
    grid = c.values(m, 1000.0)
    return np.interp(ms, np.arange(m), grid)


class Field(Mask):
    """A value over time and one more axis: how much of it at each pitch, azimuth, frequency.
    at(ms, y), column(ms), draw(times), peak(), mean(), amount(), lane(y)."""
    kind = "field"

    def __init__(self, d: Dict[str, Any], name: str) -> None:
        where = f"mask {name}"
        axis = d.get("axis")
        if not isinstance(axis, dict):
            raise MaskError(f"{where}: a field needs axis {{name, unit, low, high}}")
        self.axis_name = str(axis.get("name") or "axis")
        self.unit = str(axis.get("unit") or "")
        if self.unit not in UNITS:
            raise MaskError(f"{where} axis unit: {self.unit!r}, one of {_UNITS_SAID}")
        self.low = _num(axis.get("low"), f"{where} axis low")
        self.high = _num(axis.get("high"), f"{where} axis high")
        if self.high == self.low:
            raise MaskError(f"{where} axis: low and high must differ")
        self.axis_log = bool(axis.get("log", False))
        if self.axis_log and (self.low <= 0 or self.high <= 0):
            raise MaskError(f"{where} axis: log needs low and high above 0")
        step = _num(d.get("step_ms"), f"{where} step_ms") if "step_ms" in d else 0.0
        if step <= 0:
            raise MaskError(f"{where}: a field needs step_ms above 0 (one column every step_ms from 0)")
        try:
            g = np.asarray(d.get("values"), dtype=np.float64)
        except (TypeError, ValueError):
            raise MaskError(f"{where}: values are rows of numbers, one row per axis step") from None
        if g.ndim != 2 or g.shape[0] < 1 or g.shape[1] < 1:
            raise MaskError(f"{where}: values are rows of numbers of one length (rows: the axis, low first; "
                            f"columns: time)")
        if g.size > MAX_CELLS:
            raise MaskError(f"{where}: {g.shape[0]} x {g.shape[1]} values, at most {MAX_CELLS}")
        if not np.all(np.isfinite(g)):
            raise MaskError(f"{where}: values must be finite numbers")
        self.turn = _Turn(d, where)
        self.grid = np.clip(self.turn(g), 0.0, None)        # amounts: never below 0
        self.step_ms = step
        span = d.get("span_ms")
        super().__init__(d, name, float(span) if span is not None else step * (g.shape[1] - 1))
        self.times = np.arange(g.shape[1]) * step
        self.axis = self._axis_values(np.arange(g.shape[0]) / max(g.shape[0] - 1, 1))

    def _axis_values(self, u: np.ndarray) -> np.ndarray:
        if self.axis_log:
            return self.low * (self.high / self.low) ** u
        return self.low + (self.high - self.low) * u

    def _row_of(self, y: np.ndarray) -> np.ndarray:
        """Axis values as fractional row numbers."""
        y = np.asarray(y, dtype=np.float64)
        if self.axis_log:
            u = np.log(np.maximum(y, 1e-12) / self.low) / np.log(self.high / self.low)
        else:
            u = (y - self.low) / (self.high - self.low)
        return np.clip(u, 0.0, 1.0) * (self.grid.shape[0] - 1)

    def _columns(self, ms) -> np.ndarray:
        """The field's columns at these times, (rows, len(ms)): straight lines between columns."""
        ms = np.atleast_1d(np.asarray(ms, dtype=np.float64))
        c = np.clip(ms / self.step_ms, 0.0, self.grid.shape[1] - 1)
        i = np.floor(c).astype(np.int64)
        j = np.minimum(i + 1, self.grid.shape[1] - 1)
        f = c - i
        return self.grid[:, i] * (1.0 - f) + self.grid[:, j] * f

    def at(self, ms, y) -> np.ndarray:
        """The amount at these times and axis values (each pair)."""
        ms, y = np.broadcast_arrays(np.asarray(ms, dtype=np.float64), np.asarray(y, dtype=np.float64))
        cols = self._columns(ms.reshape(-1))
        r = self._row_of(y.reshape(-1))
        lo = np.floor(r).astype(np.int64)
        hi = np.minimum(lo + 1, self.grid.shape[0] - 1)
        k = np.arange(cols.shape[1])
        out = cols[lo, k] * (1.0 - (r - lo)) + cols[hi, k] * (r - lo)
        return out.reshape(ms.shape)

    def column(self, ms: float) -> Tuple[np.ndarray, np.ndarray]:
        """(axis values, amounts) at one time: the field's profile there."""
        return self.axis.copy(), self._columns([ms])[:, 0]

    def draw(self, times, rng=None) -> List[Optional[float]]:
        """One axis value per time, drawn where the field is strong at that time (the amounts as
        chances), anywhere within the drawn row's step; None where the column is empty. times: ms,
        or an Events list (its times)."""
        rng = ac.chances(rng)
        ms = np.asarray(getattr(times, "times", times), dtype=np.float64).reshape(-1)
        if ms.size == 0:
            return []
        cols = self._columns(ms)
        rows = self.grid.shape[0]
        out: List[Optional[float]] = []
        for k in range(ms.size):
            w = cols[:, k]
            total = float(w.sum())
            if total <= 0:
                out.append(None)
                continue
            else:
                row = int(np.searchsorted(np.cumsum(w) / total, rng.uniform(), side="right").clip(0, rows - 1))
                u = float(np.clip((row + rng.uniform(-0.5, 0.5)) / max(rows - 1, 1), 0.0, 1.0)) if rows > 1 else 0.5
            out.append(float(self._axis_values(np.array([u]))[0]))
        return out

    def _lane(self, values: np.ndarray, about: Dict[str, Any]) -> Lane:
        t, v = self.times, values

        def at(ms):
            ms = np.asarray(ms, dtype=np.float64)
            return v[0] + 0 * ms if len(t) == 1 else np.interp(ms, t, v)
        return Lane(at, self.span_ms, {"mask": self.name, **about}, self.name, self.about_text)

    def peak(self) -> Lane:
        """The axis value where the field is strongest, over time (a painted stroke: its path). Where a
        column is empty, the last one that was not."""
        best = self.axis[np.argmax(self.grid, axis=0)]
        empty = self.grid.max(axis=0) <= 0
        return self._lane(_hold(best, empty), {"peak": self.axis_name})

    def mean(self) -> Lane:
        """The axis value at the field's centre of weight, over time (its centroid)."""
        w = self.grid.sum(axis=0)
        m = np.divide((self.grid * self.axis[:, None]).sum(axis=0), w, out=np.zeros_like(w), where=w > 0)
        return self._lane(_hold(m, w <= 0), {"mean": self.axis_name})

    def amount(self) -> Lane:
        """How much there is at each time (each column's sum, the fullest column 1)."""
        w = self.grid.sum(axis=0)
        top = float(w.max())
        return self._lane(w / top if top > 0 else w, {"amount": True})

    def lane(self, y: float) -> Lane:
        """The amount at one axis value, over time (a row of the field)."""
        r = float(self._row_of(np.array([y]))[0])
        lo = int(np.floor(r))
        hi = min(lo + 1, self.grid.shape[0] - 1)
        return self._lane(self.grid[lo] * (1.0 - (r - lo)) + self.grid[hi] * (r - lo), {"at": float(y)})

    def describe(self) -> str:
        n = min(OUTLINE, self.grid.shape[1])
        t = np.linspace(0.0, self.span_ms, max(2, n))
        peak, mean, amount = self.peak().at(t), self.mean().at(t), self.amount().at(t)
        rows = [[round(float(a), 1), round(float(p), 1), round(float(m), 1), round(float(q), 2)]
                for a, p, m, q in zip(t, peak, mean, amount)]
        unit = f" {self.unit}" if self.unit else ""
        return (f"{self.head()}\n  axis {self.axis_name} {self.low:g}..{self.high:g}{unit}"
                f"{' (log)' if self.axis_log else ''}, {self.grid.shape[0]} rows x {self.grid.shape[1]} columns "
                f"every {self.step_ms:g} ms\n  outline [ms, peak, mean, amount 0..1]: {rows}")


def _hold(v: np.ndarray, empty: np.ndarray) -> np.ndarray:
    """Where empty, the last value that was not (before the first: the first that is)."""
    v = v.astype(np.float64).copy()
    if empty.all():
        return v
    full = np.flatnonzero(~empty)
    idx = np.maximum.accumulate(np.where(~empty, np.arange(len(v)), -1))
    idx[idx < 0] = full[0]
    return v[idx]


class Choice(Mask):
    """Which of several things over time: weights per name (each a Lane). weights goes straight to
    events.share; at(ms) the strongest name at each time; segments() where it changes."""
    kind = "choice"

    def __init__(self, d: Dict[str, Any], name: str) -> None:
        where = f"mask {name}"
        lanes = d.get("lanes")
        if not isinstance(lanes, dict) or not lanes:
            raise MaskError(f"{where}: a choice needs lanes {{name: [[ms, weight], ...], ...}}")
        turn = {k: d.get(k) for k in ("ramp", "range", "log") if k in d}
        self.weights: Dict[str, Lane] = {}
        ends = []
        for key, lane in lanes.items():
            spec = {"points": lane} if isinstance(lane, (list, tuple)) else dict(lane or {})
            spec.update(turn)
            if not isinstance(spec, dict) or ("points" not in spec and "values" not in spec):
                raise MaskError(f"{where} lane {key}: breakpoints [[ms, weight], ...] or {{values, step_ms}}")
            t, _ = _sampled(spec, f"{where} lane {key}")
            ends.append(float(t[-1]))
            self.weights[str(key)] = Lane.from_dict({**spec, "span_ms": d.get("span_ms")}, name, f"{where} lane {key}")
        span = d.get("span_ms")
        super().__init__(d, name, float(span) if span is not None else max(ends))
        for lane in self.weights.values():
            lane.span_ms, lane.about_text = self.span_ms, self.about_text

    @property
    def names(self) -> List[str]:
        return list(self.weights)

    def at(self, ms) -> List[Optional[str]]:
        """The strongest name at each time (None where none weighs)."""
        ms = np.atleast_1d(np.asarray(ms, dtype=np.float64))
        w = np.stack([lane.at(ms) for lane in self.weights.values()])
        names = self.names
        return [names[int(i)] if w[int(i), k] > 0 else None for k, i in enumerate(np.argmax(w, axis=0))]

    def segments(self, step_ms: float = 10.0) -> List[List[Any]]:
        """[[start_ms, end_ms, name], ...]: where the strongest name changes (to step_ms)."""
        t = np.arange(0.0, self.span_ms + step_ms, step_ms)
        names = self.at(t)
        out: List[List[Any]] = []
        for a, n in zip(t, names):
            if out and out[-1][2] == n:
                out[-1][1] = float(min(a + step_ms, self.span_ms))
            else:
                out.append([float(a), float(min(a + step_ms, self.span_ms)), n])
        return out

    def describe(self) -> str:
        segs = [[round(a, 1), round(b, 1), n] for a, b, n in self.segments(max(10.0, self.span_ms / 200))]
        return f"{self.head()}\n  names {', '.join(self.names)}; strongest [from ms, to ms, name]: {segs}"


class Score(Mask):
    """Notes to follow (a bach score, voices > chords > notes): notes(), onsets(), sounding(ms)."""
    kind = "score"

    def __init__(self, d: Dict[str, Any], name: str) -> None:
        where = f"mask {name}"
        score = d.get("score")
        if not isinstance(score, dict) or not isinstance(score.get("voices"), list):
            raise MaskError(f"{where}: a score needs {{voices: [{{chords: [{{onset, notes: [{{pitch, dur}}]}}]}}]}}")
        self._notes: List[Dict[str, Any]] = []
        for v, voice in enumerate(score["voices"]):
            for c, chord in enumerate((voice or {}).get("chords") or []):
                onset = _num(chord.get("onset"), f"{where} voice {v + 1} chord {c + 1} onset")
                for n, note in enumerate(chord.get("notes") or []):
                    at = f"{where} voice {v + 1} chord {c + 1} note {n + 1}"
                    self._notes.append({"onset": onset, "dur": _num(note.get("dur"), f"{at} dur"),
                                        "pitch": _num(note.get("pitch"), f"{at} pitch"),
                                        "vel": _num(note.get("vel", 100), f"{at} vel"), "voice": v + 1})
        self._notes.sort(key=lambda n: (n["onset"], n["pitch"]))
        end = max((n["onset"] + n["dur"] for n in self._notes), default=0.0)
        span = d.get("span_ms")
        super().__init__(d, name, float(span) if span is not None else end)

    def notes(self) -> List[Dict[str, Any]]:
        """Every note, [{onset, dur, pitch, vel, voice}], by onset then pitch (ms, midicents)."""
        return [dict(n) for n in self._notes]

    def onsets(self) -> List[float]:
        """The times notes start (ms), each once."""
        return sorted({n["onset"] for n in self._notes})

    def sounding(self, ms: float) -> List[float]:
        """The pitches sounding at a time (midicents), low to high."""
        t = float(ms)
        return sorted(n["pitch"] for n in self._notes if n["onset"] <= t < n["onset"] + n["dur"])

    def describe(self) -> str:
        if not self._notes:
            return f"{self.head()}\n  no notes"
        p = [n["pitch"] for n in self._notes]
        voices = len({n["voice"] for n in self._notes})
        return (f"{self.head()}\n  {len(self._notes)} notes in {voices} voice{'s' if voices > 1 else ''}, "
                f"pitch {min(p):g}..{max(p):g} mc, {len(self.onsets())} onsets")


# ── Reading the format ─────────────────────────────────────────────────── #

AnyMask = Union[Lane, Field, Choice, Score]


def kind_of(d: Dict[str, Any]) -> str:
    """The kind the keys say (or "kind", checked against them)."""
    said = d.get("kind")
    if "score" in d:
        found = "score"
    elif "lanes" in d:
        found = "choice"
    elif "axis" in d:
        found = "field"
    elif "points" in d or "values" in d:
        found = "lane"
    else:
        raise MaskError("a mask needs its data: points or values (a lane), axis and values (a field), "
                        "lanes (a choice) or score")
    if said is not None and said != found:
        raise MaskError(f"kind {said!r}, but its keys make it a {found}")
    return found


def parse(d: Dict[str, Any], name: Optional[str] = None) -> AnyMask:
    """One mask from its JSON (a dict). name: when the dict has none. MaskError says what is wrong."""
    if isinstance(d, AnyMask.__args__):
        return d
    if not isinstance(d, dict):
        raise MaskError(f"a mask is a dictionary, not {type(d).__name__}")
    name = str(d.get("name") or name or "")
    if not name:
        raise MaskError("a mask needs a name")
    if d.get("span_ms") is not None and _num(d["span_ms"], f"mask {name} span_ms") <= 0:
        raise MaskError(f"mask {name} span_ms: above 0")
    try:
        kind = kind_of(d)
    except MaskError as e:
        raise MaskError(f"mask {name}: {e}") from None
    if kind == "lane":
        return Lane.from_dict(d, name)
    if kind == "field":
        return Field(d, name)
    if kind == "choice":
        return Choice(d, name)
    return Score(d, name)


def check(d: Any, name: Optional[str] = None) -> Optional[str]:
    """None when it is a mask, else what is wrong."""
    try:
        parse(d, name)
    except MaskError as e:
        return str(e)
    return None


# ── The run's masks ────────────────────────────────────────────────────── #

_masks: Dict[str, AnyMask] = {}


def set_masks(masks: Optional[Union[Dict[str, Any], Sequence[Dict[str, Any]]]]) -> None:
    """The masks of the run (the worker sets them before each one): {name: mask}, or a list of masks
    with their names; None or empty, none."""
    _masks.clear()
    if not masks:
        return
    items = masks.items() if isinstance(masks, dict) else ((m.get("name") if isinstance(m, dict) else None, m)
                                                           for m in masks)
    for name, d in items:
        m = parse(d, name)
        _masks[m.name] = m


def names() -> List[str]:
    return list(_masks)


def length_ms() -> Optional[float]:
    """The run's length when its masks give it: the longest span among them; None with no masks."""
    return max((m.span_ms for m in _masks.values()), default=None)


def mask(name: str) -> AnyMask:
    """The run's mask of that name (a Lane, Field, Choice or Score)."""
    found = _masks.get(str(name))
    if found is None:
        there = ", ".join(_masks) if _masks else "none (the user drew no masks for this instance)"
        raise MaskError(f"mask {name!r}: no such mask. The masks are: {there}")
    return found


def describe(masks: Optional[Union[Dict[str, Any], Sequence[Any]]] = None) -> str:
    """The masks as the model reads them: one block each (kind, span, what it drives, the user's
    words, an outline), not the values. None: the run's."""
    if masks is None:
        found = list(_masks.values())
    else:
        items = masks.items() if isinstance(masks, dict) else ((None, m) for m in masks)
        found = [parse(d, n) for n, d in items]
    return "\n".join(m.describe() for m in found)


__all__ = ["mask", "names", "length_ms", "parse", "check", "describe", "set_masks", "Lane", "Field", "Choice", "Score",
           "MaskError", "KINDS"]
