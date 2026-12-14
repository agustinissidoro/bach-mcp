"""
settings.py
-----------
The settings of a buffer instance, set from Max one at a time:

    <name> buffer_settings soundfile_sources database freesound <path> ...
    <name> buffer_settings soundfile_sources_exclude none | <source> ...
    <name> buffer_settings fx all | <audio_treat function> ...
    <name> buffer_settings fx_exclude none | <audio_treat function> ...
    <name> buffer_settings variations <int>
    <name> buffer_settings plans <int>
    <name> buffer_settings variety <0..1>
    <name> buffer_settings explore <int>
    <name> buffer_settings channels <int>
    <name> buffer_settings freesound 1 | 0
    <name> buffer_settings freesound_candidates <int>
    <name> buffer_settings material_exclude none | [add | remove] <unit or path> ...
    <name> buffer_settings negative_prompt none | <words, words ...>
    <name> buffer_settings style_reference none | [add | remove] <unit, path or name> ...
    <name> buffer_settings become_mode 1 | 0
    <name> buffer_settings allow_vst 1 | 0
    <name> buffer_settings listen 1 | 0
    <name> buffer_settings sanity_check 1 | 0
    <name> buffer_settings freesound_write_with_preview 1 | 0
    <name> buffer_settings rubber_band_model r2 | r3
    <name> buffer_settings placed_time_limit <seconds>
    <name> buffer_settings length_ms <ms>
    <name> buffer_settings material_repeat -1 | <0..1>
    <name> buffer_settings repeat_consecutive -1 | <0..1>
    <name> buffer_settings extensions 1 | 0
    <name> buffer_settings extension_use none | <job> core | <job> <extension> ...
    <name> buffer_settings use_only none | [add | remove] <unit, file or folder> ...
    <name> buffer_settings use none | [add | remove] <unit, file or folder> ...
    <name> buffer_settings database_mix none | <share> <share> ...
    <name> buffer_settings use_only layer <layer> <file> ... | layer <layer> none | layer none
    <name> buffer_settings use_only_recursive 1 | 0
    <name> buffer_settings database_level all | <level> ...
    <name> buffer_settings database <database> ...   (max_runner: the same as call database)
    <name> buffer_settings target [<name>]            (max_runner: the same as call buffer_process_target:
                                                       a bachmcp.pshmbuffer~, or a bachmcp.shmbuffer~ that
                                                       holds one sound, so each run makes one option;
                                                       no name or none: the instance's name, the default)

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
plans               how many plans a prompt pre-composes (1 by default, 1 to 12): 1, no plans, one
                    process(x, sr, p) whose options differ by the material each one takes (variety)
                    and by spread; 2 or more (at most variations), options 1 .. plans are that many
                    compositions written apart (plan_<name> functions), the others those plans
                    again at other quality points.
explore             how many versions a run renders per option kept (1 by default: every version is an option, all rendered at once): the
                    run renders explore x variations versions (option 1 at the panel's values first,
                    the others in parallel worker processes), drops the silent ones and the ones
                    furthest from the words, and keeps the variations most different (CLAP and
                    descriptors of the results, as far apart as possible from option 1 and from
                    each other). Saved with the instance's settings.
channels            how many channels every result has (2 by default, 1 to 64): a Canvas is made with
                    that many (audio_compose.CHANNELS): on more than 2, speakers round the listener that
                    the recipe's space (audio_space) is heard through; whatever process returns is
                    made that many in the end (one
                    channel copied to all, fewer cycled, more dropped). 8: an 8-channel composition into
                    an 8-channel buffer. Saved with the instance's settings.
variety             how different the options are (0..1, 1 by default): audio_compose.material
                    gives each option other units of the recipe's material roles, as far apart
                    as can be found (their CLAP embeddings) among the role's best matches; the
                    higher, the further down its matches it goes (0.5: the role's own limit,
                    1: four times as many). 0: every option takes the first one's units, only
                    the code's own chances differ. Units chosen in the panel (pins) stay in all.

freesound           1: Freesound among the soundfile_sources (the same as naming freesound there, or
                    in @database); 0: taken out of them. The other sources stay as they are.
                    With it, before a recipe runs, each material role that may draw from Freesound
                    (no "from", or freesound in it) is looked for in freesound.db first (the sounds
                    found and previewed before): with enough close sounds there it is not searched.
                    The others are searched on Freesound with their text and bounds (once per search,
                    freesound.ensure_roles). Its sounds and the databases' are then ranked together,
                    the best first (database_mix sets shares instead). Each run says its API requests and the
                    day's (Freesound allows 2000 a day).

freesound_candidates  how many sounds a whole run may bring from the Freesound API (15 by default,
                    1 to 1000), shared by the roles it searches, the neediest first; sounds already
                    in freesound.db do not count. Over 150 a search is asked page by page (a request
                    each). A role searched before for fewer is searched again. The freesound tool's
                    own search and similar take it as their size, 150 at most.

material_exclude    the sounds the material roles never draw: units by their key (12 in the
                    instance's own database, freesound:12 in another, as the panel names them; a
                    file-level unit is its whole file), files and folders by path. Default: none.
                    A list replaces the one before; add and remove change it; none empties it.
                    Units chosen in the panel (pins) are taken whatever it says. Saved with the
                    recipe (recipes/<name>.json, "material_lists") and comes back when it loads.

use_only            only these: the material is drawn from nothing else. Files and folders (paths,
                    absolute as Max writes them) limit the databases, not Freesound (freesound.db
                    keeps all it found); units by their key (12, freesound:12) limit every database,
                    Freesound's too (what material_use did, his call 2026-12-06). Default: none, all
                    of each database. A list replaces the one before; add and remove change it; none
                    empties it. Saved with the instance's settings.
                    use_only layer <layer> <file> ...: the roles feeding that layer (a role that feeds
                    no layer: by its own name) take only these files, in every database, Freesound's
                    too (the panel's use only tab); the other roles are not limited by them.
                    layer <layer> none (or no file): that layer free again; layer none: every layer.
                    use_only none empties the instance's list and the layers' alike.
use_only_recursive  1 (the default): a folder of use_only is everything under it, subfolders too.
                    0: only the files directly in it.

use                 these are always placed (his call 2026-12-06): every run (every option) places
                    each of them at least once, in the material role it fits best (its words, at the
                    role's level; the role's bounds not asked), the roles' other units found as
                    before. Units by key, files, folders (every sound file under it, in any database
                    of the sources). A file in none of them is said, not placed. Not a limit: the
                    rest of the material comes from everywhere it did. The same words as use_only
                    (add, remove, none). Saved with the instance's settings.

database_mix        each database's share of the sounds a run places (his call 2026-12-06): one number
                    per database, in the order of the soundfile_sources (@database), Freesound last
                    when it is on. 0.5 0.5: half from each; -1: no share (takes what the others leave).
                    Over the whole run (each option), best effort: a database with nothing for one
                    role makes it up in the others. Numbers past the databases are ignored, missing
                    ones are -1; with one database it does nothing. Shares adding up past 1 are scaled
                    down. Default: none (-1 -1: no share: every sound equally eligible, the best
                    ones whatever database they are in). Saved with the instance's settings.

database_level      the levels of the databases the material comes from: file, section, attack,
                    event (a database with whole attacks: its attacks), layer, phase, grid. A search
                    naming no level finds only these; one naming several keeps those among these; one
                    naming none of these is refused. A file never cut into sections is its own
                    section. On the sources' databases only (not a reference instance's). Default:
                    all. all: every level again. Saved with the instance's settings.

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

become_mode         1 (the default): a material role whose recipe gives the treatment that
                    transforms it (material(..., becomes=<code>)) has its best candidates tried
                    through that treatment and is chosen by the result (audio_compose: a few
                    seconds per role the first time); a "becomes" in words alone tries nothing.
                    0: chosen as found, nothing tried: faster, but not for what the sound can
                    become. unit.become(sr) still treats it. Saved with the instance's settings.

listen              0 (the default): send_buffer_process renders every plan once (the options Max plays)
                    and refuses a plan that fails, is silent or clips; nothing else is measured, so
                    the answer comes fast. 1: the full listen test as well (each layer alone, each
                    effect switched off, both ends of every quality, the options side by side, the
                    result described by the analysis models): minutes, for looking at a recipe while
                    developing. Saved with the instance's settings.

freesound_write_with_preview  1: write / writeall make their files from the previews a Freesound sound is
                    heard from (no login, no download; the file is a preview's quality). 0 (the default):
                    the originals are requested from Freesound (needs the login), the file is made from
                    them, the original stays in <playground>/freesound/ and takes the preview's place
                    (the preview is deleted, freesound.db holds the original), so the sound is used from
                    its original from then on. Saved with the instance's settings.

sanity_check        1 (the default): the sounds a role finds are checked for damage before they are chosen,
                    on their samples as the file has them (about 5 ms a sound): clipped (flat tops where the
                    peak was cut) and squashed (limited or saturated hard, not a tone). The damaged are put
                    last in the role's rank, not left out, and the look and the Selection count them. A role
                    that wants them ("a distorted guitar") says "sanity": false. 0: no check.
                    Saved with the instance's settings.

allow_vst           1: the user's own plugins (AU, VST3) may be used and are PREFERRED for their jobs
                    (audio_plugins, plugins.py): every plugin on this computer is scanned and tested in
                    the background (only those that load, sound, change the sound and give the same
                    sound twice are offered), the model is told the one to use for each job with its
                    parameters and what moving them does (measured), and ae.finish uses them. 0 (the
                    default): the library only. Saved with the instance's settings.

rubber_band_model   the Rubber Band engine every pitch shift and time stretch of the library goes through
                    (audio_treat: stretch, pitch, tune, glide, fit, and a Sound's pitch steps). r2 (the
                    default): the faster engine, with its long window (4096-sample FFT at 48 kHz, the FFT
                    rule); about 4 times faster on a fixed shift, about 2 on a glide (measured 2026-12-08:
                    60 s of stereo, 0.7 s against 2.7 s). r3: the finer engine, slower. Saved with the
                    instance's settings.

placed_time_limit   at most so many seconds of sound placed in one option (600 by default, 10 minutes; 0: no
                    limit): every sound a recipe places on a canvas (place, layer.place) and every event
                    play() places, their lengths added. A sound placed again counts again only where it
                    costs again: put in the space again (more than 2 channels, or a scene); placed as it is,
                    it is made once and counts once. The place that would go past it is refused, before the
                    sounds placed are made (their pitch steps, the space, the mix), and the recipe fails
                    there, naming the line (audio_compose.Canvas.place). The model is told it with every
                    prompt, its sliders' ranges too (his call 2026-12-08: 16 strands of 60 s, 6 options, took
                    minutes). Saved with the instance's settings.

length_ms           how long every result lasts, in ms (0 by default: not set). Set, it wins; not set, the
                    longest of the instance's masks ([bachmcp.shmdict <name>]) gives it; no masks, the recipe
                    decides (its own length_ms). A fixed length is p["length_ms"] in the code, every Canvas
                    is made that long whatever length the code gives it, and a result that is not a Canvas
                    is cut (faded) or filled with silence to it. Saved with the instance's settings.

material_repeat     -1 (the default): the model decides how much each material role's sounds come back (its
                    "sources" "repeat", audio_sources). 0..1: enforced on every role, whatever the recipe says:
                    0 every event a sound not heard before (the search widens for more), 1 as few as fit
                    (one sound, two that alternate). His call 2026-12-11. Saved with the instance's settings.

repeat_consecutive  -1 (the default): the model decides ("sources" "consecutive"). 0..1: enforced on every
                    role: the chance the next event keeps the sound before it, 0 never twice in a row, 1 each
                    sound its whole share in one run (loops, stutters). Saved with the instance's settings.

extensions          1 (the default): the user's extensions (<playground>/extensions, extensions.py) are on for
                    this instance: the model is told of the ones it may call (with the settings, each
                    prompt), the jobs they replace are theirs, their measures are measures. 0: none of it,
                    the core alone, as if the folder were empty. Saved with the instance's settings.

extension_use       none (the default): every core job a user's extension REPLACES (<playground>/extensions,
                    extensions.py: formants, onsets) is done by that extension. <job> core: that job by the
                    core's own code for this instance (to hear both, A/B); <job> <extension>: by that one
                    (it must replace the job). Pairs may follow each other: formants core onsets core.
                    Saved with the instance's settings.

They shape what the model is told (prompt_block), what send_buffer_process's check refuses
(buffer_process_tools.static_check), what the freesound tool refuses, and how the runner runs.
No numpy here: the hub reads it.

One runner holds them, in memory: Max's own (max_runner.py), the only one that renders. Max sends
them each time the instance starts, so nothing is written to disk. The runner publishes them,
whole, in shared memory whenever they change (publish_settings); the hub and the tools, processes
of their own, read them there (read_settings), so the model is told what the sound is made with.
With no runner running they are the defaults.
"""

from __future__ import annotations

import ast
import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet, List, Optional, Set, Tuple

from ..utilities import shmnote

KEYS = ("soundfile_sources", "soundfile_sources_exclude", "fx", "fx_exclude", "variations", "plans", "variety",
        "explore", "channels", "freesound", "freesound_candidates", "material_exclude", "negative_prompt", "style_reference",
        "become_mode", "use_only", "use_only_recursive", "use", "database_mix", "database_level", "allow_vst", "listen",
        "sanity_check", "freesound_write_with_preview", "rubber_band_model", "placed_time_limit",
        "length_ms", "material_repeat", "repeat_consecutive", "extensions", "extension_use")
RUBBER_BAND_MODELS = ("r2", "r3")   # audio_treat.RUBBER_BAND_MODELS
RUBBER_BAND_MODEL = "r2"   # his call 2026-12-08: the faster engine by default
PLACED_TIME_LIMIT = 600.0   # seconds of sound placed in one option (audio_compose.PLACED_LIMIT); 0: no limit
LEVELS = ("file", "section", "attack", "event", "layer", "phase", "grid")   # audio_corpus.LEVELS (no numpy here)
DEFAULT_DB = ""  # the database of bachmcp.toml, found by the worker (audio_corpus.database_path)
MAX_VARIATIONS = 64
FREESOUND_CANDIDATES = 15   # sounds per Freesound search, by default
MAX_FREESOUND_CANDIDATES = 1000   # freesound.MAX_RESULTS (more than a page of 150: asked page by page)
VARIATIONS = 6       # a run's options, by default
PLANS = 1            # plans a prompt pre-composes, by default (his call 2026-12-06: options differ by material)
MAX_PLANS = 12       # recipe_spec.MOST_PLANS
EXPLORE = 1          # a run renders explore x variations versions, and keeps the variations most different (1: every one, in parallel; measured 2026-12-04: as spread as x3 in half the time)
MAX_EXPLORE = 30
CHANNELS = 2         # every result's channels, by default
MAX_CHANNELS = 64    # worker.MAX_CHANNELS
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


NEGATIONS = {"no", "not", "without", "never", "avoid", "less", "fewer", "nor", "don't", "dont", "isn't", "too"}


def negative_in_prompt(terms: List[str], text: str) -> List[Tuple[str, str]]:
    """[(term, the prompt's word)] for each negative term a word of which (4 letters or more, plural or
    -ed/-ing/-y alike, not a GENERIC one) the prompt uses not right after a negation ("no", "without" ... within
    3 words). Negated terms (NEGATED) are left out."""
    words = re.findall(r"[a-z']+", str(text or "").lower())

    def stem(w: str) -> str:
        for end in ("ing", "ed", "es", "s", "y"):
            if w.endswith(end) and len(w) - len(end) >= 4:
                return w[:-len(end)]
        return w
    out = []
    for t in terms:
        if NEGATED.match(t):   # "non-pitched": the prompt's "pitch" asks for what the term keeps, not against it
            continue
        keys = {stem(w) for w in re.findall(r"[a-z]+", t.lower()) if len(w) >= 4 and w not in GENERIC}
        for i, w in enumerate(words):
            if stem(w) in keys and not NEGATIONS & set(words[max(0, i - 3):i]):
                out.append((t, w))
                break
    return out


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
# ... and the effects' verbs (s.space, s.saturate ...): what each word names among them
for _word, _verbs in {"delay": {"echo"}, "echoes": {"echo"}, "flanger": {"modulate"}, "flanging": {"modulate"},
                      "reverb": {"space"}, "room": {"space"}, "reverberation": {"space"}, "distortion": {"saturate"},
                      "distorted": {"saturate"}, "tremolo": {"modulate"}, "modulation": {"modulate"},
                      "chorus": {"modulate"}, "granular": {"grains"}, "grains": {"grains"}, "filtered": {"eq"},
                      "filter": {"eq"}, "lowpass": {"eq"}, "highpass": {"eq"}, "muffled": {"eq"},
                      "equalized": {"eq"}, "bitcrush": {"crush"}, "crushed": {"crush"}}.items():
    RELATED[_word] = RELATED.get(_word, set()) | _verbs


NEGATED = re.compile(r"^\s*(non|no|not|without|un|anti)\b[\s-]*", re.I)
GENERIC = {"sound", "sounds", "noises", "recording", "recordings", "audio", "sample", "samples", "clip", "clips",
           "type", "kind", "kinds", "like", "very", "much", "many", "effect", "effects", "make", "made"}


def negative_calls(terms: List[str]) -> FrozenSet[str]:
    """The calls (lowercased) that make what the negative terms name: the words themselves (an audio_treat
    function, a pedalboard plugin: delay -> Delay(...)), singular, and the treatments RELATED to them. A negated
    term ("non-pitched") names the opposite of its word, and generic words (sounds) no call: neither counts
    (2026-12-12: "non-pitched" forbade every pitch treatment, "toy sounds" flagged canvas .sound())."""
    words = {w for t in terms if not NEGATED.match(t) for w in re.findall(r"[a-z]+", t.lower())} - GENERIC
    words |= {w[:-1] for w in words if w.endswith("s")}
    for w in list(words):
        words |= RELATED.get(w, set())
    return frozenset(words)


_UNIT_KEY = re.compile(r"^(?:\d+|[^/:]+:\d+)$")   # 12, freesound:12


def parse_entry(word: str) -> Any:
    """One word of use_only / use / material_exclude: a unit key (12 -> 12, freesound:12) or a path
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
    plans: int = PLANS
    variety: float = 1.0
    explore: int = EXPLORE
    channels: int = CHANNELS
    freesound_candidates: int = FREESOUND_CANDIDATES
    use: List[Any] = field(default_factory=list)       # use_only's unit keys (12, "freesound:12"): only these, everywhere
    avoid: List[Any] = field(default_factory=list)     # material_exclude
    negative: str = ""                                  # negative_prompt
    reference: List[Any] = field(default_factory=list)  # style_reference: unit keys, paths, names
    become: bool = True                                 # become_mode
    only: List[str] = field(default_factory=list)       # use_only: files and folders of the databases
    only_recursive: bool = True                         # use_only_recursive
    only_layers: Dict[str, List[str]] = field(default_factory=dict)   # use_only layer: {layer: files}
    place: List[Any] = field(default_factory=list)      # use: unit keys and paths always placed
    mix: List[float] = field(default_factory=list)      # database_mix: shares in source order (-1: none); []: none
    levels: Optional[List[str]] = None                  # database_level: None, every level
    allow_vst: bool = False                             # allow_vst: the user's own plugins, preferred
    freesound_write_with_preview: bool = False          # write: files from the previews (1) or the originals (0)
    sanity: bool = True                                 # sanity_check: damaged sounds (clipped, squashed) last in the rank
    listen: bool = False                                # listen: the full listen test (else every plan rendered once)
    rubber_band: str = RUBBER_BAND_MODEL                # rubber_band_model: r2 or r3
    placed_limit: float = PLACED_TIME_LIMIT             # placed_time_limit: seconds placed per option (0: none)
    length_ms: float = 0.0                              # length_ms: every result this long (0: the masks', or the recipe's)
    repeat: float = -1.0                                # material_repeat: -1 the model's, 0..1 enforced on every role
    consecutive: float = -1.0                           # repeat_consecutive: -1 the model's, 0..1 enforced
    extensions: bool = True                             # extensions: the user's extensions on for this instance
    extension_use: Dict[str, str] = field(default_factory=dict)   # extension_use: {job: "core" | extension}

    outside: List[str] = field(default_factory=list)   # use / use_only paths no declared database holds (outside.py)
    outside_db: str = ""                               # <playground>/databases/<instance>.db, where they are analysed

    # ── What the sources come to ── #

    @property
    def freesound(self) -> bool:
        return ("freesound", "", "") in self.sources and ("freesound", "", "") not in self.exclude

    def databases(self) -> Dict[str, Dict[str, List[str]]]:
        """declared(), with the instance's own database for what use / use_only name outside them."""
        out = self.declared()
        if self.outside and self.outside_db:
            if self.outside_db not in out:
                out[self.outside_db] = {"in": list(self.outside), "out": []}
            elif out[self.outside_db]["in"]:
                out[self.outside_db]["in"] += self.outside
        return out

    def declared(self) -> Dict[str, Dict[str, List[str]]]:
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
        databases = self.databases()
        if self.outside_db and not os.path.isfile(self.outside_db):   # nothing analysed into it (yet)
            databases.pop(self.outside_db, None)
        return {"databases": databases, "freesound": self.freesound, "use": list(self.use),
                "exclude": list(self.avoid), "negative": self.negative,
                "reference": list(self.reference), "become": self.become,
                "only": list(self.only), "only_recursive": self.only_recursive,
                "only_layers": {k: list(v) for k, v in self.only_layers.items()},
                "levels": None if self.levels is None else list(self.levels), "allow_vst": self.allow_vst,
                "sanity": self.sanity, "place": list(self.place), "mix": self.mix_by_source(), "channels": self.channels,
                "rubber_band": self.rubber_band, "placed_limit": self.placed_limit, "length_ms": self.length_ms,
                "repeat": self.repeat, "consecutive": self.consecutive, "extensions": self.extensions,
                "extension_use": dict(self.extension_use)}

    def mix_sources(self) -> List[str]:
        """The sources database_mix's numbers go to, in order: the databases of soundfile_sources as given
        (DEFAULT_DB: bachmcp.toml's), then "freesound" when it is on."""
        return list(self.declared()) + (["freesound"] if self.freesound else [])

    def mix_by_source(self) -> List[List[Any]]:
        """[[source, share], ...]: database_mix over mix_sources (extra numbers ignored, missing ones -1);
        [] with fewer than two sources or no share set."""
        sources = self.mix_sources()
        if len(sources) < 2 or not any(v >= 0 for v in self.mix[:len(sources)]):
            return []
        shares = list(self.mix[:len(sources)]) + [-1.0] * (len(sources) - len(self.mix))
        return [[s, float(v)] for s, v in zip(sources, shares)]

    def mix_shown(self) -> str:
        """database_mix as the page's settings view shows it: each source with its share as it applies,
        one per line (the page drew -1 -1, kept as [], as nothing at all: 2026-12-09)."""
        sources = self.mix_sources()
        name = lambda s: "freesound" if s == "freesound" else os.path.splitext(os.path.basename(s))[0] or "database"
        if len(sources) < 2:
            return f"-1 (one source, {', '.join(map(name, sources)) or 'none'}: nothing to share)"
        pairs = self.mix_by_source()
        if not pairs:
            return "\n".join(f"{name(s)} -1" for s in sources) + "\n(no share: every sound eligible, the best first)"
        lines = [f"{name(s)} {v:g}" if v >= 0 else f"{name(s)} -1 (takes what the others leave)" for s, v in pairs]
        ignored = self.mix_ignored()
        return "\n".join(lines + ([ignored] if ignored else []))

    def mix_ignored(self) -> str:
        """What is wrong with database_mix as the sources stand, said ("" when nothing): more shares than
        sources (2026-12-08: database_mix 0.5 0.5 with freesound 0 left one database, the second share
        went nowhere and every sound came from mydatabase, silently)."""
        sources = self.mix_sources()
        extra = [v for v in self.mix[len(sources):] if v >= 0]
        if not extra:
            return ""
        names = ", ".join(os.path.splitext(os.path.basename(s))[0] if s != "freesound" else s for s in sources) or "none"
        off = "" if self.freesound else " Freesound is off (freesound 0): freesound 1 puts it among them."
        return (f"database_mix {' '.join(f'{v:g}' for v in self.mix)}: {len(self.mix)} shares for {len(sources)} "
                f"source{'s' if len(sources) != 1 else ''} ({names}); the share{'s' if len(extra) > 1 else ''} "
                f"{' '.join(f'{v:g}' for v in extra)} go{'es' if len(extra) == 1 else ''} nowhere.{off}")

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
        if key == "plans":
            try:
                n = int(float(words[0]))
            except (IndexError, ValueError):
                return "plans needs a number"
            if not 1 <= n <= MAX_PLANS:
                return f"plans is 1 to {MAX_PLANS}"
            self.plans = n
            return None
        if key == "explore":
            try:
                n = int(float(words[0]))
            except (IndexError, ValueError):
                return "explore needs a number"
            if not 1 <= n <= MAX_EXPLORE:
                return f"explore is 1 to {MAX_EXPLORE}"
            self.explore = n
            return None
        if key == "channels":
            try:
                n = int(float(words[0]))
            except (IndexError, ValueError):
                return "channels needs a number"
            if not 1 <= n <= MAX_CHANNELS:
                return f"channels is 1 to {MAX_CHANNELS}"
            self.channels = n
            return None
        if key == "placed_time_limit":
            try:
                v = float(words[0]) if len(words) == 1 else None
            except ValueError:
                v = None
            if v is None or not v >= 0 or v == float("inf"):
                return "placed_time_limit is a number of seconds (0: no limit)"
            self.placed_limit = v
            return None
        if key in ("material_repeat", "repeat_consecutive"):
            try:
                v = float(words[0]) if len(words) == 1 else None
            except ValueError:
                v = None
            if v is None or not (v == -1 or 0 <= v <= 1):
                return f"{key} is -1 (the model decides) or a number 0..1 (enforced on every role)"
            setattr(self, "repeat" if key == "material_repeat" else "consecutive", v)
            return None
        if key == "length_ms":
            try:
                v = float(words[0]) if len(words) == 1 else None
            except ValueError:
                v = None
            if v is None or not v >= 0 or v == float("inf"):
                return "length_ms is a number of ms (0: not set, the masks' length or the recipe's)"
            self.length_ms = v
            return None
        if key == "extension_use":
            if not words or low == ["none"]:
                self.extension_use = {}
                return None
            if len(words) % 2:
                return "extension_use is none, or pairs <job> core | <job> <extension> (formants core)"
            made = {}
            for job, who in zip(low[0::2], words[1::2]):
                if not re.match(r"^[a-z_][a-z0-9_]*$", job) or not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", who):
                    return f"extension_use: {job} {who} is not <job> core | <job> <extension>"
                made[job] = "core" if who.lower() == "core" else who
            self.extension_use = made
            return None
        if key == "rubber_band_model":
            if len(low) != 1 or low[0] not in RUBBER_BAND_MODELS:
                return f"rubber_band_model is {' or '.join(RUBBER_BAND_MODELS)}"
            self.rubber_band = low[0]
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
        if key == "freesound":
            if len(low) != 1 or low[0] not in ("1", "0", "1.", "0.", "on", "off"):
                return "freesound is 1 or 0"
            fs = ("freesound", "", "")
            if low[0] in ("1", "1.", "on"):
                self.sources = self.sources + [fs] if fs not in self.sources else self.sources
                self.exclude = [x for x in self.exclude if x != fs]
            else:
                self.sources = [x for x in self.sources if x != fs]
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
        if key in ("become_mode", "use_only_recursive", "allow_vst", "listen", "sanity_check",
                   "freesound_write_with_preview", "extensions"):
            if len(low) != 1 or low[0] not in ("1", "0", "1.", "0.", "on", "off"):
                return f"{key} is 1 or 0"
            setattr(self, {"become_mode": "become", "use_only_recursive": "only_recursive",
                              "sanity_check": "sanity"}.get(key, key),
                    low[0] in ("1", "1.", "on"))
            return None
        if key == "use_only":
            if not words or low == ["none"]:
                self.only, self.only_layers, self.use = [], {}, []
                return None
            if low[0] == "layer":
                return self._only_layer(words[1:])
            how = low[0] if low[0] in ("add", "remove") else "set"
            given = []
            for w in (words[1:] if how != "set" else words):
                if how == "remove":
                    given.append(parse_entry(w) if _UNIT_KEY.match(w.strip()) else os.path.abspath(local_path(w)))
                    continue
                try:
                    given.append(parse_entry(w))
                except ValueError as exc:
                    return f"use_only: {exc}"
            if how != "remove" and not given:
                return f"use_only {how}: which units, files or folders"
            paths = [g for g in given if isinstance(g, str) and os.path.isabs(g)]
            units = [g for g in given if g not in paths]
            if how == "set":
                self.only, self.use = list(dict.fromkeys(paths)), list(dict.fromkeys(units))
            elif how == "add":
                self.only, self.use = list(dict.fromkeys(self.only + paths)), list(dict.fromkeys(self.use + units))
            else:
                self.only = [p for p in self.only if p not in set(paths)]
                self.use = [u for u in self.use if u not in set(units)]
            return None
        if key == "database_mix":
            if not words or low == ["none"]:
                self.mix = []
                return None
            try:
                shares = [float(w) for w in words]
            except ValueError:
                return "database_mix needs numbers (0..1 each, -1: no share)"
            bad = [w for w, v in zip(words, shares) if v != -1 and not 0 <= v <= 1]
            if bad:
                return f"database_mix: {', '.join(bad)} (each is 0 to 1, or -1: no share)"
            self.mix = [-1.0 if v < 0 else v for v in shares]
            if all(v < 0 for v in self.mix):
                self.mix = []
            return None
        if key == "database_level":
            if not words or low == ["all"]:
                self.levels = None
                return None
            unknown = [w for w, l in zip(words, low) if l not in LEVELS]
            if unknown:
                return f"database_level: {', '.join(unknown)} is not a level (all, or of {', '.join(LEVELS)})"
            self.levels = list(dict.fromkeys(low))
            return None
        if key == "negative_prompt":
            text = " ".join(words).strip()
            self.negative = "" if text.lower() in ("", "none") else ", ".join(negative_terms(text))
            return None
        if key in ("use", "material_exclude", "style_reference"):
            now = {"use": self.place, "material_exclude": self.avoid, "style_reference": self.reference}[key]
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

    def placed_row(self) -> str:
        """What the model is told of placed_time_limit ("" with no limit)."""
        if self.placed_limit <= 0:
            return ""
        n = self.placed_limit
        return (f"Each option places at most {n:g} s of sound (the user's placed_time_limit, a hard limit): the "
                "lengths of every sound you place (place, layer.place) and every event play() places, added. A sound "
                "placed again counts again when it is put in the space again (more than 2 channels, or a scene). "
                "The place that would pass it fails the run. Keep the sliders' ranges inside it too: at the highest "
                f"values of count and length together (for example {int(n // 60) or 1} sounds of 60 s at most), "
                "not only at the declared ones.")

    def database_paths(self, playground: str = "") -> List[tuple]:
        """[(path, name)]: the databases the instance draws from (DEFAULT_DB found), freesound.db too."""
        from . import measures
        paths = []
        for path in self.databases():
            real = measures.default_database(playground) if path == DEFAULT_DB else path
            if real:
                paths.append((real, os.path.splitext(os.path.basename(real))[0]))
        if self.freesound and playground:
            paths.append((os.path.join(playground, "databases", "freesound.db"), "freesound"))
        return paths

    def measure_columns(self, playground: str = "") -> frozenset:
        """Every descriptor some database of the instance has (measures.columns): what a role's where/rank
        and the code's order_by, unit["..."] may name. Empty when none can be read (then nothing is checked)."""
        from . import measures
        out: set = set()
        for path, _ in self.database_paths(playground):
            out |= measures.columns(path)
        if out and self.extensions:   # the user's extensions' measures (extensions.py): any unit has them, when asked
            try:
                from . import extensions
                out |= set(extensions.current(playground, wait=False).measure_names())
            except Exception:  # noqa: BLE001
                pass
        return frozenset(out)

    def measures_rows(self, playground: str = "") -> List[str]:
        """The measures sheet (measures.sheet_rows) of the databases the instance draws from, freesound.db too."""
        from . import measures
        paths = self.database_paths(playground)
        try:
            rows = measures.sheet_rows(paths)
        except Exception:  # noqa: BLE001 - words only: a database that cannot be read says nothing
            rows = []
        try:   # the class sets the model saved (playground/classes): said only when there are some
            from .recipe_spec import audio_classes
            rows += audio_classes().saved_rows(playground or None)
        except Exception:  # noqa: BLE001 - words only
            pass
        return rows

    def repeat_row(self) -> str:
        """What the model is told of material_repeat / repeat_consecutive when the user set them ("" when not)."""
        said = []
        if self.repeat >= 0:
            said.append(f"repeat {self.repeat:g} (0 every event a new sound, 1 as few as fit)")
        if self.consecutive >= 0:
            said.append(f"consecutive {self.consecutive:g} (0 never twice in a row, 1 loops and stutters)")
        if not said:
            return ""
        return ("The user set how the material comes back, enforced on every role whatever the recipe says: "
                + "; ".join(said) + ". Write the roles' \"sources\" for the rest (count, distinct, wider) and "
                "compose for it: enough events, every role's sounds to its voice.")

    def is_default(self) -> bool:
        return self == BufferSettings()

    # ── As a file (one runner writes them, the hub reads them) ── #

    def plans_wanted(self) -> int:
        """How many plans a prompt pre-composes: 0 (none, one process) with plans 1 or a run of one option,
        else plans, at most variations."""
        if self.plans <= 1 or self.variations <= 1:
            return 0
        return max(2, min(self.plans, self.variations))

    def skill_conditions(self) -> Set[str]:
        """The settings that are on, by the names of the skill's parts that wait for them
        (<!-- when plans --> ...: prompt/skill.py settings_skill)."""
        on = {"plans": bool(self.plans_wanted()), "listen": self.listen, "reference": bool(self.reference),
              "negative": bool(self.negative), "vst": self.allow_vst, "speakers": self.channels > 2}
        return {name for name, value in on.items() if value}

    def as_dict(self) -> Dict[str, Any]:
        """The settings by their names (KEYS), as JSON keeps them."""
        return {"soundfile_sources": [list(s) for s in self.sources],
                "soundfile_sources_exclude": [list(s) for s in self.exclude],
                "fx": None if self.fx is None else sorted(self.fx), "fx_exclude": sorted(self.fx_exclude),
                "variations": self.variations, "plans": self.plans, "variety": self.variety, "explore": self.explore,
                "channels": self.channels, "freesound_candidates": self.freesound_candidates,
                "material_exclude": list(self.avoid),
                "negative_prompt": self.negative, "style_reference": list(self.reference),
                "become_mode": int(self.become), "use_only": list(self.only) + list(self.use),
                "use": list(self.place), "database_mix": list(self.mix),
                "use_only_recursive": int(self.only_recursive),
                "use_only_layers": {k: list(v) for k, v in self.only_layers.items()},
                "database_level": None if self.levels is None else list(self.levels),
                "allow_vst": int(self.allow_vst), "listen": int(self.listen), "sanity_check": int(self.sanity),
                "freesound_write_with_preview": int(self.freesound_write_with_preview),
                "rubber_band_model": self.rubber_band, "placed_time_limit": self.placed_limit,
                "length_ms": self.length_ms, "material_repeat": self.repeat, "repeat_consecutive": self.consecutive,
                "extensions": int(self.extensions), "extension_use": dict(self.extension_use),
                "outside": list(self.outside), "outside_db": self.outside_db}

    def as_words(self) -> Dict[str, List[Any]]:
        """Each setting as the words that set it again (set(key, words) gives this value back): what
        [bachmcp.gui.buffersettings] shows and sends. An empty list is its word for nothing (none, all)."""
        def source(s: Source) -> str:
            kind, place, folder = s
            if kind == "freesound":
                return "freesound"
            if kind == "db":
                base = "database" if place == DEFAULT_DB else place
                return f"{base}/{folder}" if folder else base
            return place
        def listed(values: List[Any], empty: str = "none") -> List[Any]:
            return list(values) if values else [empty]
        return {"soundfile_sources": listed([source(s) for s in self.sources]),
                "soundfile_sources_exclude": listed([source(s) for s in self.exclude]),
                "freesound": [int(self.freesound)],
                "fx": ["all"] if self.fx is None else listed(sorted(self.fx)),
                "fx_exclude": listed(sorted(self.fx_exclude)),
                "variations": [self.variations], "plans": [self.plans], "variety": [self.variety],
                "explore": [self.explore], "channels": [self.channels],
                "freesound_candidates": [self.freesound_candidates],
                "material_exclude": listed(self.avoid), "style_reference": listed(self.reference),
                "negative_prompt": [self.negative] if self.negative else ["none"],
                "become_mode": [int(self.become)], "use_only": listed(list(self.only) + list(self.use)),
                "use_only_recursive": [int(self.only_recursive)], "use": listed(self.place),
                "database_mix": listed(self.mix),
                "database_level": ["all"] if self.levels is None else listed(self.levels, "all"),
                "allow_vst": [int(self.allow_vst)], "listen": [int(self.listen)], "sanity_check": [int(self.sanity)],
                "freesound_write_with_preview": [int(self.freesound_write_with_preview)],
                "rubber_band_model": [self.rubber_band], "placed_time_limit": [self.placed_limit],
                "length_ms": [self.length_ms], "material_repeat": [self.repeat],
                "repeat_consecutive": [self.consecutive], "extensions": [int(self.extensions)],
                "extension_use": [w for pair in sorted(self.extension_use.items()) for w in pair] or ["none"]}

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
        for key, kind in (("variations", int), ("plans", int), ("variety", float), ("explore", int), ("channels", int),
                          ("freesound_candidates", int)):
            try:
                if key in d:
                    setattr(out, key, kind(d[key]))
            except (TypeError, ValueError):
                pass
        for key, attr in (("material_exclude", "avoid"), ("style_reference", "reference"), ("use", "place")):
            if isinstance(d.get(key), list):
                setattr(out, attr, list(d[key]))
        if isinstance(d.get("database_mix"), list):
            try:
                out.mix = [float(v) for v in d["database_mix"]]
            except (TypeError, ValueError):
                pass
        if isinstance(d.get("negative_prompt"), str):
            out.negative = d["negative_prompt"]
        if d.get("become_mode") in (0, 1, True, False):
            out.become = bool(d["become_mode"])
        if isinstance(d.get("use_only"), list) or isinstance(d.get("material_use"), list):   # paths and unit keys
            given = list(d.get("use_only") or []) + [u for u in d.get("material_use") or []   # (an older material_use's units)
                                                     if not (isinstance(u, str) and os.path.isabs(u))]
            out.only = [str(p) for p in given if isinstance(p, str) and os.path.isabs(p)]
            out.use = [u for u in given if not (isinstance(u, str) and os.path.isabs(u))]
        if isinstance(d.get("use_only_layers"), dict):
            out.only_layers = {str(k): [str(p) for p in v] for k, v in d["use_only_layers"].items()
                               if isinstance(v, list) and v}
        if d.get("allow_vst") in (0, 1, True, False):
            out.allow_vst = bool(d["allow_vst"])
        if d.get("freesound_write_with_preview") in (0, 1, True, False):
            out.freesound_write_with_preview = bool(d["freesound_write_with_preview"])
        if d.get("listen") in (0, 1, True, False):
            out.listen = bool(d["listen"])
        if d.get("sanity_check") in (0, 1, True, False):
            out.sanity = bool(d["sanity_check"])
        try:
            if "placed_time_limit" in d and float(d["placed_time_limit"]) >= 0:
                out.placed_limit = float(d["placed_time_limit"])
        except (TypeError, ValueError):
            pass
        for key, attr in (("material_repeat", "repeat"), ("repeat_consecutive", "consecutive")):
            try:
                if key in d and (float(d[key]) == -1 or 0 <= float(d[key]) <= 1):
                    setattr(out, attr, float(d[key]))
            except (TypeError, ValueError):
                pass
        try:
            if "length_ms" in d and float(d["length_ms"]) >= 0:
                out.length_ms = float(d["length_ms"])
        except (TypeError, ValueError):
            pass
        if isinstance(d.get("outside"), list) and isinstance(d.get("outside_db"), str):
            out.outside, out.outside_db = [str(p) for p in d["outside"]], d["outside_db"]
        if d.get("extensions") in (0, 1, True, False):
            out.extensions = bool(d["extensions"])
        if isinstance(d.get("extension_use"), dict):
            out.extension_use = {str(k): str(v) for k, v in d["extension_use"].items() if isinstance(v, str)}
        if str(d.get("rubber_band_model", "")).lower() in RUBBER_BAND_MODELS:
            out.rubber_band = str(d["rubber_band_model"]).lower()
        if d.get("use_only_recursive") in (0, 1, True, False):
            out.only_recursive = bool(d["use_only_recursive"])
        out.channels = min(MAX_CHANNELS, max(1, out.channels))
        if isinstance(d.get("database_level"), list):
            out.levels = list(dict.fromkeys(str(l).lower() for l in d["database_level"] if str(l).lower() in LEVELS)) or None
        return out

    def _only_layer(self, words: List[str]) -> Optional[str]:
        """use_only layer <layer> <file> ... | <layer> none | none. The layer's name may come in words (Max
        splits a message at its spaces): it ends where the first path begins (/, ~ or a drive)."""
        if not words or [w.lower() for w in words] == ["none"]:
            self.only_layers = {}
            return None
        first = next((i for i, w in enumerate(words) if re.match(r"^(/|~|[A-Za-z]:[\\/]|[^/:]+:/)", w)), len(words))
        layer, files = " ".join(words[:first]).strip(), words[first:]
        if layer.lower().endswith(" none") and not files:
            layer, files = layer[:-5].strip(), []
        if not layer:
            return "use_only layer: which layer"
        paths, part = [], ""
        for w in files:   # a path with spaces may come split at them: words joined until they name a file
            part = f"{part} {w}" if part else w
            path = os.path.abspath(local_path(part))
            if os.path.isfile(path):
                paths.append(path)
                part = ""
        if part:
            return f"use_only layer {layer}: no file {part}"
        if paths:
            self.only_layers[layer] = list(dict.fromkeys(paths))
        else:
            self.only_layers.pop(layer, None)
        return None

    def prompt_block(self, text: str = "", playground: str = "") -> str:
        """What the model is told of them, with each prompt. text: the prompt (allow_vst: the plugins its
        words call for are described too). With extensions 1, the user's extensions it may call close it."""
        block = self._settings_block(text, playground)
        if not self.extensions:
            return block
        try:   # the user's extensions found ready (extensions.py; none when the folder has none)
            from . import extensions
            made = extensions.sheet_lines(extensions.current(playground, wait=False) if playground else None)
        except Exception:  # noqa: BLE001 - never a prompt lost for them
            made = []
        return block + "\n\n" + "\n".join(made) if made else block

    def _settings_block(self, text: str, playground: str) -> str:
        prompt = text
        from .recipe_spec import library_module
        repetition = (self.repeat_row() if self.repeat >= 0 or self.consecutive >= 0
                      else library_module("audio_sources").prompt_row(prompt))
        if self.is_default():
            return "\n".join(x for x in ["[The settings of this buffer instance, set by the user in Max]",
                                          self.placed_row(), repetition, *self.measures_rows(playground)] if x)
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
            sources.append("Freesound: every material role is searched there with its text before the recipe runs, "
                           "and draws from Freesound and the databases together, " + ("by the database_mix below "
                           if self.mix_by_source() else "ranked together, the best first ") + 
                           "(\"from\": [\"database\"] keeps a role off it; audio_corpus.freesound() alone; "
                           "audio_corpus.freesound_info(unit) gives author and license); the freesound tool for other searches. "
                           f"A run brings at most {self.freesound_candidates} new sounds from Freesound, shared by all "
                           "its roles (those found before, in freesound.db, do not count): many roles, few new ones each")
        if self.paths():
            text = "these files and folders, read with soundfile or librosa: " + ", ".join(self.paths())
            if self.excluded_paths():
                text += " (but not " + ", ".join(self.excluded_paths()) + ")"
            sources.append(text)
        rows.append("Sound you may use besides x: " + ("; ".join(sources) if sources else "none, only x")
                    + ". Do not use any other.")
        rows += self.measures_rows(playground)
        if self.only and self.database:
            rows.append("From the databases, only the sounds in these files and folders"
                        + ("" if self.only_recursive else " (not their subfolders)") + ": " + ", ".join(self.only)
                        + ". audio_corpus already keeps to them (not on Freesound); do not take others from the databases.")
        if self.levels is not None and (self.database or self.freesound):
            rows.append("Material comes only from these levels of the databases (the user's database_level): "
                        + ", ".join(self.levels) + ". audio_corpus keeps to them: a search naming no level finds "
                        "only these, one naming only other levels is refused. Write the roles at these levels"
                        + (" (a file never cut into sections is its own section)" if "section" in self.levels else "")
                        + ".")
        if self.use:
            rows.append("Material roles draw only from these units (the user's use_only): " + ", ".join(map(str, self.use))
                        + ". audio_compose.material and candidates already keep to them.")
        if self.place:
            rows.append("The user wants these sounds in every result (use): " + ", ".join(map(str, self.place))
                        + ". audio_compose.material places each of them first in the role it fits best: write roles "
                        "they can fit, and call material() for each role at least once.")
        mix = self.mix_by_source()
        if mix:
            rows.append("Each database's share of the sounds a run places (the user's database_mix): "
                        + ", ".join(("Freesound" if s == "freesound" else _db_name(s)) + " "
                                    + ("free" if v < 0 else f"{v:g}") for s, v in mix)
                        + ". audio_compose.material keeps to it; do not choose units by database yourself.")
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
            clash = negative_in_prompt(terms, prompt)
            if clash:
                rows.append("The prompt itself speaks of " + "; ".join(f'"{w}" ({t})' for t, w in clash) +
                            ", which the negative_prompt setting excludes. Where the prompt asks for it, the two "
                            "disagree: say so to the user in the answer's first lines, and follow the prompt (their "
                            "words for this run) only there; elsewhere the setting holds.")
        if repetition:
            rows.append(repetition)
        if self.reference:
            rows.append("Style reference (the user's): " + ", ".join(map(str, self.reference)) + ". The results should "
                        "have its style. The listen test measures it (Style: how much of the database is farther from "
                        "the reference than the result, by part: kind of sound, spectrum and envelope, processing): "
                        "raise the part that is low, by the material (a role with \"style\": true draws the units closest "
                        "to the reference) or by the processing (spectrum, envelope, effects).")
        if not self.become:
            rows.append("become_mode is 0: material roles are chosen as found, nothing is tried through what they "
                        "become (faster). Still give becomes=<the treatment> where a sound is transformed: it is tried "
                        "when the user turns become_mode on, and unit.become(sr) treats it either way.")
        if self.channels != CHANNELS:
            rows.append(f"Every result has {self.channels} channel" + ("" if self.channels == 1 else "s")
                        + " (the user's channels setting): audio_compose.Canvas(sr) is made with "
                        f"{self.channels} by default (do not give it another count), and whatever process "
                        f"returns is made {self.channels} in the end"
                        + (". They are speakers round the listener: compose a space, not channels (the Space "
                           "part of the skill: canvas.scene(...), place(az=, el=, distance=, spread=)); "
                           "a sound said nothing about is in front."
                           if self.channels > 2 else ": pan does nothing." if self.channels == 1 else "."))
        refused = sorted(self.refused_fx())
        if refused:
            rows.append("audio_treat functions you may NOT call: " + ", ".join(refused) + ".")
        wanted = self.plans_wanted()
        if self.variations > 1 and not wanted:
            rows.append("Write NO plans (the instance's plans setting is 1): one process(x, sr, p), no plan_ "
                        "functions, no plans sent. The options differ by the material each one takes (below) and by "
                        "spread: name in spread the params that should change from one option to the next.")
        if wanted:
            rows.append(f"Write exactly {wanted} plans: options 1 to {wanted} of a run are the plans, the others "
                        f"(the instance's variations setting gives {self.variations}) are those plans again at other "
                        f"quality points, so any other count is refused. Plans are refused when a "
                        "layer's material or technique is alike in more than half of them (the hit too), or two plans "
                        "call mostly the same library calls: give each plan its own ways. Send the plans alone first "
                        "(code empty): they come back PLANS OK or with every problem, before any file is written.")
        if self.variations > 1:
            rows.append(f"Each run makes {self.variations} options: the same code with p['variation'] one higher for "
                        "each (audio_compose.rng(p) follows it), into members of the target. audio_compose.material "
                        "already gives each option other units of its role"
                        + (" (variety 0: the same units, only the chances differ)" if self.variety <= 0 else
                           f" (variety {self.variety:g} of 1)") + ": take the other chances from rng(p)."
                        + (f" Each run renders {self.explore * self.variations} versions in parallel and keeps the "
                           f"{self.variations} that sound most different (after dropping those far from the words): "
                           "make the versions able to differ in kind, not only in material (spread, below)."
                           if self.explore > 1 else ""))
        else:
            rows.append("Each run makes one sound, no options.")
        if self.placed_limit > 0:
            rows.append(self.placed_row())
        if self.length_ms > 0:
            rows.append(f"Every result lasts {self.length_ms:g} ms (the user's length_ms): p[\"length_ms\"] is that, "
                        "and every Canvas is made that long.")
        block = "[The settings of this buffer instance, set by the user in Max]\n" + "\n".join(rows)
        if self.allow_vst and playground:
            try:
                from bach_mcp.audio_processing import plugins
                block += "\n\n" + plugins.prompt_block(prompt, playground)
            except Exception as exc:  # noqa: BLE001 — never a failed prompt for the plugins
                block += f"\n\n[Your plugins, allow_vst 1] not available now ({type(exc).__name__}): use the library."
        return block


def _note(playground: str, name: str) -> str:
    return f"settings\n{os.path.abspath(playground)}\n{name}"


def publish_settings(playground: str, name: str, settings: BufferSettings,
                     memories: Optional[Dict[str, str]] = None) -> None:
    """The settings the runner holds into shared memory (utilities.shmnote: no file; gone when the
    runner ends), with the memories it reads and writes ({"source": <shmbuffer>, "target":
    <pshmbuffer>}: the hub describes them). Nothing without a playground."""
    if not playground or not name:
        return
    shmnote.write(_note(playground, name),
                  {**settings.as_dict(), **({"memories": dict(memories)} if memories else {})})


def retire_settings(playground: str, name: str) -> None:
    """The instance is gone: what was published about it too."""
    if playground and name:
        shmnote.remove(_note(playground, name))


def read_memories(playground: str, name: str) -> Dict[str, str]:
    """{"source", "target"}: the memories the instance's runner reads and writes, as it last published
    them ({} when no runner has)."""
    if not playground or not name:
        return {}
    found = (shmnote.read(_note(playground, name)) or {}).get("memories") or {}
    return {k: str(v) for k, v in found.items() if k in ("source", "target") and v}


def read_settings(playground: str, name: str) -> BufferSettings:
    """The instance's settings as its runner last published them; the defaults when no runner has."""
    if not playground or not name:
        return BufferSettings()
    found = shmnote.read(_note(playground, name))
    if found is None:
        return BufferSettings()
    try:
        return BufferSettings.from_dict(found)
    except ValueError:
        return BufferSettings()


def has_settings(playground: str, name: str) -> bool:
    """True when a runner has published this instance's settings."""
    return bool(playground and name) and shmnote.read(_note(playground, name)) is not None


__all__ = ["BufferSettings", "parse_source", "local_path", "DEFAULT_DB", "KEYS", "LEVELS", "MAX_VARIATIONS", "VARIATIONS", "EXPLORE", "MAX_EXPLORE", "CHANNELS", "MAX_CHANNELS",
           "publish_settings", "retire_settings", "has_settings", "read_settings", "read_memories",
           "FREESOUND_CANDIDATES", "MAX_FREESOUND_CANDIDATES", "treatments", "parse_entry", "parse_reference", "negative_terms", "negative_calls", "RELATED"]
