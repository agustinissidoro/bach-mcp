"""
payload.py
----------
What the one-click installer carries: the tracked files of the repository, minus the ones a tester does not need.
Built from `git ls-files`, never from a copy of the folder, so a file that is not tracked (the Freesound token,
bachmcp.local.toml, models, the .venv, logs) cannot ship by accident. `check` is the last guard.
"""

from __future__ import annotations

import os
import subprocess
from typing import List

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Tracked, but not for testers: tests and development leftovers, the C++ sources, and this folder.
EXCLUDED_PREFIXES = ("py/tests/", "deprecated/", "sources/", "packaging/", ".github/", "maquettes")
EXCLUDED_NAMES = (".gitattributes", ".gitignore", ".gitkeep")

# Never in the payload, whatever git says.
FORBIDDEN = ("freesound_token.json", "bachmcp.local.toml", "buffer.json", "buffer.txt")
FORBIDDEN_PREFIXES = (".venv/", "models/", "logs/", "databases/", "support/python/",
                      "maquettes/", "playground/maquettes/", "py/maquettes/")
# Files of models/ that are the package's own.
KEEP = ("models/catalog.toml",)

# What the installed package cannot work without.
REQUIRED = ("package-info.json", "bachmcp.toml", "py/main.py", "py/bach_mcp/install.py",
            "requirements/base.txt", "models/catalog.toml")


class PayloadError(Exception):
    pass


def tracked(root: str = REPO_ROOT) -> List[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def wanted(path: str) -> bool:
    name = os.path.basename(path)
    if path in KEEP:
        return True
    if name in EXCLUDED_NAMES or name in FORBIDDEN or path.startswith(EXCLUDED_PREFIXES):
        return False
    return not path.startswith(FORBIDDEN_PREFIXES)


def payload_files(root: str = REPO_ROOT) -> List[str]:
    files = [p for p in tracked(root) if wanted(p) and os.path.lexists(os.path.join(root, p))]
    check(files)
    return files


def check(files: List[str]) -> None:
    """Fails the build if something that must not ship is in, or something needed is out."""
    for path in files:
        if os.path.basename(path) in FORBIDDEN or (path.startswith(FORBIDDEN_PREFIXES) and path not in KEEP):
            raise PayloadError(f"{path} must not ship")
        if path.startswith("py/tests/"):
            raise PayloadError("py/tests must not ship")
    missing = [p for p in REQUIRED if p not in files]
    if missing:
        raise PayloadError(f"not in the payload: {', '.join(missing)}")


def dirty(root: str = REPO_ROOT) -> List[str]:
    """Tracked files with uncommitted changes: a release is built from a commit, so the build refuses these."""
    out = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=root,
                         capture_output=True, text=True, check=True).stdout
    return [line[3:] for line in out.splitlines()]
