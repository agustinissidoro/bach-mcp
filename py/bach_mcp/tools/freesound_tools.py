"""The freesound tool: search Freesound by a description of one sound, study a sound, preview the chosen.

One tool with an action, so the buffer mode keeps few tools. It shares its store and previews with
bachmcp.server.freesound.js (the Max side, for searching by hand):

    <playground>/freesound/search.db          what was found (author, license, tags, Freesound's
                                              analysis, its CLAP vector)
    <playground>/freesound/previews/<id>.mp3  the previews (a cache: the least used go first)
    <playground>/databases/freesound.db       the previews analysed by the shipped bachmcp.database core:
                                              material roles search it with the user's database

Originals are fetched only when a result is written (the runner's write), never here.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from ..config import ConfigError, load_config

FREESOUND_TOOLS = ("freesound",)

_DOC = """Search Freesound (freesound.org, free sounds under Creative Commons) for new material, and make the
chosen sounds usable by the recipe. Every material role is already searched on Freesound with its own text
before the recipe runs (when Freesound is among the instance's sources), and draws from it with the
databases: use this tool for other words than a role's, for sounds like one found (similar), or to study one.
Not to process sound.

action:
  "search"   text: a short description of ONE sound, as a caption ("a metal object struck, ringing"):
             the material role's own text. Searched by its CLAP embedding in Freesound's space; each result
             has `match` (cosine to the words, about 0.2 to 0.6: compare within one search). Not the user's
             whole prompt: one search per material role.
             query: words for Freesound's text search instead ("metal struck"), or with text (then ranked
             by text). filter: Freesound's measures, "duration:[0.5 TO 4] single_event:true pitch:[430 TO 450]"
             (pitch in Hz). license: "cc0 by" (default), add "nc" or "all"; reverbness: "false" (default:
             no reverby sounds), "true" or "any". negative: what the sound must not be ("music, voice":
             the role's "not"); the user's negative prompt is always added. Sounds tagged or named with
             those words are left out. Never write "no music" in text: CLAP reads it as music. How many
             sounds come back is the instance's setting (freesound_candidates, set in Max), not yours.
  "similar"  sound_id: more sounds like that one (Freesound's CLAP space), same filters and negative.
  "study"    sound_id: its information plus our own analysis of its preview (levels, onsets, the text
             spectrogram). Choose from that, not from the name.
  "preview"  sound_ids: fetch these previews and analyse them into the Freesound database: from the next
             run on, the recipe's material roles search them with the user's database, ranked together
             (a role's "from": ["freesound"] keeps it to them). Free of the day's requests. Preview only
             what the recipe may use.

Each sound: id, name, tags, license, author, duration (s), description and Freesound's analysis (pitch in
Hz and pitch_mc in midicents, note_mc, loudness, brightness, hardness, roughness ...: AudioCommons values
0-100). When a result made from previews is written to a file, the originals are fetched then. Mention
the license to the user: CC BY asks for credit (audio_corpus.freesound_info(unit) gives author and url)."""


def _short(item: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in item.items() if k != "previewed" or v}


def freesound_action(action: str, playground: str, text: str = "", query: str = "", filter: str = "",
                     sort: str = "score", sound_id: Optional[int] = None, sound_ids: Optional[List[int]] = None,
                     page_size: int = 15, license: str = "cc0 by", reverbness: str = "false",
                     negative: str = "") -> str:
    from ..audio_processing import freesound as fsmod
    from ..audio_processing.database_core import CoreError
    action = (action or "").strip().lower()
    if not playground:
        return "ERROR: no playground (the patch sets it)."
    licenses = license.split() if license else ["cc0", "by"]
    store = None
    try:
        fs = fsmod.Freesound(load_config().audio)
        store = fsmod.Store(playground)
        size = max(1, min(int(page_size), 150))
        if action == "search":
            if not (text or query or filter):
                return "ERROR: search needs text (a description of one sound), query or filter."
            found = fsmod.find(fs, store, query=query, text=text, filter=filter, sort=sort, page_size=size,
                               licenses=licenses, reverbness=reverbness, negative=[negative])
            return json.dumps({"count": found["count"], "results": [_short(r) for r in found["results"]],
                               **({"negative": found["negative"]} if "negative" in found else {})})
        if action == "similar":
            if not sound_id:
                return "ERROR: similar needs sound_id."
            avoid = fsmod.negative_words([negative])
            full = " ".join(x for x in (filter, fsmod.license_filter(licenses), fsmod.reverb_filter(reverbness, filter),
                                        fsmod.negative_filter(avoid)) if x)
            data = fs._get("/search/", similar_to=str(int(sound_id)), similarity_space=fsmod.SPACE, filter=full,
                           fields=fsmod.FIELDS, page_size=min(150, size * 2) if avoid else size)
            out, dropped = [], 0
            for s in data.get("results", []):
                store.remember(s, f"similar {int(sound_id)}")
                r = store.row(int(s["id"]))
                if avoid and fsmod._named(r, avoid):
                    dropped += 1
                    continue
                out.append(_short(fsmod.Store.short(r)))
            return json.dumps({"count": data.get("count", 0), "results": out[:size],
                               **({"negative": {"words": avoid, "dropped": dropped}} if avoid else {})})
        if action == "study":
            if not sound_id:
                return "ERROR: study needs sound_id."
            return _study(fs, store, int(sound_id))
        if action == "preview":
            ids = list(sound_ids or ([] if not sound_id else [sound_id]))
            if not ids:
                return "ERROR: preview needs sound_ids."
            done = fsmod.preview(fs, store, ids)
            return json.dumps({"previewed": [d["id"] for d in done],
                               "note": "analysed into the Freesound database: material roles draw them from the next run"})
        return "ERROR: action is search, similar, study or preview."
    except (ConfigError, fsmod.FreesoundError, CoreError) as exc:
        return f"ERROR: {exc}"
    finally:
        if store is not None:
            store.close()


def _study(fs, store, sound_id: int) -> str:
    import librosa
    from ..audio_processing import freesound as fsmod
    from ..audio_processing.analysis import describe
    path = fsmod.preview(fs, store, [sound_id])[0]["path"]
    r = store.row(sound_id)
    x, sr = librosa.load(path, sr=None, mono=False)
    x = x.T if x.ndim > 1 else x
    text = describe(x, sr, f"preview of {r['name']} (mp3: levels are close, the top band is cut)")
    return json.dumps(fsmod.Store.short(r, 1000)) + "\n\n" + text


def _context():
    """(why not, playground, candidates, negative): the active instance's playground, freesound_candidates
    and negative prompt, or why Freesound is refused."""
    from .buffer_process_tools import instance_settings
    from .session import NoTarget, target
    try:
        t = target()
    except NoTarget:
        return "ERROR: no active instance (its playground holds what Freesound gives).", "", 0, ""
    settings = instance_settings(t.name, t.playground)   # as the instance's runner in Max holds them
    if t.type == "buffer" and not settings.freesound:
        return (f"ERROR: Freesound is not among {t.name}'s soundfile_sources (set in Max). "
                "Use only the sources it allows."), "", 0, ""
    return "", t.playground, settings.freesound_candidates, settings.negative


def register_freesound_tools(mcp) -> None:
    def freesound(action: str, text: str = "", query: str = "", filter: str = "", sort: str = "score",
                  sound_id: Optional[int] = None, sound_ids: Optional[List[int]] = None,
                  license: str = "cc0 by", reverbness: str = "false", negative: str = "") -> str:
        refused, playground, candidates, theirs = _context()
        if refused:
            return refused
        return freesound_action(action, playground, text, query, filter, sort, sound_id, sound_ids, candidates,
                                license, reverbness, ", ".join(x for x in (theirs, negative) if x))
    freesound.__doc__ = _DOC
    mcp.tool()(freesound)


__all__ = ["register_freesound_tools", "freesound_action", "FREESOUND_TOOLS"]
