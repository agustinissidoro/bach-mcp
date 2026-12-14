"""audio_classes: which of several named kinds a sound is, measured (`import audio_classes`).

The words (CLAP) find what a sound is, as a caption, and cannot hear every difference that matters: an "ah"
from an "oh", a snare from a tom when both are captioned "drum". Classes measure it. A role names the
kinds it tells apart, and how they are told apart, and every candidate it finds gets measures it can be
chosen and ranked by:

    "classes": {"by": "timbre", "of": {"snare": "a snare drum hit", "tom": "a tom drum hit"}}
    "classes": {"by": "formants"}                                  (the vowels a e i o u, built in: English,
                                                                    a father, e day, i see, o go, u food)
    "classes": {"by": "formants", "of": ["a", "i", "u"]}           (only these vowels)
    "classes": {"by": ["centroid_mean", "flatness_mean"], "of": {"dark": [12, 40], "bright": "a bright hiss"}}

  by     what a sound is measured on:
           "timbre"    its colour and how its colour moves (the database's mfcc_mean and mfcc_std, without
                       the level): drums, bodies, materials, voices, bowed or plucked, a roll or a stroke
           "colour"    its colour alone (mfcc_mean): kinds alike in motion, told by colour
           "formants"  its first two formants (F1, F2 by LPC, on its loudest voiced part): vowels; the
                       built-in vowels need no examples
           [descriptors]  any of the database's measures, each standardised
  of     the classes, each by its examples: words (the best SEEDS units the words find at the role's level),
         unit keys ([12, "freesound:40"]), or {"text": ..., "units": [...], "name": "snare"} (any of them;
         name: files whose path holds that word, a sample library's own labels). Examples found by words or
         name keep the SEEDS closest to their own median; those given by key are all kept. Check them in
         the look (each class's examples are shown): words find what CLAP calls that, not always that. With "formants" and no
         "of", the vowels a e i o u; a list of vowel names keeps those; examples may be given too.

Each candidate then has, as any measure (where, rank, unit["..."]):

  class           the nearest class's name (a text: "where": {"class": "snare"})
  class_<name>    0..1, how like that class it is: near its nearest examples (a class keeps all its faces,
                  never one average of them) 1, at twice their spacing 0.6, far ~0: "rank": {"class_a": 1}
  class_clarity   0..1, how far the nearest class is ahead of the next (0: between two, 1: only one)
  formant_f1, formant_f2   in Hz, with "formants" (None where none was found: a noise, a whisper)

A recipe may classify any units or Sounds with the same spec: audio_compose.classify(items, spec). The
measures are kept per unit (CACHE), so a role searched again costs nothing.

High singing (a fundamental above ~550 Hz) has harmonics farther apart than its formants: its F1 is read
less surely: from ~185 Hz (alto, tenor) an F1 near a harmonic is pulled to it, so its clarity is lowered
with its pitch (HIGH_F0): an unsure vowel reads as unclear, not as another vowel said surely.
"""

from __future__ import annotations

import json
import os
import re
import threading
from collections import OrderedDict
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

EACH_MAX = 200         # "each": at most so many of every class searched for
AUTO = (2, 8)          # "of": {"auto": k}: so many kinds found in what a role finds (k-means), named kind1 ..
SAVED_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _-]{0,63}$")
SEEDS = 8              # a class given by words: so many units the words find (one per file) are its examples ...
SEEDS_FOUND = 3        # ... the closest of SEEDS_FOUND times as many, to their own median (CLAP's odd ones out left)
FORMANT_RATE = 10000.0  # formants are read at this rate (LPC of order 2 + rate / 1000: up to ~5 kHz)
FORMANT_MS = 250.0     # ... on its first part, where every placement of it begins: a short slice is heard as
#                        that part (measured 2026-12-11 on 224 played 160 ms slices: the first 3 s gave
#                        the slice's own vowel 83 % of the time, the first 250 ms 92 %)
FORMANT_FRAME_MS = 30.0
FORMANT_HOP_MS = 10.0
FORMANT_TOP_DB = 15.0  # ... on the frames within so much of its loudest
FORMANT_FRAMES = 3     # fewer frames with a formant pair: no formants (a noise, a whisper, a hit)
VOICED = 0.5           # a frame's autocorrelation at its period, of its energy: voiced from this on
FORMANT_SPREAD = 0.15  # a built-in vowel's spread, in natural log of Hz on each formant (~ 15 %)
LIKE_SPREADS = 2.0     # class_<name>: exp(-d^2 / (2 LIKE_SPREADS^2)), d in the class's spreads (how far
#                        its examples are from their nearest fellow example)
NEAREST = 3            # a class is as near as its so many nearest examples are (on average)
SPREAD_FLOOR = 0.25    # a class's spread is at least this share of the median spread of all classes
HIGH_F0 = (185.0, 550.0, 0.4)   # a voice above 185 Hz (F#3) reads F1 less surely (pulled to a harmonic): its
#                                 clarity goes down with its pitch, to 0.4 times at 550 Hz (C#5) and above
CACHE = 20000          # units' measures kept
AUTO_TRIES = 6         # auto kinds: k-means from so many seeded starts, the tightest kept
CHECK_WEAK = 0.6       # a class whose examples land in it less often than this (each by the others) is weak

# The five rows' English vowels (a = ɑ father, e = eɪ day, i = i see, o = oʊ go, u = u food: the vowelizer's
# rows too), their first two formants (Hz), an adult man's and woman's: American English, Hillenbrand et al. 1995
# (2026-12-13, his call: English only; it was Peterson & Barney with e and o from Italian and Spanish).
# A unit takes the nearer voice.
VOWELS: Dict[str, Tuple[Tuple[float, float], Tuple[float, float]]] = {
    "a": ((768.0, 1333.0), (936.0, 1551.0)),
    "e": ((476.0, 2089.0), (536.0, 2530.0)),
    "i": ((342.0, 2322.0), (437.0, 2761.0)),
    "o": ((497.0, 910.0), (555.0, 1035.0)),
    "u": ((378.0, 997.0), (459.0, 1105.0)),
}
ROWS_LEAST = 0.5   # _from_model: a vowel whose rows hold less than this share of it is another vowel, no class
BY_NAMES = ("timbre", "colour", "formants")
TIMBRE_DIMS = (1, 13)   # mfcc_mean[1:13]: the colour (coefficient 0 is the level)


class ClassError(Exception):
    pass


# ── The spec ── #

def check(spec: Any) -> Optional[str]:
    """What is wrong with a role's "classes", None when nothing is (examples are found at the run, a saved
    class read there)."""
    if not isinstance(spec, dict):
        return '"classes" is {"by": "timbre" | "colour" | "formants" | [measures], "of": {"<class>": <examples>}}'
    unknown = [k for k in spec if k not in ("by", "of", "save", "use", "each")]
    if unknown:
        return f'"classes": no key {", ".join(unknown)} (by, of, save, use, each)'
    for k in ("save", "use"):
        if k in spec and not (isinstance(spec[k], str) and SAVED_NAME.match(spec[k])):
            return f'"classes" "{k}": a name of letters, digits, spaces, _ and - ("drum kinds")'
    each = spec.get("each")
    if each is not None and (isinstance(each, bool) or not isinstance(each, int) or not 1 <= each <= EACH_MAX):
        return f'"classes" "each": how many of every class the role holds at least, 1..{EACH_MAX}'
    if spec.get("use") and "of" not in spec:   # a saved one alone: read at the run
        return None
    by = spec.get("by", "timbre")
    if not (by in BY_NAMES or (isinstance(by, list) and by and all(isinstance(k, str) for k in by))):
        return '"classes" "by" is "timbre", "colour", "formants" or a list of measures'
    of = spec.get("of")
    if of is None:
        return None if by == "formants" else '"classes" needs "of": {"<class>": <examples>, ...} or {"auto": <2..8>}'
    if isinstance(of, list):
        if by != "formants":
            return '"classes" "of" as a list is for "formants" (vowel names); else {"<class>": <examples>}'
        bad = [v for v in of if v not in VOWELS]
        return f'"classes": no built-in vowel {", ".join(map(str, bad))} (a e i o u)' if bad else None
    if not isinstance(of, dict) or len(of) < 1:
        return '"classes" "of" is {"<class>": <examples>, ...} or {"auto": <2..8>}'
    if "auto" in of:
        k = of["auto"]
        if len(of) != 1 or isinstance(k, bool) or not isinstance(k, int) or not AUTO[0] <= k <= AUTO[1]:
            return f'"classes" "of": {{"auto": <{AUTO[0]}..{AUTO[1]}>}} alone: so many kinds found in what the role finds'
        return None
    if len(of) < 2 and by != "formants" and not spec.get("use"):
        return '"classes" tells at least two classes apart (one alone has nothing to be clearer than)'
    for name, ex in of.items():
        if not str(name).replace("_", "").isalnum():
            return f'"classes": the class name {name!r} is letters, digits and _ (it becomes class_{name})'
        if ex is None and by == "formants" and name in VOWELS:
            continue
        if isinstance(ex, str) and ex.strip():
            continue
        if isinstance(ex, list) and ex and all(isinstance(k, (int, str)) and not isinstance(k, bool) for k in ex):
            continue
        if isinstance(ex, dict) and set(ex) <= {"text", "units", "name"} and ex:
            continue
        return (f'"classes" {name}: its examples are words, unit keys [12, "freesound:40"] or '
                '{"text": ..., "units": [...], "name": <a word in the file names>}' + (' (or null: the built-in vowel)' if by == "formants" else ""))
    return None


# ── Saved classes: <playground>/classes/<name>.json, any recipe's "use" ── #

def _folder(playground: Optional[str] = None) -> str:
    import os
    if not playground:
        try:
            import audio_corpus
            playground = audio_corpus._playground
        except Exception:  # noqa: BLE001 - the server side: the environment's
            playground = ""
        playground = playground or os.environ.get("BACHMCP_PLAYGROUND", "")
    return os.path.join(playground, "classes") if playground else ""


def saved(name: str, playground: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """A saved class set ({"by", "of": {class: [unit keys] | null}, "made", "check"}), None when there is none."""
    import os
    folder = _folder(playground)
    path = os.path.join(folder, f"{name}.json") if folder else ""
    try:
        with open(path, encoding="utf-8") as f:
            found = json.load(f)
        return found if isinstance(found, dict) and isinstance(found.get("of"), dict) else None
    except (OSError, ValueError):
        return None


def saved_all(playground: Optional[str] = None) -> Dict[str, Dict[str, Any]]:
    import os
    folder = _folder(playground)
    out = {}
    if folder and os.path.isdir(folder):
        for f in sorted(os.listdir(folder)):
            if f.endswith(".json"):
                got = saved(f[:-5], playground)
                if got:
                    out[f[:-5]] = got
    return out


def saved_rows(playground: Optional[str] = None) -> List[str]:
    """The prompt's line of the saved classes ([] with none: nothing said)."""
    found = saved_all(playground)
    if not found:
        return []
    parts = []
    for name, c in found.items():
        kinds = ", ".join(f"{k} ({'built-in' if v is None else len(v)})" for k, v in c["of"].items())
        check = f"; check {c['check']}" if c.get("check") else ""
        parts.append(f"\"{name}\" by {c.get('by', 'timbre')}: {kinds}{check}")
    return ["Saved classes (\"classes\": {\"use\": \"<name>\"} in a role; examples per class): " + "; ".join(parts)]


def resolved(spec: Dict[str, Any], playground: Optional[str] = None) -> Dict[str, Any]:
    """The spec with a saved set it "use"s read in: its by and classes, then the spec's own "of" added (or
    replacing one of the same name). ClassError when the saved one is not there."""
    if not spec.get("use"):
        return spec
    got = saved(spec["use"], playground)
    if got is None:
        names_ = ", ".join(saved_all(playground)) or "none yet"
        raise ClassError(f'classes: no saved class set "{spec["use"]}" (saved: {names_})')
    of = dict(got["of"])
    if isinstance(spec.get("of"), dict) and "auto" not in spec["of"]:
        of.update(spec["of"])
    out = {"by": spec.get("by", got.get("by", "timbre")), "of": of}
    if spec.get("save"):
        out["save"] = spec["save"]
    return out


def names(spec: Dict[str, Any]) -> List[str]:
    """The class names of a spec, in its order (a saved set's when it "use"s one and it can be read)."""
    if spec.get("use"):
        try:
            spec = resolved(spec)
        except ClassError:
            return []
    of = spec.get("of")
    if isinstance(of, dict) and "auto" in of:
        return [f"kind{i}" for i in range(1, int(of["auto"]) + 1)]
    if of is None:
        return list(VOWELS)
    if isinstance(of, list):
        return [str(v) for v in of]
    return [str(k) for k in of]


def keys(spec: Optional[Dict[str, Any]]) -> List[str]:
    """The measures a spec gives its units: class, class_clarity, class_<name> ..., formant_f1/f2."""
    if not isinstance(spec, dict):
        return []
    out = ["class", "class_clarity"] + [f"class_{n}" for n in names(spec)]
    if spec.get("by") == "formants":
        out += ["formant_f1", "formant_f2"]
    return out


# ── Measuring ── #

_cache: "OrderedDict[Any, Dict[str, Any]]" = OrderedDict()


_cache_lock = threading.Lock()   # the vowels are measured on threads (_vowels_at_once)


def _remember(key: Any, value: Dict[str, Any]) -> Dict[str, Any]:
    with _cache_lock:
        _cache[key] = value
        _cache.move_to_end(key)
        while len(_cache) > CACHE:
            _cache.popitem(last=False)
    return value


def _kept(mark: Any, field: str) -> Any:
    """What _remember kept under mark (its field), or _NONE."""
    with _cache_lock:
        found = _cache.get(mark)
    return _NONE if found is None else found[field]


_NONE = object()


def _threads() -> int:
    """Threads for a worker's own measuring: its share of the cores (a helper's OMP_NUM_THREADS), else the
    strong cores less two (left to Max)."""
    own = os.environ.get("OMP_NUM_THREADS", "").strip()
    if own.isdigit() and int(own) > 0:
        return int(own)
    from bach_mcp.utilities.cores import strong_cores
    return max(1, strong_cores() - 2)


def _vowels_at_once(items: Sequence[Any]) -> List[Any]:
    """_vowels of each item, on threads: the extension doing the vowels runs its model outside Python (onnxruntime
    releases it), and a role's classes ask it for every unit (2026-12-14, extensions1: 2,576 calls one after
    another, 36 s of a 54 s option). The first call alone: the extension loads its model once."""
    items = list(items)
    if len(items) < 3 or _threads() < 2:
        return [_vowels(it) for it in items]
    first = _vowels(items[0])
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=min(_threads(), len(items) - 1)) as pool:
        return [first] + list(pool.map(_vowels, items[1:]))


def _item_key(item: Any) -> Any:
    corpus = getattr(item, "corpus", None)
    if corpus is not None and getattr(item, "id", None) is not None:
        return (getattr(corpus, "path", None), item.id)
    return None


def _mono(item: Any, rate: float, ms: float) -> np.ndarray:
    """The item's first `ms` at rate, mono."""
    if hasattr(item, "corpus") and hasattr(item, "start_ms"):   # a database unit
        import audio_corpus
        x = audio_corpus.read_span(item.path, item.start_ms, min(item.end_ms, item.start_ms + ms), rate) \
            if item.level != "layer" else item.samples(rate)[:int(rate * ms / 1000.0)]
    else:   # a Sound, or (samples, sr)
        samples, sr = (item.samples, item.sr) if hasattr(item, "samples") else item
        x = np.asarray(samples, dtype=np.float32)[:int(float(sr) * ms / 1000.0)]
        if int(sr) != int(rate) and len(x):
            import soxr
            x = soxr.resample(x, float(sr), rate, quality="HQ").astype(np.float32)
    x = np.asarray(x, dtype=np.float64)
    return x.mean(axis=1) if x.ndim == 2 else x


def _voiced(frames: np.ndarray, rate: float) -> Tuple[np.ndarray, np.ndarray]:
    """(voiced, f0): each frame periodic enough to be voiced (its autocorrelation peaks at VOICED or more of
    its energy at a period between 1/1000 and 1/60 of a second), and the fundamental that period gives."""
    lo, hi = int(rate / 1000.0), min(frames.shape[1] - 1, int(rate / 60.0))
    f = frames - frames.mean(axis=1, keepdims=True)
    spec = np.fft.rfft(f, n=2 * frames.shape[1], axis=1)
    ac = np.fft.irfft(np.abs(spec) ** 2, axis=1)[:, :frames.shape[1]]
    energy = np.maximum(ac[:, :1], 1e-12)
    # unbiased: each lag's sum over fewer samples, scaled back
    scale = frames.shape[1] / np.maximum(frames.shape[1] - np.arange(frames.shape[1]), 1)
    r = ac[:, lo:hi] * scale[lo:hi]
    peak = r.max(axis=1) / energy[:, 0]
    return peak >= VOICED, rate / (lo + np.argmax(r, axis=1))


def formants_of(y: np.ndarray, rate: float = FORMANT_RATE) -> Optional[Tuple[float, float, float]]:
    """(F1, F2, F0) in Hz of mono samples at rate: LPC on the loudest voiced frames, the median of each
    frame's first two formants (narrow resonances only), and the median fundamental of those frames. None
    when too few frames have both (no vowel: a noise, a hit, a whisper)."""
    import librosa
    n, hop = int(rate * FORMANT_FRAME_MS / 1000.0), int(rate * FORMANT_HOP_MS / 1000.0)
    if len(y) < n:
        return None
    plain = librosa.util.frame(np.ascontiguousarray(y), frame_length=n, hop_length=hop).T
    y = np.append(y[0], y[1:] - 0.97 * y[:-1])   # pre-emphasis: the higher formants as strong as the first
    frames = librosa.util.frame(np.ascontiguousarray(y), frame_length=n, hop_length=hop).T
    level = 10.0 * np.log10(np.mean(frames ** 2, axis=1) + 1e-12)
    voiced, f0 = _voiced(plain, rate)
    keep = (level > level.max() - FORMANT_TOP_DB) & voiced   # a vowel is voiced: a noise is not
    loud, f0 = frames[keep], f0[keep]
    window = np.hamming(n)
    order = int(2 + rate / 1000.0)
    found = []
    for f, fund in zip(loud, f0):
        f = f * window
        if not np.any(f):
            continue
        try:
            a = librosa.lpc(f, order=order)
        except Exception:  # noqa: BLE001 - an ill-conditioned frame: skipped
            continue
        if not np.all(np.isfinite(a)):
            continue
        r = np.roots(a)
        r = r[np.imag(r) > 0]
        hz = np.angle(r) * rate / (2.0 * np.pi)
        bw = -rate / np.pi * np.log(np.maximum(np.abs(r), 1e-9))
        hz = np.sort(hz[(hz > 150.0) & (bw < 500.0)])
        f1 = hz[(hz >= 200.0) & (hz <= 1100.0)]
        if not len(f1):
            continue
        f2 = hz[(hz > f1[0] + 200.0) & (hz >= 550.0) & (hz <= 3200.0)]
        if not len(f2):
            continue
        found.append((f1[0], f2[0], fund))
    if len(found) < FORMANT_FRAMES:
        return None
    m = np.median(np.asarray(found), axis=0)
    return float(m[0]), float(m[1]), float(m[2])


def _formants(item: Any) -> Optional[Tuple[float, float, float]]:
    import audio_ext
    by = audio_ext.taking("formants")   # a user's extension that does this job (audio_ext), or None: ours
    key = _item_key(item)
    mark = ("formants", key, by)
    if key is not None and mark in _cache:
        return _cache[mark]["f"]
    f: Any = audio_ext.CORE
    if by is not None:
        job = audio_ext.JOB_INPUT["formants"]
        try:
            x = _mono(item, job["rate"], job["ms"])
        except Exception:  # noqa: BLE001 - an unreadable file: no formants, said as None
            x = None
        got = audio_ext.replaced("formants", x[:, None].astype(np.float32), job["rate"]) if x is not None and len(x) else None
        if got is not audio_ext.CORE:
            f = None if got is None else (got["f1"], got["f2"], got["f0"] or 0.0)
    if f is audio_ext.CORE:
        try:
            f = formants_of(_mono(item, FORMANT_RATE, FORMANT_MS))
        except Exception:  # noqa: BLE001 - an unreadable file: no formants, said as None
            f = None
    if key is not None:
        _remember(mark, {"f": f})
    return f


def _timbre(item: Any, motion: bool = True) -> Optional[np.ndarray]:
    """Its colour (mfcc_mean[1:13]) and, with motion, how the colour moves (mfcc_std[1:13]): a unit's stored
    ones, a Sound's measured as the database measures them (audio_corpus.Corpus.timbre)."""
    wanted = ("mfcc_mean", "mfcc_std") if motion else ("mfcc_mean",)
    if hasattr(item, "corpus") and hasattr(item, "values"):
        if any(k not in item.corpus.columns for k in wanted):
            return None
        got = [item[k] for k in wanted]
    else:
        import audio_corpus
        try:
            measured = audio_corpus.corpus().timbre(*((item.samples, item.sr) if hasattr(item, "samples") else item),
                                                    motion=motion)
        except Exception:  # noqa: BLE001 - no database to measure as: none
            return None
        got = [measured.get(k) for k in wanted]
    a, b = TIMBRE_DIMS
    parts = []
    for v in got:
        if v is None:
            return None
        v = np.asarray(v, dtype=np.float64)
        if len(v) < b:
            return None
        parts.append(v[a:b])
    return np.concatenate(parts)


def _descriptors(item: Any, by: Sequence[str]) -> Optional[np.ndarray]:
    if not hasattr(item, "get"):
        return None
    out = []
    for k in by:
        v = item.get(k)
        if v is None or isinstance(v, (str, bytes)):
            return None
        out.append(float(v))
    return np.asarray(out)


def _features(items: Sequence[Any], by: Any) -> List[Optional[np.ndarray]]:
    if by == "formants":
        out = []
        for it in items:
            f = _formants(it)
            out.append(None if f is None else np.log(np.asarray(f[:2])))   # log F1, F2 (F0: _fundamental)
        return out
    if by in ("timbre", "colour"):
        return [_timbre(it, motion=by == "timbre") for it in items]
    return [_descriptors(it, list(by)) for it in items]


# ── The classes: examples to centres ── #

def _examples(name: str, given: Any, level: Any, sources: Optional[Sequence[Any]]) -> Tuple[List[Any], List[Any]]:
    """(the units given by key, the units the words found)."""
    import audio_corpus
    words, units, named = None, [], None
    if isinstance(given, str):
        words = given
    elif isinstance(given, list):
        units = given
    elif isinstance(given, dict):
        words, units, named = given.get("text"), list(given.get("units") or []), given.get("name")
    out, by_words = [], []
    for k in units:
        try:
            out.append(audio_corpus.unit(k))
        except Exception as exc:  # noqa: BLE001 - said: a class without its example is not what was asked
            raise ClassError(f"classes {name}: no unit {k!r} ({exc})") from None
    srcs = list(sources) if sources else audio_corpus.corpora()
    if (words or named) and not srcs:
        raise ClassError(f"classes {name}: no database to find its examples in")
    for what in ("name", "text"):   # the files named so first (a sample library's own labels), then the words
        said = named if what == "name" else words
        if not said:
            continue
        query: Dict[str, Any] = {"limit": SEEDS * SEEDS_FOUND, "per_file": 1}
        if what == "text":
            query["text"] = said
        else:
            query["where"], query["order"] = {"path": str(said)}, "random"
        if level:
            query["level"] = level
        try:
            for src in srcs:
                if what == "name":
                    by_words += src.find(**query)
            if what == "text":
                by_words += srcs[0].find(**query) if len(srcs) == 1 else audio_corpus.find_all(srcs, **query)
        except audio_corpus.CorpusError as exc:
            raise ClassError(f"classes {name}: {exc}") from None
    return out, list(by_words)


class Classes:
    """A spec's classes made: each one's centre and spread in the feature space ("by")."""

    def __init__(self, spec: Dict[str, Any], level: Any = None, sources: Optional[Sequence[Any]] = None,
                 pool: Optional[Sequence[Any]] = None) -> None:
        error = check(spec)
        if error:
            raise ClassError(error)
        spec = resolved(spec)
        self.spec, self.by = spec, spec.get("by", "timbre")
        self.names = names(spec)
        of = spec.get("of") if isinstance(spec.get("of"), dict) else {}
        self.examples: Dict[str, List[Any]] = {}
        self.found: Dict[str, List[Any]] = {}   # the examples the words found, before the odd ones out go
        self.built_in: Dict[str, np.ndarray] = {}   # formants: the vowels' voices, log Hz (2 x 2)
        if "auto" in of:   # the kinds found in what the role finds: the pool's own groups
            self._discover(list(pool or []), int(of["auto"]))
            self._fit()
            self.check = self.separation()
            return
        for n in self.names:
            given = of.get(n)
            if self.by == "formants" and given is None:
                self.built_in[n] = np.log(np.asarray(VOWELS[n]))
                continue
            keyed, by_words = _examples(n, given, level, sources)
            if not keyed and not by_words:
                raise ClassError(f"classes {n}: its examples found nothing")
            self.examples[n], self.found[n] = keyed, by_words
        self._fit()
        self.check = self.separation()
        if spec.get("save"):
            self.save(spec["save"])

    def _discover(self, pool: List[Any], k: int) -> None:
        """k kinds among the pool, by its features (k-means, seeded: the same pool, the same kinds), the
        largest first: kind1, kind2 ... Each kind's members are its examples."""
        feats = _features(pool, self.by)
        have = [(u, f) for u, f in zip(pool, feats) if f is not None]
        if len(have) < 2 * k:
            raise ClassError(f"classes auto {k}: {len(have)} of the {len(pool)} found have "
                             f"{'formants' if self.by == 'formants' else 'the measures'}: too few for {k} kinds "
                             "(fewer kinds, or a wider search)")
        m = np.stack([f for _, f in have])
        z = (m - m.mean(axis=0)) / np.maximum(m.std(axis=0), 1e-9)
        best, best_cost = None, np.inf
        for attempt in range(AUTO_TRIES):
            rng = np.random.default_rng(attempt)
            centres = [z[rng.integers(len(z))]]
            for _ in range(1, k):   # k-means++: each next centre far from those chosen
                d = np.min([np.sum((z - c) ** 2, axis=1) for c in centres], axis=0)
                centres.append(z[rng.choice(len(z), p=d / d.sum())] if d.sum() > 0 else z[rng.integers(len(z))])
            c = np.stack(centres)
            for _ in range(50):
                label = np.argmin(((z[:, None, :] - c[None]) ** 2).sum(axis=2), axis=1)
                moved = np.stack([z[label == j].mean(axis=0) if np.any(label == j) else c[j] for j in range(k)])
                if np.allclose(moved, c):
                    break
                c = moved
            cost = float(((z - c[label]) ** 2).sum())
            if cost < best_cost:
                best, best_cost = label, cost
        sizes = np.bincount(best, minlength=k)
        for i, j in enumerate(np.argsort(-sizes, kind="stable"), 1):
            self.examples[f"kind{i}"] = [have[t][0] for t in np.flatnonzero(best == j)]

    def separation(self) -> Dict[str, Dict[str, Any]]:
        """How well the classes tell their own examples apart: each example classified by the others (itself
        left out), {class: {"own": n, "of": n, "as": {other class: n}}}. Built-in vowels have none."""
        out: Dict[str, Dict[str, Any]] = {}
        for n, pts in self.points.items():
            row = {"own": 0, "of": int(len(pts)), "as": {}}
            for i in range(len(pts)):
                d = {}
                for m in self.names:
                    if m in self.built_in:
                        d[m] = float(min(np.linalg.norm(pts[i] - v) for v in self.built_in[m])) / self.spread[m]
                        continue
                    others = np.delete(self.points[m], i, axis=0) if m == n else self.points[m]
                    if not len(others):
                        d[m] = np.inf
                        continue
                    near = np.sort(np.linalg.norm(others - pts[i], axis=1))[:NEAREST]
                    d[m] = float(near.mean()) / self.spread[m]
                got = min(d, key=d.get)
                if got == n:
                    row["own"] += 1
                else:
                    row["as"][got] = row["as"].get(got, 0) + 1
            out[n] = row
        return out

    def check_words(self) -> str:
        """The separation in words: "snare 9/10, tom 6/8 (2 as snare)"; weak ones (under CHECK_WEAK own) said."""
        parts, weak = [], []
        for n, r in self.check.items():
            if not r["of"]:
                continue
            others = ", ".join(f"{v} as {k}" for k, v in sorted(r["as"].items(), key=lambda kv: -kv[1]))
            parts.append(f"{n} {r['own']}/{r['of']}" + (f" ({others})" if others else ""))
            if r["of"] > 1 and r["own"] / r["of"] < CHECK_WEAK:
                weak.append(n)
        if not parts:
            return ""
        return ", ".join(parts) + (f"; weak: {', '.join(weak)} (its examples sit among another's: other "
                                   "examples, other words, or fewer kinds)" if weak else "")

    def save(self, name: str, playground: Optional[str] = None) -> str:
        """These classes kept as <playground>/classes/<name>.json: by, each class's examples by key (a built-in
        vowel as null), when, and how well they separate. The path."""
        import datetime
        import os
        folder = _folder(playground)
        if not folder:
            raise ClassError(f'classes save "{name}": no playground to keep it in')
        os.makedirs(folder, exist_ok=True)
        of = {n: (None if n in self.built_in else [_saved_key(u) for u in self.examples.get(n, [])])
              for n in self.names}
        about = {"by": self.by, "of": of, "made": datetime.date.today().isoformat(), "check": self.check_words()}
        path = os.path.join(folder, f"{name}.json")
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(about, f, indent=1)
        os.replace(path + ".tmp", path)
        return path

    def _trimmed(self) -> None:
        """Each class's examples: those given by key, and the SEEDS of those its words found that are closest
        to their own median (a word search's odd ones out are another kind: they would blur the class)."""
        for n, by_words in self.found.items():
            if not by_words:
                continue
            fs = _features(by_words, self.by)
            have = [(u, f) for u, f in zip(by_words, fs) if f is not None]
            if len(have) > SEEDS:
                m = np.stack([f for _, f in have])
                z = (m - m.mean(axis=0)) / np.maximum(m.std(axis=0), 1e-9)
                d = np.linalg.norm(z - np.median(z, axis=0), axis=1)
                have = [have[i] for i in sorted(np.argsort(d)[:SEEDS])]
            self.examples[n] = self.examples[n] + [u for u, _ in have]

    def about(self) -> Dict[str, List[str]]:
        """Each class's examples by name and key ("built-in" for a built-in vowel): what the model checks."""
        out = {n: ["built-in"] for n in self.built_in}
        for n, ex in self.examples.items():
            out[n] = [f"{getattr(u, 'key', '?')} {getattr(u, 'name', '')}".strip() for u in ex]
        return {n: out[n] for n in self.names}

    def _fit(self) -> None:
        self._trimmed()
        self.centre: Dict[str, np.ndarray] = {}
        self.points: Dict[str, np.ndarray] = {}
        self.spread: Dict[str, float] = {}
        feats = {n: [f for f in _features(ex, self.by) if f is not None] for n, ex in self.examples.items()}
        empty = [n for n, f in feats.items() if not f]
        if empty:
            what = ("formants" if self.by == "formants" else "timbre (mfcc_mean, mfcc_std)" if self.by == "timbre"
                    else "colour (mfcc_mean)" if self.by == "colour" else "those measures")
            raise ClassError(f"classes {', '.join(empty)}: no example has {what}")
        every = [f for fs in feats.values() for f in fs]
        if self.by == "formants" or not every:   # log Hz: one scale for all, no standardising
            self.mean, self.std = 0.0, 1.0
        else:
            m = np.stack(every)
            self.mean, self.std = m.mean(axis=0), np.maximum(m.std(axis=0), 1e-9)
        # each class is its examples, not their average: a sound is as near a class as it is to its NEAREST
        # examples (a kind with several faces, acoustic and electronic snares, keeps each face). The scale:
        # how far an example is from its own nearest fellow example (the class's spread)
        spreads = {}
        for n, fs in feats.items():
            z = (np.stack(fs) - self.mean) / self.std
            self.points[n] = z
            self.centre[n] = np.median(z, axis=0)
            if len(z) > 1:
                d = np.linalg.norm(z[:, None, :] - z[None, :, :], axis=2)
                np.fill_diagonal(d, np.inf)
                spreads[n] = float(np.median(d.min(axis=1)))
            else:
                spreads[n] = np.nan
        known = [s for s in spreads.values() if np.isfinite(s) and s > 0]
        if known:
            typical = float(np.median(known))
        else:   # one example each: half the distance between classes
            every_z = [p for pts in self.points.values() for p in pts]
            gaps = [np.linalg.norm(a - b) for i, a in enumerate(every_z) for b in every_z[i + 1:]]
            typical = 0.5 * float(np.median(gaps)) if gaps else 1.0
        for n, s in spreads.items():
            self.spread[n] = max(s if np.isfinite(s) and s > 0 else typical, SPREAD_FLOOR * typical, 1e-6)
        for n in self.built_in:   # in spreads of FORMANT_SPREAD on each formant
            self.spread[n] = FORMANT_SPREAD

    def distances(self, f: np.ndarray) -> Dict[str, float]:
        """Each class's distance from a feature vector, in that class's spreads: to its nearest examples (the
        mean distance to the NEAREST closest), or to the nearer voice of a built-in vowel."""
        out = {}
        z = (f - self.mean) / self.std
        for n in self.names:
            if n in self.built_in:
                out[n] = float(min(np.linalg.norm(z - voice) for voice in self.built_in[n])) / self.spread[n]
            else:
                d = np.sort(np.linalg.norm(self.points[n] - z, axis=1))[:NEAREST]
                out[n] = float(d.mean()) / self.spread[n]
        return out

    def measure(self, item: Any, f: Optional[np.ndarray] = None, f0: Optional[float] = None) -> Dict[str, Any]:
        """The item's class measures (keys())."""
        if f is None:
            f = _features([item], self.by)[0]
        out: Dict[str, Any] = {k: None for k in keys(self.spec)}
        if self.by == "formants" and f is not None:
            out["formant_f1"], out["formant_f2"] = round(float(np.exp(f[0])), 1), round(float(np.exp(f[1])), 1)
        if f is None:
            return out
        d = self.distances(f)
        order = sorted(d, key=d.get)
        for n in self.names:
            out[f"class_{n}"] = round(float(np.exp(-d[n] ** 2 / (2.0 * LIKE_SPREADS ** 2))), 4)
        best = order[0]
        second = d[order[1]] if len(order) > 1 else d[best] + 2.0 * LIKE_SPREADS
        clarity = (second - d[best]) / max(second + d[best], 1e-9)
        if self.by == "formants" and f0:   # a high voice: its F1 read less surely
            lo, hi, least = HIGH_F0
            clarity *= 1.0 - (1.0 - least) * float(np.clip((np.log(f0) - np.log(lo)) / (np.log(hi) - np.log(lo)), 0, 1))
        out["class"], out["class_clarity"] = best, round(float(np.clip(clarity, 0.0, 1.0)), 4)
        return out


_made: "OrderedDict[str, Classes]" = OrderedDict()


def _saved_key(u: Any) -> Any:
    """A unit's key as kept in a saved class: "<database>:<id>" always (another instance has another own database)."""
    corpus = getattr(u, "corpus", None)
    return f"{corpus.name}:{u.id}" if corpus is not None and getattr(corpus, "name", None) else getattr(u, "key", None)


def _auto(spec: Dict[str, Any]) -> bool:
    return isinstance(spec.get("of"), dict) and "auto" in spec["of"]


def made(spec: Dict[str, Any], level: Any = None, sources: Optional[Sequence[Any]] = None,
         pool: Optional[Sequence[Any]] = None) -> Classes:
    """The spec's Classes, made once per spec, level and databases (its examples searched once); with
    {"auto": k}, once per pool (its kinds are the pool's)."""
    mark = json.dumps([spec, level, sorted(str(getattr(s, "path", s)) for s in (sources or [])),
                       [str(getattr(u, "key", id(u))) for u in pool] if _auto(spec) and pool is not None else None],
                      sort_keys=True, default=str)
    if mark not in _made:
        if _auto(spec) and pool is None:
            raise ClassError('classes {"auto": k}: its kinds are found among what the role finds (a role\'s search)')
        _made[mark] = Classes(spec, level, sources, pool)
        if spec.get("save") and _auto(spec):
            _made[mark].save(spec["save"])
        while len(_made) > 32:
            _made.popitem(last=False)
    _made.move_to_end(mark)
    return _made[mark]


def classify(items: Sequence[Any], spec: Dict[str, Any], level: Any = None,
             sources: Optional[Sequence[Any]] = None) -> List[Dict[str, Any]]:
    """Each item's class measures (keys(spec)): units get them as their own measures too (unit["class"],
    unit.get("class_a")). items: database units or Sounds."""
    c = made(spec, level, sources, pool=list(items) if _auto(spec) else None)
    if c.by == "formants":   # read once: a Sound has no key to keep them by
        raw = [_formants(it) for it in items]
        feats = [None if r is None else np.log(np.asarray(r[:2])) for r in raw]
        funds = [None if r is None else r[2] for r in raw]
    else:
        feats, funds = _features(items, c.by), [None] * len(items)
    import audio_ext
    by_model = (c.by == "formants" and bool(c.names) and all(n in c.built_in for n in c.names)
                and audio_ext.taking("vowels") is not None)   # a user's trained vowel classifier (audio_ext)
    vowels = _vowels_at_once(items) if by_model else [None] * len(items)
    out = []
    for it, f, f0, v in zip(items, feats, funds, vowels):
        m = c.measure(it, f, f0)
        if by_model:
            _from_model(m, v, c.names)
        if hasattr(it, "values") and isinstance(getattr(it, "values"), dict):
            it.values.update(m)
        out.append(m)
    return out


def _vowels(item: Any) -> Any:
    """The vowel probabilities a user's extension gives ({"a": p, ...} or None), or audio_ext.CORE (none, or
    it failed): kept per unit, as the formants."""
    import audio_ext
    by = audio_ext.taking("vowels")
    if by is None:
        return audio_ext.CORE
    key = _item_key(item)
    mark = ("vowels", key, by)
    if key is not None:
        kept = _kept(mark, "p")
        if kept is not _NONE:
            return kept
    job = audio_ext.JOB_INPUT["vowels"]
    try:
        x = _mono(item, job["rate"], job["ms"])
    except Exception:  # noqa: BLE001 - an unreadable file: no vowel
        x = None
    got = audio_ext.replaced("vowels", x[:, None].astype(np.float32), job["rate"]) if x is not None and len(x) else None
    if got is not audio_ext.CORE and key is not None:
        _remember(mark, {"p": got})
    return got


def _from_model(m: Dict[str, Any], probs: Any, names: Sequence[str]) -> None:
    """The class measures from a classifier's shares (audio_ext.checked_vowels: each row's share of the vowel,
    the rest other vowels): class the likeliest, or None where the rows together are under ROWS_LEAST of it
    (another vowel: an English cup is not an a); class_<vowel> its share; class_clarity how far ahead of the
    next it is. Never made to sum to 1 over the rows: a vowel between rows or outside them reads unclear."""
    import audio_ext
    if probs is audio_ext.CORE:
        return
    sub = {n: float((probs or {}).get(n) or 0.0) for n in names}
    every = sum(float(v or 0.0) for v in (probs or {}).values())
    if not probs or sum(sub.values()) <= 0.0:
        m.update({"class": None, "class_clarity": None, **{f"class_{n}": None for n in names}})
        return
    order = sorted(names, key=lambda n: -sub[n])
    m["class"] = order[0] if every >= ROWS_LEAST else None
    for n in names:
        m[f"class_{n}"] = round(sub[n], 4)
    m["class_clarity"] = round(sub[order[0]] - (sub[order[1]] if len(order) > 1 else 0.0), 4)


def passes(item: Any, where: Dict[str, Any]) -> bool:
    """Whether a classified unit holds a where on class measures: a text (equal), a list of texts (one of
    them), [min, max] (None: open), {"min", "max"}."""
    values = item if isinstance(item, dict) else item.values
    for k, cond in where.items():
        v = values.get(k)
        if isinstance(cond, str):
            if v != cond:
                return False
            continue
        if isinstance(cond, list) and cond and all(isinstance(x, str) for x in cond):
            if v not in cond:
                return False
            continue
        lo, hi = (cond.get("min"), cond.get("max")) if isinstance(cond, dict) else \
            (cond[0], cond[1]) if isinstance(cond, (list, tuple)) and len(cond) == 2 else (cond, cond)
        if v is None or isinstance(v, str):
            return False
        if lo is not None and v < lo:
            return False
        if hi is not None and v > hi:
            return False
    return True
