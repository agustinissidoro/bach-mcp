"""audio_corpus: the sound database (bachmcp.database's file) read from Python (`import audio_corpus`).

    corpus = audio_corpus.corpus()                # the database of bachmcp.toml [audio] (or Corpus(path))
    hits = corpus.find(text="a metal plate struck", level="attack", where={"duration_ms": [200, 2000]}, limit=20)
    s = hits[0].sound(sr)                         # an audio_compose.Sound: the samples, and where they come from

find() speaks the query language of bachmcp.database (query.cpp), with words added:

    text     words: the units that sound most like them (CLAP, the database's own). A unit with its
             own embedding (the database's clap_levels: sections, attacks and layers since core
             0.9.0) is heard itself, centred on its level's mean; one without (a file, a unit too
             short, a database analysed before) by its file's match. Each unit has `similarity`,
             its cosine to the words (-1..1; compare within one search, not between searches).
             With `order` or `near` too: the first `text_files` files, then their units.
    like     samples or a Sound: the files that sound most like it (the same CLAP, sound against
             sound), used as `text` is. With both, the two are summed.
             corpus.timbre(x, sr) gives {"mfcc_mean": ...} of any samples, for `near`: units with
             the timbre of a sound that is not in the database (a layer, a result, the source).
    level    "file", "section", "attack" (a whole attack: from a strong attack to the next), "layer"
             (the file taken apart into its content layers, each the whole length; the column "layer"
             names it), "event", "phase", "grid" (these three only in databases analysed with them),
             or a list of them (default: all). A database offers the levels it has (Corpus.levels).
             A file the analysis never cut into sections (one character all through: most short
             files) is its own section: "section" finds its file unit (its level says "file").
             The instance's database_level (set_scope) keeps every search to its levels: none named,
             those; several named, those among them; only others named, refused (CorpusError).
    kind     "sound" (a sound, not music: the files the tagger hears as Music, loops, wavetables,
             pads, riffs, ranked down by KIND_WEIGHT times that score), "music" (those ranked up), or
             "any". Default: "sound" for a search by words or a sound at the attack (or event) level
             only, a hit that happens once; "any" otherwise. A search without words or a sound
             ranks nothing: there a kind given keeps only (music) or leaves out (sound) the files
             the tagger hears as Music at KIND_MUSIC or more.
    where    {key: condition}, all must hold: a number or a text (equal), [min, max] (None: no bound),
             ["a", "b"] (one of these texts), {"min": .., "max": ..}. Keys: any descriptor,
             start_ms, end_ms, duration_ms, level, parent, file, id, "path" (the file's path
             contains it), "name" (the file's name is it), "tag" (a label or a list: the file's tagger
             gives one of them at least TAG_MIN, or "tag_min"; units of every level). By words, the
             tagger's labels the words name (text_labels) add to each file's match (tag_boost).
    near     {"unit": <id or Unit>, "by": ["mfcc_mean", ...]} units like that one (default by
             mfcc_mean: timbre), or {key: number or [numbers]} units near these values. Each key is
             standardized over the candidates. Each unit has `distance`.
    order    "key" (rising), "-key" (falling), "random" (rng: its chances; none: the run's);
             default: by distance with near, by similarity with text, else as stored
    limit    how many (20)
    per_file at most so many units of one file (None: no bound). With words, the best files have
             many units each: per_file=1 or 2 spreads a search over more files.
    fields   descriptors to bring along ("all": every one); a unit always has id, file, path, name,
             level, parent, start_ms, end_ms, duration_ms, and the keys the query names
    rank     {key: weight} the found units ordered by these descriptors (rank_units): a weight > 0
             wants more, < 0 less, {"near": value, "weight": w} close to a value in the key's own
             unit; "match" is the closeness to the words (default RANK_MATCH when not named). Each
             unit has `rank_score` (0..1). The words still decide what is found; rank, what comes first.

Freesound: the sounds found there (the freesound tool's preview fetches them and analyses them, with the core of
bachmcp.database.mxo, into <playground>/databases/freesound.db, which only Python writes) are one more database:

    fs = audio_corpus.freesound()                 # the same find(), on what was found on Freesound
    audio_corpus.freesound_info(unit)             # its id, name, author, license, url ({} for other sounds)

A unit's descriptors are read as unit["pitch"], unit["streams"] ...; one the unit does not have
(a texture descriptor of a short unit, the pitch of a noise) is None. A file not analysed with the
database's current core has none of the newer descriptors: `where` on them leaves it out.
"""

from __future__ import annotations

import json
import contextlib
import os
import re
import sqlite3
import sys
from collections import OrderedDict
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple, Union

import numpy as np

import audio_ext

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
if PY not in sys.path:
    sys.path.insert(1, PY)   # bach_mcp (listen.py's CLAP, the config's model folders)

LEVELS = ("file", "section", "attack", "event", "layer", "phase", "grid")
BASE = ("id", "file", "level", "parent", "start_ms", "end_ms", "duration_ms")
RANDOM_DRAWS = 50000  # a random search draws so many ids at most (any unit equally) before it reads every match
OWN_CHUNK = 16384     # units' own embeddings are compared so many at a time (float16 kept, float32 compared)
NEAR_KEPT = 3         # near searches whose candidates stay in memory (the same search at each panel move)
# Captions that fit any sound: what they share is taken out of a search's words (files_like)
GENERIC = ("a sound", "a recording", "an audio clip", "a sound effect", "music", "noise", "ambience",
           "an instrument", "a field recording", "a voice", "a texture", "a loop", "a short sound",
           "a long sound", "an electronic sound", "a natural sound")


class CorpusError(Exception):
    pass


class Unit:
    """One unit of the database: a span of a file, with the descriptors asked for."""

    def __init__(self, corpus: "Corpus", row: Dict[str, Any]) -> None:
        self.corpus = corpus
        self.id, self.file, self.level, self.parent = row["id"], row["file"], row["level"], row["parent"]
        self.path, self.name = row["path"], row["name"]
        self.start_ms, self.end_ms = float(row["start_ms"]), float(row["end_ms"])
        self.duration_ms = self.end_ms - self.start_ms
        self.values = {k: v for k, v in row.items() if k not in ("path", "name")}
        self.similarity: Optional[float] = None
        self.distance: Optional[float] = None
        self.style: Optional[float] = None   # its closeness to the style reference (audio_style.Reference.rank)
        self.rank_score: Optional[float] = None   # 0..1 by the search's or the role's rank (rank_units)
        self.role: Optional[str] = None   # the recipe's material role it was taken for (audio_compose.material)
        # set by audio_compose.material: how its sound is prepared (sound() gives it prepared, raw=True as
        # found), the steps once decided, what it is meant to become, and how well it did when tried
        self.prepare: Optional[Dict[str, Any]] = None
        self.preparation: Optional[List[Dict[str, Any]]] = None
        self.becomes: Any = None
        self.potential: Optional[Dict[str, Any]] = None

    def __getitem__(self, key: str) -> Any:
        if key not in self.values and audio_ext.is_measure(key):   # a user's extension's measure: measured now, kept
            self.values[key] = audio_ext.unit_measure(self, key)
        elif key not in self.values and not MADE.match(key):   # a class measure: only once classified
            self.values.update(self.corpus._row(self.id, [key]))
        return self.values.get(key)

    def get(self, key: str, default: Any = None) -> Any:
        value = (self.values.get(key) if key in self.values else self[key]
                 if key in self.corpus.columns or audio_ext.is_measure(key) else None)
        return default if value is None else value

    @property
    def key(self) -> Union[int, str]:
        """The unit across databases: its id in the instance's own database (corpus()), "<database>:<id>"
        in any other ("freesound:12"): what pins, manifests and the panel name it by (unit(key))."""
        return self.id if self.corpus.path == _primary_path() else f"{self.corpus.name}:{self.id}"

    def source(self) -> Dict[str, Any]:
        """Where this sound comes from, for a manifest."""
        reference = os.path.basename(os.path.dirname(os.path.dirname(self.corpus.path))) == "references"   # audio_reference
        return {"unit": self.key, "level": self.level, "path": self.path, "start_ms": self.start_ms, "end_ms": self.end_ms,
                **({"reference": self.corpus.name} if reference else {}), **({"role": self.role} if self.role else {})}

    def samples(self, sr: float = 48000, before_ms: float = 0.0, after_ms: float = 0.0) -> np.ndarray:
        """The unit's samples at sr, (frames, channels), with so much of the file before and after it. A
        layer unit's are its layer's (the core takes the file apart as the database did: database_core.layers)."""
        if self.level == "layer":
            made = layers_of(self.path, self.corpus.settings)
            index, name = self["layer_index"] if "layer_index" in self.corpus.columns else None, self["layer"]
            found = [l for l in made if (l["index"] == index if index is not None else l["name"] == name)]
            if not found:
                raise CorpusError(f"layer {name!r} of {self.path}: the file is not taken apart as when it was "
                                  "analysed (changed since?): reanalyse it")
            whole = found[0]["y"]
            rate = layer_rate(self.path, self.corpus.settings)
            a = int(round(max(0.0, self.start_ms - before_ms) * rate / 1000.0))
            b = min(len(whole), int(round((self.end_ms + after_ms) * rate / 1000.0)))
            x = whole[a:b]
            if int(rate) != int(sr) and len(x):
                import soxr
                x = soxr.resample(x, rate, sr, quality="HQ").astype(np.float32)
            return _stereo(x)
        return read_span(self.path, self.start_ms - before_ms, self.end_ms + after_ms, sr)

    def sound(self, sr: float = 48000, before_ms: float = 0.0, after_ms: float = 0.0, raw: bool = False):
        """The unit as a Sound. A unit material() gave comes prepared (audio_compose.prepare: its
        silence trimmed, its rumble cut, its part ...: the steps are in its history); raw=True, or
        any before_ms / after_ms, gives it as found."""
        import audio_compose
        source = self.source()
        if before_ms or after_ms:
            source["start_ms"], source["end_ms"] = max(0.0, self.start_ms - before_ms), self.end_ms + after_ms
        s = audio_compose.Sound(self.samples(sr, before_ms, after_ms), sr, [source])
        s = _floored(s)
        if raw or before_ms or after_ms or (self.prepare is None and not self.preparation):
            return s
        if self.preparation is None:
            self.preparation = audio_compose.unit_preparation(self, s)
        return audio_compose.apply_preparation(s, self.preparation)

    def sanity(self) -> Optional[Dict[str, Any]]:
        """{"clip": share of the samples in flat tops, "crest": dB, "flags": ["clipped", "squashed"]} of the
        unit as the file has it (sanity_of); None when it cannot be read or is a layer. Kept per unit."""
        return unit_sanity(self)

    def become(self, sr: float = 48000):
        """What the unit was chosen to become (material's becomes: the recipe's treatment, or toward
        its words), from its prepared sound; the prepared sound itself when it was given none."""
        import audio_compose
        return audio_compose.become(self, sr)

    def children(self, level: Optional[str] = None, fields: Union[str, Sequence[str], None] = None) -> List["Unit"]:
        where: Dict[str, Any] = {"parent": self.id}
        return self.corpus.find(level=level, where=where, order="start_ms", limit=100000, fields=fields)

    def __repr__(self) -> str:
        extra = "" if self.similarity is None else f" similarity {self.similarity:.3f}"
        where = "" if self.corpus.path == _primary_path() else f" in {self.corpus.name}"
        extra += "" if self.distance is None else f" distance {self.distance:.3f}"
        return f"<{self.level} {self.id}{where} {self.name} {self.start_ms:.0f}-{self.end_ms:.0f} ms{extra}>"


LOUDNESS_FLOOR = -30.0   # a sound read from the database quieter than this (LUFS) is brought up to it ...
FLOOR_PEAK_DB = -1.0     # ... its peak never over this


def _floored(s):
    """The sound at LOUDNESS_FLOOR at least (a soft Freesound preview made louder at its source), by
    one gain, its peak under FLOOR_PEAK_DB; louder sounds as they are. The gain is in its history."""
    import audio_treat as at
    import audio_compose
    y = s.samples
    if not len(y) or not np.any(y):
        return s
    have = at.loudness(y, s.sr)
    peak = float(np.max(np.abs(y)))
    if not np.isfinite(have) or have >= LOUDNESS_FLOOR or peak <= 0:
        return s
    gain = min(LOUDNESS_FLOOR - have, FLOOR_PEAK_DB - 20.0 * np.log10(peak))
    if gain < 0.1:
        return s
    return audio_compose.Sound((y * 10.0 ** (gain / 20.0)).astype(np.float32), s.sr, s.sources,
                               s.history + [{"op": "gain", "args": {"db": round(float(gain), 1), "why": "loudness floor"}}])


_originals: Dict[str, str] = {}   # Freesound preview path -> its original (set_originals): read instead


def set_originals(originals: Optional[Dict[str, str]]) -> None:
    """Read these files instead of those (the worker sets it when a result is written: each
    Freesound preview a unit comes from, its original). Units keep their own path."""
    _originals.clear()
    _originals.update({os.path.abspath(k): v for k, v in (originals or {}).items()})


LAYER_KINDS = ("harmonic", "percussive", "residual")   # the layers of layer_method hpss
_layer_cache: Dict[tuple, List[Dict[str, Any]]] = {}
LAYER_CACHE = 4   # files whose layers stay in memory

# layer_method nmf (the default): the defaults of its settings, as bachmcp.database's
NMF_DEFAULTS = {"layer_parts": 32, "layer_max": 6, "layer_iterations": 200, "layer_loose_short": 0.45,
                "layer_loose_long": 0.6, "layer_min_share": 0.04, "layer_merge_corr": 0.85,
                "layer_corr_scale": 0.45}
LAYER_TOP_HZ = 16000.0   # the layers are decided from the spectrum under this (resamplers differ above it;
                         # each layer's mask goes on above as at its last bin under it)


def _box(a: np.ndarray, n: int) -> np.ndarray:
    """numpy.convolve(row, ones(n) / n, "same") of every row."""
    if n <= 1:
        return a
    k = np.ones(n) / n
    return np.stack([np.convolve(r, k, mode="same") for r in a])


def _loose(seconds: float, s: Dict[str, Any]) -> float:
    lo, hi = float(s["layer_loose_short"]), float(s["layer_loose_long"])
    f = np.clip((np.log(max(seconds, 1e-3)) - np.log(3.0)) / (np.log(30.0) - np.log(3.0)), 0, 1)
    return float(lo + (hi - lo) * f)


def _nmf_groups(V: np.ndarray, Sc: np.ndarray, freqs: np.ndarray, seconds: float, fps: float,
                s: Dict[str, Any]) -> tuple:
    """layers.cpp's nmf_layers before the masks: (W, H, labels). See split_layers."""
    from scipy.linalg import eigh
    top = int(np.sum(freqs < LAYER_TOP_HZ))
    full_f = V.shape[0]
    V, freqs, Sc = V[:top], freqs[:top], Sc[:, :top]
    F, T = V.shape
    k = int(min(int(s["layer_parts"]), max(4, T // 8)))
    V = V + 1e-10
    # start: each shape a loud frame (spread over the loudest third), the activations its projection
    loud = np.argsort(-V.sum(0), kind="stable")
    picks = loud[np.floor(np.linspace(0, max(1, T // 3), k)).astype(int) % T]
    W = V[:, picks] + 1e-6
    W = W / W.sum(0, keepdims=True)
    H = W.T @ V
    ones_f = np.ones(F)
    for _ in range(int(s["layer_iterations"])):   # KL multiplicative updates, W's columns summing to 1
        R = V / (W @ H + 1e-12)
        H *= (W.T @ R) / (W.sum(0)[:, None] + 1e-12)
        R = V / (W @ H + 1e-12)
        W *= (R @ H.T) / (H.sum(1)[None, :] + 1e-12)
        sums = W.sum(0) + 1e-12
        W /= sums[None, :]
        H *= sums[:, None]
    del ones_f
    # cues of each part
    act = np.log(_box(H, max(1, int(0.1 * fps))) + 1e-6)
    act = (act - act.mean(1, keepdims=True)) / (act.std(1, keepdims=True) + 1e-9)
    harm = 1 - np.exp(np.mean(np.log(W + 1e-12), 0)) / (W.mean(0) + 1e-12)
    cent = np.log2((W * freqs[:, None]).sum(0) / (W.sum(0) + 1e-12) + 20)
    total = W @ H + 1e-12
    pan = np.zeros(k)
    if Sc.shape[0] >= 2:
        L, R2 = np.abs(Sc[0]) ** 2, np.abs(Sc[1]) ** 2
        for j in range(k):
            m = (np.outer(W[:, j], H[j]) / total) ** 2
            el, er = float((m * L).sum()), float((m * R2).sum())
            pan[j] = (el - er) / (el + er + 1e-12)
    flux = np.maximum(np.diff(H, axis=1), 0).sum(1) / (H.sum(1) + 1e-12)
    energy = W.sum(0) * H.sum(1)
    # affinity, spectral clustering; as many layers as Laplacian eigenvalues under loose(seconds)
    corr = np.clip(act @ act.T / act.shape[1], -1, 1)
    lf = np.log(flux + 1e-3)
    d = ((1 - corr) / float(s["layer_corr_scale"])) ** 2 + ((harm[:, None] - harm[None]) / 0.35) ** 2 \
        + ((cent[:, None] - cent[None]) / 3.0) ** 2 + ((pan[:, None] - pan[None]) / 0.5) ** 2 \
        + ((lf[:, None] - lf[None]) / 1.5) ** 2
    A = np.exp(-d)
    np.fill_diagonal(A, 0)
    w = np.sqrt(energy / energy.sum())
    A = A * w[:, None] * w[None]
    deg = A.sum(1) + 1e-12
    vals, vecs = eigh(np.eye(k) - A / np.sqrt(deg[:, None] * deg[None]))
    n = int(min(int(s["layer_max"]), max(1, int((vals < _loose(seconds, s)).sum()))))
    lab = np.zeros(k, dtype=int)
    if n > 1:
        U = vecs[:, :n] / (np.linalg.norm(vecs[:, :n], axis=1, keepdims=True) + 1e-12)
        C = [U[int(np.argmax(energy))]]
        for _ in range(1, n):
            dist = np.min([((U - c) ** 2).sum(1) for c in C], 0)
            C.append(U[int(np.argmax(dist * energy))])
        C = np.array(C)
        for _ in range(50):
            lab = np.argmin(((U[:, None] - C[None]) ** 2).sum(2), 1)
            C = np.array([U[lab == j].mean(0) if np.any(lab == j) else C[j] for j in range(n)])
    # tidy: a layer under layer_min_share of the parts' energy joins the one it moves with most; two
    # layers moving alike (corr > layer_merge_corr) are one
    min_share, merge = float(s["layer_min_share"]), float(s["layer_merge_corr"])
    while True:
        ids = sorted(set(lab.tolist()))
        if len(ids) <= 1:
            lab = np.zeros(k, dtype=int)
            break
        share = {j: energy[lab == j].sum() / energy.sum() for j in ids}
        env = {j: (act[lab == j] * energy[lab == j, None]).sum(0) for j in ids}
        z = {j: (e - e.mean()) / (e.std() + 1e-9) for j, e in env.items()}
        small = min(ids, key=lambda j: share[j])
        best = max((float(z[a] @ z[b] / len(z[a])), a, b) for i, a in enumerate(ids) for b in ids[i + 1:])
        if share[small] < min_share:
            other = max((j for j in ids if j != small), key=lambda j: float(z[small] @ z[j]))
            lab = np.where(lab == small, other, lab)
        elif best[0] > merge:
            lab = np.where(lab == best[2], best[1], lab)
        else:
            break
    _, lab = np.unique(lab, return_inverse=True)
    # a layer under layer_min_share of the sound as heard (after the masks) joins the one it follows most
    while True:
        n = int(lab.max()) + 1
        Vg = np.stack([W[:, lab == j] @ H[lab == j] for j in range(n)])
        masks = Vg ** 2 / ((Vg ** 2).sum(0, keepdims=True) + 1e-12)
        heard = ((masks * V[None]) ** 2).sum((1, 2))
        heard = heard / heard.sum()
        small = int(np.argmin(heard))
        if n == 1 or heard[small] >= min_share:
            if full_f > top:   # above LAYER_TOP_HZ: each layer's mask as at its last bin under it
                masks = np.concatenate([masks, np.repeat(masks[:, top - 1:top], full_f - top, axis=1)], axis=1)
            return W, H, lab, masks
        e = np.log((masks * V[None]).sum(1) + 1e-9)
        e = (e - e.mean(1, keepdims=True)) / (e.std(1, keepdims=True) + 1e-9)
        other = max((j for j in range(n) if j != small), key=lambda j: float(e[small] @ e[j]))
        lab = np.where(lab == small, other, lab)
        _, lab = np.unique(lab, return_inverse=True)


def _layer_words(Wg: np.ndarray, Hg: np.ndarray, freqs: np.ndarray, fps: float) -> str:
    """A layer in a few plain words: register (low / mid / high), kind (tonal / mixed / noisy), movement
    (steady / moving / hits)."""
    c = float((Wg * freqs).sum() / (Wg.sum() + 1e-12))
    reg = "low" if c < 400 else "mid" if c < 2500 else "high"
    flat = float(np.exp(np.mean(np.log(Wg + 1e-12))) / (Wg.mean() + 1e-12))
    kind = "tonal" if flat < 0.15 else "noisy" if flat > 0.4 else "mixed"
    env = _box(Hg[None], max(1, int(0.1 * fps)))[0]
    cv = float(env.std() / (env.mean() + 1e-12))
    peaky = float(np.percentile(env, 99) / (np.median(env) + 1e-12))
    move = "hits" if peaky > 8 else "moving" if cv > 0.5 else "steady"
    return f"{reg} {kind} {move}"


def split_layers(x: np.ndarray, settings: Optional[Dict[str, Any]] = None, sr: float = 48000) -> List[Dict[str, Any]]:
    """x (frames, channels) at the database's rate `sr`, taken apart as its level `layer` is, with its
    settings: a list of {"index" (1: the largest), "name" (its words), "share" (of the energy), "y"},
    largest first; they add up to x. Python's own: bachmcp.database's core (layers.cpp) does the same
    without Python, and the two agree because both follow the database's settings.

    layer_method nmf (the default): the sound's own content layers, as many as it has (1 to layer_max).
    KL-NMF of the mono magnitude into layer_parts parts; the parts grouped by how they move together
    (100 ms activations), how harmonic, their register, their place in stereo, how hit-like; spectral
    clustering, the number of layers = the Laplacian's eigenvalues under 0.45 (3 s or less) .. 0.6 (30 s
    or more); small or alike layers merged; Wiener masks on every channel's STFT.
    layer_method hpss: harmonic, percussive and residual (librosa.decompose.hpss, margin layer_margin)."""
    import librosa
    s = {**NMF_DEFAULTS, **(settings or {})}
    method = str(s.get("layer_method", "nmf"))
    n_fft, hop = int(s.get("n_fft", 2048)), int(s.get("hop", 512))
    x = np.asarray(x, dtype=np.float32)
    x = x[:, None] if x.ndim == 1 else x
    stft = lambda y: librosa.stft(y, n_fft=n_fft, hop_length=hop, pad_mode="constant")   # noqa: E731
    S = stft(x.mean(axis=1))
    Sc = np.stack([stft(x[:, c]) for c in range(x.shape[1])])
    total = float((x.astype(np.float64) ** 2).sum()) + 1e-12
    out: List[Dict[str, Any]] = []
    if method == "hpss":
        mh, mp = librosa.decompose.hpss(np.abs(S), kernel_size=int(s.get("hpss_kernel", 31)),
                                        margin=float(s.get("layer_margin", 2.0)), mask=True)
        h = np.stack([librosa.istft(Sc[c] * mh, hop_length=hop, length=len(x)) for c in range(x.shape[1])], 1)
        p = np.stack([librosa.istft(Sc[c] * mp, hop_length=hop, length=len(x)) for c in range(x.shape[1])], 1)
        made = (("harmonic", h), ("percussive", p), ("residual", x - h - p))
        parts = sum(float((y.astype(np.float64) ** 2).sum()) for _, y in made) + 1e-30   # as the core: of the parts
        for name, y in made:
            out.append({"name": name, "share": float((y.astype(np.float64) ** 2).sum()) / parts, "y": y})
        for i, l in enumerate(out):
            l["index"] = i + 1
        return out
    if method != "nmf":
        raise CorpusError(f"layer_method {method!r}: this bachmcp knows nmf and hpss")
    fps = sr / hop
    freqs = np.arange(n_fft // 2 + 1) * sr / n_fft
    W, H, lab, masks = _nmf_groups(np.abs(S).astype(np.float64), Sc, freqs, len(x) / sr, fps, s)
    freqs = freqs[:W.shape[0]]
    for j in range(int(lab.max()) + 1):
        y = np.stack([librosa.istft(Sc[c] * masks[j], hop_length=hop, length=len(x)) for c in range(x.shape[1])], 1)
        Wg = (W[:, lab == j] * H[lab == j].sum(1)).sum(1)
        Hg = (W[:, lab == j].sum(0)[:, None] * H[lab == j]).sum(0)
        out.append({"name": _layer_words(Wg, Hg, freqs, fps), "share": float((y.astype(np.float64) ** 2).sum()) / total,
                    "y": y.astype(np.float32)})
    out.sort(key=lambda l: -l["share"])
    for i, l in enumerate(out):
        l["index"] = i + 1
    return out


def layer_rate(path: str, settings: Optional[Dict[str, Any]]) -> float:
    """The rate a database analyses (and takes apart) this file at: its rate setting, or the file's own (0)."""
    rate = float((settings or {}).get("rate", 48000) or 0)
    if rate > 0:
        return rate
    import soundfile
    return float(soundfile.info(_originals.get(os.path.abspath(path), path)).samplerate)


def layers_of(path: str, settings: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """The layers of a whole file at the database's rate (split_layers), the last few kept in memory."""
    real = _originals.get(os.path.abspath(path), path)
    st = os.stat(real)
    keys = ("rate", "n_fft", "hop", "hpss_kernel", "layer_margin", "layer_method") + tuple(NMF_DEFAULTS)
    key = (os.path.abspath(real), st.st_size, st.st_mtime, tuple(str((settings or {}).get(k)) for k in keys))
    if key not in _layer_cache:
        rate = layer_rate(path, settings)
        x = read_span(path, 0.0, 1e12, rate)
        while len(_layer_cache) >= LAYER_CACHE:
            _layer_cache.pop(next(iter(_layer_cache)))
        _layer_cache[key] = split_layers(x, settings, rate)
    return _layer_cache[key]


MP3_PREROLL = 2304   # two MP3 frames read and dropped before a span that starts inside the file


def read_span(path: str, start_ms: float, end_ms: float, sr: float) -> np.ndarray:
    """A span of a sound file at sr, float32 (frames, channels)."""
    import soundfile
    path = _originals.get(os.path.abspath(path), path)
    start_ms = max(0.0, float(start_ms))
    try:
        with soundfile.SoundFile(path) as f:
            rate = f.samplerate
            a, b = int(round(start_ms * rate / 1000.0)), min(f.frames, int(round(end_ms * rate / 1000.0)))
            # an MP3 read from inside: the first frame after a seek lacks what the frames before hold (the bit
            # reservoir) and decodes in part; read from MP3_PREROLL samples before and drop them
            pre = min(a, MP3_PREROLL) if str(getattr(f, "format", "")).upper() == "MP3" else 0
            f.seek(min(a - pre, f.frames))
            x = f.read(max(0, b - a + pre), dtype="float32", always_2d=True)[pre:]
    except Exception:  # noqa: BLE001 — a format libsndfile does not read (m4a): librosa's readers
        import librosa
        y, rate = librosa.load(path, sr=None, mono=False, offset=start_ms / 1000.0, duration=max(0.0, end_ms - start_ms) / 1000.0)
        x = np.atleast_2d(y).T.astype(np.float32)
    if sr and int(rate) != int(sr) and len(x):   # sr None: as the file has it
        import soxr
        x = soxr.resample(x, rate, sr, quality="HQ").astype(np.float32)
    return _stereo(x)


def _stereo(x) -> np.ndarray:
    """At most two channels: a file of more (5.1, ambisonic, a 6-mic recording) folded, its
    even channels to the left, its odd ones to the right, at the level of one."""
    x = np.asarray(x, dtype=np.float32)
    if x.ndim == 2 and x.shape[1] > 2:
        x = np.stack([x[:, 0::2].mean(axis=1), x[:, 1::2].mean(axis=1)], axis=1)
    return np.ascontiguousarray(x, dtype=np.float32)


# ── Shared between processes ── #
# The workers of a batch search the same databases with the same words: what that needs (each text's CLAP
# vector, each database's matrices) is made once, kept under SHARED_CACHE, and mapped read-only by every
# process, so 4 workers hold one copy, not 4 (2026-12-08: CLAP loaded in every worker, twice, ~1.6 GB each).

SHARED_CACHE = os.environ.get("BACH_MCP_SHARED_CACHE") or os.path.expanduser("~/Library/Caches/bach-mcp/shared")
TEXT_WAIT_SECONDS = 4.0   # a process without the model waits so long for the one that has it


@contextlib.contextmanager
def _locked(path: str):
    """An exclusive lock between processes on `path` (made when missing)."""
    import fcntl
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _key(text: str) -> str:
    import hashlib
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:20]


def shared_text_vector(model: str, text: str, compute) -> np.ndarray:
    """The CLAP vector of `text` (model's), computed by one process while the others wait, then read by
    all: only that one process loads the model."""
    import time
    folder = os.path.join(SHARED_CACHE, "text", re.sub(r"[^\w.-]", "_", model))
    path = os.path.join(folder, _key(text) + ".npy")
    owner = os.path.join(folder, ".owner")
    try:
        return np.load(path).astype(np.float32)
    except (OSError, ValueError):
        pass
    try:   # another process has the model and is likely making this very text (the same recipe): wait for it
        with open(owner, encoding="utf-8") as f:
            pid = int(f.read().strip() or 0)
        if pid and pid != os.getpid():
            os.kill(pid, 0)
            until = time.monotonic() + TEXT_WAIT_SECONDS
            while time.monotonic() < until:
                if os.path.exists(path):
                    return np.load(path).astype(np.float32)
                time.sleep(0.05)
    except (OSError, ValueError):
        pass
    try:
        with _locked(os.path.join(folder, ".lock")):
            if not os.path.exists(path):
                v = np.asarray(compute(), dtype=np.float32)
                np.save(path + ".tmp.npy", v)
                os.replace(path + ".tmp.npy", path)
                with open(owner + ".tmp", "w", encoding="utf-8") as f:   # this process has the model now
                    f.write(str(os.getpid()))
                os.replace(owner + ".tmp", owner)
                return v
        return np.load(path).astype(np.float32)
    except (OSError, ValueError):
        return np.asarray(compute(), dtype=np.float32)


def shared_arrays(name: str, stamp: str, build) -> Dict[str, np.ndarray]:
    """{key: array} made by build() once for every process (name: what they are; stamp: what they were made
    from: a new stamp makes them again and drops the old ones), mapped read-only."""
    import shutil
    base = _key(name)
    folder = os.path.join(SHARED_CACHE, "arrays", base + "-" + _key(stamp))
    done = os.path.join(folder, "done")

    def mapped() -> Dict[str, np.ndarray]:
        with open(done, encoding="utf-8") as f:
            keys = json.load(f)
        return {k: np.load(os.path.join(folder, f"{i}.npy"), mmap_mode="r") for i, k in enumerate(keys)}
    try:
        return mapped()
    except (OSError, ValueError):
        pass
    try:
        with _locked(os.path.join(SHARED_CACHE, "arrays", base + ".lock")):
            if not os.path.exists(done):
                made = build()
                parent = os.path.dirname(folder)
                for old in os.listdir(parent):   # the same arrays from an earlier state of the database
                    if old.startswith(base + "-") and os.path.join(parent, old) != folder:
                        shutil.rmtree(os.path.join(parent, old), ignore_errors=True)
                os.makedirs(folder, exist_ok=True)
                keys = list(made)
                for i, k in enumerate(keys):
                    np.save(os.path.join(folder, f"{i}.npy"), np.ascontiguousarray(made[k]))
                with open(done + ".tmp", "w", encoding="utf-8") as f:
                    json.dump(keys, f)
                os.replace(done + ".tmp", done)
        return mapped()
    except (OSError, ValueError):
        return build()


class Corpus:
    def __init__(self, path: str) -> None:
        if not os.path.isfile(path):
            raise CorpusError(f"no database at {path}")
        self.path = os.path.abspath(path)
        self.inode = os.stat(self.path).st_ino   # corpus(): another file under this name, opened again
        self.name = os.path.splitext(os.path.basename(self.path))[0]   # "freesound": what unit keys say
        # read-write with query_only, not mode=ro: a read-only connection leaves the -wal and -shm files
        # behind (it can't remove them), a read-write one removes them when it is the last
        self.db = sqlite3.connect(f"file:{self.path}?mode=rw", uri=True, check_same_thread=False)
        self.db.execute("PRAGMA query_only = 1")
        self.db.row_factory = sqlite3.Row
        # bachmcp.database's momentary sounds of this database (add_momentary), when Max has some: read
        # as its own sounds, at negative ids (audio_momentary)
        self._momentary = self._attach_momentary()
        self._clap = None          # the loaded CLAP (listen.Clap)
        self._texts: Dict[str, np.ndarray] = {}
        self._generic: Optional[np.ndarray] = None
        self._read()

    def _read(self) -> None:
        """What is read once and kept: the columns, the settings, the files' CLAP space. Read again
        by refresh() when another program (bachmcp.database adding sounds) has written the file."""
        self._version = self.db.execute("PRAGMA data_version").fetchone()[0]
        self.columns = {r["name"]: (r["type"] or "").upper() for r in self.db.execute("PRAGMA table_info(units)")}
        meta = {r["key"]: r["value"] for r in self.db.execute("SELECT key, value FROM meta")}
        self.settings: Dict[str, Any] = json.loads(meta.get("settings", "{}"))
        self.dtype = "<f2" if meta.get("vectors") == "float16" else "<f4"
        # What the database was analysed with tells what can be asked of it: its levels (from the units it
        # has, so an older database with phases or grid still offers them), its models, how its layers
        # were made. Nothing is assumed of the analysis: a database made in Max alone is read the same.
        self.levels: List[str] = [l for l in LEVELS if self.db.execute(
            "SELECT 1 FROM units WHERE level = ? LIMIT 1", (l,)).fetchone()] or ["file"]
        # Only the files whose clap part is the database's (core 0.5.0, table parts): while a new CLAP is
        # half done, the other files' vectors are the old model's, in another space.
        parts = self.db.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'parts'").fetchone()
        self.clap_files = (" AND u.file IN (SELECT file FROM parts WHERE part = 'clap' AND fingerprint = "
                           "(SELECT value FROM meta WHERE key = 'part_clap'))") if parts and meta.get("part_clap") else ""
        self._embeddings = None    # (file ids, unit embeddings of the file units)
        self._own = None           # (size, {level: (unit ids, file ids, vectors, mean)}): units' own embeddings (_unit_space)
        self._own_row: Optional[Dict[int, tuple]] = None   # unit id -> (level, row) in _own
        self._fallback: Dict[tuple, tuple] = {}   # levels -> (unit ids, file ids) of their units without their own
        self._rows: Dict[int, int] = {}   # file id -> its row in _embeddings
        self._raw: Dict[int, Optional[np.ndarray]] = {}   # file id -> its CLAP embedding as stored, normalised
        self._lists: Optional[tuple] = None   # the instance's use/exclude lists as they apply here (_listed)
        self._allowed: Optional[tuple] = None   # (scope, file ids): the files the instance's scope leaves (_allowed_files)
        self._near: "OrderedDict[tuple, tuple]" = OrderedDict()   # near searches' candidates (_near_rows)
        self._ids = tuple(self.db.execute("SELECT min(id), max(id) FROM units").fetchone())   # random draws
        self.__dict__.pop("_mfcc_size", None)
        self.__dict__.pop("_labels", None)
        self._tag_rows = None
        self._uncut_rows: Optional[tuple] = None   # (file unit ids, file ids) of the files with no section (_uncut)

    def refresh(self) -> bool:
        """Read the database again if it was written since (new sounds analysed while the worker
        runs): True when it was. find() and corpus() call it, so a run always sees every sound."""
        momentary = self._momentary_generation()
        if momentary != self._momentary:
            self._momentary = self._attach_momentary()
        elif self.db.execute("PRAGMA data_version").fetchone()[0] == self._version:
            return False
        self._read()
        return True

    def _attach_momentary(self) -> int:
        """The momentary sounds attached as they are now (their generation; -1: none)."""
        try:
            import audio_momentary
            return audio_momentary.attach(self.db, self.path)
        except Exception:   # no shared memory to read: the database alone
            return -1

    def _momentary_generation(self) -> int:
        try:
            import audio_momentary
            return audio_momentary.generation(self.path)
        except Exception:
            return -1

    # ── Reading ── #

    def _value(self, key: str, value: Any) -> Any:
        if isinstance(value, bytes):
            return np.frombuffer(value, dtype=self.dtype).astype(np.float32)
        if key in ("tags",) and isinstance(value, str):
            try:
                return json.loads(value)
            except ValueError:
                return value
        return value

    def _row(self, unit_id: int, keys: Iterable[str]) -> Dict[str, Any]:
        keys = [k for k in keys if k in self.columns]
        if not keys:
            return {}
        row = self.db.execute(f"SELECT {', '.join(_q(k) for k in keys)} FROM units WHERE id = ?", (unit_id,)).fetchone()
        return {} if row is None else {k: self._value(k, row[k]) for k in keys}

    def _fill(self, units: Sequence["Unit"], keys: Iterable[str]) -> None:
        """The descriptors keys read into each of these units of this database, in a few queries."""
        keys = [k for k in keys if k in self.columns]
        units = [u for u in units if u.corpus is self]
        if not keys or not units:
            return
        by_id = {u.id: u for u in units}
        ids = list(by_id)
        for at in range(0, len(ids), 500):
            chunk = ids[at:at + 500]
            sql = (f"SELECT id, {', '.join(_q(k) for k in keys)} FROM units "
                   f"WHERE id IN ({', '.join('?' * len(chunk))})")
            for row in self.db.execute(sql, chunk):
                by_id[row["id"]].values.update({k: self._value(k, row[k]) for k in keys})

    def unit(self, unit_id: int, fields: Union[str, Sequence[str], None] = None) -> Unit:
        found = self._units([int(unit_id)], self._fields(fields, []))
        if not found:
            raise CorpusError(f"no unit {unit_id}")
        return found[0]

    def _fields(self, fields: Union[str, Sequence[str], None], named: Iterable[str]) -> List[str]:
        if fields == "all":
            return list(self.columns)
        wanted = list(BASE) + [k for k in list(fields or []) + list(named) if k not in BASE]
        unknown = [k for k in wanted if k not in self.columns]
        if unknown:
            raise CorpusError(f"no descriptor {', '.join(unknown)} in this database")
        return list(dict.fromkeys(wanted))

    def _units(self, ids: Sequence[int], fields: List[str]) -> List[Unit]:
        out: Dict[int, Unit] = {}
        for at in range(0, len(ids), 500):
            chunk = list(ids[at:at + 500])
            sql = (f"SELECT {', '.join('u.' + _q(k) for k in fields)}, f.path AS path, f.name AS name FROM units u "
                   f"JOIN files f ON f.id = u.file WHERE u.id IN ({', '.join('?' * len(chunk))})")
            for r in self.db.execute(sql, chunk):
                row = {k: self._value(k, r[k]) for k in fields}
                row["path"], row["name"] = r["path"], r["name"]
                out[r["id"]] = Unit(self, row)
        return [out[i] for i in ids if i in out]

    # ── Searching ── #

    def _scope_sql(self, files_only: bool = False) -> Tuple[List[str], List[Any]]:
        """The instance's scope as SQL clauses on f (and u): its soundfile_sources' folders, its use and
        exclude lists. files_only: on the files alone (a unit of the use list: its file; the exclude
        list's units leave their files in)."""
        clauses: List[str] = []
        args: List[Any] = []
        rules = (_scope or {}).get(self.path)
        if rules:  # the instance's soundfile_sources: only these folders, never those
            if rules["in"]:
                inside = [_under(f) for f in rules["in"]]   # a folder, or a file
                clauses.append("(" + " OR ".join(s for s, _ in inside) + ")")
                args += [a for _, a_ in inside for a in a_]
            for folder in rules["out"]:
                s, a = _inside(folder)
                clauses.append(f"NOT {s}")
                args += a
        if _only["paths"] and (os.path.basename(self.path) != FREESOUND_DB or _only.get("everywhere")):   # use_only: never on Freesound's (a layer's: there too)
            inside = [_under(p) if _only["recursive"] else _directly(p) for p in _only["paths"]]
            clauses.append("(" + " OR ".join(sql for sql, _ in inside) + ")")
            args += [a for _, a_ in inside for a in a_]
        use, exclude = self._listed()
        if use is not None:   # the instance's use list: only these units, files and folders
            units, files, paths = use
            either: List[str] = []
            if units:
                ids = ", ".join(map(str, units))
                either.append(f"f.id IN (SELECT file FROM units WHERE id IN ({ids}))" if files_only else f"u.id IN ({ids})")
            if files:
                either.append(f"f.id IN ({', '.join(map(str, files))})")
            for p in paths:
                s, a = _under(p)
                either.append(s)
                args += a
            clauses.append("(" + " OR ".join(either) + ")" if either else "0")
        units, files, paths = exclude   # the exclude list: never these
        if units and not files_only:
            clauses.append(f"u.id NOT IN ({', '.join(map(str, units))})")
        if files:
            clauses.append(f"f.id NOT IN ({', '.join(map(str, files))})")
        for p in paths:
            s, a = _under(p)
            clauses.append(f"NOT {s}")
            args += a
        return clauses, args

    def file_hashes(self, file_ids: Sequence[int]) -> Dict[int, str]:
        """{file id: the hash of its content} (files copied under other names share it); none for a file
        without one."""
        ids = sorted({int(i) for i in file_ids})
        out: Dict[int, str] = {}
        for at in range(0, len(ids), 500):
            part = ids[at:at + 500]
            rows = self.db.execute(f"SELECT id, hash FROM files WHERE id IN ({','.join('?' * len(part))})", part)
            out.update({int(i): str(h) for i, h in rows if h})
        return out

    def analysis(self) -> Dict[str, Any]:
        """What this database offers, from its own analysis: {"levels", "layer_method" (None: no layers),
        "clap", "tagger", "pitch" (model names, or None), "clap_levels", "core"}."""
        s = self.settings
        model = lambda k: None if str(s.get(k, "none")) == "none" else str(s.get(k))   # noqa: E731
        core = self.db.execute("SELECT value FROM meta WHERE key = 'core'").fetchone()
        return {"levels": list(self.levels),
                "layer_method": str(s.get("layer_method", "hpss")) if "layer" in self.levels else None,
                "clap": model("clap") if "clap" in self.columns else None,
                "tagger": model("tagger") if "tags" in self.columns else None,
                "pitch": model("pitch") if "pitch" in self.columns else None,
                "clap_levels": list(s.get("clap_levels", ["file"])), "core": core[0] if core else None}

    def _allowed_files(self) -> Optional[np.ndarray]:
        """The ids of the files the instance's scope leaves in this database (None: every file): a search
        by words or a sound ranks only these, so that its best files are ones it may take."""
        clauses, args = self._scope_sql(files_only=True)
        if not clauses:
            return None
        key = (" AND ".join(clauses), tuple(args), self._version)
        if self._allowed is None or self._allowed[0] != key:
            ids = [r[0] for r in self.db.execute("SELECT f.id FROM files f WHERE f.state = 'ok' AND " + key[0], args)]
            self._allowed = (key, np.array(ids, dtype=np.int64))
        return self._allowed[1]

    def _where(self, level, where: Optional[Dict[str, Any]], by_file: bool = False, kind: Optional[str] = None) -> tuple:
        """The search's SQL (on u, f) and its arguments. by_file: the search names its files (by words):
        SQLite then reads them by file, not every unit of the level. kind ("sound", "music"): only for a
        search that ranks nothing (find's kind)."""
        clauses, args = ["f.state = 'ok'"], []
        scope, scope_args = self._scope_sql()
        clauses += scope
        args += scope_args
        levels = self._asked(level)
        if levels is not None and not levels:   # none of the levels database_level keeps is in this database
            clauses.append("0")
        elif levels is not None:
            named = f"{'+' if by_file else ''}u.level IN ({', '.join('?' * len(levels))})"
            if "section" in levels and "file" not in levels:   # a file never cut is its own section
                named = (f"({named} OR (u.level = 'file' AND NOT EXISTS (SELECT 1 FROM units s "
                         "WHERE s.file = u.file AND s.level = 'section')))")
            clauses.append(named)
            args += levels
        if kind in ("sound", "music") and "tags" in self.columns and self.labels().get("music"):
            # a search that ranks nothing: the kind keeps or leaves out what the tagger hears as Music
            clauses.append(f"{'NOT ' if kind == 'sound' else ''}EXISTS (SELECT 1 FROM units t, json_each(t.tags) j "
                           "WHERE t.file = u.file AND t.level = 'file' AND t.tags IS NOT NULL AND "
                           "json_extract(j.value, '$.label') = ? AND json_extract(j.value, '$.score') >= ?)")
            args += [self.labels()["music"], KIND_MUSIC]
        where = dict(where or {})
        tag_min = float(where.pop("tag_min", TAG_MIN))
        for key, cond in where.items():
            if key == "tag" and "tags" in self.columns:
                # the file's tagger labels (on its file unit), any of them scored tag_min or more: not only
                # its top label, and for units of every level (only file units carry tags)
                labels = [cond] if isinstance(cond, str) else [str(c) for c in cond]
                clauses.append("EXISTS (SELECT 1 FROM units t, json_each(t.tags) j WHERE t.file = u.file AND "
                               "t.level = 'file' AND t.tags IS NOT NULL AND json_extract(j.value, '$.label') IN "
                               f"({', '.join('?' * len(labels))}) AND json_extract(j.value, '$.score') >= ?)")
                args += labels + [tag_min]
                continue
            if key == "path":
                clauses.append(f"f.path{LIKE}")
                args.append(f"%{_esc(str(cond))}%")
                continue
            if key == "name":
                clauses.append("f.name = ?")
                args.append(cond)
                continue
            if key not in self.columns:
                raise CorpusError(f"where: no descriptor {key} in this database")
            col = "u." + _q(key)
            if isinstance(cond, dict):
                cond = [cond.get("min"), cond.get("max")]
            if isinstance(cond, (list, tuple)):
                if cond and all(isinstance(c, str) for c in cond):
                    clauses.append(f"{col} IN ({', '.join('?' * len(cond))})")
                    args += list(cond)
                elif len(cond) == 2:
                    lo, hi = cond
                    if lo is not None:
                        clauses.append(f"{col} >= ?")
                        args.append(lo)
                    if hi is not None:
                        clauses.append(f"{col} <= ?")
                        args.append(hi)
                    if lo is None and hi is None:
                        clauses.append(f"{col} IS NOT NULL")
                else:
                    raise CorpusError(f"where {key}: a range is [min, max]")
            else:
                clauses.append(f"{col} = ?")
                args.append(cond)
        return " AND ".join(clauses), args

    def _listed(self) -> tuple:
        """The instance's use and exclude lists (set_scope) as they apply to this database: (use, exclude),
        each (unit ids, file ids, paths); use is None when there is no use list. A file-level unit is
        its whole file; a "<database>:<id>" of another database, or a bare id when this is not the
        instance's own database, is not here. A use list naming nothing here leaves nothing here."""
        given = (tuple(_lists["use"]), tuple(_lists["exclude"]), self._version, _primary_path())
        if self._lists is None or self._lists[0] != given:
            mine = self.path == given[3]

            def resolve(entries):
                ids, paths = [], []
                for e in entries:
                    if isinstance(e, int) or (isinstance(e, str) and e.isdigit()):
                        if mine:
                            ids.append(int(e))
                    elif isinstance(e, str) and _KEY.match(e):
                        name, _, i = e.rpartition(":")
                        if name == self.name:
                            ids.append(int(i))
                    else:
                        paths.append(str(e))
                units, files = [], []
                for at in range(0, len(ids), 500):
                    chunk = ids[at:at + 500]
                    for r in self.db.execute(f"SELECT id, file, level FROM units WHERE id IN ({', '.join('?' * len(chunk))})", chunk):
                        (files if r["level"] == "file" else units).append(int(r["file"] if r["level"] == "file" else r["id"]))
                return units, files, paths
            use = resolve(given[0]) if given[0] else None
            self._lists = (given, use, resolve(given[1]))
        return self._lists[1], self._lists[2]

    def raw_vector(self, file_id: int) -> Optional[np.ndarray]:
        """A file's CLAP embedding as the database keeps it, normalised (None: it has none): comparable
        with another database's of the same CLAP (similarity_in)."""
        if file_id not in self._raw:
            row = self.db.execute("SELECT u.clap FROM units u WHERE u.file = ? AND u.level = 'file' AND u.clap IS NOT NULL"
                                  + self.clap_files, (int(file_id),)).fetchone() if "clap" in self.columns else None
            v = None if row is None else np.frombuffer(row[0], dtype=self.dtype).astype(np.float32)
            self._raw[file_id] = None if v is None else v / max(float(np.linalg.norm(v)), 1e-12)
        return self._raw[file_id]

    def raw_own_vector(self, unit_id: int) -> Optional[np.ndarray]:
        """A unit's own CLAP embedding as stored, normalised (None: it has none; a file's: raw_vector)."""
        row = self.db.execute("SELECT u.clap FROM units u WHERE u.id = ? AND u.level != 'file' AND u.clap IS NOT NULL"
                              + self.clap_files, (int(unit_id),)).fetchone() if "clap" in self.columns else None
        if row is None:
            return None
        v = np.frombuffer(row[0], dtype=self.dtype).astype(np.float32)
        return v / max(float(np.linalg.norm(v)), 1e-12)

    def clap(self):
        """The database's CLAP (listen.Clap), which gave its files their embeddings."""
        if self._clap is None:
            name = str(self.settings.get("clap", "none"))
            if name in ("", "none"):
                raise CorpusError("this database has no CLAP: no search by words (analysis clap <name> in Max)")
            from bach_mcp.audio_processing import listen
            from bach_mcp.config import AudioConfig
            folder = AudioConfig().model_path(name)
            if not listen.available(folder):
                raise CorpusError(f"the database's CLAP, {name}, is not downloaded (python py/main.py download {name})")
            self._clap = listen.shared("clap", folder)
        return self._clap

    def text_embedding(self, text: str) -> np.ndarray:
        if text not in self._texts:
            model = str(self.settings.get("clap", "none"))
            self._texts[text] = shared_text_vector(model, text, lambda: self.clap().embed_text(text))
        return self._texts[text]

    def sound_embedding(self, sound, sr: Optional[float] = None) -> np.ndarray:
        samples, rate = (sound.samples, sound.sr) if hasattr(sound, "samples") else (np.asarray(sound, dtype=np.float32), sr)
        if rate is None:
            raise CorpusError("like: samples need their rate: find(like=samples, sr=sr), or give a Sound")
        e = self.clap().embed(samples, rate)
        if e is None:
            raise CorpusError("like: the sound is empty")
        return np.asarray(e, dtype=np.float32)

    def timbre(self, x, sr: float, motion: bool = False) -> Dict[str, np.ndarray]:
        """{"mfcc_mean": ...} of any samples (motion=True: "mfcc_std" too), computed as the database computes it (librosa's MFCC at the
        database's settings): for find(near=corpus.timbre(x, sr))."""
        import librosa
        s = self.settings
        rate = float(s.get("rate") or sr)
        a = np.asarray(x.samples if hasattr(x, "samples") else x, dtype=np.float32)
        mono = a.mean(axis=1) if a.ndim == 2 else a
        if int(sr) != int(rate) and len(mono):
            mono = librosa.resample(mono, orig_sr=float(sr), target_sr=rate)
        if len(mono) < 64:
            raise CorpusError("timbre: the sound is too short")
        m = librosa.feature.mfcc(y=mono, sr=rate, n_mfcc=int(s.get("n_mfcc", 20)), n_fft=int(s.get("n_fft", 2048)),
                                 hop_length=int(s.get("hop", 512)), n_mels=int(s.get("n_mels", 128)))
        if not hasattr(self, "_mfcc_size"):   # as many coefficients as the database keeps
            row = self.db.execute("SELECT mfcc_mean FROM units WHERE mfcc_mean IS NOT NULL LIMIT 1").fetchone()
            self._mfcc_size = len(np.frombuffer(row[0], dtype=self.dtype)) if row else m.shape[0]
        out = {"mfcc_mean": m.mean(axis=1)[:self._mfcc_size].astype(np.float32)}
        if motion:   # how the colour moves (audio_classes' timbre): never in a near unless asked
            out["mfcc_std"] = m.std(axis=1)[:self._mfcc_size].astype(np.float32)
        return out

    def _space(self, size: int) -> tuple:
        """(file ids, their embeddings centred and normalised, the mean embedding taken out)."""
        if self._embeddings is None or self._embeddings[1].shape[1] != size:
            ids, rows = [], []
            for r in self.db.execute("SELECT u.file, u.clap FROM units u JOIN files f ON f.id = u.file "
                                     "WHERE u.level = 'file' AND u.clap IS NOT NULL AND f.state = 'ok'" + self.clap_files):
                v = np.frombuffer(r["clap"], dtype=self.dtype)
                if len(v) == size:
                    ids.append(r["file"])
                    rows.append(v)
            if not rows:
                raise CorpusError("no file of this database has an embedding of its CLAP yet (reanalyse it)")
            def build():
                matrix = np.stack(rows).astype(np.float32)
                mean = matrix.mean(axis=0)
                centred = matrix - mean
                centred /= np.maximum(np.linalg.norm(centred, axis=1, keepdims=True), 1e-12)
                return {"ids": np.array(ids), "centred": centred, "mean": mean}
            got = self._shared_arrays(f"files-{size}", build)
            self._embeddings = (got["ids"], got["centred"], got["mean"])
        return self._embeddings

    def _shared_arrays(self, what: str, build) -> Dict[str, np.ndarray]:
        """Arrays made from this database once for every process: saved under the shared cache, then mapped
        read-only, so the workers of a batch read the same memory instead of each holding a copy (2026-12-08)."""
        try:
            st = os.stat(self.path)
            stamp = f"{st.st_mtime_ns}-{st.st_size}-{self.clap_files}"
        except OSError:
            return build()
        return shared_arrays(f"{self.path}|{what}", stamp, build)

    def _embedding_size(self) -> int:
        """The size of the files' CLAP embeddings (the loaded CLAP's, else the first file's; 0: none)."""
        if self._embeddings is not None:
            return int(self._embeddings[1].shape[1])
        if "clap" not in self.columns:
            return 0
        row = self.db.execute("SELECT u.clap FROM units u WHERE u.level = 'file' AND u.clap IS NOT NULL"
                              + self.clap_files + " LIMIT 1").fetchone()
        return len(np.frombuffer(row[0], dtype=self.dtype)) if row else 0

    def vectors(self, file_ids: Iterable[int]) -> Dict[int, np.ndarray]:
        """{file id: its CLAP embedding, centred and normalised as files_like compares them}, for the
        files that have one ({} in a database without CLAP). 1 - a @ b is how far apart two files sound:
        about 1 for any two files of the database, 0 for the same."""
        size = self._embedding_size()
        if not size:
            return {}
        try:
            ids, matrix, _ = self._space(size)
        except CorpusError:
            return {}
        if len(self._rows) != len(ids):
            self._rows = {int(f): i for i, f in enumerate(ids)}
        return {int(f): matrix[self._rows[int(f)]] for f in file_ids if int(f) in self._rows}

    def centred(self, embedding) -> np.ndarray:
        """A sound's CLAP embedding (sound_embedding) as vectors() gives the files': comparable with them."""
        e = np.asarray(embedding, dtype=np.float32)
        _, _, mean = self._space(len(e))
        e = e - mean
        return e / max(float(np.linalg.norm(e)), 1e-12)

    def _unit_space(self, size: int) -> Dict[str, tuple]:
        """{level: (unit ids, file ids, their own CLAP embeddings centred on the level's mean and normalised,
        float16, the level's mean)} of the units other than files that have one (clap_levels: core 0.9.0
        embeds sections and attacks too, before only layers); {} when none has. Centred per level: what all
        attacks share (being short, being struck) is taken out of each, as the files' mean is of files."""
        if self._own is None or self._own[0] != size:
            shared = self._shared_arrays(f"units-{size}", lambda: self._unit_arrays(size))
            levels: Dict[str, tuple] = {}
            for level in sorted({k.split("/", 1)[0] for k in shared}):
                levels[level] = (shared[f"{level}/ids"], shared[f"{level}/files"], shared[f"{level}/out"],
                                 shared[f"{level}/mean"])
            self._own, self._own_row = (size, levels), None
        return self._own[1]

    def _unit_arrays(self, size: int) -> Dict[str, np.ndarray]:
        """_unit_space's arrays, made from the database: {"<level>/ids|files|out|mean": array}."""
        if True:
            levels: Dict[str, tuple] = {}
            if "clap" in self.columns:
                width = size * np.dtype(self.dtype).itemsize
                rows: Dict[str, tuple] = {}
                for uid, fid, level, blob in self.db.execute(
                        "SELECT u.id, u.file, u.level, u.clap FROM units u JOIN files f ON f.id = u.file WHERE "
                        "u.level != 'file' AND u.clap IS NOT NULL AND f.state = 'ok'" + self.clap_files):
                    if len(blob) == width:
                        r = rows.setdefault(level, ([], [], []))
                        r[0].append(uid)
                        r[1].append(fid)
                        r[2].append(blob)
                for level, (ids, files, blobs) in rows.items():
                    raw = np.frombuffer(b"".join(blobs), dtype=self.dtype).reshape(len(ids), size)
                    mean = np.zeros(size, dtype=np.float64)
                    for at in range(0, len(raw), OWN_CHUNK):
                        mean += raw[at:at + OWN_CHUNK].astype(np.float64).sum(axis=0)
                    mean = (mean / len(raw)).astype(np.float32)
                    out = np.empty((len(raw), size), dtype=np.float16)
                    for at in range(0, len(raw), OWN_CHUNK):
                        c = raw[at:at + OWN_CHUNK].astype(np.float32) - mean
                        out[at:at + OWN_CHUNK] = c / np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-12)
                    levels[level] = (np.array(ids, dtype=np.int64), np.array(files, dtype=np.int64), out, mean)
            return {f"{level}/{k}": v for level, got in levels.items()
                    for k, v in zip(("ids", "files", "out", "mean"), got)}

    def own_vector(self, unit_id: int) -> Optional[np.ndarray]:
        """A unit's own CLAP embedding, centred on its level's mean and normalised (as the search compares
        them), or None: a file, a unit too short for one, a database not analysed with its level."""
        size = self._embedding_size()
        if not size:
            return None
        space = self._unit_space(size)
        if self._own_row is None:
            self._own_row = {int(i): (level, k) for level, (ids, _, _, _) in space.items() for k, i in enumerate(ids)}
        at = self._own_row.get(int(unit_id))
        return None if at is None else space[at[0]][2][at[1]].astype(np.float32)

    def _mapped(self, levels: Sequence[str]) -> List[str]:
        """"event" read as "attack" where the database has whole attacks instead (core 0.8.0 on), so that
        recipes written for events go on working."""
        return ["attack" if l == "event" and "event" not in self.levels and "attack" in self.levels else l for l in levels]

    def kept_levels(self) -> Optional[List[str]]:
        """The levels of this database the instance's database_level keeps (set_scope), None: every level.
        Only on the databases of the instance's sources, not on another one read (a reference instance's)."""
        use = _levels["use"]
        if use is None or (_scope is not None and self.path not in _scope):
            return None
        return [l for l in dict.fromkeys(self._mapped(use)) if l in self.levels]

    def _asked(self, level) -> Optional[List[str]]:
        """The levels a search keeps to (None: every one, no clause): those it names ("event" as _mapped),
        within database_level; none named, those database_level keeps. Raises CorpusError for a level this
        database lacks, and when database_level keeps none of those named."""
        kept = self.kept_levels()
        if not level:
            return kept
        levels = self._mapped([level] if isinstance(level, str) else list(level))
        bad = [l for l in levels if l not in self.levels]
        if bad:
            raise CorpusError(f"no level {', '.join(bad)} in {self.name} (it has {' '.join(self.levels)})")
        if kept is None:
            return levels
        inside = [l for l in levels if l in kept]
        if not inside:
            raise CorpusError(f"level {' '.join(levels)}: the user keeps the material to the levels "
                              f"{' '.join(_levels['use'])} (database_level): search those, or name no level")
        return inside

    def _levels_of(self, level) -> List[str]:
        """The levels a search keeps to (_asked), as a list: every one the database has when nothing limits them."""
        asked = self._asked(level)
        return list(self.levels) if asked is None else asked

    def _uncut(self) -> tuple:
        """(file unit ids, file ids) of the files the analysis never cut into sections: each is its own section."""
        if self._uncut_rows is None:
            rows = self.db.execute("SELECT u.id, u.file FROM units u WHERE u.level = 'file' AND NOT EXISTS "
                                   "(SELECT 1 FROM units s WHERE s.file = u.file AND s.level = 'section')").fetchall()
            self._uncut_rows = (np.fromiter((r[0] for r in rows), dtype=np.int64, count=len(rows)),
                                np.fromiter((r[1] for r in rows), dtype=np.int64, count=len(rows)))
        return self._uncut_rows

    def kind_of(self, kind: Optional[str], level=None) -> str:
        """The kind a search asks for (find's kind): given, else "sound" when every level it names is a hit
        that happens once (attack, event), else "any"."""
        if kind is None:
            try:
                levels = self._levels_of(level) if level or self.kept_levels() is not None else []
            except CorpusError:   # find says why
                levels = []
            return "sound" if levels and all(l in ("attack", "event") for l in levels) else "any"
        kind = str(kind).strip().lower()
        if kind not in KINDS:
            raise CorpusError(f"kind {kind!r}: one of {', '.join(KINDS)}")
        return kind

    def kind_shift(self, file_ids: Sequence[int], kind: str) -> np.ndarray:
        """What the kind adds to each file's match: -KIND_WEIGHT x the tagger's Music score for "sound",
        + that for "music", nothing for "any" (or a database with no tagger)."""
        music = self.labels().get("music") if kind in ("sound", "music") else None
        if not music:
            return np.zeros(len(file_ids), dtype=np.float32)
        return (KIND_WEIGHT if kind == "music" else -KIND_WEIGHT) * self._label_scores(file_ids, [music])

    def music_score(self, file_id: int) -> float:
        """How much the tagger hears the file as Music (0..1; 0 with no tagger)."""
        music = self.labels().get("music")
        return float(self._label_scores([int(file_id)], [music])[0]) if music else 0.0

    def top_labels(self, file_id: int, count: int = 2) -> List[tuple]:
        """[(label, score), ...]: the tagger's best labels for a file (the units of every level share them)."""
        row = self._tag_table().get(int(file_id), {})
        return sorted(row.items(), key=lambda kv: -kv[1])[:count]

    def _units_like(self, text, sound, level, terms: Sequence[str], kind: str = "any") -> Optional[tuple]:
        """(unit ids, scores), best first, of every unit of the levels asked for, each by its own CLAP
        embedding where it has one (_unit_space) and by its file's match where it has none (files, units
        too short, a level not embedded): the search by words or a sound at the units themselves, not only
        at their files. The negative prompt, the tagger's labels and the scope as files_like. None: no unit
        of these levels has its own embedding (the search goes by files, as before core 0.9.0)."""
        given = [e for e in (None if text is None or isinstance(text, str) else text, sound) if e is not None]
        size = len(self.text_embedding(text)) if isinstance(text, str) else len(given[0]) if given else 0
        if not size:
            return None
        levels = [l for l in self._levels_of(level) if l in self.levels]
        space = self._unit_space(size)
        own = [l for l in levels if l in space]
        if not own:
            return None
        files = dict(self.files_like(text, 1 << 30, sound=sound, avoid=terms, kind=kind))
        if not files:
            return np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.float32)
        file_ids = np.fromiter(files, dtype=np.int64, count=len(files))
        file_score = np.fromiter(files.values(), dtype=np.float32, count=len(files))
        order = np.argsort(file_ids)
        file_ids, file_score = file_ids[order], file_score[order]
        # the files' own additions, by file: the tagger (boost and penalty) and the kind
        extra = self.tag_boost(file_ids, text) - self.tag_penalty(file_ids, terms) + self.kind_shift(file_ids, kind)
        words = self._words(text) if isinstance(text, str) else None
        negatives = [self._words(t) for t in terms]
        ids_out, scores_out = [], []
        for l in own:
            ids, fids, M, mean = space[l]
            q = np.zeros(size, dtype=np.float32) if words is None else words.copy()
            for e in given:
                a = np.asarray(e, dtype=np.float32) - mean
                q += a / max(float(np.linalg.norm(a)), 1e-12)
            q /= max(float(np.linalg.norm(q)), 1e-12)
            at = np.searchsorted(file_ids, fids)
            known = (at < len(file_ids)) & (file_ids[np.minimum(at, len(file_ids) - 1)] == fids)   # in scope
            score = np.full(len(ids), -np.inf, dtype=np.float32)
            for a in range(0, len(ids), OWN_CHUNK):
                chunk = M[a:a + OWN_CHUNK].astype(np.float32)
                v = chunk @ q
                if negatives:
                    v -= NEGATIVE_WEIGHT * np.maximum(0.0, np.max(np.stack([chunk @ n for n in negatives]), axis=0))
                score[a:a + OWN_CHUNK] = v
            score = np.where(known, score + extra[np.minimum(at, len(file_ids) - 1)], -np.inf)
            ids_out.append(ids)
            scores_out.append(score)
        # the units with none of their own: their file's match
        rest_ids, rest_files = self._without_own(tuple(levels), space)
        if "section" in levels and "file" not in levels:   # a file never cut is its own section
            uncut_ids, uncut_files = self._uncut()
            rest_ids, rest_files = np.concatenate([rest_ids, uncut_ids]), np.concatenate([rest_files, uncut_files])
        at = np.searchsorted(file_ids, rest_files)
        known = (at < len(file_ids)) & (file_ids[np.minimum(at, len(file_ids) - 1)] == rest_files)
        ids_out.append(rest_ids[known])
        scores_out.append(file_score[at[known]])
        ids, scores = np.concatenate(ids_out), np.concatenate(scores_out)
        keep = np.isfinite(scores)
        ids, scores = ids[keep], scores[keep]
        best = np.argsort(-scores, kind="stable")
        return ids[best], scores[best]

    def _without_own(self, levels: tuple, space: Dict[str, tuple]) -> tuple:
        """(unit ids, file ids) of the units of these levels that have no embedding in `space`."""
        if levels not in self._fallback:
            rows = self.db.execute(f"SELECT u.id, u.file FROM units u WHERE u.level IN ({', '.join('?' * len(levels))})",
                                   list(levels)).fetchall()
            ids = np.fromiter((r[0] for r in rows), dtype=np.int64, count=len(rows))
            files = np.fromiter((r[1] for r in rows), dtype=np.int64, count=len(rows))
            embedded = [space[l][0] for l in levels if l in space]
            if embedded:
                keep = ~np.isin(ids, np.concatenate(embedded))
                ids, files = ids[keep], files[keep]
            if len(self._fallback) > 8:
                self._fallback.clear()
            self._fallback[levels] = (ids, files)
        return self._fallback[levels]

    def _words(self, text: str) -> np.ndarray:
        """The words' embedding without what all words said of a sound share (GENERIC's mean)."""
        if self._generic is None:
            self._generic = np.mean([self.text_embedding(t) for t in GENERIC], axis=0).astype(np.float32)
        e = self.text_embedding(text) - self._generic
        return e / max(float(np.linalg.norm(e)), 1e-12)

    def penalty(self, matrix: np.ndarray, terms: Sequence[str]) -> np.ndarray:
        """What the negative prompt takes off each file's score by CLAP: NEGATIVE_WEIGHT times its highest
        match to a term (0 where it matches none), the same centred space as files_like."""
        if not terms:
            return np.zeros(len(matrix), dtype=np.float32)
        near = np.max(np.stack([matrix @ self._words(t) for t in terms]), axis=0)
        return NEGATIVE_WEIGHT * np.maximum(0.0, near)

    def labels(self) -> Dict[str, str]:
        """{lowercased: label} of the tagger's labels the database's files carry (AudioSet: Music, Speech,
        Dog, Echo, Reverberation ...)."""
        if not hasattr(self, "_labels"):
            found: Dict[str, str] = {}
            if "tags" in self.columns:
                for (t,) in self.db.execute("SELECT tags FROM units WHERE level = 'file' AND tags IS NOT NULL"):
                    try:
                        for d in json.loads(t):
                            found.setdefault(str(d["label"]).lower(), str(d["label"]))
                    except (ValueError, TypeError, KeyError):
                        continue
            self._labels = found
        return self._labels

    def term_labels(self, terms: Sequence[str]) -> List[str]:
        """The tagger's labels the negative terms name: the term itself or its singular, or LABEL_ALIASES."""
        known, out = self.labels(), []
        for t in terms:
            low = t.lower().strip()
            for cand in (low, low[:-1] if low.endswith("s") else low, LABEL_ALIASES.get(low, "").lower()):
                if cand and cand in known and known[cand] not in out:
                    out.append(known[cand])
                    break
        return out

    def tag_penalty(self, file_ids: Sequence[int], terms: Sequence[str]) -> np.ndarray:
        """What the negative prompt takes off each file's score by the tagger: NEGATIVE_TAG_WEIGHT times the
        highest score of a label a term names (measured 2026-11-28 at 0.5: the files tagged so leave the
        top at about 5% of the match to the words)."""
        labels = self.term_labels(terms) if terms else []
        return NEGATIVE_TAG_WEIGHT * self._label_scores(file_ids, labels)

    def _tag_table(self) -> Dict[int, Dict[str, float]]:
        """{file id: {label: score}} of the tagger, read once (until the database is written)."""
        if getattr(self, "_tag_rows", None) is None:
            self._tag_rows = {}
            if "tags" in self.columns:
                for f, t in self.db.execute("SELECT file, tags FROM units WHERE level = 'file' AND tags IS NOT NULL"):
                    try:
                        self._tag_rows[int(f)] = {str(d["label"]): float(d["score"]) for d in json.loads(t)}
                    except (ValueError, TypeError, KeyError):
                        continue
        return self._tag_rows

    def _label_scores(self, file_ids: Sequence[int], labels: Sequence[str]) -> np.ndarray:
        """Each file's highest tagger score among these labels (0 where it carries none of them)."""
        out = np.zeros(len(file_ids), dtype=np.float32)
        if not labels:
            return out
        rows = self._tag_table()
        for i, f in enumerate(file_ids):
            row = rows.get(int(f), {})
            out[i] = max(row.get(l, 0.0) for l in labels)
        return out

    def text_labels(self, text: str) -> List[str]:
        """The tagger's labels the words of a search name: a label (or one of its comma-separated names)
        written in the text as a word or phrase, plural or singular ("raindrops" names Raindrop, "a bell"
        Bell), or an animal ending a word ("songbird" Bird, "bullfrog" Frog), or a LABEL_ALIASES word. Words of where the sound is ("in
        the woods") name none; with an animal named, the person's voice labels (Singing, Speech, Music ...)
        are left out ("a bird singing" is a bird), and a label of how it was recorded (Field recording) is
        left out beside any label of what sounds."""
        words = re.findall(r"[a-z]+", str(text).lower())
        # a word after "in", "at" ... within two words says where the sound is ("in the woods"), not what sounds
        placed = {i for i, w in enumerate(words) if any(p in PLACE_WORDS for p in words[max(0, i - 2):i])}
        said = [w for i, w in enumerate(words) if i not in placed]
        forms = set(said) | {w[:-1] for w in said if w.endswith("s") and len(w) > 3}
        joined = " " + " ".join(said) + " "
        out: List[str] = []
        for low, label in self.labels().items():
            for name in (n.strip() for n in low.split(",")):
                if not name:
                    continue
                if (" " in name and f" {name} " in joined) or (" " not in name and name in forms) or (
                        label in ANIMAL_LABELS and " " not in name and len(name) >= 3
                        and any(len(w) >= len(name) + 3 and w.endswith(name) for w in forms)):   # songbird: Bird
                    out.append(label)
                    break
        known = self.labels()
        for w in said:
            for alias in [LABEL_ALIASES.get(w, "")] + list(TEXT_LABEL_ALIASES.get(w, ())):
                if alias and alias.lower() in known and known[alias.lower()] not in out:
                    out.append(known[alias.lower()])
        if any(l in ANIMAL_LABELS for l in out):   # the animal sings, calls, has the voice: not a person
            out = [l for l in out if l not in HUMAN_VOICE_LABELS]
            if "Bird" in out and BIRD_SONG.lower() in known and known[BIRD_SONG.lower()] not in out:
                out.append(known[BIRD_SONG.lower()])
        if any(l not in RECORDING_LABELS for l in out):
            out = [l for l in out if l not in RECORDING_LABELS]
        return out

    def tag_boost(self, file_ids: Sequence[int], text) -> np.ndarray:
        """What the tagger adds to each file's match to the words: TEXT_TAG_WEIGHT times its highest score
        among the labels the words name (text_labels). CLAP's own match is flat (a metal strike and a broken
        cable within a few hundredths); the tagger tells them apart."""
        if not isinstance(text, str) or not text:
            return np.zeros(len(file_ids), dtype=np.float32)
        return TEXT_TAG_WEIGHT * self._label_scores(file_ids, self.text_labels(text))

    def files_like(self, text, limit: int = 200, sound=None, avoid: Sequence[str] = (), scoped: bool = True,
                   kind: str = "any") -> List[tuple]:
        """[(file id, similarity), ...]: the files that sound most like the words (or like an embedding
        of a sound, or both: `sound`), best first. Both sides are centred (the files' mean embedding
        taken out of every file and sound, what any words share taken out of the words): otherwise the
        few files that are near every caption come first, whatever the words. Files whose embedding is
        another CLAP's (a database being reanalysed with a new one) are left out. scoped: only the files
        the instance's scope leaves (its folders, its use and exclude lists), ranked among themselves.
        kind: "sound" or "music" moves the files the tagger hears as Music (kind_shift)."""
        given = [e for e in (None if text is None or isinstance(text, str) else text, sound) if e is not None]
        size = len(self.text_embedding(text)) if isinstance(text, str) else len(given[0]) if given else 0
        if not size:
            return []
        ids, matrix, mean = self._space(size)
        query = np.zeros(size, dtype=np.float32)
        if isinstance(text, str):
            query += self._words(text)
        for e in given:
            a = np.asarray(e, dtype=np.float32) - mean
            query += a / max(float(np.linalg.norm(a)), 1e-12)
        query /= max(float(np.linalg.norm(query)), 1e-12)
        sims = (matrix @ query - self.penalty(matrix, avoid) - self.tag_penalty(ids, avoid) + self.tag_boost(ids, text)
                + self.kind_shift(ids, kind))
        allowed = self._allowed_files() if scoped else None
        if allowed is not None:
            sims = np.where(np.isin(ids, allowed), sims, -np.inf)
        best = np.argsort(-sims)[:limit]
        return [(int(ids[i]), float(sims[i])) for i in best if np.isfinite(sims[i])]

    def find(self, text: Optional[str] = None, level=None, where: Optional[Dict[str, Any]] = None,
             near: Optional[Dict[str, Any]] = None, order: Optional[str] = None, limit: int = 20,
             fields: Union[str, Sequence[str], None] = None, text_files: int = 200, rng=None,
             per_file: Optional[int] = None, like=None, sr: Optional[float] = None, avoid=None,
             kind: Optional[str] = None, rank: Optional[Dict[str, Any]] = None) -> List[Unit]:
        """Units by words (text), by a sound (like), by descriptors (where, near, order). avoid: what not to
        find, terms ("delay, music" or a list), with the instance's negative prompt (set_scope): a
        search by words or by a sound ranks away from them (files_like); other searches ignore them.
        kind: "sound", "music" or "any" (kind_of: "sound" by default for hits searched by words).
        rank: the found units reordered by descriptors (rank_units).
        Every search looks at every unit that matches (near, random: the whole database, not a part)."""
        if rank:
            rank_terms(rank, self.columns)
        found = self._find(text, level, where, near, order, limit, fields, text_files, rng, per_file, like, sr,
                           avoid, kind)
        return rank_units(found, rank) if rank else found

    def _find(self, text, level, where, near, order, limit, fields, text_files, rng, per_file, like, sr,
              avoid, kind) -> List[Unit]:
        self.refresh()
        terms = negative() + _terms(avoid)
        limit, per_file = int(limit), (int(per_file) if per_file else None)

        similarity: Dict[int, float] = {}
        sound = self.sound_embedding(like, sr) if like is not None else None
        words = text if text is not None and (not isinstance(text, str) or text) else None
        ranks = words is not None or sound is not None
        kind = self.kind_of(kind, level) if ranks else (self.kind_of(kind) if kind is not None else "any")
        if ranks and not near and not order and limit > 0:
            # by the units' own embeddings where the database has them: every unit of the levels asked for
            ranked = self._units_like(words, sound, level, terms, kind)
            if ranked is not None:
                clause, args = self._where(level, where, by_file=True)
                named = [k for k in (where or {}) if k in self.columns]
                chosen, score = self._ranked(clause, args, ranked, limit, per_file)
                units = self._units(chosen, self._fields(fields, named))
                for u in units:
                    u.similarity = score[u.id]
                return units
        if words is not None or sound is not None:   # the best files among those the scope leaves
            similarity = dict(self.files_like(words, text_files, sound=sound, avoid=terms, kind=kind))
            if not similarity:
                return []
        if limit <= 0:
            return []
        clause, args = self._where(level, where, by_file=bool(similarity), kind=None if ranks else kind)
        files_in = f" AND u.file IN ({', '.join(str(i) for i in similarity)})" if similarity else ""
        named = [k for k in (where or {}) if k in self.columns]
        base = f"FROM units u JOIN files f ON f.id = u.file WHERE {clause}{files_in}"
        distance: Dict[int, float] = {}

        if near:
            by, target = self._near_target(near)
            named += by
            ids, files, mats = self._near_rows(base, args, by)
            skip = near.get("unit")
            skip = skip.id if isinstance(skip, Unit) else skip
            if skip is not None:
                keep = ids != int(skip)
                ids, files, mats = ids[keep], files[keep], {k: m[keep] for k, m in mats.items()}
            if not len(ids):
                return []
            total = np.zeros(len(ids), dtype=np.float32)
            for k in by:
                m = mats[k].astype(np.float32)
                t = np.atleast_1d(np.asarray(target[k], dtype=np.float32))
                z = (m - t[None, :]) / np.maximum(m.std(axis=0, dtype=np.float64), 1e-9).astype(np.float32)[None, :]
                total += (z * z).mean(axis=1)
            dist = np.sqrt(total / len(by))
            if per_file:
                pick = _spread(np.argsort(dist, kind="stable"), lambda i: files[i], limit, per_file)
            else:
                k = min(limit, len(dist))
                part = np.argpartition(dist, k - 1)[:k] if k < len(dist) else np.arange(len(dist))
                pick = part[np.argsort(dist[part], kind="stable")].tolist()
            chosen = [int(ids[i]) for i in pick]
            distance = {int(ids[i]): float(dist[i]) for i in pick}
        elif order == "random":
            import audio_core   # none given: the run's chances (seed and variation), never unseeded
            chosen = self._random(clause + files_in, args, audio_core.chances(rng), limit, per_file, bool(similarity))
        elif similarity and not order:   # the best files' units first, each file's as stored
            chosen = self._by_similarity(clause, args, similarity, limit, per_file)
        else:
            sort = ""
            if order:
                key = order.lstrip("-")
                if key not in self.columns:
                    raise CorpusError(f"order: no descriptor {key}")
                named.append(key)
                sort = f" ORDER BY u.{_q(key)} IS NULL, u.{_q(key)} {'DESC' if order.startswith('-') else 'ASC'}"
            chosen = self._paged(f"SELECT u.id, u.file {base}{sort}", args, limit, per_file)
        units = self._units(chosen, self._fields(fields, named))
        for u in units:
            if u.file in similarity:
                u.similarity = similarity[u.file]
            if u.id in distance:
                u.distance = distance[u.id]
        return units

    def _near_rows(self, base: str, args: Sequence[Any], by: Sequence[str]) -> tuple:
        """(unit ids, file ids, {key: (n, d) values}) of every unit the search matches that has all of `by`;
        the last NEAR_KEPT searches kept (until the database is written)."""
        key = (base, tuple(args), tuple(by))
        if key in self._near:
            self._near.move_to_end(key)
            return self._near[key]
        rows = self.db.execute(f"SELECT u.id, u.file, {', '.join('u.' + _q(k) for k in by)} {base} AND "
                               f"{' AND '.join('u.' + _q(k) + ' IS NOT NULL' for k in by)}", list(args)).fetchall()
        n = len(rows)
        columns, keep = [], np.ones(n, dtype=bool)
        for j in range(len(by)):
            col = [r[2 + j] for r in rows]
            if n and isinstance(col[0], bytes):   # vectors: those of the usual size (another size: left out)
                sizes = np.fromiter(map(len, col), dtype=np.int64, count=n)
                keep &= sizes == np.bincount(sizes).argmax()
            columns.append(col)
        sel = None if keep.all() else np.flatnonzero(keep)
        count = n if sel is None else len(sel)
        mats: Dict[str, np.ndarray] = {}
        for k, col in zip(by, columns):
            col = col if sel is None else [col[i] for i in sel]
            if count and isinstance(col[0], bytes):
                mats[k] = np.frombuffer(b"".join(col), dtype=self.dtype).reshape(count, -1)
            else:
                mats[k] = np.asarray(col, dtype=np.float64).reshape(count, -1)
        ids = np.fromiter((r[0] for r in rows), dtype=np.int64, count=n)
        files = np.fromiter((r[1] for r in rows), dtype=np.int64, count=n)
        found = (ids, files, mats) if sel is None else (ids[sel], files[sel], mats)
        self._near[key] = found
        while len(self._near) > NEAR_KEPT:
            self._near.popitem(last=False)
        return found

    def _random(self, clause: str, args: Sequence[Any], rng, limit: int, per_file: Optional[int], few: bool) -> List[int]:
        """`limit` unit ids in a random order (rng's), any unit the clause matches as likely as any other:
        ids drawn over the table, those that match kept; when few match, every match read and shuffled."""
        lo, hi = self._ids
        if not few and lo is not None and hi >= lo:
            sql = ("SELECT u.id, u.file FROM json_each(?) AS pick CROSS JOIN units u ON u.id = pick.value "
                   f"JOIN files f ON f.id = u.file WHERE {clause}")
            taken: List[int] = []
            count: Dict[int, int] = {}
            seen: set = set()
            batch, drawn = max(256, 8 * limit), 0
            while drawn < RANDOM_DRAWS:
                n = min(batch, RANDOM_DRAWS - drawn)
                drawn += n
                fresh = [i for i in dict.fromkeys(rng.integers(lo, hi + 1, size=n).tolist()) if i not in seen]
                seen.update(fresh)
                found = dict(self.db.execute(sql, [json.dumps(fresh), *args]).fetchall())
                for i in fresh:
                    f = found.get(i)
                    if f is None or (per_file and count.get(f, 0) >= per_file):
                        continue
                    count[f] = count.get(f, 0) + 1
                    taken.append(i)
                    if len(taken) >= limit:
                        return taken
                rate = len(taken) / drawn   # matches so rare that drawing would take longer than reading them
                if not rate or (limit - len(taken)) / rate > RANDOM_DRAWS - drawn:
                    break
                batch *= 4
        rows = self.db.execute(f"SELECT u.id, u.file FROM units u JOIN files f ON f.id = u.file WHERE {clause}",
                               list(args)).fetchall()
        return [rows[i][0] for i in _spread(rng.permutation(len(rows)), lambda i: rows[i][1], limit, per_file)]

    def _ranked(self, clause: str, args: Sequence[Any], ranked: tuple, limit: int,
                per_file: Optional[int]) -> tuple:
        """([unit id, ...], {unit id: score}): the ranked units (_units_like) the clause matches, best first,
        at most per_file of a file, read a few at a time until there are `limit`."""
        ids, scores = ranked
        taken: List[int] = []
        score: Dict[int, float] = {}
        count: Dict[int, int] = {}
        at, step = 0, max(64, 4 * limit)
        while at < len(ids) and len(taken) < limit:
            chunk = ids[at:at + step].tolist()
            rank = {u: at + i for i, u in enumerate(chunk)}
            at, step = at + step, min(step * 4, 20000)
            rows = self.db.execute(
                "SELECT u.id, u.file FROM json_each(?) AS pick CROSS JOIN units u ON u.id = pick.value "
                f"JOIN files f ON f.id = u.file WHERE {clause}", [json.dumps(chunk), *args]).fetchall()
            rows.sort(key=lambda r: rank[r[0]])
            for i, f in rows:
                if per_file and count.get(f, 0) >= per_file:
                    continue
                count[f] = count.get(f, 0) + 1
                taken.append(i)
                score[i] = float(scores[rank[i]])
                if len(taken) >= limit:
                    break
        return taken, score

    def _by_similarity(self, clause: str, args: Sequence[Any], similarity: Dict[int, float], limit: int,
                       per_file: Optional[int]) -> List[int]:
        """Unit ids of the most similar files first (each file's units as stored), read a few files at a time."""
        ranked = sorted(similarity, key=lambda f: -similarity[f])
        taken: List[int] = []
        count: Dict[int, int] = {}
        at, step = 0, 16
        while at < len(ranked):
            chunk = ranked[at:at + step]
            at, step = at + step, min(step * 2, 512)
            place = {f: i for i, f in enumerate(chunk)}
            rows = self.db.execute(f"SELECT u.id, u.file FROM units u JOIN files f ON f.id = u.file WHERE {clause} "
                                   f"AND u.file IN ({', '.join(map(str, chunk))})", list(args)).fetchall()
            rows.sort(key=lambda r: (place[r[1]], r[0]))
            for i, f in rows:
                if per_file and count.get(f, 0) >= per_file:
                    continue
                count[f] = count.get(f, 0) + 1
                taken.append(i)
                if len(taken) >= limit:
                    return taken
        return taken

    def _paged(self, sql: str, args: Sequence[Any], limit: int, per_file: Optional[int]) -> List[int]:
        """The first `limit` unit ids of (id, file) rows, at most per_file of a file: more rows read until
        there are enough, or there are no more."""
        cap = limit * (50 if per_file else 1)
        while True:
            rows = self.db.execute(f"{sql} LIMIT {cap}", list(args)).fetchall()
            pick = _spread(range(len(rows)), lambda i: rows[i][1], limit, per_file)
            if len(pick) >= limit or len(rows) < cap:
                return [rows[i][0] for i in pick]
            cap *= 4

    def _near_target(self, near: Dict[str, Any]) -> tuple:
        if "unit" in near:
            by = list(near.get("by") or ["mfcc_mean"])
            by = [by] if isinstance(by, str) else by
            ref = near["unit"]
            ref = ref if isinstance(ref, Unit) else self.unit(int(ref))
            target = {k: ref[k] for k in by}
            missing = [k for k in by if target[k] is None]
            if missing:
                raise CorpusError(f"near: unit {ref.id} has no {', '.join(missing)}")
        else:
            by = list(near)
            target = {k: np.asarray(v, dtype=np.float64) for k, v in near.items()}
        unknown = [k for k in by if k not in self.columns]
        if unknown:
            raise CorpusError(f"near: no descriptor {', '.join(unknown)} in this database")
        return by, target

    # ── Paths ──────────────────────────────────────────────────────────── #
    # A chain of real sounds from one character to another, each step a near neighbour of the last.
    # The pool (the two ends' best matches and a random draw of the level) is a graph: each unit joined
    # to its nearest; the path is the shortest way through it, each link costing its distance squared
    # (many small steps beat a few long jumps, as a geodesic on the sounds' own surface, not the
    # straight line through empty space between them). It is then walked at even distances, a unit
    # nearest each point, no file more than per_file times.

    PATH_NEIGHBOURS = (8, 14, 24, 40)   # tried in turn until the two ends are joined

    def _path_ends(self, end, level, where, kind) -> List[Unit]:
        if isinstance(end, Unit):
            return [end]
        if isinstance(end, str):
            found = self.find(text=end, level=level, where=where, limit=60, per_file=2, kind=kind, fields=["mfcc_mean"])
        else:
            found = self.find(like=end, level=level, where=where, limit=60, per_file=2, kind=kind, fields=["mfcc_mean"])
        if not found:
            raise CorpusError(f"route: nothing found for {end if isinstance(end, str) else 'the sound'} "
                              f"at level {level}{' with ' + str(where) if where else ''}")
        return found

    def _path_features(self, units: List[Unit], by: str) -> tuple:
        """(units kept, their features: rows comparable by distance, each part's typical distance 1)."""
        units = [u for u in units if u["mfcc_mean"] is not None]
        if not units:
            raise CorpusError("route: the units found have no timbre (mfcc_mean): reanalyse the database")
        parts = []
        if by in ("timbre", "both"):
            t = np.stack([np.asarray(u["mfcc_mean"], dtype=np.float32)[1:13] for u in units])   # colour, not level
            parts.append((t - t.mean(axis=0)) / (t.std(axis=0) + 1e-9))
        if by in ("sound", "both"):
            own = [self.own_vector(u.id) for u in units]
            have = [v is not None for v in own]
            if by == "sound" or sum(have) >= 0.5 * len(units):
                units = [u for u, h in zip(units, have) if h]
                parts = [p[np.array(have)] for p in parts]
                parts.append(np.stack([v for v in own if v is not None]).astype(np.float32))
            if not units:
                raise CorpusError("route: by 'sound' needs the units' own CLAP (this level has none): by='timbre'")
        scaled = []
        rng = np.random.default_rng(0)
        for p in parts:   # each part's typical distance made 1, so neither outweighs the other
            i, j = rng.integers(len(p), size=(2, min(2000, len(p) * 4)))
            typical = float(np.median(np.linalg.norm(p[i] - p[j], axis=1))) or 1.0
            scaled.append(p / typical)
        return units, np.concatenate(scaled, axis=1)

    def route(self, start, end, steps: int = 8, level="event", where: Optional[Dict[str, Any]] = None,
             by: str = "both", wander: float = 0.0, per_file: int = 1, pool: int = 2000, kind: Optional[str] = None,
             rng=None) -> List[Unit]:
        """steps units leading from start to end by small steps: start and end are words, a Sound, or a
        unit. by: what "near" means: "timbre" (the colour heard), "sound" (the CLAP: what it is), "both"
        (default). wander 0..1: another way each variation, less straight. per_file: at most so many
        steps from one file. Each unit says its .step and .position (0..1 along the way); a list for
        scatter(choose=<a curve>), a sequence of then(), mosaic's sources, morph's ends ..."""
        from scipy.sparse import csr_matrix
        from scipy.sparse.csgraph import dijkstra
        import audio_core
        rng = audio_core.chances(rng)
        steps = max(2, int(steps))
        if by not in ("timbre", "sound", "both"):
            raise CorpusError('path: by "timbre", "sound" or "both"')
        a_ends = self._path_ends(start, level, where, kind)
        b_ends = self._path_ends(end, level, where, kind)
        top = 5 if wander > 0 else 1
        first = a_ends[int(rng.integers(min(top, len(a_ends))))]
        last = next((u for u in b_ends[:top][::-1 if rng.integers(2) else 1] if u.id != first.id), None)
        if last is None:
            raise CorpusError("route: the start and the end are the same unit")
        drawn = self.find(level=level, where=where, order="random", rng=rng, limit=int(pool), fields=["mfcc_mean"])
        seen: Dict[int, Unit] = {}
        for u in [first, last] + a_ends + b_ends + drawn:
            seen.setdefault(u.id, u)
        units, X = self._path_features(list(seen.values()), by)
        ids = [u.id for u in units]
        if first.id not in ids or last.id not in ids:
            raise CorpusError("route: an end has no timbre or CLAP to measure; another end, or by='timbre'")
        s, e = ids.index(first.id), ids.index(last.id)
        n = len(units)
        sq = (X * X).sum(axis=1)
        D = np.sqrt(np.maximum(sq[:, None] + sq[None, :] - 2.0 * (X @ X.T), 0.0)).astype(np.float32)
        np.fill_diagonal(D, np.inf)
        noise = np.exp(float(wander) * rng.normal(size=(n, n))).astype(np.float32) if wander > 0 else None
        if noise is not None:
            noise = np.sqrt(noise * noise.T)   # symmetric
        route = None
        for k in self.PATH_NEIGHBOURS:
            k = min(k, n - 1)
            near = np.argpartition(D, k - 1, axis=1)[:, :k]
            rows = np.repeat(np.arange(n), k)
            cols = near.reshape(-1)
            w = D[rows, cols] ** 2 * (noise[rows, cols] if noise is not None else 1.0)
            G = csr_matrix((np.r_[w, w], (np.r_[rows, cols], np.r_[cols, rows])), shape=(n, n))
            dist, pred = dijkstra(G, directed=False, indices=s, return_predecessors=True)
            if np.isfinite(dist[e]):
                route, node = [e], e
                while node != s:
                    node = int(pred[node])
                    route.append(node)
                route = route[::-1]
                break
        if route is None:
            route = [s, e]   # not joined: the straight way
        np.fill_diagonal(D, 0.0)
        P = X[route]
        legs = np.linalg.norm(np.diff(P, axis=0), axis=1)
        arc = np.concatenate([[0.0], np.cumsum(legs)])
        length = float(arc[-1]) or 1.0
        used_files: Dict[int, int] = {}
        taken: set = set()
        out: List[Unit] = []
        for i in range(steps):
            if i == 0:
                pick = s
            elif i == steps - 1:
                pick = e
            else:
                at = i / (steps - 1) * length
                j = min(int(np.searchsorted(arc, at, side="right")) - 1, len(P) - 2)
                f = (at - arc[j]) / (legs[j] or 1.0)
                point = P[j] + (P[j + 1] - P[j]) * f
                d = np.linalg.norm(X - point, axis=1)
                d[[t for t in taken] + [e]] = np.inf
                for c, u in enumerate(units):
                    if used_files.get(u.file, 0) >= per_file:
                        d[c] = np.inf
                pick = int(np.argmin(d))
                if not np.isfinite(d[pick]):
                    continue
            u = units[pick]
            taken.add(pick)
            used_files[u.file] = used_files.get(u.file, 0) + 1
            u.step, u.position = len(out), round(i / (steps - 1), 4)
            out.append(u)
        for k, u in enumerate(out):
            u.step = k
        return out

    def close(self) -> None:
        self.db.close()


_open: Dict[str, Corpus] = {}
_scope: Optional[Dict[str, Dict[str, List[str]]]] = None  # None: every database, all of it
_playground = ""  # the instance's playground (the scope says it; else BACHMCP_PLAYGROUND): its databases/
FREESOUND_DB = "freesound.db"   # in <playground>/databases/: never the default database
_lists: Dict[str, list] = {"use": [], "exclude": []}   # the instance's use_only units / material_exclude
_place: List[Any] = []   # the instance's use: units and paths every run places (audio_compose.material)
_mix: Dict[str, float] = {}   # the instance's database_mix: {database path: share (-1: none)}, in source order; {}: none
_only: Dict[str, Any] = {"paths": [], "recursive": True}   # the instance's use_only (not on freesound.db)
_only_layers: Dict[str, List[str]] = {}   # use_only_layer: {layer or role: files}, only those for its roles


def only_for(layer: Optional[str], role: Optional[str] = None) -> Optional[List[str]]:
    """The files chosen for a layer (or a role that feeds none) with use_only_layer, None when none were."""
    for key in (layer, role):
        if key and key in _only_layers:
            return list(_only_layers[key])
    return None


@contextlib.contextmanager
def only_paths(paths: Optional[List[str]]):
    """Searches inside it take only these files (in every database, Freesound's too); None: no use_only
    at all (the panel's browsing). The instance's own use_only comes back after."""
    kept = dict(_only)
    _only.update(paths=list(paths or []), recursive=True, everywhere=paths is not None)
    try:
        yield
    finally:
        _only.clear()
        _only.update(kept)
_levels: Dict[str, Any] = {"use": None}   # the instance's database_level: the levels material comes from (None: all)
_primary: Dict[str, Any] = {}   # the path corpus() opens, found once per scope (_primary_path)
_KEY = re.compile(r"^[^/:]+:\d+$")   # "freesound:12": a unit of another database
_negative: List[str] = []   # the instance's negative prompt, its terms
_sanity_on = [True]         # the instance's sanity_check (set_scope)

# ── Sanity: sounds that are damaged before anything is done to them ── #
# Measured 2026-12-09 on 120 units of freesound.db (mp3 previews): reading a unit and checking it takes 5 ms,
# 3% of a random sample is clipped (flat tops over 0.1% of its samples), the worst at 0.4%.
CLIP_SHARE = 0.001      # flat tops (two or more samples at 0.99 of the peak, in a row) over this share: clipped
SQUASH_CREST = 7.0      # squashed: a crest (peak over rms, dB) under this ...
SQUASH_NEAR = 0.15      # ... with more than this share of the samples within 3 dB of the peak ...
SQUASH_PITCHED = 0.5    # ... and pitched under this (a pure tone has a crest of 3 dB: no damage)
SANITY_QUIET = 0.05     # a peak under this (0.05 = -26 dBFS) clips nothing: no judgement
_sanity: Dict[tuple, Optional[Dict[str, Any]]] = {}


def sanity_of(x: np.ndarray, pitched: Optional[float] = None) -> Dict[str, Any]:
    """The check on samples (frames, channels) as the file has them: "clip" the share of samples in flat tops
    (a hard clip leaves runs at the ceiling; the worst channel), "crest" dB, "near" the share within 3 dB of
    the peak; "flags": clipped (clip >= CLIP_SHARE) and squashed (limited or saturated hard without flat
    tops: a low crest, much of the sound at the peak, and not a tone)."""
    x = np.abs(np.asarray(x, dtype=np.float32))
    if x.ndim == 1:
        x = x[:, None]
    clip, crest, near = 0.0, None, 0.0
    for ch in range(x.shape[1]):
        a = x[:, ch]
        if len(a) < 64:
            continue
        peak = float(a.max())
        if peak < SANITY_QUIET:
            continue
        hit = a >= 0.99 * peak
        pair = hit[1:] & hit[:-1]
        flat = np.zeros(len(a), dtype=bool)
        flat[1:] |= pair
        flat[:-1] |= pair
        share = float(flat.sum()) / len(a)
        if share >= clip:
            rms = float(np.sqrt(np.mean(a.astype(np.float64) ** 2))) + 1e-12
            clip, crest, near = share, 20.0 * float(np.log10(peak / rms)), float((a >= 0.7 * peak).mean())
    flags = []
    if clip >= CLIP_SHARE:
        flags.append("clipped")
    if (crest is not None and crest < SQUASH_CREST and near > SQUASH_NEAR
            and not (isinstance(pitched, (int, float)) and pitched >= SQUASH_PITCHED)):
        flags.append("squashed")
    return {"clip": round(clip, 5), "crest": None if crest is None else round(crest, 1), "near": round(near, 3),
            "flags": flags}


def unit_sanity(u: "Unit") -> Optional[Dict[str, Any]]:
    """sanity_of the unit, from its file as it is (no resampling, a few ms), kept for the process."""
    if u.level == "layer":
        return None
    path = _originals.get(os.path.abspath(u.path), u.path)
    key = (path, round(float(u.start_ms)), round(float(u.end_ms)))
    if key not in _sanity:
        try:
            pitched = u.get("pitched")
        except Exception:  # noqa: BLE001 - a database without it
            pitched = None
        try:
            _sanity[key] = sanity_of(read_span(u.path, u.start_ms, u.end_ms, None), pitched)
        except Exception:  # noqa: BLE001 - unreadable: not judged
            _sanity[key] = None
        if len(_sanity) > 20000:
            _sanity.pop(next(iter(_sanity)))
    return _sanity[key]


def sanity_on() -> bool:
    """The instance's sanity_check (set_scope)."""
    return bool(_sanity_on[0])
NEGATIVE_WEIGHT = 1.0       # score - this x the match to the nearest negative term (measured 2026-11-28: 0.5 too weak)
NEGATIVE_TAG_WEIGHT = 0.5   # score - this x the tagger's score of a label a negative term names (Corpus.tag_penalty)
TEXT_TAG_WEIGHT = 0.25      # score + this x the tagger's score of a label the search's words name (Corpus.tag_boost)
# words of a search that name no tagger label themselves, and the labels that hear them (search only: a
# negative term never takes these)
TEXT_LABEL_ALIASES = {"metal": ("Clang", "Ding"), "metallic": ("Clang", "Ding"), "steel": ("Clang", "Ding"),
                      "iron": ("Clang", "Ding"), "brass": ("Clang", "Gong"), "drops": ("Drip",), "dripping": ("Drip",),
                      "droplets": ("Drip", "Raindrop"), "wooden": ("Wood", "Wood block"), "knock": ("Knock",),
                      "speaking": ("Speech",), "spoken": ("Speech",), "saying": ("Speech",), "says": ("Speech",),
                      "speaks": ("Speech",), "vocal": ("Speech", "Singing"), "vocals": ("Speech", "Singing"),
                      "sung": ("Singing",), "singing": ("Singing",), "sings": ("Singing",)}
BIRD_SONG = "Bird vocalization, bird call, bird song"
for _bird in ("nightingale", "robin", "thrush", "blackbird", "songbird", "lark", "skylark", "warbler", "sparrow",
              "finch", "goldfinch", "chaffinch", "wren", "cuckoo", "swallow", "starling", "blackcap", "oriole",
              "cardinal", "gull", "seagull", "parrot", "canary", "chickadee", "titmouse", "redwing", "redstart",
              "bunting", "linnet", "woodpecker", "kingfisher", "magpie", "jay", "raven", "swift", "hawk", "eagle",
              "heron", "curlew", "loon", "birdsong", "birdcall", "songbirds", "birdsongs"):
    TEXT_LABEL_ALIASES[_bird] = ("Bird", BIRD_SONG)
# The tagger's animals (AudioSet's Animal branch): a search naming one is of that animal, and its singing,
# calling or voice is the animal's, not a person's (2026-12-12: "a blackbird singing" heard as Singing kept
# human singers and left the birds out)
ANIMAL_LABELS = frozenset((
    "Animal", "Domestic animals, pets", "Dog", "Bark", "Yip", "Howl", "Bow-wow", "Growling", "Whimper (dog)", "Cat",
    "Purr", "Meow", "Hiss", "Caterwaul", "Livestock, farm animals, working animals", "Horse", "Clip-clop",
    "Neigh, whinny", "Cattle, bovinae", "Moo", "Pig", "Oink", "Goat", "Bleat", "Sheep", "Fowl", "Chicken, rooster",
    "Cluck", "Crowing, cock-a-doodle-doo", "Turkey", "Gobble", "Duck", "Quack", "Goose", "Honk", "Wild animals",
    "Roaring cats (lions, tigers)", "Roar", "Bird", BIRD_SONG, "Chirp, tweet", "Squawk", "Pigeon, dove", "Coo",
    "Crow", "Caw", "Owl", "Hoot", "Bird flight, flapping wings", "Canidae, dogs, wolves", "Rodents, rats, mice",
    "Mouse", "Patter", "Insect", "Cricket", "Mosquito", "Fly, housefly", "Buzz", "Bee, wasp, etc.", "Frog", "Croak",
    "Snake", "Rattle", "Whale vocalization"))
HUMAN_VOICE_LABELS = frozenset(("Singing", "Speech", "Music", "Humming", "Whistling", "Male singing", "Female singing",
                                "Child singing", "Song", "Vocal music", "A capella", "Yodeling", "Chant", "Mantra",
                                "Rapping", "Beatboxing", "Male speech, man speaking", "Female speech, woman speaking",
                                "Child speech, kid speaking", "Conversation", "Narration, monologue"))
# how a sound was recorded or where it is, not what sounds: a search's "field recording" or "in the woods"
# names no label to hear in a slice (every outdoor slice is a field recording; "the woods" is not Wood)
RECORDING_LABELS = frozenset(("Field recording", "Outside, rural or natural", "Outside, urban or manmade",
                              "Inside, small room", "Inside, large room or hall", "Inside, public space"))
PLACE_WORDS = ("in", "at", "inside", "through", "across", "near", "under", "over", "among", "around", "into")
KINDS = ("sound", "music", "any")   # find's kind
KIND_WEIGHT = 0.25          # kind "sound": score - this x the tagger's Music score ("music": +). Measured 2026-12-03 on
                            # mydatabase.db, "a metal object struck" at the attack level: 0 put wavetables, chromatic
                            # loops and pads first; 0.15-0.3 put metal hits, a rack ding and plates first, and left
                            # "rain" and "a door slam" (no Music among their best) as they were
KIND_MUSIC = 0.5            # a search that ranks nothing: a file is music when the tagger gives Music this much
TAG_MIN = 0.4               # where {"tag": ...}: a file carries the label when the tagger gives it this much (where "tag_min")
LABEL_ALIASES = {"delay": "Echo", "echoes": "Echo", "reverb": "Reverberation", "voice": "Speech", "voices": "Speech",
                 "talking": "Speech", "talk": "Speech", "drums": "Drum kit", "song": "Music", "songs": "Music",
                 "singer": "Singing", "barking": "Bark", "traffic": "Traffic noise, roadway noise",
                 "crowd": "Crowd", "birds": "Bird", "birdsong": "Bird vocalization, bird call, bird song"}


RANK_MATCH = 0.5   # rank: the weight of the closeness to the words when the rank does not name "match"
RANK_SPECIAL = ("match",)
MADE = re.compile(r"^(class|class_\w+|formant_f[12])$")   # measures a role's "classes" makes (audio_classes), not stored


def rank_terms(rank: Any, columns: Optional[Iterable[str]] = None) -> List[Tuple[str, float, Optional[float]]]:
    """A rank ({key: weight or {"near": value, "weight": w}}) as [(key, weight, near or None)], checked:
    every key a descriptor of `columns` (when given) or "match"; "match" added at RANK_MATCH when not
    named. CorpusError says what is wrong."""
    if rank is None:
        return []
    if not isinstance(rank, dict) or not rank:
        raise CorpusError('rank is {"<descriptor>": weight, ...}: > 0 wants more, < 0 less, '
                          '{"near": value, "weight": w} close to a value; "match": the words')
    known = set(columns) if columns is not None else None
    out: List[Tuple[str, float, Optional[float]]] = []
    for key, said in rank.items():
        key = str(key)
        if (known is not None and key not in RANK_SPECIAL and key not in known and not MADE.match(key)
                and not audio_ext.is_measure(key)):
            raise CorpusError(f"rank: no descriptor {key}")
        if isinstance(said, dict):
            if "near" not in said:
                raise CorpusError(f'rank {key}: {{"near": value, "weight": w}}')
            try:
                out.append((key, float(said.get("weight", 1.0)), float(said["near"])))
            except (TypeError, ValueError):
                raise CorpusError(f"rank {key}: near and weight are numbers") from None
            continue
        if isinstance(said, bool) or not isinstance(said, (int, float)):
            raise CorpusError(f"rank {key}: a weight (a number: > 0 more, < 0 less) or {{\"near\": value}}")
        out.append((key, float(said), None))
    if not any(k == "match" for k, _, _ in out):
        out.append(("match", RANK_MATCH, None))
    return out


def _percentiles(values: Sequence[Optional[float]]) -> np.ndarray:
    """Each value's place among the others, 0 (lowest) .. 1 (highest), ties alike; None: nan."""
    v = np.array([np.nan if x is None else float(x) for x in values], dtype=np.float64)
    out = np.full(len(v), np.nan)
    ok = np.isfinite(v)
    n = int(ok.sum())
    if n == 1:
        out[ok] = 1.0
    elif n > 1:
        from scipy.stats import rankdata
        out[ok] = (rankdata(v[ok], method="average") - 1.0) / (n - 1.0)
    return out


def rank_scores(rows: Sequence[Any], rank: Any, value: Callable[[Any, str], Optional[float]],
                group: Optional[Callable[[Any], Any]] = None) -> np.ndarray:
    """0..1 for each row by the rank (rank_terms): each key's percentile among the rows (a weight < 0
    flips it; near: by closeness to the value), weighed and summed over the weights' total. A value
    the row lacks (the pitch of a noise) is its key's worst. value(row, key): the row's value ("match":
    its closeness to the words). group(row): rows compared only within their group for "match" (each
    database's similarities are its own scale)."""
    terms = rank_terms(rank)
    n = len(rows)
    if not n or not terms:
        return np.zeros(n)
    total = sum(abs(w) for _, w, _ in terms) or 1.0
    score = np.zeros(n)
    for key, w, near in terms:
        if w == 0:
            continue
        raw = [value(r, key) for r in rows]
        raw = [None if x is None or isinstance(x, (str, bytes)) else float(x) for x in raw]
        if near is not None:
            raw = [None if x is None else -abs(x - near) for x in raw]
        if key == "match" and group is not None:
            pct = np.full(n, np.nan)
            groups: Dict[Any, List[int]] = {}
            for i, r in enumerate(rows):
                groups.setdefault(group(r), []).append(i)
            for idx in groups.values():
                pct[idx] = _percentiles([raw[i] for i in idx])
        else:
            pct = _percentiles(raw)
        if w < 0 and near is None:
            pct = 1.0 - pct
        score += abs(w) * np.nan_to_num(pct, nan=0.0)
    return score / total


def rank_units(units: Sequence[Unit], rank: Any) -> List[Unit]:
    """The units best first by the rank (rank_scores; ties keep their order), each with `rank_score`;
    the rank's descriptors read along. Unchanged without a rank."""
    units = list(units)
    if not rank or not units:
        return units
    keys = [k for k, _, _ in rank_terms(rank) if k not in RANK_SPECIAL]
    for c in {id(u.corpus): u.corpus for u in units}.values():
        rank_terms(rank, c.columns)   # a key this database lacks: said now
        mine = [u for u in units if u.corpus is c]
        missing = [k for k in keys if not MADE.match(k) and not audio_ext.is_measure(k) and any(k not in u.values for u in mine)]
        if missing:
            c._fill(mine, missing)
        for k in keys:
            if audio_ext.is_measure(k):   # a user's extension's measure: measured where it is not yet
                for u in mine:
                    u[k]

    def value(u: Unit, key: str) -> Optional[float]:
        return u.similarity if key == "match" else u.values.get(key)
    scores = rank_scores(units, rank, value, group=lambda u: getattr(u.corpus, "path", None))
    for u, s in zip(units, scores):
        u.rank_score = float(s)
    tier = _match_tiers(units, rank)
    order = sorted(range(len(units)), key=lambda i: (tier[i], -scores[i]))
    return [units[i] for i in order]


RANK_IDENTITY = 0.5   # a rank orders first the found whose closeness to the words is in this top share


def _match_tiers(units: Sequence[Unit], rank: Any) -> List[int]:
    """0 for the units the words found best (top RANK_IDENTITY of their database's matches), 1 for the
    others: a rank of measures orders within each, never lifts a far match over a close one. The words say
    what a sound is, the measures how it is (2026-12-11: steady databent tones, pitched 1.0, ranked over real
    voices the words found better). All 0 when nothing was found by words or the rank sets "match" to 0."""
    said = rank.get("match") if isinstance(rank, dict) else None
    if isinstance(said, (int, float)) and said <= 0:
        return [0] * len(units)
    sims = [getattr(u, "similarity", None) for u in units]
    if not any(s is not None for s in sims):
        return [0] * len(units)
    out = [0] * len(units)
    groups: Dict[Any, List[int]] = {}
    for i, u in enumerate(units):
        groups.setdefault(getattr(u.corpus, "path", None), []).append(i)
    for idx in groups.values():
        pct = _percentiles([sims[i] for i in idx])
        for i, p in zip(idx, pct):
            out[i] = 0 if (np.isfinite(p) and p >= 1.0 - RANK_IDENTITY) else 1
    return out


NEGATED = re.compile(r"^\s*(non|no|not|without|un|anti)\b[\s-]*", re.I)


def _terms(value) -> List[str]:
    """Negative terms from "delay, music; a dog" or a list of them. A negated term ("non-pitched", "no reverb")
    is left out: CLAP reads it as what it negates (2026-12-12: "non-pitched" ranked away from pitched sounds),
    and the tagger has no label for it."""
    if not value:
        return []
    items = [value] if isinstance(value, str) else list(value)
    return [t.strip() for item in items for t in re.split(r"[,;\n]", str(item)) if t.strip() and not NEGATED.match(t)]


def negative() -> List[str]:
    """The instance's negative prompt (set_scope), its terms: what searches by words rank away from (the
    negated ones left out, as _terms)."""
    return [t for t in _negative if not NEGATED.match(str(t))]


def set_scope(scope: Optional[Dict[str, Any]]) -> None:
    """The buffer instance's soundfile_sources (the worker sets it before each run):
    {"databases": {path ("": bachmcp.toml's): {"in": folders (none: all), "out": folders}},
      "playground": <folder>,  where the default database is looked for first (<playground>/databases/)
     "negative": "delay, music",  the negative prompt: searches by words rank away from its terms
     "use": [...], "exclude": [...],   the instance's lists of units (unit keys: 12, "freesound:12"),
                              files and folders (paths): only those / never those, in every database
     "place": [...],          use: units, files and folders every run places (audio_compose.material)
     "mix": [[source, share], ...],  database_mix: each database's share of a run's units, in source order
                              (source "": bachmcp.toml's, "freesound", a path; share -1: none)
     "only": [...], "only_recursive": bool,   use_only: only these files and folders (absolute paths),
                              in every database but freesound.db; a folder's subfolders too when recursive
     "levels": [...] or None,  database_level: the levels the material comes from (None: all), in the
                              sources' databases (Corpus.kept_levels)
     "reference": [...]}      the style_reference: unit keys, paths, names (audio_style)"""
    global _scope, _playground
    _primary.clear()
    _lists["use"] = list((scope or {}).get("use") or [])
    _lists["exclude"] = list((scope or {}).get("exclude") or [])
    _place[:] = list((scope or {}).get("place") or [])
    _mix.clear()
    for source, share in (scope or {}).get("mix") or []:
        try:
            path = freesound_path() if source == "freesound" else os.path.abspath(source) if source else database_path()
        except CorpusError:
            continue
        _mix[path] = float(share)
    if len(_mix) < 2 or not any(v >= 0 for v in _mix.values()):
        _mix.clear()
    _only["paths"] = [str(p) for p in (scope or {}).get("only") or []]
    _only["recursive"] = bool((scope or {}).get("only_recursive", True))
    _only["everywhere"] = False
    _only_layers.clear()
    _only_layers.update({str(k): [str(p) for p in v] for k, v in ((scope or {}).get("only_layers") or {}).items() if v})
    levels = [str(l).strip().lower() for l in (scope or {}).get("levels") or []]
    _levels["use"] = [l for l in dict.fromkeys(levels) if l in LEVELS] or None
    _negative[:] = _terms((scope or {}).get("negative"))
    _sanity_on[0] = bool((scope or {}).get("sanity", True))
    reference = list((scope or {}).get("reference") or [])
    if reference or "audio_style" in sys.modules:
        import audio_style
        audio_style.set_reference(reference)
    if scope is None:
        _scope = None
        return
    _playground = scope.get("playground") or _playground
    if "databases" not in scope and "freesound" not in scope:   # lists, negative, reference only (recompose):
        _scope = None                                            # every database
        return
    out: Dict[str, Dict[str, List[str]]] = {}
    for path, rules in (scope.get("databases") or {}).items():
        if not path:
            try:
                path = database_path()
            except CorpusError:
                continue
        out[os.path.abspath(path)] = {"in": list(rules.get("in") or []), "out": list(rules.get("out") or [])}
    if scope.get("freesound"):   # Freesound among the sources: what was found there, once analysed
        path = freesound_path()
        if os.path.isfile(path):
            out.setdefault(path, {"in": [], "out": []})
    _scope = out


LIKE = " LIKE ? ESCAPE '\\'"   # with _esc: % and _ in a path are themselves


def _esc(text: str) -> str:
    """Text for LIKE, its own % and _ (and the escape) taken literally."""
    return str(text).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _under(path: str, column: str = "f.path") -> Tuple[str, List[str]]:
    """A file or a folder of the use/exclude lists, as SQL: the file itself or anything under it, by
    whole path components (an absolute path from the start; a relative one at any depth: drums is
    .../drums and .../drums/..., never .../kickdrums/...)."""
    p = str(path).strip()
    if os.path.isabs(p):
        p = p.rstrip("/")
        return f"({column}{LIKE} OR {column}{LIKE})", [_esc(p), _esc(p) + "/%"]
    p = _esc(p.strip("/"))
    return f"({column}{LIKE} OR {column}{LIKE})", ["%/" + p, "%/" + p + "/%"]


def _directly(path: str, column: str = "f.path") -> Tuple[str, List[str]]:
    """A file of use_only, or a folder's own files without its subfolders (use_only_recursive 0), as SQL."""
    p = _esc(str(path).strip().rstrip("/"))
    return (f"({column}{LIKE} OR ({column}{LIKE} AND {column} NOT{LIKE}))", [p, p + "/%", p + "/%/%"])


def _inside(folder: str, column: str = "f.path") -> Tuple[str, List[str]]:
    """Anything under a folder of soundfile_sources, by whole path components, as SQL."""
    p = str(folder).strip()
    if os.path.isabs(p):
        return f"{column}{LIKE}", [_esc(p.rstrip("/")) + "/%"]
    return f"{column}{LIKE}", ["%/" + _esc(p.strip("/")) + "/%"]


def _spread(order: Iterable[int], file_of: Callable[[int], Any], limit: int, per_file: Optional[int]) -> List[int]:
    """The first `limit` of `order`, at most per_file of each file."""
    if not per_file:
        return [int(i) for i in order[:limit]]   # a range or an array
    kept: List[int] = []
    count: Dict[Any, int] = {}
    for i in order:
        f = file_of(i)
        if count.get(f, 0) < per_file:
            count[f] = count.get(f, 0) + 1
            kept.append(int(i))
            if len(kept) >= limit:
                break
    return kept


def _made(path: str) -> bool:
    """True for an instance's database of outside sounds (outside.py): never the default one."""
    try:
        db = sqlite3.connect(f"file:{path}?mode=rw", uri=True)
        try:
            db.execute("PRAGMA query_only = 1")
            return db.execute("SELECT 1 FROM meta WHERE key = 'made_for'").fetchone() is not None
        finally:
            db.close()
    except sqlite3.Error:
        return False


def database_path(playground: str = "") -> str:
    """The database a process file reads: BACHMCP_DATABASE, else bachmcp.toml [audio] database, else
    the one .db file of the playground's databases/ folder (the instance's playground; else the
    package's own playground/), else of the package's databases/ folder."""
    named = os.environ.get("BACHMCP_DATABASE", "")
    if not named:
        try:
            from bach_mcp.config import load_config
            named = getattr(load_config().audio, "database", "") or ""
        except Exception:  # noqa: BLE001 — no config: the folder
            named = ""
    repo = os.path.abspath(os.path.join(PY, ".."))
    if named:
        return named if os.path.isabs(named) else os.path.join(repo, named)
    playground = playground or _playground or os.environ.get("BACHMCP_PLAYGROUND", "")
    folders = [os.path.join(playground, "databases")] if playground else []
    folders += [os.path.join(repo, "playground", "databases"), os.path.join(repo, "databases")]
    for folder in dict.fromkeys(os.path.abspath(f) for f in folders):
        found = sorted(f for f in os.listdir(folder) if f.endswith(".db") and f != FREESOUND_DB
                       and not _made(os.path.join(folder, f))) if os.path.isdir(folder) else []
        if len(found) == 1:
            return os.path.join(folder, found[0])
        if found:
            raise CorpusError(f"several databases in {folder} ({', '.join(found)}): name one, "
                              "database <name> in Max, or [audio] database in bachmcp.toml")
    raise CorpusError("no database in " + ", ".join(dict.fromkeys(os.path.abspath(f) for f in folders))
                      + ": put one in the playground's databases/ folder, or name one in bachmcp.toml")


def _playground_folder() -> str:
    return _playground or os.environ.get("BACHMCP_PLAYGROUND", "") or os.path.join(os.path.abspath(os.path.join(PY, "..")), "playground")


def freesound_path() -> str:
    """<playground>/databases/freesound.db: the sounds found on Freesound, analysed."""
    return os.path.abspath(os.path.join(_playground_folder(), "databases", FREESOUND_DB))


def freesound() -> "Corpus":
    """The sounds found on Freesound (previews and originals), as a database: the same find()."""
    path = freesound_path()
    if not os.path.isfile(path):
        raise CorpusError("nothing from Freesound yet: search and preview first (the freesound tool)")
    return corpus(path)


def freesound_info(unit_or_path: Any) -> Dict[str, Any]:
    """Who made a Freesound sound and under which license: {id, name, username, license, url, original}
    from <playground>/freesound/search.db ({} when the file is not from Freesound)."""
    path = unit_or_path if isinstance(unit_or_path, str) else getattr(unit_or_path, "path", "") or ""
    m = re.match(r"(\d+)(?:[-.]|$)", os.path.basename(str(path)))
    store = os.path.join(_playground_folder(), "freesound", "search.db")
    if not m or "freesound" not in str(path) or not os.path.isfile(store):
        return {}
    db = sqlite3.connect(f"file:{store}?mode=rw", uri=True)   # not mode=ro: see Corpus.__init__
    try:
        db.execute("PRAGMA query_only = 1")
        row = db.execute("SELECT id, name, username, license, url, original_path FROM sounds WHERE id = ?",
                         (int(m.group(1)),)).fetchone()
    finally:
        db.close()
    if not row:
        return {}
    return {"id": row[0], "name": row[1], "username": row[2], "license": row[3], "url": row[4], "original": bool(row[5])}


def corpus(path: Optional[str] = None) -> Corpus:
    """The sound database, opened once (its CLAP too): the one of bachmcp.toml, or the file at `path`."""
    if _scope is not None:
        allowed = sorted(_scope)
        if not allowed:
            raise CorpusError("no database is among this instance's soundfile_sources")
        if path is None:
            try:
                default = os.path.abspath(database_path())
            except CorpusError:
                default = ""
            path = default if default in _scope else allowed[0] if len(allowed) == 1 else None
            if path is None:
                raise CorpusError("this instance has several databases: name one, corpus(path), of "
                                  + ", ".join(allowed))
        elif os.path.abspath(path) not in _scope:
            raise CorpusError(f"{path} is not among this instance's soundfile_sources ({', '.join(allowed)})")
    path = os.path.abspath(path or database_path())
    if path not in _open or _open[path].inode != os.stat(path).st_ino:   # new, or built again
        _open[path] = Corpus(path)
    else:
        _open[path].refresh()
    return _open[path]


def _primary_path() -> str:
    """The database corpus() opens ("" when it cannot say which): its units are named by their id alone."""
    where = (os.environ.get("BACHMCP_DATABASE", ""), os.environ.get("BACHMCP_PLAYGROUND", ""), _playground)
    if _primary.get("where") != where:
        try:
            found = corpus().path
        except CorpusError:
            found = ""
        _primary.update(where=where, path=found)
    return _primary["path"]


def corpora(names: Optional[Sequence[str]] = None) -> List[Corpus]:
    """Every database this instance may draw from, its own (corpus()) first, then the others of its
    soundfile_sources, Freesound's among them (without a scope: corpus() and freesound.db when there
    is one). names: only these ("database": the instance's own; "freesound"; a database's name, mine
    or mine.db)."""
    if _scope is not None:
        paths = sorted(_scope)
    else:
        paths = [p for p in (_primary_path(), freesound_path()) if p and os.path.isfile(p)]
    first = _primary_path()
    paths = sorted(dict.fromkeys(paths), key=lambda p: p != first)
    refs: List[Corpus] = []
    if names:
        named = [str(n) for n in ([names] if isinstance(names, str) else names)]
        refs = _reference_corpora(named)   # a buffer_reference of the patch: its analysis (audio_reference)
        taken = {c.name.lower() for c in refs}
        wanted = {n.lower().removesuffix(".db") for n in named} - taken
        paths = [p for p in paths if (p == first and "database" in wanted)
                 or os.path.splitext(os.path.basename(p))[0].lower() in wanted]
        if wanted and not paths:
            import audio_reference
            known = audio_reference.names()
            raise CorpusError(f"from {', '.join(sorted(wanted))}: none of this instance's databases "
                              f"({', '.join(os.path.basename(p) for p in sorted(_scope or [first]) if p) or 'none'})"
                              + (f" or references ({', '.join(known)})" if known else ""))
    return [corpus(p) for p in paths] + refs


def _reference_corpora(named: Sequence[str]) -> List[Corpus]:
    """The analyses of the named references of the patch (audio_reference), in the order named."""
    try:
        import audio_reference
    except ImportError:
        return []
    known = set(audio_reference.names())
    return [audio_reference.reference(n).corpus() for n in named if n in known]


def place_of(u: Unit) -> Dict[str, Any]:
    """Where a unit is, as a recipe keeps it (unit_places): its file, level and span; a Freesound preview's
    sound id too (the preview cache may let the file go: it is fetched again by it)."""
    place = {"path": u.path, "level": u.level, "start_ms": round(float(u.start_ms), 3), "end_ms": round(float(u.end_ms), 3)}
    stem, folder = os.path.splitext(os.path.basename(u.path))[0], os.path.dirname(u.path)
    if stem.isdigit() and os.path.basename(folder) == "previews" and os.path.basename(os.path.dirname(folder)) == "freesound":
        place["freesound"] = int(stem)
    return place


PLACE_MS = 1.0   # a unit found again by its place: its span within this


def unit_at(place: Dict[str, Any], fields: Union[str, Sequence[str], None] = None) -> Optional[Unit]:
    """The unit at a place (place_of) in the instance's databases, whatever its id there now; None when no
    database has that file analysed so (gone, or analysed with other units)."""
    path = str(place.get("path") or "")
    if not path:
        return None
    for c in corpora():
        try:
            row = c.db.execute("SELECT u.id FROM units u JOIN files f ON f.id = u.file WHERE f.path = ? AND u.level = ? "
                               "AND abs(u.start_ms - ?) <= ? AND abs(u.end_ms - ?) <= ? ORDER BY u.id LIMIT 1",
                               (path, str(place.get("level") or "file"), float(place.get("start_ms") or 0.0), PLACE_MS,
                                float(place.get("end_ms") or 0.0), PLACE_MS)).fetchone()
        except Exception:  # noqa: BLE001 - a database that cannot be asked: the next one
            continue
        if row is not None:
            return c.unit(int(row[0]), fields)
    return None


def unit(key: Union[int, str], fields: Union[str, Sequence[str], None] = None) -> Unit:
    """A unit by its key (Unit.key): 12 in the instance's own database, "freesound:12" in another."""
    if isinstance(key, str) and _KEY.match(key.strip()):
        name, _, i = key.strip().rpartition(":")
        try:
            known = corpora()
        except CorpusError:
            known = []
        for c in known + [c for c in _open.values() if c not in known and (_scope is None or c.path in _scope)]:
            if c.name == name:
                return c.unit(int(i), fields)
        refs = _reference_corpora([name])
        if refs:
            return refs[0].unit(int(i), fields)
        raise CorpusError(f"unit {key}: no database {name} among this instance's sources")
    try:
        return corpus().unit(int(float(key)), fields)
    except (TypeError, ValueError):
        raise CorpusError(f"unit {key!r}: an id (12) or <database>:<id> (freesound:12)") from None


def _ref_mean(ref: Corpus, size: int) -> Optional[np.ndarray]:
    try:
        return ref._space(size)[2]
    except CorpusError:
        return None


def _ref_level_mean(ref: Corpus, level: str, size: int) -> Optional[np.ndarray]:
    """The mean a unit of this level is centred on in ref's space: ref's own units of the level, else its files."""
    try:
        space = ref._unit_space(size)
    except CorpusError:
        space = {}
    return space[level][3] if level in space else _ref_mean(ref, size)


def _vector_in(u: Unit, ref: Corpus) -> Optional[np.ndarray]:
    """A unit's CLAP embedding in ref's centred space: its own where it has one, else its file's."""
    c = u.corpus
    if c is ref:
        own = c.own_vector(u.id) if u.level != "file" else None
        return own if own is not None else c.vectors([u.file]).get(int(u.file))
    if not _same_clap(c, ref):
        return None
    raw = c.raw_own_vector(u.id) if u.level != "file" else None
    level = u.level if raw is not None else "file"
    raw = raw if raw is not None else c.raw_vector(u.file)
    if raw is None:
        return None
    mean = _ref_level_mean(ref, level, len(raw)) if level != "file" else _ref_mean(ref, len(raw))
    if mean is None or len(mean) != len(raw):
        return None
    e = raw - mean
    return e / max(float(np.linalg.norm(e)), 1e-12)


def own_vectors(units: Sequence[Unit], ref: Optional[Corpus] = None) -> Dict[Any, np.ndarray]:
    """{unit key: its CLAP embedding, centred and normalised}: each unit's own where it has one (a section, an
    attack, a layer of a database analysed with them: clap_levels), else its file's, across databases in
    one space (ref: the instance's own, else the first unit's). 1 - a @ b: how far apart two units sound."""
    if not units:
        return {}
    first = _primary_path()
    ref = ref or next((u.corpus for u in units if u.corpus.path == first), units[0].corpus)
    out: Dict[Any, np.ndarray] = {}
    for u in units:
        try:
            v = _vector_in(u, ref)
        except CorpusError:
            v = None
        if v is not None:
            out[u.key] = v
    return out


def _same_clap(a: Corpus, b: Corpus) -> bool:
    return str(a.settings.get("clap", "")) == str(b.settings.get("clap", "")) not in ("", "none")


def unit_vectors(units: Sequence[Unit], ref: Optional[Corpus] = None) -> Dict[tuple, np.ndarray]:
    """{(database path, file id): the file's CLAP embedding, centred and normalised}: as vectors() for one
    database, and across databases that share a CLAP centred on one of them (ref: the instance's own,
    else the first unit's), so that 1 - a @ b says how far apart sounds of different databases are."""
    out: Dict[tuple, np.ndarray] = {}
    if not units:
        return out
    groups: Dict[str, List[Unit]] = {}
    for u in units:
        groups.setdefault(u.corpus.path, []).append(u)
    first = _primary_path()
    ref = ref or next((u.corpus for u in units if u.corpus.path == first), units[0].corpus)
    for path, us in groups.items():
        c = us[0].corpus
        if c is ref or not _same_clap(c, ref):
            out.update({(path, f): v for f, v in c.vectors({u.file for u in us}).items()})
            continue
        for u in us:
            raw = c.raw_vector(u.file)
            mean = None if raw is None else _ref_mean(ref, len(raw))
            if mean is not None:
                e = raw - mean
                out[(path, u.file)] = e / max(float(np.linalg.norm(e)), 1e-12)
    return out


def find_all(sources: Sequence[Corpus], **query: Any) -> List[Unit]:
    """Corpus.find over several databases, one list: each database's own search (its limit each), merged
    and cut to the limit. By words, the files are compared in one space (the first database's centring:
    the databases share a CLAP; a database of another CLAP comes in by rank). By near, by distance; by
    an order, by that descriptor; random, taken by turns. A database that cannot answer (a descriptor
    it lacks) is left out, unless none can."""
    query = dict(query)
    ranking = query.pop("rank", None)
    lists, errors = [], []
    for c in sources:
        try:
            if ranking:
                rank_terms(ranking, c.columns)
            lists.append(c.find(**query))
        except CorpusError as exc:
            errors.append(exc)
    if not lists and errors:
        raise errors[0]
    merged: List[Unit] = []
    for rank in range(max((len(l) for l in lists), default=0)):   # by turns: rank 1 of each, rank 2 ...
        merged += [l[rank] for l in lists if rank < len(l)]
    text, order = query.get("text"), query.get("order")
    compared = False   # similarities in one space (words, several databases)
    if isinstance(text, str) and text and len(sources) > 1:
        ref = sources[0]
        try:
            words = ref._words(text)
            mean = _ref_mean(ref, len(words))
        except CorpusError:
            words, mean = None, None
        if words is not None and mean is not None:
            terms = negative() + _terms(query.get("avoid"))
            for u in merged:
                if u.corpus is not ref:
                    e = _vector_in(u, ref)   # its own embedding where it has one, else its file's
                    if e is not None and len(e) == len(words):
                        kind = u.corpus.kind_of(query.get("kind"), query.get("level"))
                        u.similarity = float(e @ words - ref.penalty(e[None, :], terms)[0]
                                             - u.corpus.tag_penalty([u.file], terms)[0]
                                             + u.corpus.tag_boost([u.file], text)[0]
                                             + u.corpus.kind_shift([u.file], kind)[0])
                    else:
                        u.similarity = None
            compared = True
    # what the search asks orders the merged list; the similarity only when nothing else does
    if query.get("near"):
        merged.sort(key=lambda u: np.inf if u.distance is None else u.distance)
    elif order == "random":
        pass   # taken by turns: each database's own random order
    elif order:
        key = order.lstrip("-")
        flip = -1.0 if order.startswith("-") else 1.0
        merged.sort(key=lambda u: (u.get(key) is None, flip * float(u.get(key) or 0.0)))
    elif compared:
        merged.sort(key=lambda u: np.inf if u.similarity is None else -u.similarity)
    if ranking:
        merged = rank_units(merged, ranking)
    limit = int(query.get("limit") or 20)
    # no database_mix (-1 -1): the best ones, whatever database they are in (his rule 2026-12-09: every sound
    # equally eligible; the Freesound minimum of 2026-12-04 is gone)
    return _with_mix(merged, limit) if mix() else merged[:limit]


def place() -> List[Any]:
    """The instance's use: unit keys and paths every run places (audio_compose.material)."""
    return list(_place)


SOUND_EXTENSIONS = (".wav", ".aif", ".aiff", ".flac", ".mp3", ".ogg", ".m4a", ".caf")


def files_in(paths: Sequence[str]) -> List[str]:
    """The sound files the paths name: a file itself, a folder every sound file under it (absolute)."""
    out: List[str] = []
    for p in paths:
        p = os.path.abspath(os.path.expanduser(str(p)))
        if os.path.isfile(p):
            out.append(p)
        elif os.path.isdir(p):
            for root, _, names in os.walk(p):
                out += [os.path.join(root, n) for n in sorted(names) if n.lower().endswith(SOUND_EXTENSIONS)]
    return list(dict.fromkeys(out))


def mix() -> Dict[str, float]:
    """The instance's database_mix: {database path: its share of a run's units} for the databases that
    have one (shares scaled to add up to 1 at most), {} when none is set. A database left out (-1)
    takes what the others leave."""
    shares = {p: v for p, v in _mix.items() if v >= 0}
    total = sum(shares.values())
    return {p: v / total for p, v in shares.items()} if total > 1 else shares


def source_of(key: Any) -> str:
    """The database path a unit key is in: 12 the instance's own, "freesound:12" freesound.db, "<name>:12"
    the open database of that name ("" when not known)."""
    if isinstance(key, str) and _KEY.match(key):
        name = key.rpartition(":")[0]
        if name == os.path.splitext(FREESOUND_DB)[0]:
            return freesound_path()
        for path in list(_mix) + list(_scope or {}) + list(_open):
            if os.path.splitext(os.path.basename(path))[0] == name:
                return path
        return ""
    try:
        return _primary_path() or ""
    except CorpusError:
        return ""


def _with_mix(merged: List[Unit], limit: int) -> List[Unit]:
    """The merged list cut to limit with each database of the instance's database_mix holding its share
    of any beginning of it (while it has units left; what it lacks goes to the others, in the merged
    order). The run's own tally (audio_compose.material) keeps the shares of what is placed."""
    shares = mix()
    by: Dict[str, List[Unit]] = {}
    for u in merged:
        by.setdefault(u.corpus.path, []).append(u)
    out: List[Unit] = []
    taken: Dict[str, int] = {}
    left = list(merged)
    while len(out) < limit and left:
        due = sorted(((shares[p] * (len(out) + 1) - taken.get(p, 0), p) for p in shares if by.get(p)), reverse=True)
        path = due[0][1] if due and due[0][0] > 0 else None
        if path is None:   # every share held: the next in the merged order, a free database's first
            free = [u for u in left if u.corpus.path not in shares]
            u = (free or left)[0]
        else:
            u = by[path][0]
        by[u.corpus.path].remove(u)
        left.remove(u)
        out.append(u)
        taken[u.corpus.path] = taken.get(u.corpus.path, 0) + 1
    return out


def _q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def apart(vectors: Sequence[np.ndarray]) -> float:
    """How far apart sounds are: the mean of 1 - a @ b over every pair of their vectors (Corpus.vectors,
    Corpus.centred). About 1 for any two files of a database, 0 for the same sound; nan for fewer than two."""
    vs = [np.asarray(v, dtype=np.float32) for v in vectors if v is not None]
    if len(vs) < 2:
        return float("nan")
    m = np.stack(vs)
    sims = m @ m.T
    n = len(vs)
    return float((n * n - n - (sims.sum() - np.trace(sims))) / (n * n - n))


__all__ = ["own_vectors", "negative", "NEGATIVE_WEIGHT", "NEGATIVE_TAG_WEIGHT", "LABEL_ALIASES", "corpus", "corpora", "unit", "find_all", "mix", "source_of", "place", "files_in", "unit_vectors", "freesound", "freesound_info", "freesound_path", "FREESOUND_DB", "set_originals", "Corpus", "Unit", "CorpusError", "read_span", "database_path", "set_scope", "LEVELS", "apart", "split_layers", "layers_of", "LAYER_KINDS"]
