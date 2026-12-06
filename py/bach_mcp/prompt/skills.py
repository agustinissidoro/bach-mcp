"""
skills.py
---------
The skill built from the playground's own files, chosen from Max. Everything the model
reads lives in <playground>/context:

    <playground>/context/skills/<name>.md            one skill: anything the model should know
    <playground>/context/docs/<folder>/.../<name>.md reference docs, added to a message that names them (docs.py)
    <playground>/context/profiles/<name>.json        {"skills": ["core-algorithmic", ...], "docs": ["instruments", ...]}
    <playground>/context/.compiled.md                what was built, rewritten at each build
    <playground>/context/.compiled/<instance>.md     the same, for an instance with its own choice
    <playground>/context/.copied.json                the copies of the package's files (tools/playground.py)

Every folder is recursive: a skill or a profile may sit in a subfolder, and is named either
by its path inside its folder ("extras/noteheads") or by its name alone when only one file
has it ("noteheads"). A profile's "docs" lists folders (or files) of context/docs: a doc
is read only if it is inside one of them. A profile without "docs" reads none.

The patch chooses with two hub commands (chat/hub.py): `set_profile <name>` and
`set_skills <name> ...`, for every instance, or `<instance> set_profile ...` for one,
which then reads only what it chose. The skill is the profile's skills in their order, then the
extra skills; a skill named twice is used once, where it first comes. With neither,
nothing is built (SkillError) and the model reads the built-in skill.

A file says which objects its parts are for with markers that open and close
(`<!-- score --> ... <!-- /score -->`, skill.py); a file with none is for every object.
What a file leaves open is closed at its end (the closing markers are written in):
a part never runs into the next file. The markers stay, and are applied for each
instance as before.

.compiled.md starts with a comment saying what it was built from, which the model
never reads (read_compiled drops it). Tokens are estimated (4 characters a token).
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from .skill import closed

CONTEXT = "context"                                   # everything the model reads, in the playground
SKILLS = os.path.join(CONTEXT, "skills")
DOCS = os.path.join(CONTEXT, "docs")
PROFILES = os.path.join(CONTEXT, "profiles")
COMPILED = os.path.join(CONTEXT, ".compiled.md")
INSTANCE_COMPILED = os.path.join(CONTEXT, ".compiled")
COPIED = os.path.join(CONTEXT, ".copied.json")        # {path inside context: sha256 of the copy as it was made}
_HEADER = re.compile(r"\A<!-- compiled\b.*?-->\n*", re.S)


class SkillError(ValueError):
    """The skill cannot be built: nothing chosen, a missing file, a profile that is not a list of skills."""


@dataclass
class Compiled:
    text: str                                   # the skill, with its markers, without the header
    used: List[Tuple[str, int]] = field(default_factory=list)  # (skill, estimated tokens), in order
    warnings: List[str] = field(default_factory=list)
    docs: Optional[List[str]] = None  # the profile's doc folders; None: no profile chosen

    @property
    def tokens(self) -> int:
        return sum(tokens for _, tokens in self.used)


def estimate_tokens(text: str) -> int:
    return (len(text) + 3) // 4


def _name(name: str, suffix: str) -> str:
    """A skill or profile name as written: with or without its suffix, a path inside its folder
    allowed ("extras/noteheads"), never one that leaves it."""
    name = name.strip().replace("\\", "/").strip("/")
    if name.endswith(suffix):
        name = name[:-len(suffix)]
    parts = name.split("/")
    if not name or any(not p or p.startswith(".") for p in parts):
        raise SkillError(f"{name or '(empty)'} is not a name: write it as in the folder")
    return name


def find_file(folder: str, name: str, suffix: str) -> Optional[str]:
    """<folder>/<name><suffix>, or else the one file of that name in a subfolder (recursive).
    None if there is none; SkillError if several subfolders have it."""
    direct = os.path.join(folder, *name.split("/")) + suffix
    if os.path.isfile(direct) or "/" in name:
        return direct if os.path.isfile(direct) else None
    found = []
    for here, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        if name + suffix in files:
            found.append(os.path.join(here, name + suffix))
    if len(found) > 1:
        rel = [os.path.relpath(f, folder) for f in found]
        raise SkillError(f"{name} is in several folders ({', '.join(rel)}): name it with its folder")
    return found[0] if found else None


def _read_profile(playground: str, profile: str) -> dict:
    name = _name(profile, ".json")
    folder = os.path.join(playground, PROFILES)
    path = find_file(folder, name, ".json")
    if path is None:
        raise SkillError(f"no profile {name}: no {os.path.join(folder, name + '.json')}")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as exc:
        raise SkillError(f"profile {name}: cannot read {path} ({exc})") from None
    skills = data.get("skills") if isinstance(data, dict) else None
    if not isinstance(skills, list) or not all(isinstance(s, str) for s in skills):
        raise SkillError(f'profile {name}: expected {{"skills": ["core-algorithmic", ...]}} in {path}')
    docs = data.get("docs", [])
    if not isinstance(docs, list) or not all(isinstance(d, str) for d in docs):
        raise SkillError(f'profile {name}: "docs" is a list of folders of context/docs, like ["instruments"], in {path}')
    return {"skills": skills, "docs": docs}


def read_profile(playground: str, profile: str) -> List[str]:
    """The skills a profile lists, as written in context/profiles/<profile>.json."""
    return _read_profile(playground, profile)["skills"]


def read_profile_docs(playground: str, profile: str) -> List[str]:
    """The doc folders a profile lets its instances read (context/docs/<folder>); [] when it names none."""
    return _read_profile(playground, profile)["docs"]


def compile_skill(playground: str, profile: str = "", skills: List[str] = ()) -> Compiled:
    """The skill of the profile and then the extra skills, and what went into it."""
    if not profile and not skills:
        raise SkillError("no skills chosen: set_profile <name> or set_skills <name> ...")
    names: List[str] = []
    warnings: List[str] = []
    for raw in [*(read_profile(playground, profile) if profile else []), *skills]:
        name = _name(raw, ".md")
        if name in names:
            warnings.append(f"skill {name} is chosen twice: used once")
        else:
            names.append(name)
    if not any(name.split("/")[-1].startswith("core") for name in names):
        warnings.append("no core skill (core-...): the model may not know how to use the tools")
    parts: List[str] = []
    used: List[Tuple[str, int]] = []
    folder = os.path.join(playground, SKILLS)
    read: List[str] = []  # the files read: one named two ways ("noteheads", "extras/noteheads") is used once
    for name in names:
        path = find_file(folder, name, ".md")
        if path is None:
            raise SkillError(f"no skill {name}: no {os.path.join(folder, name + '.md')}")
        if os.path.realpath(path) in read:
            warnings.append(f"skill {name} is chosen twice: used once")
            continue
        read.append(os.path.realpath(path))
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read().strip()
        except OSError as exc:
            raise SkillError(f"skill {name}: cannot read {path} ({exc.strerror})") from None
        parts.append(closed(text))
        used.append((name, estimate_tokens(text)))
    docs = read_profile_docs(playground, profile) if profile else None
    return Compiled("\n".join(parts), used, warnings, docs)


def header(compiled: Compiled, profile: str = "", skills: List[str] = ()) -> str:
    rows = [f"    {name:<24} ~{tokens:,} tokens" for name, tokens in compiled.used]
    chosen = [f"profile: {profile}"] if profile else []
    chosen += [f"skills: {' '.join(skills)}"] if skills else []
    return ("<!-- compiled: what the model reads, built from context/skills (rewritten at each build).\n"
            f"    {'; '.join(chosen)}\n" + "\n".join(rows) +
            f"\n    total ~{compiled.tokens:,} tokens (before the parts for each instance type are taken)\n-->\n\n")


def compiled_path(playground: str, instance: str = "") -> str:
    """context/.compiled.md, or context/.compiled/<instance>.md for an instance's own choice."""
    if not instance:
        return os.path.join(playground, COMPILED)
    return os.path.join(playground, INSTANCE_COMPILED, instance + ".md")


def write_compiled(playground: str, compiled: Compiled, profile: str = "", skills: List[str] = (),
                   instance: str = "") -> str:
    """Write the compiled file; returns its path."""
    path = compiled_path(playground, instance)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(header(compiled, profile, skills) + compiled.text)
    return path


def read_compiled(playground: str, instance: str = "") -> str:
    """The compiled file as the model reads it: without its header."""
    with open(compiled_path(playground, instance), encoding="utf-8") as f:
        return _HEADER.sub("", f.read(), count=1)


def remove_compiled(playground: str, instance: str) -> None:
    """An instance back to the shared choice: its compiled file goes (and the folder, once empty)."""
    path = compiled_path(playground, instance)
    if os.path.exists(path):
        os.remove(path)
    folder = os.path.dirname(path)
    if os.path.isdir(folder) and not os.listdir(folder):
        os.rmdir(folder)


def build(playground: str, profile: str = "", skills: List[str] = (), instance: str = "") -> Compiled:
    """Compile, write the compiled file and read it back: the text is what the file says."""
    compiled = compile_skill(playground, profile, skills)
    write_compiled(playground, compiled, profile, skills, instance)
    compiled.text = read_compiled(playground, instance)
    return compiled


__all__ = ["CONTEXT", "SKILLS", "DOCS", "PROFILES", "COPIED", "find_file", "read_profile_docs", "COMPILED", "INSTANCE_COMPILED", "SkillError", "Compiled", "estimate_tokens",
           "read_profile", "compiled_path", "remove_compiled",
           "compile_skill", "header", "write_compiled", "read_compiled", "build"]
