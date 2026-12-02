"""
settings.py
-----------
The settings of a buffer instance, set from Max one at a time:

    <name> buffer_settings soundfile_sources database freesound <path> ...
    <name> buffer_settings soundfile_sources_exclude none | <source> ...
    <name> buffer_settings fx all | <audio_treat function> ...
    <name> buffer_settings fx_exclude none | <audio_treat function> ...
    <name> buffer_settings variations <int>
    <name> buffer_settings variety <0..1>
    <name> buffer_settings freesound_candidates <int>
    <name> buffer_settings material_use none | [add | remove] <unit or path> ...
    <name> buffer_settings material_exclude none | [add | remove] <unit or path> ...
    <name> buffer_settings negative_prompt none | <words, words ...>
    <name> buffer_settings style_reference none | [add | remove] <unit, path or name> ...
    <name> buffer_settings become_mode 1 | 0

soundfile_sources   where the sound may come from, any of them together:
                      database               the database of bachmcp.toml (audio_corpus.corpus())
                      mine.db                a database by name, in <playground>/databases/
                      /path/to/mine.db       a database by its full path (absolute or ~/...)
                      <database>/<folder>    only the sounds of that database under that folder
                                             (database/drums, mine.db/perc/metal)
                      freesound              what was found on Freesound (<playground>/databases/
                                             freesound.db, audio_corpus.freesound()) and the freesound tool
                      any other path         sound files, or folders of them
                    Default: database freesound. none: only x.
soundfile_sources_exclude  taken out of the sources, the same words: a whole database, a folder
                    of one (mine.db/takes/bad), freesound, a path. Default: none.
fx                  the audio_treat functions the code may call. Default: all.
fx_exclude          the ones it may not, taken out of fx. Default: none.
variations          how many options each run makes (6 by default): the same code with
                    p["variation"] = v .. v+N-1 (v: the panel's variation, else 1), each into a
                    member of the bachmcp.pshmbuffer~ named as the target, the first one first.
variety             how different the options are (0..1, 1 by default): audio_compose.material
                    gives each option other units of the recipe's material roles, as far apart
                    as can be found (their CLAP embeddings) among the role's best matches; the
                    higher, the further down its matches it goes (0.5: the role's own limit,
                    1: four times as many). 0: every option takes the first one's units, only
                    the code's own chances differ. Units chosen in the space view stay in all.

freesound_candidates  how many sounds one Freesound search brings (15 by default, 1 to 150):
                    the freesound tool's search and similar give that many candidates.

material_use        the sounds the material roles may draw from, whatever database they are in:
                    units by their key (12 in the instance's own database, freesound:12 in
                    another, as the space view names them; a file-level unit is its whole file),
                    files and folders by path. Default: none, every sound of the sources.
material_exclude    the sounds they never draw, the same words. Default: none.
                    A list replaces the one before; add and remove change it; none empties it.
                    Units chosen in the space view (pins) are taken whatever the lists say.
                    Both are saved with the recipe (recipes/<name>.json, "material_lists") and
                    come back when it loads (runner.py).

negative_prompt     what the user does not want, terms separated by commas ("delay, music,
                    a dog barking"). Material searches by words rank sounds away from each term
                    (audio_corpus: the files' match to the term taken off their score); Freesound
                    searches leave out sounds tagged or named with its words; the model is told
                    not to make it in the processing, and the listen test measures whether the
                    result moved toward it. Saved with the recipe ("negative_prompt"). Default: none.

style_reference     the sounds whose style the results should have (audio_style): units by key,
                    files and folders by path, or a name the paths of the database's files have
                    (a pack: "Otherworld"), or any sound file. Several sounds make a much better
                    reference than one (measured: 92% of pairs ordered right with 20 sounds of a
                    pack, 73% with one). The listen test says how close the result is to it, by
                    part (kind of sound, spectrum and envelope, processing); a material role with
                    "style": true draws the units closest to it. The same words as material_use
                    (add, remove, none). Saved with the recipe ("style_reference"). Default: none.

become_mode         1 (the default): a material role that says what its sound becomes (its
                    "becomes", the layer it feeds, material(..., becomes=...)) has its best
                    candidates tried through that treatment and is chosen by the result
                    (audio_compose: a few seconds per role the first time). 0: chosen as
                    found, nothing tried: faster, but not for what the sound can become.
                    unit.become(sr) still treats it. Saved with the instance's settings.

They shape what the model is told (prompt_block), what send_buffer_process's check refuses
(buffer_process_tools.static_check), what the freesound tool refuses, and how the runner runs.
No numpy here: the hub reads it.

One runner holds them: Max's own (max_runner.py), the only one that renders. It writes them,
whole, to <playground>/recipes/.settings/<name>.json whenever they change (write_settings);
the hub and the tools read that file (read_settings), so the model is told what the sound is
made with, and nothing keeps a second copy.
"""

from __future__ import annotations

import ast
import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet, List, Optional, Tuple

KEYS = ("soundfile_sources", "soundfile_sources_exclude", "fx", "fx_exclude", "variations", "variety",
        "freesound_candidates", "material_use", "material_exclude", "negative_prompt", "style_reference",
        "become_mode")
DEFAULT_DB = ""  # the database of bachmcp.toml, found by the worker (audio_corpus.database_path)
MAX_VARIATIONS = 64
FREESOUND_CANDIDATES = 15   # sounds per Freesound search, by default
MAX_FREESOUND_CANDIDATES = 150   # Freesound's largest page
VARIATIONS = 6       # a run's options, by default
_TREAT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library", "audio_treat.py")


def treatments() -> Tuple[str, ...]:
    """audio_treat's functions (its __all__), read without importing it."""
    with open(_TREAT, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            return tuple(ast.literal_eval(node.value))
    return ()


_MAX_VOLUME = re.compile(r"^[^/:]+:(/.*)$")  # "Macintosh HD:/Users/...", as Max writes a path


def local_path(word: str) -> str:
    """A path as Max or a person writes it, as this machine reads it: without a Max volume, ~
    expanded (not made absolute: a relative path stays relative). As tools/playground.local_path."""
    m = _MAX_VOLUME.match(word.strip())
    return os.path.expanduser(m.group(1) if m else word.strip())


Source = Tuple[str, str, str]  # ("freesound", "", "") | ("db", <path or DEFAULT_DB>, <folder or "">) | ("path", <path>, "")


def parse_source(word: str, playground: str = "") -> Source:
    """One word of soundfile_sources(_exclude). Raises ValueError when it names nothing there."""
    word = local_path(word) if _MAX_VOLUME.match(word.strip()) else word
    low = word.lower()
    if low == "freesound":
        return ("freesound", "", "")
    if low == "database" or low.startswith("database/"):
        return ("db", DEFAULT_DB, word[len("database/"):].strip("/") if "/" in word else "")
    at = low.find(".db")
    if at >= 0 and (at + 3 == len(low) or low[at + 3] == "/"):
        db, folder = word[:at + 3], word[at + 4:].strip("/")
        full = os.path.expanduser(db)
        if os.path.isabs(full):          # a full path: that file
            place = full
        elif playground:                 # a name: always in the playground
            place = os.path.join(playground, "databases", db)
        else:
            raise ValueError(f"no database {db}: no playground yet, or give a full path")
        if not os.path.isfile(place):
            raise ValueError(f"no database {db} ({os.path.abspath(place)})")
        return ("db", os.path.abspath(place), folder)
    path = os.path.abspath(os.path.expanduser(word))
    if not os.path.exists(path):
        raise ValueError(f"no such file or folder: {word}")
    return ("path", path, "")


def negative_terms(text: str) -> List[str]:
    """A negative prompt's terms: "delay, music; a dog barking" -> ["delay", "music", "a dog barking"]."""
    return [t.strip() for t in re.split(r"[,;\n]", text or "") if t.strip()]


RELATED = {"delay": {"echo", "stutter"}, "echo": {"delay", "stutter"}, "echoes": {"delay", "stutter"},
           "reverb": {"convolve", "room", "distance"}, "room": {"reverb", "convolve", "distance"},
           "reverberation": {"reverb", "convolve", "room", "distance"}, "distortion": {"distort", "crush"},
           "distorted": {"distort", "crush"}, "tremolo": {"tremolo"}, "modulation": {"tremolo", "ring"},
           "ducking": {"duck"}, "sidechain": {"duck"}, "pumping": {"duck"}, "resonance": {"resonate"},
           "flanger": {"delay"}, "flanging": {"delay"},
           "granular": {"granulate"}, "grains": {"granulate"}, "chorus": {"chorus"}, "compression": {"compress"},
           "loops": {"loop"}, "looping": {"loop"}, "stretched": {"stretch", "fit", "varispeed"},
           "frozen": {"freeze"}, "pitched": {"pitch", "tune", "glide", "varispeed"}, "filtered": {"band", "filter"},
           "filter": {"band"},
           "pitch": {"tune", "glide", "varispeed", "pitchshift"}, "transposed": {"pitch", "tune", "varispeed", "pitchshift"},
           "stretch": {"fit", "varispeed"}, "slowed": {"stretch", "fit", "varispeed"}, "backwards": {"reverse"},
           "reversed": {"reverse"}, "lowpass": {"band", "lowpassfilter", "filter"}, "highpass": {"band", "highpassfilter", "filter"},
           "muffled": {"band", "lowpassfilter", "filter"}, "convolution": {"convolve", "imprint"},
           "convolved": {"convolve", "imprint"}, "cross-synthesis": {"cross"}, "crossed": {"cross"},
           "formants": {"formant"}, "formant": {"formant"}, "eq": {"filter", "band"}, "equalized": {"filter", "band"}}


def negative_calls(terms: List[str]) -> FrozenSet[str]:
    """The calls (lowercased) that make what the negative terms name: the words themselves (an audio_treat
    function, a pedalboard plugin: delay -> Delay(...)), singular, and the treatments RELATED to them."""
    words = {w for t in terms for w in re.findall(r"[a-z]+", t.lower())}
    words |= {w[:-1] for w in words if w.endswith("s")}
    for w in list(words):
        words |= RELATED.get(w, set())
    return frozenset(words)


_UNIT_KEY = re.compile(r"^(?:\d+|[^/:]+:\d+)$")   # 12, freesound:12


def parse_entry(word: str) -> Any:
    """One word of material_use / material_exclude: a unit key (12 -> 12, freesound:12) or a path
    (absolute, as Max or a person writes it). Raises ValueError when a path names nothing."""
    text = str(word).strip()
    if _UNIT_KEY.match(text):
        return int(text) if text.isdigit() else text
    if re.match(r"^\d+\.0+$", text):   # Max's floats
        return int(float(text))
    path = os.path.abspath(local_path(text))
    if not os.path.exists(path):
        raise ValueError(f"no unit or file {text} (a unit: 12 or freesound:12; else a file or folder)")
    return path


def parse_reference(word: str) -> Any:
    """One word of style_reference: a unit key or a path as parse_entry, else a name (kept as written:
    the worker finds the database's files whose path has it, and says so when none has)."""
    try:
        return parse_entry(word)
    except ValueError:
        return str(word).strip()


def _db_name(path: str) -> str:
    return "the database of bachmcp.toml" if path == DEFAULT_DB else os.path.basename(path)


@dataclass
class BufferSettings:
    sources: List[Source] = field(default_factory=lambda: [("db", DEFAULT_DB, ""), ("freesound", "", "")])
    exclude: List[Source] = field(default_factory=list)
    fx: Optional[FrozenSet[str]] = None          # None: all
    fx_exclude: FrozenSet[str] = frozenset()
    variations: int = VARIATIONS
    variety: float = 1.0
    freesound_candidates: int = FREESOUND_CANDIDATES
    use: List[Any] = field(default_factory=list)       # material_use: unit keys and paths
    avoid: List[Any] = field(default_factory=list)     # material_exclude
    negative: str = ""                                  # negative_prompt
    reference: List[Any] = field(default_factory=list)  # style_reference: unit keys, paths, names
    become: bool = True                                 # become_mode

    # ── What the sources come to ── #

    @property
    def freesound(self) -> bool:
        return ("freesound", "", "") in self.sources and ("freesound", "", "") not in self.exclude

    def databases(self) -> Dict[str, Dict[str, List[str]]]:
        """{database path (DEFAULT_DB: bachmcp.toml's): {"in": folders (none: all of it), "out": folders}}."""
        out: Dict[str, Dict[str, List[str]]] = {}
        whole_out = {p for k, p, f in self.exclude if k == "db" and not f}
        for kind, path, folder in self.sources:
            if kind != "db" or path in whole_out:
                continue
            rules = out.setdefault(path, {"in": [], "out": [], "all": False})
            if folder:
                rules["in"].append(folder)
            else:
                rules["all"] = True
        for rules in out.values():
            if rules.pop("all"):
                rules["in"] = []
        for kind, path, folder in self.exclude:
            if kind == "db" and folder and path in out:
                out[path]["out"].append(folder)
        return out

    @property
    def database(self) -> bool:
        return bool(self.databases())

    def paths(self) -> List[str]:
        gone = [p for k, p, _ in self.exclude if k == "path"]
        return [p for k, p, _ in self.sources if k == "path" and p not in gone]

    def excluded_paths(self) -> List[str]:
        return [p for k, p, _ in self.exclude if k == "path"]

    def scope(self) -> Dict[str, Any]:
        """What the worker gives audio_corpus.set_scope."""
        return {"databases": self.databases(), "freesound": self.freesound, "use": list(self.use),
                "exclude": list(self.avoid), "negative": self.negative,
                "reference": list(self.reference), "become": self.become}

    def negative_terms(self) -> List[str]:
        return negative_terms(self.negative)

    # ── Setting ── #

    def set(self, key: str, words: List[str], playground: str = "") -> Optional[str]:
        """Apply one setting. None when done, else why not (nothing changed). playground: where
        a database named without a full path is looked for (<playground>/databases/)."""
        words = [w for w in words if w != ""]
        low = [w.lower() for w in words]
        if key in ("soundfile_sources", "soundfile_sources_exclude"):
            if not words and key == "soundfile_sources":
                return "soundfile_sources needs database, a .db, freesound, paths or none"
            if not words or low == ["none"]:
                if key == "soundfile_sources":
                    self.sources = []
                else:
                    self.exclude = []
                return None
            try:
                parsed = [parse_source(w, playground) for w in words]
            except ValueError as exc:
                return f"{key}: {exc}"
            if key == "soundfile_sources":
                self.sources = parsed
            else:
                self.exclude = parsed
            return None
        if key in ("fx", "fx_exclude"):
            known = treatments()
            if key == "fx" and (not words or low == ["all"]):
                self.fx = None
                return None
            if key == "fx_exclude" and (not words or low == ["none"]):
                self.fx_exclude = frozenset()
                return None
            unknown = [w for w in words if w not in known]
            if unknown:
                return f"{key}: {', '.join(unknown)} not in audio_treat (one of {', '.join(known)})"
            if key == "fx":
                self.fx = frozenset(words)
            else:
                self.fx_exclude = frozenset(words)
            return None
        if key == "variations":
            try:
                n = int(float(words[0]))
            except (IndexError, ValueError):
                return "variations needs a number"
            if not 1 <= n <= MAX_VARIATIONS:
                return f"variations is 1 to {MAX_VARIATIONS}"
            self.variations = n
            return None
        if key == "variety":
            try:
                v = float(words[0])
            except (IndexError, ValueError):
                return "variety needs a number, 0 to 1"
            if not 0.0 <= v <= 1.0:
                return "variety is 0 to 1"
            self.variety = v
            return None
        if key == "freesound_candidates":
            try:
                n = int(float(words[0]))
            except (IndexError, ValueError):
                return "freesound_candidates needs a number"
            if not 1 <= n <= MAX_FREESOUND_CANDIDATES:
                return f"freesound_candidates is 1 to {MAX_FREESOUND_CANDIDATES}"
            self.freesound_candidates = n
            return None
        if key == "become_mode":
            if len(low) != 1 or low[0] not in ("1", "0", "1.", "0.", "on", "off"):
                return "become_mode is 1 or 0"
            self.become = low[0] in ("1", "1.", "on")
            return None
        if key == "negative_prompt":
            text = " ".join(words).strip()
            self.negative = "" if text.lower() in ("", "none") else ", ".join(negative_terms(text))
            return None
        if key in ("material_use", "material_exclude", "style_reference"):
            now = {"material_use": self.use, "material_exclude": self.avoid, "style_reference": self.reference}[key]
            parse = parse_reference if key == "style_reference" else parse_entry
            if not words or low == ["none"]:
                now[:] = []
                return None
            how = low[0] if low[0] in ("add", "remove") else "set"
            try:
                given = [parse(w) for w in (words[1:] if how != "set" else words)]
            except ValueError as exc:
                return f"{key}: {exc}"
            if how != "remove" and not given:
                return f"{key} {how}: which units or paths"
            if how == "set":
                now[:] = list(dict.fromkeys(given))
            elif how == "add":
                now[:] = list(dict.fromkeys(now + given))
            else:
                gone = set(given)
                now[:] = [e for e in now if e not in gone]
            return None
        return f"unknown buffer setting {key} (one of {', '.join(KEYS)})"

    def refused_fx(self) -> FrozenSet[str]:
        """The audio_treat functions the code may not call."""
        everything = frozenset(treatments())
        allowed = everything if self.fx is None else self.fx
        return (everything - allowed) | self.fx_exclude

    def is_default(self) -> bool:
        return self == BufferSettings()

    # ── As a file (one runner writes them, the hub reads them) ── #

    def as_dict(self) -> Dict[str, Any]:
        """The settings by their names (KEYS), as JSON keeps them."""
        return {"soundfile_sources": [list(s) for s in self.sources],
                "soundfile_sources_exclude": [list(s) for s in self.exclude],
                "fx": None if self.fx is None else sorted(self.fx), "fx_exclude": sorted(self.fx_exclude),
                "variations": self.variations, "variety": self.variety,
                "freesound_candidates": self.freesound_candidates,
                "material_use": list(self.use), "material_exclude": list(self.avoid),
                "negative_prompt": self.negative, "style_reference": list(self.reference),
                "become_mode": int(self.become)}

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "BufferSettings":
        """as_dict's settings back; what is missing or not understood stays at its default."""
        out = cls()
        if not isinstance(d, dict):
            return out

        def sources(value) -> Optional[List[Source]]:
            if not isinstance(value, list):
                return None
            got = [tuple(str(w) for w in s) for s in value if isinstance(s, (list, tuple)) and len(s) == 3]
            return got if len(got) == len(value) else None

        for key, attr in (("soundfile_sources", "sources"), ("soundfile_sources_exclude", "exclude")):
            got = sources(d.get(key))
            if got is not None:
                setattr(out, attr, got)
        if "fx" in d:
            out.fx = None if d["fx"] is None else frozenset(str(w) for w in d["fx"] or [])
        if isinstance(d.get("fx_exclude"), list):
            out.fx_exclude = frozenset(str(w) for w in d["fx_exclude"])
        for key, kind in (("variations", int), ("variety", float), ("freesound_candidates", int)):
            try:
                if key in d:
                    setattr(out, key, kind(d[key]))
            except (TypeError, ValueError):
                pass
        for key, attr in (("material_use", "use"), ("material_exclude", "avoid"), ("style_reference", "reference")):
            if isinstance(d.get(key), list):
                setattr(out, attr, list(d[key]))
        if isinstance(d.get("negative_prompt"), str):
            out.negative = d["negative_prompt"]
        if d.get("become_mode") in (0, 1, True, False):
            out.become = bool(d["become_mode"])
        return out

    def prompt_block(self) -> str:
        """What the model is told of them, with each prompt ("" when all are at their defaults)."""
        if self.is_default():
            return ""
        rows = []
        sources = []
        for path, rules in self.databases().items():
            how = "audio_corpus.corpus()" if path == DEFAULT_DB else f"audio_corpus.corpus({path!r})"
            text = f"{_db_name(path)}, {how}"
            if rules["in"]:
                text += ", only the sounds under " + ", ".join(rules["in"])
            if rules["out"]:
                text += ", not those under " + ", ".join(rules["out"])
            sources.append(text)
        if self.freesound:
            sources.append("Freesound: the sounds already found there (material roles search them with the databases, "
                           "ranked together; audio_corpus.freesound() alone; audio_corpus.freesound_info(unit) gives "
                           "author and license), and the freesound tool for more")
        if self.paths():
            text = "these files and folders, read with soundfile or librosa: " + ", ".join(self.paths())
            if self.excluded_paths():
                text += " (but not " + ", ".join(self.excluded_paths()) + ")"
            sources.append(text)
        rows.append("Sound you may use besides x: " + ("; ".join(sources) if sources else "none, only x")
                    + ". Do not use any other.")
        if self.use:
            rows.append("Material roles draw only from these (the user chose them): " + ", ".join(map(str, self.use))
                        + ". audio_compose.material and candidates already keep to them.")
        if self.avoid:
            rows.append("Material roles never draw these (the user excluded them): " + ", ".join(map(str, self.avoid))
                        + ". audio_compose.material and candidates already leave them out; do not take them otherwise.")
        if self.negative:
            terms = self.negative_terms()
            named = sorted(set(treatments()) & negative_calls(terms))
            rows.append("The user does NOT want: " + "; ".join(terms) + ". Not in the material (material searches "
                        "already rank away from it, and Freesound searches leave it out) and not in the processing: "
                        "do not make it with treatments either"
                        + (f" (audio_treat.{', audio_treat.'.join(named)} would)" if named else "")
                        + ". Never write \"no ...\" in a role's text or a search: CLAP reads \"no music\" as music; "
                        "the negative is applied for you. The listen test says whether the result moved toward it.")
        if self.reference:
            rows.append("Style reference (the user's): " + ", ".join(map(str, self.reference)) + ". The results should "
                        "have its style. The listen test measures it (Style: how much of the database is farther from "
                        "the reference than the result, by part: kind of sound, spectrum and envelope, processing): "
                        "raise the part that is low, by the material (a role with \"style\": true draws the units closest "
                        "to the reference) or by the processing (spectrum, envelope, effects).")
        if not self.become:
            rows.append("become_mode is 0: material roles are chosen as found, nothing is tried through what they "
                        "become (faster). Still write \"becomes\" where a sound is transformed: it is used when the "
                        "user turns become_mode on, and unit.become(sr) treats it either way.")
        refused = sorted(self.refused_fx())
        if refused:
            rows.append("audio_treat functions you may NOT call: " + ", ".join(refused) + ".")
        if self.variations > 1:
            rows.append(f"Each run makes {self.variations} options: the same code with p['variation'] one higher for "
                        "each (audio_compose.rng(p) follows it), into members of the target. audio_compose.material "
                        "already gives each option other units of its role"
                        + (" (variety 0: the same units, only the chances differ)" if self.variety <= 0 else
                           f" (variety {self.variety:g} of 1)") + ": take the other chances from rng(p).")
        else:
            rows.append("Each run makes one sound, no options.")
        return "[The settings of this buffer instance, set by the user in Max]\n" + "\n".join(rows)


def settings_path(playground: str, name: str) -> str:
    """<playground>/recipes/.settings/<name>.json: the instance's settings as its runner holds them."""
    return os.path.join(playground, "recipes", ".settings", f"{name}.json")


def write_settings(playground: str, name: str, settings: BufferSettings,
                   memories: Optional[Dict[str, str]] = None) -> None:
    """The settings into their file (written whole, then moved into place), with the memories the
    runner reads and writes ({"source": <shmbuffer>, "target": <pshmbuffer>}: the hub describes
    them). Nothing without a playground."""
    if not playground or not name:
        return
    import json
    path = settings_path(playground, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump({**settings.as_dict(), **({"memories": dict(memories)} if memories else {})}, f, indent=1)
    os.replace(path + ".tmp", path)


def read_memories(playground: str, name: str) -> Dict[str, str]:
    """{"source", "target"}: the memories the instance's runner reads and writes, as it last wrote them
    ({} when there is no file yet)."""
    if not playground or not name:
        return {}
    import json
    try:
        with open(settings_path(playground, name), encoding="utf-8") as f:
            found = json.load(f).get("memories") or {}
        return {k: str(v) for k, v in found.items() if k in ("source", "target") and v}
    except (OSError, ValueError, AttributeError):
        return {}


def read_settings(playground: str, name: str) -> BufferSettings:
    """The instance's settings as its runner last wrote them; the defaults when there is no file yet."""
    if not playground or not name:
        return BufferSettings()
    import json
    try:
        with open(settings_path(playground, name), encoding="utf-8") as f:
            return BufferSettings.from_dict(json.load(f))
    except (OSError, ValueError):
        return BufferSettings()


__all__ = ["BufferSettings", "parse_source", "local_path", "DEFAULT_DB", "KEYS", "MAX_VARIATIONS", "VARIATIONS",
           "settings_path", "write_settings", "read_settings", "read_memories",
           "FREESOUND_CANDIDATES", "MAX_FREESOUND_CANDIDATES", "treatments", "parse_entry", "parse_reference", "negative_terms", "negative_calls", "RELATED"]
