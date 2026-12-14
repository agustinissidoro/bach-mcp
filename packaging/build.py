"""
build.py
--------
Builds `bachmcp Installer.app` (a Tk window, no browser) and the .dmg that carries it (macOS, Apple Silicon, unsigned).

    python packaging/build.py                      a release: from a clean tree, Python fetched and checked
    python packaging/build.py --python-archive F   use this python-build-standalone archive (no download)
    python packaging/build.py --allow-dirty        development: tracked files as they are on disk

The package inside is the repository's tracked files (payload.py decides which), so a file that is not
tracked cannot ship. The app does not copy install.py: it runs the one in the payload.
One untracked addition: ONNX Runtime in the payload's support/, fetched and checked by install.py's own step.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import payload  # noqa: E402

REPO_ROOT = payload.REPO_ROOT
DIST = os.path.join(HERE, "dist")
CACHE = os.path.join(HERE, "cache")

# python-build-standalone, pinned: the interpreter the installer runs with, and then keeps in support/python
# (the .venv is made from it). 3.11 is what requirements/*.txt are compiled with.
PYTHON_URL = ("https://github.com/astral-sh/python-build-standalone/releases/download/20261201/"
              "cpython-3.11.18%2B20261201-aarch64-apple-darwin-install_only.tar.gz")
PYTHON_SHA256 = "653584400c79b3c1049634c07c37cf84c4068667aa9557f3e9cf3c045cd19bce"

LAUNCHER = """#!/bin/sh
R="$(cd "$(dirname "$0")/../Resources" && pwd)"
export BACHMCP_INSTALLER_PYTHON_HOME="$R/python"
export BACHMCP_INSTALLER_PYTHON="$R/python/bin/python3"
exec "$R/python/bin/python3" "$R/installer/installer.py"
"""

INFO_PLIST = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>bachmcp Installer</string>
<key>CFBundleDisplayName</key><string>bachmcp Installer</string>
<key>CFBundleIdentifier</key><string>org.bachmcp.installer</string>
<key>CFBundleVersion</key><string>{version}</string>
<key>CFBundleShortVersionString</key><string>{version}</string>
<key>CFBundleExecutable</key><string>bachmcpInstaller</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>LSMinimumSystemVersion</key><string>13.0</string>
<key>LSArchitecturePriority</key><array><string>arm64</string></array>
</dict></plist>
"""

READ_ME = """bachmcp Installer (unsigned)

1. Open "bachmcp Installer" right from this disk image. It does not need to be copied to Applications.
   Keep the disk image open until the installer says it is done.
2. macOS will say it cannot verify the app. That is expected: it is not signed.
   Click Done, then open System Settings > Privacy & Security, scroll down to
   "bachmcp Installer was blocked", click Open Anyway, and confirm.
   You only do this once.
3. The installer window opens. Keep "Recommended" or choose Custom, and click Install.

It never changes an existing bach-mcp folder in Max 9/Packages: it stops and tells you.
"""


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def python_archive(given: str | None) -> str:
    if given:
        return given
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, os.path.basename(PYTHON_URL.replace("%2B", "+")))
    if not (os.path.exists(path) and sha256(path) == PYTHON_SHA256):
        print(f"downloading {PYTHON_URL}", flush=True)
        with urllib.request.urlopen(PYTHON_URL, timeout=120) as r, open(path + ".part", "wb") as f:
            shutil.copyfileobj(r, f)
        if sha256(path + ".part") != PYTHON_SHA256:
            os.remove(path + ".part")
            raise SystemExit("the downloaded Python is not the archive expected (its SHA-256 differs)")
        os.replace(path + ".part", path)
    return path


def onnx_runtime() -> str:
    """ONNX Runtime for support/, fetched and checked by install.py's own step (same pin, same SHA-256s), kept in
    cache/. The installed install.py then finds it and downloads nothing. Returns the folder holding its files."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("bachmcp_install", os.path.join(REPO_ROOT, "py", "bach_mcp", "install.py"))
    install = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(install)
    folder = os.path.join(CACHE, f"onnxruntime-{install.ORT_VERSION}")
    todo: list[str] = []
    install.setup_onnx_runtime(todo, folder=folder)
    if todo:
        raise SystemExit("; ".join(todo))
    names = [os.path.basename(install.ORT_DYLIB), "onnxruntime-LICENSE.txt", "onnxruntime-ThirdPartyNotices.txt"]
    missing = [n for n in names if not os.path.isfile(os.path.join(folder, n))]
    if missing:
        raise SystemExit(f"ONNX Runtime files missing in {folder}: {', '.join(missing)}")
    return folder


def copy_files(files: list[str], source: str, target: str) -> None:
    for rel in files:
        src, dst = os.path.join(source, rel), os.path.join(target, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.islink(src):
            os.symlink(os.readlink(src), dst)
        else:
            shutil.copy2(src, dst)


def build_app(app: str, files: list[str], archive: str | None, version: str, ort: str) -> None:
    resources = os.path.join(app, "Contents", "Resources")
    macos = os.path.join(app, "Contents", "MacOS")
    os.makedirs(macos)
    os.makedirs(os.path.join(resources, "installer"))
    with open(os.path.join(app, "Contents", "Info.plist"), "w") as f:
        f.write(INFO_PLIST.format(version=version))
    launcher = os.path.join(macos, "bachmcpInstaller")
    with open(launcher, "w") as f:
        f.write(LAUNCHER)
    os.chmod(launcher, 0o755)
    for name in ("installer.py", "window.py"):
        shutil.copy2(os.path.join(HERE, "installer", name), os.path.join(resources, "installer", name))
    copy_files(files, REPO_ROOT, os.path.join(resources, "payload", "bach-mcp"))
    support = os.path.join(resources, "payload", "bach-mcp", "support")
    os.makedirs(support, exist_ok=True)
    for name in os.listdir(ort):  # not tracked (support/ is gitignored), so added here, from the checked cache
        if not name.endswith(".part"):
            shutil.copy2(os.path.join(ort, name), os.path.join(support, name))
    with tarfile.open(archive) as tar:
        tar.extractall(resources, filter="tar")  # the archive holds one folder, python/
    if not os.path.exists(os.path.join(resources, "python", "bin", "python3")):
        raise SystemExit("the Python archive did not hold python/bin/python3")
    subprocess.run(["codesign", "--force", "--deep", "--sign", "-", app], check=True, capture_output=True)  # ad hoc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--python-archive", help="a python-build-standalone .tar.gz, instead of the pinned download")
    parser.add_argument("--allow-dirty", action="store_true", help="tracked files with uncommitted changes are allowed")
    parser.add_argument("--no-dmg", action="store_true", help="stop at the .app")
    args = parser.parse_args()

    if not args.allow_dirty and payload.dirty():
        print("uncommitted changes in tracked files (a release is built from a commit):", file=sys.stderr)
        for path in payload.dirty():
            print(f"  {path}", file=sys.stderr)
        return 1
    files = payload.payload_files()
    with open(os.path.join(REPO_ROOT, "package-info.json"), encoding="utf-8") as f:
        version = json.load(f)["version"]
    archive = python_archive(args.python_archive)
    ort = onnx_runtime()

    stage = os.path.join(DIST, "stage")
    shutil.rmtree(stage, ignore_errors=True)
    os.makedirs(stage)
    app = os.path.join(stage, "bachmcp Installer.app")
    build_app(app, files, archive, version, ort)
    with open(os.path.join(stage, "READ ME FIRST.txt"), "w") as f:
        f.write(READ_ME)
    print(f"app: {app} ({len(files)} package files)")
    if args.no_dmg:
        return 0
    dmg = os.path.join(DIST, f"bachmcp-Installer-{version}.dmg")
    if os.path.exists(dmg):
        os.remove(dmg)
    subprocess.run(["hdiutil", "create", "-volname", "bachmcp Installer", "-srcfolder", stage, "-ov", "-format", "UDZO", dmg],
                   check=True, capture_output=True)
    print(f"dmg: {dmg} ({os.path.getsize(dmg) / 1e6:.0f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
