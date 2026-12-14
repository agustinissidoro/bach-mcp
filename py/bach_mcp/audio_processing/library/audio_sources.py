"""audio_sources: how many different sounds a role places, and how they come back (a role's "sources").

Repetition shapes how a piece sounds as much as its material does. Two gradients, decided by the model for
each role from what the request means, and held by the code:

    "sources": {"repeat": 0.3,           0..1, how many different sounds its events use: 0 every event a sound
                                         not heard before (the pool grows with the events), 1 as few as fit
                                         (one sound, two when they must alternate); between, events^(1-repeat)
                                         (400 events at 0.5: 20 sounds, each ~20 times)
                "consecutive": 0.0,      0..1, the chance the next event keeps the sound before it: 0 never twice
                                         in a row, 1 each sound stays for its whole share (a loop, a stutter),
                                         between, runs of 1/(1-consecutive) on average
                "count": [50, null],     how many different sounds, a number (exactly) or [at least, at most]
                "wider": ["a metal hit"]}   other words to search by when the role's own find too few

A role with no "sources" is chosen as before. audio_compose.material gives the count, a voice makes its pool
as large as `repeat` says (growing it, or playing only its first ones) and its runs as `consecutive` says
(audio_events.Voice), and when the databases have too few the search widens (audio_compose._widen) before
anything repeats. What the run asked and placed is said in the answer (sources_notes).

The user's settings material_repeat and repeat_consecutive (-1: the model decides) enforce a repeat and a
consecutive on every role, over the recipe and the dials (set_enforced).

Every recipe with material has two panel dials, "repetition" and "consecutivity" (0..1, 0.5 as the recipe
says): read at each render, they move every role's repeat and consecutive toward 0 or 1 (set_dials), so
the user changes how the piece repeats without new code.

The model decides; prompt_asks(text) only points it at words that may be about it ("at least 50 different
files", "solo 4 muestras", "always new"): a hint in its settings block (prompt_row), never a rule.
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional

# Different sounds are different FILES, always (his rule 2026-12-11): two slices of one file are one sound.
KEYS = ("count", "repeat", "consecutive", "wider")
DIALS = ("repetition", "consecutivity")   # the panel's universal dials: 0.5 the recipe as written
_dials = {"repetition": 0.5, "consecutivity": 0.5}
_enforced: Dict[str, Optional[float]] = {"repeat": None, "consecutive": None}   # the user's settings


def set_enforced(repeat: Any = None, consecutive: Any = None) -> None:
    """The instance's material_repeat / repeat_consecutive (the worker sets them from the scope): -1 or None the
    model decides; 0..1 enforced on every role, over the recipe's "sources" and the panel's dials."""
    for key, v in (("repeat", repeat), ("consecutive", consecutive)):
        try:
            v = None if v is None else float(v)
        except (TypeError, ValueError):
            v = None
        _enforced[key] = v if v is not None and 0.0 <= v <= 1.0 else None


def enforced() -> bool:
    """Whether the user's settings hold every role (material_repeat or repeat_consecutive set)."""
    return any(v is not None for v in _enforced.values())


def set_dials(repetition: Any = None, consecutivity: Any = None) -> None:
    """The panel's dials for this render (the worker sets them from p; None: 0.5, the recipe as written)."""
    for name, v in (("repetition", repetition), ("consecutivity", consecutivity)):
        try:
            _dials[name] = min(1.0, max(0.0, float(v))) if v is not None else 0.5
        except (TypeError, ValueError):
            _dials[name] = 0.5


def dials() -> Dict[str, float]:
    return dict(_dials)


def _moved(v: float, dial: float) -> float:
    """v moved by a dial: 0.5 leaves it, 0 brings it to 0, 1 to 1 (the roles keep their order)."""
    return v * 2.0 * dial if dial < 0.5 else v + (1.0 - v) * (2.0 * dial - 1.0)


def dial_params() -> Dict[str, Dict[str, Any]]:
    """The two dials as the panel declares them (every recipe with material gets them at its send)."""
    return {"repetition": {"type": "slider", "range": [0, 1], "value": 0.5, "step": 0.01,
                           "description": "how much the sounds come back: 0 always new, 1 as few as fit; "
                                          "0.5 as the recipe says"},
            "consecutivity": {"type": "slider", "range": [0, 1], "value": 0.5, "step": 0.01,
                              "description": "how often the same sound plays twice in a row: 0 never, 1 loops "
                                             "and stutters; 0.5 as the recipe says"}}


def _whole(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def check(spec: Any) -> Optional[str]:
    """What is wrong with a role's "sources", None when nothing is."""
    if not isinstance(spec, dict) or not spec:
        return ('"sources" is {"repeat": 0..1, "consecutive": 0..1, "count": <n> or [<at least>, <at most>], '
                '"wider": [<other words>]}')
    if "distinct" in spec:
        return '"sources": no "distinct": different sounds are always different files'
    unknown = [k for k in spec if k not in KEYS]
    if unknown:
        return f'"sources": no key {", ".join(unknown)} ({" ".join(KEYS)})'
    count = spec.get("count")
    if count is not None:
        if _whole(count):
            if count < 1:
                return '"sources" count: 1 or more'
        elif isinstance(count, (list, tuple)) and len(count) == 2 and all(c is None or _whole(c) for c in count):
            lo, hi = count
            if lo is None and hi is None:
                return '"sources" count: [<at least>, <at most>], at least one of them a number'
            if (lo is not None and lo < 0) or (hi is not None and hi < 1) or (lo is not None and hi is not None and lo > hi):
                return f'"sources" count {list(count)}: at least <= at most, at most 1 or more'
        else:
            return '"sources" count: a whole number (exactly so many) or [<at least>, <at most>] (null: no bound)'
    for key, said_ in (("repeat", "0 every event a sound not heard before, 1 as few sounds as fit"),
                       ("consecutive", "0 never the same sound twice in a row, 1 each sound loops for its share")):
        v = spec.get(key)
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= float(v) <= 1):
            return f'"sources" {key}: a number 0..1 ({said_})'
    wider = spec.get("wider")
    if wider is not None and (not isinstance(wider, list) or not all(isinstance(w, str) and w.strip() for w in wider)):
        return '"sources" wider: a list of other words to search by, ["...", "..."]'
    return None


def contract(role: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The role's "sources" made plain: {"min", "max", "repeat", "consecutive", "wider"} (None
    where not said), repeat and consecutive moved by the panel's dials; None when the role has none (or a wrong
    one: the send's check says so) and the dials are at 0.5. A role with none under a moved dial: repeat 0.5
    and consecutive 0 (never twice in a row, as a voice plays) moved by it."""
    spec = (role or {}).get("sources")
    if spec and check(spec):
        spec = {}   # a wrong one (the send's check says so): as if none
    if not spec:
        if _dials["repetition"] == 0.5 and _dials["consecutivity"] == 0.5 and not enforced():
            return None
        spec = {}
    count = spec.get("count")
    lo = hi = None
    if _whole(count):
        lo = hi = int(count)
    elif isinstance(count, (list, tuple)):
        lo, hi = count
    repeat, consecutive = spec.get("repeat"), spec.get("consecutive")
    if _dials["repetition"] != 0.5:
        repeat = _moved(0.5 if repeat is None else float(repeat), _dials["repetition"])
    if _dials["consecutivity"] != 0.5:
        consecutive = _moved(0.0 if consecutive is None else float(consecutive), _dials["consecutivity"])
    if _enforced["repeat"] is not None:   # the user's setting: over the recipe and the dials
        repeat = _enforced["repeat"]
    if _enforced["consecutive"] is not None:
        consecutive = _enforced["consecutive"]
    return {"min": None if lo is None else int(lo), "max": None if hi is None else int(hi),
            "repeat": None if repeat is None else float(repeat),
            "consecutive": None if consecutive is None else float(consecutive),
            "wider": [w.strip() for w in spec.get("wider") or []]}


def need(c: Optional[Dict[str, Any]], events: int) -> int:
    """How many different sounds a role's events use by its contract: events^(1 - repeat) (repeat 0: one each,
    1: one, or two when consecutive is under 1: they alternate), at least its count's first and at most its
    second (0: nothing asked)."""
    if not c:
        return 0
    events = max(0, int(events))
    n = 0
    if c.get("repeat") is not None and events:
        n = int(round(events ** (1.0 - float(c["repeat"]))))
        n = max(n, 1 if (c.get("consecutive") or 0.0) >= 0.999 else min(2, events))
    if c.get("min") is not None:
        n = max(n, int(c["min"]))
    if c.get("max") is not None:
        n = min(n, int(c["max"]))
    return n


def said(c: Dict[str, Any]) -> str:
    """The contract in words: "at least 50 different files, each event new"."""
    what = "files"
    lo, hi = c.get("min"), c.get("max")
    if lo is not None and hi is not None:
        count = f"{lo} different {what}" if lo == hi else f"{lo} to {hi} different {what}"
    elif lo is not None:
        count = f"at least {lo} different {what}"
    elif hi is not None:
        count = f"at most {hi} different {what}"
    else:
        count = ""
    parts = [count]
    r, k = c.get("repeat"), c.get("consecutive")
    if r is not None:
        parts.append("always new" if r <= 0.001 else "as few as fit" if r >= 0.999 else f"repeat {r:.2f}")
    if k is not None:
        parts.append("never twice in a row" if k <= 0.001 else "each looping its share" if k >= 0.999
                     else f"consecutive {k:.2f}")
    return ", ".join(p for p in parts if p)


# ── What a prompt says of it ── #
_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
          "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40,
          "fifty": 50, "hundred": 100, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5,
          "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "doce": 12, "quince": 15, "veinte": 20,
          "treinta": 30, "cuarenta": 40, "cincuenta": 50, "cien": 100}
_NUM = r"(\d[\d,.]*|" + "|".join(sorted(_WORDS, key=len, reverse=True)) + r")"
_NOUNS = {"file": "file", "files": "file", "archivo": "file", "archivos": "file", "recording": "file",
          "recordings": "file", "grabación": "file", "grabacion": "file", "grabaciones": "file",
          "sample": "sample", "samples": "sample", "muestra": "sample", "muestras": "sample", "sound": "sample",
          "sounds": "sample", "sonido": "sample", "sonidos": "sample", "source": "sample", "sources": "sample",
          "fuente": "sample", "fuentes": "sample", "clip": "sample", "clips": "sample"}
_NOUN = r"(" + "|".join(sorted(_NOUNS, key=len, reverse=True)) + r")\b"
_ADJ = (r"((?:different|distinct|unique|diff|separate|individual|other|diferentes|distintos|distintas|distinto|"
        r"distinta|diferente|únicos|unicos|únicas|unicas)\s+){0,2}")
_DIFFERENT = re.compile(r"different|distinct|unique|diff|separate|diferent|distint|únic|unic")
_AT_LEAST = (r"(at least|a minimum of|minimum of|minimum|min\.?|more than|over|no fewer than|no less than|"
             r"al menos|por lo menos|como mínimo|como minimo|mínimo|minimo|más de|mas de)")
_EXACTLY = r"(only|just|exactly|solo|sólo|solamente|únicamente|unicamente|exactamente|apenas)"
_AT_MOST = (r"(at most|no more than|up to|a maximum of|maximum of|maximum|max\.?|como máximo|como maximo|"
            r"a lo sumo|no más de|no mas de|hasta|máximo|maximo)")
_ALWAYS = re.compile(r"always (?:new|different|fresh)|never repeat|(?:don'?t|do not|no|not|without|avoid) repeat|"
                     r"no repetition|without repetition|nothing repeat|non[- ]repeating|"
                     r"(?:every|each) (?:sound|event|hit|note|grain|sample) (?:is |a |an )*(?:new|different)|"
                     r"siempre (?:nuev|distint|diferent)|sin repeti|nunca repet|no repet|que no se repita|"
                     r"(?:cada|todo) (?:sonido|evento|golpe|nota|muestra) (?:es |sea )?(?:nuev|distint|diferent)")
_REPEAT = re.compile(r"repeat(?:ing|ed|s)? (?:the |these |those |a few |few )?(?:same |few )?"
                     r"(?:samples?|sounds?|materials?|files?|sources?)|"
                     r"(?:same|few) (?:few )?(?:samples?|sounds?|files?)(?: over and over| again)|over and over|"
                     r"loop(?:ing|ed|s)? (?:the |these )?(?:same )?(?:samples?|sounds?|materials?)|reuse|re-use|"
                     r"repet(?:ir|imos|ición de|icion de) (?:los |las |el |la )?(?:mism|sampl|muestr|sonid|material|archiv)|"
                     r"(?:los|las) mism[oa]s (?:sonidos|samples|muestras|archivos|materiales)|una y otra vez")


def _number(word: str) -> Optional[int]:
    w = word.lower().replace(",", "").rstrip(".")
    if w in _WORDS:
        return _WORDS[w]
    try:
        return int(float(w))
    except ValueError:
        return None


def prompt_asks(text: str) -> Dict[str, Any]:
    """What the prompt says of repetition: {"min", "max", "noun" ("file"|"sample"), "new" ("always"|
    "repeat"), "words": [the phrases]}, only the keys it says. English and Spanish."""
    t = " " + re.sub(r"\s+", " ", str(text or "").lower()) + " "
    out: Dict[str, Any] = {}
    words: List[str] = []
    for pattern, kind in ((_AT_LEAST, "min"), (_EXACTLY, "exact"), (_AT_MOST, "max"), (None, "bare")):
        lead = (pattern + r"\s+") if pattern else r"(?<![\w.])"
        for m in re.finditer(lead + _NUM + r"\s+" + _ADJ + _NOUN, t):
            groups = m.groups()
            num = _number(groups[1] if pattern else groups[0])
            if num is None or num < 1:   # (no "one"/"un": "un sonido" is "a sound", not a count)
                continue
            noun = _NOUNS[groups[-1]]
            phrase = m.group(0).strip()
            if any(phrase in w for w in words):   # the same words, read before with their lead
                continue
            how = kind
            if kind == "min" and re.match(r"(more than|over|más de|mas de)", groups[0]):
                num += 1
            if kind == "bare":   # "50 different files": at least; "4 samples": so many
                how = "min" if _DIFFERENT.search(m.group(0)) else "exact"
            if how in ("min", "exact"):
                out["min"] = max(out.get("min") or 0, num)
            if how in ("max", "exact"):
                out["max"] = num if out.get("max") is None else min(out["max"], num)
            if out.get("noun") != "file":
                out["noun"] = noun
            words.append(phrase)
    if out.get("min") is not None and out.get("max") is not None and out["min"] > out["max"]:
        out["min"] = out["max"]
    m = _ALWAYS.search(t)
    if m:
        out["new"] = "always"
        words.append(m.group(0).strip())
    else:
        m = _REPEAT.search(t)
        if m:
            out["new"] = "repeat"
            words.append(m.group(0).strip())
    if words:
        out["words"] = words
    return out


def _asked(asks: Dict[str, Any]) -> str:
    return "; ".join(f'"{w}"' for w in asks.get("words") or [])


def prompt_row(prompt: str) -> Optional[str]:
    """What the model is told when its prompt speaks of repetition (settings' prompt block)."""
    asks = prompt_asks(prompt)
    if not asks:
        return None
    parts = []
    if asks.get("min") is not None or asks.get("max") is not None:
        lo, hi = asks.get("min"), asks.get("max")
        what = "files" if asks.get("noun") == "file" else "sounds"
        parts.append((f"{lo} different {what}" if lo == hi else
                      f"at least {lo} different {what}" if hi is None else
                      f"at most {hi} different {what}" if lo is None else f"{lo} to {hi} different {what}"))
    if asks.get("new") == "always":
        parts.append("every event a new sound (repeat 0)")
    elif asks.get("new") == "repeat":
        parts.append("the same sounds coming back (repeat high; consecutive high if they loop)")
    return ("Words of the prompt that may be about repetition (" + _asked(asks) + "; read by words alone, so "
            "they may mean something else): " + ", ".join(parts) + ". Decide what the request asks of each role's "
            'material and write it in its "sources" (the skill\'s Repetition); the code holds what you write.')
