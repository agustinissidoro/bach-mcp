"""
installer.py
------------
The one-click installer: what `bachmcp Installer.app` runs, with the Python it carries (standard library only).

It adds only what a shell-free install needs around the repository's own `install.py`, which does the setup
itself, the same as `python py/main.py install` does for someone who cloned the repository:

    check    Max 9 is there; the package folder is NOT (if it is, stop: the person decides)
    copy     the payload into ~/Documents/Max 9/Packages/bach-mcp, with the Python it carries in support/python
    install  py/main.py install ... --events true, its step events drawn as progress (STEPS come from that file)
    models   `main.py download <name>` for each model the person ticked

window.py is the window (Tk, in the Python the app carries): this file holds everything the window shows and
does, so it can be tested without a screen. There is no web page and no server.
"""

from __future__ import annotations

import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import tomllib
from typing import Any, Callable, Dict, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
EVENT_PREFIX = "installation-event: "

MAX_APP = os.environ.get("BACHMCP_MAX_APP", "/Applications/Max.app")
PACKAGES = os.environ.get("BACHMCP_PACKAGES", os.path.expanduser("~/Documents/Max 9/Packages"))
PACKAGE_NAME = "bach-mcp"
SERVER_NAME = "bach"  # the entry the installation adds to Claude Desktop's and Claude Code's configurations
CLAUDE_DESKTOP_CONFIG = os.environ.get("BACHMCP_CLAUDE_DESKTOP_CONFIG",
                                       os.path.expanduser("~/Library/Application Support/Claude/claude_desktop_config.json"))
CLAUDE_CODE_CONFIG = os.environ.get("BACHMCP_CLAUDE_CODE_CONFIG", os.path.expanduser("~/.claude.json"))
CACHE_DIR = os.environ.get("BACHMCP_CACHE", os.path.expanduser("~/Library/Caches/bach-mcp"))
KEEP_SETTINGS = ("bachmcp.local.toml", "freesound_token.json")  # the person's own files in the package folder
MODELS_SHIPPED = ("catalog.toml",)  # in models/, the payload's own; everything else there was downloaded
CLAUDE_CODE_PLACES = ("~/.local/bin/claude", "~/.claude/local/claude", "/opt/homebrew/bin/claude", "/usr/local/bin/claude")

AUDIO_KEYS = {"clap": "clap_model", "tagger": "tagger_model", "pitch": "pitch_model", "fx": "fx_model"}  # [audio] in bachmcp.toml
CLAUDE_CODE_URL = "https://code.claude.com/docs/en/setup"  # the setup guide of Claude Code, the command-line tool
CLAUDE_CODE_COMMAND = "curl -fsSL https://claude.ai/install.sh | bash"  # Anthropic's own installer, run in Terminal
TODO_PREFIX = "installation: to do: "

OWN_STEPS = {"before": [("copy", "Copy into Max Packages")], "after": [("models", "Models")]}
REPLACE_STEP = ("remove", "Remove the previous install")
UNINSTALL_STEPS = [("files", "Package folder"), ("claude-desktop", "Claude Desktop"), ("claude-code", "Claude Code"),
                   ("cache", "Cache")]


class Stop(Exception):
    """The installation cannot go on; the message is what the person reads."""


def payload_dir() -> str:
    """The package files the app carries: Contents/Resources/payload/bach-mcp (or BACHMCP_PAYLOAD when developing)."""
    return os.environ.get("BACHMCP_PAYLOAD") or os.path.join(os.path.dirname(HERE), "payload", PACKAGE_NAME)


def bundled_python() -> str:
    return os.environ.get("BACHMCP_INSTALLER_PYTHON") or sys.executable


def target_dir() -> str:
    return os.path.join(PACKAGES, PACKAGE_NAME)


def install_steps(payload: str) -> List[List[str]]:
    """The steps of the payload's own install.py, so this list cannot drift from it."""
    path = os.path.join(payload, "py", "bach_mcp", "install.py")
    spec = importlib.util.spec_from_file_location("bach_install_steps", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return [list(s) for s in module.STEPS]


def all_steps(payload: str, replacing: bool = False) -> List[List[str]]:
    before = ([list(REPLACE_STEP)] if replacing else []) + [list(s) for s in OWN_STEPS["before"]]
    return before + install_steps(payload) + [list(s) for s in OWN_STEPS["after"]]


def claude_code_found() -> bool:
    return bool(shutil.which("claude")) or any(os.access(os.path.expanduser(p), os.X_OK) for p in CLAUDE_CODE_PLACES)


def preflight() -> Dict[str, Any]:
    """What the window shows first. `problem` is set when nothing can start. An install already there is not a
    problem: `install` says what is there, and the person decides to replace or remove it."""
    info: Dict[str, Any] = {"target": target_dir(), "claude_code_found": claude_code_found(),
                            "arm64": platform.machine() == "arm64", "problem": None}
    if not info["arm64"]:
        info["problem"] = "Bach needs a Mac with Apple Silicon."
    elif not os.path.isdir(MAX_APP):
        info["problem"] = f"Max is not in {os.path.dirname(MAX_APP)}. Install Max 9 first, open it once, and run this again."
    elif not os.path.isdir(os.path.dirname(PACKAGES)):
        info["problem"] = "Max 9 has not been opened yet (there is no Max 9 folder in Documents). Open Max once, then run this again."
    info["install"] = inspect_install()
    if not info["problem"] and info["install"]["state"] == "foreign":
        info["problem"] = (f"There is a {PACKAGE_NAME} in {PACKAGES} that is not a bachmcp install, so nothing was changed. "
                           "Move or delete it yourself, then run this again.")
    return info


# ── What is there already: look, replace, remove ───────────────────────────────────────────────── #

def folder_size(path: str) -> int:
    """Bytes under path, links not followed."""
    total = 0
    for root, dirs, files in os.walk(path, followlinks=False):
        for name in files:
            try:
                total += os.lstat(os.path.join(root, name)).st_size
            except OSError:
                pass
    return total


def kept_items(target: str, keep_settings: bool, keep_models: bool) -> List[str]:
    """The paths (relative to the package folder) that survive a replace or a removal when asked: the person's
    settings and keys, and every model downloaded into models/ (not the payload's own catalog)."""
    items: List[str] = []
    if keep_settings:
        items += [n for n in KEEP_SETTINGS if os.path.lexists(os.path.join(target, n))]
    models = os.path.join(target, "models")
    if keep_models and os.path.isdir(models) and not os.path.islink(models):
        items += [os.path.join("models", n) for n in sorted(os.listdir(models)) if n not in MODELS_SHIPPED]
    return items


def inspect_install(target: Optional[str] = None) -> Dict[str, Any]:
    """none | link | foreign | partial | complete, and what the person might want to keep.
    A link (his development setup) is only ever unlinked, what it points at is never touched. A folder is ours
    only if it has package-info.json of bach-mcp, or holds nothing but what a removal keeps."""
    target = target or target_dir()
    info: Dict[str, Any] = {"state": "none", "path": target, "size_gb": 0.0, "settings": [], "models": [],
                            "interrupted": [n for n in (".keep", ".removing", ".installing") if os.path.lexists(target + n)]}
    if not os.path.lexists(target):
        return info
    if os.path.islink(target):
        info.update(state="link", points_to=os.readlink(target))
        return info
    if not os.path.isdir(target):
        info["state"] = "foreign"
        return info
    names = set(os.listdir(target))
    ours = False
    try:
        with open(os.path.join(target, "package-info.json"), encoding="utf-8") as f:
            ours = json.load(f).get("name") == PACKAGE_NAME
    except (OSError, ValueError):
        pass
    if not ours and not names <= set(KEEP_SETTINGS) | {"models", ".DS_Store"}:
        info["state"] = "foreign"
        return info
    complete = os.path.isfile(os.path.join(target, "py", "main.py")) and os.path.isfile(os.path.join(target, ".venv", "bin", "python"))
    info["state"] = "complete" if complete else "partial"
    info["size_gb"] = round(folder_size(target) / 1e9, 1)
    info["settings"] = kept_items(target, True, False)
    info["models"] = kept_items(target, False, True)
    info["models_gb"] = round(sum(folder_size(os.path.join(target, m)) for m in info["models"]) / 1e9, 1)
    return info


def remove_install(target: str, keep_settings: bool, keep_models: bool) -> Optional[str]:
    """Delete the install. What was asked to be kept is moved to <target>.keep first (returned, for `restore`).
    Deleted by a rename and then a delete, so a failure leaves a whole folder or none. A link is unlinked."""
    if os.path.islink(target):
        os.unlink(target)
        return None
    info = inspect_install(target)
    if info["state"] in ("none", "foreign"):
        raise Stop(f"{target} is not a bachmcp install; nothing was removed")
    stash = target + ".keep"
    if os.path.lexists(stash):
        raise Stop(f"A replace or removal was interrupted: what it kept is in {stash}. Move it back into "
                   f"{target} or delete it, then run this again.")
    kept = kept_items(target, keep_settings, keep_models)
    for rel in kept:
        os.makedirs(os.path.dirname(os.path.join(stash, rel)), exist_ok=True)
        os.rename(os.path.join(target, rel), os.path.join(stash, rel))
    removing = target + ".removing"
    shutil.rmtree(removing, ignore_errors=True)
    os.rename(target, removing)
    shutil.rmtree(removing)
    shutil.rmtree(target + ".installing", ignore_errors=True)
    return stash if kept else None


def restore(stash: Optional[str], target: str) -> List[str]:
    """Put what remove_install kept back into the package folder (made if it is gone). Returns what could not go
    back (the same name is already there): those stay in the stash folder."""
    if not stash or not os.path.isdir(stash):
        return []
    os.makedirs(target, exist_ok=True)
    left: List[str] = []
    for top in sorted(os.listdir(stash)):
        src = os.path.join(stash, top)
        entries = [(top, src)] if top != "models" else [(os.path.join("models", n), os.path.join(src, n)) for n in sorted(os.listdir(src))]
        for rel, path in entries:
            dst = os.path.join(target, rel)
            if os.path.lexists(dst):
                left.append(rel)
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            os.rename(path, dst)
    if not left:
        shutil.rmtree(stash, ignore_errors=True)
    return left


def unregister(path: str, main_py: str) -> bool:
    """Take bachmcp's entry out of a Claude configuration (Claude Desktop's or Claude Code's), and only it:
    the one named `bach`, and any whose arguments run this installation's main.py. The file is saved as
    <file>.bachmcp-backup first. False if the file is not there or holds no entry."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return False
    servers = data.get("mcpServers") if isinstance(data, dict) else None
    if not isinstance(servers, dict):
        return False
    names = [n for n, v in servers.items() if n == SERVER_NAME or (isinstance(v, dict) and main_py in (v.get("args") or []))]
    if not names:
        return False
    shutil.copy2(path, path + ".bachmcp-backup")
    for n in names:
        del servers[n]
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.chmod(tmp, os.stat(path).st_mode & 0o777)  # ~/.claude.json holds the account: only its owner reads it
    os.replace(tmp, path)
    return True


def uninstall_plan() -> Dict[str, Any]:
    """What an uninstall would remove, for the window to list before anything happens."""
    info = inspect_install()
    main_py = os.path.join(info["path"], "py", "main.py")

    def has(path: str) -> bool:
        try:
            with open(path, encoding="utf-8") as f:
                servers = json.load(f).get("mcpServers", {})
            return any(n == SERVER_NAME or (isinstance(v, dict) and main_py in (v.get("args") or [])) for n, v in servers.items())
        except (OSError, ValueError, AttributeError):
            return False

    return {"install": info, "desktop": has(CLAUDE_DESKTOP_CONFIG), "code": has(CLAUDE_CODE_CONFIG),
            "cache": os.path.isdir(CACHE_DIR), "cache_gb": round(folder_size(CACHE_DIR) / 1e9, 1) if os.path.isdir(CACHE_DIR) else 0}


def copy_payload(payload: str, target: str, python_source: Optional[str] = None) -> None:
    """Copy into a temporary folder and rename, so a failure leaves nothing half-installed. Never overwrites."""
    if os.path.lexists(target):
        raise Stop(f"{target} already exists")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = target + ".installing"
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(payload, tmp, symlinks=True)
    if python_source:
        shutil.copytree(python_source, os.path.join(tmp, "support", "python"), symlinks=True)
    os.rename(tmp, target)


def install_command(python: str, target: str, claude: bool, local: bool, install_claude_code: bool, login: bool) -> List[str]:
    cmd = [python, os.path.join(target, "py", "main.py"), "install", "--events", "true",
           "--claude", str(claude).lower(), "--local", str(local).lower()]
    if claude:  # both given, so install.py never waits for an answer from a terminal that is not there
        cmd += ["--install-claude-code", str(install_claude_code).lower(), "--login", str(login).lower()]
    return cmd


def parse_models(output: str) -> List[Dict[str, str]]:
    """`main.py models`: the lines under "By name": name, kind, size or `downloaded`, description."""
    models, seen = [], False
    for line in output.splitlines():
        if line.startswith("By name"):
            seen = True
            continue
        if not seen or not line.startswith("  "):
            if seen and line.startswith("Sound models in use"):
                break
            continue
        m = re.match(r"\s+(\S+)\s+(\S+)\s+(downloaded|[\d.]+ GB)\s*(.*)$", line)
        if m:
            models.append({"name": m[1], "kind": m[2], "state": m[3], "description": m[4].strip()})
    return models


class Run:
    """One installation: its events are kept, so a page that reconnects sees them all."""

    def __init__(self, payload: str, python: str) -> None:
        self.payload, self.python = payload, python
        self.events: List[Dict[str, Any]] = []
        self.cond = threading.Condition()
        self.finished = False
        self.todo: List[str] = []  # the installation's own "to do" lines, less what the models step then did
        self.proc: Optional[subprocess.Popen] = None

    def emit(self, **event: Any) -> None:
        with self.cond:
            self.events.append(event)
            self.cond.notify_all()

    def step(self, name: str, state: str, detail: str = "") -> None:
        self.emit(kind="step", step=name, state=state, detail=detail)

    def stream(self, command: List[str], on_event: Callable[[Dict[str, Any]], None], cwd: Optional[str] = None) -> int:
        env = dict(os.environ)
        env["PATH"] = os.pathsep.join([env.get("PATH", ""), "/opt/homebrew/bin", "/usr/local/bin",
                                       os.path.expanduser("~/.local/bin")])
        env.pop("PYTHONHOME", None)
        proc = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, bufsize=1)
        self.proc = proc
        for line in proc.stdout:
            line = line.rstrip("\n")
            if line.startswith(TODO_PREFIX):
                self.todo.append(line[len(TODO_PREFIX):])
            if line.startswith(EVENT_PREFIX):
                try:
                    on_event(json.loads(line[len(EVENT_PREFIX):]))
                except ValueError:
                    pass
            else:
                self.emit(kind="log", text=line)
        proc.stdout.close()
        return proc.wait()

    def cancel(self) -> None:
        """The window is closed while something runs: stop the child, so nothing goes on without a window."""
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()

    def uninstall(self, options: Dict[str, Any]) -> None:
        """Remove what an install put on this Mac, and only that: the package folder (less what is kept), bachmcp's
        entry in the two Claude configurations, its cache. Max, the bach package and Claude itself are not touched."""
        target = target_dir()
        info = inspect_install()
        if info["state"] in ("none", "foreign"):
            raise Stop("There is no bachmcp install to remove.")
        main_py = os.path.join(target, "py", "main.py")
        keep_settings, keep_models = bool(options.get("keep_settings")), bool(options.get("keep_models"))
        self.step("files", "start")
        link = info["state"] == "link"
        stash = remove_install(target, keep_settings, keep_models)
        left = restore(stash, target)
        self.step("files", "done", "link removed, what it pointed at is untouched" if link else
                  (f"kept in {target}" if stash else ""))
        if left:
            self.todo.append(f"these were kept in {stash}: {', '.join(left)}")
        for step_name, path in (("claude-desktop", CLAUDE_DESKTOP_CONFIG), ("claude-code", CLAUDE_CODE_CONFIG)):
            self.step(step_name, "start")
            removed = unregister(path, main_py)
            self.step(step_name, "done", "entry removed" if removed else "nothing to remove")
        self.step("cache", "start")
        had = os.path.isdir(CACHE_DIR)
        shutil.rmtree(CACHE_DIR, ignore_errors=True)
        self.step("cache", "done", "" if had else "nothing to remove")
        self.todo.append("If you installed the Claude Desktop extension, remove it in Claude Desktop: Settings, Extensions.")
        self.todo.append("Restart Claude Desktop and Claude Code to stop loading Bach.")

    def go(self, options: Dict[str, Any]) -> None:
        try:
            if options.get("action") == "uninstall":
                self.uninstall(options)
            else:
                self.work(options)
            self.emit(kind="done", todo=self.todo)
        except Stop as exc:
            self.emit(kind="error", text=str(exc))
        except Exception as exc:  # noqa: BLE001 — the page shows it; nothing else would
            self.emit(kind="error", text=f"{type(exc).__name__}: {exc}")
        finally:
            with self.cond:
                self.finished = True
                self.cond.notify_all()

    def work(self, options: Dict[str, Any]) -> None:
        info = preflight()
        if info["problem"]:
            raise Stop(info["problem"])
        target = target_dir()
        claude, local = bool(options.get("claude")), bool(options.get("local"))
        if not (claude or local):
            raise Stop("Choose at least one of Claude and a local model.")
        stash = None
        if info["install"]["state"] != "none":
            if not options.get("replace"):
                raise Stop("bachmcp is already installed here. Replace it from the window, or remove it first.")
            self.step("remove", "start")
            stash = remove_install(target, bool(options.get("keep_settings")), bool(options.get("keep_models")))
            self.step("remove", "done", "kept your settings and models" if stash else "")
        self.step("copy", "start")
        python_source = os.environ.get("BACHMCP_INSTALLER_PYTHON_HOME")
        copy_payload(self.payload, target, python_source)
        left = restore(stash, target)  # before the install runs, so it finds the models and keys again
        if left:
            self.todo.append(f"these could not be put back, they are in {stash}: {', '.join(left)}")
        self.step("copy", "done")
        python = os.path.join(target, "support", "python", "bin", "python3") if python_source else self.python
        command = install_command(python, target, claude, local, bool(options.get("install_claude_code")),
                                  bool(options.get("login")))
        failed = []

        def on_event(e: Dict[str, Any]) -> None:
            self.step(e["step"], e["state"], e.get("detail", ""))
            if e["state"] == "failed":
                failed.append(e["step"])

        code = self.stream(command, on_event, cwd=target)
        if code != 0:
            raise Stop(f"The installation stopped ({'step ' + failed[0] if failed else 'see the log'}). "
                       f"It is safe to run the installer again after you fix that.")
        self.models(options.get("models") or [], target)

    def models(self, names: List[str], target: str) -> None:
        for name in names:
            if not re.fullmatch(r"[A-Za-z0-9._-]+", name):
                raise Stop(f"not a model name: {name}")
        self.step("models", "start")
        main_py = os.path.join(target, "py", "main.py")
        venv_python = os.path.join(target, ".venv", "bin", "python")
        kinds = {m["name"]: m["kind"] for m in catalog_models(self.payload)}
        use = use_names(self.payload, names)
        done, failed = [], []
        for name in names:
            self.emit(kind="model", name=name, state="start")
            command = [venv_python, main_py, "download", name] + (["--use"] if name in use else [])
            code = self.stream(command, lambda e: None, cwd=target)
            (done if code == 0 else failed).append(name)
            self.emit(kind="model", name=name, state="done" if code == 0 else "failed")
        # what the installation listed as still to do, and the models step has now done
        language = any(kinds.get(n) not in AUDIO_KEYS for n in done)
        self.todo = [t for t in self.todo if not any(f"download {n}:" in t for n in done)
                     and not (language and t.startswith("download a model"))]
        for name in failed:
            self.todo.append(f"{name} was not downloaded; from Max (bachmcp.server) or in a terminal: "
                             f"{venv_python} {main_py} download {name}")
        self.step("models", "done", f"{len(failed)} failed" if failed else "")


def catalog_models(payload: str) -> List[Dict[str, Any]]:
    """The models the person can tick before anything is installed: models/catalog.toml of the payload."""
    with open(os.path.join(payload, "models", "catalog.toml"), "rb") as f:
        catalog = tomllib.load(f)
    return [{"name": name, "kind": v.get("format") or v.get("kind", ""), "size_gb": v.get("size_gb", 0),
             "description": v.get("description") or v.get("note", "")} for name, v in catalog.items() if isinstance(v, dict)]


def payload_config(payload: str) -> Dict[str, Any]:
    try:
        with open(os.path.join(payload, "bachmcp.toml"), "rb") as f:
            return tomllib.load(f)
    except (OSError, ValueError):
        return {}


def recommended(payload: str) -> Dict[str, Any]:
    """The models bachmcp itself is set to use, from its own bachmcp.toml, so the list cannot drift from it:
    one sound model for each of the four jobs ([audio] clap, tagger, pitch, fx; a job the file does not name
    takes the catalog's only model of that kind) and the language model of [model]. With Claude and its login."""
    catalog = {m["name"]: m for m in catalog_models(payload)}
    config = payload_config(payload)
    sound: List[str] = []
    for kind, key in AUDIO_KEYS.items():
        name = config.get("audio", {}).get(key) or next((n for n, m in catalog.items() if m["kind"] == kind), None)
        if name in catalog and name not in sound:
            sound.append(name)
    language = config.get("model", {}).get("model")
    models = sound + ([language] if language in catalog else [])
    return {"claude": True, "install_claude_code": False, "login": True, "local": language in catalog,
            "models": models, "size_gb": round(sum(catalog[n]["size_gb"] for n in models), 1)}


def use_names(payload: str, names: List[str]) -> set:
    """Which of the chosen models `download` should also set as the one in use (--use): the first language model,
    and a sound model only when the one bachmcp.toml names for its job is not among the chosen."""
    kinds = {m["name"]: m["kind"] for m in catalog_models(payload)}
    audio = payload_config(payload).get("audio", {})
    use, seen = set(), set()
    for name in names:
        job = kinds.get(name) if kinds.get(name) in AUDIO_KEYS else "language"
        if job in seen:
            continue
        seen.add(job)
        if job == "language" or audio.get(AUDIO_KEYS[job]) not in names:
            use.add(name)
    return use


def open_thing(what: str) -> bool:
    targets = {"max": ["open", "-a", MAX_APP],
               "extension": ["open", os.path.join(target_dir(), "support", "bach.mcpb")],
               "package": ["open", target_dir()],
               "claude-code": ["open", CLAUDE_CODE_URL],
               "terminal": ["open", "-a", "Terminal"]}
    if what not in targets:
        return False
    subprocess.Popen(targets[what])
    return True


def main() -> int:
    import window
    return window.run(payload_dir(), bundled_python())


if __name__ == "__main__":
    sys.exit(main())
