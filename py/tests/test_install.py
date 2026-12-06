"""The installer's arguments, the Node path and Claude Code's login; quitting on signals and on closed input."""

import contextlib
import io
import json
import os
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from bach_mcp import claude, install  # noqa: E402


class ArgumentTests(unittest.TestCase):
    def test_the_one_not_given_is_false(self):
        args = install.parse(["--claude", "true"])
        self.assertEqual((args.claude, args.local), (True, False))
        args = install.parse(["--local", "true"])
        self.assertEqual((args.claude, args.local), (False, True))

    def test_both(self):
        args = install.parse(["--claude", "true", "--local", "true"])
        self.assertEqual((args.claude, args.local), (True, True))

    def test_at_least_one_is_needed(self):
        for argv in ([], ["--claude", "false"], ["--claude", "false", "--local", "false"]):
            with self.assertRaises(install.InstallError):
                install.parse(argv)

    def test_only_true_or_false(self):
        with self.assertRaises(install.InstallError):
            install.parse(["--claude", "yes"])

    def test_no_arguments_runs_nothing_and_says_failed(self):
        main_py = os.path.join(os.path.dirname(__file__), "..", "main.py")
        done = subprocess.run([sys.executable, main_py, "install"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 1)
        self.assertTrue(done.stdout.startswith("installation: failed: "))


class StepTests(unittest.TestCase):
    def capture(self, events):
        out = io.StringIO()
        old = install._events
        install._events = events
        try:
            with contextlib.redirect_stdout(out):
                with install.step("node"):
                    pass
                try:
                    with install.step("venv"):
                        raise install.InstallError("no python")
                except install.InstallError:
                    pass
        finally:
            install._events = old
        return out.getvalue().splitlines()

    def test_events_are_json_lines_in_order(self):
        lines = self.capture(True)
        prefix = "installation-event: "
        self.assertTrue(all(line.startswith(prefix) for line in lines))
        got = [json.loads(line[len(prefix):]) for line in lines]
        self.assertEqual([(e["step"], e["state"]) for e in got],
                         [("node", "start"), ("node", "done"), ("venv", "start"), ("venv", "failed")])
        self.assertEqual(got[-1]["detail"], "no python")

    def test_nothing_is_printed_without_the_flag(self):
        self.assertEqual(self.capture(False), [])

    def test_the_flag_is_true_or_false(self):
        self.assertTrue(install.parse(["--claude", "true", "--events", "true"]).events)
        self.assertFalse(install.parse(["--claude", "true"]).events)
        with self.assertRaises(install.InstallError):
            install.parse(["--claude", "true", "--events", "maybe"])

    def test_an_unknown_step_is_refused(self):
        with self.assertRaises(ValueError):
            with install.step("nowhere"):
                pass

    def test_every_step_is_named_once(self):
        names = [name for name, _ in install.STEPS]
        self.assertEqual(len(names), len(set(names)))
        self.assertNotIn("models", names)  # models are downloaded apart


class ClaudeCodeStepTests(unittest.TestCase):
    def args(self, **given):
        return install.parse(["--claude", "true"] + [x for k, v in given.items() for x in (f"--{k.replace('_', '-')}", v)])

    def test_the_flags_are_not_given_by_default(self):
        args = self.args()
        self.assertIsNone(args.install_claude_code)
        self.assertIsNone(args.login)
        self.assertTrue(self.args(login="true").login)
        with self.assertRaises(install.InstallError):
            self.args(login="soon")

    def test_ask_takes_the_given_answer_and_never_prompts_without_a_terminal(self):
        self.assertTrue(install.ask("?", True))
        self.assertFalse(install.ask("?", False))
        with mock.patch("sys.stdin.isatty", return_value=False), mock.patch("builtins.input") as prompt:
            self.assertFalse(install.ask("?", None))
        prompt.assert_not_called()

    def test_missing_claude_code_is_not_installed_without_a_yes(self):
        todo = []
        with mock.patch.object(claude, "find_claude_code", return_value=None), \
             mock.patch("sys.stdin.isatty", return_value=False), \
             mock.patch("urllib.request.urlopen") as fetch:
            install.setup_claude_code(self.args(), todo)
        fetch.assert_not_called()
        self.assertIn("install Claude Code first", todo[0])

    def test_a_fetch_that_fails_is_a_to_do_and_the_installation_goes_on(self):
        todo = []
        with mock.patch.object(claude, "find_claude_code", return_value=None), \
             mock.patch("urllib.request.urlopen", side_effect=OSError("no network")), \
             mock.patch("builtins.print") as printed:
            install._events = True
            self.addCleanup(setattr, install, "_events", False)
            with install.step("claude-code"):
                install.setup_claude_code(self.args(install_claude_code="true"), todo)
        self.assertIn("no network", todo[0])
        self.assertIn("run again", todo[0])
        lines = [c[0][0] for c in printed.call_args_list]
        self.assertTrue(any('"state": "done"' in l and "see the to-do" in l for l in lines))
        self.assertFalse(any('"failed"' in l for l in lines))

    def test_an_installer_that_fails_is_a_to_do_too(self):
        todo = []
        with mock.patch.object(claude, "find_claude_code", return_value=None), \
             mock.patch("urllib.request.urlopen") as fetch, \
             mock.patch.object(install, "run", side_effect=install.InstallError("Anthropic's installer failed")):
            fetch.return_value.__enter__.return_value = io.BytesIO(b"#!/bin/sh\n")
            install.setup_claude_code(self.args(install_claude_code="true"), todo)
        self.assertIn("installer failed", todo[0])

    def test_a_yes_runs_the_installer_from_a_file_and_finds_the_command(self):
        found = iter([None, "/x/claude"])
        with mock.patch.object(claude, "find_claude_code", side_effect=lambda: next(found)), \
             mock.patch.object(claude, "logged_in", return_value=True), \
             mock.patch("urllib.request.urlopen") as fetch, \
             mock.patch.object(install, "run") as run:
            fetch.return_value.__enter__.return_value = io.BytesIO(b"#!/bin/sh\n")
            install.setup_claude_code(self.args(install_claude_code="true"), [])
        self.assertEqual(run.call_args[0][0][0], "bash")
        self.assertTrue(run.call_args[0][0][1].endswith("install.sh"))

    def test_login_only_when_logged_out_and_a_yes(self):
        with mock.patch.object(claude, "find_claude_code", return_value="/x/claude"), \
             mock.patch.object(claude, "logged_in", return_value=False), \
             mock.patch("subprocess.run") as sub:
            install.setup_claude_code(self.args(login="false"), [])
            sub.assert_not_called()
            install.setup_claude_code(self.args(login="true"), [])
        self.assertEqual(sub.call_args[0][0], ["/x/claude", "auth", "login"])


class McpbTests(unittest.TestCase):
    def test_bundle_has_manifest_at_the_root_and_an_executable_launcher(self):
        import json as _json
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            path = claude.build_mcpb(os.path.join(tmp, "support", "bach.mcpb"))
            with zipfile.ZipFile(path) as bundle:
                manifest = _json.loads(bundle.read("manifest.json"))
                launcher = bundle.read(claude.LAUNCHER).decode()
                mode = bundle.getinfo(claude.LAUNCHER).external_attr >> 16
        self.assertEqual((manifest["name"], manifest["display_name"]), ("bachmcp", "bachmcp"))
        self.assertEqual(manifest["server"]["entry_point"], claude.LAUNCHER)
        self.assertTrue(manifest["server"]["mcp_config"]["command"].startswith("${__dirname}/"))
        self.assertEqual(manifest["compatibility"]["platforms"], ["darwin"])
        for key in ("manifest_version", "name", "version", "description", "author"):
            self.assertIn(key, manifest)
        self.assertTrue(mode & 0o100)
        self.assertIn(shlex.quote(claude.MAIN_PY) + " connect", launcher)
        self.assertIn(shlex.quote(sys.executable), launcher)

    def test_the_new_steps_are_in_order(self):
        names = install.STEP_NAMES
        self.assertLess(names.index("claude-code"), names.index("claude"))
        self.assertLess(names.index("claude"), names.index("mcpb"))


class RequirementsTests(unittest.TestCase):
    def install(self, local, silicon):
        runs = []
        with mock.patch.object(install, "run", lambda command, what: runs.append(command)), \
                mock.patch.object(install, "apple_silicon", lambda: silicon), mock.patch.object(install, "say", lambda text: None):
            install.install_requirements(local)
        return runs

    def test_one_pip_run_resolves_them_together(self):
        runs = self.install(local=True, silicon=True)
        self.assertEqual(len(runs), 1)
        files = [a for a in runs[0] if a.endswith(".txt")]
        self.assertEqual([os.path.basename(f) for f in files], ["base.txt", "local.txt"])
        self.assertTrue(all(os.path.isfile(f) for f in files), files)
        self.assertEqual(runs[0].count("-r"), 2)

    def test_what_each_mode_adds(self):
        self.assertNotIn("local.txt", " ".join(self.install(local=False, silicon=True)[0]))
        other = self.install(local=True, silicon=False)[0]
        self.assertIn("huggingface-hub>=1.0", other)
        self.assertNotIn("local.txt", " ".join(other))

    def test_sound_models_are_not_asked_for_when_analysis_is_off(self):
        from bach_mcp.config import Config
        config, todo = Config(), []
        config.audio.sound_analysis = False
        config.audio.clap_model = "nobody/nothing-here"
        with mock.patch.object(install, "say", lambda text: None):
            install.check_sound_models(config, todo)
            self.assertEqual(todo, [])
            config.audio.sound_analysis = True
            install.check_sound_models(config, todo)
        self.assertTrue(any("download nobody/nothing-here" in item for item in todo), todo)


class NodeTests(unittest.TestCase):
    def test_set_node_keeps_the_rest(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        path = os.path.join(folder, "bachmcp.toml")
        with open(path, "w", encoding="utf-8") as f:
            f.write('[other]\nnode = "x"\n\n[algo]\nnode = "/old"   # a comment\n')
        install.set_node("/a path/node", path)
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), '[other]\nnode = "x"\n\n[algo]\nnode = "/a path/node"   # a comment\n')

    def test_a_file_without_the_key_fails(self):
        with tempfile.NamedTemporaryFile("w", suffix=".toml", delete=False) as f:
            f.write('[model]\nmodel = "x"\n')
        self.addCleanup(os.remove, f.name)
        with self.assertRaises(install.InstallError):
            install.set_node("/a/node", f.name)

    def test_a_node_that_is_gone_is_not_found_there(self):
        self.assertNotEqual(install.find_node("/not/here/node"), "/not/here/node")


# A Status with what quit() would stop: a child process standing for the model server.
PROGRAM = textwrap.dedent("""
    import os, subprocess, sys, time
    sys.path.insert(0, sys.argv[1])
    from bach_mcp.bridge.max import OfflineBridge
    from bach_mcp.config import Config
    from bach_mcp.utilities.status import Status, quit_on_signals, watch_input
    status = Status(Config(), OfflineBridge(), "run")
    model = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
    status.on_quit(model.terminate)
    print(model.pid, flush=True)
    quit_on_signals(status)
    watch_input(status)
    time.sleep(60)
""")


class QuitTests(unittest.TestCase):
    def start(self, stdin):
        py = os.path.join(os.path.dirname(__file__), "..")
        process = subprocess.Popen([sys.executable, "-c", PROGRAM, py], stdin=stdin, stdout=subprocess.PIPE, text=True)
        self.addCleanup(process.kill)
        return process, int(process.stdout.readline())

    def assert_all_gone(self, process, model):
        self.assertEqual(process.wait(timeout=10), 0)
        for _ in range(100):
            try:
                os.kill(model, 0)
            except ProcessLookupError:
                return
            time.sleep(0.05)
        os.kill(model, signal.SIGKILL)
        self.fail("the model server stayed behind")

    def test_signals_stop_the_model_server(self):
        for number in (signal.SIGTERM, signal.SIGHUP):
            process, model = self.start(subprocess.PIPE)
            process.send_signal(number)
            self.assert_all_gone(process, model)
            process.stdin.close()

    def test_closed_input_stops_the_model_server(self):
        process, model = self.start(subprocess.PIPE)
        process.stdin.close()
        self.assert_all_gone(process, model)

    def test_no_input_at_all_keeps_running(self):
        process, model = self.start(subprocess.DEVNULL)
        time.sleep(0.5)
        self.assertIsNone(process.poll())
        process.send_signal(signal.SIGTERM)
        self.assert_all_gone(process, model)


class LoginTests(unittest.TestCase):
    def fake(self, body):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        path = os.path.join(folder, "my claude")
        with open(path, "w") as f:
            f.write(f"#!/bin/sh\n{body}\n")
        os.chmod(path, 0o755)
        return path

    def check(self, command):
        todo = []
        with mock.patch.object(claude, "find_claude_code", return_value=command), mock.patch("builtins.print"):
            install.check_login(todo)
        return todo

    def test_logged_in_asks_nothing(self):
        self.assertEqual(self.check(self.fake("""echo '{"loggedIn": true}'""")), [])

    def test_logged_out_gives_the_command_of_this_computer(self):
        command = self.fake("""echo '{"loggedIn": false}'; exit 1""")
        todo = self.check(command)
        self.assertEqual(len(todo), 1)
        self.assertIn(f"{shlex.quote(command)} auth login", todo[0])

    def test_an_answer_it_cannot_read_still_gives_the_command(self):
        self.assertIsNone(claude.logged_in(self.fake("echo nonsense")))
        self.assertEqual(len(self.check(self.fake("echo nonsense"))), 1)

    def test_no_claude_code_leaves_it_to_setup_claude(self):
        self.assertEqual(self.check(None), [])



class OnnxRuntimeTests(unittest.TestCase):
    """support/: ONNX Runtime for bachmcp.onnx~ and bachmcp.onnxb~, from a pinned, checked archive (here a fake one)."""

    def setUp(self):
        import hashlib
        import io
        import tarfile
        import tempfile
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.folder = os.path.join(self.tmp, "support")
        self.dylib = b"not really onnx runtime"
        archive = os.path.join(self.tmp, "ort.tgz")
        root = f"onnxruntime-osx-arm64-{install.ORT_VERSION}"
        with tarfile.open(archive, "w:gz") as tar:
            for name, data in ((f"{root}/lib/libonnxruntime.{install.ORT_VERSION}.dylib", self.dylib),
                               (f"{root}/LICENSE", b"MIT"), (f"{root}/ThirdPartyNotices.txt", b"notices")):
                info = tarfile.TarInfo(name)
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
        self.url = "file://" + archive
        self.archive_sha = install.sha256(archive)
        self.dylib_sha = hashlib.sha256(self.dylib).hexdigest()

    def setup(self, todo, silicon=True, **kw):
        args = dict(url=self.url, archive_sha256=self.archive_sha, dylib_sha256=self.dylib_sha, folder=self.folder)
        args.update(kw)
        said = []
        with mock.patch.object(install, "apple_silicon", lambda: silicon), \
                mock.patch.object(install, "say", said.append):
            install.setup_onnx_runtime(todo, **args)
        return said

    def test_installed_then_found(self):
        todo = []
        self.assertEqual(self.setup(todo)[-1], "onnx runtime installed")
        with open(os.path.join(self.folder, "libonnxruntime.1.dylib"), "rb") as f:
            self.assertEqual(f.read(), self.dylib)
        self.assertTrue(os.path.isfile(os.path.join(self.folder, "onnxruntime-LICENSE.txt")))
        self.assertEqual(self.setup(todo), ["onnx runtime found"])
        self.assertEqual(todo, [])

    def test_a_wrong_file_is_replaced(self):
        os.makedirs(self.folder)
        with open(os.path.join(self.folder, "libonnxruntime.1.dylib"), "wb") as f:
            f.write(b"old")
        todo = []
        self.assertEqual(self.setup(todo)[-1], "onnx runtime installed")

    def test_an_archive_not_the_pinned_one_is_refused(self):
        todo = []
        self.assertEqual(self.setup(todo, archive_sha256="0" * 64)[-1], "onnx runtime not installed")
        self.assertIn("SHA-256", todo[0])
        self.assertFalse(os.path.exists(os.path.join(self.folder, "libonnxruntime.1.dylib")))

    def test_intel_macs_are_skipped(self):
        todo = []
        self.assertIn("skipped", self.setup(todo, silicon=False)[0])
        self.assertFalse(os.path.exists(self.folder))

if __name__ == "__main__":
    unittest.main()
