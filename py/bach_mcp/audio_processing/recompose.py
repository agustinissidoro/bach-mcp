"""recompose: a recipe rendered to sound files, in N variations, each with its manifest and
its measures. For trying, outside Max, the code a buffer instance runs (send_buffer_process).

    python py/bach_mcp/audio_processing/recompose.py <file.py> [--n 8] [--seed 0] [--source <sound file>]
        [--db databases/mydatabase.db] [--out playground/renders] [--set name=value ...] [--no-measure]

The file defines `process(x, sr, p)` as any recipe does (a buffer instance's code is a recipe too,
recipes/<name>.py). What the recipe declares is in <file>.json next to it:

    {"description": "...",                         the panel's title line
     "params": {"tail_ms": {...}, ...},            the panel's declarations, as send_buffer_process takes them
     "spread": {"tail_ms": [5000, 10000], ...},    optional: see below
     "prompt": "a struck metal sound ..."}         optional: the words the renders are measured against

x is the sound of --source (the reference a variation, a continuation or a repair starts from),
or no sound at all.

Variation i runs with p["variation"] = i and p["seed"] = --seed (and the recipe's own "seed" of its
.json, when it has one): a file that draws its chances from audio_compose.rng(p) gives a different
sound each time, and the same one again for the same numbers. The variations are a batch of options as the runner makes them: each takes its own
units of the recipe's material roles, as far apart as --variety (0..1, 1 by default) lets
audio_compose.material go; set.json's "apart" says how far apart their materials are and how far
apart the results are (CLAP), and how much of that the processing keeps. "spread" names
parameters that should differ between variations: each variation gets its own value in the range.

--set name=value fixes a parameter for all of them.

What is written, in <out>/<file's name>-<seed>/:

    v01.wav ...    the variations
    v01.json ...   each one's manifest: its parameter values and, when process returned a Canvas or
                   a Sound, every sound placed, with the database units it comes from (file, start,
                   end) and what was done to them
    set.json       the parameters, and for each variation its files and its measures: the
                   database's own descriptors of the result (loudness, brightness, width, streams,
                   complexity, pitch ...) and, with a "prompt", how close it is to those
                   words (CLAP, the database's)
    recipe.py      the file as it was run, and recipe.json its parameters

Points of the recipe's qualities and materials (recipe_spec.py: "qualities" and "materials" in its .json), rendered only
where asked, all with the same seed and variation 1, so that only the point changes the sound:

    --point distance=0.2,weight=0.9     one point (repeat for more); qualities not named stay at
                                        their value
    --at distance=0.8                   the position of the qualities a point or walk leaves out
    --walk distance=0:1:5               5 points from 0 to 1 along one quality; set.json's "follows"
                                        says which measures move with it (rank correlation)
    --swap hit=3                        each point 3 times, with 3 units of the role "hit"
    --pin hit=123[,456]                 the units of a role, chosen (the rest by seed)
    --candidates hit                    no render: the role's candidates as points (candidates.json,
                                        each place 0..1 on every channel) and their sounds, c01.wav ...

    into <out>/<name>-<label> (--label; else walk-<quality>, swap-<role>, points, candidates-<role>):
    p01.wav, p01.json ... and set.json with each point's position, the units each role used, its
    parameters and its measures.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable, Dict, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(HERE, "library"))
sys.path.insert(1, os.path.abspath(os.path.join(HERE, "..", "..")))

import numpy as np  # noqa: E402

import audio_compose  # noqa: E402
import audio_corpus  # noqa: E402
from bach_mcp.audio_processing import recipe_spec, worker  # noqa: E402

CHECK = os.path.join(REPO, "sources", "bachmcp.database", "build", "bachmcp_database_check")
MEASURES = ("lufs", "peak_db", "centroid_mean", "flatness_mean", "harmonic_share", "onset_density", "width",
            "roughness_mean", "mod_depth", "streams", "spectral_shapes", "sparsity", "complexity", "regularity",
            "states", "periodicity_mean", "pitched", "pitch", "pitch_std")


class RecipeError(Exception):
    pass


def recipe_json(path: str) -> Dict[str, Any]:
    """The .json next to the recipe ({} when there is none)."""
    panel = os.path.splitext(path)[0] + ".json"
    if not os.path.exists(panel):
        return {}
    with open(panel, encoding="utf-8") as f:
        found = json.load(f)
    if not isinstance(found, dict):
        raise RecipeError(f"{os.path.basename(panel)} must hold an object")
    return found


def apply_scope(recipe: str, about: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """What the instance's worker gives audio_corpus.set_scope, for this recipe: the material_exclude
    list ("material_lists"), the negative prompt and the style reference its .json
    keeps (as runner.load reads them), over the instance's sources and database_level while its runner
    runs and publishes them (for a recipe in <playground>/recipes/; else, or with
    --db, every database). Returns the scope set."""
    from bach_mcp.audio_processing.settings import has_settings, read_settings
    about = recipe_json(recipe) if about is None else about
    lists = about.get("material_lists") if isinstance(about.get("material_lists"), dict) else {}
    scope: Dict[str, Any] = {"exclude": list(lists.get("exclude") or []),
                             "negative": str(about.get("negative_prompt") or ""),
                             "reference": list(about.get("style_reference") or [])}
    folder = os.path.dirname(os.path.abspath(recipe))
    name = os.path.splitext(os.path.basename(recipe))[0]
    playground = os.path.dirname(folder)
    if (os.path.basename(folder) == "recipes" and not os.environ.get("BACHMCP_DATABASE")
            and has_settings(playground, name)):
        sources = read_settings(playground, name).scope()
        scope.update(databases=sources["databases"], freesound=sources["freesound"], levels=sources["levels"],
                     use=sources["use"], only=sources["only"], only_recursive=sources["only_recursive"],
                     place=sources["place"], mix=sources["mix"],
                     playground=playground)
    audio_corpus.set_scope(scope)
    return scope


def declared(path: str, fn: Callable[..., Any]) -> Dict[str, Any]:
    """The file's parameters: "params" of the .json next to it (none: no parameters)."""
    return dict(recipe_json(path).get("params") or {})


def values_for(params: Dict[str, Any], spread: Dict[str, Any], fixed: Dict[str, Any], rng: np.random.Generator) -> Dict[str, Any]:
    """What one variation sets: the fixed values, and a value in its range for each spread parameter."""
    out: Dict[str, Any] = {}
    for name, choices in spread.items():
        kind = (params.get(name) or {}).get("type")
        if kind in ("menu", "toggle") or len(choices) != 2 or not all(isinstance(c, (int, float)) and not isinstance(c, bool)
                                                                    for c in choices):
            out[name] = choices[int(rng.integers(len(choices)))]   # a menu: one of its ways
            continue
        low, high = choices
        value = float(rng.uniform(low, high))
        whole = isinstance(params.get(name, {}).get("value"), int) and not isinstance(params.get(name, {}).get("value"), bool)
        out[name] = int(round(value)) if whole else round(value, 4)
    out.update(fixed)
    return out


def _source(source: Optional[str], sr: float):
    import soundfile
    if source:
        x, sr = soundfile.read(source, dtype="float32", always_2d=True)
        return x, float(sr)
    return np.zeros((0, 1), dtype=np.float32), float(sr)


def _folder(recipe: str, out: str, label: str, prefix: str) -> str:
    """<out>/<recipe's name>-<label>, made, its old renders (prefix + two digits) removed, the recipe
    copied in as it is run."""
    name = os.path.splitext(os.path.basename(recipe))[0]
    folder = os.path.join(out, f"{name}-{label}")
    os.makedirs(folder, exist_ok=True)
    for old in os.listdir(folder):
        if old.startswith(prefix) and old[len(prefix):len(prefix) + 2].isdigit():
            os.remove(os.path.join(folder, old))
    shutil.copy(recipe, os.path.join(folder, "recipe.py"))
    if os.path.exists(os.path.splitext(recipe)[0] + ".json"):
        shutil.copy(os.path.splitext(recipe)[0] + ".json", os.path.join(folder, "recipe.json"))
    return folder


def _render_one(fn: Callable[..., Any], recipe: str, folder: str, entry: Dict[str, Any], x: np.ndarray, sr: float,
                p: Dict[str, Any], prompt: str, source: Optional[str], say: Callable[[str], None],
                batch: Optional[Dict[str, Any]] = None) -> None:
    """One run into the folder: <entry's name>.wav and .json (its manifest); the entry gets what was made,
    or "error" (the file's code: the other runs go on)."""
    import soundfile
    entry["values"] = p
    started = time.time()
    try:
        y, out_sr, warnings = worker.output(worker.call(fn, recipe, x.copy(), float(sr), p), float(sr))
        y, leveled = worker.master_level(y, out_sr)   # at the output loudness, as Max's results are
        if leveled is not None:
            worker._made["output_level"] = leveled
        if batch is not None and leveled is None:   # off: the variations at the first one's loudness
            y, gain = worker.level_match(y, out_sr, batch, batch.get("reference"))
            if batch.get("option") == 1:
                batch["reference"] = (y, out_sr)
            if gain is not None:
                worker._made["level_matched_db"] = gain
        manifest = dict(worker._made)
        soundfile.write(os.path.join(folder, entry["name"] + ".wav"), y, int(out_sr), subtype="PCM_24")
        with open(os.path.join(folder, entry["name"] + ".json"), "w", encoding="utf-8") as f:
            json.dump({"recipe": os.path.splitext(os.path.basename(recipe))[0], "prompt": prompt, "source": source,
                       **entry, **manifest}, f, indent=1, default=str)
        of = worker._made_of(manifest) or {}
        used = worker.roles_used(manifest)
        entry.update(file=entry["name"] + ".wav", manifest=entry["name"] + ".json", duration_ms=round(len(y) * 1000.0 / out_sr, 2),
                     sounds=of.get("sounds", 0), units=of.get("units", 0), files=of.get("files", 0),
                     **({"materials": used} if used else {}),
                     seconds=round(time.time() - started, 2), **({"warnings": warnings} if warnings else {}))
        say(f"{entry['name']}: {entry['duration_ms'] / 1000:.1f} s, {entry['sounds']} sounds from {entry['units']} units of "
            f"{entry['files']} files, {entry['seconds']} s" + "".join(f"; {w}" for w in warnings))
    except worker.ProcessError as exc:
        entry["error"] = str(exc) + (f" (line {exc.line})" if exc.line else "")
        say(f"{entry['name']}: {entry['error']}")


def _measured(made: List[Dict[str, Any]], folder: str, prompt: str, measure_them: bool,
              corpus: Optional[audio_corpus.Corpus], say: Callable[[str], None]) -> None:
    if measure_them:
        measures = measure(folder, [m["file"] for m in made if "file" in m], prompt, corpus, say)
        for m in made:
            if m.get("file") in measures:
                m["measures"] = measures[m["file"]]


def _write_set(folder: str, result: Dict[str, Any]) -> Dict[str, Any]:
    with open(os.path.join(folder, "set.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1, default=str)
    result["folder"] = folder
    return result


def _check_fixed(params: Dict[str, Any], names) -> None:
    unknown = [k for k in names if k not in params]
    if unknown:   # before anything is written
        raise RecipeError(f"the file declares no parameter {', '.join(unknown)} (it has: {', '.join(params) or 'none'})")


def render(recipe: str, out: str, n: int = 8, seed: int = 0, fixed: Optional[Dict[str, Any]] = None,
           source: Optional[str] = None, sr: float = 48000, measure_them: bool = True,
           corpus: Optional[audio_corpus.Corpus] = None, say: Callable[[str], None] = print,
           pins: Optional[Dict[str, List[int]]] = None, variety: float = 1.0) -> Dict[str, Any]:
    """The file's N variations, a batch of options (variety: how varied their material), into
    <out>/<name>-<seed>; returns set.json's content (and "folder")."""
    recipe = os.path.abspath(recipe)
    fn = worker.load(recipe)
    params = declared(recipe, fn)
    about = recipe_json(recipe)
    apply_scope(recipe, about)
    worker.set_seed({"file": recipe, "seed": about.get("seed", 0)})
    spread = dict(about.get("spread") or {})
    prompt = str(about.get("prompt") or "")
    _check_fixed(params, list(fixed or {}) + list(spread))
    roles = recipe_spec.materials_of(about)
    x, sr = _source(source, sr)
    folder = _folder(recipe, out, str(seed), "v")
    made: List[Dict[str, Any]] = []
    level: Dict[str, Any] = {"options": int(n)}   # the variations at v01's loudness (worker.level_match)
    for i in range(1, int(n) + 1):
        entry: Dict[str, Any] = {"name": f"v{i:02d}", **({"pins": pins} if pins else {})}
        values = values_for(params, spread, fixed or {}, np.random.default_rng([int(seed), i, 77]))
        p = worker.parameters(params, values)
        p["seed"], p["variation"] = int(seed), i
        audio_compose.set_materials(roles, pins)
        audio_compose.set_batch(i, int(n), variety, 1)
        level["option"] = i
        try:
            _render_one(fn, recipe, folder, entry, x, sr, p, prompt, source, say, batch=level)
        finally:
            audio_compose.set_batch()
        made.append(entry)
    result = {"recipe": os.path.splitext(os.path.basename(recipe))[0], "prompt": prompt, "seed": int(seed), "source": source,
              "params": params, "spread": spread, "variety": variety, "variations": made}
    _measured(made, folder, prompt, measure_them, corpus, say)
    if measure_them:
        result["apart"] = _apart(folder, made, corpus, say)
    return _write_set(folder, result)


def _apart(folder: str, made: List[Dict[str, Any]], corpus: Optional[audio_corpus.Corpus],
           say: Callable[[str], None]) -> Optional[Dict[str, Any]]:
    """How far apart the variations' materials and the variations are (worker.apart_of); None: nothing
    to compare (no material roles, no CLAP)."""
    import soundfile
    rendered = [m for m in made if m.get("materials")]
    if len(rendered) < 2:
        return None
    try:
        corpus = corpus or audio_corpus.corpus()
        corpus.clap()
        found = worker.apart_of([(*soundfile.read(os.path.join(folder, m["file"]), dtype="float32", always_2d=True),
                                  m["materials"]) for m in rendered], corpus)
    except Exception as exc:  # noqa: BLE001 — no database or no CLAP: the other measures stay
        say(f"not compared: {str(exc).splitlines()[0][:160] if str(exc) else type(exc).__name__}")
        return None
    found.pop("units", None)
    return found


def render_points(recipe: str, out: str, points: List[Dict[str, Any]], seed: int = 0, label: str = "points",
                  fixed: Optional[Dict[str, Any]] = None, source: Optional[str] = None, sr: float = 48000,
                  measure_them: bool = True, corpus: Optional[audio_corpus.Corpus] = None,
                  say: Callable[[str], None] = print, walked: Optional[str] = None) -> Dict[str, Any]:
    """Points of the recipe's spaces into <out>/<name>-<label>: each point is {"point": {quality: 0..1},
    "pins": {role: [unit ids]}}, rendered with the same seed and variation 1 (the same chances, so
    that only the point changes the sound). `walked`: the quality a walk moves along; the measures
    that follow it are said ("follows" in set.json)."""
    recipe = os.path.abspath(recipe)
    fn = worker.load(recipe)
    params = declared(recipe, fn)
    about = recipe_json(recipe)
    apply_scope(recipe, about)
    worker.set_seed({"file": recipe, "seed": about.get("seed", 0)})
    prompt = str(about.get("prompt") or "")
    qualities = recipe_spec.qualities_of(about, params)
    roles = recipe_spec.materials_of(about)
    _check_fixed(params, list(fixed or {}))
    for pt in points:   # every point checked before anything is written
        recipe_spec.full_point(qualities, pt.get("point"))
        bad = [r for r in (pt.get("pins") or {}) if r not in roles]
        if bad:
            raise RecipeError(f"no material {', '.join(bad)} in the recipe's .json (it has: {', '.join(roles) or 'none'})")
    x, sr = _source(source, sr)
    folder = _folder(recipe, out, label, "p")
    made: List[Dict[str, Any]] = []
    for i, pt in enumerate(points, 1):
        entry: Dict[str, Any] = {"name": f"p{i:02d}", "point": recipe_spec.full_point(qualities, pt.get("point")),
                                 **({"pins": pt["pins"]} if pt.get("pins") else {})}
        values = {**recipe_spec.values_at(qualities, params, pt.get("point")), **(fixed or {})}
        p = worker.parameters(params, values)
        p["seed"], p["variation"] = int(seed), 1
        audio_compose.set_materials(roles, pt.get("pins"))
        _render_one(fn, recipe, folder, entry, x, sr, p, prompt, source, say)
        made.append(entry)
    result = {"recipe": os.path.splitext(os.path.basename(recipe))[0], "prompt": prompt, "seed": int(seed), "source": source,
              "params": params, "qualities": qualities, "materials": roles, "points": made}
    _measured(made, folder, prompt, measure_them, corpus, say)
    if walked and measure_them:
        result["follows"] = follows(made, walked)
    return _write_set(folder, result)


def follows(made: List[Dict[str, Any]], quality: str, least: float = 0.8) -> Dict[str, Dict[str, Any]]:
    """The measures that move with a quality along a walk: {measure: {"rho": rank correlation with the
    position, "from": first value, "to": last}}, the strongest first, |rho| >= least."""
    rows = [m for m in made if "measures" in m]
    if len(rows) < 3:
        return {}
    pos = np.array([m["point"][quality] for m in rows], dtype=float)

    def ranks(v: np.ndarray) -> np.ndarray:
        order = np.argsort(v, kind="stable")
        r = np.empty(len(v))
        r[order] = np.arange(len(v))
        return r

    out: Dict[str, Dict[str, Any]] = {}
    for key in list(MEASURES) + ["prompt_match"]:
        values = [m["measures"].get(key) for m in rows]
        if any(v is None for v in values) or len(set(values)) < 2 or len(set(pos)) < 2:
            continue
        rho = float(np.corrcoef(ranks(pos), ranks(np.array(values, dtype=float)))[0, 1])
        if abs(rho) >= least:
            out[key] = {"rho": round(rho, 2), "from": values[0], "to": values[-1]}
    return dict(sorted(out.items(), key=lambda kv: -abs(kv[1]["rho"])))


def candidates(recipe: str, role: str, out: str, sounds: bool = True,
               say: Callable[[str], None] = print) -> Dict[str, Any]:
    """A material role's candidates, as points of its space, into <out>/<name>-candidates-<role>:
    candidates.json (each unit with its place 0..1 on every channel and its descriptors) and, with
    `sounds`, c01.wav ... the units themselves (nothing rendered: they are the database's sounds)."""
    import soundfile
    recipe = os.path.abspath(recipe)
    about = recipe_json(recipe)
    apply_scope(recipe, about)
    roles = recipe_spec.materials_of(about)
    if role not in roles:
        raise RecipeError(f"no material {role} in the recipe's .json (it has: {', '.join(roles) or 'none'})")
    audio_compose.set_materials(roles)
    columns = {k for c in audio_corpus.corpora(roles[role].get("from")) for k in c.columns}
    show = recipe_spec.show_of(roles[role], columns)
    units = audio_compose.candidates(role, fields=list(show.values()))
    folder = _folder(recipe, out, f"candidates-{role}", "c")
    found = recipe_spec.placed(units, show)
    for i, (u, c) in enumerate(zip(units, found), 1):
        c["name_in_folder"] = f"c{i:02d}.wav" if sounds else None
        if sounds:
            soundfile.write(os.path.join(folder, c["name_in_folder"]), u.samples(48000), 48000, subtype="PCM_24")
    result = {"recipe": os.path.splitext(os.path.basename(recipe))[0], "role": role, "search": roles[role], "show": show,
              "candidates": found}
    with open(os.path.join(folder, "candidates.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1, default=str)
    result["folder"] = folder
    return result


def measure(folder: str, files: List[str], prompt: str = "", corpus: Optional[audio_corpus.Corpus] = None,
            say: Callable[[str], None] = print) -> Dict[str, Dict[str, Any]]:
    """Each file's measures: the database core's descriptors of the whole sound (the same numbers the
    corpus has, so a result can be compared with its material), and its closeness to the prompt."""
    out: Dict[str, Dict[str, Any]] = {name: {} for name in files}
    if not files:
        return out
    if os.path.exists(CHECK):
        with tempfile.TemporaryDirectory(prefix="bachmcp-measure-") as tmp:
            sounds = os.path.join(tmp, "sounds")
            os.makedirs(sounds)
            for name in files:
                os.symlink(os.path.join(os.path.abspath(folder), name), os.path.join(sounds, name))
            db = os.path.join(tmp, "measure.db")
            settings = json.dumps({"levels": ["file"], "tagger": "none", "clap": "none"})
            ran = subprocess.run([CHECK, "db", "build", db, settings, "0", sounds], capture_output=True, text=True)
            if os.path.exists(db):
                con = sqlite3.connect(db)
                con.row_factory = sqlite3.Row
                have = {r[1] for r in con.execute("PRAGMA table_info(units)")}
                keys = [k for k in MEASURES if k in have]
                for r in con.execute(f"SELECT f.name AS name, {', '.join('u.' + k for k in keys)} FROM units u "
                                     "JOIN files f ON f.id = u.file WHERE u.level = 'file'"):
                    out[r["name"]] = {k: (None if r[k] is None else round(float(r[k]), 3)) for k in keys}
                con.close()
            else:
                say(f"not measured: {ran.stdout.strip().splitlines()[-1] if ran.stdout.strip() else ran.stderr.strip()[:200]}")
    else:
        say("not measured: the database core's checker is not built (sources/bachmcp.database/build)")
    if prompt:
        try:
            import soundfile
            corpus = corpus or audio_corpus.corpus()
            words = corpus.text_embedding(prompt)
            for name in files:
                x, sr = soundfile.read(os.path.join(folder, name), dtype="float32", always_2d=True)
                e = corpus.clap().embed(x, sr)
                if e is not None:
                    out[name]["prompt_match"] = round(float(e @ words), 3)
        except Exception as exc:  # noqa: BLE001 — no database or no CLAP: the other measures stay
            say(f"no prompt match: {exc}")
    return out


POINT_KEYS = ("prompt_match", "lufs", "centroid_mean", "flatness_mean", "width", "onset_density", "roughness_mean", "streams")


def _columns(rows: List[List[str]]) -> str:
    widths = [max(len(r[i]) for r in rows if len(r) > i) for i in range(len(rows[0]))]
    return "\n".join("  ".join(c.ljust(widths[i]) if i < len(widths) else c for i, c in enumerate(r)) for r in rows)


def table(result: Dict[str, Any], keys=None) -> str:
    """The renders and their measures; for points, the qualities that differ between them and the
    material each role used."""
    points = "points" in result
    made = result["points" if points else "variations"]
    keys = keys or (POINT_KEYS if points else ("prompt_match", "lufs", "centroid_mean", "width", "streams", "complexity", "pitched", "pitch"))
    moved = [q for q in result.get("qualities", {}) if len({m["point"][q] for m in made}) > 1] if points else []
    roles = list(result.get("materials", {})) if points else []
    rows = [["", "s", *moved, *roles, *([] if points else ["sounds", "units", "files"]), *keys]]
    for m in made:
        if "error" in m:
            rows.append([m["name"], "error: " + m["error"]])
            continue
        measures = m.get("measures", {})
        used = m.get("materials", {})
        rows.append([m["name"], f"{m['duration_ms'] / 1000:.1f}", *[f"{m['point'][q]:g}" for q in moved],
                     *[",".join(str(u) for u in used.get(r, [])) or "-" for r in roles],
                     *([] if points else [str(m["sounds"]), str(m["units"]), str(m["files"])]),
                     *["-" if measures.get(k) is None else f"{measures[k]:g}" for k in keys]])
    text = _columns(rows)
    for key, f in (result.get("follows") or {}).items():
        text += f"\n{key} follows it: rho {f['rho']:+.2f}, {f['from']:g} -> {f['to']:g}"
    if points and "follows" in result and not result["follows"]:
        text += "\nno measure follows the walk (|rho| >= 0.8): the quality may not be audible in the numbers"
    apart = result.get("apart")
    if apart and "kept" in apart:
        text += (f"\nmaterials {apart['materials']:.2f} apart, results {apart['results']:.2f} apart: "
                 f"{apart['kept']:.0%} of the difference kept (variety {result.get('variety', 1):g})")
    elif apart:
        text += f"\nnot compared: {apart.get('skipped', '')}"
    return text


def candidates_table(result: Dict[str, Any]) -> str:
    show = result["show"]
    rows = [["", "unit", "name", "ms", "similarity", *[f"{ch}:{key}" for ch, key in show.items()]]]
    for i, c in enumerate(result["candidates"], 1):
        rows.append([f"c{i:02d}", str(c["unit"]), c["name"][:32], f"{c['start_ms']}-{c['end_ms']}",
                     "-" if c["similarity"] is None else f"{c['similarity']:.3f}",
                     *["-" if c["values"].get(key) is None else f"{c['values'][key]:g}" for key in show.values()]])
    return _columns(rows)


def _positions(text: str) -> Dict[str, float]:
    """"distance=0.2,weight=0.9" -> {"distance": 0.2, "weight": 0.9}"""
    out: Dict[str, float] = {}
    for item in filter(None, (t.strip() for t in text.split(","))):
        key, _, value = item.partition("=")
        try:
            out[key.strip()] = float(value)
        except ValueError:
            raise RecipeError(f"{item}: quality=position, a number from 0 to 1") from None
    return out


def _walk(text: str) -> tuple:
    """"distance=0:1:5" -> ("distance", [0, 0.25, 0.5, 0.75, 1])"""
    key, _, spec = text.partition("=")
    try:
        a, b, steps = spec.split(":")
        return key.strip(), [round(float(v), 4) for v in np.linspace(float(a), float(b), int(steps))]
    except ValueError:
        raise RecipeError(f"--walk {text}: quality=from:to:steps, as distance=0:1:5") from None


def _pins(items: List[str]) -> Dict[str, List[Any]]:
    """["hit=123", "rain=4,freesound:5"] -> {"hit": [123], "rain": [4, "freesound:5"]}"""
    out: Dict[str, List[Any]] = {}
    for item in items:
        role, _, ids = item.partition("=")
        try:
            out[role.strip()] = [audio_compose.unit_key(i) for i in ids.split(",") if i.strip()]
        except ValueError:
            raise RecipeError(f"--pin {item}: role=unit key[,unit key...] (12, freesound:12)") from None
    return out


def plan_points(recipe: str, at: Dict[str, float], explicit: List[Dict[str, float]], walk: Optional[tuple],
                swap: Optional[tuple], pins: Dict[str, List[int]], seed: int = 0) -> List[Dict[str, Any]]:
    """The points a command asks for: the explicit ones and the walk's (none: the starting point), each
    over `at`; with a swap (role, k), each point k times with k units of the role (the role's search,
    in an order drawn from the seed)."""
    base = [dict(at, **pt) for pt in explicit]
    if walk:
        base += [dict(at, **{walk[0]: v}) for v in walk[1]]
    if not base:
        base = [dict(at)]
    if not swap:
        return [{"point": pt, "pins": dict(pins)} for pt in base]
    role, k = swap
    about = recipe_json(os.path.abspath(recipe))
    apply_scope(recipe, about)
    roles = recipe_spec.materials_of(about)
    if role not in roles:
        raise RecipeError(f"no material {role} in the recipe's .json (it has: {', '.join(roles) or 'none'})")
    audio_compose.set_materials(roles)
    found = audio_compose.candidates(role)
    order = np.random.default_rng([int(seed), 91]).permutation(len(found))[:int(k)]
    if not len(order):
        raise RecipeError(f"the material {role} found nothing to swap")
    return [{"point": pt, "pins": {**pins, role: [found[i].key]}} for pt in base for i in order]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Render a recipe: variations, or points of its spaces (see the docstring).")
    parser.add_argument("recipe")
    parser.add_argument("--db", default="")
    parser.add_argument("--n", type=int, default=8)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--source", default=None)
    parser.add_argument("--out", default=os.path.join(REPO, "playground", "renders"))
    parser.add_argument("--set", action="append", default=[], metavar="name=value")
    parser.add_argument("--no-measure", action="store_true")
    parser.add_argument("--variety", type=float, default=1.0, metavar="0..1")
    parser.add_argument("--point", action="append", default=[], metavar="quality=pos,...")
    parser.add_argument("--at", default="", metavar="quality=pos,...")
    parser.add_argument("--walk", default="", metavar="quality=from:to:steps")
    parser.add_argument("--swap", default="", metavar="role=k")
    parser.add_argument("--pin", action="append", default=[], metavar="role=unit[,unit...]")
    parser.add_argument("--candidates", default="", metavar="role")
    parser.add_argument("--label", default="")
    args = parser.parse_args(argv)
    if args.db:
        os.environ["BACHMCP_DATABASE"] = os.path.abspath(args.db)   # what audio_corpus.corpus() opens
    fixed: Dict[str, Any] = {}
    for item in args.set:
        key, _, value = item.partition("=")
        try:
            fixed[key] = json.loads(value)
        except ValueError:
            fixed[key] = value
    try:
        if args.candidates:
            result = candidates(args.recipe, args.candidates, args.out)
            print(candidates_table(result))
            print(f"\n{result['folder']}")
            return 0 if result["candidates"] else 1
        pins = _pins(args.pin)
        if args.point or args.walk or args.swap or args.at:
            walk = _walk(args.walk) if args.walk else None
            swap = None
            if args.swap:
                role, _, k = args.swap.partition("=")
                swap = (role.strip(), int(k or 3))
            label = args.label or "-".join(filter(None, ["walk-" + walk[0] if walk else "", "swap-" + swap[0] if swap else ""])) or "points"
            points = plan_points(args.recipe, _positions(args.at), [_positions(p) for p in args.point], walk, swap, pins, args.seed)
            result = render_points(args.recipe, args.out, points, args.seed, label, fixed, args.source,
                                   measure_them=not args.no_measure, walked=walk[0] if walk and not swap else None)
        else:
            result = render(args.recipe, args.out, args.n, args.seed, fixed, args.source, measure_them=not args.no_measure, pins=pins,
                            variety=args.variety)
    except (RecipeError, recipe_spec.SpecError, worker.ProcessError, audio_corpus.CorpusError) as exc:
        print(f"error: {exc}")
        return 1
    print()
    print(table(result))
    print(f"\n{result['folder']}")
    return 0 if any("file" in m for m in result.get("points", result.get("variations", []))) else 1


__all__ = ["render", "render_points", "apply_scope", "candidates", "plan_points", "follows", "measure", "declared", "values_for", "table",
           "candidates_table", "RecipeError", "MEASURES"]


if __name__ == "__main__":
    sys.exit(main())
