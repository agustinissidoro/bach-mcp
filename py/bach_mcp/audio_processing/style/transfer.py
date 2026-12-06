"""The cheap method: a target profile in the middle, for both tasks.

  references -> the chain that turns each reference's plain neighbours into the reference (a style is a
                processing, not a value: the same chain gives a kick and a click different spectra)
             -> each target's goal = what that chain does to it (+ what the chain does not explain)
  a written profile (the words of a prompt, as a model would write them) -> goals per target
  goals -> plan a chain from the atlas (predicted, nothing rendered) -> fit each sound on its measured profile

Listening is spent sparingly: CLAP once per reference (to find its plain neighbours among the database
sounds measured in advance, atlas.index), the profile (numpy, ~15 ms) for every render, at most ~13
renders per target. No database analysis, no Fx model, no CLAP inside the loop.

    m = Method(corpus=..., exclude=file_ids)
    out = m.transfer(refs, targets)          # {"outputs": {"plan": [...], "fitted": [...]}, "info": {...}}
    out = m.follow(spec, targets)            # the same from a written profile (see SPEC below)

SPEC (a written profile; units as a sound designer says them):
    {"dims": {"high_edge": {"to": 3400}, "low_edge": {"min": 300}, "decay": {"times": 2.5}, "crest": {"by": -5},
              "early": {"max": 0.2, "weight": 0.5}},
     "colour": {"tilt_by": -2.0, "bands": {"200": 3, "5000": -6}}}
  to / min / max: in Hz for centroid, high_edge, low_edge, top, bottom; in ms for attack, decay; the dimension's own unit else.
  by: in the dimension's own unit; times: a ratio, for the Hz and ms dimensions. weight: 0..1 (1).
  Dimensions not named are kept as the target has them (a small weight: the sound stays itself)."""
from __future__ import annotations

import math
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from . import atlas as A
from . import effects as E
from . import profile as P

SR = A.SR
ND, NC = len(P.NAMES), P.COLOUR_N
NV = ND + NC
IDX = {n: i for i, n in enumerate(A.FULL)}
COLOURISH = np.array([n in ("centroid", "tilt", "lows", "highs") for n in P.NAMES] + [True] * NC)
OCTAVE_DIMS = {"centroid", "high_edge", "low_edge", "top", "bottom"}       # stored as log2 Hz
MS_DIMS = {"attack", "decay"}                     # stored as log2 ms
KEEP_W = 0.15                                     # a dimension with no style on it: stay as you were
PLAN_STRENGTHS = (0.25, 0.5, 0.75, 1.0)
MAX_TOOLS = 5
OCCAM = 0.04                                      # a tool at full strength must gain this much (written profiles)
OCCAM_STYLE = 0.04                                # ... the same to explain references
PROCESS_W = 0.5                                   # a written process's own predicted effect weighs at most this
LEASH = 0.25                                      # ... and each amount stays this close to the written one
CANDIDATES = 20                                   # plain CLAP neighbours each reference's 'before' is chosen among
SOFT = 3                                          # ... a soft choice: the mean of the best SOFT
WORKERS = 6
LIMITS = {"early": (0.0, 1.0), "clip": (-6.0, 0.0), "bits": (1.0, 16.0), "side": (-40.0, 6.0), "wobble": (0.0, 30.0)}


def _vec(p: Optional[P.Profile]) -> np.ndarray:
    return np.full(NV, np.nan) if p is None else p.vector()


def _clip_goals(g: np.ndarray) -> np.ndarray:
    for name, (lo, hi) in LIMITS.items():
        g[..., IDX[name]] = np.clip(g[..., IDX[name]], lo, hi)
    return g


def process_of(spec: Dict[str, Any]) -> Dict[str, float]:
    """The tools a spec names, {tool: amount 0..1}, from {"process": {tool: amount}} or
    {"process": [{"tool": t, "amount": a}, ...]}; names not among the tools are left out."""
    raw = spec.get("process") or {}
    if isinstance(raw, list):
        raw = {str(r.get("tool")): r.get("amount", 0.5) for r in raw if isinstance(r, dict)}
    out = {}
    for t, a in raw.items():
        try:
            a = float(a)
        except (TypeError, ValueError):
            continue
        if t in E.TOOLS and a > 0:
            out[t] = min(max(a, 0.0), 1.0)
    return out


class Goals:
    """Per target: the goal vector, the weights (shared), and readable notes of what is asked."""

    def __init__(self, g: np.ndarray, w: np.ndarray, notes: List[str]) -> None:
        self.g, self.w, self.notes = _clip_goals(g), w, notes


class Method:
    def __init__(self, corpus=None, exclude: Sequence[int] = (), sr: float = SR, kind: int = CANDIDATES,
                 workers: int = WORKERS, verify: bool = True, residual: bool = False) -> None:
        self.corpus, self.exclude, self.sr, self.kind = corpus, set(int(i) for i in exclude), sr, kind
        self.verify, self.residual = verify, residual
        self.norms = A.norms()
        self.scale = self.norms["scale"]
        self.atlas = A.Atlas()
        self.pool = ThreadPoolExecutor(workers)
        self.counts = {"renders": 0, "measures": 0, "clap": 0, "loads": 0}
        self._index = None
        self._neighbours: List[List[int]] = []

    # ── measuring ── #

    def measure(self, sounds: Sequence[np.ndarray]) -> np.ndarray:
        self.counts["measures"] += len(sounds)
        return np.array(list(self.pool.map(lambda s: _vec(P.profile(s, self.sr)), sounds)))

    def loss(self, v: np.ndarray, g: np.ndarray, w: np.ndarray) -> np.ndarray:
        d = np.nan_to_num((v - g) / self.scale)
        return (w * d ** 2).sum(-1) / max(float(w.sum()), 1e-9)

    # ── style from references ── #

    def _kind_of(self, refs: Sequence[np.ndarray]) -> List[np.ndarray]:
        """Each reference's plain neighbours: the CLAP-nearest database sounds that look unprocessed,
        from the index measured in advance (nothing loaded), the excluded files left out."""
        c = self.corpus
        if self._index is None:
            ix = A.index()
            ids, matrix, _ = c._space(c._embedding_size())
            row = {int(f): k for k, f in enumerate(ids)}
            use = [k for k, f in enumerate(ix["ids"]) if ix["plain"][k] and int(f) in row and int(f) not in self.exclude]
            self._index = (matrix[[row[int(ix["ids"][k])] for k in use]], ix["vectors"][use].astype(float),
                           ix["ids"][use])
        M, V, F = self._index
        out = []
        self._neighbours = []
        for x in refs:
            self.counts["clap"] += 1
            e = c.centred(c.sound_embedding(x, self.sr))
            order = np.argsort(-(M @ e))[: self.kind]
            out.append(V[order])
            self._neighbours.append([int(F[k]) for k in order])
        return out

    def style(self, refs: Sequence[np.ndarray], baseline: str = "kind",
              tools: Optional[Sequence[str]] = None) -> Dict[str, Any]:
        """The chain that best turns plain sounds like the references into the references, on the atlas's
        predictions; what it leaves unexplained (the residual).
        baseline "kind": each reference is some plain sound + the chain, the 'before' chosen among its
        CLAP-nearest plain sounds as the ones the chain explains best (a soft minimum over SOFT), so what
        the sounds are is absorbed by the choice of before, and only what no plain sound like them has must
        be the chain; "norm": the database's median sound is every reference's before.
        The weights come later, per target, from what the chain moves (goals_from_style)."""
        R = self.measure(refs)
        n = len(R)
        w_plan = np.where(COLOURISH, 0.3, 1.0)
        if baseline == "kind" and self.corpus is not None:
            C = np.stack(self._kind_of(refs))                         # refs x candidates x dims
            flat, owner = C.reshape(-1, NV), np.repeat(np.arange(n), C.shape[1])

            def per_ref(ch):
                return self.loss(self.atlas.predict(flat, ch), R[owner], w_plan).reshape(n, -1)

            chain = self._search(lambda ch: float(np.sort(per_ref(ch), axis=1)[:, :SOFT].mean()), tools,
                                 occam=OCCAM_STYLE)
        else:
            C = np.repeat(self.norms["p50"][None, None], n, axis=0)
            chain = self._search(lambda ch: float(self.loss(self.atlas.predict(C[:, 0], ch), R, w_plan).mean()),
                                 tools, occam=OCCAM_STYLE)
        tried = {}
        if self.verify and baseline == "kind" and self.corpus is not None and chain:
            chain, tried = self._verify(chain, R, w_plan)
        if C.shape[1] > 1:                                              # the befores this chain chose
            L = self.loss(self.atlas.predict(C.reshape(-1, NV), chain), np.repeat(R, C.shape[1], axis=0), w_plan).reshape(n, -1)
            best = np.argsort(L, axis=1)[:, :SOFT]
            K = np.array([np.nanmean(C[i, best[i]], axis=0) for i in range(n)])
        else:
            K = C[:, 0]
        rest = R - self.atlas.predict(K, chain)
        t2 = np.nanmean(rest, axis=0) / (np.nanstd(rest, axis=0, ddof=1) / math.sqrt(n) + 0.25 * self.scale) if n > 1 else np.zeros(NV)
        residual = np.where((np.abs(t2) > 2.0) & (np.abs(np.nanmean(rest, axis=0)) > self.scale), np.nanmean(rest, axis=0), 0.0)
        if not self.residual:
            residual = np.zeros(NV)
        return {"chain": chain, "residual": np.nan_to_num(residual), "refs": R, "kind": K, "baseline": baseline,
                "verified": tried}

    def _verify(self, chain: Dict[str, float], R: np.ndarray, w: np.ndarray, per_ref: int = 2) -> Tuple[Dict[str, float], Dict[str, float]]:
        """The inferred chain tried for real on each reference's nearest plain neighbours, against the
        same chain without each tool, at half strength, and nothing at all: the one whose renders come
        closest to the references is kept (a sound designer's A/B on similar material)."""
        where = {int(r[0]): (r[1], float(r[2] or 0)) for r in self.corpus.db.execute("SELECT id, path, duration_ms FROM files")}
        pairs = [(i, f) for i, ns in enumerate(self._neighbours) for f in ns[:per_ref] if f in where]
        clips = list(self.pool.map(lambda p: A.load_clip(*where[p[1]]), pairs))
        self.counts["loads"] += len(clips)
        options = {"chain": dict(chain), "half": {t: s * 0.5 for t, s in chain.items()}, "none": {}}
        if len(chain) > 1:
            for t in chain:
                options[f"without {t}"] = {k: v for k, v in chain.items() if k != t}
        scores = {}
        for label, ch in options.items():
            ys = list(self.pool.map(lambda c: self.render(c, ch, None), clips)) if ch else clips
            V = self.measure(ys)
            scores[label] = float(np.mean([self.loss(V[k], R[i], w) for k, (i, _) in enumerate(pairs)]))
        best = min(scores, key=lambda k: (scores[k], k != "chain"))
        return options[best], {k: round(v, 3) for k, v in scores.items()}

    def goals_from_style(self, st: Dict[str, Any], V0: np.ndarray) -> Goals:
        """Each target's goal: what the chain does to it, plus the residual. A dimension weighs as much as
        the style moves it (in the database's spread, up to 1); one it leaves alone keeps KEEP_W: stay."""
        g = self.atlas.predict(V0, st["chain"]) + st["residual"]
        moved = np.nanmean(np.abs(g - V0), axis=0) / self.scale
        w = np.clip(np.nan_to_num(moved), KEEP_W, 1.0)
        order = np.argsort(-w)
        notes = [f"chain {st['chain']}", f"verified {st.get('verified')}"] + [f"{A.FULL[d]} weight {w[d]:.2f}, unexplained {st['residual'][d]:+.2f}"
                                            for d in order[:8] if w[d] > KEEP_W]
        return Goals(g, w, notes)

    # ── goals from a written profile ── #

    def goals_from_spec(self, spec: Dict[str, Any], V0: np.ndarray) -> Goals:
        g, w = V0.copy(), np.full(NV, KEEP_W)
        notes = []
        conv = (lambda v: math.log2(max(float(v), 1e-3)))
        dims = dict(spec.get("dims") or {})
        dims.update({k: v for k, v in spec.items() if k in IDX and isinstance(v, dict)})    # written without "dims"
        for name, ask in dims.items():
            if name not in IDX or not isinstance(ask, dict):
                notes.append(f"{name}: unknown dimension, ignored")
                continue
            d = IDX[name]
            to_native = conv if name in OCTAVE_DIMS | MS_DIMS else float
            weight = float(ask.get("weight", 1.0))
            if "to" in ask:
                g[:, d] = to_native(ask["to"])
            elif "by" in ask and name in OCTAVE_DIMS | MS_DIMS:        # by so many Hz or ms
                g[:, d] = np.log2(np.maximum(2.0 ** V0[:, d] + float(ask["by"]), 1.0))
            elif "by" in ask:
                g[:, d] = V0[:, d] + float(ask["by"])
            elif "times" in ask and name in OCTAVE_DIMS | MS_DIMS:
                g[:, d] = V0[:, d] + math.log2(max(float(ask["times"]), 1e-3))
            if "min" in ask:
                g[:, d] = np.maximum(g[:, d], to_native(ask["min"]))
            if "max" in ask:
                g[:, d] = np.minimum(g[:, d], to_native(ask["max"]))
            w[d] = weight
            notes.append(f"{name} {ask}")
        colour = spec.get("colour") or {}
        if colour:
            octs = np.log2(P.COLOUR_CENTRES / 1000.0)
            delta = np.zeros(NC)
            if "tilt_by" in colour:
                delta += float(colour["tilt_by"]) * octs
            for hz, db in (colour.get("bands") or {}).items():
                delta += float(db) * np.exp(-0.5 * ((octs - math.log2(float(hz) / 1000.0)) / 0.6) ** 2)
            g[:, ND:] = V0[:, ND:] + delta
            w[ND:] = np.where(np.abs(delta) > 1.0, float(colour.get("weight", 0.7)), KEEP_W)
            notes.append(f"colour {colour}")
        return Goals(g, w, notes)

    def goals_from_specs(self, specs: Sequence[Dict[str, Any]], V0: np.ndarray, agree: float = 0.5) -> Goals:
        """Several profiles written for the same words (by several writers, or one writer asked several
        times), kept where they agree: a dimension counts when at least `agree` of them name it, at the
        median of their goals and weights; what only one names stays as each sound has it."""
        if len(specs) == 1:
            return self.goals_from_spec(specs[0], V0)
        each = [self.goals_from_spec(s, V0) for s in specs]
        G, W = np.stack([e.g for e in each]), np.stack([e.w for e in each])        # specs x targets x dims, specs x dims
        named = W > KEEP_W
        g, w = V0.copy(), np.full(NV, KEEP_W)
        for d in range(NV):
            on = named[:, d]
            if on.mean() >= agree:
                g[:, d] = np.median(G[on, :, d], axis=0)
                w[d] = float(np.median(W[on, d]))
        notes = [f"{A.FULL[d]} named by {int(named[:, d].sum())} of {len(specs)}" for d in range(NV) if w[d] > KEEP_W]
        return Goals(g, w, notes)

    # ── goals from a written process (the tools named by the writer, as a sound designer sets them up) ── #

    def goals_from_process(self, spec: Dict[str, Any], V0: np.ndarray) -> Tuple[Dict[str, float], Goals]:
        """A spec with "process": the chain is the writer's; each sound's goal is what that chain does to
        it (the atlas's prediction: the fit then corrects where the atlas is wrong for this sound), weighed
        at most PROCESS_W, and what the writer says the result should be (dims, colour) on top, at full
        weight: the fit moves the named tools' amounts on each sound until that holds."""
        chain = process_of(spec)
        g = self.atlas.predict(V0, chain) if chain else V0.copy()
        moved = np.nanmean(np.abs(g - V0), axis=0) / self.scale
        w = np.clip(np.nan_to_num(moved), KEEP_W, PROCESS_W)
        said = self.goals_from_spec(spec, V0)
        on = said.w > KEEP_W
        g[:, on], w[on] = said.g[:, on], said.w[on]
        notes = [f"process {chain}"] + said.notes
        return chain, Goals(g, w, notes)

    # ── planning from the atlas (nothing rendered) ── #

    def _search(self, raw_cost, tools: Optional[Sequence[str]] = None, occam: float = 0.0,
                bounds: Optional[Dict[str, Tuple[float, float]]] = None) -> Dict[str, float]:
        """Greedy: add the tool and strength that lower the cost most (up to MAX_TOOLS, while it gains
        3 %), then move each strength by 1/8 while it helps. Only predictions: nothing is rendered.
        occam: each tool costs this much times its strength (prefer the simplest explanation).
        bounds: {tool: (lo, hi)}, the strengths a tool may take (a written process's leash)."""
        bounds = bounds or {}
        lim = lambda t, s: min(max(s, bounds.get(t, (0.0, 1.0))[0]), bounds.get(t, (0.0, 1.0))[1])  # noqa: E731
        tools = [t for t in (tools if tools is not None else self.atlas.tools) if t in self.atlas.tools]
        if not tools:
            return {}
        cost = (lambda ch: raw_cost(ch) + occam * sum(ch.values())) if occam else raw_cost
        chain: Dict[str, float] = {}
        best = cost(chain)
        while len(chain) < MAX_TOOLS:
            trial = min(((cost({**chain, t: s}), t, s) for t in tools if t not in chain
                         for s in sorted({lim(t, s_) for s_ in PLAN_STRENGTHS})), default=None)
            if trial is None or trial[0] > best * 0.97 or best - trial[0] < 0.005:
                break
            best, chain[trial[1]] = trial[0], trial[2]
        for _ in range(3):
            moved = False
            for t in list(chain):
                for step in (0.125, -0.125):
                    s = lim(t, min(max(chain[t] + step, 0.0), 1.0))
                    c = cost({**chain, t: s})
                    if c < best - 1e-4:
                        best, chain[t], moved = c, s, True
            if not moved:
                break
        return {t: s for t, s in chain.items() if s > 0.05}

    def default_tools(self) -> List[str]:
        return [t for t in self.atlas.tools if t not in E.ASKED_ONLY]

    def plan(self, V0: np.ndarray, goals: Goals, tools: Optional[Sequence[str]] = None,
             bounds: Optional[Dict[str, Tuple[float, float]]] = None) -> Dict[str, float]:
        w = goals.w * np.where(COLOURISH, 0.3, 1.0)                 # the colour EQ at the end fixes colour
        return self._search(lambda ch: float(self.loss(self.atlas.predict(V0, ch), goals.g, w).mean()),
                            self.default_tools() if tools is None else tools, occam=OCCAM, bounds=bounds)

    # ── rendering and fitting ── #

    def render(self, x: np.ndarray, chain: Dict[str, float], eq: Optional[np.ndarray]) -> np.ndarray:
        self.counts["renders"] += 1
        return E.apply_tools(x, self.sr, list(chain), list(chain.values()), eq)

    def _eq_step(self, v: np.ndarray, g: np.ndarray, w: np.ndarray, eq: np.ndarray, amount: float = 0.8) -> np.ndarray:
        """The EQ moved toward the goal's colour, only in the bands a goal is on (weight 0.3 or more)."""
        resid = np.nan_to_num(g[ND:] - v[ND:]) * (w[ND:] >= 0.3)
        resid = np.convolve(np.pad(resid, 1, mode="edge"), np.ones(3) / 3, mode="valid")
        return np.clip(eq + amount * resid, -15, 15)

    def _fit_one(self, x: np.ndarray, v0: np.ndarray, g: np.ndarray, w: np.ndarray, chain: Dict[str, float],
                 eq: np.ndarray, bounds: Optional[Dict[str, Tuple[float, float]]] = None
                 ) -> Tuple[np.ndarray, Dict[str, float], np.ndarray, float]:
        bounds = bounds or {}
        cur, cur_eq = dict(chain), eq.copy()
        y = self.render(x, cur, cur_eq)
        v = self.measure([y])[0]
        L = float(self.loss(v, g, w))
        for rnd in range(2):
            step = 0.2 / (rnd + 1)
            for t in list(cur):
                here = self.atlas.predict(v0, cur)
                options = []
                for sgn in (1, -1):
                    lo, hi = bounds.get(t, (0.0, 1.0))
                    s = min(max(cur[t] + sgn * step, lo), hi)
                    if abs(s - cur[t]) > 1e-6:                      # predicted change, from the measured place
                        guess = v + (self.atlas.predict(v0, {**cur, t: s}) - here)
                        options.append((float(self.loss(guess, g, w)), s))
                if not options:
                    continue
                _, s = min(options)
                trial = {**cur, t: s}
                y2 = self.render(x, trial, cur_eq)
                v2 = self.measure([y2])[0]
                L2 = float(self.loss(v2, g, w))
                if L2 < L:
                    cur, y, v, L = trial, y2, v2, L2
        for amount in (0.8, 0.5):                                    # the colour, from the measured result
            e2 = self._eq_step(v, g, w, cur_eq, amount)
            y2 = self.render(x, cur, e2)
            v2 = self.measure([y2])[0]
            L2 = float(self.loss(v2, g, w))
            if L2 < L:
                cur_eq, y, v, L = e2, y2, v2, L2
        return y, cur, cur_eq, L

    def run(self, targets: Sequence[np.ndarray], goals: Goals, V0: np.ndarray,
            tools: Optional[Sequence[str]] = None, chain: Optional[Dict[str, float]] = None,
            bounds: Optional[Dict[str, Tuple[float, float]]] = None) -> Dict[str, Any]:
        t0 = time.time()
        chain = self.plan(V0, goals, tools) if chain is None else chain
        pred = self.atlas.predict(V0, chain)
        eq_shared = np.clip(np.nanmean(goals.g[:, ND:] - pred[:, ND:], axis=0), -15, 15) * (goals.w[ND:] >= 0.3)
        planned = list(self.pool.map(lambda x: self.render(x, chain, eq_shared), targets))
        t_plan = time.time() - t0
        fits = list(ThreadPoolExecutor(WORKERS).map(
            lambda j: self._fit_one(targets[j], V0[j], goals.g[j], goals.w, chain, eq_shared, bounds), range(len(targets))))
        return {"outputs": {"plan": planned, "fitted": [f[0] for f in fits]},
                "info": {"chain": chain, "families": E.families(list(chain) + (["eq"] if np.any(np.abs(eq_shared) > 1) else [])),
                         "each": [f[1] for f in fits], "eqs": [np.round(f[2], 2).tolist() for f in fits],
                         "eq_shared": np.round(eq_shared, 1).tolist(),
                         "loss_dry": self.loss(V0, goals.g, goals.w).round(3).tolist(),
                         "loss_fitted": [round(f[3], 3) for f in fits], "goals": goals.notes[:12],
                         "seconds_plan": round(t_plan, 2), "seconds": round(time.time() - t0, 2)}}

    # ── choosing material for what it can become (sound design from the database) ── #

    def select(self, spec: Dict[str, Any], text: Optional[str] = None, k: int = 6, pool: int = 300,
               shortlist: int = 60, tools: Optional[Sequence[str]] = None) -> List[Dict[str, Any]]:
        """Database sounds for a request: CLAP on the words finds `pool` (what the sound is: `text`); each
        is ranked by how close the written profile's treatment can bring it (what it can become, on the
        atlas's predictions: nothing is rendered or heard); the two ranks are added, so a sound that
        fits the words and can become what is asked comes first. Profiles come from the index when the
        file is in it, else the file is loaded and measured (~25 ms).
        Returns [{"id", "path", "similarity", "as_found", "potential", "chain"}, ...], best first."""
        c = self.corpus
        where = {int(r[0]): (r[1], float(r[2] or 0)) for r in c.db.execute("SELECT id, path, duration_ms FROM files WHERE state='ok'")}
        if text:
            self.counts["clap"] += 1
            found = [(int(f), float(sim)) for f, sim in c.files_like(text, pool) if int(f) in where and int(f) not in self.exclude]
        else:
            ix = A.index()
            found = [(int(f), 0.0) for f, ok in zip(ix["ids"], ix["plain"]) if ok and int(f) not in self.exclude][:pool]
        ix = A.index()
        have = {int(f): v for f, v in zip(ix["ids"], ix["vectors"])}
        todo = [f for f, _ in found if f not in have]
        loaded = list(self.pool.map(lambda f: A.load_clip(*where[f]), todo))
        self.counts["loads"] += len(loaded)
        for f, v in zip(todo, self.measure(loaded)):
            have[f] = v
        found = [(f, sim) for f, sim in found if np.all(np.isfinite(have[f][:ND]))]
        V = np.array([have[f] for f, _ in found], dtype=float)
        if spec.get("process"):                                     # the writer's tools only
            named, goals = self.goals_from_process(spec, V)
            tools = list(named)
        else:
            goals = self.goals_from_spec(spec, V)
        w = goals.w * np.where(COLOURISH, 0.3, 1.0)
        as_found = self.loss(V, goals.g, w)
        use = [t for t in (tools if tools is not None else self.default_tools()) if t in self.atlas.tools]
        # one tool each, all candidates at once: a first idea of what each can become
        one = np.full(len(V), np.inf)
        for t in use:
            for s_ in PLAN_STRENGTHS:
                one = np.minimum(one, self.loss(self.atlas.predict(V, {t: s_}), goals.g, w))
        # what it is and what it can become count alike: the sum of the two ranks
        sims = np.array([sim for _, sim in found])
        rank_sim = np.argsort(np.argsort(-sims))
        rank_one = np.argsort(np.argsort(np.minimum(one, as_found)))
        short = np.argsort(rank_sim + rank_one)[:shortlist]
        rank_sim = {int(i): int(rank_sim[i]) for i in short}
        out = []
        for i in short:
            chain = self._search(lambda ch, i=i: float(self.loss(self.atlas.predict(V[i], ch), goals.g[i], w)), use, occam=OCCAM)
            out.append({"id": found[i][0], "path": where[found[i][0]][0], "ms": where[found[i][0]][1],
                        "similarity": round(found[i][1], 3), "as_found": round(float(as_found[i]), 3),
                        "potential": round(float(self.loss(self.atlas.predict(V[i], chain), goals.g[i], w)), 3),
                        "chain": chain})
        pot_rank = {id(o): r for r, o in enumerate(sorted(out, key=lambda o: o["potential"]))}
        for o, i in zip(out, short):
            o["rank"] = pot_rank[id(o)] + sorted(rank_sim.values()).index(rank_sim[int(i)])
        out.sort(key=lambda o: (o["rank"], o["potential"]))
        return out[:k]

    # ── the two tasks ── #

    def transfer(self, refs: Sequence[np.ndarray], targets: Sequence[np.ndarray], baseline: str = "kind",
                 tools: Optional[Sequence[str]] = None) -> Dict[str, Any]:
        t0 = time.time()
        st = self.style(refs, baseline, self.default_tools() if tools is None else tools)
        V0 = self.measure(targets)
        out = self.run(targets, self.goals_from_style(st, V0), V0, chain=st["chain"])
        out["info"].update(seconds_style=round(time.time() - t0 - out["info"]["seconds"], 2),
                           seconds_total=round(time.time() - t0, 2), counts=dict(self.counts))
        return out

    def follow(self, spec, targets: Sequence[np.ndarray],
               tools: Optional[Sequence[str]] = None, replan: bool = True,
               leash: Optional[float] = LEASH) -> Dict[str, Any]:
        """spec: one written profile, or a list of several written for the same words (goals_from_specs).
        A spec with "process" (the writer named the tools): the amounts are searched again on the atlas
        among the named tools only (replan; False: the chain as written), toward what was said and what the
        written chain does, each amount within `leash` of the written one (None: free; a tool may still be
        dropped); outputs "plan" = that chain for all, "fitted" = its amounts moved on each sound.
        On the prompt bench (2026-12-03, Haiku, 3 sets) replanned +0.23/+0.24 (median case up to +0.37),
        as written +0.15..+0.20, profiles alone +0.20 (+0.15)."""
        t0 = time.time()
        V0 = self.measure(targets)
        if isinstance(spec, dict) and spec.get("process"):
            chain, goals = self.goals_from_process(spec, V0)
            bounds = {t: (max(a - leash, 0.0), min(a + leash, 1.0)) for t, a in chain.items()} if leash is not None else None
            if replan:
                chain = self.plan(V0, goals, list(chain), bounds)
            out = self.run(targets, goals, V0, chain=chain, bounds=bounds)
        else:
            goals = self.goals_from_specs(spec, V0) if isinstance(spec, (list, tuple)) else self.goals_from_spec(spec, V0)
            out = self.run(targets, goals, V0, tools)
        out["info"].update(seconds_total=round(time.time() - t0, 2), counts=dict(self.counts))
        return out

    def toward(self, truths: Sequence[np.ndarray], targets: Sequence[np.ndarray]) -> Dict[str, Any]:
        """The machinery's ceiling: goals = the measured profile of each right answer, every dimension."""
        t0 = time.time()
        V0, VT = self.measure(targets), self.measure(truths)
        out = self.run(targets, Goals(VT.copy(), np.ones(NV), ["the right answer's own profile"]), V0)
        out["info"].update(seconds_total=round(time.time() - t0, 2), counts=dict(self.counts))
        return out


WRITER = ("You are a sound designer. A program will process a group of different sounds so that each one "
          "becomes what a prompt asks for. You write what the prompt asks as a profile: a JSON object the program "
          "fits each sound to. Name only the dimensions the words ask for, directly or because the treatment the "
          "words imply changes them; every dimension you leave out stays as each sound has it. "
          "Answer with the JSON object only, no prose, no code fence.")


PROCESS_WRITER = (
    "You are a sound designer. A program will process a group of different sounds so that each one becomes "
    "what a prompt asks for. Write the treatment as you would set it up: which of the tools below, each at an "
    "amount from 0 to 1, as for a typical sound. The program applies them in its own fixed order (the order "
    "of the list), then adapts each amount to each sound. Use only the tools the words need, and keep the "
    "amounts moderate unless the words are extreme. Where the words say clearly what the result should be, "
    "you may also say it on the profile dimensions below (and the colour): the program then moves the "
    "amounts of your tools, on each sound, until that holds; say nothing there that the words do not ask. "
    "Answer with the JSON object only, no prose, no code fence.")


def writer_prompt(tools: bool = False, process: bool = False) -> str:
    """The system prompt a model writes a profile from words with (bench.write tests it): WRITER + the
    handbook. On the bench (2026-12-03) the tool table (tools=True) made the written profiles worse.
    process: the writer names the tools and amounts (PROCESS_WRITER + the tool catalogue + the handbook)."""
    if process:
        return PROCESS_WRITER + "\n\n" + catalogue() + "\n\n" + handbook(False, process=True)
    return WRITER + "\n\n" + handbook(tools)


def catalogue() -> str:
    """The tools a written process can name, in the order they are applied: what each is and what its
    amount 0..1 spans (effects.TOOL_NOTES)."""
    lines = ['Write the treatment as {"process": {"<tool>": amount, ...}} with these tools (applied in this order; '
             "every tool keeps the overall level):", ""]
    lines += [f"{t} | {E.TOOL_NOTES.get(t, '')}" for t in E.ORDER]
    lines += ["", 'EQ is applied last, on each sound: write it as "colour" (below) beside "process": brighter or darker '
              "(tilt_by), a band up or down (bands). It is the tool for brightness, air, warmth, presence and body."]
    return "\n".join(lines)


def handbook(tools: bool = False, process: bool = False) -> str:
    """What a model reads to write a profile from words: every dimension, its unit, what moves it, and
    where the database's sounds sit on it (10th, 50th, 90th percentile), in the units a SPEC uses;
    tools: also what each tool does to a typical sound (from the atlas); process: worded as the optional
    part of a written process."""
    n = A.norms()
    head = (["What the result should be (optional, beside \"process\" in the same object):"] if process else
            ["Write a sound's treatment as a profile:"])
    lines = head + [
             '{"dims": {"<dimension>": {"to": v} | {"by": d} | {"times": r} | {"min": v} | {"max": v}, ...},',
             ' "colour": {"tilt_by": dB per octave around 1 kHz, "bands": {"<Hz>": dB}}}',
             'in each dimension\'s unit below (by: so many units, Hz or ms for those; times: a ratio, for the Hz and ms',
             'dimensions; min and max can be given together, or with to/by/times); each ask may add "weight" 0..1 (1).',
             ("Name only what the words say about the result: every other dimension goes where your tools take it."
              if process else "Name only what the words ask for: every other dimension stays as each sound has it."), "",
             "dimension | unit | moved by | database p10 / p50 / p90"]
    for k, name in enumerate(P.NAMES):
        unit, moved = P.DIMS[name]
        vals = [n["p10"][k], n["p50"][k], n["p90"][k]]
        if name in OCTAVE_DIMS:
            shown, unit = " / ".join(f"{2 ** v:.0f}" for v in vals), "Hz"
        elif name in MS_DIMS:
            shown, unit = " / ".join(f"{2 ** v:.0f}" for v in vals), "ms"
        else:
            shown = " / ".join(f"{v:.2f}" for v in vals)
        lines.append(f"{name} | {unit} | {moved} | {shown}")
    if tools:
        lines += ["", "What the tools do to a typical sound (the database's median), at half and full strength: the "
                  "dimensions each moves most, in the units above (x = a ratio for Hz and ms).", ""]
        at = A.Atlas()
        base = n["p50"]
        for t in at.tools:
            parts = []
            for s in (0.5, 1.0):
                d = at.predict(base[None], {t: s})[0] - base
                order = [k for k in np.argsort(-np.abs(np.nan_to_num(d[:ND] / n["scale"][:ND])))
                         if abs(d[k]) / n["scale"][k] > 0.3 and not (P.NAMES[k] == "bits" and abs(d[k]) < 1.5)][:5]
                shown = []
                for k in order:
                    name = P.NAMES[k]
                    shown.append(f"{name} x{2 ** d[k]:.2g}" if name in OCTAVE_DIMS | MS_DIMS else f"{name} {d[k]:+.2g}")
                parts.append(f"{s:g}: " + (", ".join(shown) or "little"))
            lines.append(f"{t} | " + " | ".join(parts))
    return "\n".join(lines)
