"""The one-click installer (packaging/): what the payload holds, the installer's checks, copy and progress."""

import http.client
import json
import os
import sys
import tempfile
import textwrap
import threading
import unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "py"))
sys.path.insert(0, os.path.join(ROOT, "packaging"))
sys.path.insert(0, os.path.join(ROOT, "packaging", "installer"))

import installer  # noqa: E402
import payload  # noqa: E402


def write(path, text=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(textwrap.dedent(text))


class PayloadTests(unittest.TestCase):
    def test_what_does_not_ship(self):
        for path in ("py/tests/test_install.py", "sources/x/a.cpp", "deprecated/a.py", "packaging/build.py",
                     "freesound_token.json", "bachmcp.local.toml", "models/Qwen/w.safetensors", ".venv/bin/python",
                     "logs/a.log", "support/python/bin/python3"):
            self.assertFalse(payload.wanted(path), path)

    def test_what_ships(self):
        for path in ("py/main.py", "externals/bachmcp.prompt.mxo/Contents/Info.plist", "models/catalog.toml",
                     "javascript/a.js", "help/a.maxhelp"):
            self.assertTrue(payload.wanted(path), path)

    def test_check_refuses_a_secret_or_a_test_and_a_missing_file(self):
        full = list(payload.REQUIRED)
        payload.check(full)
        for bad in ("freesound_token.json", "py/tests/a.py", "models/big.bin"):
            with self.assertRaises(payload.PayloadError):
                payload.check(full + [bad])
        with self.assertRaises(payload.PayloadError):
            payload.check(full[1:])

    def test_the_real_payload_has_no_tests_and_no_secrets(self):
        files = payload.payload_files()
        self.assertFalse([f for f in files if f.startswith("py/tests/")])
        self.assertFalse([f for f in files if os.path.basename(f) in payload.FORBIDDEN])


class Env(unittest.TestCase):
    """A fake Max and a fake payload whose install.py/main.py only print events."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = self.tmp.name
        self.max_app = os.path.join(t, "Max.app")
        os.makedirs(self.max_app)
        self.packages = os.path.join(t, "Documents", "Max 9", "Packages")
        os.makedirs(self.packages)
        self.payload = os.path.join(t, "payload", "bach-mcp")
        write(os.path.join(self.payload, "py", "bach_mcp", "install.py"), 'STEPS = (("venv", "Python"), ("claude", "Claude"))\n')
        write(os.path.join(self.payload, "models", "catalog.toml"), '["m1"]\nformat = "mlx"\nsize_gb = 1.5\n')
        write(os.path.join(self.payload, "py", "main.py"), """
            import json, sys
            print("args", sys.argv[1:])
            for s in ("venv", "claude"):
                for st in ("start", "done"):
                    print("installation-event: " + json.dumps({"step": s, "state": st, "detail": ""}), flush=True)
            """)
        for name, value in (("MAX_APP", self.max_app), ("PACKAGES", self.packages)):
            patcher = mock.patch.object(installer, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        arm = mock.patch("platform.machine", return_value="arm64")
        arm.start()
        self.addCleanup(arm.stop)


class PreflightTests(Env):
    def test_clear(self):
        self.assertIsNone(installer.preflight()["problem"])

    def test_no_max(self):
        os.rmdir(self.max_app)
        self.assertIn("Max", installer.preflight()["problem"])

    def test_max_never_opened(self):
        os.rmdir(self.packages)
        os.rmdir(os.path.dirname(self.packages))
        self.assertIn("opened", installer.preflight()["problem"])

    def test_an_existing_folder_or_link_stops_it_and_is_left_alone(self):
        target = installer.target_dir()
        os.makedirs(target)
        write(os.path.join(target, "mine.txt"), "x")
        info = installer.preflight()
        self.assertEqual(info["exists"], "folder")
        self.assertIn("Nothing was changed", info["problem"])
        os.remove(os.path.join(target, "mine.txt"))
        os.rmdir(target)
        os.symlink(self.tmp.name, target)  # his development setup: a link to the repository
        self.assertEqual(installer.preflight()["exists"], "link")
        self.assertTrue(os.path.islink(target))

    def test_intel_is_refused(self):
        with mock.patch("platform.machine", return_value="x86_64"):
            self.assertIn("Apple Silicon", installer.preflight()["problem"])


class CopyTests(Env):
    def test_copy_then_never_overwrite(self):
        target = installer.target_dir()
        installer.copy_payload(self.payload, target)
        self.assertTrue(os.path.exists(os.path.join(target, "py", "main.py")))
        self.assertFalse(os.path.exists(target + ".installing"))
        with self.assertRaises(installer.Stop):
            installer.copy_payload(self.payload, target)

    def test_a_failed_copy_leaves_no_target(self):
        target = installer.target_dir()
        with mock.patch("shutil.copytree", side_effect=OSError("disk full")), self.assertRaises(OSError):
            installer.copy_payload(self.payload, target)
        self.assertFalse(os.path.lexists(target))


class StepsAndCommandTests(Env):
    def test_steps_are_the_payloads_own(self):
        names = [s[0] for s in installer.all_steps(self.payload)]
        self.assertEqual(names, ["copy", "venv", "claude", "models"])

    def test_the_real_install_py_steps_are_all_drawn(self):
        real = os.path.join(ROOT)
        names = [s[0] for s in installer.all_steps(real)]
        from bach_mcp import install
        self.assertEqual(names[1:-1], list(install.STEP_NAMES))

    def test_install_command_gives_every_answer_so_nothing_waits_for_a_terminal(self):
        cmd = installer.install_command("py", "/t", True, False, True, False)
        self.assertEqual(cmd[2:], ["install", "--events", "true", "--claude", "true", "--local", "false",
                                   "--install-claude-code", "true", "--login", "false"])
        self.assertNotIn("--login", installer.install_command("py", "/t", False, True, True, True))

    def test_parse_models(self):
        out = textwrap.dedent("""\
            In models/ (1):
              Foo   mlx   1 GB

            By name (python py/main.py download <name> --use):
              qwen3-8b           mlx        4.6 GB  
              laion-clap2-l      clap   downloaded  LAION CLAP2 large

            Sound models in use, [audio]: x
            """)
        got = installer.parse_models(out)
        self.assertEqual([m["name"] for m in got], ["qwen3-8b", "laion-clap2-l"])
        self.assertEqual(got[1]["state"], "downloaded")

    def test_catalog_models(self):
        self.assertEqual(installer.catalog_models(self.payload)[0]["name"], "m1")


class RunTests(Env):
    def test_a_whole_run_reports_steps_in_order_and_ends_done(self):
        run = installer.Run(self.payload, sys.executable)
        run.go({"claude": True, "local": False})
        kinds = [e["kind"] for e in run.events]
        self.assertEqual(kinds[-1], "done")
        steps = [(e["step"], e["state"]) for e in run.events if e["kind"] == "step"]
        self.assertEqual(steps, [("copy", "start"), ("copy", "done"), ("venv", "start"), ("venv", "done"),
                                 ("claude", "start"), ("claude", "done"), ("models", "start"), ("models", "done")])
        self.assertTrue(os.path.isdir(installer.target_dir()))

    def test_an_existing_package_ends_in_an_error_and_changes_nothing(self):
        os.makedirs(installer.target_dir())
        run = installer.Run(self.payload, sys.executable)
        run.go({"claude": True})
        self.assertEqual(run.events[-1]["kind"], "error")
        self.assertEqual(os.listdir(installer.target_dir()), [])

    def test_nothing_chosen_stops_before_copying(self):
        run = installer.Run(self.payload, sys.executable)
        run.go({})
        self.assertEqual(run.events[-1]["kind"], "error")
        self.assertFalse(os.path.lexists(installer.target_dir()))

    def test_a_failing_install_py_is_an_error(self):
        write(os.path.join(self.payload, "py", "main.py"), """
            import json, sys
            print("installation-event: " + json.dumps({"step": "venv", "state": "failed", "detail": "no"}))
            sys.exit(1)
            """)
        run = installer.Run(self.payload, sys.executable)
        run.go({"claude": True})
        self.assertEqual(run.events[-1]["kind"], "error")
        self.assertIn("venv", run.events[-1]["text"])

    def test_a_model_name_must_be_a_plain_name(self):
        run = installer.Run(self.payload, sys.executable)
        with self.assertRaises(installer.Stop):
            run.models(["../x; rm -rf"], "/nowhere")


class ServerTests(Env):
    def setUp(self):
        super().setUp()
        self.server = installer.serve(self.payload, sys.executable, open_browser=False)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, host=None, origin=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        headers = {"Host": host or f"127.0.0.1:{self.port}"}
        if origin:
            headers["Origin"] = origin
        conn.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
        return conn.getresponse()

    def test_state(self):
        data = json.loads(self.request("GET", "/api/state").read())
        self.assertIsNone(data["preflight"]["problem"])
        self.assertEqual([s[0] for s in data["steps"]][0], "copy")

    def test_a_page_from_elsewhere_cannot_drive_it(self):
        self.assertEqual(self.request("POST", "/api/start", {"claude": True}, origin="http://evil.example").status, 403)
        self.assertEqual(self.request("GET", "/api/state", host="evil.example").status, 403)
        self.assertFalse(os.path.lexists(installer.target_dir()))

    def test_start_streams_events_to_the_end_and_a_second_start_is_refused(self):
        self.assertTrue(json.loads(self.request("POST", "/api/start", {"claude": True}).read())["started"])
        self.assertFalse(json.loads(self.request("POST", "/api/start", {"claude": True}).read())["started"])
        text = self.request("GET", "/api/events").read().decode()
        events = [json.loads(l[6:]) for l in text.splitlines() if l.startswith("data: ")]
        self.assertEqual(events[-1]["kind"], "done")

    def test_idle_only_after_a_page_has_come_and_gone(self):
        app = self.server.app
        self.assertFalse(app.idle())
        app.seen()
        self.assertFalse(app.idle())
        app.last_seen -= installer.IDLE_SECONDS + 1
        self.assertTrue(app.idle())


if __name__ == "__main__":
    unittest.main()
