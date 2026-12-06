"""probe_fit (playground/renders/style-transfer-2026-12-02/probe_fit.py, 2026-12-02) as a method the bench
can call: the baseline the cheap method is measured against. Same shift, probe, CMA fits and MFCC colour
EQ, same knobs. Changed only where references are no longer database files:
- references are sounds: analysed fresh (as the targets always were), their CLAP from that analysis;
- their neighbours (20 nearest by CLAP, the excluded files left out) are loaded and analysed fresh too,
  so references and neighbours are measured alike (the original read both from the database).
Every measurement is a database-core analysis (descriptors, MFCC, CLAP when asked) plus Fx-Encoder++."""
from __future__ import annotations

import math
import os
import sqlite3
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Sequence

import numpy as np

from . import atlas as A
from . import effects as E

SR, WORKERS, K = 44100, 4, 20
POP, GENS, SHARED_GENS = 8, 6, 6
AMOUNT, BASE_W, PROTECT = 1.0, 0.15, 0.25
CONTENT = {"duration_ms", "tuning", "pitch", "pitch_p10", "pitch_p90", "pitch_slope", "pitch_std", "layer_index",
           "share", "share_db", "tag_score", "layers", "onset_count",
           "rms_db", "lufs", "peak_db", "level_mean", "level_p10", "level_p90"}
FAMILY = {"highpass": "filter", "lowpass": "filter", "ladder lp": "filter", "ladder bp": "filter", "pitch down": "pitch",
          "pitch up": "pitch", "transient": "dynamics", "gate": "dynamics", "compress": "dynamics", "squash slow": "dynamics",
          "drive": "distortion", "clip": "distortion", "bitcrush": "digital", "resample": "digital", "mp3": "digital",
          "phaser": "modulation", "chorus": "modulation", "combs metal": "resonance", "slapback": "echo",
          "reverb": "space", "width": "stereo", "mfcc eq": "eq"}

_S: Dict[str, Any] = {}


def _setup(corpus) -> Dict[str, Any]:
    if _S.get("db") == corpus.path:
        return _S
    import audio_style
    from bach_mcp.audio_processing import mirror
    S = audio_style.space(corpus)
    S._build()
    fxm = S.fx_mean()
    S._build = lambda: None
    cols = S.columns
    nm = S._mfcc_size()
    fx_std = np.maximum(np.stack([v - fxm for v in S.fx(S.sample()).values()]).std(0), 1e-6)
    settings = dict(corpus.settings)
    db_rate, n_mels, n_fft = float(settings.get("rate", 48000)), int(settings.get("n_mels", 128)), 2048
    nc = len(cols)
    mel = mirror.mel_filters(db_rate, n_fft, n_mels)
    dct = np.cos(np.pi * np.arange(nm)[:, None] * (2 * np.arange(n_mels)[None] + 1) / (2 * n_mels)) * \
        np.sqrt(np.where(np.arange(nm)[:, None] == 0, 1.0, 2.0) / n_mels)
    _S.clear()
    _S.update(db=corpus.path, S=S, FXM=fxm, COLS=cols, NC=nc, NM=nm, T_MEAN=S.t_mean, T_STD=S.t_std, FX_STD=fx_std,
              SETTINGS=settings, DB_RATE=db_rate, N_MELS=n_mels, N_FFT=n_fft, MEL=mel, DCT=dct,
              PARTS={"descriptors": slice(0, nc), "MFCC": slice(nc, nc + 2 * nm), "fx": slice(nc + 2 * nm, nc + 2 * nm + 128)},
              DIM=nc + 2 * nm + 128, BIN_HZ=np.linspace(0, db_rate / 2, n_fft // 2 + 1), MF_STD=S.t_std[nc:nc + nm])
    return _S


def _lib() -> Dict[str, Any]:
    import pedalboard as pb
    from scipy.signal import lfilter

    def lerp(a, b, t, log=False):
        return math.exp(math.log(a) + (math.log(b) - math.log(a)) * t) if log else a + (b - a) * t

    def _pb(y, *fx):
        return pb.Pedalboard(list(fx))(y.astype(np.float32), SR)

    def _comb(y, s):
        d = int(SR / 380)
        fb = lerp(0.6, 0.95, s)
        out = (1 - fb) * y.astype(np.float64)
        for k in range(d, out.shape[1], d):
            out[:, k:k + d] += fb * out[:, k - d:k - d + out[:, k:k + d].shape[1]]
        return (1 - 0.7 * s) * y + 0.7 * s * out

    def _width(y, s):
        m, d = (y[0] + y[1]) / 2, (y[0] - y[1]) / 2
        dec = np.zeros_like(m)
        dec[37:] += m[:-37] * .5
        dec[113:] -= m[:-113] * .35
        dec[211:] += m[:-211] * .25
        d = d * (1 + 2 * s) + dec * s * 1.2
        return np.stack([m + d, m - d])

    def _transient(y, s):
        env = np.abs(np.diff(y, axis=1, prepend=0))
        return y * (1 + 4 * s * np.clip(env * 20, 0, 1))

    del lfilter
    return {
        "highpass":    lambda y, s: _pb(y, pb.HighpassFilter(lerp(20, 1200, s, True))),
        "lowpass":     lambda y, s: _pb(y, pb.LowpassFilter(lerp(18000, 500, s, True))),
        "ladder lp":   lambda y, s: _pb(y, pb.LadderFilter(pb.LadderFilter.Mode.LPF24, lerp(16000, 300, s, True), 0.8 * s, 1 + 3 * s)),
        "ladder bp":   lambda y, s: _pb(y, pb.LadderFilter(pb.LadderFilter.Mode.BPF12, lerp(3000, 300, s, True), 0.85, 1 + s)) * s + y * (1 - s),
        "pitch down":  lambda y, s: _pb(y, pb.PitchShift(-12 * s)),
        "pitch up":    lambda y, s: _pb(y, pb.PitchShift(12 * s)),
        "transient":   _transient,
        "gate":        lambda y, s: _pb(y, pb.NoiseGate(lerp(-70, -12, s), 10, 1, 50)),
        "compress":    lambda y, s: _pb(y, pb.Compressor(lerp(0, -45, s), 8, 1, 80)),
        "squash slow": lambda y, s: _pb(y, pb.Compressor(lerp(0, -45, s), 10, 30, 400)),
        "drive":       lambda y, s: _pb(y, pb.Distortion(36 * s)),
        "clip":        lambda y, s: _pb(y, pb.Gain(36 * s), pb.Clipping(-1.0)),
        "bitcrush":    lambda y, s: _pb(y, pb.Bitcrush(lerp(16, 3, s))),
        "resample":    lambda y, s: _pb(y, pb.Resample(lerp(44100, 3000, s, True))),
        "mp3":         lambda y, s: _pb(y, pb.MP3Compressor(lerp(0, 9.5, s))),
        "phaser":      lambda y, s: _pb(y, pb.Phaser(1.0, s, 1000, 0.7, s)),
        "chorus":      lambda y, s: _pb(y, pb.Chorus(1.5, s, 7, 0.3, s)),
        "combs metal": _comb,
        "slapback":    lambda y, s: _pb(y, pb.Delay(0.08, 0.3, 0.7 * s)),
        "reverb":      lambda y, s: _pb(y, pb.Reverb(0.8, 0.5, 0.8 * s, 1.0)),
        "width":       _width,
    }


class _CMA:
    def __init__(self, n, lam, m, sigma, seed):
        self.n, self.lam, self.m, self.sigma = n, lam, np.array(m, float), sigma
        self.r = np.random.default_rng(seed)
        mu = lam // 2
        w = np.log(mu + .5) - np.log(np.arange(1, mu + 1))
        self.w = w / w.sum()
        self.mu = mu
        me = 1 / (self.w ** 2).sum()
        self.me = me
        self.cc = (4 + me / n) / (n + 4 + 2 * me / n)
        self.cs = (me + 2) / (n + me + 5)
        self.c1 = 2 / ((n + 1.3) ** 2 + me)
        self.cmu = min(1 - self.c1, 2 * (me - 2 + 1 / me) / ((n + 2) ** 2 + me))
        self.damps = 1 + 2 * max(0, math.sqrt((me - 1) / (n + 1)) - 1) + self.cs
        self.chiN = math.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n * n))
        self.pc, self.ps, self.C, self.g = np.zeros(n), np.zeros(n), np.eye(n), 0
        self.best = (np.inf, self.m.copy())

    def ask(self):
        D2, self.B = np.linalg.eigh(self.C)
        self.D = np.sqrt(np.maximum(D2, 1e-20))
        self.xs = np.clip(self.m + self.sigma * self.r.standard_normal((self.lam, self.n)) @ (self.B * self.D).T, 0, 1)
        if self.g == 0:
            self.xs[0] = np.clip(self.m, 0, 1)
        return self.xs

    def tell(self, fs):
        o = np.argsort(fs)
        n = self.n
        if fs[o[0]] < self.best[0]:
            self.best = (float(fs[o[0]]), self.xs[o[0]].copy())
        old = self.m
        yw = ((self.xs[o[:self.mu]] - old) / self.sigma).T @ self.w
        self.m = old + self.sigma * yw
        Cih = self.B @ np.diag(1 / self.D) @ self.B.T
        self.g += 1
        self.ps = (1 - self.cs) * self.ps + math.sqrt(self.cs * (2 - self.cs) * self.me) * Cih @ yw
        hs = np.linalg.norm(self.ps) / math.sqrt(1 - (1 - self.cs) ** (2 * self.g)) < (1.4 + 2 / (n + 1)) * self.chiN
        self.pc = (1 - self.cc) * self.pc + hs * math.sqrt(self.cc * (2 - self.cc) * self.me) * yw
        Y = (self.xs[o[:self.mu]] - old) / self.sigma
        self.C = (1 - self.c1 - self.cmu) * self.C + self.c1 * (np.outer(self.pc, self.pc) + (not hs) * self.cc * (2 - self.cc) * self.C) \
            + self.cmu * (Y.T * self.w) @ Y
        self.sigma = min(0.5, self.sigma * math.exp((self.cs / self.damps) * (np.linalg.norm(self.ps) / self.chiN - 1)))


def transfer(refs: Sequence[np.ndarray], targets: Sequence[np.ndarray], corpus, exclude: Sequence[int] = ()) -> Dict[str, Any]:
    import audio_style
    from bach_mcp.audio_processing import database_core
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import StratifiedKFold
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    T0 = time.time()
    g = _setup(corpus)
    S, COLS, NC, NM, DIM = g["S"], g["COLS"], g["NC"], g["NM"], g["DIM"]
    T_MEAN, T_STD, FXM, FX_STD = g["T_MEAN"], g["T_STD"], g["FXM"], g["FX_STD"]
    PARTS, MF_STD = g["PARTS"], g["MF_STD"]
    pool = ThreadPoolExecutor(WORKERS)
    count = {"renders": 0, "measures": 0, "clap": 0, "loads": 0}

    def z_of(desc, mf, fx):
        fx = FXM if fx is None else fx
        t = np.concatenate([desc, mf])
        t = np.where(np.isfinite(t), t, T_MEAN)
        return np.clip(np.concatenate([(t - T_MEAN) / T_STD, (fx - FXM) / FX_STD]), -4, 4)

    def analyse_chunk(sounds, clap):
        s = dict(g["SETTINGS"])
        s.update(levels=["file"], clap_levels=["file"] if clap else [])
        with tempfile.TemporaryDirectory(prefix="probefit-") as folder:
            import soundfile as sf
            paths = []
            for i, y in enumerate(sounds):
                p = os.path.join(folder, f"{i:04d}.wav")
                sf.write(p, y, SR, subtype="FLOAT")
                paths.append(p)
            db = os.path.join(folder, "a.db")
            database_core.add(db, paths, settings=s)
            con = sqlite3.connect(db)
            con.row_factory = sqlite3.Row
            dtype = "<f2" if (con.execute("SELECT value FROM meta WHERE key='vectors'").fetchone() or ["float32"])[0] == "float16" else "<f4"
            rows = {os.path.basename(r["path"]): r for r in con.execute(
                "SELECT f.path AS path, u.* FROM units u JOIN files f ON f.id=u.file WHERE u.level='file'")}
            keys = set(next(iter(rows.values())).keys()) if rows else set()
            out = []
            for p, y in zip(paths, sounds):
                r = rows.get(os.path.basename(p))
                desc = np.array([float(r[k]) if r is not None and k in keys and r[k] is not None else np.nan for k in COLS])
                mf = np.concatenate([np.frombuffer(r[k], dtype=dtype)[:NM].astype(float) if r is not None and r[k] else np.full(NM, np.nan)
                                     for k in ("mfcc_mean", "mfcc_std")])
                cl = None
                if clap and r is not None and "clap" in keys and r["clap"]:
                    v = np.frombuffer(r["clap"], dtype=dtype).astype(np.float32) - S.c_mean
                    cl = v / np.linalg.norm(v)
                out.append((z_of(desc, mf, audio_style._fx(y, SR)), cl))
            con.close()
        return out

    def analyse(sounds, clap=False):
        chunks = [sounds[i::WORKERS] for i in range(WORKERS)]
        res = list(pool.map(lambda ch: analyse_chunk(ch, clap) if ch else [], chunks))
        out = [None] * len(sounds)
        for i, r in enumerate(res):
            for j, v in enumerate(r):
                out[i + j * WORKERS] = v
        count["measures"] += len(sounds)
        if clap:
            count["clap"] += len(sounds)
        return out

    # 1. the style: the references against their fresh-analysed CLAP neighbours (excluded files out)
    n = len(refs)
    ref_an = analyse(list(refs), clap=True)
    Zr = np.array([a[0] for a in ref_an])
    ex = {int(i) for i in exclude}
    keep = np.array([int(f) not in ex for f in S.ids]) & S.has_sound
    pool_ids, Pm = S.ids[keep], S.sound[keep]
    where = {int(r[0]): (r[1], float(r[2] or 0)) for r in corpus.db.execute("SELECT id, path, duration_ms FROM files")}
    neigh = [pool_ids[np.argsort(-(Pm @ a[1]))[:K]].tolist() if a[1] is not None else [] for a in ref_an]
    uniq = sorted({f for nb in neigh for f in nb if f in where})
    loaded = list(pool.map(lambda f: A.load_clip(*where[f]), uniq))
    count["loads"] += len(loaded)
    nz = dict(zip(uniq, [a[0] for a in analyse(loaded)]))
    Dlt = Zr - np.array([np.mean([nz[f] for f in nb if f in nz], axis=0) for nb in neigh])
    shift = Dlt.mean(0)
    tstat = shift / (Dlt.std(0, ddof=1) / math.sqrt(n) + 1e-6)
    content = np.array([k in CONTENT for k in COLS] + [False] * (DIM - NC))
    shift[content] = 0
    w_style = np.clip(np.abs(tstat) - 1.0, 0, 4.0)
    w_style[content] = 0
    Zn = np.array([nz[f] for f in uniq])
    y_lab = np.r_[np.ones(n), np.zeros(len(Zn))]
    auc = {}
    for name, sl in PARTS.items():
        Xp = np.vstack([Zr[:, sl], Zn[:, sl]])
        a = []
        for seed in range(3):
            pr = np.zeros(len(y_lab))
            for tr, te in StratifiedKFold(min(5, n), shuffle=True, random_state=seed).split(Xp, y_lab):
                m = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=2000, class_weight="balanced"))
                pr[te] = m.fit(Xp[tr], y_lab[tr]).predict_proba(Xp[te])[:, 1]
            a.append(roc_auc_score(y_lab, pr))
        auc[name] = float(np.mean(a))
        tot = w_style[sl].sum()
        if tot > 0:
            w_style[sl] *= max(auc[name] - 0.5, 0.05) / tot
    w_style /= max(w_style.sum(), 1e-9)
    W = w_style + BASE_W / DIM * (~content)
    t_style = time.time() - T0

    # 2. targets and goals
    X = [np.asarray(x, np.float32) for x in targets]
    N = len(X)
    dry = analyse(X, clap=True)
    Zt = np.array([d[0] for d in dry])
    goals = Zt + AMOUNT * shift
    RMS_K = COLS.index("rms_db")
    OWN_RMS = [float(Zt[i][RMS_K] * T_STD[RMS_K] + T_MEAN[RMS_K]) for i in range(N)]

    def achieved(z, z0, sl=slice(None)):
        s = (w_style * shift)[sl]
        return float(((z - z0)[sl] * s).sum() / max((shift[sl] * s).sum(), 1e-9))

    def collateral(z, z0):
        return float(np.linalg.norm((z - z0) * (w_style == 0)) / math.sqrt(DIM))

    def level(y, i):
        rms = 20 * math.log10(max(np.sqrt((y ** 2).mean()), 1e-9))
        y = y * 10 ** ((OWN_RMS[i] - rms) / 20)
        pk = np.abs(y).max()
        return (y / pk * 0.97 if pk > 0.97 else y).astype(np.float32)

    LIB = _lib()
    MEL, DCT, BIN_HZ, N_FFT = g["MEL"], g["DCT"], g["BIN_HZ"], g["N_FFT"]

    def mel_curve(d):
        d = d.copy()
        d[0] = 0.0
        return np.clip((DCT.T @ d) @ (MEL / np.maximum(MEL.sum(0, keepdims=True), 1e-9)), -18, 18)

    SHIFT_CURVE = mel_curve(shift[NC:NC + NM] * MF_STD * AMOUNT)

    def apply_eq(x, curve_db):
        hop, nf = 512, N_FFT
        win = np.hanning(nf).astype(np.float32)
        gg = 10 ** (np.interp(np.fft.rfftfreq(nf, 1 / SR), BIN_HZ, curve_db) / 20)
        xp = np.concatenate([np.zeros((nf // 2, 2), np.float32), x, np.zeros((nf, 2), np.float32)])
        out = np.zeros_like(xp)
        norm = np.zeros(len(xp), np.float32)
        for s in range(0, len(xp) - nf + 1, hop):
            out[s:s + nf] += np.fft.irfft(np.fft.rfft(xp[s:s + nf] * win[:, None], axis=0) * gg[:, None], n=nf, axis=0) * win[:, None]
            norm[s:s + nf] += win ** 2
        return (out / np.maximum(norm, 1e-6)[:, None])[nf // 2:nf // 2 + len(x)]

    def apply_chain(i, names, s, extra_curve=None, eq=0.0):
        count["renders"] += 1
        y = X[i]
        if eq > 0 or extra_curve is not None:
            y = apply_eq(y, SHIFT_CURVE * eq + (0 if extra_curve is None else extra_curve))
        y = y.T.astype(np.float32)
        for name, v in zip(names, s):
            if v > 0.01:
                y = LIB[name](y, float(np.clip(v, 0, 1)))
        y = y.T
        y = y[: len(X[i])] if len(y) >= len(X[i]) else np.pad(y, ((0, len(X[i]) - len(y)), (0, 0)))
        return level(y, i)

    # 3. probe
    names_all = list(LIB) + ["mfcc eq"]
    jobs = [(nm, s, i) for nm in names_all for s in (0.5, 1.0) for i in range(N)]

    def probe_job(j):
        nm, s, i = j
        return apply_chain(i, [], [], eq=s * 1.0) if nm == "mfcc eq" else apply_chain(i, [nm], [s])

    zs = analyse(list(pool.map(probe_job, jobs)))
    none = analyse([level(X[i].copy(), i) for i in range(N)])
    Z0 = np.array([z[0] for z in none])

    def obj(z, i):
        return (1.0 - achieved(z, Z0[i])) ** 2 + PROTECT * collateral(z, Z0[i]) ** 2 / 0.16

    probes: Dict[Any, List] = {}
    for (nm, s, i), z in zip(jobs, zs):
        probes.setdefault((nm, s), []).append(achieved(z[0], Z0[i]))
    table = [{"process": nm, "strength": s, "along": float(np.mean(a)), "agree": float((np.array(a) > 0.02).mean())}
             for (nm, s), a in probes.items()]
    table.sort(key=lambda o: -o["along"])
    best: Dict[str, Any] = {}
    for o in table:
        best.setdefault(o["process"], o)
    chosen = [nm for nm, o in sorted(best.items(), key=lambda kv: -kv[1]["along"])
              if o["along"] >= 0.03 and o["agree"] >= 0.5 and nm != "mfcc eq"][:5]
    if not chosen:
        chosen = [nm for nm, o in sorted(best.items(), key=lambda kv: -kv[1]["along"]) if o["along"] > 0 and nm != "mfcc eq"][:2]
    chosen = [nm for nm in LIB if nm in chosen]
    use_eq = best["mfcc eq"]["along"] > 0.02
    start = np.array([best[nm]["strength"] * 0.8 for nm in chosen] + ([0.8] if use_eq else []))
    NK = len(start)

    def run(i, u, extra=None):
        return apply_chain(i, chosen, u[:len(chosen)], extra, eq=(u[-1] * 1.5 if use_eq else 0.0))

    def renders(js):
        return list(pool.map(lambda j: run(*j), js))

    if NK == 0:
        outs = [level(X[i].copy(), i) for i in range(N)]
        return {"outputs": {"shared": outs, "fitted": outs},
                "info": {"chain": {}, "families": [], "counts": count, "seconds_total": round(time.time() - T0, 2)}}

    # 4. fit: shared, then each sound, then colour
    es = _CMA(NK, POP, start, 0.25, 1)
    for _ in range(SHARED_GENS):
        U = es.ask()
        zz = analyse(renders([(i, u) for u in U for i in range(N)]))
        es.tell(np.array([obj(z[0], k % N) for k, z in enumerate(zz)]).reshape(len(U), N).mean(1))
    u_shared = es.best[1]
    runs_ = [_CMA(NK, POP, u_shared, 0.2, 100 + i) for i in range(N)]
    for _ in range(GENS):
        asks = [r.ask() for r in runs_]
        zz = analyse(renders([(i, u) for i in range(N) for u in asks[i]]))
        L = np.array([obj(z[0], k // POP) for k, z in enumerate(zz)]).reshape(N, POP)
        for i, r in enumerate(runs_):
            r.tell(L[i])
    u_each = [r.best[1] for r in runs_]
    extra: List[Any] = [None] * N
    bz = analyse(renders([(i, u_each[i]) for i in range(N)]))
    for _ in range(2):
        cand = [(extra[i] if extra[i] is not None else 0) + 0.8 * mel_curve((goals[i][NC:NC + NM] - bz[i][0][NC:NC + NM]) * MF_STD) for i in range(N)]
        zc = analyse(renders([(i, u_each[i], cand[i]) for i in range(N)]))
        for i in range(N):
            if obj(zc[i][0], i) < obj(bz[i][0], i):
                extra[i], bz[i] = cand[i], zc[i]
    shared = renders([(i, u_shared) for i in range(N)])
    fitted = renders([(i, u_each[i], extra[i]) for i in range(N)])
    knobs = chosen + (["mfcc eq"] if use_eq else [])
    fams = []
    for k in knobs:
        if FAMILY.get(k, k) not in fams:
            fams.append(FAMILY.get(k, k))
    return {"outputs": {"shared": shared, "fitted": fitted},
            "info": {"chain": dict(zip(knobs, map(float, u_shared))), "families": fams, "part_auc": auc,
                     "counts": count, "seconds_style": round(t_style, 2), "seconds_total": round(time.time() - T0, 2)}}
