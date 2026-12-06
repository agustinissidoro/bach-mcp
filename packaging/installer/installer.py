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

A local page (page.html) is the window: this file serves it on 127.0.0.1 and streams the progress to it.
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
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "page.html")
EVENT_PREFIX = "installation-event: "

MAX_APP = os.environ.get("BACHMCP_MAX_APP", "/Applications/Max.app")
PACKAGES = os.environ.get("BACHMCP_PACKAGES", os.path.expanduser("~/Documents/Max 9/Packages"))
PACKAGE_NAME = "bach-mcp"
CLAUDE_CODE_PLACES = ("~/.local/bin/claude", "~/.claude/local/claude", "/opt/homebrew/bin/claude", "/usr/local/bin/claude")

OWN_STEPS = {"before": [("copy", "Copy into Max Packages")], "after": [("models", "Models")]}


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


def all_steps(payload: str) -> List[List[str]]:
    return [list(s) for s in OWN_STEPS["before"]] + install_steps(payload) + [list(s) for s in OWN_STEPS["after"]]


def claude_code_found() -> bool:
    return bool(shutil.which("claude")) or any(os.access(os.path.expanduser(p), os.X_OK) for p in CLAUDE_CODE_PLACES)


def preflight() -> Dict[str, Any]:
    """What the page shows first. `problem` is set when the install must not start."""
    target = target_dir()
    info: Dict[str, Any] = {"target": target, "claude_code_found": claude_code_found(),
                            "arm64": platform.machine() == "arm64", "problem": None, "exists": None}
    if not info["arm64"]:
        info["problem"] = "Bach needs a Mac with Apple Silicon."
    elif not os.path.isdir(MAX_APP):
        info["problem"] = f"Max is not in {os.path.dirname(MAX_APP)}. Install Max 9 first, open it once, and run this again."
    elif not os.path.isdir(os.path.dirname(PACKAGES)):
        info["problem"] = "Max 9 has not been opened yet (there is no Max 9 folder in Documents). Open Max once, then run this again."
    elif os.path.lexists(target):
        info["exists"] = "link" if os.path.islink(target) else "folder"
        info["problem"] = (f"There is already a {PACKAGE_NAME} {'link' if info['exists'] == 'link' else 'folder'} in "
                           f"{PACKAGES}. Nothing was changed. Move or delete it yourself if you want a fresh install, then run this again.")
    return info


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
        for line in proc.stdout:
            line = line.rstrip("\n")
            if line.startswith(EVENT_PREFIX):
                try:
                    on_event(json.loads(line[len(EVENT_PREFIX):]))
                except ValueError:
                    pass
            else:
                self.emit(kind="log", text=line)
        return proc.wait()

    def go(self, options: Dict[str, Any]) -> None:
        try:
            self.work(options)
            self.emit(kind="done")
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
        self.step("copy", "start")
        python_source = os.environ.get("BACHMCP_INSTALLER_PYTHON_HOME")
        copy_payload(self.payload, target, python_source)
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
        self.step("models", "start")
        venv_python = os.path.join(target, ".venv", "bin", "python")
        for name in names:
            if not re.fullmatch(r"[A-Za-z0-9._-]+", name):
                raise Stop(f"not a model name: {name}")
            self.emit(kind="model", name=name, state="start")
            code = self.stream([venv_python, os.path.join(target, "py", "main.py"), "download", name], lambda e: None, cwd=target)
            self.emit(kind="model", name=name, state="done" if code == 0 else "failed")
        self.step("models", "done")


def catalog_models(payload: str) -> List[Dict[str, str]]:
    """The models the person can tick before anything is installed: models/catalog.toml of the payload."""
    import tomllib
    with open(os.path.join(payload, "models", "catalog.toml"), "rb") as f:
        catalog = tomllib.load(f)
    return [{"name": name, "kind": v.get("format") or v.get("kind", ""), "size_gb": v.get("size_gb", 0),
             "description": v.get("description", "")} for name, v in catalog.items() if isinstance(v, dict)]


class Handler(BaseHTTPRequestHandler):
    server_version = "bachmcpInstaller"

    def log_message(self, *args: Any) -> None:
        pass

    @property
    def app(self) -> "App":
        return self.server.app  # type: ignore[attr-defined]

    def send(self, code: int, body: bytes, kind: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def json(self, data: Any, code: int = 200) -> None:
        self.send(code, json.dumps(data).encode())

    def body(self) -> Dict[str, Any]:
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def local_only(self) -> bool:
        """A web page elsewhere must not drive the installer: the Host and Origin must be this server's own."""
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        own = f"127.0.0.1:{self.server.server_address[1]}"
        return host == own and origin in (None, f"http://{own}")

    def do_GET(self) -> None:
        if not self.local_only():
            return self.send(403, b"{}")
        self.app.seen()
        if self.path == "/":
            with open(PAGE, "rb") as f:
                return self.send(200, f.read(), "text/html; charset=utf-8")
        if self.path == "/api/state":
            payload = self.app.payload
            return self.json({"preflight": preflight(), "steps": all_steps(payload), "models": catalog_models(payload)})
        if self.path == "/api/ping":
            return self.json({"ok": True})
        if self.path == "/api/events":
            return self.events()
        self.send(404, b"{}")

    def do_POST(self) -> None:
        if not self.local_only():
            return self.send(403, b"{}")
        if self.path == "/api/start":
            return self.json({"started": self.app.start(self.body())})
        if self.path == "/api/open":
            return self.json({"opened": self.app.open(self.body().get("what", ""))})
        if self.path == "/api/quit":
            self.json({"ok": True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        self.send(404, b"{}")

    def events(self) -> None:
        run = self.app.run
        if run is None:
            return self.send(409, b"{}")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        sent = 0
        try:
            while True:
                quiet = False
                with run.cond:
                    while sent >= len(run.events) and not run.finished:
                        if not run.cond.wait(timeout=15):
                            quiet = True
                            break
                    batch, finished = run.events[sent:], run.finished
                if quiet:
                    self.wfile.write(b": keepalive\n\n")
                for event in batch:
                    self.wfile.write(f"data: {json.dumps(event)}\n\n".encode())
                self.wfile.flush()
                sent += len(batch)
                if finished and not quiet:
                    return
        except (BrokenPipeError, ConnectionResetError):
            return


IDLE_SECONDS = 60  # the page asks every few seconds; a page that is gone for this long ends the app


class App:
    def __init__(self, payload: str, python: str) -> None:
        self.payload, self.python = payload, python
        self.run: Optional[Run] = None
        self.last_seen: Optional[float] = None  # None until a page has been opened

    def seen(self) -> None:
        self.last_seen = time.monotonic()

    def idle(self) -> bool:
        """A page was opened and has been gone a while, and nothing is installing: nobody is there."""
        busy = self.run is not None and not self.run.finished
        return self.last_seen is not None and not busy and time.monotonic() - self.last_seen > IDLE_SECONDS

    def start(self, options: Dict[str, Any]) -> bool:
        if self.run is not None:
            return False  # one installation per launch
        self.run = Run(self.payload, self.python)
        threading.Thread(target=self.run.go, args=(options,), daemon=True).start()
        return True

    def open(self, what: str) -> bool:
        targets = {"max": ["open", "-a", MAX_APP],
                   "extension": ["open", os.path.join(target_dir(), "support", "bach.mcpb")],
                   "package": ["open", target_dir()]}
        if what not in targets:
            return False
        subprocess.Popen(targets[what])
        return True


def serve(payload: Optional[str] = None, python: Optional[str] = None, open_browser: bool = True, port: int = 0) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.app = App(payload or payload_dir(), python or bundled_python())  # type: ignore[attr-defined]
    if open_browser:
        webbrowser.open(f"http://127.0.0.1:{server.server_address[1]}/")
    return server


def main() -> int:
    server = serve()
    print(f"bachmcp Installer: http://127.0.0.1:{server.server_address[1]}/", flush=True)

    def watch() -> None:
        while not server.app.idle():  # type: ignore[attr-defined]
            time.sleep(5)
        server.shutdown()

    threading.Thread(target=watch, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
