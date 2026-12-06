"""The ground-truth bench for style copying and prompt sound design.

A hidden chain of effects (written with audio_treat, never the methods' own tools) is the right answer:
- style cases: the chain on 5 clean database sounds (each with its settings a little jittered, as a pack
  made by one hand) gives the references; the right answer for each of 12 other clean sounds (the
  targets) is the same chain on it;
- prompt cases: the same archetype chains, but the method gets the words (a written profile) instead of
  references.
Each output is scored against its right answer, as the share of the way from the dry target to the right
answer it went ("gap closed": 1 = there, 0 = no closer than dry, negative = further), on measures the
methods do not use: the log-mel spectrogram frame by frame, the long-term colour, the level envelope, and
the Fx-Encoder++ distance. Comparing with the truth is only possible here, at development time.

    python -m bach_mcp.audio_processing.style.bench run [--quick] [--methods dry,oracle,eq,profile,...]
           [--out DIR] [--listen 6] [--no-fx]
    python -m bach_mcp.audio_processing.style.bench report DIR
    python -m bach_mcp.audio_processing.style.bench write FILE [--model haiku]    (a model writes the profiles)
    ... run --specs haiku=FILE                                                    (and they are scored)
    python -m bach_mcp.audio_processing.style.bench try "a phone call" a.wav b.wav   (to listen to)
    python -m bach_mcp.audio_processing.style.bench try "a phone call" --find "a voice speaking"
"""
from __future__ import annotations

import copy
import json
import math
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Dict, List, Optional, Sequence

import numpy as np

from . import DATA, ROOT
from . import atlas as A
from . import effects as E
from . import profile as P

SR = A.SR
N_TARGETS, N_REFS = 12, 5
LEVEL = 10 ** (A.LEVEL_DB / 20)
OUT_DEFAULT = os.path.join(ROOT, "playground", "renders", "style-bench-" + time.strftime("%Y-%m-%d"))

# Folders of the database with sounds as recorded or synthesised (not already treated packs).
CLEAN_FOLDERS = ["piano-samples/", "eliott-delafosse/metal/", "eliott-delafosse/wood/", "eliott-delafosse/glass/",
                 "eliott-delafosse/impacts/", "eliott-delafosse/click/", "viola/", "mouth-sounds-agustin/", "asmr/",
                 "fiminco-factory/", "garbage-room/", "online/footsteps/", "online/hits/", "synth-drums/BASSDRUM/",
                 "synth-drums/SNARE/", "synth-drums/HIHAT/", "glitchs_with_friends_1/Foley/",
                 "glitch_with_friends_2/Foley and Recorded/", "complex-attacks/"]

# The archetypes: one chain each, used as a style case (with references) and as a prompt case (with words).
ARCHETYPES: Dict[str, List[list]] = {
    "phone":      [["highpass", {"hz": 420, "q": 0.8}], ["lowpass", {"hz": 3200, "q": 0.8}],
                   ["compress", {"threshold_db": -30, "ratio": 4}], ["distort", {"drive_db": 10, "kind": "soft"}], ["mono", {}]],
    "hall":       [["lowpass", {"hz": 6000}], ["room", {"decay_ms": 3200, "size": 0.9, "damping": 0.6, "predelay_ms": 40, "wet": 0.75}]],
    "cassette":   [["lowshelf", {"hz": 120, "gain_db": 3}], ["lowpass", {"hz": 7000, "q": 0.5}],
                   ["compress", {"threshold_db": -25, "ratio": 3}], ["distort", {"drive_db": 8, "kind": "tube"}], ["hiss", {"level_db": -42}]],
    "eightbit":   [["crush", {"bits": 5, "rate_hz": 8000}]],
    "slammed":    [["transients", {"attack_db": 6, "sustain_db": 0}], ["compress", {"threshold_db": -35, "ratio": 10, "attack_ms": 3, "release_ms": 80}],
                   ["distort", {"drive_db": 18, "kind": "tube"}]],
    "underwater": [["lowpass", {"hz": 500, "q": 1.5}], ["tremolo", {"hz": 1.5, "depth": 0.3}],
                   ["room", {"decay_ms": 900, "size": 0.4, "wet": 0.4}]],
    "radio":      [["bandpass", {"low": 600, "high": 2800}], ["compress", {"threshold_db": -30, "ratio": 6}],
                   ["distort", {"drive_db": 14, "kind": "hard"}], ["hiss", {"level_db": -38}], ["mono", {}]],
    "tight":      [["highpass", {"hz": 70}], ["highshelf", {"hz": 6000, "gain_db": 5}],
                   ["transients", {"attack_db": 8, "sustain_db": -6}], ["gate", {"threshold_db": -35, "release_ms": 40}]],
    "dark":       [["lowshelf", {"hz": 200, "gain_db": 4}], ["highshelf", {"hz": 2500, "gain_db": -10}], ["distort", {"drive_db": 6, "kind": "soft"}]],
    "bright":     [["highpass", {"hz": 180}], ["highshelf", {"hz": 5000, "gain_db": 9}],
                   ["transients", {"attack_db": 5, "sustain_db": 0}], ["compress", {"threshold_db": -24, "ratio": 3, "attack_ms": 1}]],
    "metallic":   [["resonate", {"hz": [523, 1310, 2093, 3520], "decay_ms": 1500, "mix": 0.6}], ["ring", {"carrier": 330, "mix": 0.3}]],
    "slapback":   [["highpass", {"hz": 150}], ["lowpass", {"hz": 6000}], ["delay", {"ms": 110, "feedback": 0.15, "mix": 0.45}]],
    "tremolo":    [["tremolo", {"hz": 6, "depth": 0.8}]],
    "blown":      [["highpass", {"hz": 300}], ["distort", {"drive_db": 20, "kind": "fold"}], ["lowpass", {"hz": 4000}]],
}
QUICK = ["phone", "hall", "eightbit", "slammed", "metallic", "tremolo"]

HIDDEN_ORDER = ["highpass", "lowpass", "bandpass", "lowshelf", "highshelf", "peak", "pitch", "transients", "gate",
                "compress", "distort", "crush", "mp3", "tremolo", "ring", "resonate", "delay", "room", "hiss", "mono", "width"]


def random_chain(rng: np.random.Generator) -> List[list]:
    """2 to 4 effects of different kinds, settings drawn so that each is heard."""
    lu = lambda a, b: float(math.exp(rng.uniform(math.log(a), math.log(b))))   # noqa: E731
    sign = lambda: float(rng.choice([-1, 1]))                                    # noqa: E731
    makers = {
        "filter":     lambda: rng.choice([["lowpass", {"hz": lu(1500, 9000), "q": float(rng.uniform(0.7, 1.5))}],
                                          ["highpass", {"hz": lu(80, 700)}],
                                          ["bandpass", {"low": lu(200, 700), "high": lu(2000, 5000)}]]),
        "shelf":      lambda: rng.choice([["highshelf", {"hz": lu(3000, 8000), "gain_db": sign() * rng.uniform(4, 10)}],
                                          ["lowshelf", {"hz": lu(100, 300), "gain_db": sign() * rng.uniform(3, 8)}]]),
        "peak":       lambda: ["peak", {"hz": lu(300, 5000), "gain_db": sign() * rng.uniform(4, 9), "q": float(rng.uniform(1, 4))}],
        "compress":   lambda: ["compress", {"threshold_db": float(rng.uniform(-40, -20)), "ratio": float(rng.uniform(3, 12)),
                                            "attack_ms": lu(0.5, 20), "release_ms": lu(50, 300)}],
        "distort":    lambda: ["distort", {"drive_db": float(rng.uniform(6, 24)), "kind": str(rng.choice(["soft", "hard", "tube", "fold"]))}],
        "crush":      lambda: ["crush", {"bits": float(rng.uniform(4, 9)), "rate_hz": None if rng.random() < 0.5 else lu(6000, 16000)}],
        "room":       lambda: ["room", {"decay_ms": lu(600, 3500), "size": float(rng.uniform(0.2, 0.9)), "damping": float(rng.uniform(0.3, 0.8)),
                                        "predelay_ms": float(rng.uniform(5, 50)), "wet": float(rng.uniform(0.2, 0.6))}],
        "delay":      lambda: ["delay", {"ms": lu(80, 400), "feedback": float(rng.uniform(0.1, 0.5)), "mix": float(rng.uniform(0.2, 0.5))}],
        "tremolo":    lambda: ["tremolo", {"hz": float(rng.uniform(2, 10)), "depth": float(rng.uniform(0.4, 0.9))}],
        "ring":       lambda: ["ring", {"carrier": lu(100, 900), "mix": float(rng.uniform(0.2, 0.6))}],
        "resonate":   lambda: ["resonate", {"hz": sorted(lu(200, 3000) for _ in range(3)), "decay_ms": lu(400, 2000), "mix": float(rng.uniform(0.3, 0.6))}],
        "transients": lambda: ["transients", {"attack_db": float(rng.uniform(-6, 10)), "sustain_db": float(rng.uniform(-6, 4))}],
        "gate":       lambda: ["gate", {"threshold_db": float(rng.uniform(-45, -25)), "release_ms": lu(20, 150)}],
        "hiss":       lambda: ["hiss", {"level_db": float(rng.uniform(-50, -30))}],
        "stereo":     lambda: rng.choice([["mono", {}], ["width", {"amount": float(rng.uniform(1.5, 2.0))}]]),
        "pitch":      lambda: ["pitch", {"cents": sign() * rng.uniform(200, 700)}],
        "mp3":        lambda: ["mp3", {"vbr": float(rng.uniform(6, 9.5))}],
    }
    kinds = [k for k in makers if k != "pitch"] + (["pitch"] if rng.random() < 0.15 else [])
    picked = rng.choice(kinds, size=int(rng.integers(2, 5)), replace=False)
    chain = [list(makers[k]()) for k in picked]
    chain = [[str(k), {pk: (pv.item() if hasattr(pv, "item") else pv) for pk, pv in p.items()}] for k, p in chain]
    return sorted(chain, key=lambda e: HIDDEN_ORDER.index(e[0]))


def jitter(chain: List[list], rng: np.random.Generator, amount: float = 0.12) -> List[list]:
    """The same chain with each setting a little moved (a pack made by one hand, not one preset)."""
    out = copy.deepcopy(chain)
    for _, p in out:
        for k, v in list(p.items()):
            if isinstance(v, bool) or not isinstance(v, (int, float)) or k == "seed":
                continue
            if k.endswith("_db"):
                p[k] = float(v + rng.normal(0, 1.5))
            else:
                p[k] = float(v * math.exp(rng.normal(0, amount)))
                if k in ("mix", "wet", "depth", "size", "damping"):
                    p[k] = float(min(max(p[k], 0.0), 0.95))
                if k == "feedback":
                    p[k] = float(min(p[k], 0.9))
                if k == "vbr":                    # the encoder takes 0 < vbr < 10
                    p[k] = float(min(max(p[k], 0.5), 9.9))
    return out


# ── the sounds ── #

def clean_pool(db: str, say=print) -> List[Dict[str, Any]]:
    """Clean database sounds: in CLEAN_FOLDERS, and measured so: full band, no crushing or clipping, no
    long room, no wobble (the pool of 2026-12-02's cases also asked for silence somewhere: floor <= -60
    when floor still counted the silence around a sound)."""
    where = " AND (" + " OR ".join(["path LIKE ?"] * len(CLEAN_FOLDERS)) + ")"
    rows = A.files(db, where, [f"%/{f}%" for f in CLEAN_FOLDERS])
    for r in rows:
        r["folder"] = next(f for f in CLEAN_FOLDERS if f"/{f}" in r["path"]).rstrip("/")

    def ok(r):
        p = P.profile(A.load_clip(r["path"], r["ms"]), SR)
        return p is not None and p["top"] >= math.log2(8000) and p["bits"] >= 11 and p["clip"] <= -3 \
            and p["decay"] <= math.log2(2500) and p["wobble"] < 3

    with ThreadPoolExecutor(6) as pool:
        keep = list(pool.map(ok, rows))
    out = [r for r, k in zip(rows, keep) if k]
    say(f"clean pool: {len(out)} of {len(rows)} sounds in {len(set(r['folder'] for r in out))} folders")
    return out


def make_cases(pool: List[Dict[str, Any]], seed: int = 5, n_random: int = 16, quick: bool = False) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)
    by_folder: Dict[str, List[Dict[str, Any]]] = {}
    for r in pool:
        by_folder.setdefault(r["folder"], []).append(r)
    folders = sorted(by_folder)
    rng.shuffle(folders)
    targets = []
    for f in folders * 3:                         # round robin: one per folder, then again
        rest = [r for r in by_folder[f] if r not in targets]
        if rest and len(targets) < N_TARGETS:
            targets.append(rest[int(rng.integers(len(rest)))])
    taken = {r["id"] for r in targets}
    refs_pool = {f: [r for r in rs if r["id"] not in taken] for f, rs in by_folder.items()}
    big = sorted(f for f, rs in refs_pool.items() if len(rs) >= N_REFS)

    def pick_refs(mode: str) -> List[Dict[str, Any]]:
        if mode == "kind":                        # one pack: five sounds of one folder
            f = big[int(rng.integers(len(big)))]
            idx = rng.choice(len(refs_pool[f]), N_REFS, replace=False)
            return [refs_pool[f][i] for i in idx]
        fs = rng.choice([f for f in refs_pool if refs_pool[f]], N_REFS, replace=False)
        return [refs_pool[f][int(rng.integers(len(refs_pool[f])))] for f in fs]

    names = QUICK if quick else list(ARCHETYPES)
    chains = [(n, ARCHETYPES[n]) for n in names] + \
             [(f"random{k + 1:02d}", random_chain(rng)) for k in range(2 if quick else n_random)]
    style = []
    for k, (name, chain) in enumerate(chains):
        mode = "kind" if k % 2 == 0 else "mixed"
        style.append({"name": name, "chain": chain, "ref_mode": mode, "refs": pick_refs(mode),
                      "jitter_seed": int(rng.integers(1 << 30))})
    with open(os.path.join(DATA, "prompts.json")) as f:
        specs = json.load(f)
    prompt = [{"name": n, "chain": ARCHETYPES[n], "prompt": specs[n]["prompt"], "spec": specs[n]} for n in names if n in specs]
    return {"seed": seed, "targets": targets, "style": style, "prompt": prompt}


class Sounds:
    """Loaded clips by file id, kept."""

    def __init__(self) -> None:
        self._k: Dict[int, np.ndarray] = {}

    def get(self, row: Dict[str, Any]) -> np.ndarray:
        if row["id"] not in self._k:
            self._k[row["id"]] = A.load_clip(row["path"], row["ms"])
        return self._k[row["id"]]


def materialize(case: Dict[str, Any], targets: List[np.ndarray], sounds: Sounds) -> Dict[str, Any]:
    with ThreadPoolExecutor(6) as pool:
        truth = list(pool.map(lambda x: E.render_chain(x, SR, case["chain"]), targets))
        refs = []
        if case.get("refs"):
            rng = np.random.default_rng(case["jitter_seed"])
            jit = [jitter(case["chain"], rng) for _ in case["refs"]]
            refs = list(pool.map(lambda rj: E.render_chain(sounds.get(rj[0]), SR, rj[1]), zip(case["refs"], jit)))
    return {"truth": truth, "refs": refs}


# ── scoring against the truth ── #

_MEL = None


def _mel():
    global _MEL
    if _MEL is None:
        import librosa
        _MEL = librosa.filters.mel(sr=SR, n_fft=2048, n_mels=64, fmin=30, fmax=16000).astype(np.float32)
    return _MEL


def features(y: np.ndarray) -> Dict[str, np.ndarray]:
    y = E.level_like(y, LEVEL, ceiling=10.0)                       # the same level for everything compared
    win = np.hanning(2048).astype(np.float32)
    pw = np.mean([np.abs(np.fft.rfft(P._frames(y[:, c], 2048, 512) * win, axis=1)) ** 2 for c in range(y.shape[1])], axis=0)
    mel = 10 * np.log10(np.maximum(pw @ _mel().T, 1e-12))
    env = 10 * np.log10(np.maximum(np.mean([np.mean(P._frames(y[:, c], 512, 256) ** 2, axis=1) for c in range(y.shape[1])], axis=0), 1e-12))
    return {"mel": mel, "colour": 10 * np.log10(np.maximum((pw @ _mel().T).mean(0), 1e-12)), "env": env}


def distances(a: Dict[str, np.ndarray], t: Dict[str, np.ndarray]) -> Dict[str, float]:
    top = max(t["mel"].max(), a["mel"].max())
    ma, mt = np.maximum(a["mel"], top - 80), np.maximum(t["mel"], top - 80)
    on = (t["mel"].max(1) > top - 60) | (a["mel"].max(1) > top - 60)
    ctop = max(t["colour"].max(), a["colour"].max())
    con = (t["colour"] > ctop - 70) | (a["colour"] > ctop - 70)
    etop = max(t["env"].max(), a["env"].max())
    ea, et = np.maximum(a["env"], etop - 80), np.maximum(t["env"], etop - 80)
    eon = (a["env"] > etop - 60) | (t["env"] > etop - 60)
    return {"mel": float(np.abs(ma - mt)[on].mean()) if on.any() else 0.0,
            "colour": float(np.abs(np.maximum(a["colour"], ctop - 80) - np.maximum(t["colour"], ctop - 80))[con].mean()),
            "envelope": float(np.abs(ea - et)[eon].mean()) if eon.any() else 0.0}


class Scorer:
    def __init__(self, fx: bool = True) -> None:
        self.fx = None
        if fx:
            import audio_style
            m = audio_style.fx_model()
            self.fx = None if isinstance(m, str) else m

    def embed(self, y: np.ndarray) -> Optional[np.ndarray]:
        if self.fx is None:
            return None
        e = self.fx.embed(y, SR)
        return None if e is None else e / max(float(np.linalg.norm(e)), 1e-12)

    def prepare(self, ys: Sequence[np.ndarray]) -> List[Dict[str, Any]]:
        with ThreadPoolExecutor(6) as pool:
            feats = list(pool.map(features, ys))
        for f, y in zip(feats, ys):
            f["fx"] = self.embed(y)
            f["profile"] = P.profile(y, SR)
        return feats

    def score(self, out: Dict[str, Any], dry: Dict[str, Any], truth: Dict[str, Any], scale: np.ndarray) -> Dict[str, Any]:
        d_out, d_dry = distances(out, truth), distances(dry, truth)
        if out["fx"] is not None and truth["fx"] is not None and dry["fx"] is not None:
            d_out["fx"] = float(1 - out["fx"] @ truth["fx"])
            d_dry["fx"] = float(1 - dry["fx"] @ truth["fx"])
        if out["profile"] is not None and truth["profile"] is not None and dry["profile"] is not None:
            pd = lambda a: float(np.sqrt(np.mean(np.nan_to_num((a.vector() - truth["profile"].vector()) / scale) ** 2)))  # noqa: E731
            d_out["profile"], d_dry["profile"] = pd(out["profile"]), pd(dry["profile"])
        gap = {}
        for k in d_out:
            # a metric the right answer hardly moves from dry says nothing (its ratio explodes); a target
            # made far worse counts as -3 at most, so one cannot outweigh the rest
            floor = {"fx": 0.02, "profile": 0.3}.get(k, 0.3)
            gap[k] = None if d_dry[k] < floor else max(-3.0, 1 - d_out[k] / d_dry[k])
        heard = [gap[k] for k in ("mel", "colour", "envelope", "fx") if gap.get(k) is not None]
        return {"gap": gap, "score": float(np.mean(heard)) if heard else None, "dist": d_out, "dist_dry": d_dry}


# ── methods ── #

class Context:
    def __init__(self, corpus, exclude: Sequence[int]) -> None:
        self.corpus, self.exclude = corpus, exclude
        self._method = None

    def method(self):
        from .transfer import Method
        if self._method is None:
            self._method = Method(corpus=self.corpus, exclude=self.exclude)
        self._method.counts = {k: 0 for k in self._method.counts}
        return self._method


def m_dry(case, data, targets, ctx):
    return {"outputs": {"": list(targets)}, "info": {"families": []}}


def m_oracle(case, data, targets, ctx):
    return {"outputs": {"": list(data["truth"])}, "info": {"families": E.families(case["chain"])}}


def m_eq(case, data, targets, ctx):
    return ctx.method().transfer(data["refs"], targets, "kind", tools=[])


def m_profile(case, data, targets, ctx):
    return ctx.method().transfer(data["refs"], targets, "kind")


def m_profile_norm(case, data, targets, ctx):
    return ctx.method().transfer(data["refs"], targets, "norm")


def m_words(case, data, targets, ctx):
    return ctx.method().follow(case["spec"], targets)


def m_ceiling(case, data, targets, ctx):
    return ctx.method().toward(data["truth"], targets)


def m_probe_fit(case, data, targets, ctx):
    from . import probe_fit
    return probe_fit.transfer(data["refs"], targets, ctx.corpus, ctx.exclude)


STYLE_METHODS: Dict[str, Callable] = {"dry": m_dry, "oracle": m_oracle, "eq": m_eq, "profile": m_profile,
                                      "profile-norm": m_profile_norm, "probe_fit": m_probe_fit, "ceiling": m_ceiling}
PROMPT_METHODS: Dict[str, Callable] = {"dry": m_dry, "oracle": m_oracle, "words": m_words, "ceiling": m_ceiling}


def written(files: Sequence[str], replan: bool = True, leash: Optional[float] = "default") -> Callable:
    """A prompt method whose profiles come from files written by a model (write): {case: spec}; several
    files: the profiles of each case kept where they agree (Method.goals_from_specs). Written processes
    (write --process): the amounts searched again among the named tools (Method.follow), or as written
    (a label ending in @as-written); leash: how far each amount may move (a label ending in @free: no limit)."""
    sets = []
    for path in files:
        with open(path) as f:
            sets.append(json.load(f))

    def method(case, data, targets, ctx):
        specs = [s[case["name"]] for s in sets if case["name"] in s]
        kw = {} if leash == "default" else {"leash": leash}
        return ctx.method().follow(specs if len(specs) > 1 else specs[0], targets, replan=replan, **kw)
    return method


# ── a model writes the profiles from the words (the honest test of reading a goal from words) ── #

def _claude() -> str:
    import shutil
    try:
        from bach_mcp.claude import find_claude_code
        command = find_claude_code()
    except Exception:                                   # noqa: BLE001
        command = shutil.which("claude")
    if not command:
        raise SystemExit("claude (Claude Code) not found")
    return command


def write_one(prompt: str, model: Optional[str] = "haiku", tools: bool = False, command: Optional[str] = None,
              process: bool = False) -> Dict[str, Any]:
    """One prompt given to a fresh Claude Code (claude -p: no tools, none of the user's settings) with
    transfer.writer_prompt() as its system prompt: the profile it writes."""
    import re
    import subprocess
    from .transfer import writer_prompt
    line = [command or _claude(), "-p", "--tools", "", "--setting-sources", "", "--output-format", "json",
            "--system-prompt", writer_prompt(tools, process), f"The prompt: {prompt}"] + (["--model", model] if model else [])
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    done = subprocess.run(line, capture_output=True, text=True, timeout=300, env=env)
    text = json.loads(done.stdout)["result"]
    found = re.search(r"\{.*\}", text, re.S)
    return {"prompt": prompt, **json.loads(found.group(0))}


def write(path: str, model: Optional[str] = None, tools: bool = False, process: bool = False, say=print) -> Dict[str, Any]:
    """Each prompt of data/prompts.json written as a profile by write_one, to `path`, to score with
    run --specs."""
    command = _claude()
    with open(os.path.join(DATA, "prompts.json")) as f:
        prompts = {k: v["prompt"] for k, v in json.load(f).items() if not k.startswith("_")}
    with ThreadPoolExecutor(5) as pool:
        specs = dict(pool.map(lambda kv: (kv[0], write_one(kv[1], model, tools, command, process)), prompts.items()))
    specs["_about"] = f"written by claude -p{' --model ' + model if model else ''} from the words and transfer.writer_prompt(tools={tools}, process={process}), {time.strftime('%Y-%m-%d %H:%M')}"
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as f:
        json.dump(specs, f, indent=1)
    say(f"{len(prompts)} profiles -> {path}")
    return specs


# ── trying it by ear: a prompt, sounds, a folder to listen to ── #

def try_prompt(prompt: str, files: Sequence[str] = (), find: Optional[str] = None, k: int = 6,
               model: Optional[str] = "haiku", seconds: float = A.CLIP_S, out: Optional[str] = None,
               db: Optional[str] = None, process: bool = False, say=print) -> str:
    """The prompt path end to end, for listening: a model writes the profile from `prompt` (write_one),
    the sounds are `files`, or the k database sounds found for the words `find` and chosen for what the
    treatment can make of them (Method.select); each is treated (Method.follow: one chain, then fitted
    per sound). Writes NN-as-found.wav, NN-treated.wav (and NN-one-chain.wav: the chain alone, before the
    per-sound fit), profile.json and what-was-done.txt to a new folder, and returns it."""
    import audio_corpus
    import soundfile as sf
    from .transfer import Method
    if not files and not find:
        raise SystemExit("give sound files, or --find WORDS to take them from the database")
    t0 = time.time()
    say(f"writing the profile for: {prompt} ...")
    spec = write_one(prompt, model, process=process)
    t_write = time.time() - t0
    slug = "".join(c if c.isalnum() else "-" for c in prompt.lower())[:40].strip("-")
    out = out or os.path.join(ROOT, "playground", "renders", f"style-try-{time.strftime('%Y%m%d-%H%M%S')}-{slug}")
    os.makedirs(out, exist_ok=True)
    if files:
        m = Method()
        names = [os.path.basename(f) for f in files]
        clips = [A.load_clip(os.path.abspath(f), sf.info(f).duration * 1000.0, clip_s=seconds) for f in files]
        picks = None
    else:
        m = Method(corpus=audio_corpus.corpus(A.db_path(db)))
        picks = m.select(spec, find, k=k)
        names = [os.path.basename(p["path"]) for p in picks]
        clips = [A.load_clip(p["path"], p["ms"], clip_s=seconds) for p in picks]
    res = m.follow(spec, clips)
    for j, (x, y, z) in enumerate(zip(clips, res["outputs"]["fitted"], res["outputs"]["plan"])):
        _write(os.path.join(out, f"{j + 1:02d}-as-found.wav"), x)
        _write(os.path.join(out, f"{j + 1:02d}-treated.wav"), y)
        _write(os.path.join(out, f"{j + 1:02d}-one-chain.wav"), z)
    with open(os.path.join(out, "profile.json"), "w") as f:
        json.dump(spec, f, indent=1)
    info = res["info"]
    lines = [f"prompt: {prompt}", f"profile written by {model or 'the default model'} in {t_write:.0f} s (profile.json)",
             f"chain for all: {info['chain']}", ""]
    for j, (name, each) in enumerate(zip(names, info["each"])):
        lines.append(f"{j + 1:02d} {name}: {each}" + (f"  (found for '{find}')" if picks else ""))
    lines += ["", f"how far from the profile (0 = there): as found {np.mean(info['loss_dry']):.2f}, treated {np.mean(info['loss_fitted']):.2f}",
              f"treating took {info['seconds_total']:.1f} s"]
    with open(os.path.join(out, "what-was-done.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    say("\n".join(lines))
    say(f"-> {out}")
    return out


# ── running ── #

def _write(path: str, y: np.ndarray) -> None:
    import soundfile as sf
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sf.write(path, np.clip(y, -1, 1), SR, subtype="PCM_16")


def run(out: str, methods: Sequence[str], quick: bool = False, listen: int = 6, listen_targets: int = 3,
        fx: bool = True, db: Optional[str] = None, only: Optional[Sequence[str]] = None, say=print) -> Dict[str, Any]:
    import audio_corpus
    t_start = time.time()
    db = A.db_path(db)
    os.makedirs(out, exist_ok=True)
    cases_file = os.path.join(out, "cases.json")
    if os.path.isfile(cases_file):
        with open(cases_file) as f:
            cases = json.load(f)
        if quick != cases.get("quick", False):
            raise SystemExit(f"{out} holds a {'quick' if cases.get('quick') else 'full'} bench: use another --out")
    else:
        cases = make_cases(clean_pool(db, say), quick=quick)
        cases["quick"] = quick
        with open(cases_file, "w") as f:
            json.dump(cases, f, indent=1)
    sounds = Sounds()
    targets = [sounds.get(r) for r in cases["targets"]]
    exclude = sorted({r["id"] for r in cases["targets"]} | {r["id"] for c in cases["style"] for r in c["refs"]})
    ctx = Context(audio_corpus.corpus(db), exclude)
    scorer = Scorer(fx)
    scale = A.norms()["scale"]
    dry_f = scorer.prepare(targets)
    results_file = os.path.join(out, "results.json")
    results = json.load(open(results_file)) if os.path.isfile(results_file) else {"style": {}, "prompt": {}}
    for kind, registry in (("style", STYLE_METHODS), ("prompt", PROMPT_METHODS)):
        for ci, case in enumerate(cases[kind]):
            if only and case["name"] not in only:
                continue
            todo = [m for m in methods if m in registry]
            if not todo:
                continue
            data = materialize(case, targets, sounds)
            truth_f = scorer.prepare(data["truth"])
            listen_here = ci < listen or kind == "prompt"
            folder = os.path.join(out, "audio", f"{kind}-{case['name']}")
            if listen_here:
                for j in range(min(listen_targets, len(targets))):
                    _write(os.path.join(folder, f"{j + 1:02d}-dry.wav"), targets[j])
                    _write(os.path.join(folder, f"{j + 1:02d}-truth.wav"), data["truth"][j])
                for k, y in enumerate(data["refs"]):
                    _write(os.path.join(folder, "references", f"ref-{k + 1:02d}.wav"), y)
            hidden = E.families(case["chain"])
            for m in todo:
                t0 = time.time()
                try:
                    res = registry[m](case, data, targets, ctx)
                except Exception as exc:  # noqa: BLE001 — one method failing must not stop the bench
                    import traceback
                    say(f"  {kind} {case['name']} {m}: FAILED {type(exc).__name__}: {exc}")
                    traceback.print_exc()
                    continue
                seconds = time.time() - t0
                for variant, outs in res["outputs"].items():
                    label = m if not variant else f"{m}:{variant}"
                    feats = scorer.prepare(outs)
                    per = [scorer.score(feats[j], dry_f[j], truth_f[j], scale) for j in range(len(outs))]
                    scores = [p["score"] for p in per if p["score"] is not None]
                    fams = res["info"].get("families", [])
                    rec = {"score_median": float(np.median(scores)) if scores else None,
                           "score_mean": float(np.mean(scores)) if scores else None,
                           "worse": float(np.mean([s < 0 for s in scores])) if scores else None,
                           "gaps": {k: _nanmean([p["gap"].get(k) for p in per]) for k in ("mel", "colour", "envelope", "fx", "profile")},
                           "per_target": [p["score"] for p in per],
                           "families": fams, "hidden": hidden,
                           "precision": (len(set(fams) & set(hidden)) / len(fams)) if fams else None,
                           "recall": len(set(fams) & set(hidden)) / max(len(hidden), 1),
                           "seconds": round(seconds, 2),
                           "info": _jsonable({k: v for k, v in res["info"].items() if k != "families"})}
                    results[kind].setdefault(case["name"], {})[label] = rec
                    if listen_here and m not in ("dry", "oracle"):
                        for j in range(min(listen_targets, len(outs))):
                            _write(os.path.join(folder, f"{j + 1:02d}-{label.replace(':', '-')}.wav"), outs[j])
                    say(f"  {kind:6s} {case['name']:11s} {label:20s} score {rec['score_median'] if rec['score_median'] is not None else float('nan'):+.2f}"
                        f"  worse {rec['worse'] or 0:.0%}  {seconds:5.1f} s  fams {','.join(fams)}")
            with open(results_file, "w") as f:
                json.dump(results, f, indent=1)
    report(out, say=say)
    say(f"bench done in {time.time() - t_start:.0f} s -> {out}")
    return results


def _nanmean(vs):
    vs = [v for v in vs if v is not None and np.isfinite(v)]
    return float(np.mean(vs)) if vs else None


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    return o


# ── the report ── #

def report(out: str, say=print) -> str:
    with open(os.path.join(out, "results.json")) as f:
        results = json.load(f)
    lines = [f"# Style bench — {os.path.basename(out)}", "",
             "Score = share of the way from the dry target to the right answer (1 = there, 0 = no closer, "
             "below 0 = further; a target counts -3 at most), median over the 12 targets, mean over cases (median case: the middle case). Measured on the log-mel "
             "spectrogram, the long-term colour, the level envelope and Fx-Encoder++ (none of which the "
             "methods use). `worse` = targets that ended further from the answer than dry.", ""]
    for kind in ("style", "prompt"):
        rows = results.get(kind) or {}
        if not rows:
            continue
        labels = sorted({l for r in rows.values() for l in r}, key=lambda l: (l.split(":")[0] not in ("dry", "oracle"), l))
        lines += [f"## {kind} cases ({len(rows)})", "",
                  "| method | score | median case | worse | mel | colour | envelope | fx | profile | family recall | precision | s / case | renders | measures | CLAP |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for l in labels:
            rs = [r[l] for r in rows.values() if l in r]
            f = lambda key: _nanmean([r.get(key) for r in rs])                     # noqa: E731
            g = lambda key: _nanmean([r["gaps"].get(key) for r in rs])             # noqa: E731
            c = lambda key: _nanmean([(r["info"].get("counts") or {}).get(key) for r in rs])  # noqa: E731
            fmt = lambda v, p="{:+.2f}": "–" if v is None else p.format(v)        # noqa: E731
            med = [r.get("score_median") for r in rs if r.get("score_median") is not None]
            lines.append(f"| {l} | {fmt(f('score_median'))} | {fmt(float(np.median(med)) if med else None)} | {fmt(f('worse'), '{:.0%}')} | {fmt(g('mel'))} | {fmt(g('colour'))} | "
                         f"{fmt(g('envelope'))} | {fmt(g('fx'))} | {fmt(g('profile'))} | {fmt(f('recall'), '{:.0%}')} | "
                         f"{fmt(f('precision'), '{:.0%}')} | {fmt(f('seconds'), '{:.1f}')} | {fmt(c('renders'), '{:.0f}')} | "
                         f"{fmt(c('measures'), '{:.0f}')} | {fmt(c('clap'), '{:.0f}')} |")
        lines += ["", f"### per case ({kind})", "", "| case | hidden | " + " | ".join(labels) + " |",
                  "|---|---|" + "---|" * len(labels)]
        for name, r in rows.items():
            hidden = next(iter(r.values()))["hidden"]
            cells = [("–" if r.get(l, {}).get("score_median") is None else f"{r[l]['score_median']:+.2f}") for l in labels]
            lines.append(f"| {name} | {', '.join(hidden)} | " + " | ".join(cells) + " |")
        lines.append("")
    text = "\n".join(lines)
    with open(os.path.join(out, "REPORT.md"), "w") as f:
        f.write(text)
    say(text)
    return text


# ── sound design from the database: choosing for what a sound can become ── #

def compose(out: str, db: Optional[str] = None, k: int = 6, only: Optional[Sequence[str]] = None, say=print) -> Dict[str, Any]:
    """For each request of data/compose.json: the k sounds CLAP finds for its words (today's choice), and
    the k sounds Method.select ranks by what the treatment can make of them; both treated alike
    (Method.follow: plan + fit). No right answer exists here: written as audio to listen to, with the
    method's own profile loss and CLAP's similarity of each result to the whole request (a rough check)."""
    import audio_corpus
    from .transfer import Method
    db = A.db_path(db)
    corpus = audio_corpus.corpus(db)
    with open(os.path.join(DATA, "compose.json")) as f:
        requests = {k_: v for k_, v in json.load(f).items() if not k_.startswith("_")}
    with open(os.path.join(DATA, "prompts.json")) as f:
        specs = json.load(f)
    clap = corpus.clap()
    summary: Dict[str, Any] = {}
    for name, req in requests.items():
        if only and name not in only:
            continue
        spec = specs[req["treatment"]]
        m = Method(corpus=corpus)
        t0 = time.time()
        picks = m.select(spec, req["text"], k=k)
        t_select = time.time() - t0
        counts_select = dict(m.counts)
        by_words = [{"id": int(f), "similarity": round(float(sim), 3)} for f, sim in corpus.files_like(req["text"], k)]
        where = {int(r[0]): (r[1], float(r[2] or 0)) for r in corpus.db.execute("SELECT id, path, duration_ms FROM files")}
        text_vec = clap.embed_text(req["request"])
        entry: Dict[str, Any] = {"request": req["request"], "text": req["text"], "treatment": req["treatment"],
                                 "select_seconds": round(t_select, 2), "select_counts": counts_select}
        for label, chosen in (("words", by_words), ("potential", picks)):
            clips = [A.load_clip(*where[c["id"]]) for c in chosen]
            m.counts = {k_: 0 for k_ in m.counts}
            res = m.follow(spec, clips)
            outs = res["outputs"]["fitted"]
            sims = []
            for j, (c, y) in enumerate(zip(chosen, outs)):
                _write(os.path.join(out, "compose", name, f"{label}-{j + 1:02d}-as-found.wav"), clips[j])
                _write(os.path.join(out, "compose", name, f"{label}-{j + 1:02d}-treated.wav"), y)
                e = clap.embed(y, SR)
                sims.append(None if e is None else round(float(e @ text_vec), 3))
            entry[label] = {"sounds": [{**c, "path": where[c["id"]][0]} for c in chosen],
                            "loss_dry": res["info"]["loss_dry"], "loss_fitted": res["info"]["loss_fitted"],
                            "clap_to_request": sims, "chain": res["info"]["chain"], "seconds": res["info"]["seconds_total"]}
            say(f"  compose {name:13s} {label:9s} loss {np.mean(res['info']['loss_dry']):.2f} -> {np.mean(res['info']['loss_fitted']):.2f}"
                f"  CLAP to request {np.mean([v for v in sims if v is not None]):.3f}  chain {res['info']['chain']}")
        summary[name] = entry
    with open(os.path.join(out, "compose", "compose.json"), "w") as f:
        json.dump(_jsonable(summary), f, indent=1)
    return summary


def main(argv: Sequence[str]) -> None:
    import argparse
    ap = argparse.ArgumentParser(prog="bench")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", default=None)
    r.add_argument("--quick", action="store_true")
    r.add_argument("--methods", default="dry,oracle,eq,profile,profile-norm,words,ceiling")
    r.add_argument("--only", default="", help="case names, comma separated")
    r.add_argument("--listen", type=int, default=6, help="style cases written as audio (all prompt cases are)")
    r.add_argument("--no-fx", action="store_true")
    r.add_argument("--db")
    r.add_argument("--specs", action="append", default=[],
                   help="label=file[,file...]: a prompt method from profiles a model wrote (write); several files are merged")
    rp = sub.add_parser("report")
    rp.add_argument("out")
    sub.add_parser("handbook")
    cp = sub.add_parser("compose")
    cp.add_argument("--out", default=OUT_DEFAULT)
    cp.add_argument("--only", default="")
    cp.add_argument("--db")
    wp = sub.add_parser("write")
    wp.add_argument("path")
    wp.add_argument("--model", default=None)
    wp.add_argument("--tools", action="store_true", help="the handbook with the tool table")
    wp.add_argument("--process", action="store_true", help="the writer names the tools and amounts")
    tp = sub.add_parser("try", help="a prompt and sounds: a folder to listen to")
    tp.add_argument("prompt")
    tp.add_argument("files", nargs="*")
    tp.add_argument("--find", default=None, help="take the sounds from the database: what they are, in words")
    tp.add_argument("-k", type=int, default=6)
    tp.add_argument("--model", default="haiku")
    tp.add_argument("--seconds", type=float, default=A.CLIP_S, help="how much of each sound (from its start)")
    tp.add_argument("--out", default=None)
    tp.add_argument("--db")
    tp.add_argument("--process", action="store_true", help="the writer names the tools and amounts")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        out = a.out or (OUT_DEFAULT + ("-quick" if a.quick else ""))
        methods = [m.strip() for m in a.methods.split(",") if m.strip()]
        for item in a.specs:
            label, files = item.split("=", 1)
            PROMPT_METHODS[label] = written(files.split(","), replan="@as-written" not in label,
                                            leash=None if "@free" in label else "default")
            methods.append(label)
        run(out, methods, quick=a.quick, listen=a.listen,
            fx=not a.no_fx, db=a.db, only=[s for s in a.only.split(",") if s] or None)
    elif a.cmd == "handbook":
        from .transfer import handbook
        print(handbook())
    elif a.cmd == "compose":
        compose(a.out, a.db, only=[x for x in a.only.split(",") if x] or None)
    elif a.cmd == "write":
        write(a.path, a.model, a.tools, a.process)
    elif a.cmd == "try":
        try_prompt(a.prompt, a.files, a.find, a.k, a.model, a.seconds, a.out, a.db, a.process)
    else:
        report(a.out)


if __name__ == "__main__":
    main(sys.argv[1:])
