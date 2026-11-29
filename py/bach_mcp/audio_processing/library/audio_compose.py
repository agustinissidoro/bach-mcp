"""audio_compose: sounds that remember where they come from, and the canvas they are placed on.

A Sound is samples with their story: the units of the database they were taken from (sources) and
everything done to them since (history). Every function of audio_treat and audio_core is a method,
without the samples and the rate:

    s = unit.sound(48000)                       from the corpus (audio_corpus)
    s = s.tune(unit["pitch"], 6000).stretch(1.5).decay(900)
    h, p = s.split()                            a function that gives several sounds gives several Sounds
    voiced = noise.cross(s, amount=0.8)         another Sound as an argument: its sources are kept too
    s.ms, s.samples, s.sr                       its length in ms, the float32 (frames, channels), the rate

A Canvas is the composed sound: Sounds placed in time.

    canvas.place(s, at_ms=0, gain_db=-3, pan=-0.3)      returns the ms where the sound ends
    canvas.end_ms                                        where the last placed sound ends
    canvas.master(lambda y: at.compress(y, sr, -20, 3))  run on the whole mix when rendered (glue, drive)

The canvas gives the result (render) and its manifest: every placement with its sources and its
history, which is what an export reads to find the original files again.

A recipe whose .json names material roles ("materials": {"hit": {"text": ..., "level": ...}}) takes
its material by role, so that the interface can show the role's candidates and choose among them.
A role searches every database the instance may use (its own and Freesound's, audio_corpus.corpora),
one list ranked together; "from": ["freesound"] keeps it to those; "not": "voice, music" ranks
away from those words, as the instance's negative prompt does for every role. Units are named by their key
(audio_corpus: 12 in the instance's own database, "freesound:12" in another):

    hit = audio_compose.material(p, "hit")             one unit: the chosen one, else one picked by seed
    voices = audio_compose.material(p, "voices", 12)   a list of 12

A run makes several options (the runner's batch: set_batch). Each option is the same code with
its own p["variation"], and material gives each option its own unit, the options' units as far apart
as the role's matches allow (variety: how far down its matches it may go; 0: every option takes the
first option's units). The first option takes what a single run takes.
"""

from __future__ import annotations

import inspect
import json
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

import audio_core as ac
import audio_treat as at

def set_rng(rng: Optional[np.random.Generator]) -> None:
    """The generator the treatments that take chances use when given none (audio_core's chances)."""
    ac._chances["rng"] = rng


def rng(p=None) -> np.random.Generator:
    """The random generator of this run, from the parameters `seed` and `variation` (0 and 1 when the
    panel has none) and the recipe's own seed: the same numbers make the same sound again, another
    variation another one. It starts again at each call; the worker starts it before every run, so
    treatments that take chances (granulate, freeze, a random search) use it too unless given their own."""
    return ac.start_chances(p)


FIND_KEYS = ("text", "level", "where", "near", "order", "limit", "per_file", "fields", "text_files")
STYLE_POOL = 10   # a role with "style": true: its search finds so many times its limit, the closest kept
_roles: Dict[str, Dict[str, Any]] = {}   # the recipe's material roles (its .json "materials")
_pins: Dict[str, List[Any]] = {}         # the units chosen for a role, by their key (12, "freesound:12")
_batch: Dict[str, Any] = {"option": 1, "options": 1, "variety": 1.0, "base": None}
_apart: Dict[tuple, list] = {}           # a batch's units far apart, by role: the same for each of its options
_taken: Dict[str, List[Any]] = {}        # the units material() gave this run, by role, in the order it gave them
FIND_LIMIT = 20                          # audio_corpus find's own limit


def set_batch(option: int = 1, options: int = 1, variety: float = 1.0, base: Optional[int] = None) -> None:
    """Which option of a run this is (1 .. options), how varied the options' material is (0..1) and the
    variation of the first option (base; None: the one p gives, less option - 1). The worker sets it
    before each option; the defaults are a single run."""
    _batch.update(option=max(1, int(option)), options=max(1, int(options)),
                  variety=min(1.0, max(0.0, float(variety))), base=None if base is None else int(base))


def batch() -> Dict[str, Any]:
    """{"option", "options", "variety", "base"}: the run's place in its batch (set_batch)."""
    return dict(_batch)


def set_materials(roles: Optional[Dict[str, Any]], pins: Optional[Dict[str, Any]] = None) -> None:
    """The recipe's roles and the units chosen for them (the worker and recompose set them before a run)."""
    _roles.clear()
    _roles.update(roles or {})
    _pins.clear()
    _taken.clear()
    for role, ids in (pins or {}).items():
        _pins[role] = [unit_key(i) for i in (ids if isinstance(ids, (list, tuple)) else [ids])]


def taken() -> Dict[str, List[Any]]:
    """{role: [unit keys]}: the units material() gave since the run began (set_materials), in the order it
    gave them: pinned in this order, a run gives the same units in the same places again."""
    return {role: list(keys) for role, keys in _taken.items()}


def unit_key(value: Any) -> Any:
    """A unit's key as given (12, "12", 12.0, "freesound:12"): an int, or "<database>:<id>"."""
    if isinstance(value, str) and ":" in value:
        return value.strip()
    return int(float(value))


def _role(name: str) -> Dict[str, Any]:
    if name not in _roles:
        raise KeyError(f"no material {name!r} in the recipe's .json (it has: {', '.join(_roles) or 'none'})")
    return _roles[name]


def candidates(name: str, corpus=None, fields=None, limit: Optional[int] = None) -> list:
    """The units the role's search finds, best first (audio_corpus's find with the role's keys) in every
    database the instance may use (or only those of the role's "from"; corpus: only that one), ranked
    together (audio_corpus.find_all); limit: as many as that instead of the role's own limit."""
    import audio_corpus
    role = _role(name)
    query = {k: v for k, v in role.items() if k in FIND_KEYS}
    if fields:
        query["fields"] = list(dict.fromkeys(list(query.get("fields") or []) + list(fields)))
    if limit is not None:
        query["limit"] = int(limit)
    if role.get("not"):   # what the role must not find, with the instance's negative prompt
        query["avoid"] = role["not"]
    reference = None
    if role.get("style"):   # the units closest to the style reference (not its own), among STYLE_POOL x as many found
        import audio_style
        reference = audio_style.reference()
        if reference is None:
            raise audio_corpus.CorpusError(f"material {name}: \"style\": true, but this instance has no "
                                           "style_reference (set it in Max: buffer_settings style_reference ...)")
        want = int(query.get("limit") or 20)
        query["limit"] = max(want * STYLE_POOL, 200)
    if corpus is not None:
        found = corpus.find(**query)
    else:
        sources = audio_corpus.corpora(role.get("from"))
        if not sources:
            raise audio_corpus.CorpusError("no database is among this instance's soundfile_sources")
        found = sources[0].find(**query) if len(sources) == 1 else audio_corpus.find_all(sources, **query)
    return found if reference is None else reference.rank(found, outside=True)[:want]


def _far_apart(units: list, count: int, start) -> list:
    """count of units, the first `start`, each next the farthest from those already taken (their files'
    CLAP embeddings, across databases; without them, another file before the same one again)."""
    import audio_corpus
    vectors = audio_corpus.unit_vectors(units)

    def place(u):
        return (u.corpus.path, u.file)
    taken = [start]
    gap = {u.key: np.inf for u in units}
    while len(taken) < min(count, len(units)):
        last = taken[-1]
        for u in units:
            if u.key in gap:
                a, b = vectors.get(place(u)), vectors.get(place(last))
                d = (1.0 - float(a @ b)) if a is not None and b is not None else (0.0 if place(u) == place(last) else 1.0)
                gap[u.key] = min(gap[u.key], d)
        for u in taken:
            gap.pop(u.key, None)
        if not gap:
            break
        best = max(units, key=lambda u: gap.get(u.key, -1.0))   # ties: the better match (units come best first)
        taken.append(best)
    return taken


def _scope_mark() -> str:
    """What the instance's settings make the searches find (audio_corpus.set_scope), as one string."""
    import audio_corpus
    parts = [getattr(audio_corpus, k, None) for k in ("_scope", "_lists", "_negative")]
    return json.dumps(parts, sort_keys=True, default=str)


def material(p, name: str, n: Optional[int] = None):
    """The material of a role: one unit, or a list of n. The units chosen for the role come first;
    the rest are picked from the role's search by p's seed and variation, and by the role's own name,
    so that choosing the material of one role never changes another's. In a batch of options
    (set_batch), each option's first unit is its own: the first option's is the one picked by seed,
    the others' as far apart from it and from each other as the role's matches allow (variety 0.5:
    among the role's own limit; 1: four times as many; 0: the first option's units for all)."""
    import zlib
    import audio_corpus
    role = _role(name)
    p = p or {}
    want = 1 if n is None else max(0, int(n))
    chosen = [audio_corpus.unit(k, role.get("fields")) for k in _pins.get(name, [])][:want]
    if len(chosen) < want:
        seed, variation = ac.seeds(p), int(p.get("variation", 1) or 0)   # seed: [recipe's, p's] or [p's]
        option, options, variety = _batch["option"], _batch["options"], _batch["variety"]
        base = _batch["base"] if _batch["base"] is not None else variation - (option - 1)
        found = [u for u in candidates(name) if u.key not in {c.key for c in chosen}]
        if not found and not chosen:
            raise audio_corpus.CorpusError(f"the material {name} found nothing: widen its search in the recipe's .json")
        if options > 1 and variety <= 0:   # every option as the first one
            variation = base
        first = np.random.default_rng([*seed, base, zlib.crc32(name.encode())]).permutation(len(found))
        if options > 1 and variety > 0 and found and option > 1:   # the first option: as a single run
            # the role's matches are in the key: another scope, use or exclude list, negative prompt, style
            # reference or a grown database finds other units, and the batch's far-apart ones are found again
            key = (name, json.dumps(role, sort_keys=True, default=str), tuple(c.key for c in chosen), tuple(seed), base,
                   options, variety, tuple(u.key for u in found), _scope_mark())
            if key not in _apart:
                limit = int(role.get("limit") or FIND_LIMIT)
                wide = max(options, int(round(limit * 4.0 ** (2.0 * variety - 1.0))))
                pool = [u for u in candidates(name, limit=wide) if u.key not in {c.key for c in chosen}] or found
                start = found[int(first[0])]
                pool = [start] + [u for u in pool if u.key != start.key]
                if len(_apart) > 64:
                    _apart.clear()
                _apart[key] = _far_apart(pool, options, start)
            mine = _apart[key][(option - 1) % len(_apart[key])]
            others = {u.key for u in _apart[key]} - {mine.key}
            chosen.append(mine)
            if len(chosen) < want:   # the rest of the option's units: by its own variation, not another option's
                rest = [u for u in found if u.key != mine.key and u.key not in others] or [u for u in found if u.key != mine.key]
                pick = np.random.default_rng([*seed, variation, zlib.crc32(name.encode())])
                chosen += [rest[i] for i in pick.permutation(len(rest))[:want - len(chosen)]]
        else:
            pick = first if variation == base else np.random.default_rng(
                [*seed, variation, zlib.crc32(name.encode())]).permutation(len(found))
            chosen += [found[i] for i in pick[:want - len(chosen)]]
    keys = _taken.setdefault(name, [])
    for u in chosen:
        u.role = name
        if u.key not in keys:
            keys.append(u.key)
    return chosen[0] if n is None else chosen


def source(x, sr: float) -> "Sound":
    """The instance's own sound (process's x) as a Sound: in a manifest it is "the source"."""
    return Sound(x, sr, [{"buffer": "source"}] if len(x) else [])


def _plain(value: Any) -> Any:
    """A value as a manifest can keep it."""
    if isinstance(value, Sound):
        return {"sound": [s.get("unit") for s in value.sources]}
    if isinstance(value, ac.Curve):
        return {"curve": value.about}
    if isinstance(value, np.ndarray):
        return f"<{value.size} values>"
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    if isinstance(value, float):
        return round(value, 4)
    if isinstance(value, (int, str, bool)) or value is None:
        return value
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return type(value).__name__


class Sound:
    def __init__(self, samples, sr: float, sources: Optional[List[Dict[str, Any]]] = None,
                 history: Optional[List[Dict[str, Any]]] = None) -> None:
        self.samples = np.ascontiguousarray(ac.as_frames(samples), dtype=np.float32)
        self.sr = float(sr)
        self.sources = list(sources or [])
        self.history = list(history or [])

    @property
    def ms(self) -> float:
        return len(self.samples) * 1000.0 / self.sr

    def at_rate(self, sr: float) -> np.ndarray:
        if int(sr) == int(self.sr) or not len(self.samples):
            return self.samples
        import soxr
        return soxr.resample(self.samples, self.sr, sr, quality="HQ").astype(np.float32)

    def _made(self, samples, op: str, args: Dict[str, Any], others: Sequence["Sound"]) -> "Sound":
        sources = list(self.sources)
        for o in others:
            sources += [s for s in o.sources if s not in sources]
        return Sound(samples, self.sr, sources, self.history + [{"op": op, **({"args": args} if args else {})}])

    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)
        fn = getattr(at, name, None) if name in at.__all__ else getattr(ac, name, None) if name in ac.__all__ else None
        if not callable(fn):
            raise AttributeError(f"a Sound has no {name}: not a function of audio_treat or audio_core")
        params = list(inspect.signature(fn).parameters.values())
        free = [p for p in params[1:] if p.name != "sr" and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)]
        star = next((p for p in params if p.kind == p.VAR_POSITIONAL), None)

        def call(*args, **kwargs):
            given: Dict[str, Any] = dict(zip([p.name for p in free], args))
            extra = list(args[len(free):])
            if extra and star is None:
                raise TypeError(f"{name}: {len(args)} values given, it takes {len(free)} ({', '.join(p.name for p in free)})")
            given.update(kwargs)
            others = [v for v in list(given.values()) + extra if isinstance(v, Sound)]
            sent = {k: (v.at_rate(self.sr) if isinstance(v, Sound) else v) for k, v in given.items()}
            if "sr" in [p.name for p in params]:
                sent["sr"] = self.sr
            if star is not None:   # at.fx(x, sr, *plugins)
                result = fn(self.samples, self.sr, *extra) if "sr" in [p.name for p in params] else fn(self.samples, *extra)
            else:
                result = fn(self.samples, **sent)
            logged = {k: _plain(v) for k, v in given.items() if k != "rng"}
            if extra:
                logged["plugins"] = [repr(e)[:80] for e in extra]
            if isinstance(result, (tuple, list)):
                return [self._made(r, name, {**logged, "part": i}, others) for i, r in enumerate(result)]
            if isinstance(result, np.ndarray) and result.ndim == 2:
                return self._made(result, name, logged, others)
            return result   # a number (loudness) or a curve (envelope)

        return call

    def slice(self, start_ms: float, end_ms: Optional[float] = None) -> "Sound":
        a = max(0, ac.ms(self.sr, start_ms))
        b = len(self.samples) if end_ms is None else min(len(self.samples), ac.ms(self.sr, end_ms))
        return self._made(self.samples[a:max(a, b)].copy(), "slice", {"start_ms": start_ms, "end_ms": end_ms}, [])

    def gain(self, decibels: float) -> "Sound":
        return self._made(self.samples * ac.db(decibels), "gain", {"decibels": decibels}, [])

    def then(self, other: "Sound", crossfade_ms: float = 0.0) -> "Sound":
        """This sound, then the other one, overlapping by crossfade_ms (equal power; no longer than the
        shorter of the two)."""
        b = other.at_rate(self.sr)
        c = max(self.samples.shape[1], b.shape[1])
        a, b = ac.channels(self.samples, c).copy(), ac.channels(b, c).copy()
        n = int(min(ac.ms(self.sr, crossfade_ms), len(a), len(b)))
        if n:
            t = np.linspace(0.0, np.pi / 2, n, dtype=np.float32)[:, None]
            a[len(a) - n:] *= np.cos(t)
            b[:n] *= np.sin(t)
        out = np.zeros((len(a) + len(b) - n, c), dtype=np.float32)
        out[:len(a)] = a
        out[len(a) - n:] += b
        return self._made(out, "then", {"other": _plain(other), "crossfade_ms": crossfade_ms}, [other])

    def __repr__(self) -> str:
        return f"<Sound {self.ms:.0f} ms, {self.samples.shape[1]} ch, {len(self.sources)} source(s), {len(self.history)} step(s)>"


# ── Layers ─────────────────────────────────────────────────────────────── #
# A sound is made of layers, and which layers depends on the sound: a struck bell may be its strike,
# its partials and its hum; a snake through sand six or seven textures stacked. A layer is named and
# said in words by the recipe (its .json "layers", or canvas.layer(name, text=...)), takes its own
# material and its own treatment, and is measured alone by the listen test.

_layers: Dict[str, Dict[str, Any]] = {}   # the recipe's .json "layers": {name: {"text", ...}}


def set_layers(layers: Optional[Dict[str, Any]]) -> None:
    """The recipe's layers as its .json declares them (the worker sets them before a run)."""
    _layers.clear()
    _layers.update({str(k): dict(v) if isinstance(v, dict) else {"text": str(v)} for k, v in (layers or {}).items()})


def declared_layers() -> Dict[str, Dict[str, Any]]:
    return {k: dict(v) for k, v in _layers.items()}


TAIL_DB = -60.0   # what goes past a fixed length louder than this is faded inside it, not cut


class Canvas:
    def __init__(self, sr: float = 48000, channels: int = 2, length_ms: Optional[float] = None, *,
                 name: str = "", text: str = "", gain_db: float = 0.0, pan=None) -> None:
        """length_ms: the render lasts exactly this long (what goes past it is faded out and cut,
        silence fills up to it); None: as long as what was placed, the silent end cut.
        A canvas made by canvas.layer() is a layer: name, text (what it sounds like alone), gain_db, pan."""
        self.sr, self.channels = float(sr), int(channels)
        self.length_ms = None if length_ms is None else max(0.0, float(length_ms))
        self.name, self.text, self.gain_db, self.pan = str(name), str(text or ""), float(gain_db), pan
        self.parent: Optional["Canvas"] = None
        self.layers: Dict[str, "Canvas"] = {}
        self._own: List[tuple] = []           # (placement, samples) of this canvas itself
        self._master: List[Any] = []
        self.mastered: List[str] = []

    # what is on it
    @property
    def path(self) -> str:
        """"" for the canvas itself, "sand" for a layer, "sand/grains" for a layer of a layer."""
        if self.parent is None:
            return ""
        return f"{self.parent.path}/{self.name}" if self.parent.path else self.name

    @property
    def placed(self) -> List[Dict[str, Any]]:
        """Every placement, this canvas's and its layers' (each says its "layer")."""
        out = [p for p, _ in self._own]
        for lay in self.layers.values():
            out += lay.placed
        return out

    @property
    def end_ms(self) -> float:
        return max((p["at_ms"] + p["duration_ms"] for p in self.placed), default=0.0)

    def all_layers(self) -> List["Canvas"]:
        """Its layers, and theirs, in the order they were made."""
        out: List[Canvas] = []
        for lay in self.layers.values():
            out += [lay] + lay.all_layers()
        return out

    def layer(self, name: str, text: Optional[str] = None, gain_db: Optional[float] = None, pan=None) -> "Canvas":
        """A layer of the sound: a canvas of its own on the same time line, with its own sounds
        (layer.place), its own chain (layer.master: one room for all its grains, a compression on it
        alone) and its own level and side, mixed into this one. text: what it sounds like alone, in
        words of hearing (default: the recipe's .json "layers" say it); the listen test measures each
        layer alone against it. The same name again gives the same layer; a layer may have layers."""
        name = str(name).strip()
        if not name or "/" in name:
            raise ValueError("a layer's name: a word or a few, without /")
        lay = self.layers.get(name)
        if lay is None:
            path = f"{self.path}/{name}" if self.path else name
            said = _layers.get(path) or _layers.get(name) or {}
            lay = Canvas(self.sr, self.channels, None, name=name, text=said.get("text", ""))
            lay.parent = self
            self.layers[name] = lay
        if text is not None:
            lay.text = str(text)
        if gain_db is not None:
            lay.gain_db = float(gain_db)
        if pan is not None:
            lay.pan = pan
        return lay

    def place(self, sound: Sound, at_ms: float = 0.0, gain_db: float = 0.0, pan: Optional[float] = None,
              fade_in_ms: float = 2.0, fade_out_ms: float = 10.0, label: str = "", layer: Optional[str] = None) -> float:
        """The sound on the canvas from at_ms (short fades against clicks); layer: into that layer
        (canvas.layer(layer).place(...)). Returns where it ends, in ms."""
        if layer is not None:
            return self.layer(layer).place(sound, at_ms, gain_db, pan, fade_in_ms, fade_out_ms, label)
        if not isinstance(sound, Sound):
            raise TypeError("place a Sound (unit.sound(), or a Sound made from one), so that its sources are kept")
        x = sound.at_rate(self.sr)
        x = at.pan(x, pan, sr=self.sr) if pan is not None and self.channels == 2 else ac.channels(x, self.channels)
        x = ac.fade(x * ac.db(gain_db), self.sr, fade_in_ms, fade_out_ms)
        at_ms = max(0.0, float(at_ms))
        entry = {"at_ms": round(at_ms, 2), "duration_ms": round(len(x) * 1000.0 / self.sr, 2),
                 "gain_db": round(float(gain_db), 2), "pan": _plain(pan), **({"label": label} if label else {}),
                 **({"layer": self.path} if self.path else {}), "sources": sound.sources, "history": sound.history}
        self._own.append((entry, x))
        return at_ms + len(x) * 1000.0 / self.sr

    def master(self, fn, label: str = "") -> None:
        """fn(samples) -> samples, run on the whole mix when it is rendered (on a layer: on that layer
        alone), after the ones given before and before the peak trim: what binds the sounds together (a
        glue compression, a drive over everything, a room, a last filter):
        canvas.master(lambda y: at.compress(y, sr, -20, 3))."""
        if not callable(fn):
            raise TypeError("master: a function of the mixed samples")
        self._master.append(fn)
        self.mastered.append(label or getattr(fn, "__name__", "master"))

    # making the sound
    def _chances(self, base: int):
        """The chances the chains take (room, drift ...), one stream per layer: muting one layer never
        changes another's room, and rendering again gives the same sound."""
        import zlib
        ac._chances["rng"] = np.random.default_rng([base, zlib.crc32(self.path.encode())])

    def _chain(self, y: np.ndarray, base: int, total: Optional[int]) -> np.ndarray:
        """y through this canvas's master functions; total: the length it must keep (what passes it is
        faded inside it when it is heard)."""
        self._chances(base)
        for fn in self._master:
            done = ac.channels(np.nan_to_num(ac.as_frames(fn(y))), self.channels).astype(np.float32)
            y = done if total is None else _cut(done, total, self.sr, self.length_ms)
        return np.ascontiguousarray(y, dtype=np.float32)

    def _mix(self, base: int, mute: frozenset, total: Optional[int]) -> np.ndarray:
        """Its own sounds and its layers (each through its own chain, level and side), as long as all of
        it (total None) or exactly total frames."""
        parts = [(ac.ms(self.sr, p["at_ms"]), x) for p, x in self._own]
        for lay in self.layers.values():
            if lay.path in mute or lay.name in mute:
                continue
            parts.append((0, lay._bus(base, mute)))
        n = max((a + len(x) for a, x in parts), default=0) if total is None else total
        out = np.zeros((n, self.channels), dtype=np.float32)
        for a, x in parts:
            if a < n:
                out[a:a + len(x)] += x[:n - a]
        return out

    def _bus(self, base: int, mute: frozenset) -> np.ndarray:
        """A layer as its parent mixes it: its mix, its chain, its level, its side."""
        y = self._chain(self._mix(base, mute, None), base, None)
        y = y * ac.db(self.gain_db)
        if self.pan is not None and self.channels == 2:
            y = at.pan(y, self.pan, sr=self.sr)
        return y.astype(np.float32)

    def render(self, peak_db: float = -1.0, silence_db: float = -80.0, mute=()) -> np.ndarray:
        """Everything placed, each layer through its own chain, mixed, then through the canvas's own chain.
        A mix that would clip is brought down to peak_db (said in the manifest); with no length_ms the
        silence left at the end is cut. mute: names of layers left out (the listen test's "without it")."""
        mute = frozenset([mute] if isinstance(mute, str) else mute)
        kept = ac._chances.get("rng")
        if not hasattr(self, "_base"):   # this run's chances, drawn once: every render of it is the same sound
            self._base = int(ac.chances(None).integers(2 ** 31))
        try:
            total = None if self.length_ms is None else ac.ms(self.sr, self.length_ms)
            out = self._mix(self._base, mute, None)
            if total is not None:
                out = _cut(out, total, self.sr, self.length_ms)
            out = self._chain(out, self._base, total)
        finally:
            ac._chances["rng"] = kept
        peak = float(np.max(np.abs(out))) if out.size else 0.0
        trim = 0.0
        if peak > ac.db(peak_db):
            trim = round(peak_db - ac.to_db(peak), 2)
            out = out * ac.db(trim)
        loud = np.nonzero(np.abs(out).max(axis=1) > ac.db(silence_db))[0] if out.size else []
        if len(loud) and self.length_ms is None:
            out = ac.fade(out[:min(len(out), loud[-1] + 1 + ac.ms(self.sr, 50))], self.sr, 0, 50)
        if not mute:
            self.trim_db, self.rendered_ms = trim, round(len(out) * 1000.0 / self.sr, 2)
        return np.ascontiguousarray(out, dtype=np.float32)

    def stems(self, frames: Optional[int] = None) -> Dict[str, np.ndarray]:
        """{layer path: the layer alone, as it is mixed (its chain, level, side), from the start}: every
        layer and every layer of a layer; "" for the sounds placed on the canvas itself, when there are
        any. frames: each as long as that."""
        kept = ac._chances.get("rng")
        if not hasattr(self, "_base"):
            self._base = int(ac.chances(None).integers(2 ** 31))
        out: Dict[str, np.ndarray] = {}
        try:
            if self._own:
                bare = Canvas(self.sr, self.channels)
                bare._own = list(self._own)
                out[""] = bare._mix(self._base, frozenset(), None)
            for lay in self.all_layers():
                out[lay.path] = lay._bus(self._base, frozenset())
        finally:
            ac._chances["rng"] = kept
        if frames is not None:
            out = {k: np.pad(v[:frames], ((0, max(0, frames - len(v))), (0, 0))) for k, v in out.items()}
        return out

    def manifest(self) -> Dict[str, Any]:
        placed = self.placed
        files = sorted({s["path"] for p in placed for s in p["sources"] if "path" in s})
        if not hasattr(self, "rendered_ms"):
            self.render()
        layers = {lay.path: {**({"text": lay.text} if lay.text else {}), "gain_db": lay.gain_db, "pan": _plain(lay.pan),
                             "sounds": len(lay._own), **({"master": list(lay.mastered)} if lay.mastered else {})}
                  for lay in self.all_layers()}
        return {"sr": self.sr, "channels": self.channels, "duration_ms": getattr(self, "rendered_ms", round(self.end_ms, 2)),
                "trim_db": getattr(self, "trim_db", 0.0), "files": files, "placed": placed,
                **({"layers": layers} if layers else {}), **({"master": list(self.mastered)} if self.mastered else {})}


def _cut(y: np.ndarray, total: int, sr: float, length_ms: Optional[float]) -> np.ndarray:
    """y exactly total frames: what goes past it, when heard (over TAIL_DB), faded out inside it."""
    if len(y) > total:
        heard = float(np.max(np.abs(y[total:]))) > ac.db(TAIL_DB) if len(y) > total else False
        y = y[:total]
        if heard:
            y = ac.fade(y, sr, 0, min((length_ms or total * 1000.0 / sr) * 0.1, 1000.0))
    elif len(y) < total:
        y = np.pad(y, ((0, total - len(y)), (0, 0)))
    return y


def manifest_of(result) -> Optional[Dict[str, Any]]:
    """What a result is made of, when it says so: a Canvas's manifest, a Sound's as one placement."""
    if isinstance(result, Canvas):
        return result.manifest()
    if isinstance(result, Sound):
        files = sorted({s["path"] for s in result.sources if "path" in s})
        return {"sr": result.sr, "channels": result.samples.shape[1], "duration_ms": round(result.ms, 2), "trim_db": 0.0,
                "files": files, "placed": [{"at_ms": 0.0, "duration_ms": round(result.ms, 2), "gain_db": 0.0, "pan": None,
                                            "sources": result.sources, "history": result.history}]}
    return None


# ── Toward: a found sound transformed to come closer ───────────────────── #
# A sound from the database is rarely exactly what a layer needs, and is often close: transformed it
# can come closer still. Its pitch and length are put where the layer wants them; its colour is moved
# by trying ways (the formants, a tilt, the spectrum of a sound that has the colour, cross-synthesis,
# a resonant body imprinted, its gesture remade from the other's spectral shapes) and measuring each
# against the target, as the database's own searches measure: closeness says how close.

MEASURE_MS = 10000.0   # a sound is measured on its first 10 s
REFERENCE_MS = 4000.0  # the sound found for the words (the colour they name) is used on its first 4 s
_toward: Dict[tuple, Dict[str, Any]] = {}   # what toward chose, by sound and target: later runs apply it at once
_spread: Dict[tuple, np.ndarray] = {}       # the database's files against a target, sorted (closeness's scale)


def _measurer():
    """The database whose CLAP measures closeness (its searches' own space), or None."""
    import audio_corpus
    try:
        c = audio_corpus.corpus()
        c.clap()
        return c
    except Exception:  # noqa: BLE001 — no database, no CLAP: words cannot be measured
        return None


def _as_sound(value, sr: Optional[float]) -> "Sound":
    if isinstance(value, Sound):
        return value
    if hasattr(value, "sound") and hasattr(value, "key"):   # a unit of audio_corpus
        return value.sound(sr or 48000.0)
    if isinstance(value, np.ndarray):
        if sr is None:
            raise ValueError("samples need their rate (sr=)")
        return Sound(value, sr)
    raise TypeError("a Sound, a unit or samples")


def _target(target, sr: Optional[float]) -> Dict[str, Any]:
    """A target as {"text", "like", "pitch", "duration_ms", "centroid_mean"} (those given)."""
    if isinstance(target, str):
        return {"text": target}
    if isinstance(target, Canvas):
        if not target.text:
            raise ValueError(f"the layer {target.path or 'canvas'} has no text: say what it sounds like")
        return {"text": target.text}
    if isinstance(target, dict):
        unknown = [k for k in target if k not in ("text", "like", "pitch", "duration_ms", "centroid_mean")]
        if unknown:
            raise ValueError(f"toward: no target key {', '.join(unknown)} (text like pitch duration_ms centroid_mean)")
        out = dict(target)
        if out.get("like") is not None:
            out["like"] = _as_sound(out["like"], sr)
        return out
    return {"like": _as_sound(target, sr)}


def _centroid(s: "Sound") -> Optional[float]:
    x = ac.mono(s.samples[:ac.ms(s.sr, MEASURE_MS)]).astype(np.float64)
    if len(x) < 256:
        return None
    n = min(2048, len(x))
    S = np.abs(np.fft.rfft(x[:len(x) // n * n].reshape(-1, n) * np.hanning(n), axis=1))
    f = np.fft.rfftfreq(n, 1.0 / s.sr)
    energy = S.sum(axis=1)
    loud = energy > energy.max() * 1e-3 if energy.max() > 0 else energy > 0
    if not loud.any():
        return None
    return float((S[loud] * f).sum() / max(S[loud].sum(), 1e-12))


def _sorted_against(corpus, key: tuple, vector: np.ndarray) -> np.ndarray:
    if key not in _spread:
        _, matrix, _ = corpus._space(len(vector))
        if len(_spread) > 64:
            _spread.clear()
        _spread[key] = np.sort(matrix @ vector)
    return _spread[key]


def _embedding(corpus, s: "Sound") -> np.ndarray:
    return corpus.centred(corpus.sound_embedding(s.samples[:ac.ms(s.sr, MEASURE_MS)], s.sr))


def closeness(sound, target, sr: Optional[float] = None) -> Optional[float]:
    """How close a sound (a Sound, a unit, samples with sr) is to a target, 0..1, or None when nothing
    of it can be measured. target: words ("dry scales sliding over sand"); a sound (like); a layer (its
    text); or {"text", "like", "centroid_mean" (Hz), "duration_ms"} for several at once (their mean).
    Words and sounds on the database's scale: 0.9 = closer to them than 90% of the database's files.
    Brightness and length: 1 on the target, 0 two octaves or four times away."""
    s = _as_sound(sound, sr)
    t = _target(target, s.sr)
    parts: List[float] = []
    corpus = _measurer() if (t.get("text") or t.get("like") is not None) else None
    if corpus is not None and len(s.samples):
        try:
            e = _embedding(corpus, s)
            if t.get("text"):
                w = corpus._words(t["text"])
                files = _sorted_against(corpus, ("text", t["text"]), w)
                parts.append(float(np.searchsorted(files, float(e @ w)) / max(len(files), 1)))
            if t.get("like") is not None:
                r = _embedding(corpus, t["like"])
                files = _sorted_against(corpus, ("like", id(t["like"]), len(t["like"].samples)), r)
                parts.append(float(np.searchsorted(files, float(e @ r)) / max(len(files), 1)))
        except Exception:  # noqa: BLE001 — an empty or odd sound: not measured
            pass
    if t.get("centroid_mean"):
        c = _centroid(s)
        if c:
            parts.append(max(0.0, 1.0 - abs(np.log2(c / float(t["centroid_mean"]))) / 2.0))
    if t.get("duration_ms") and s.ms > 0:
        parts.append(max(0.0, 1.0 - abs(np.log2(s.ms / float(t["duration_ms"]))) / 2.0))
    return round(float(np.mean(parts)), 3) if parts else None


def _reference(t: Dict[str, Any], s: "Sound", exclude) -> Optional["Sound"]:
    """The sound whose colour the ways borrow: the target's own (like), else the database's best match
    for the words (its first REFERENCE_MS), never the sound's own unit."""
    if t.get("like") is not None:
        return t["like"].slice(0, REFERENCE_MS)
    if not t.get("text"):
        return None
    corpus = _measurer()
    if corpus is None:
        return None
    try:
        for u in corpus.find(text=t["text"], limit=6, per_file=1):
            if u.key not in exclude and u.duration_ms >= 50:
                r = u.sound(s.sr).slice(0, REFERENCE_MS)
                r.sources = [{**src, "role": "toward"} for src in r.sources]
                return r
    except Exception:  # noqa: BLE001
        return None
    return None


WAYS = ("formant", "tilt", "spectrum", "cross", "imprint", "recompose")


def _ways(s: "Sound", t: Dict[str, Any], ref: Optional["Sound"], most: float, ways) -> List[tuple]:
    """[(label, fn() -> Sound)]: what may bring s closer, as strong as `most` allows."""
    want = set(WAYS if ways is None else ways)
    out: List[tuple] = []
    c = _centroid(s) if t.get("centroid_mean") else None
    if "formant" in want:
        if c and t.get("centroid_mean"):
            cents = float(np.clip(1200 * np.log2(float(t["centroid_mean"]) / c), -900 * most, 900 * most))
            out.append((f"formant {cents:+.0f} c", lambda cents=cents: s.formant(cents)))
        else:
            for cents in (-450 * most, 450 * most):
                out.append((f"formant {cents:+.0f} c", lambda cents=cents: s.formant(cents)))
    if "tilt" in want:
        for label, kind, hz, sign in (("darker", "highshelf", 2500.0, -1), ("brighter", "highshelf", 2500.0, 1),
                                      ("heavier", "lowshelf", 250.0, 1)):
            db = sign * 9.0 * most
            out.append((f"{label} ({kind} {hz:g} Hz {db:+.0f} dB)",
                        lambda kind=kind, hz=hz, db=db: s.filter(kind, hz, 0.707, db)))
    if ref is not None:
        if "spectrum" in want:
            for amount in (0.5 * most, most):
                out.append((f"spectrum of the reference {amount:.2f}", lambda a=amount: s.match_spectrum(ref, a)))
        if "cross" in want:
            for amount in (0.5 * most, most):
                out.append((f"cross with the reference {amount:.2f}", lambda a=amount: s.cross(ref, a)))
        if "imprint" in want:
            out.append((f"reference imprinted {0.6 * most:.2f}", lambda: s.imprint(ref, 0.6 * most)))
        if "recompose" in want and s.ms >= 100 and ref.ms >= 100:
            out.append(("gesture remade of the reference's shapes", lambda: s.recompose(ref, 8, 60)))
    return out


def _key_of(s: "Sound") -> tuple:
    import zlib
    step = max(1, len(s.samples) // 4096)
    return (tuple(str(src.get("unit")) for src in s.sources), s.samples.shape, int(s.sr),
            zlib.crc32(np.ascontiguousarray(s.samples[::step]).tobytes()), len(s.history))


def toward(sound, target, sr: Optional[float] = None, ways=None, most: float = 1.0, keep: float = 0.02) -> "Sound":
    """The sound transformed to come closer to the target (see closeness for the targets). First its
    place: tuned to the target's "pitch" (midicents; from a unit's own pitch) and fitted to its
    "duration_ms". Then its colour: each of the ways (WAYS; ways= a few of them) is tried at amounts up
    to `most` (0..1), each result measured, and the closest kept, when it is closer than the sound as
    found by `keep` (else the sound as found). For words, the colour is borrowed from the database's
    best match for them. The history says which way, the closeness before and after, and every try.
    What was chosen is remembered: the same sound toward the same target is not measured again."""
    unit = sound if hasattr(sound, "key") and hasattr(sound, "sound") else None
    s = _as_sound(sound, sr)
    t = _target(target, s.sr)
    most = float(np.clip(most, 0.0, 1.0))
    if t.get("pitch") is not None and unit is not None:
        has = unit.get("pitch") if hasattr(unit, "get") else None
        if has is not None and (unit.get("pitched", 1) or 0) >= 0.5:
            s = s.tune(float(has), float(t["pitch"]))
    if t.get("duration_ms") and s.ms > 0 and abs(np.log2(s.ms / float(t["duration_ms"]))) > 0.05:
        s = s.fit(float(t["duration_ms"]))
    colour = {k: v for k, v in t.items() if k in ("text", "like", "centroid_mean")}
    if not colour or most <= 0:
        return s
    key = (_key_of(s), json.dumps({k: (v if k != "like" else _key_of(v)) for k, v in colour.items()}, default=str),
           None if ways is None else tuple(ways), round(most, 3), keep)
    chosen = _toward.get(key)
    exclude = {src.get("unit") for src in s.sources}
    ref = None
    if chosen is None:
        before = closeness(s, colour)
        if before is None:
            return s._made(s.samples, "toward", {"target": _plain_target(colour), "measured": False}, [])
        ref = _reference(colour, s, exclude)
        level = at.loudness(s.samples, s.sr)
        tried: Dict[str, float] = {"as found": before}
        best, best_sound = "as found", None
        for label, fn in _ways(s, colour, ref, most, ways):
            try:
                y = fn()
                y = Sound(at.match_loudness(y.samples, y.sr, level), y.sr, y.sources, y.history)
                score = closeness(y, colour)
            except Exception:  # noqa: BLE001 — a way that cannot treat this sound is not taken
                continue
            if score is None:
                continue
            tried[label] = score
            if score > tried[best] and (best != "as found" or score >= before + keep):
                best, best_sound = label, y
        chosen = {"way": best, "before": before, "after": tried[best], "tried": tried,
                  "reference": [src.get("unit") for src in ref.sources] if ref is not None else None}
        if len(_toward) > 256:
            _toward.clear()
        _toward[key] = chosen
        result = best_sound if best_sound is not None else s
    else:   # chosen before: done again, not measured
        result = s
        if chosen["way"] != "as found":
            ref = _reference(colour, s, exclude)
            fn = dict(_ways(s, colour, ref, most, ways)).get(chosen["way"])
            if fn is not None:
                y = fn()
                result = Sound(at.match_loudness(y.samples, y.sr, at.loudness(s.samples, s.sr)), y.sr, y.sources, y.history)
    record = {"target": _plain_target(colour), "way": chosen["way"], "before": chosen["before"], "after": chosen["after"],
              "tried": chosen["tried"], **({"reference": chosen["reference"]} if chosen.get("reference") else {})}
    return Sound(result.samples, result.sr, result.sources, s.history + [{"op": "toward", "args": record}])


def _plain_target(t: Dict[str, Any]) -> Dict[str, Any]:
    return {k: (_plain(v) if k == "like" else v) for k, v in t.items()}


__all__ = ["Sound", "Canvas", "rng", "source", "set_rng", "manifest_of", "material", "candidates", "set_materials", "unit_key",
           "set_batch", "batch", "taken", "set_layers", "declared_layers", "closeness", "toward", "WAYS"]
