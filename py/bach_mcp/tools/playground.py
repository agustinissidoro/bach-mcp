"""
playground.py
-------------
The playground: the folder where everything a model makes is kept, set by the
patch with `set_playground <path>`. It always has these folders:

    <path>/algorithms         <name>.js
    <path>/scores             <name>.json, each roll's score (bachjson-complete)
    <path>/prompts            <name>.jsonl, the conversation of each instance
    <path>/gen
    <path>/recipes            <name>.py and <name>.json, the code of each buffer instance
    <path>/databases          <name>.db, the sound databases a buffer instance names (database <name>)
    <path>/extensions         <name>.py (or <name>/extension.py), the user's extensions: found when the
                              server starts (audio_processing/extensions.py), nothing to plug
    <path>/context            everything the model reads (prompt/skills.py):
    <path>/context/skills     <name>.md, the skill files the model's skill is built from
    <path>/context/docs       reference docs, in folders (prompt/docs.py)
    <path>/context/profiles   <name>.json, the skills and the doc folders of each profile

Every folder of context is recursive: skills, docs and profiles may sit in subfolders.

and these files, made when missing:

    <path>/context/skills/core-algorithmic.md    a copy of the package's skill (prompt/BACH_SKILL.md)
    <path>/context/skills/core-electronic.md     a copy of the sound skill (prompt/GEN_SKILL.md): gen~,
                                                 for synth and fx instances
    <path>/context/skills/core-sound-design.md   a copy of the buffer skill (prompt/BUFFER_SKILL.md)
    <path>/context/skills/quantizer.md           a copy of the quantizer skill (prompt/QUANTIZER_SKILL.md):
                                                 markers with a role, the measures bach.quantize reads.
                                                 An extra skill: in no profile until the user adds it
    <path>/context/docs/...                      a copy of each of the package's docs (prompt/docs/...)
    <path>/context/profiles/minimal-algorithmic-composer.json  {"skills": ["core-algorithmic"], "docs": ["instruments"]}
    <path>/context/profiles/minimal-electronic-composer.json   {"skills": ["core-electronic"], "docs": []}
    <path>/context/profiles/minimal-sound-designer.json        {"skills": ["core-sound-design"], "docs": []}
    <path>/extensions/_template.py               a copy of the package's extension template
                                                 (py/bach_mcp/extensions/_template.py): a working extension
                                                 to copy under another name (a name with _ is never used)

A copy of a package file stays in step with the package as long as the user has not
edited it: <path>/context/.copied.json keeps a hash of each copy as it was made (by its
path inside context), and a copy that still has that hash is replaced when the package's
file changes. An edited copy is the user's and is never touched; deleting it brings back
the package's. A copy made before .copied.json existed is recorded once it equals the
package's. Profiles are made only when missing; a minimal-algorithmic-composer.json that is
still the old default ({"skills": ["core-algorithmic"]}) gets its "docs".

A playground of the old layout (<path>/skills, <path>/skills/profiles) is moved into
context once: each file goes where it belongs unless one is already there (then it stays
where it was), .copied.json is carried over, and the old .compiled files are dropped
(they are rebuilt).

Whatever is missing is made, the folder itself included (as the patch's
bachmcp.server.playground.js does, with the same rules). Max may send the path as
"Macintosh HD:/Users/...": the volume is dropped.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from typing import List, Tuple

from ..prompt.docs import DOCS_DIR, doc_paths
from ..prompt.skill import BUFFER_SKILL_PATH, GEN_SKILL_PATH, QUANTIZER_SKILL_PATH, SKILL_PATH
from ..prompt.skills import CONTEXT, COPIED, DOCS, PROFILES, SKILLS

EXTENSIONS = "extensions"
FOLDERS = ("algorithms", "scores", "prompts", "gen", "recipes", "databases", EXTENSIONS, CONTEXT, SKILLS, DOCS, PROFILES)
EXTENSION_TEMPLATE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "extensions", "_template.py"))
EXTENSION_TEMPLATE = os.path.join(EXTENSIONS, "_template.py")
CORE = os.path.join(SKILLS, "core-algorithmic.md")
GEN_CORE = os.path.join(SKILLS, "core-electronic.md")
QUANTIZER = os.path.join(SKILLS, "quantizer.md")
BUFFER_CORE = os.path.join(SKILLS, "core-sound-design.md")
PROFILE = os.path.join(PROFILES, "minimal-algorithmic-composer.json")
PROFILE_SKILLS = {"skills": ["core-algorithmic"], "docs": ["instruments"]}
GEN_PROFILE = os.path.join(PROFILES, "minimal-electronic-composer.json")
GEN_PROFILE_SKILLS = {"skills": ["core-electronic"], "docs": []}
BUFFER_PROFILE = os.path.join(PROFILES, "minimal-sound-designer.json")
BUFFER_PROFILE_SKILLS = {"skills": ["core-sound-design"], "docs": []}
# The old default of minimal-algorithmic-composer.json, from before profiles named docs: brought up to date.
OLD_DEFAULTS = {PROFILE: {"skills": ["core-algorithmic"]}}
OLD_SKILLS = "skills"  # the old layout: <path>/skills, <path>/skills/profiles

_MAX_VOLUME = re.compile(r"^[^/:]+:(/.*)$")


def local_path(path: str) -> str:
    """A path as Max or a person writes it, as this machine reads it: absolute, without a Max volume."""
    m = _MAX_VOLUME.match(path.strip())
    return os.path.abspath(os.path.expanduser(m.group(1) if m else path.strip()))


def copies() -> List[Tuple[str, str]]:
    """(the package's file, its copy inside the playground): the core skills, the extension template, then
    every doc. Each is recorded in context/.copied.json by its path from context (the template's
    "../extensions/_template.py")."""
    out = [(SKILL_PATH, CORE), (GEN_SKILL_PATH, GEN_CORE), (QUANTIZER_SKILL_PATH, QUANTIZER),
           (BUFFER_SKILL_PATH, BUFFER_CORE), (EXTENSION_TEMPLATE_PATH, EXTENSION_TEMPLATE)]
    out += [(path, os.path.join(DOCS, *key.split("/")) + ".md") for key, path in doc_paths(DOCS_DIR)]
    return out


def prepare(path: str) -> str:
    """Make sure the playground and its folders are there; return its absolute path.
    Raises ValueError with what is wrong (no path, a file in the way, no permission)."""
    if not path.strip():
        raise ValueError("set_playground needs a folder")
    root = local_path(path)
    for folder in (root, *(os.path.join(root, name) for name in FOLDERS)):
        if os.path.exists(folder) and not os.path.isdir(folder):
            raise ValueError(f"{folder} is a file, not a folder")
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError as exc:
            raise ValueError(f"cannot make {folder}: {exc.strerror}") from None
    try:
        _move_old_layout(root)
    except OSError as exc:
        raise ValueError(f"cannot move {os.path.join(root, OLD_SKILLS)} into {os.path.join(root, CONTEXT)}: "
                         f"{exc.strerror}") from None
    _copy_files(root)
    for file, content in ((PROFILE, PROFILE_SKILLS), (GEN_PROFILE, GEN_PROFILE_SKILLS),
                          (BUFFER_PROFILE, BUFFER_PROFILE_SKILLS)):
        profile = os.path.join(root, file)
        if os.path.exists(profile) and not _is_old_default(profile, OLD_DEFAULTS.get(file)):
            continue
        try:
            with open(profile, "w", encoding="utf-8") as f:
                f.write(json.dumps(content, indent=2) + "\n")
        except OSError as exc:
            raise ValueError(f"cannot write {profile}: {exc.strerror}") from None
    return root


def _is_old_default(path: str, old) -> bool:
    if old is None:
        return False
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f) == old
    except (OSError, ValueError):
        return False


def _read_record(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            record = json.load(f)
        return record if isinstance(record, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_record(path: str, record: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(record, indent=2, sort_keys=True) + "\n")


def _move_old_layout(root: str) -> None:
    """<root>/skills (old layout) into <root>/context: skills to context/skills, skills/profiles to
    context/profiles, the record carried over, the .compiled files dropped. A file whose place is
    taken stays where it was; the old folders go once empty."""
    old = os.path.join(root, OLD_SKILLS)
    if not os.path.isdir(old):
        return
    old_record = _read_record(os.path.join(old, ".copied.json"))
    if old_record:
        record_path = os.path.join(root, COPIED)
        record = _read_record(record_path)
        for name, sha in old_record.items():  # keyed by file name, now by the path inside context
            record.setdefault(f"skills/{name}", sha)
        _write_record(record_path, record)
    for dropped in (".copied.json", ".compiled.md"):
        if os.path.isfile(os.path.join(old, dropped)):
            os.remove(os.path.join(old, dropped))
    if os.path.isdir(os.path.join(old, ".compiled")):
        shutil.rmtree(os.path.join(old, ".compiled"))
    for source, target in ((os.path.join(old, "profiles"), os.path.join(root, PROFILES)), (old, os.path.join(root, SKILLS))):
        if not os.path.isdir(source):
            continue
        for name in sorted(os.listdir(source)):
            if source == old and name == "profiles":
                continue
            if name == ".DS_Store":
                os.remove(os.path.join(source, name))
                continue
            if not os.path.exists(os.path.join(target, name)):
                shutil.move(os.path.join(source, name), os.path.join(target, name))
        if not os.listdir(source):
            os.rmdir(source)
    if os.path.isdir(old) and not os.listdir(old):
        os.rmdir(old)


def _sha256(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _copy_files(root: str) -> None:
    """Copy each package file (skill or doc) that is missing, or that changed while its copy was not edited."""
    record_path = os.path.join(root, COPIED)
    record = _read_record(record_path)
    before = dict(record)
    for source, copy in copies():
        target = os.path.join(root, copy)
        key = os.path.relpath(copy, CONTEXT).replace(os.sep, "/")  # "skills/core-algorithmic.md", "docs/..."
        shipped = _sha256(source)
        if os.path.exists(target):
            current = _sha256(target)
            if current == shipped:
                record[key] = shipped  # in step (also a copy made before the record existed)
                continue
            if record.get(key) != current:
                continue  # edited by the user, or of unknown origin: theirs
        try:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copyfile(source, target)
        except OSError as exc:
            raise ValueError(f"cannot copy {source} to {target}: {exc.strerror}") from None
        record[key] = shipped
    if record != before:
        try:
            _write_record(record_path, record)
        except OSError as exc:
            raise ValueError(f"cannot write {record_path}: {exc.strerror}") from None


__all__ = ["FOLDERS", "EXTENSIONS", "EXTENSION_TEMPLATE", "CORE", "COPIED", "PROFILE", "GEN_CORE", "GEN_PROFILE", "BUFFER_PROFILE", "QUANTIZER",
           "BUFFER_CORE", "copies", "local_path", "prepare"]
