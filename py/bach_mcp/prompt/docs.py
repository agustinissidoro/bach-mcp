"""
docs.py
-------
Adds reference docs to the conversation, with no tool call.

The docs are markdown files with front matter (`aliases`), in folders as deep as wanted:

    py/bach_mcp/prompt/docs/instruments/strings/violin.md     the package's
    <playground>/context/docs/instruments/strings/violin.md   the copy an instance reads (tools/playground.py)

A doc's key is its path without .md ("instruments/strings/violin"). A `_family.md` in a
folder goes with every doc under it: a doc comes after the `_family.md` of each folder
above it, the outermost first.

Which docs an instance may read is its profile's choice (prompt/skills.py): the profile's
"docs" lists folders (or files) of context/docs, and only docs inside them are searched.
With no profile the package's docs are used, and only for the modes that write notes
(DOC_MODES): a buffer or a gen~ instance gets none.

Each user message is searched for the names of the docs (the `aliases` of each file).
Every file it names, with its family files, is appended to that message as a reference
block. The block is a pure function of the conversation: the same messages always give
the same blocks, so the prompt prefix stays identical between requests and the model
server can reuse its cache. A file is added only once, at its first mention.

Matching is by keyword: case-insensitive whole words, the longest alias first,
so "alto flute" finds the alto flute and not also the flute.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

DOCS_DIR = os.path.join(os.path.dirname(__file__), "docs")
DOC_MODES = ("score", "algo")  # with no profile, the package's docs are only for these modes
FAMILY = "_family"
_HEADER = "Reference for this request (every pitch is sounding pitch, in midicents):"


@dataclass(frozen=True)
class Doc:
    key: str           # "instruments/strings/cello"
    family: str        # the folder it is in: "instruments/strings"
    aliases: Tuple[str, ...]
    text: str          # what the model sees: the body without front matter or the clefs line


def _parse(path: str, key: str) -> Doc:
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
    if not m:
        raise ValueError(f"{path}: no front matter")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    aliases = tuple(a.strip().lower() for a in meta.get("aliases", "").strip("[]").split(",") if a.strip())
    # bach.roll has one clef per voice and the translator picks it: the line is for the code only.
    body = re.sub(r"^clefs:.*\n", "", m.group(2), flags=re.M).strip()
    return Doc(key=key, family=key.rpartition("/")[0], aliases=aliases, text=body)


def doc_paths(docs_dir: str) -> List[Tuple[str, str]]:
    """(key, path) of every doc under docs_dir, at any depth: .md files, not README.md, not hidden."""
    out: List[Tuple[str, str]] = []
    for here, dirs, files in os.walk(docs_dir):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in sorted(files):
            if name.endswith(".md") and not name.startswith(".") and name.lower() != "readme.md":
                path = os.path.join(here, name)
                out.append((os.path.relpath(path, docs_dir)[:-3].replace(os.sep, "/"), path))
    return out


def _inside(key: str, allowed: Sequence[str]) -> bool:
    for entry in allowed:
        entry = entry.strip().replace("\\", "/").strip("/")
        if entry.endswith(".md"):
            entry = entry[:-3]
        if entry in ("", "*") or key == entry or key.startswith(entry + "/"):
            return True
    return False


class DocLibrary:
    """A docs folder (recursive), indexed by alias.

    allowed: the folders (or files) of docs_dir that may be read, as a profile lists them;
    None: all. A file without front matter is skipped (its path in `skipped`)."""

    def __init__(self, docs_dir: str = DOCS_DIR, allowed: Optional[Sequence[str]] = None) -> None:
        self.docs_dir = docs_dir
        self.docs: Dict[str, Doc] = {}
        self.skipped: List[str] = []
        for key, path in doc_paths(docs_dir):
            try:
                self.docs[key] = _parse(path, key)
            except (OSError, ValueError, UnicodeDecodeError):
                self.skipped.append(path)
        searched = [d for d in self.docs.values() if allowed is None or _inside(d.key, allowed)]
        by_alias = {a: doc for doc in searched for a in doc.aliases}
        # Longest first, so a longer name claims its words before a shorter one can.
        self._aliases = sorted(by_alias.items(), key=lambda item: -len(item[0]))
        self._patterns = [(re.compile(rf"(?<![\w]){re.escape(a)}(?![\w])", re.I), doc) for a, doc in self._aliases]

    def families(self, doc: Doc) -> List[Doc]:
        """The _family docs of the folders above `doc`, the outermost first (not doc itself)."""
        parts = doc.key.split("/")[:-1]
        out = []
        for i in range(1, len(parts) + 1):
            family = self.docs.get("/".join(parts[:i] + [FAMILY]))
            if family is not None and family.key != doc.key:
                out.append(family)
        return out

    def family_doc(self, family: str) -> Optional[Doc]:
        return self.docs.get(f"{family}/{FAMILY}")

    def find(self, text: str) -> List[Doc]:
        """The docs named in `text`, each preceded by its families, in order of first mention."""
        claimed = [False] * len(text)
        hits: List[Tuple[int, Doc]] = []
        for pattern, doc in self._patterns:
            for m in pattern.finditer(text):
                if any(claimed[m.start():m.end()]):
                    continue
                claimed[m.start():m.end()] = [True] * (m.end() - m.start())
                hits.append((m.start(), doc))
        found: List[Doc] = []
        for _, doc in sorted(hits, key=lambda h: h[0]):
            for d in (*self.families(doc), doc):
                if d not in found:
                    found.append(d)
        return found

    def block(self, docs: Iterable[Doc]) -> str:
        parts = [doc.text for doc in docs]
        return "\n\n".join([_HEADER] + parts) if parts else ""

    def augment(self, messages: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[str]]:
        """Return a copy of OpenAI-style `messages` with references appended to the user messages.

        Also returns the keys added to the LAST user message, for logging.
        """
        seen: Set[str] = set()
        out: List[Dict[str, Any]] = []
        last_added: List[str] = []
        for msg in messages:
            if msg.get("role") != "user":
                out.append(msg)
                continue
            text, _, previous = message_text(msg).partition(_HEADER)
            if previous:
                # Already augmented (augment_text, as the conversations do it): keep it as it is.
                seen.update(d.key for d in self.find(text))
                out.append(msg)
                last_added = []
                continue
            new = [d for d in self.find(text) if d.key not in seen]
            seen.update(d.key for d in new)
            last_added = [d.key for d in new]
            out.append(with_text_appended(msg, self.block(new)) if new else msg)
        return out, last_added

    def seen_in(self, texts: Iterable[str]) -> Set[str]:
        """The docs a conversation already got, from the messages as the user typed them:
        augment_text found them in the same texts."""
        seen: Set[str] = set()
        for text in texts:
            seen.update(d.key for d in self.find(text))
        return seen

    def augment_text(self, text: str, seen: Set[str]) -> Tuple[str, List[str]]:
        """Append the references for `text` that are not in `seen` (which is updated)."""
        new = [d for d in self.find(text) if d.key not in seen]
        seen.update(d.key for d in new)
        return (f"{text}\n\n{self.block(new)}" if new else text), [d.key for d in new]


def message_text(msg: Dict[str, Any]) -> str:
    content = msg.get("content")
    if isinstance(content, list):
        return "\n".join(str(p.get("text", "")) for p in content if isinstance(p, dict) and p.get("type") == "text")
    return str(content or "")


def with_text_appended(msg: Dict[str, Any], extra: str) -> Dict[str, Any]:
    content = msg.get("content")
    if isinstance(content, list):
        return {**msg, "content": [*content, {"type": "text", "text": extra}]}
    return {**msg, "content": f"{content or ''}\n\n{extra}"}


__all__ = ["DocLibrary", "Doc", "DOCS_DIR", "DOC_MODES", "doc_paths"]
