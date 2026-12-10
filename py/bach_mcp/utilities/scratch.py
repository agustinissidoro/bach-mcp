"""
scratch.py
----------
Where files that only live while something runs go: outside the playground, in
~/Library/Caches/bach-mcp/<one folder per playground folder>. The hub and Max's runner
are separate processes and both find it from the folder they work for. There:

    <id>/<name>.draft.py  a recipe being listened to (one subfolder per send), with <name>.draft.home beside it:
                        the folder it is for (final: where its .json and manifest are)
    .<name>.listen*.json   the listen test's request and answers
    <name>.shared.pkl   what one worker of an explored run hands the others

Each is removed when its use is over, and the folder with the last one.
"""

from __future__ import annotations

import hashlib
import os

ROOT = os.path.expanduser("~/Library/Caches/bach-mcp")
DRAFT = ".draft.py"
HOME = ".draft.home"


def folder(of: str) -> str:
    """The scratch folder for the files of the folder `of` (not made here)."""
    return os.path.join(ROOT, hashlib.sha1(os.path.realpath(of).encode("utf-8")).hexdigest()[:16])


def draft(final: str, send: str = "") -> str:
    """Where the draft of the recipe `final` (<recipes>/<name>.py) is written; its folder is made. send: the
    send's own id, a subfolder of its own (<id>/<name>.draft.py): a second send while the first still runs
    never overwrites the file the first one's workers load, nor drops it (2026-12-08: KeyError 'steps')."""
    home, base = os.path.split(os.path.abspath(final))
    stem = os.path.splitext(base)[0]
    there = os.path.join(folder(home), send) if send else folder(home)
    os.makedirs(there, exist_ok=True)
    with open(os.path.join(there, stem + HOME), "w", encoding="utf-8") as f:
        f.write(home)
    return os.path.join(there, stem + DRAFT)


def final(path: str) -> str:
    """The recipe a draft is of; any other file is itself."""
    path = os.path.abspath(path)
    if path.endswith(DRAFT):
        try:
            with open(path[:-len(DRAFT)] + HOME, encoding="utf-8") as f:
                return os.path.join(f.read(), os.path.basename(path)[:-len(DRAFT)] + ".py")
        except OSError:
            pass
    return path


def drop(*paths: str) -> None:
    """Remove scratch files (a draft with its .home), and their folder when nothing is left in it."""
    for path in paths:
        for each in (path, path[:-len(DRAFT)] + HOME) if path.endswith(DRAFT) else (path,):
            try:
                os.remove(each)
            except OSError:
                pass
        here = os.path.dirname(path)
        for _ in range(2 if path.endswith(DRAFT) else 1):   # a send's own subfolder, then the folder
            if os.path.abspath(here) == os.path.abspath(ROOT):
                break
            try:
                os.rmdir(here)
            except OSError:   # not empty, or gone already
                break
            here = os.path.dirname(here)
