"""What each tool does to the profile, measured once and kept (the inverse model a sound designer carries
in their head), and the database's own spread of every dimension (its norms).

Atlas: for every tool and strength, over ~64 varied database sounds, each dimension's value after as a
line of its value before: after = a + b * before (b 1: a shift, b 0: the tool sets the value whatever
went in, e.g. a lowpass on the top). Chains are predicted by running the lines in chain order: no sound is
rendered or measured to plan a chain.

    python -m bach_mcp.audio_processing.style.atlas build [--db path] [--sounds 64]
"""
from __future__ import annotations

import json
import math
import os
import sqlite3
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from . import DATA, ROOT
from . import effects as E
from . import profile as P

SR = 44100
CLIP_S, PAD_S = 4.0, 0.8           # as probe_fit: the first 4 s, then room for tails, the same for all
LEVEL_DB = -24.0                   # every loaded sound at this active rms (headroom for any chain)
STRENGTHS = [0.125, 0.25, 0.5, 0.75, 1.0]
DB_DEFAULT = os.path.join(ROOT, "playground", "databases", "mydatabase.db")
NORMS_FILE = os.path.join(DATA, "norms.json")
INDEX_FILE = os.path.join(DATA, "index.npz")
ATLAS_FILE = os.path.join(DATA, "atlas.json")
FULL = P.NAMES + [f"colour_{k}" for k in range(P.COLOUR_N)]     # the profile vector: dims then colour bands

# The smallest difference worth hearing, roughly, per dimension (a floor under the database's spread when
# distances are measured): guesses from listening practice, not measured.
JND = {"centroid": 0.25, "tilt": 0.5, "lows": 2.0, "highs": 2.0, "high_edge": 0.25, "low_edge": 0.25, "top": 0.33, "bottom": 0.33, "noise": 2.0,
       "peaks": 1.0, "crest": 1.5, "dyn": 3.0, "attack": 0.5, "decay": 0.4, "early": 0.05, "floor": 4.0,
       "bits": 1.0, "clip": 0.5, "side": 3.0, "wobble": 0.5}
COLOUR_JND = 2.0


def db_path(path: Optional[str] = None) -> str:
    return os.path.abspath(path or os.environ.get("BACHMCP_DATABASE") or DB_DEFAULT)


def load_clip(path: str, ms: float, clip_s: float = CLIP_S, pad_s: float = PAD_S, sr: int = SR) -> np.ndarray:
    """The start of a database file (up to clip_s), stereo at sr, padded with pad_s of silence, at LEVEL_DB."""
    import audio_corpus
    x = np.asarray(audio_corpus.read_span(path, 0.0, min(float(ms), clip_s * 1000.0), sr), np.float32)
    x = x if x.ndim == 2 else x[:, None]
    x = x[:, :2] if x.shape[1] >= 2 else np.repeat(x[:, :1], 2, axis=1)
    x = np.concatenate([x, np.zeros((int(sr * pad_s), 2), np.float32)])
    return E.level_like(x, 10 ** (LEVEL_DB / 20))


def files(db: str, where: str = "", args: Sequence[Any] = (), min_ms: float = 300.0) -> List[Dict[str, Any]]:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    rows = [{"id": int(r[0]), "path": r[1], "ms": float(r[2] or 0)} for r in con.execute(
        "SELECT id, path, duration_ms FROM files WHERE state='ok' AND duration_ms >= ? " + where, (min_ms, *args))]
    con.close()
    return [r for r in rows if os.path.isfile(r["path"])]


def sample(db: str, n: int, seed: int) -> List[Dict[str, Any]]:
    rows = files(db)
    rng = np.random.default_rng(seed)
    return [rows[i] for i in sorted(rng.choice(len(rows), size=min(n, len(rows)), replace=False))]


def _vec(p: Optional[P.Profile]) -> Optional[np.ndarray]:
    return None if p is None else p.vector()


# ── norms ── #

def build_norms(db: Optional[str] = None, n: int = 400, seed: int = 11, say=print) -> Dict[str, Any]:
    db = db_path(db)
    rows = sample(db, n, seed)
    with ThreadPoolExecutor(6) as pool:
        vs = list(pool.map(lambda r: _vec(P.profile(load_clip(r["path"], r["ms"]), SR)), rows))
    V = np.array([v for v in vs if v is not None])
    jnd = np.array([JND[k] for k in P.NAMES] + [COLOUR_JND] * P.COLOUR_N)
    out = {"dims": FULL, "count": int(len(V)), "mean": V.mean(0).tolist(), "std": V.std(0).tolist(),
           "p10": np.percentile(V, 10, axis=0).tolist(), "p50": np.percentile(V, 50, axis=0).tolist(),
           "p90": np.percentile(V, 90, axis=0).tolist(), "jnd": jnd.tolist(),
           "scale": np.maximum(V.std(0) * 0.5, jnd).tolist(), "database": db, "made": time.strftime("%Y-%m-%d %H:%M")}
    os.makedirs(DATA, exist_ok=True)
    with open(NORMS_FILE, "w") as f:
        json.dump(out, f, indent=1)
    say(f"norms: {len(V)} sounds -> {NORMS_FILE}")
    return out


def norms() -> Dict[str, Any]:
    with open(NORMS_FILE) as f:
        n = json.load(f)
    for k in ("mean", "std", "p10", "p50", "p90", "jnd", "scale"):
        n[k] = np.array(n[k])
    return n


# ── the index: measured database sounds, so a method finds a reference's plain neighbours without loading ── #

def plain(v: np.ndarray) -> bool:
    """A sound that looks unprocessed: full band, not crushed or clipped, no long room, no wobble."""
    i = {n: k for k, n in enumerate(P.NAMES)}
    return bool(v[i["top"]] >= math.log2(5800) and v[i["bits"]] >= 11 and v[i["clip"]] <= -3
                and v[i["wobble"]] < 3 and v[i["decay"]] <= math.log2(2500))


def build_index(db: Optional[str] = None, n: int = 6000, seed: int = 31, say=print) -> Dict[str, Any]:
    db = db_path(db)
    rows = sample(db, n, seed)
    t0 = time.time()
    with ThreadPoolExecutor(6) as pool:
        vs = list(pool.map(lambda r: _vec(P.profile(load_clip(r["path"], r["ms"]), SR)), rows))
    keep = [k for k, v in enumerate(vs) if v is not None]
    ids = np.array([rows[k]["id"] for k in keep])
    V = np.array([vs[k] for k in keep], dtype=np.float32)
    flags = np.array([plain(v) for v in V])
    np.savez_compressed(INDEX_FILE, ids=ids, vectors=V, plain=flags)
    say(f"index: {len(ids)} sounds ({int(flags.sum())} plain) in {time.time() - t0:.0f} s -> {INDEX_FILE}")
    return {"ids": ids, "vectors": V, "plain": flags}


def index() -> Dict[str, np.ndarray]:
    z = np.load(INDEX_FILE)
    return {k: z[k] for k in z.files}


# ── the atlas ── #

def build_atlas(db: Optional[str] = None, n: int = 64, seed: int = 23, say=print) -> Dict[str, Any]:
    db = db_path(db)
    rows = sample(db, n, seed)
    t0 = time.time()
    with ThreadPoolExecutor(6) as pool:
        X = [x for x in pool.map(lambda r: load_clip(r["path"], r["ms"]), rows)]
        before = list(pool.map(lambda x: _vec(P.profile(x, SR)), X))
    keep = [i for i, v in enumerate(before) if v is not None]
    X, B = [X[i] for i in keep], np.array([before[i] for i in keep])
    scale = norms()["scale"]
    jobs = [(tool, s, i) for tool in E.ORDER for s in STRENGTHS for i in range(len(X))]

    def job(j):
        tool, s, i = j
        return _vec(P.profile(E.apply_tools(X[i], SR, [tool], [s]), SR))

    with ThreadPoolExecutor(6) as pool:
        after = list(pool.map(job, jobs))
    lines: Dict[str, Dict[str, Any]] = {}
    k = 0
    for tool in E.ORDER:
        lines[tool] = {"a": [], "b": [], "err": []}
        for s in STRENGTHS:
            A = after[k:k + len(X)]
            k += len(X)
            ok = [i for i, v in enumerate(A) if v is not None]
            Ab, Bb = np.array([A[i] for i in ok]), B[ok]
            a, b, err = _lines(Bb, Ab, scale)
            lines[tool]["a"].append(a.tolist())
            lines[tool]["b"].append(b.tolist())
            lines[tool]["err"].append(err.tolist())
    out = {"dims": FULL, "strengths": STRENGTHS, "tools": lines, "sounds": len(X), "database": db,
           "seconds": round(time.time() - t0, 1), "made": time.strftime("%Y-%m-%d %H:%M")}
    with open(ATLAS_FILE, "w") as f:
        json.dump(out, f)
    say(f"atlas: {len(E.ORDER)} tools x {len(STRENGTHS)} strengths x {len(X)} sounds in {out['seconds']} s -> {ATLAS_FILE}")
    return out


def _lines(before: np.ndarray, after: np.ndarray, scale: np.ndarray):
    """after = a + b * before per dimension, b pulled toward 1 (a plain shift) where `before` hardly
    varies (a ridge of 0.25 scale^2), kept within 0..1.3; err: the rms of what the line misses."""
    mb, ma = before.mean(0), after.mean(0)
    db_, da = before - mb, after - ma
    lam = 0.25 * scale ** 2 * len(before)
    b = np.clip(((db_ * da).sum(0) + lam) / ((db_ ** 2).sum(0) + lam), 0.0, 1.3)
    a = ma - b * mb
    err = np.sqrt(((after - (a + b * before)) ** 2).mean(0))
    return a, b, err


class Atlas:
    """Predicts profile vectors through a chain of tools, from the lines."""

    def __init__(self, data: Optional[Dict[str, Any]] = None) -> None:
        if data is None:
            with open(ATLAS_FILE) as f:
                data = json.load(f)
        self.strengths = np.array([0.0] + list(data["strengths"]))
        self.tools = [t for t in E.ORDER if t in data["tools"]]
        size = len(data["dims"])
        self.a = {t: np.vstack([np.zeros(size)] + [np.array(v) for v in data["tools"][t]["a"]]) for t in self.tools}
        self.b = {t: np.vstack([np.ones(size)] + [np.array(v) for v in data["tools"][t]["b"]]) for t in self.tools}
        self.err = {t: np.vstack([np.zeros(size)] + [np.array(v) for v in data["tools"][t]["err"]]) for t in self.tools}

    def _ab(self, tool: str, s: float):
        s = min(max(float(s), 0.0), 1.0)
        j = int(np.searchsorted(self.strengths, s, side="right") - 1)
        j = min(j, len(self.strengths) - 2)
        f = (s - self.strengths[j]) / (self.strengths[j + 1] - self.strengths[j])
        a = self.a[tool][j] * (1 - f) + self.a[tool][j + 1] * f
        b = self.b[tool][j] * (1 - f) + self.b[tool][j + 1] * f
        return a, b

    def predict(self, v: np.ndarray, chain: Dict[str, float]) -> np.ndarray:
        """v (one profile vector or a stack of them) after the chain {tool: strength}, in ORDER."""
        out = np.array(v, dtype=float)
        for tool in self.tools:
            s = chain.get(tool, 0.0)
            if s > 0.01:
                a, b = self._ab(tool, s)
                out = a + b * out
        return out


def main(argv: Sequence[str]) -> None:
    import argparse
    ap = argparse.ArgumentParser(prog="atlas")
    ap.add_argument("what", choices=["build", "norms", "index", "all"])
    ap.add_argument("--db")
    ap.add_argument("--sounds", type=int, default=64)
    a = ap.parse_args(argv)
    if a.what in ("norms", "all") or not os.path.isfile(NORMS_FILE):
        build_norms(a.db)
    if a.what in ("build", "all"):
        build_atlas(a.db, a.sounds)
    if a.what in ("index", "all"):
        build_index(a.db)


if __name__ == "__main__":
    main(sys.argv[1:])
