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
import os
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

import audio_core as ac
import audio_treat as at
import audio_engines as ae

def set_rng(rng: Optional[np.random.Generator]) -> None:
    """The generator the treatments that take chances use when given none (audio_core's chances)."""
    ac._chances["rng"] = rng


def rng(p=None) -> np.random.Generator:
    """The random generator of this run, from the parameters `seed` and `variation` (0 and 1 when the
    panel has none) and the recipe's own seed: the same numbers make the same sound again, another
    variation another one. It starts again at each call; the worker starts it before every run, so
    treatments that take chances (granulate, freeze, a random search) use it too unless given their own."""
    return ac.start_chances(p)


FIND_KEYS = ("text", "level", "where", "near", "order", "limit", "per_file", "fields", "text_files", "kind")
STYLE_POOL = 10   # a role with "style": true: its search finds so many times its limit, the closest kept
_roles: Dict[str, Dict[str, Any]] = {}   # the recipe's material roles (its .json "materials")
_pins: Dict[str, List[Any]] = {}         # the units chosen for a role, by their key (12, "freesound:12")
_batch: Dict[str, Any] = {"option": 1, "options": 1, "variety": 1.0, "base": None, "kept": None}
_apart: Dict[tuple, list] = {}           # a batch's units far apart, by role: the same for each of its options
_taken: Dict[str, List[Any]] = {}        # the units material() gave this run, by role, in the order it gave them
ROLE_LIMIT = 40     # a role that names no limit: so many matches (the better half of them picked from)
ROLE_PER_FILE = 2   # a role that names no per_file: at most so many units of one file (a file's sections
                    # and attacks sound alike: without it a few files fill the whole pool)


def _role_limit(role: Dict[str, Any]) -> int:
    return int(role.get("limit") or ROLE_LIMIT)


def set_batch(option: int = 1, options: int = 1, variety: float = 1.0, base: Optional[int] = None,
              kept: Optional[int] = None) -> None:
    """Which option of a run this is (1 .. options), how varied the options' material is (0..1) and the
    variation of the first option (base; None: the one p gives, less option - 1). The worker sets it
    before each option; the defaults are a single run."""
    _batch.update(option=max(1, int(option)), options=max(1, int(options)),
                  variety=min(1.0, max(0.0, float(variety))), base=None if base is None else int(base),
                  kept=None if kept is None else max(1, int(kept)))
    # kept: an explored batch renders `options` versions but keeps only so many: candidates are tried for
    # those (two each), not for every version, so that its first option comes quickly


def batch() -> Dict[str, Any]:
    """{"option", "options", "variety", "base"}: the run's place in its batch (set_batch)."""
    return dict(_batch)


def set_materials(roles: Optional[Dict[str, Any]], pins: Optional[Dict[str, Any]] = None) -> None:
    """The recipe's roles and the units chosen for them (the worker and recompose set them before a run)."""
    _roles.clear()
    _roles.update(roles or {})
    _pins.clear()
    _taken.clear()
    _selection.clear()
    for role, ids in (pins or {}).items():
        _pins[role] = [unit_key(i) for i in (ids if isinstance(ids, (list, tuple)) else [ids])]


def start_run() -> None:
    """A run begins (the worker, before the recipe's code): material() starts each role from its first
    unit again, as the run before did."""
    _taken.clear()
    _selection.clear()


def taken() -> Dict[str, List[Any]]:
    """{role: [unit keys]}: the units material() gave since the run began (set_materials), in the order it
    gave them: pinned in this order, a run gives the same units in the same places again."""
    return {role: list(keys) for role, keys in _taken.items()}


def unit_key(value: Any) -> Any:
    """A unit's key as given (12, "12", 12.0, "freesound:12"): an int, or "<database>:<id>"."""
    if isinstance(value, str) and ":" in value:
        return value.strip()
    return int(float(value))


def plan_role(name: str, p: Optional[Dict[str, Any]] = None) -> str:
    """The role material(p, name) takes: the current plan's own (a role whose "of" is name and whose
    "plan" is p["plan"]: the recipe's "plans" entries of a role, made into roles by the tool), else name."""
    plan = str((p or {}).get("plan") or "")
    if plan:
        for role, spec in _roles.items():
            if isinstance(spec, dict) and spec.get("of") == name and plan in role_plans(spec):
                return role
    return name


def _role(name: str) -> Dict[str, Any]:
    if name not in _roles:
        raise KeyError(f"no material {name!r} in the recipe's .json (it has: {', '.join(_roles) or 'none'})")
    return _roles[name]


def candidates(name: str, corpus=None, fields=None, limit: Optional[int] = None, text: Optional[str] = None,
               own_only: bool = True) -> list:
    """The units the role's search finds, best first (audio_corpus's find with the role's keys) in every
    database the instance may use (or only those of the role's "from"; corpus: only that one), ranked
    together (audio_corpus.find_all); limit: as many as that instead of the role's own limit; text:
    these words instead of the role's own. When the user chose files for the role's layer (use_only_layer,
    the panel's use only tab), only those (own_only False: as if none were chosen)."""
    import audio_corpus
    role = _role(name)
    chosen = audio_corpus.only_for(role.get("layer"), name) if own_only else None
    if chosen is not None:
        with audio_corpus.only_paths(chosen):
            return candidates(name, corpus, fields, limit, text, own_only=False)
    query = {k: v for k, v in role.items() if k in FIND_KEYS}
    query["limit"] = _role_limit(role)
    if "per_file" not in role:   # "per_file": null or 0 in the role: as many of a file as match
        query["per_file"] = ROLE_PER_FILE
    if fields:
        query["fields"] = list(dict.fromkeys(list(query.get("fields") or []) + list(fields)))
    if limit is not None:
        query["limit"] = int(limit)
    if text is not None:
        query["text"] = text
    if role.get("not"):   # what the role must not find, with the instance's negative prompt
        query["avoid"] = role["not"]
    reference = None
    if role.get("style"):   # the units closest to the style reference (not its own), among STYLE_POOL x as many found
        import audio_style
        reference = audio_style.reference()
        if reference is None:
            raise audio_corpus.CorpusError(f"material {name}: \"style\": true, but this instance has no "
                                           "style_reference (set it in Max: buffer_settings style_reference ...)")
        want = int(query.get("limit") or ROLE_LIMIT)
        query["limit"] = max(want * STYLE_POOL, 200)
    if corpus is None:
        sources = audio_corpus.corpora(role.get("from"))
        if not sources:
            raise audio_corpus.CorpusError("no database is among this instance's soundfile_sources")
    try:   # a search refused (a level, a descriptor) names its role
        if corpus is not None:
            found = corpus.find(**query)
        else:
            found = sources[0].find(**query) if len(sources) == 1 else audio_corpus.find_all(sources, **query)
    except audio_corpus.CorpusError as exc:
        raise audio_corpus.CorpusError(f"material {name}: {exc}") from None
    return found if reference is None else reference.rank(found, outside=True)[:want]


GATE_DROP = 0.25   # the one gate by the words: of a search's matches, this share at the bottom is left out


def _gate(units: list, start=None) -> list:
    """The units a choice may take: a search's matches less its tail (GATE_DROP of them, each database
    judged by its own matches: Freesound's are not measured against another's). The words decide only
    what may be taken, once, loosely: how well each matches never weighs the choice again, which would
    pull every option toward the most typical sound for the words. Without similarities all of them;
    start (a unit) is always kept."""
    sims = [u.similarity for u in units if getattr(u, "similarity", None) is not None]
    if len(sims) < 4:
        return list(units)
    groups: Dict[Any, list] = {}
    for u in units:
        if getattr(u, "similarity", None) is not None:
            groups.setdefault(getattr(getattr(u, "corpus", None), "path", None), []).append(u.similarity)
    floors = {path: float(np.quantile(own, GATE_DROP)) for path, own in groups.items()}
    start_key = getattr(start, "key", None)
    return [u for u in units if u.key == start_key or getattr(u, "similarity", None) is None
            or u.similarity >= floors[getattr(getattr(u, "corpus", None), "path", None)]]


CLOSE_TO_BEST = 0.08   # a role's own sound (each option's) is within this of its database's best match (CLAP) ...
CLOSE_FLOOR = 0.35     # ... and at least this close to the words (his call 2026-12-06: a pad at 0.30 was an option's
                       # "rain", 11th of 40, the best 0.43; the far-apart pick favours the gate's odd ones out)


def _close(units: list, least: int = 1) -> list:
    """The units close enough to the words to be a role's sound (each option's): within CLOSE_TO_BEST of
    the best match of their own database and at CLOSE_FLOOR or more; units without a similarity (a role
    found by example) all are. Fewer than `least`: the closest of the others added, best first, so that
    options still differ. In the units' order."""
    sims = [u.similarity for u in units if getattr(u, "similarity", None) is not None]
    if not sims:
        return list(units)
    best: Dict[Any, float] = {}
    for u in units:
        if getattr(u, "similarity", None) is not None:
            path = getattr(getattr(u, "corpus", None), "path", None)
            best[path] = max(best.get(path, -1.0), float(u.similarity))

    def ok(u) -> bool:
        if getattr(u, "similarity", None) is None:
            return True
        path = getattr(getattr(u, "corpus", None), "path", None)
        return float(u.similarity) >= max(best[path] - CLOSE_TO_BEST, CLOSE_FLOOR)
    kept = [u for u in units if ok(u)]
    if len(kept) < least:
        have = {u.key for u in kept}
        more = sorted((u for u in units if u.key not in have), key=lambda u: -float(u.similarity or 0.0))
        keys = have | {u.key for u in more[:least - len(kept)]}
        kept = [u for u in units if u.key in keys]
    return kept


# How far apart two units are, for the options of a batch: what CLAP cannot tell (it says "a bell"; these
# say "a very different bell"). Each group counts alike, whatever its number of values; a value missing
# for a unit (not pitched, an older database) sits at the pool's middle.
SPREAD_BY = (("timbre", ("mfcc_mean",)), ("register", ("pitch",)), ("brightness", ("centroid_mean", "rolloff_mean")),
             ("noise", ("flatness_mean", "harmonic_share")), ("envelope", ("attack_ms", "duration_ms", "sustain_ms")),
             ("texture", ("roughness_mean", "mod_depth", "onset_density")))
SPREAD_LOG = {"centroid_mean", "rolloff_mean", "attack_ms", "duration_ms", "sustain_ms", "onset_density"}


def _descriptor_vectors(units: list) -> Dict[Any, np.ndarray]:
    """{unit key: its descriptors and MFCC as one vector}, each value z-scored over these units and each
    group of SPREAD_BY weighed alike: Euclidean distance between two is how different they are as
    sounds, by measures of the signal (no rendering, no CLAP). {} when the databases keep none, or
    none that differs between these units (a value alike in all tells nothing apart)."""
    columns: List[np.ndarray] = []
    for _, names in SPREAD_BY:
        block: List[np.ndarray] = []
        for name in names:
            if not any(name in getattr(u.corpus, "columns", ()) for u in units):
                continue
            raw = []
            for u in units:
                try:
                    v = u.get(name)
                except Exception:  # noqa: BLE001 — a database without it: missing
                    v = None
                raw.append(None if v is None else np.atleast_1d(np.asarray(v, dtype=np.float64)))
            sizes = [len(v) for v in raw if v is not None]
            if not sizes:
                continue
            n = min(sizes)
            m = np.full((len(units), n), np.nan)
            for i, v in enumerate(raw):
                if v is not None and np.all(np.isfinite(v[:n])):
                    m[i] = np.log1p(np.maximum(v[:n], 0.0)) if name in SPREAD_LOG else v[:n]
            mean, std = np.nanmean(m, axis=0), np.nanstd(m, axis=0)
            if not np.any(np.nan_to_num(std) > 1e-9):   # alike in every unit: tells none apart
                continue
            z = (m - mean) / np.where(std > 1e-9, std, 1.0)
            block.append(np.nan_to_num(z, nan=0.0) / np.sqrt(n))
        if block:
            b = np.concatenate(block, axis=1)
            columns.append(b / np.sqrt(len(block)))
    if not columns:
        return {}
    whole = np.concatenate(columns, axis=1) / np.sqrt(len(columns))
    return {u.key: whole[i] for i, u in enumerate(units)}


def _far_apart(units: list, count: int, start) -> list:
    """count of units, the first `start`, each next the farthest from those already taken. The units
    come gated (_gate, or the audition's floor): how far apart is the signal's alone (_descriptor_vectors:
    MFCC and descriptors, "a very different bell"), never weighed by the match to the words; without
    those, the units' CLAP embeddings; without either, another file before the same one again. Ties:
    the earlier unit (units come best first)."""
    import audio_corpus
    described = _descriptor_vectors(units)
    if described:
        def distance(a, b) -> Optional[float]:
            va, vb = described.get(a.key), described.get(b.key)
            return None if va is None or vb is None else float(np.linalg.norm(va - vb))
    else:
        own = audio_corpus.own_vectors(units)

        def distance(a, b) -> Optional[float]:
            va, vb = own.get(a.key), own.get(b.key)
            return None if va is None or vb is None else 1.0 - float(va @ vb)
    taken = [start]
    gap = {u.key: np.inf for u in units}
    while len(taken) < min(count, len(units)):
        last = taken[-1]
        for u in units:
            if u.key in gap:
                d = distance(u, last)
                if d is None:
                    d = 0.0 if (u.corpus.path, u.file) == (last.corpus.path, last.file) else 1.0
                gap[u.key] = min(gap[u.key], d)
        for u in taken:
            gap.pop(u.key, None)
        if not gap:
            break
        best = max(units, key=lambda u: gap.get(u.key, -1.0) if u.key in gap else -1.0)
        taken.append(best)
    return taken


def _scope_mark() -> str:
    """What the instance's settings make the searches find (audio_corpus.set_scope), as one string."""
    import audio_corpus
    parts = [getattr(audio_corpus, k, None) for k in ("_scope", "_lists", "_negative", "_place", "_mix")]
    return json.dumps(parts, sort_keys=True, default=str)


def material(p, name: str, n: Optional[int] = None, becomes=None, prepare: Any = True):
    """The material of a role: one unit, or a list of n. The units chosen for the role come first;
    the rest are picked from the role's search by p's seed and variation, and by the role's own name,
    so that choosing the material of one role never changes another's. In a batch of options
    (set_batch), each option's first unit is its own: the first option's is the one picked by seed,
    the others' as far apart from it and from each other as the role's matches allow (variety 0.5:
    among the role's own limit; 1: four times as many; 0: the first option's units for all).
    Called again in the same run, it goes on: the next units, not those it already gave (a recipe
    that wants the same sound twice keeps the unit it got); once every match was given, it starts
    over.

    A role with "plan" (a name or a list) is the material of those plans alone: its first plan gets
    the unit a single run picks, its other plans units far apart from it (as options are), and a plan
    gets the same unit whichever option shows it.

    becomes: what the sound is to become, words or the recipe's own treatment (a function of a
    Sound that gives a Sound); else the role's "becomes". Then the role also finds by those words,
    prepares each candidate and measures the best (AUDITION) against its own words as found (a floor:
    what is not that material is left out); with code, each is also run through it and ranked by
    what it is and what the code makes of it alike; with words only, by what it is (nothing run on
    it). The unit's potential says how close it was as found, prepared and after; unit.become(sr)
    is it treated (code, or toward the words with the role's "hold").
    Every unit given comes prepared (unit.sound: preparation; raw=True as found): prepare=False, or
    "prepare": false in the role, takes them as found, a dict changes PREPARE's steps."""
    import zlib
    import audio_corpus
    p = p or {}
    name = plan_role(name, p)
    role = _role(name)
    want = 1 if n is None else max(0, int(n))
    option, options, variety = _batch["option"], _batch["options"], _batch["variety"]
    how = _how(role, prepare)
    target, treatment = _becoming(role, becomes)
    hold = float(np.clip(float(role.get("hold", HOLD)), 0.0, 1.0))
    meant = treatment   # what unit.become does, tried or not
    if treatment is not None and not _become["on"]:
        _selection.setdefault(name, {"target": target, "treatment": "the code" if callable(treatment) else "its words",
                                     "found": 0, "rows": [], "chosen": [], "not measured": "become_mode 0"})
        treatment = target = None
    elif treatment is None:
        _selection.setdefault(name, {"plain": True})
    else:   # what the user chose is not tried: said so unless the role's candidates are tried below
        _selection.setdefault(name, {"target": target, "treatment": "the code" if callable(treatment) else "its words",
                                     "found": 0, "rows": [], "chosen": [], "not measured": "the units were chosen by the user"})
    given = list(_taken.get(name, []))
    forced = _placed().get(name, [])   # the instance's use: always placed, after the user's pins
    pinned = [audio_corpus.unit(k, role.get("fields")) for k in list(dict.fromkeys(_pins.get(name, []) + forced))]
    chosen = [u for u in pinned if u.key not in given][:want]
    order: list = []   # the role's units in the order this run gives them, after the pins
    if len(chosen) < want:
        seed, variation = ac.seeds(p), int(p.get("variation", 1) or 0)   # seed: [recipe's, p's] or [p's]
        base = _batch["base"] if _batch["base"] is not None else variation - (option - 1)
        base = abs(int(base))   # a seed is never negative (a variation under the option's number)
        owners = role_plans(role)
        if owners:   # a plan's own role: its unit is the plan's, whichever option shows the plan
            plan_now = str(p.get("plan") or "").strip()
            slot, spread = (owners.index(plan_now) if plan_now in owners else 0), len(owners)
            variation = base
        else:   # every option its own unit
            slot, spread = option - 1, options
        pin_keys = {u.key for u in pinned}
        others = _claimed_by_others(name, role) if owners else set()   # another plan's sounds: never this one's
        rest: list = []
        tried: list = []
        if treatment is not None:   # chosen for what they become: the candidates tried, best first
            pool = _recall(name, role, target, pin_keys | others) or _recall(name, role, target, pin_keys)
            found, rest = _audition(name, role, pool, target, treatment, p, how,
                                    max(int(role.get("audition") or AUDITION), 2 * (_batch["kept"] or options)), hold)
            if not found:
                found, rest = rest, []
            tried = list(found)
        else:
            every = [u for u in candidates(name) if u.key not in pin_keys]
            found = [u for u in every if u.key not in others] or every
        need = want - len(chosen) + len(given)
        if found and treatment is None:   # the one gate by the words (_gate): never the search's tail,
            better = _gate(found, found[0])   # unless the run asks for more units than that
            found = better if len(better) >= need else found
        elif found and len(found) < need and rest:   # tried ones (gated by the audition's floor) and more
            found = found + rest
        if not found and not pinned:
            raise audio_corpus.CorpusError(f"the material {name} found nothing: widen its search in the recipe's .json")
        if spread > 1 and variety <= 0:   # every option (every plan of the role) as the first one
            variation = base
        first = np.random.default_rng([*seed, base, zlib.crc32(name.encode())]).permutation(len(found))
        if spread > 1 and variety > 0 and found and slot > 0:   # slot 0 (the first option or plan): as a single run
            # the role's matches are in the key: another scope, use or exclude list, negative prompt, style
            # reference or a grown database finds other units, and the batch's far-apart ones are found again
            key = (name, json.dumps(role, sort_keys=True, default=str), tuple(sorted(pin_keys, key=str)), tuple(seed),
                   base, spread, variety, tuple(u.key for u in found), _scope_mark())
            if key not in _apart:
                wide = max(spread, int(round(_role_limit(role) * 4.0 ** (2.0 * variety - 1.0))))
                pool = (tried if treatment is not None else   # tried ones: already gated by the audition's floor
                        _gate([u for u in candidates(name, limit=wide) if u.key not in pin_keys])) or found
                pool = _close(pool, spread) if treatment is None else pool   # far apart, never far from the words
                near = {u.key for u in (_close(found, 1) if treatment is None else found)}
                start = next((found[int(i)] for i in first if found[int(i)].key in near), found[int(first[0])])
                pool = [start] + [u for u in pool if u.key != start.key]
                if len(_apart) > 64:
                    _apart.clear()
                _apart[key] = _far_apart(pool, spread, start)
            mine = _apart[key][slot % len(_apart[key])]
            others = {u.key for u in _apart[key]} - {mine.key}
            # the rest of the option's units: by its own variation, not another option's
            rest = [u for u in found if u.key != mine.key and u.key not in others] or [u for u in found if u.key != mine.key]
            pick = np.random.default_rng([*seed, variation, zlib.crc32(name.encode())])
            order = [mine] + [rest[i] for i in pick.permutation(len(rest))]
        elif found:
            pick = first if variation == base else np.random.default_rng(
                [*seed, variation, zlib.crc32(name.encode())]).permutation(len(found))
            order = [found[i] for i in pick]
            if treatment is None:   # the role's own sound close to the words first; the rest (a pool's) after
                near = {u.key for u in _close(found, 1)}
                order = [u for u in order if u.key in near] + [u for u in order if u.key not in near]
        have = {u.key for u in chosen}
        fresh = [u for u in order if u.key not in given and u.key not in have]
        chosen += _by_mix(fresh, want - len(chosen), chosen)
        if len(chosen) < want:   # every match given already: from the start again
            have = {u.key for u in chosen}
            again = [u for u in pinned + order if u.key not in have]
            chosen += list({u.key: u for u in again}.values())[:want - len(chosen)]
    keys = _taken.setdefault(name, [])
    for u in chosen:
        u.role = name
        u.prepare = None if how is None else {**how, "target": target}
        if how is None:
            u.preparation = None
        u.becomes = meant
        if u.key not in keys:
            keys.append(u.key)
    if name in _selection:   # what was chosen, by name: the model reads which sounds these are
        record = _selection[name]
        record["chosen"] = list(dict.fromkeys(list(record.get("chosen") or []) + [u.key for u in chosen]))
        about = record.setdefault("about", {})
        for u in chosen:
            about.setdefault(str(u.key), describe_unit(u))
    if not chosen and want:
        raise audio_corpus.CorpusError(f"the material {name} found nothing: widen its search in the recipe's .json")
    return chosen[0] if n is None else chosen


def _by_mix(fresh: list, n: int, chosen: list) -> list:
    """n of the fresh units (in their order), each from the database furthest behind its database_mix
    share of what this run placed so far (every role's units, _taken, and chosen); one that has none
    here leaves its turn to the next behind, then to the free databases (-1), then to any: best effort
    over the run. Without a database_mix, the first n."""
    import audio_corpus
    shares = audio_corpus.mix()
    if not shares or n <= 0:
        return fresh[:n]
    count: Dict[str, int] = {}
    for key in [k for keys in _taken.values() for k in keys] + [u.key for u in chosen]:
        path = audio_corpus.source_of(key)
        count[path] = count.get(path, 0) + 1
    left, out = list(fresh), []
    while left and len(out) < n:
        total = sum(count.values())
        here = {u.corpus.path for u in left}
        behind = sorted(((v * (total + 1) - count.get(p, 0), p) for p, v in shares.items() if p in here), reverse=True)
        if behind and behind[0][0] > 0:
            u = next(u for u in left if u.corpus.path == behind[0][1])
        else:   # every share held: a free database's first, else the first
            u = next((u for u in left if u.corpus.path not in shares), left[0])
        left.remove(u)
        out.append(u)
        count[u.corpus.path] = count.get(u.corpus.path, 0) + 1
    return out


_placing: Dict[str, Any] = {"key": None, "roles": {}, "notes": []}   # the instance's use, given to roles (_placed)
PLACE_LIMIT = 400   # a role's search among the use files: at most so many units (one per file)


def _placed() -> Dict[str, List[Any]]:
    """{role: [unit keys]}: each sound of the instance's use (audio_corpus.place()) given to the role whose
    words it matches best (at the role's level, its bounds not asked; a plan's copy of a role is left to
    the role itself), best first. Found once per recipe and scope. A file in none of the databases is
    noted (placed_notes)."""
    import audio_corpus
    entries = audio_corpus.place()
    if not entries or not _roles:
        return {}
    key = (json.dumps(_roles, sort_keys=True, default=str), _scope_mark(), json.dumps(entries, default=str))
    if _placing["key"] == key:
        return _placing["roles"]
    roles = {n: r for n, r in _roles.items() if isinstance(r, dict) and r.get("text") and not r.get("of")} or \
            {n: r for n, r in _roles.items() if isinstance(r, dict)}
    paths = [e for e in entries if isinstance(e, str) and os.path.isabs(e)]
    keys = [e for e in entries if e not in paths]
    best: Dict[Any, tuple] = {}   # unit file (path) or unit key -> (similarity, role, unit key)
    notes: List[str] = []
    if paths:
        with audio_corpus.only_paths(paths):
            for name, role in roles.items():
                query = {"text": role.get("text"), "level": role.get("level"), "per_file": 1, "limit": PLACE_LIMIT}
                query = {k: v for k, v in query.items() if v}
                try:
                    sources = audio_corpus.corpora(role.get("from"))
                    found = sources[0].find(**query) if len(sources) == 1 else audio_corpus.find_all(sources, **query)
                except audio_corpus.CorpusError:
                    continue
                for u in found:
                    sim = -1.0 if u.similarity is None else float(u.similarity)
                    if u.path not in best or sim > best[u.path][0]:
                        best[u.path] = (sim, name, u.key)
        missing = [f for f in audio_corpus.files_in(paths) if f not in best]
        if missing:
            notes.append(f"use: {len(missing)} file(s) in none of this instance's databases, not placed: "
                         + ", ".join(os.path.basename(f) for f in missing[:5]) + (" ..." if len(missing) > 5 else ""))
    for k in keys:
        try:
            u = audio_corpus.unit(unit_key(k))
        except audio_corpus.CorpusError:
            notes.append(f"use: no unit {k}")
            continue
        vectors = audio_corpus.own_vectors([u])
        e = vectors.get(u.key)
        ref = audio_corpus.corpora()[0]
        scored = []
        for name, role in roles.items():
            try:
                scored.append((float(e @ ref._words(role["text"])) if e is not None and role.get("text") else -1.0, name))
            except (audio_corpus.CorpusError, ValueError, KeyError):
                scored.append((-1.0, name))
        if scored:
            sim, name = max(scored)
            best[u.key] = (sim, name, u.key)
    out: Dict[str, List[Any]] = {}
    for sim, name, k in sorted(best.values(), key=lambda t: -t[0]):
        out.setdefault(name, []).append(k)
    _placing.update(key=key, roles=out, notes=notes)
    return out


def placed_notes() -> List[str]:
    """What the instance's use could not do this run: files in no database, sounds no material() call took
    (their role was asked for fewer units, or never)."""
    import audio_corpus
    if not audio_corpus.place():
        return []
    notes = list(_placing["notes"])
    taken = {k for keys in _taken.values() for k in keys}
    left = [(name, k) for name, keys in (_placing["roles"] or {}).items() for k in keys if k not in taken]
    if left:
        notes.append("use: not placed (the recipe asked its role for fewer units): "
                     + ", ".join(f"{k} ({name})" for name, k in left[:8]) + (" ..." if len(left) > 8 else ""))
    return notes


_claims: Dict[tuple, Dict[Any, str]] = {}   # sibling plan roles' candidates, each unit given to one of them


def _siblings(role: Dict[str, Any]) -> List[str]:
    """The plan-owned roles of one kind with this one (the same level and layer), in the .json's order:
    the same part played in other plans (each plan's struck metal, each plan's rain)."""
    if not role_plans(role):
        return []
    kind = (role.get("level"), role.get("layer"))
    return [n for n, r in _roles.items() if isinstance(r, dict) and role_plans(r) and (r.get("level"), r.get("layer")) == kind]


def _claimed_by_others(name: str, role: Dict[str, Any]) -> set:
    """The units a sibling plan role has (_siblings): every candidate of the siblings (their own words
    and their becomes words, as _recall finds them) given to one of them, each in turn taking its best
    match not taken yet, so that two
    plans never get one sound. The same in every worker (no chances, no audition): each option of a run
    can take its plan's own share without knowing what the others took."""
    import audio_corpus
    sibs = _siblings(role)
    if len(sibs) < 2 or name not in sibs:
        return set()
    key = (tuple(sibs), json.dumps([_roles[s] for s in sibs], sort_keys=True, default=str), _scope_mark())
    if key not in _claims:
        lists: Dict[str, list] = {}
        for sib in sibs:
            try:
                lists[sib] = [u.key for u in _recall(sib, _roles[sib], _becoming(_roles[sib], None)[0], set())]
            except audio_corpus.CorpusError:
                lists[sib] = []
        owner: Dict[Any, str] = {}   # a draft: each role in turn takes its best match not taken yet
        at = {sib: 0 for sib in sibs}
        while any(at[sib] < len(lists[sib]) for sib in sibs):
            for sib in sibs:
                while at[sib] < len(lists[sib]) and lists[sib][at[sib]] in owner:
                    at[sib] += 1
                if at[sib] < len(lists[sib]):
                    owner[lists[sib][at[sib]]] = sib
                    at[sib] += 1
        if len(_claims) > 32:
            _claims.clear()
        _claims[key] = owner
    return {k for k, sib in _claims[key].items() if sib != name}


def short_path(path: Any, parts: int = 2) -> str:
    """A file's last folder and its name ("metal/metal-069.wav"): what a sound designer reads it by."""
    found = [p for p in str(path or "").replace("\\", "/").split("/") if p]
    return "/".join(found[-parts:])


def describe_unit(u) -> str:
    """A unit as the listen test names it: its key, its folder and file, its level and length, and the
    tagger's best labels for its file: 12 "metal/metal-069.wav" (attack, 1.5 s; the tagger hears Sound
    effect 0.38, Bouncing 0.14)."""
    span = "" if u.level == "file" else f", at {u.start_ms / 1000.0:.1f} s"
    said = f'{u.key} "{short_path(u.path) or u.name}" ({u.level}, {u.duration_ms / 1000.0:.1f} s{span}'
    try:
        labels = [(l, s) for l, s in u.corpus.top_labels(u.file, 2) if s >= 0.05]
    except Exception:  # noqa: BLE001 — a database without the tagger: the name alone
        labels = []
    return said + ("; the tagger hears " + ", ".join(f"{l} {s:.2f}" for l, s in labels) if labels else "") + ")"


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


# ── The calls' cache: what a re-run need not do again ───────────────────── #
# A panel move runs the whole recipe again, but most of its calls get exactly what they got before
# (a slider on the room leaves the morph's inputs as they were). A call of a Sound (an engine, a
# treatment, an effect) is kept with what went in: the sound's samples, every value (a curve by its
# values, a function by its code), and the state of the chances it may draw from; the same inputs
# give the result kept, and the chances are left where the call left them, so that every later call
# draws what it would have drawn: a run from the cache is the run without it, sample for sample.
# Only calls that took CALL_CACHE_MIN_S; at most CALL_CACHE_MB of samples, the oldest go first. Off
# while the effect audit counts the calls (effect_audit), and with BACH_MCP_CALL_CACHE=0.

CALL_CACHE_MB = 1024
CALL_CACHE_MIN_S = 0.05
_calls: "Dict[tuple, tuple]" = {}
_calls_size = [0]
_calls_lock = __import__("threading").Lock()


def _content(v) -> tuple:
    """An array's samples as a key (its shape, type and a hash of every byte)."""
    import zlib
    a = np.ascontiguousarray(v)
    return ("A", a.shape, a.dtype.str, zlib.crc32(a.view(np.uint8).reshape(-1)) if a.size else 0)


def _sound_content(snd: "Sound") -> tuple:
    known = snd.__dict__.get("_content_key")
    if known is None or known[0] is not snd.samples:
        known = (snd.samples, ("S", _content(snd.samples), int(snd.sr)))
        snd.__dict__["_content_key"] = known
    return known[1]


def _value_key(v, depth: int = 0):
    if isinstance(v, Sound):
        return _sound_content(v)
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, np.generic):
        return v.item()
    if isinstance(v, np.ndarray):
        return _content(v)
    if isinstance(v, ac.Curve):
        return ("C", v.timed, _content(np.round(v.values(1024, 200.0, length=1024), 9)))
    if isinstance(v, np.random.Generator):
        return ("G", json.dumps(v.bit_generator.state, sort_keys=True, default=str))
    if isinstance(v, (list, tuple)) and depth < 4:
        return ("L", tuple(_value_key(e, depth + 1) for e in v))
    if isinstance(v, dict) and depth < 4:
        return ("D", tuple(sorted((str(k), _value_key(e, depth + 1)) for k, e in v.items())))
    if callable(v):
        return ("F", _treatment_key(v))
    return ("R", type(v).__name__, repr(v)[:300])


def _generators(values) -> list:
    """The chances a call may draw from: the run's (this thread's) and any generator handed to it."""
    out = [ac.chances()]
    out += [v for v in values if isinstance(v, np.random.Generator) and all(v is not g for g in out)]
    return out


def _cache_on() -> bool:
    import os
    import sys
    if os.environ.get("BACH_MCP_CALL_CACHE", "1").strip() in ("0", "off", "false"):
        return False
    audit = sys.modules.get("bach_mcp.audio_processing.effect_audit") or sys.modules.get("effect_audit")
    return not (audit is not None and getattr(getattr(audit, "_state", None), "mode", None))


def _copied(result):
    """The kept result handed out (or kept) as its own copy: nothing done to it later changes the cache."""
    if isinstance(result, np.ndarray):
        return result.copy()
    if isinstance(result, Sound):
        return Sound(result.samples.copy(), result.sr, result.sources, result.history)
    if isinstance(result, list):
        return [_copied(r) for r in result]
    if isinstance(result, tuple):
        return tuple(_copied(r) for r in result)
    return result


def _nbytes(result) -> int:
    if isinstance(result, np.ndarray):
        return int(result.nbytes)
    if isinstance(result, Sound):
        return int(result.samples.nbytes)
    if isinstance(result, (list, tuple)):
        return sum(_nbytes(r) for r in result)
    return 0


def _cached_call(name: str, snd: "Sound", args: tuple, kwargs: dict, compute):
    """compute() once for these inputs (see the section's top); its result, or the one kept."""
    if not _cache_on():
        return compute()
    import time
    values = list(args) + list(kwargs.values())
    gens = _generators(values)
    try:
        key = (name, _sound_content(snd), _value_key(args), _value_key(kwargs),
               tuple(json.dumps(g.bit_generator.state, sort_keys=True, default=str) for g in gens))
        hash(key)
    except Exception:  # noqa: BLE001 — an input that cannot be keyed: not kept
        return compute()
    with _calls_lock:
        kept = _calls.pop(key, None)
        if kept is not None:
            _calls[key] = kept   # the newest again
    if kept is not None:
        result, after, _ = kept
        for g, state in zip(gens, after):
            g.bit_generator.state = state
        return _copied(result)
    began = time.perf_counter()
    result = compute()
    if time.perf_counter() - began < CALL_CACHE_MIN_S:
        return result
    size = _nbytes(result)
    if size > CALL_CACHE_MB * 2 ** 20 // 4:
        return result
    after = [g.bit_generator.state for g in gens]
    with _calls_lock:
        _calls[key] = (_copied(result), after, size)
        _calls_size[0] += size
        while _calls_size[0] > CALL_CACHE_MB * 2 ** 20 and _calls:
            _calls_size[0] -= _calls.pop(next(iter(_calls)))[2]
    return result


def clear_call_cache() -> None:
    with _calls_lock:
        _calls.clear()
        _calls_size[0] = 0


AP_VERBS = ("saturate", "compress", "eq", "space", "echo", "modulate", "crush", "use")   # a Sound's effects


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

    LEVEL_WINDOW_MS = 400.0   # level_at, loud_until: a short-term level (as BS.1770's momentary)
    LEVEL_HOP_MS = 50.0

    def _levels(self):
        """(centres in ms, levels in dB) of LEVEL_WINDOW_MS windows every LEVEL_HOP_MS, all channels together."""
        x = np.asarray(self.samples, dtype=np.float64)
        x = x.reshape(len(x), -1)
        win = max(1, int(self.sr * self.LEVEL_WINDOW_MS / 1000.0))
        hop = max(1, int(self.sr * self.LEVEL_HOP_MS / 1000.0))
        if len(x) <= win:
            power = float(np.mean(x ** 2)) if len(x) else 0.0
            return np.array([self.ms / 2.0]), np.array([10.0 * np.log10(power + 1e-12)])
        energy = np.concatenate([[0.0], np.cumsum(np.mean(x ** 2, axis=1))])
        starts = np.arange(0, len(x) - win + 1, hop)
        power = (energy[starts + win] - energy[starts]) / win
        return (starts + win / 2.0) * 1000.0 / self.sr, 10.0 * np.log10(power + 1e-12)

    def level_at(self, ms: float) -> float:
        """Its short-term level (dB, 400 ms around `ms`): how loud it is there, to place, hold or meet it where
        it is loud enough."""
        centres, levels = self._levels()
        return float(np.interp(float(ms), centres, levels))

    def loud_until(self, db: float = 12.0) -> float:
        """The last moment (ms) it is within `db` of its loudest moment: where a ring or a decay is still loud
        (12 dB: clearly there; 24: fading), read from each sound itself, so a hold or a change that starts
        there finds the loud part of a long bell and of a short one alike. Its length when it never falls so far."""
        centres, levels = self._levels()
        loud = np.nonzero(levels >= float(levels.max()) - abs(float(db)))[0]
        if loud[-1] == len(levels) - 1:
            return self.ms
        return float(centres[loud[-1]])

    def __array__(self, dtype=None, copy=None):
        """Its samples, for a measure (np.max(np.abs(s)), what the DSP check lets a recipe do): a Sound
        given to numpy crashed (float() of a Sound, 2026-12-05)."""
        return self.samples if dtype is None else self.samples.astype(dtype, copy=False)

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
        if name in AP_VERBS:   # the effects: s.saturate("tape") is ap.saturate(s, "tape"), the user's plugins included
            import audio_plugins
            verb = getattr(audio_plugins, name)

            def effect(*args, **kwargs):
                made = _cached_call("ap." + name, self, args, kwargs, lambda: verb(self, *args, **kwargs))
                if isinstance(made, Sound) and made.history[:len(self.history)] != self.history:
                    # kept from a sound with the same samples and another past: this one's past, the call's step
                    return Sound(made.samples, made.sr, list(self.sources) + [s for s in made.sources if s not in self.sources],
                                 self.history + made.history[-1:])
                return made
            return effect
        fn = (getattr(ae, name, None) if name in ae.__all__ else getattr(at, name, None) if name in at.__all__
              else getattr(ac, name, None) if name in ac.__all__ else None)   # the engines first
        if not callable(fn):
            raise AttributeError(f"a Sound has no {name}: not a function of audio_engines, audio_plugins, audio_treat "
                                 "or audio_core")
        params = list(inspect.signature(fn).parameters.values())
        free = [p for p in params[1:] if p.name != "sr" and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)]
        star = next((p for p in params if p.kind == p.VAR_POSITIONAL), None)

        def as_sound(v):   # a material unit or a reference given where a sound goes: its Sound at this rate
            if not isinstance(v, Sound) and not isinstance(v, (np.ndarray, str, bytes)) and callable(getattr(v, "sound", None)):
                made = v.sound(self.sr)
                return made if isinstance(made, Sound) else v
            if isinstance(v, (list, tuple)) and any(not isinstance(e, Sound) and callable(getattr(e, "sound", None))
                                                    and not isinstance(e, (np.ndarray, str, bytes)) for e in v):
                return type(v)(as_sound(e) for e in v)
            return v

        def call(*args, **kwargs):
            args = tuple(as_sound(a) for a in args)
            kwargs = {k: as_sound(v) for k, v in kwargs.items()}
            given: Dict[str, Any] = dict(zip([p.name for p in free], args))
            extra = list(args[len(free):])
            if extra and star is None:
                raise TypeError(f"{name}: {len(args)} values given, it takes {len(free)} ({', '.join(p.name for p in free)})")
            given.update(kwargs)
            values = list(given.values()) + extra
            others = [v for v in values if isinstance(v, Sound)]
            others += [e for v in values if isinstance(v, (list, tuple)) for e in v if isinstance(e, Sound)]

            def plain(v):   # a Sound (or a list of them: ae.mosaic's sources) as samples at this rate
                if isinstance(v, Sound):
                    return v.at_rate(self.sr)
                if isinstance(v, (list, tuple)) and any(isinstance(e, Sound) for e in v):
                    return [e.at_rate(self.sr) if isinstance(e, Sound) else e for e in v]
                return v
            sent = {k: plain(v) for k, v in given.items()}
            if "sr" in [p.name for p in params]:
                sent["sr"] = self.sr
            if star is not None:   # at.fx(x, sr, *plugins)
                result = _cached_call(name, self, tuple(extra), {}, lambda: (
                    fn(self.samples, self.sr, *extra) if "sr" in [p.name for p in params] else fn(self.samples, *extra)))
            else:
                result = _cached_call(name, self, (), given, lambda: fn(self.samples, **sent))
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
        """This sound, then the other one, overlapping by crossfade_ms (no longer than the shorter of the
        two): the level kept through the overlap, whether the two are unrelated or alike
        (ac.crossfade)."""
        out = ac.crossfade(self.samples, other.at_rate(self.sr), self.sr, crossfade_ms)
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


def voice(sounds, pick="shuffle", blend=True, vary: float = 0.3, variants: int = 6, pitch_spread: float = 0.0,
          gain_spread_db: float = 2.0, reverse: float = 0.0, length_ms=None, fade_ms=None, hybrids: int = 24,
          treat=None, fx=None, fx_of=None):
    """What each event is: an instrument made of a pool of sounds (units, Sounds, or a list: many
    files, a route, one file's attacks: s.pieces() or unit.children("attack")), never sounding twice
    alike. pick "shuffle" (each before any again, never one twice in a row), "random", "order",
    "position" (the events' position 0..1 along the list; an event between two a true morph of
    them), "hybrid" (the pool becomes `hybrids` morphs of random pairs, each at an amount within
    blend=[low, high]: every event a sound no recording has). vary 0..1: every sound exists as
    `variants` round-robin variants (speed, colour, attack, length, level; 0: the recording each
    time). treat=lambda s: <calls>: once on every sound of the pool (and every hybrid), before the
    variants. Per event: pitch_spread ±cents (as a tape), gain_spread_db, reverse (its chance),
    length_ms (a number or [low, high]: cut), fade_ms ([in, out]). An event's own fields ("sound",
    "with", "blend", "variant", "cents", "tone", "decay_ms", "length_ms", "reverse" ...) win.
    fx={"ring": lambda s: <calls>, "far": ...}: effects some events have: an event's "fx" (a name or
    a chain "far+ring", in order: ev.set("fx", "ring", start_ms=8000) a section, ev.set("fx", "far+ring") a
    chain for all, ev[3]["fx"] one event; ev.set("fx", [name, None, "far+ring", ...]) a list is ALWAYS one
    value per event, as long as the events), else
    fx_of=lambda sound, i: <names> (per file: a unit's descriptors are there unread). Each sound with
    each chain is made once, after treat. Units are read only when an event needs them (thousands are
    fine: the voice keeps at most audio_events.VOICE_MEMORY_MB of them).
    sounds as {"water": [...], "glass": [...]}: sources by name; an event's "sound" or "with" can
    name one (ev.share("sound", {"water": <curve>, "glass": <curve>}): how much of each, over time).
    An event's qualities ("bright", "noisy", "rough", "sharp", "tonal", "long", "loud", "wide",
    "busy", "high": 0..1, its place among the candidates: bright 0.9 brighter than nine in ten) pick
    the sound nearest to them, among its source or the whole pool."""
    import audio_events
    groups = None
    if isinstance(sounds, dict):   # sources by name: {"water": units, "glass": units}
        made, groups = [], {}
        for name, some in sounds.items():
            some = list(some) if isinstance(some, (list, tuple)) else [some]
            if not some:
                raise ValueError(f"voice: the source {name!r} has no sound")
            groups[str(name)] = list(range(len(made), len(made) + len(some)))
            made += some
    else:
        made = list(sounds) if isinstance(sounds, (list, tuple)) else [sounds]
    for s in made:
        if not isinstance(s, Sound) and not hasattr(s, "sound"):
            raise TypeError("voice: Sounds or units, so that their sources are kept")
    return audio_events.Voice(made, pick, blend, vary, variants, pitch_spread, gain_spread_db, reverse, length_ms,
                              fade_ms, hybrids, treat, fx, fx_of, groups=groups)


TAIL_DB = -60.0   # what goes past a fixed length louder than this is faded inside it, not cut


DRY = [False]   # the export's "dry": no chain (a layer's or the canvas's), no finish, no bus returns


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
        self.ending: Dict[str, float] = {}       # canvas.finish(...): how the mix ends when no master finishes it
        self.auto_finish = False                 # the runner sets it on a recipe's result: its mix ends with finish
        self.buses: Dict[str, tuple] = {}        # name -> (fn, gain_db): returns on this canvas (canvas.bus)
        self.sends: Dict[str, float] = {}        # bus name -> gain_db: this layer sent to it (layer.send)
        self._event_feeds: Dict[str, List[np.ndarray]] = {}   # bus name -> what events sent (play(send=...))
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
        layer alone against it. The same name again gives the same layer; a layer may have layers:
        "resonance/dust" is the layer dust of the layer resonance (as layer("resonance").layer("dust"))."""
        parts = [q.strip() for q in str(name).split("/") if q.strip()]
        if not parts:
            raise ValueError("a layer's name: a word or a few")
        if len(parts) > 1:   # a path: each layer of the one before
            lay = self
            for k, part in enumerate(parts):
                last = k == len(parts) - 1
                lay = lay.layer(part, text if last else None, gain_db if last else None, pan if last else None)
            return lay
        name = parts[0]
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

    def _root_length(self, given: Optional[float], what: str) -> float:
        if given is not None:
            return float(given)
        c = self
        while c is not None:
            if c.length_ms is not None:
                return float(c.length_ms)
            c = c.parent
        raise ValueError(f"{what}: give end_ms / length_ms, or make the Canvas with length_ms")

    def events(self, density=4.0, start_ms: float = 0.0, end_ms: Optional[float] = None, *, regularity: float = 0.0,
               bursts=1, burst_ms=(60.0, 150.0), times=None):
        """The event list of a span (time, before any sound): density events a second (a curve:
        thickening, an accelerando, a stream dying away), regularity 0 chance .. 1 a grid, bursts
        events in a cluster ([3, 7]) with burst_ms between them; times=[ms ...] or another list's
        events instead. From start_ms to end_ms (default: the canvas's length). Then
        events.set(field, value), events.thin(keep), events.every(n), and layer.play(events, voice)."""
        import audio_events
        start_ms = max(0.0, float(start_ms))
        span = self._root_length(end_ms, "events") - start_ms
        if span <= 0:
            raise ValueError("events: end_ms must come after start_ms")
        return audio_events.make_events(span, start_ms, density, regularity, bursts, burst_ms, times)

    def play(self, events, voice, *, steady: float = 0.5, pan: float = 0.6, pan_center=0.0, depth=0.0,
             room: float = 0.0, room_kind: str = "room", room_size: float = 0.35, send: Optional[str] = None,
             voices: Optional[int] = None, burst_db: float = -1.5, label: str = "") -> List[Dict[str, Any]]:
        """The events played by the voice, on this layer (space and mix): each event's own fields win.
        steady 0..1: how much of the loudness of thickening is taken out (1: denser, not louder); pan
        0..1 how wide around pan_center (a curve too: narrow first, wide later), pan_center where (a
        curve: the stream moves); depth 0 close .. 1 far (a number,
        [low, high] or a curve): quieter, darker, narrower, and more of it the room. room 0..1: how
        much of each event goes to a room, the far ones more (an event's own "send" 0..1 wins): with
        send="<a bus>" into that bus (canvas.bus: one room shared with other layers), else into a
        room of this play's own (room_kind, room_size as space's). voices: at most so many at once;
        burst_db: each event of a burst so much quieter. Returns the events as played."""
        import audio_events
        if not isinstance(voice, audio_events.Voice):
            raise TypeError("play: a voice (audio_compose.voice(sounds, ...))")
        amount = room if room or send is None else 0.3
        y, fed, played, used = audio_events.play(events, voice, self.sr, steady=steady, pan=pan, pan_center=pan_center,
                                                 depth=depth, send=amount, voices=voices, burst_db=burst_db)
        if not len(y):
            return played
        if fed is not None and send is not None:
            self._event_feeds.setdefault(str(send), []).append(fed)
        elif fed is not None:   # a room of its own, every event in it
            import audio_plugins as ap
            wet = ac.channels(ac.as_frames(ap.space(fed, self.sr, room_kind, room_size, wet=1.0)), 2)
            out = np.zeros((max(len(y), len(wet)), 2), np.float32)
            out[:len(y)] += y
            out[:len(wet)] += wet
            y = out
        sources: List[Dict[str, Any]] = []
        for i in used:
            sources += [x for x in voice.sources(i) if x not in sources]
        args = {"events": len(played), "sounds": len(voice.sounds), "vary": voice.vary, "pick": voice.pick,
                **({"fx": sorted({n for e in played for n in voice._names(e.get("fx"))})} if voice.fx else {}),
                **({"send": send} if send else {"room": room, "room_kind": room_kind} if room else {})}
        self.place(Sound(y, self.sr, sources, [{"op": "play", "args": args}]), 0.0, 0.0, None, 0.0, 0.0,
                   label or f"{len(played)} events")
        self._own[-1][0]["events"] = len(played)
        return played

    def bus(self, name: str, fn, gain_db: float = 0.0) -> None:
        """A return on this canvas: what the layers send to it (layer.send, play(send=name)) is summed,
        run through fn (a room, an echo, any chain: lambda y: ap.space(y, sr, "hall", 0.6, wet=1.0))
        and mixed in at gain_db. One room for several layers puts them in one place."""
        if not callable(fn):
            raise TypeError("bus: a function of the samples sent to it")
        self.buses[str(name)] = (fn, float(gain_db))

    def send(self, name: str, gain_db: float = -12.0) -> None:
        """This layer, after its own chain, level and focus, also into the bus `name` (on this canvas
        or one it is a layer of), gain_db below it."""
        self.sends[str(name)] = float(gain_db)

    def _owner(self, name: str) -> "Canvas":
        c = self
        while c is not None:
            if name in c.buses:
                return c
            c = c.parent
        raise ValueError(f"a send to the bus {name!r}: no canvas.bus({name!r}, ...) above this layer")

    @staticmethod
    def _feed(owner: "Canvas", name: str, y: np.ndarray) -> None:
        feeds = getattr(owner, "_feeds", None)
        if feeds is None:   # rendered alone (stems): its returns are not part of it
            return
        have = feeds.get(name)
        if have is None:
            feeds[name] = y.copy()
        else:
            n = max(len(have), len(y))
            out = np.zeros((n, have.shape[1]), np.float32)
            out[:len(have)] += have
            out[:len(y)] += y
            feeds[name] = out

    def scatter(self, sounds, density=4.0, start_ms: float = 0.0, end_ms: Optional[float] = None, *,
                regularity: float = 0.0, bursts=1, burst_ms=(60.0, 150.0), burst_db: float = -1.5, times=None,
                choose="shuffle", gain_db=0.0, gain_spread_db: float = 3.0, steady: float = 0.5, pitch=0.0,
                pitch_spread: float = 0.0, vary: float = 0.3, reverse: float = 0.0, length_ms=None, fade_ms=None,
                pan: float = 0.6, pan_center=0.0, depth=0.0, room: float = 0.0, send: Optional[str] = None,
                voices: Optional[int] = None, label: str = "") -> List[Dict[str, Any]]:
        """events + voice + play in one call, for a plain stream: many events of these sounds over time
        on this layer. choose "shuffle", "random", "order", or a curve 0..1 over the list (each event
        between two of them a morph of the two). pitch and gain_db may be curves. The rest as
        canvas.events, audio_compose.voice and layer.play say."""
        ev = self.events(density, start_ms, end_ms, regularity=regularity, bursts=bursts, burst_ms=burst_ms, times=times)
        if pitch != 0.0:
            ev.set("cents", pitch)
        if gain_db != 0.0:
            ev.set("gain_db", gain_db)
        pick = choose
        if ac.is_curve(choose) or isinstance(choose, (int, float)):
            ev.set("position", choose)
            pick = "position"
        v = voice(sounds, pick=pick, vary=vary, pitch_spread=pitch_spread, gain_spread_db=gain_spread_db,
                  reverse=reverse, length_ms=length_ms, fade_ms=fade_ms)
        return self.play(ev, v, steady=steady, pan=pan, pan_center=pan_center, depth=depth, room=room, send=send, voices=voices,
                         burst_db=burst_db, label=label)

    def focus(self, layers: Sequence[str], changes: int = 4, glide: float = 0.5, floor_db: float = -18.0,
              dim: float = 0.0, order=None, at_ms=None, length_ms: Optional[float] = None) -> List[tuple]:
        """One of these layers in front at a time, the others behind: the attention passes between
        them. changes: how many times it passes (when: where the chances say, or at_ms=[...]); order:
        which comes in front, in turn (default: a shuffled deck, never one twice in a row); glide 0..1:
        each change takes that part of the shorter of its two stretches (0: a cut of 20 ms); floor_db:
        how far behind the others are (-60: gone); dim 0..1: and how much darker. The whole keeps its
        level through every change (equal power). Returns [(start ms, the layer in front)]."""
        import audio_events
        names = [str(n) for n in layers]
        span = self._root_length(length_ms, "focus")
        plan = audio_events.focus_plan(names, span, changes, order, at_ms)
        weights = audio_events.focus_weights(names, plan, span, glide, floor_db)
        for n in names:
            self.layer(n)._focus = (weights[n], weights[n + "#front"], float(dim))
        self.focused = [list(p) for p in plan]
        return plan

    FINISH_KEYS = ("clean", "bright", "body", "mud", "glue")

    def finish(self, **amounts: float) -> "Canvas":
        """How the mix ends: ae.finish runs once on it after the masters, by itself in a recipe's run (glue
        0.2 when nothing is said; the runner sets auto_finish), and whenever this was called; this sets its amounts (clean, bright, body, mud, glue). A master that runs ae.finish
        itself takes its place. Only the canvas itself, never a layer (a layer's own tone: layer.master)."""
        if self.parent is not None:
            raise ValueError("finish is the mix's end: call it on the canvas, not on a layer (layer.master for "
                             "a layer's own tone)")
        unknown = [k for k in amounts if k not in self.FINISH_KEYS]
        if unknown:
            raise TypeError(f"finish takes {', '.join(self.FINISH_KEYS)}, not {', '.join(unknown)}")
        self.ending.update({k: float(v) for k, v in amounts.items()})
        return self

    def master(self, fn, label: str = "") -> None:
        """fn(samples) -> samples, run on the whole mix when it is rendered (on a layer: on that layer
        alone), after the ones given before and before the peak trim: what binds the sounds together (a
        glue compression, a drive over everything, a room, a last filter); it may give a Sound back:
        canvas.master(lambda y: ae.finish(y, sr, glue=0.3))."""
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
        if DRY[0]:
            return np.ascontiguousarray(y, dtype=np.float32)
        self._chances(base)
        mark = ae.FINISHED[0]
        for fn in self._master:
            out = fn(y)
            done = ac.channels(np.nan_to_num(ac.as_frames(getattr(out, "samples", out))), self.channels).astype(np.float32)
            y = done if total is None else _cut(done, total, self.sr, self.length_ms)
        if self.parent is None and (self.auto_finish or self.ending) and ae.FINISHED[0] == mark:   # the mix's end, once
            done = ac.channels(ae.finish(y, self.sr, **{**ae.MIX_FINISH, **self.ending}), self.channels).astype(np.float32)
            y = done if total is None else _cut(done, total, self.sr, self.length_ms)
        return np.ascontiguousarray(y, dtype=np.float32)

    def _mix(self, base: int, mute: frozenset, total: Optional[int]) -> np.ndarray:
        """Its own sounds and its layers (each through its own chain, level and side), and its buses
        (what was sent to them, through their chains), as long as all of it (total None) or exactly
        total frames."""
        if self.buses:
            self._feeds = {}
        parts = [(ac.ms(self.sr, p["at_ms"]), x) for p, x in self._own]
        for name, fed in self._event_feeds.items():   # what its events sent, at its level
            for y in fed:
                self._feed(self._owner(name), name, y * (ac.db(self.gain_db) if self.parent is not None else 1.0))
        for lay in self.layers.values():
            if lay.path in mute or lay.name in mute:
                continue
            parts.append((0, lay._bus(base, mute)))
        if self.buses:
            import zlib
            for name, (fn, gain) in self.buses.items():
                fed = self._feeds.get(name)
                if DRY[0] or fed is None or not np.any(fed):
                    continue
                ac._chances["rng"] = np.random.default_rng([base, zlib.crc32(f"{self.path}@{name}".encode())])
                out = fn(fed)
                out = ac.channels(np.nan_to_num(ac.as_frames(getattr(out, "samples", out))), self.channels)
                parts.append((0, (out * ac.db(gain)).astype(np.float32)))
            self._feeds = None
        n = max((a + len(x) for a, x in parts), default=0) if total is None else total
        out = np.zeros((n, self.channels), dtype=np.float32)
        for a, x in parts:
            if a < n:
                out[a:a + len(x)] += x[:n - a]
        return out

    def _bus(self, base: int, mute: frozenset) -> np.ndarray:
        """A layer as its parent mixes it: its mix, its chain, its level, its side; and what it sends."""
        y = self._chain(self._mix(base, mute, None), base, None)
        y = y * ac.db(self.gain_db)
        focus = getattr(self, "_focus", None)
        if focus is not None:   # canvas.focus: its gain and dimming over time
            import audio_events
            y = audio_events.apply_focus(y, self.sr, focus[0], focus[1], focus[2])
        if self.pan is not None and self.channels == 2:
            y = at.pan(y, self.pan, sr=self.sr)
        for name, gain in self.sends.items():   # after its fader: a send follows the layer
            self._feed(self.parent._owner(name) if self.parent is not None else self._owner(name), name,
                       (y * ac.db(gain)).astype(np.float32))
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
                **({"layers": layers} if layers else {}), **({"master": list(self.mastered)} if self.mastered else {}),
                **({"focus": self.focused} if getattr(self, "focused", None) else {}),
                **({"buses": self._bus_manifest()} if self.buses else {})}

    def _bus_manifest(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for name, (_, gain) in self.buses.items():
            fed = [c.path or "(canvas)" for c in [self] + self.all_layers()
                   if (name in c.sends or name in c._event_feeds) and c._owner(name) is self]
            out[name] = {"gain_db": gain, "fed_by": fed}
        return out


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
REFERENCE_POOL = 6     # for words, the reference is one of so many best matches (one a file), by the run's chances
HOLD = 0.3             # toward: a try loses this much of what it lost of the material (1 - kept: closeness to it)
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
    found = _spread.get(key)
    if found is None:
        _, matrix, _ = corpus._space(len(vector))
        found = np.sort(matrix @ vector)
        if len(_spread) > 64:
            _spread.clear()
        _spread[key] = found
    return found


EMBEDDINGS = 2048   # embeddings remembered, by sound (the same sound measured again costs nothing)
_embeddings: Dict[tuple, np.ndarray] = {}


def _embedding(corpus, s: "Sound") -> np.ndarray:
    """The sound's CLAP embedding, centred as the database's files: made once per sound (its content,
    _key_of) and database."""
    key = (getattr(corpus, "path", id(corpus)), _key_of(s))
    found = _embeddings.get(key)
    if found is None:
        found = corpus.centred(corpus.sound_embedding(s.samples[:ac.ms(s.sr, MEASURE_MS)], s.sr))
        if len(_embeddings) > EMBEDDINGS:
            _embeddings.clear()
        _embeddings[key] = found
    return found


def _stored_embedding(corpus, unit) -> Optional[np.ndarray]:
    """A unit's own CLAP embedding as its database keeps it, centred as _embedding's (None: another
    database, or none kept): measuring it as found costs nothing."""
    try:
        if getattr(getattr(unit, "corpus", None), "path", None) != getattr(corpus, "path", None):
            return None
        v = corpus.raw_vector(unit.file) if unit.level == "file" else corpus.raw_own_vector(unit.id)
        return None if v is None else corpus.centred(v)
    except Exception:  # noqa: BLE001
        return None


def closeness(sound, target, sr: Optional[float] = None) -> Optional[float]:
    """How close a sound (a Sound, a unit, samples with sr) is to a target, 0..1, or None when nothing
    of it can be measured. target: words ("dry scales sliding over sand"); a sound (like); a layer (its
    text); or {"text", "like", "centroid_mean" (Hz), "duration_ms"} for several at once (their mean).
    Words and sounds on the database's scale: 0.9 = closer to them than 90% of the database's files.
    Brightness and length: 1 on the target, 0 two octaves or four times away."""
    s = _as_sound(sound, sr)
    return _closeness(s, _target(target, s.sr))


def _closeness(s: "Sound", t: Dict[str, Any], e: Optional[np.ndarray] = None) -> Optional[float]:
    """closeness of a Sound to a target (_target), with the sound's embedding when already made (e)."""
    parts: List[float] = []
    corpus = _measurer() if (t.get("text") or t.get("like") is not None) else None
    if corpus is not None and len(s.samples):
        try:
            e = _embedding(corpus, s) if e is None else e
            if t.get("text"):
                w = corpus._words(t["text"])
                files = _sorted_against(corpus, ("text", t["text"]), w)
                parts.append(float(np.searchsorted(files, float(e @ w)) / max(len(files), 1)))
            if t.get("like") is not None:
                r = _embedding(corpus, t["like"])
                files = _sorted_against(corpus, ("like", _key_of(t["like"])), r)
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


def _base_key() -> list:
    """The run key of the batch's first option (this run's own outside a batch): the choices every
    option shares are made with it. A thread trying candidates (_trials) has it as its own."""
    if getattr(ac._own_chances, "run", None) is not None:
        return ac.run_key()
    key = list(ac._chances["run"])
    if _batch["options"] <= 1 or len(key) < 2:
        return key
    base = _batch["base"] if _batch["base"] is not None else key[-1] - (_batch["option"] - 1)
    return key[:-1] + [abs(int(base))]


def _reference(t: Dict[str, Any], s: "Sound", key: Optional[list] = None) -> Optional["Sound"]:
    """The sound whose colour the ways borrow: the target's own (like), else one of the database's
    REFERENCE_POOL best matches for the words (its first REFERENCE_MS), picked by the run's seed and
    variation (each option of a batch its own: one reference for all would pull every option onto the
    same sound), never from the sound's own file."""
    import zlib
    if t.get("like") is not None:
        return t["like"].slice(0, REFERENCE_MS)
    if not t.get("text"):
        return None
    corpus = _measurer()
    if corpus is None:
        return None
    units = {str(src.get("unit")) for src in s.sources if src.get("unit") is not None}
    paths = {src.get("path") for src in s.sources if src.get("path")}
    try:
        found = [u for u in corpus.find(text=t["text"], limit=REFERENCE_POOL * 2, per_file=1)
                 if str(u.key) not in units and u.path not in paths and u.duration_ms >= 50][:REFERENCE_POOL]
        if not found:
            return None
        at = np.random.default_rng([*(ac.run_key() if key is None else key), zlib.crc32(t["text"].encode())]).integers(len(found))
        r = found[int(at)].sound(s.sr).slice(0, REFERENCE_MS)
    except Exception:  # noqa: BLE001
        return None
    r.sources = [{**src, "role": "toward"} for src in r.sources]
    return r


WAYS = ("formant", "tilt", "spectrum", "cross", "imprint", "recompose")
WAY_CALLS = {"formant": {"formant"}, "tilt": {"filter", "band"}, "spectrum": {"match_spectrum"}, "cross": {"cross"},
             "imprint": {"imprint", "convolve"}, "recompose": {"recompose", "decompose", "rebuild"}}
PLACE_CALLS = {"pitch": {"tune", "pitch", "pitchshift"}, "length": {"fit", "stretch"}}
NEGATIVE_COST = 0.5   # a try that comes closer to what the user does not want loses this much of what it moved there


def _negative() -> tuple:
    """The instance's negative prompt: (its terms, the calls that would make them: settings.negative_calls)."""
    try:
        import audio_corpus
        terms = audio_corpus.negative()
    except Exception:  # noqa: BLE001
        terms = []
    if not terms:
        return [], frozenset()
    from bach_mcp.audio_processing.settings import negative_calls
    return list(terms), negative_calls(terms)


def against(sound, terms=None, sr: Optional[float] = None) -> Optional[Dict[str, float]]:
    """How close a sound is to each thing the user does not want (the negative prompt's terms, or those
    given), on closeness's scale; None when they cannot be measured or there are none."""
    terms = _negative()[0] if terms is None else list(terms)
    if not terms:
        return None
    out = {t: closeness(sound, t, sr) for t in terms}
    out = {t: v for t, v in out.items() if v is not None}
    return out or None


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


RULE_GAP_OCTAVES = 0.5   # toward by rule: a colour this far from the reference's moves by formant, else by spectrum
KEEP_GAIN = 0.05         # toward: a way is kept only when it comes this much closer (less is not heard)


def _rule_ways(s: "Sound", t: Dict[str, Any], ref: Optional["Sound"], most: float, allowed) -> List[tuple]:
    """toward without ways named: ONE way, chosen by rule, not by measuring each (the differences between
    ways are a few hundredths; the choice of material is where listening pays). A centroid to reach:
    the formant to it. A reference: its brightness far from this sound's (RULE_GAP_OCTAVES): the formant
    by that gap; else its spectrum, half way. A way the negative prompt refuses is not taken."""
    allowed = set(allowed)
    if t.get("centroid_mean") and "formant" in allowed:
        return _ways(s, t, ref, most, ["formant"])[:1]
    if ref is None:
        return []
    c, r = _centroid(s), _centroid(ref)
    if c and r and abs(np.log2(r / c)) > RULE_GAP_OCTAVES and "formant" in allowed:
        cents = float(np.clip(1200 * np.log2(r / c), -900 * most, 900 * most))
        return [(f"formant {cents:+.0f} c (to the reference)", lambda cents=cents: s.formant(cents))]
    if "spectrum" in allowed:
        return [(f"spectrum of the reference {0.5 * most:.2f}", lambda: s.match_spectrum(ref, 0.5 * most))]
    if "tilt" in allowed and c and r:
        label, db = ("brighter", 9.0 * most) if r > c else ("darker", -9.0 * most)
        return [(f"{label} (highshelf 2500 Hz {db:+.0f} dB)", lambda db=db: s.filter("highshelf", 2500.0, 0.707, db))]
    return []


def _key_of(s: "Sound") -> tuple:
    import zlib
    step = max(1, len(s.samples) // 4096)
    return (tuple(str(src.get("unit")) for src in s.sources), s.samples.shape, int(s.sr),
            zlib.crc32(np.ascontiguousarray(s.samples[::step]).tobytes()), len(s.history))


def toward(sound, target, sr: Optional[float] = None, ways=None, most: float = 1.0, keep: Optional[float] = None,
           hold: float = HOLD) -> "Sound":
    """The sound transformed to come closer to the target (see closeness for the targets). First its
    place: tuned to the target's "pitch" (midicents; from a unit's own pitch) and fitted to its
    "duration_ms". Then its colour: without ways, one way chosen by rule (_rule_ways), measured once;
    with ways= named, each of them tried at amounts up to `most` (0..1), each result measured. The
    closest is kept when it is closer than the sound as found by `keep` (KEEP_GAIN; else the sound as
    found). Each try is also measured against the material itself
    ("kept": its closeness to the sound as found) and loses `hold` times what it lost of it: closer to
    the words, but not by becoming another sound (hold 0: the closest whatever is left of the material;
    1: the material's character weighs as much as the words). For words, the colour is borrowed from
    one of the database's best matches for them, by the run's seed and variation. The history says
    which way, the closeness before and after, how much of the material each try kept, and every try.
    What was chosen is remembered: the same sound toward the same target is not measured again. In a
    batch, the ways are measured once, with the first option's reference: each other option does the
    way chosen with its own reference, unmeasured (the history says "measured with")."""
    unit = sound if hasattr(sound, "key") and hasattr(sound, "sound") else None
    s = _as_sound(sound, sr)
    t = _target(target, s.sr)
    keep = KEEP_GAIN if keep is None else float(keep)
    rule = ways is None
    most = float(np.clip(most, 0.0, 1.0))
    terms, refused = _negative()   # what the user does not want: no way that makes it, no try toward it
    left_out = [w for w in (WAYS if ways is None else ways) if WAY_CALLS.get(w, set()) & refused]
    left_out += [f"{k} (the place)" for k, calls in PLACE_CALLS.items() if calls & refused]
    ways = [w for w in (WAYS if ways is None else ways) if not WAY_CALLS.get(w, set()) & refused]
    if PLACE_CALLS["pitch"] & refused:
        t.pop("pitch", None)
    if PLACE_CALLS["length"] & refused:
        t.pop("duration_ms", None)
    if t.get("pitch") is not None and unit is not None:
        has = unit.get("pitch") if hasattr(unit, "get") else None
        if has is not None and (unit.get("pitched", 1) or 0) >= 0.5:
            s = s.tune(float(has), float(t["pitch"]))
    if t.get("duration_ms") and s.ms > 0 and abs(np.log2(s.ms / float(t["duration_ms"]))) > 0.05:
        s = s.fit(float(t["duration_ms"]))
    colour = {k: v for k, v in t.items() if k in ("text", "like", "centroid_mean")}
    if not colour or most <= 0:
        return s
    hold = float(np.clip(hold, 0.0, 1.0))
    base = _base_key()
    ref = _reference(colour, s, base)   # what the ways are measured with: the same for every option
    own_ref = ref if ac.run_key() == base else _reference(colour, s)   # what this option borrows from
    key = (_key_of(s), json.dumps({k: (v if k != "like" else _key_of(v)) for k, v in colour.items()}, default=str),
           ("rule",) if rule else tuple(ways), tuple(ways), round(most, 3), keep, round(hold, 3), tuple(terms),
           None if ref is None else _key_of(ref))

    def tries(reference):
        return _rule_ways(s, colour, reference, most, ways) if rule else _ways(s, colour, reference, most, ways)
    chosen = _toward.get(key)
    if chosen is None:
        corpus = _measurer() if (colour.get("text") or colour.get("like") is not None) else None
        try:
            own = _embedding(corpus, s) if corpus is not None and len(s.samples) else None
        except Exception:  # noqa: BLE001 — not measured: closeness says so
            own = None
        before = _closeness(s, colour, own)
        if before is None:
            return s._made(s.samples, "toward", {"target": _plain_target(colour), "measured": False,
                                                  **({"left out": left_out} if left_out else {})}, [])
        own_scale = _sorted_against(corpus, ("like", _key_of(s)), own) if own is not None and hold > 0 else None
        level = at.loudness(s.samples, s.sr)

        def bad(y) -> Optional[float]:   # the closest it is to something the user does not want
            found = against(y, terms) if terms else None
            return max(found.values()) if found else None
        bad_before = bad(s)
        tried: Dict[str, float] = {"as found": before}
        worth: Dict[str, float] = {"as found": before}
        kept: Dict[str, float] = {}
        toward_bad: Dict[str, float] = {}
        best, best_sound = "as found", None
        for label, fn in tries(ref):
            try:
                y = fn()
                y = Sound(at.match_loudness(y.samples, y.sr, level), y.sr, y.sources, y.history)
                e = _embedding(corpus, y) if own is not None else None
                score = _closeness(y, colour, e)
                worse = bad(y) if bad_before is not None else None
            except Exception:  # noqa: BLE001 — a way that cannot treat this sound is not taken
                continue
            if score is None:
                continue
            tried[label] = score
            worth[label] = score
            if own_scale is not None and e is not None:   # how much of the material is left
                kept[label] = round(float(np.searchsorted(own_scale, float(e @ own)) / max(len(own_scale), 1)), 3)
                worth[label] -= hold * (1.0 - kept[label])
            if worse is not None and worse > bad_before:
                toward_bad[label] = round(worse, 3)
                worth[label] -= NEGATIVE_COST * (worse - bad_before)
            if worth[label] > worth[best] and (best != "as found" or worth[label] >= before + keep):
                best, best_sound = label, y
        chosen = {"way": best, "before": before, "after": tried[best], "tried": tried,
                  **({"kept": kept, "hold": hold} if kept else {}),
                  "reference": [src.get("unit") for src in ref.sources] if ref is not None else None,
                  **({"negative": {"terms": terms, "before": None if bad_before is None else round(bad_before, 3),
                                   "toward it": toward_bad}} if terms else {})}
        if len(_toward) > 256:
            _toward.clear()
        _toward[key] = chosen
        result = best_sound if best_sound is not None and own_ref is ref else None
    else:   # chosen before: done again, not measured
        result = None
    if result is None:
        result = s
        if chosen["way"] != "as found":
            fn = dict(tries(own_ref if own_ref is not None else ref)).get(chosen["way"]) \
                or dict(tries(ref)).get(chosen["way"])
            if fn is not None:
                y = fn()
                result = Sound(at.match_loudness(y.samples, y.sr, at.loudness(s.samples, s.sr)), y.sr, y.sources, y.history)
    mine = [src.get("unit") for src in own_ref.sources] if own_ref is not None else None
    record = {"target": _plain_target(colour), "way": chosen["way"], "before": chosen["before"], "after": chosen["after"],
              "tried": chosen["tried"], **({"kept": chosen["kept"], "hold": chosen["hold"]} if chosen.get("kept") else {}),
              **({"reference": mine} if mine else {}),
              **({"measured with": chosen["reference"]} if chosen.get("reference") and chosen["reference"] != mine else {}),
              **({"negative": chosen["negative"]} if chosen.get("negative") else {}),
              **({"left out": left_out} if left_out else {})}
    return Sound(result.samples, result.sr, result.sources, s.history + [{"op": "toward", "args": record}])


def _plain_target(t: Dict[str, Any]) -> Dict[str, Any]:
    return {k: (_plain(v) if k == "like" else v) for k, v in t.items()}


# ── Process: a chain of named tools, fitted to the sound ────────────────── #
# A sound designer names the processing ("a little high cut, compress hard, a big hall"), then sets
# each amount by ear on the sound in front of them. process() does both: the chain as written, then
# each amount moved on this sound (within the leash) toward what the chain is meant to do and what the
# result should be, plus a colour EQ. Measured on the style bench (2026-12-03): written and fitted beat
# a profile alone and the chain as written.

PROCESS_FIT_MS = 10000.0   # process: the fit listens to so much of the start; the whole sound gets the fitted chain
PROCESS_LEASH = 0.25       # ... each amount stays so close to the written one
PROCESS_CALLS = {   # what the negative prompt's words name, per tool (settings.negative_calls)
    "highpass": {"highpassfilter", "filter", "band"}, "lowpass": {"lowpassfilter", "filter", "band"},
    "ladder lp": {"lowpassfilter", "filter", "band"}, "pitch down": {"pitch", "pitchshift"},
    "transient": {"transients"}, "compress": {"compress"}, "squash slow": {"compress", "duck"},
    "drive": {"distort"}, "clip": {"distort", "clip"}, "bitcrush": {"crush"}, "resample": {"crush"},
    "decimate": {"crush"}, "mp3": {"crush"}, "tremolo": {"tremolo"}, "tremolo slow": {"tremolo"},
    "chorus": {"chorus"}, "combs metal": {"resonate", "comb"}, "slapback": {"delay", "echo"},
    "delay": {"delay", "echo"}, "reverb": {"reverb", "room", "convolve"}, "reverb big": {"reverb", "room", "convolve"},
    "narrow": {"mono", "width"}, "width": {"width"}, "hiss": {"hiss", "noise"}}
_processes: Dict[tuple, Dict[str, Any]] = {}
_methods: Dict[int, Any] = {}


def _style():
    from bach_mcp.audio_processing.style import effects, profile, transfer
    return effects, profile, transfer


def process_tools() -> Dict[str, str]:
    """{tool: what it is and what its amount 0..1 spans}: the tools process() names."""
    return dict(_style()[0].TOOL_NOTES)


def _spec_of(spec) -> Dict[str, Any]:
    """{"process": {tool: amount}, ...}: from a bare {tool: amount} too. Names not among the tools raise."""
    E = _style()[0]
    spec = dict(spec or {})
    if "process" not in spec:
        spec = {"process": spec}
    chain = spec["process"]
    if isinstance(chain, list):
        chain = {str(r.get("tool")): r.get("amount", 0.5) for r in chain if isinstance(r, dict)}
    unknown = [t for t in chain if t not in E.TOOLS]
    if unknown:
        raise ValueError(f"process: no tool {', '.join(map(repr, unknown))}; the tools: {', '.join(E.TOOLS)}")
    spec["process"] = {t: float(np.clip(float(a), 0.0, 1.0)) for t, a in chain.items() if float(a) > 0}
    return spec


def process(sound, spec, sr: Optional[float] = None, fit: bool = True, leash: Optional[float] = PROCESS_LEASH,
            fit_ms: float = PROCESS_FIT_MS) -> "Sound":
    """The sound through a chain of named tools, each at an amount 0..1 (process_tools() says what each
    is and what its amount spans): spec = {tool: amount}, or {"process": {tool: amount}, "dims": {...},
    "colour": {...}} with what the result should be in the profile's words (style.transfer's SPEC). With
    fit, each amount is moved on this sound, within `leash` of the written one (None: free; a tool may
    still be dropped), toward what the written chain does to such a sound and what dims/colour say, and a
    colour EQ is added; fit=False: the chain as written. The fit listens to the first fit_ms; the whole
    sound gets the fitted chain, at the sound's own loudness. Tools the negative prompt names are left out.
    The history says the chain as written, as fitted, the EQ, and what was left out. The same sound with
    the same spec is fitted once."""
    s = _as_sound(sound, sr)
    E, P, T = _style()
    spec = _spec_of(spec)
    written = dict(spec["process"])
    refused = _negative()[1]
    left_out = [t for t in written if PROCESS_CALLS.get(t, set()) & refused or set(t.split()) & refused]
    spec["process"] = {t: a for t, a in written.items() if t not in left_out}
    record: Dict[str, Any] = {"written": written, **({"left out": left_out} if left_out else {})}
    if not spec["process"] or not len(s.samples):
        return s._made(s.samples, "process", {**record, "fitted": {}}, [])
    key = (_key_of(s), json.dumps(spec, sort_keys=True, default=str), bool(fit), leash, float(fit_ms))
    done = _processes.get(key)
    if done is None:
        if fit:
            n = min(len(s.samples), max(1, ac.ms(s.sr, fit_ms)))
            method = _methods.get(int(s.sr))
            if method is None:
                method = _methods[int(s.sr)] = T.Method(sr=s.sr)
            out = method.follow(spec, [s.samples[:n]], leash=leash)
            info = out["info"]
            eq = np.asarray(info["eqs"][0], dtype=np.float32)
            done = {"fitted": {t: round(float(a), 3) for t, a in info["each"][0].items()},
                    "eq": eq if np.any(np.abs(eq) > 0.05) else None,
                    "measured_ms": round(n * 1000.0 / s.sr), "loss": [info["loss_dry"][0], info["loss_fitted"][0]]}
        else:
            done = {"fitted": dict(spec["process"]), "eq": None}
        if len(_processes) > 128:
            _processes.clear()
        _processes[key] = done
    chain = done["fitted"]   # rendered again from what is kept: the same sound every time
    whole = E.apply_tools(s.samples, s.sr, list(chain), list(chain.values()), done["eq"], tail=True)
    eq = done.get("eq")
    record.update({"fitted": done["fitted"],
                   **({"eq_db": {f"{hz:.0f} Hz": round(float(d), 1) for hz, d in zip(P.COLOUR_CENTRES, eq) if abs(d) >= 0.5}}
                      if eq is not None else {}),
                   **({"measured_ms": done["measured_ms"], "loss": done["loss"]} if "loss" in done else {"as written": True})})
    return s._made(whole, "process", record, [])


# ── Becomes: material chosen for what it can be made into ───────────────── #
# A sound designer does not take the sound that already is the result: a drawer of cutlery can become
# a shimmering bell. A role says what its sound becomes ("becomes": words in the .json, or
# material(p, role, becomes=<words or the recipe's own treatment>)); material then finds by both
# the role's words and those, prepares each candidate (prepare), tries the best of them through the
# treatment and ranks them by how close the result comes: as found -> prepared -> after.

PREPARE = {"trim": True, "low_hz": 30.0, "parts": True, "dereverb": 0.0, "level": True}   # a role's "prepare" changes any
LEVEL_LUFS = -23.0     # prepare: every unit at this loudness (its active part, BS.1770 gated), so a recipe's gain_db
                       # means the same in every option, whatever file each one takes; "level": a number, another
                       # loudness; false, the unit as loud as it was recorded
LEVEL_MOST_DB = 40.0   # ... moved at most so far
LEVEL_PEAK = 0.999     # ... and never past this peak (a hit with a high crest comes a little quieter)
TRIM_DB = -50.0        # prepare: the silence at either end, so far under the peak, is trimmed
TRIM_MARGIN_MS = 5.0   # ... all but so much of it
PART_GAIN = 0.05       # prepare: a part (harmonic, percussive) is taken when so much closer to the target than the whole
AUDITION = 12          # becomes: so many candidates tried (a batch: at least two per option); a role's "audition" changes it
AUDITION_SECONDS = 20.0   # ... at most so long per role (at least one is tried)
OWN_FLOOR = 0.65          # becomes: a candidate as found is this close to the role's own words (0.65: closer than 65%
                          # of the database's files), else it is not that material: a loose gate, not a ranking
OWN_MARGIN = 0.05         # ... with none that close: those within this of the closest
AUDITION_SR = 48000.0
_become = {"on": True}   # the instance's become_mode (set_become): off, nothing is tried
_auditions: Dict[tuple, Dict[str, Any]] = {}   # what a unit became, by unit, preparation, target, treatment
_selection: Dict[str, Dict[str, Any]] = {}     # this run's choice per role, for the listen test (selection_line)


def set_become(on: Any = True) -> None:
    """The instance's become_mode (the worker sets it from the settings before a run): off, material
    chooses as found, nothing tried and no part looked for (unit.become still treats)."""
    _become["on"] = bool(on)


def _how(role: Dict[str, Any], prepare: Any = True) -> Optional[Dict[str, Any]]:
    """How a role's sounds are prepared: PREPARE, the role's "prepare" over it, material's over that;
    None when either says false."""
    if prepare is False or role.get("prepare") is False:
        return None
    how = dict(PREPARE)
    if isinstance(role.get("prepare"), dict):
        how.update(role["prepare"])
    if isinstance(prepare, dict):
        how.update(prepare)
    return how


def preparation(s: "Sound", how: Optional[Dict[str, Any]] = None, target=None) -> List[Dict[str, Any]]:
    """The steps that prepare a sound (as found), decided from it: its silence trimmed (trim), the
    part of it closest to the target taken when clearly closer than the whole (parts: its harmonic
    or percussive part; only with a target), its room taken out (dereverb: an amount, 0 none), its
    rumble cut (low_hz), and last its loudness set (level: LEVEL_LUFS, or the number given). Steps are plain
    values: apply_preparation does them at any rate."""
    how = {**PREPARE, **(how or {})}
    steps: List[Dict[str, Any]] = []
    x = s.samples
    if not len(x):
        return steps
    start, end = 0.0, s.ms
    if how.get("trim"):
        level = np.abs(x).max(axis=1)
        peak = float(level.max())
        if peak > 0:
            loud = np.nonzero(level > peak * ac.db(TRIM_DB))[0]
            a = max(0.0, loud[0] * 1000.0 / s.sr - TRIM_MARGIN_MS)
            b = min(s.ms, (loud[-1] + 1) * 1000.0 / s.sr + TRIM_MARGIN_MS)
            if a > 1.0 or b < s.ms - 1.0:
                start, end = a, b
                steps.append({"op": "slice", "start_ms": round(a, 2), "end_ms": round(b, 2)})
    if how.get("parts") and target and end - start >= 100.0:
        part = s.slice(start, min(end, start + MEASURE_MS))
        t = _target(target, s.sr)
        whole = _closeness(part, t)
        if whole is not None:
            h, pc = part.split()
            scores = {"harmonic": _closeness(h, t), "percussive": _closeness(pc, t)}
            known = [k for k, v in scores.items() if v is not None]
            best = max(known, key=lambda k: scores[k]) if known else None
            if best is not None and scores[best] >= whole + PART_GAIN:
                steps.append({"op": best, "closeness": {"whole": whole, best: scores[best]}})
    if how.get("dereverb"):
        steps.append({"op": "dereverb", "amount": float(how["dereverb"])})
    if how.get("low_hz") and float(how["low_hz"]) < s.sr / 2.0:
        steps.append({"op": "band", "low": float(how["low_hz"])})
    level = how.get("level")
    if level is not None and level is not False:   # last: measured on the sound the steps before made
        steps.append({"op": "level", "lufs": LEVEL_LUFS if level is True else float(level)})
    return steps


def _leveled(s: "Sound", lufs: float) -> "Sound":
    """The sound at `lufs` (integrated, gated: its active part, so a ring counts and not only its strike), moved
    at most LEVEL_MOST_DB, its peak at most LEVEL_PEAK; as it is when silent or not measurable."""
    import audio_treat
    if not len(s.samples):
        return s
    have = audio_treat.loudness(s.samples, s.sr)
    peak = float(np.max(np.abs(s.samples)))
    if not np.isfinite(have) or have < -90.0 or peak <= 0:
        return s
    g = float(np.clip(lufs - have, -LEVEL_MOST_DB, LEVEL_MOST_DB))
    g = min(g, ac.to_db(LEVEL_PEAK / peak))
    return s if abs(g) < 0.05 else s.gain(round(g, 2))


def apply_preparation(s: "Sound", steps: Optional[List[Dict[str, Any]]]) -> "Sound":
    """The sound with the steps of preparation done (each in its history); a step that cannot be done
    on it (too short) is left out."""
    for st in steps or []:
        op = st.get("op")
        try:
            if op == "slice":
                s = s.slice(float(st["start_ms"]), float(st["end_ms"]))
            elif op in ("harmonic", "percussive"):
                s = getattr(s, op)()
            elif op == "dereverb":
                s = s.dereverb(float(st.get("amount", 1.0)))
            elif op == "band":
                s = s.band(low=float(st["low"]))
            elif op == "level":
                s = _leveled(s, float(st.get("lufs", LEVEL_LUFS)))
        except Exception:  # noqa: BLE001
            continue
    return s


def prepare(sound, how: Optional[Dict[str, Any]] = None, target=None, sr: Optional[float] = None) -> "Sound":
    """A sound (a unit as found, a Sound, samples with sr) prepared (preparation): the target, words or
    a layer, decides which part of it is taken."""
    if hasattr(sound, "key") and hasattr(sound, "sound"):
        s = sound.sound(sr or 48000.0, raw=True)
    else:
        s = _as_sound(sound, sr)
    return apply_preparation(s, preparation(s, how, target))


def _as_result(y, sr: float) -> "Sound":
    """What a treatment gave, as a Sound."""
    if isinstance(y, Sound):
        return y
    if isinstance(y, Canvas):
        return Sound(y.render(), y.sr)
    if hasattr(y, "key") and hasattr(y, "sound"):
        return y.sound(sr)
    if isinstance(y, np.ndarray):
        return Sound(y, sr)
    raise TypeError(f"becomes: the treatment gave a {type(y).__name__}, not a Sound, a Canvas or samples")


def _treatment_key(treatment) -> tuple:
    """A treatment as a cache key: words, or its code alone. The values the code reads (p's sliders,
    its seed and variation) are left out: candidates are tried once per treatment, and a slider moved
    (or a quality's ends) chooses among them again without trying them again."""
    if isinstance(treatment, str):
        return ("words", treatment)
    code = getattr(treatment, "__code__", None)
    if code is None:
        return ("callable", repr(treatment))
    return ("code", code.co_code, repr(code.co_consts)[:4000], code.co_names)


def _first_option_key(p) -> list:
    """The run key of the batch's first option, from p (what the candidates are tried with: every
    option tries alike, and shares what was tried)."""
    option = _batch["option"]
    base = _batch["base"] if _batch["base"] is not None else int((p or {}).get("variation", 1) or 0) - (option - 1)
    return ac.seeds(p) + [abs(int(base))]


AUDITION_WORKERS: Optional[int] = None   # candidates tried at once; None: from the computer (_workers)
MOST_WORKERS = 2   # more is slower: CLAP (onnxruntime) and numpy's FFT already take two cores each; measured
                   # 2026-12-04 on free.py's audition: 2 at once 25 s, 4 28 s, 8 44 s
_cores: Dict[str, int] = {}


def _workers() -> int:
    """How many candidates are tried at once: AUDITION_WORKERS, else the strong cores less two
    (left to Max's audio and the rest; bach_mcp.utilities.cores), at most MOST_WORKERS, at least 1."""
    if AUDITION_WORKERS is not None:
        return max(1, int(AUDITION_WORKERS))
    if "fast" not in _cores:
        from bach_mcp.utilities.cores import strong_cores
        _cores["fast"] = strong_cores()
    return max(1, min(MOST_WORKERS, _cores["fast"] - 2))


def unit_preparation(u, s: "Sound") -> List[Dict[str, Any]]:
    """The steps that prepare a unit material() gave (Unit.sound), decided once per unit, preparation
    and target (s: the unit as found)."""
    how = dict(getattr(u, "prepare", None) or {})
    target = how.pop("target", None)
    key = (getattr(u.corpus, "path", None), u.key, json.dumps(how, sort_keys=True, default=str), target)
    steps = _preparations.get(key)
    if steps is None:
        steps = preparation(s, how, target)
        if len(_preparations) > 1024:
            _preparations.clear()
        _preparations[key] = steps
    return [dict(st) for st in steps]


_preparations: Dict[tuple, List[Dict[str, Any]]] = {}


def _try(u, t: Dict[str, Any], treatment, how: Optional[Dict[str, Any]], own: Optional[str] = None) -> Dict[str, Any]:
    """One candidate tried: its closeness to the target as found (its stored embedding when its database
    keeps one), prepared (without parts: those only for the units chosen), and after the recipe's own
    treatment (code; words are not tried: toward would rank every candidate by how near it comes to the
    database's typical sound for them); own: its closeness as found to the role's own words."""
    whole = u.sound(AUDITION_SR, raw=True)
    steps = preparation(whole, {**how, "parts": False}, None) if how is not None else []
    measured = [dict(st) for st in steps]   # only its first MEASURE_MS are prepared and treated
    if measured and measured[0]["op"] == "slice":
        measured[0]["end_ms"] = min(measured[0]["end_ms"], measured[0]["start_ms"] + MEASURE_MS)
    else:
        measured.insert(0, {"op": "slice", "start_ms": 0.0, "end_ms": MEASURE_MS})
    ready = apply_preparation(whole, measured)
    corpus = _measurer()
    stored = _stored_embedding(corpus, u) if corpus is not None else None
    found = _closeness(whole.slice(0, MEASURE_MS), t, stored)
    mine = found if not own or own == t.get("text") else _closeness(whole.slice(0, MEASURE_MS), {"text": own}, stored)
    prepared = _closeness(ready, t) if steps else found
    if callable(treatment):
        y = _as_result(treatment(ready), ready.sr)
        way, after = "the code", _closeness(y, t)
    else:
        way, after = None, None
    return {"steps": steps, "found": found, "own": mine, "prepared": prepared, "after": after, "way": way}


def _trials(units: list, job, deadline: float, run: list) -> List[tuple]:
    """[(unit, result or exception or None)] in the units' order: job(u) for each, at most _workers() at
    once, each with its own chances (the first option's run key; its generator by the unit), none begun
    after the deadline (None)."""
    import time
    import zlib
    from concurrent.futures import ThreadPoolExecutor

    def one(u):
        if time.perf_counter() > deadline:
            return None
        ac.set_thread_chances(run, list(run) + [zlib.crc32(str(u.key).encode())])
        try:
            return job(u)
        except Exception as exc:  # noqa: BLE001 — said by the caller
            return exc
        finally:
            ac.set_thread_chances(None)
    workers = min(_workers(), len(units))
    if workers <= 1:
        return [(u, one(u)) for u in units]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(zip(units, pool.map(one, units)))


def _audition(name: str, role: Dict[str, Any], units: list, target: str, treatment, p, how,
              count: int, hold: float) -> tuple:
    """(the candidates tried, best first; the others): see material's becomes. Each candidate is
    measured as found against the role's own words (what it is: the floor) and, with the recipe's own
    treatment (code), once after it; ranked by what it is and what the code makes of it alike. With
    words only, by what it is alone: nothing is run on it (unit.become still goes toward the words).
    Several at once (_workers); what was tried is remembered."""
    import time
    record: Dict[str, Any] = {"target": target, "treatment": "the code" if callable(treatment) else "its words",
                              "found": len(units), "rows": [], "chosen": list((_selection.get(name) or {}).get("chosen") or [])}
    _selection[name] = record
    if _measurer() is None:
        record["not measured"] = "no CLAP"
        return [], units
    t = {"text": target}
    own = str(role.get("text") or "") or None   # what the material is, as found: the floor (OWN_FLOOR)
    started = time.perf_counter()
    run = _first_option_key(p)
    plain = json.dumps(how, sort_keys=True, default=str)
    errors: List[Exception] = []

    def tried(chosen: list, deadline: float) -> Dict[Any, Dict[str, Any]]:
        out: Dict[Any, Dict[str, Any]] = {}
        todo = []
        for u in chosen:
            key = (u.corpus.path, u.key, plain, target, own, _treatment_key(treatment), tuple(run), _scope_mark())
            r = _auditions.get(key)
            if r is None:
                todo.append((u, key))
            else:
                out[u.key] = r
        for (u, key), (_, r) in zip(todo, _trials([u for u, _ in todo],
                                                  lambda u: _try(u, t, treatment, how, own), deadline, run)):
            if r is None:
                record["out of time"] = True
            elif isinstance(r, Exception):
                errors.append(r)
            else:
                if len(_auditions) > 512:
                    _auditions.clear()
                _auditions[key] = out[u.key] = r
        return out
    pool = units[:count]
    results = tried(pool, started + AUDITION_SECONDS)
    if not results and errors and callable(treatment):
        raise errors[0]   # the treatment fails on every candidate: the recipe's code, not its material
    record["seconds"] = round(time.perf_counter() - started, 1)
    record["failed"] = len(errors)
    record["workers"] = min(_workers(), max(1, len(pool)))
    rows = [(u, results[u.key]) for u in pool if u.key in results]
    for u, r in rows:
        u.potential = {k: r.get(k) for k in ("found", "own", "prepared", "after", "way")}
        u.potential["hold"] = hold
    code = callable(treatment)
    measured = [ur for ur in rows if not code or ur[1].get("after") is not None]
    # what it is as found first: a candidate far from the role's own words is not that material, however
    # close the treatment brings it (a door slam is not a struck bar); with none close, the closest few
    owns = [ur[1]["own"] for ur in measured if ur[1].get("own") is not None]
    if owns:
        floor = OWN_FLOOR if max(owns) >= OWN_FLOOR else max(owns) - OWN_MARGIN
        record["own floor"] = round(floor, 3)
        below = [ur for ur in measured if ur[1].get("own") is not None and ur[1]["own"] < floor]
        if below:
            record["below floor"] = len(below)
        measured = [ur for ur in measured if ur[1].get("own") is None or ur[1]["own"] >= floor]
    def rank(r) -> float:   # code: what it is and what it becomes alike; words: what it is
        own = r["own"] if r.get("own") is not None else r.get("found")
        if not code:
            return own if own is not None else 0.0
        return (r["after"] + (own if own is not None else r["after"])) / 2.0
    scored = sorted(measured, key=lambda ur: (-rank(ur[1]), -(ur[1].get("prepared") or 0.0)))
    if not scored:
        record["not measured"] = "nothing measured after the treatment"
        return [], units
    record["rows"] = [{"unit": u.key, **{k: r.get(k) for k in ("found", "own", "prepared", "after", "way")},
                       "steps": [st["op"] for st in r["steps"] if st["op"] in ("dereverb",)]}
                      for u, r in scored]
    about = record.setdefault("about", {})
    for u, _ in scored:
        about.setdefault(str(u.key), describe_unit(u))
    done = {u.key for u, _ in rows}
    untried = [u for u in units if u.key not in done]
    if code:   # the recipe's own treatment decides: the better half of what it makes, the rest after them
        half = max(1, (len(scored) + 1) // 2)
        record["kept by the code"] = half
        return [u for u, _ in scored[:half]], [u for u, _ in scored[half:]] + untried
    return [u for u, _ in scored], untried


def _recall(name: str, role: Dict[str, Any], target: Optional[str], skip: set) -> list:
    """The role's candidates: found by its own search and, when its sound is to become something
    else, by those words too, taken in turn (the raw source and what is like the result)."""
    import audio_corpus
    found = [u for u in candidates(name) if u.key not in skip]
    if not target or target == role.get("text") or role.get("style"):
        return found
    try:
        also = [u for u in candidates(name, text=target) if u.key not in skip]
    except audio_corpus.CorpusError:
        also = []
    merged, seen = [], set()
    for i in range(max(len(found), len(also))):
        for side in (found, also):
            if i < len(side) and side[i].key not in seen:
                seen.add(side[i].key)
                merged.append(side[i])
    return merged


def role_plans(role: Any) -> List[str]:
    """The plans a role belongs to (its "plan": a name or a list of names, recipe_spec.role_plans); [] when it
    belongs to every plan."""
    said = role.get("plan") if isinstance(role, dict) else None
    if isinstance(said, str):
        said = [said]
    if not isinstance(said, list):
        return []
    return [str(n).strip() for n in said if isinstance(n, str) and str(n).strip()]


def _becoming(role: Dict[str, Any], becomes) -> tuple:
    """(target words, treatment) of a role: material's becomes (words or code), else the role's
    "becomes"; with code but no words, the role's own text. Never the layer's text: a role that says
    nothing of what it becomes is chosen as found (every option of every plan pulled toward one
    caption is what made options alike)."""
    words = becomes if isinstance(becomes, str) else role.get("becomes") if isinstance(role.get("becomes"), str) else None
    fn = becomes if callable(becomes) else None
    target = words or (role.get("text") if fn is not None else None)
    return target, (fn or words if target else None)


def become(unit, sr: float = 48000):
    """What a unit material() gave becomes (Unit.become): its prepared sound through the treatment
    it was chosen for (the recipe's code, or toward its words, with the role's hold)."""
    s = unit.sound(sr)
    treatment = getattr(unit, "becomes", None)
    if treatment is None:
        return s
    if callable(treatment):
        return _as_result(treatment(s), s.sr)
    return toward(s, treatment, hold=float((getattr(unit, "potential", None) or {}).get("hold", HOLD)))


def selection() -> Dict[str, Dict[str, Any]]:
    """{role: what this run's material() tried and chose}: see selection_line."""
    return {k: json.loads(json.dumps(v, default=str)) for k, v in _selection.items()}


def selection_line() -> str:
    """The listen test's Selection block: per role, what its sound becomes and how its units were
    chosen, as found -> prepared -> after the treatment."""
    if not _selection:
        return ""
    lines = []
    for name, r in _selection.items():
        about = r.get("about") or {}

        def named(k) -> str:   # the unit by its file: a wrong kind of sound shows in its name and labels
            return about.get(str(k), str(k))
        picked = list(r.get("chosen") or [])
        if r.get("plain"):
            lines.append(f"- {name}: chosen as found (no becomes: nothing tried)"
                         + (": " + "; ".join(named(k) for k in picked[:4]) if picked else ""))
            continue
        head = f'- {name}, becomes "{r["target"]}" ({r["treatment"]})'
        if r.get("not measured"):
            lines.append(f"{head}: not tried ({r['not measured']}): chosen as found"
                         + (": " + "; ".join(named(k) for k in picked[:4]) if picked else ""))
            continue
        rows = {row["unit"]: row for row in r.get("rows") or []}
        tried = len(rows) + int(r.get("failed") or 0)
        said = [f"tried {tried} of {r['found']} found in {r.get('seconds', 0):g} s"
                + (" (out of time)" if r.get("out of time") else "")
                + (f", {r['failed']} the treatment could not take" if r.get("failed") else "")]

        def one(k):
            row = rows[k]
            f = lambda v: "-" if v is None else f"{v:.2f}"   # noqa: E731
            extra = [*row.get("steps", []), *([row["way"]] if row.get("way") and row["way"] != "the code" else [])]
            own = row.get("own")
            return (f"{named(k)} " + (f"[{f(own)} its own words] " if own is not None and own != row["found"] else "")
                    + f"{f(row['found'])} -> {f(row['prepared'])}"
                    + (f" -> {f(row['after'])}" if row.get("after") is not None else "")
                    + (f" ({', '.join(extra)})" if extra else ""))
        if r.get("below floor"):
            said.append(f"{r['below floor']} left out as not this material (under {r['own floor']:.2f} to its own words "
                        "as found)")
        chosen = [k for k in picked if k in rows]
        if chosen:
            said.append("chosen " + ", ".join(one(k) for k in chosen[:4]))
        others = [k for k in picked if k not in rows]   # chosen by the user, or past the tried ones
        if others:
            said.append("also " + "; ".join(named(k) for k in others[:4]))
        best_found = max(rows, key=lambda k: rows[k]["found"] if rows[k].get("found") is not None else -1, default=None)
        if best_found is not None and best_found not in chosen:
            said.append("the closest as found was " + one(best_found))
        lines.append(f"{head}: " + "; ".join(said))
    return ("Selection (each role's units by their file: its folder and name, its level and length, what the "
            "tagger hears in it; with becomes, closeness to its words as found -> prepared -> after the "
            "treatment, 0.90 = closer than 90% of the database's files). Read the names: a loop, a pad or a "
            "wavetable where a hit was meant is the wrong material, whatever the numbers say:\n" + "\n".join(lines))


# ── What one process learned, for others (an explored run: runner.py, worker.explore) ── #

_SHARED = ("_auditions", "_preparations", "_toward", "_spread")


def share_out(path: str) -> int:
    """What this process tried and chose (the candidates through their treatment, their preparations,
    what toward chose, closeness's scale) into a file, for the other workers of an explored run: each
    entry that can be written. How many."""
    import pickle
    out, count = {}, 0
    for name in _SHARED:
        kept = {}
        for key, value in dict(globals()[name]).items():
            try:
                pickle.dumps((key, value))
            except Exception:  # noqa: BLE001 - not data: not shared
                continue
            kept[key] = value
        out[name] = kept
        count += len(kept)
    with open(path + ".tmp", "wb") as f:
        pickle.dump(out, f)
    import os
    os.replace(path + ".tmp", path)
    return count


def share_in(path: str) -> int:
    """share_out's file into this process's caches (what it has already kept is kept). How many."""
    import pickle
    with open(path, "rb") as f:
        found = pickle.load(f)
    count = 0
    for name in _SHARED:
        cache = globals()[name]
        for key, value in (found.get(name) or {}).items():
            if key not in cache:
                cache[key] = value
                count += 1
    return count


__all__ = ["Sound", "Canvas", "rng", "source", "set_rng", "manifest_of", "material", "candidates", "set_materials", "unit_key",
           "set_batch", "batch", "taken", "set_layers", "declared_layers", "closeness", "toward", "against", "WAYS",
           "prepare", "preparation", "apply_preparation", "become", "selection", "selection_line", "PREPARE",
           "set_become", "process", "process_tools", "plan_role", "PROCESS_LEASH", "PROCESS_FIT_MS"]
