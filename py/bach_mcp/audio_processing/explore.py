"""explore.py
----------
Which versions of a run to keep: a run renders explore x variations versions (runner.py, the setting
explore), each with a fingerprint (worker.fingerprint: CLAP embedding, match to the words, and cheap
numbers of spectrum, loudness contour, density, noise, brightness, width). The model cannot hear them;
nor is the best by one score what the user wants (the best few by a score sound alike). So: the silent
ones go, the ones furthest from the words go (DROP_FAR of them, by CLAP), and of the rest those as far
apart as possible are kept, from option 1 (the panel's own values, already heard) on. The user then
chooses, and the next run starts from there.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

DROP_FAR = 0.3       # of the versions, this share furthest from the words is dropped first (CLAP)
CLAP_WEIGHT = 0.5    # how much CLAP counts in the distance, against the numbers (each first scaled alike)


def _distances(fps: Sequence[Dict[str, Any]]) -> np.ndarray:
    """Pairwise distances of fingerprints: the numbers z-scored over these versions (Euclidean, by the
    root of their count) and CLAP (1 - cosine), each block divided by its median, then weighed."""
    n = len(fps)
    desc = np.array([fp["desc"] for fp in fps], dtype=np.float64)
    std = desc.std(axis=0)
    z = (desc - desc.mean(axis=0)) / np.where(std > 1e-9, std, 1.0)
    d_desc = np.sqrt(((z[:, None, :] - z[None, :, :]) ** 2).sum(axis=2) / max(1, z.shape[1]))
    blocks = [(d_desc, 1.0 - CLAP_WEIGHT)]
    if all(fp.get("clap") for fp in fps):
        e = np.array([fp["clap"] for fp in fps], dtype=np.float64)
        e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)
        blocks.append((np.clip(1.0 - e @ e.T, 0.0, 2.0), CLAP_WEIGHT))
    total = sum(w for _, w in blocks)
    out = np.zeros((n, n))
    off = ~np.eye(n, dtype=bool)
    for d, w in blocks:
        scale = float(np.median(d[off])) if n > 1 else 1.0
        out += (w / total) * d / (scale if scale > 1e-12 else 1.0)
    return out


def choose(anchor: Optional[Dict[str, Any]], versions: Sequence[Tuple[int, Dict[str, Any]]], keep: int,
           drop_far: float = DROP_FAR, plans: Optional[Dict[int, str]] = None) -> Dict[str, Any]:
    """anchor: option 1's fingerprint (None: none known); versions: [(option, fingerprint)]; keep: how
    many to keep besides option 1. plans: with the recipe's plans, {option: its plan} (option 1's
    included): the options already differ by construction, so none is dropped for being far from the
    words, CLAP is not used, and a plan not yet kept comes before a second version of one that is. {"chosen": [options, the first the furthest from option 1],
    "silent": n, "far": n (dropped as furthest from the words), "from": how many there were}."""
    alive = [(o, fp) for o, fp in versions if fp and not fp.get("silent") and fp.get("desc")]
    if len(alive) < keep:   # never fewer options than asked: the silent ones (or those without numbers) fill up
        rest = [(o, fp) for o, fp in versions if (o, fp) not in alive]
        filled = rest[:keep - len(alive)]
        return {"chosen": [o for o, _ in alive + filled], "silent": 0, "far": 0, "from": len(versions)}
    silent = len(versions) - len(alive)
    far = 0
    matches = [fp.get("match") for _, fp in alive]
    if plans:
        drop_far = 0.0
    if drop_far > 0 and alive and all(m is not None for m in matches) and len(alive) > keep:
        floor = float(np.quantile(matches, drop_far))
        near = [(o, fp) for o, fp in alive if fp["match"] >= floor]
        near = near if len(near) >= keep else sorted(alive, key=lambda v: -v[1]["match"])[:keep]
        far = len(alive) - len(near)
        alive = near
    if len(alive) <= keep:
        return {"chosen": [o for o, _ in alive], "silent": silent, "far": far, "from": len(versions)}
    fps = ([anchor] if anchor and anchor.get("desc") else []) + [fp for _, fp in alive]
    if plans or not all(fp.get("clap") for fp in fps):   # plans, or CLAP missing for some: the numbers alone
        fps = [{**fp, "clap": None} for fp in fps]
    d = _distances(fps)
    start = 1 if len(fps) > len(alive) else 0
    taken: List[int] = list(range(start))   # option 1, when known
    gap = np.full(len(fps), np.inf)
    for t in taken:
        gap = np.minimum(gap, d[t])
    picked: List[int] = []
    plan_of = [plans.get(1)] * start + [plans.get(o) for o, _ in alive] if plans else []
    kept_plans = {plan_of[t] for t in taken} if plans else set()
    if not taken:   # no option 1: start from the one furthest from the rest on average
        first = int(np.argmax(d.mean(axis=1)))
        picked.append(first)
        gap = np.minimum(gap, d[first])
        if plans:
            kept_plans.add(plan_of[first])
    while len(picked) < keep:
        gap_now = gap.copy()
        gap_now[taken + picked] = -np.inf
        if plans:   # a plan not yet kept first
            fresh = [i for i in range(len(fps)) if plan_of[i] not in kept_plans and np.isfinite(gap_now[i])]
            if fresh:
                mask = np.full(len(fps), -np.inf)
                mask[fresh] = gap_now[fresh]
                gap_now = mask
        best = int(np.argmax(gap_now))
        picked.append(best)
        if plans:
            kept_plans.add(plan_of[best])
        gap = np.minimum(gap, d[best])
    return {"chosen": [alive[i - start][0] for i in picked], "silent": silent, "far": far, "from": len(versions)}


__all__ = ["choose", "DROP_FAR", "CLAP_WEIGHT"]
