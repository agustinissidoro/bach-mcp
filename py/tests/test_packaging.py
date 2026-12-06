"""The one-click installer (packaging/): what the payload holds, the installer's checks, copy and progress."""

import json
import os
import sys
import tempfile
import textwrap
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

    def test_an_existing_install_is_not_a_problem_but_is_described(self):
        target = installer.target_dir()
        write(os.path.join(target, "package-info.json"), '{"name": "bach-mcp"}')
        info = installer.preflight()
        self.assertIsNone(info["problem"])
        self.assertEqual(info["install"]["state"], "partial")  # no py/main.py, no .venv
        write(os.path.join(target, "py", "main.py"), "")
        write(os.path.join(target, ".venv", "bin", "python"), "")
        self.assertEqual(installer.preflight()["install"]["state"], "complete")

    def test_a_folder_that_is_not_ours_is_left_alone_and_stops_it(self):
        target = installer.target_dir()
        write(os.path.join(target, "mine.txt"), "x")
        info = installer.preflight()
        self.assertEqual(info["install"]["state"], "foreign")
        self.assertIn("not a bachmcp install", info["problem"])
        with self.assertRaises(installer.Stop):
            installer.remove_install(target, True, True)
        self.assertTrue(os.path.exists(os.path.join(target, "mine.txt")))

    def test_a_link_is_only_unlinked_never_followed(self):
        repo = os.path.join(self.tmp.name, "repo")
        write(os.path.join(repo, "py", "main.py"), "keep me")
        target = installer.target_dir()
        os.symlink(repo, target)  # his development setup: a link to the repository
        self.assertEqual(installer.preflight()["install"]["state"], "link")
        self.assertIsNone(installer.remove_install(target, True, True))
        self.assertFalse(os.path.lexists(target))
        self.assertTrue(os.path.exists(os.path.join(repo, "py", "main.py")))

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


def make_install(target, with_user_files=True):
    write(os.path.join(target, "package-info.json"), '{"name": "bach-mcp"}')
    write(os.path.join(target, "py", "main.py"), "")
    write(os.path.join(target, ".venv", "bin", "python"), "")
    write(os.path.join(target, "models", "catalog.toml"), "shipped")
    if with_user_files:
        write(os.path.join(target, "bachmcp.local.toml"), "key")
        write(os.path.join(target, "models", "qwen", "w.safetensors"), "weights")


class ReplaceAndRemoveTests(Env):
    def setUp(self):
        super().setUp()
        self.target = installer.target_dir()
        make_install(self.target)

    def test_remove_keeps_what_is_asked_and_deletes_the_rest(self):
        stash = installer.remove_install(self.target, True, True)
        self.assertFalse(os.path.exists(self.target))
        self.assertEqual(sorted(os.listdir(stash)), ["bachmcp.local.toml", "models"])
        self.assertEqual(os.listdir(os.path.join(stash, "models")), ["qwen"])  # not the shipped catalog
        self.assertEqual(installer.restore(stash, self.target), [])
        self.assertTrue(os.path.exists(os.path.join(self.target, "models", "qwen", "w.safetensors")))
        self.assertTrue(os.path.exists(os.path.join(self.target, "bachmcp.local.toml")))
        self.assertFalse(os.path.exists(os.path.join(self.target, "py")))
        self.assertFalse(os.path.exists(stash))

    def test_nothing_kept_nothing_left(self):
        self.assertIsNone(installer.remove_install(self.target, False, False))
        self.assertFalse(os.path.exists(self.target))
        self.assertFalse(os.path.exists(self.target + ".keep"))

    def test_only_the_models_or_only_the_settings(self):
        stash = installer.remove_install(self.target, False, True)
        self.assertEqual(os.listdir(stash), ["models"])

    def test_an_interrupted_stash_is_never_overwritten(self):
        os.makedirs(self.target + ".keep")
        with self.assertRaises(installer.Stop):
            installer.remove_install(self.target, True, True)
        self.assertTrue(os.path.exists(os.path.join(self.target, "py", "main.py")))

    def test_what_a_removal_kept_is_still_ours_and_can_be_replaced(self):
        stash = installer.remove_install(self.target, True, True)
        installer.restore(stash, self.target)
        self.assertEqual(installer.inspect_install()["state"], "partial")

    def test_restore_does_not_overwrite_a_file_of_the_new_install(self):
        stash = installer.remove_install(self.target, True, True)
        write(os.path.join(self.target, "bachmcp.local.toml"), "new")
        self.assertEqual(installer.restore(stash, self.target), ["bachmcp.local.toml"])
        with open(os.path.join(self.target, "bachmcp.local.toml")) as f:
            self.assertEqual(f.read(), "new")
        self.assertTrue(os.path.exists(os.path.join(stash, "bachmcp.local.toml")))

    def test_a_run_without_replace_refuses_and_changes_nothing(self):
        run = installer.Run(self.payload, sys.executable)
        run.go({"claude": True})
        self.assertEqual(run.events[-1]["kind"], "error")
        self.assertTrue(os.path.exists(os.path.join(self.target, "bachmcp.local.toml")))

    def test_a_run_with_replace_puts_the_kept_files_back_before_installing(self):
        run = installer.Run(self.payload, sys.executable)
        run.go({"claude": True, "replace": True, "keep_settings": True, "keep_models": True})
        self.assertEqual(run.events[-1]["kind"], "done")
        steps = [e["step"] for e in run.events if e["kind"] == "step"]
        self.assertEqual(steps[0], "remove")
        self.assertTrue(os.path.exists(os.path.join(self.target, "models", "qwen", "w.safetensors")))
        self.assertTrue(os.path.exists(os.path.join(self.target, "bachmcp.local.toml")))
        self.assertTrue(os.path.exists(os.path.join(self.target, "py", "main.py")))  # the fresh one

    def test_replace_without_keeping_is_a_clean_install(self):
        run = installer.Run(self.payload, sys.executable)
        run.go({"claude": True, "replace": True})
        self.assertEqual(run.events[-1]["kind"], "done")
        self.assertFalse(os.path.exists(os.path.join(self.target, "bachmcp.local.toml")))
        self.assertFalse(os.path.exists(os.path.join(self.target, "models", "qwen")))


class UninstallTests(Env):
    def setUp(self):
        super().setUp()
        self.target = installer.target_dir()
        make_install(self.target)
        self.desktop = os.path.join(self.tmp.name, "desktop.json")
        self.code = os.path.join(self.tmp.name, "claude.json")
        self.cache = os.path.join(self.tmp.name, "cache")
        write(os.path.join(self.cache, "x"), "1")
        main_py = os.path.join(self.target, "py", "main.py")
        write(self.desktop, json.dumps({"mcpServers": {"bach": {"command": "p"}, "other": {"command": "q"},
                                                       "old-bach": {"command": "p", "args": [main_py]}}, "theme": "dark"}))
        write(self.code, json.dumps({"mcpServers": {"bach": {"type": "http"}, "keep": {"type": "http"}}, "projects": {}}))
        os.chmod(self.code, 0o600)
        for name, value in (("CLAUDE_DESKTOP_CONFIG", self.desktop), ("CLAUDE_CODE_CONFIG", self.code), ("CACHE_DIR", self.cache)):
            patcher = mock.patch.object(installer, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def load(self, path):
        with open(path) as f:
            return json.load(f)

    def test_only_bachs_entries_go_and_a_backup_is_made(self):
        main_py = os.path.join(self.target, "py", "main.py")
        self.assertTrue(installer.unregister(self.desktop, main_py))
        data = self.load(self.desktop)
        self.assertEqual(list(data["mcpServers"]), ["other"])
        self.assertEqual(data["theme"], "dark")
        self.assertTrue(os.path.exists(self.desktop + ".bachmcp-backup"))
        self.assertFalse(installer.unregister(self.desktop, main_py))  # nothing left to remove
        self.assertTrue(installer.unregister(self.code, main_py))
        self.assertEqual(list(self.load(self.code)["mcpServers"]), ["keep"])
        self.assertEqual(os.stat(self.code).st_mode & 0o777, 0o600)

    def test_a_missing_or_broken_file_is_not_an_error(self):
        self.assertFalse(installer.unregister(os.path.join(self.tmp.name, "none.json"), "x"))
        write(self.desktop, "{not json")
        self.assertFalse(installer.unregister(self.desktop, "x"))

    def test_the_plan_lists_what_is_there(self):
        plan = installer.uninstall_plan()
        self.assertTrue(plan["desktop"] and plan["code"] and plan["cache"])
        self.assertEqual(plan["install"]["state"], "complete")

    def test_a_full_uninstall(self):
        run = installer.Run(self.payload, sys.executable)
        run.go({"action": "uninstall", "keep_settings": False, "keep_models": False})
        self.assertEqual(run.events[-1]["kind"], "done")
        self.assertFalse(os.path.exists(self.target))
        self.assertFalse(os.path.exists(self.cache))
        self.assertEqual(list(self.load(self.desktop)["mcpServers"]), ["other"])
        self.assertTrue(any("extension" in t for t in run.events[-1]["todo"]))

    def test_an_uninstall_that_keeps_leaves_only_what_was_kept(self):
        run = installer.Run(self.payload, sys.executable)
        run.go({"action": "uninstall", "keep_settings": True, "keep_models": True})
        self.assertEqual(sorted(os.listdir(self.target)), ["bachmcp.local.toml", "models"])

    def test_a_link_uninstall_leaves_the_repository(self):
        shutil_target = os.path.join(self.tmp.name, "repo")
        os.rename(self.target, shutil_target)
        os.symlink(shutil_target, self.target)
        run = installer.Run(self.payload, sys.executable)
        run.go({"action": "uninstall", "keep_settings": False, "keep_models": False})
        self.assertEqual(run.events[-1]["kind"], "done")
        self.assertFalse(os.path.lexists(self.target))
        self.assertTrue(os.path.exists(os.path.join(shutil_target, "bachmcp.local.toml")))

    def test_nothing_installed_is_an_error_and_touches_no_config(self):
        installer.remove_install(self.target, False, False)
        run = installer.Run(self.payload, sys.executable)
        run.go({"action": "uninstall"})
        self.assertEqual(run.events[-1]["kind"], "error")
        self.assertIn("bach", json.dumps(self.load(self.desktop)))


class ChoiceTests(Env):
    """Recommended and the --use choice are read from the payload's own files."""

    def setUp(self):
        super().setUp()
        write(os.path.join(self.payload, "models", "catalog.toml"), """
            ["qwen"]
            format = "mlx"
            size_gb = 16.1
            ["qwen-small"]
            format = "mlx"
            size_gb = 0.4
            ["clap-a"]
            format = "clap"
            size_gb = 0.6
            ["clap-b"]
            format = "clap"
            size_gb = 1.4
            ["tag"]
            format = "tagger"
            size_gb = 0.3
            ["fx-only"]
            format = "fx"
            size_gb = 0.3
            """)
        write(os.path.join(self.payload, "bachmcp.toml"), """
            [model]
            model = "qwen"
            [audio]
            clap_model = "clap-a"
            tagger_model = "tag"
            """)

    def test_recommended_is_what_bachmcp_toml_uses(self):
        rec = installer.recommended(self.payload)
        self.assertEqual(rec["models"], ["clap-a", "tag", "fx-only", "qwen"])  # fx: the catalog's only one
        self.assertTrue(rec["claude"] and rec["local"] and rec["login"])
        self.assertEqual(rec["size_gb"], 17.3)

    def test_a_model_the_config_names_but_the_catalog_lacks_is_left_out(self):
        write(os.path.join(self.payload, "bachmcp.toml"), '[model]\nmodel = "gone"\n[audio]\nclap_model = "clap-a"\n')
        rec = installer.recommended(self.payload)
        self.assertNotIn("gone", rec["models"])
        self.assertFalse(rec["local"])

    def test_use_only_what_the_config_does_not_already_name(self):
        self.assertEqual(installer.use_names(self.payload, ["clap-a", "tag", "qwen"]), {"qwen"})
        self.assertEqual(installer.use_names(self.payload, ["clap-b", "qwen-small", "qwen"]), {"clap-b", "qwen-small"})


class ModelsStepTests(Env):
    def setUp(self):
        super().setUp()
        write(os.path.join(self.payload, "models", "catalog.toml"),
              '["qwen"]\nformat = "mlx"\nsize_gb = 1\n["clap-a"]\nformat = "clap"\nsize_gb = 1\n')
        self.target = os.path.join(self.tmp.name, "installed")
        os.makedirs(os.path.join(self.target, ".venv", "bin"))
        os.symlink(sys.executable, os.path.join(self.target, ".venv", "bin", "python"))
        os.makedirs(os.path.join(self.target, "py"))

    def main_py(self, body):
        write(os.path.join(self.target, "py", "main.py"), body)

    def test_downloaded_models_clear_their_to_dos_and_a_failure_adds_one(self):
        self.main_py("import sys\nsys.exit(1 if 'qwen' in sys.argv else 0)\n")
        run = installer.Run(self.payload, sys.executable)
        run.todo = ["to describe sounds to the model (buffer instances), download clap-a: x download clap-a",
                    "download a model: x", "install the bach package from Max's Package Manager"]
        run.models(["clap-a", "qwen"], self.target)
        self.assertEqual(len(run.todo), 3)  # clap-a is gone; "download a model" stays (qwen failed); one new
        self.assertFalse(any("download clap-a:" in t for t in run.todo))
        self.assertTrue(any(t.startswith("qwen was not downloaded") for t in run.todo))
        self.assertEqual([e["state"] for e in run.events if e["kind"] == "model" and e["name"] == "qwen"], ["start", "failed"])

    def test_a_language_model_that_downloads_clears_the_download_a_model_line(self):
        self.main_py("")
        run = installer.Run(self.payload, sys.executable)
        run.todo = ["download a model: x", "other"]
        run.models(["qwen"], self.target)
        self.assertEqual(run.todo, ["other"])

    def test_use_is_passed_for_the_language_model(self):
        self.main_py("import sys\nopen(sys.argv[0] + '.args', 'a').write(' '.join(sys.argv[1:]) + chr(10))\n")
        run = installer.Run(self.payload, sys.executable)
        run.models(["qwen"], self.target)
        with open(os.path.join(self.target, "py", "main.py.args")) as f:
            self.assertEqual(f.read().strip(), "download qwen --use")

    def test_the_to_do_lines_of_the_install_reach_the_done_event(self):
        write(os.path.join(self.payload, "py", "main.py"), """
            print("installation: to do: install Claude Code first")
            print("installation: successful")
            """)
        run = installer.Run(self.payload, sys.executable)
        run.go({"claude": True})
        self.assertEqual(run.events[-1], {"kind": "done", "todo": ["install Claude Code first"]})


if __name__ == "__main__":
    unittest.main()
