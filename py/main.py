"""Bach's command line. Everything is configured in bachmcp.toml.

    run      the local model: starts the model (mlx or gguf, as the model is), the
             bridge to Max and the chat page, and opens the page. Claude cannot join it.
    serve    the tools for Claude, or another MCP host, over HTTP at [server]
             (--stdio when the host starts Bach itself). No model is loaded.
    connect  what Claude Desktop launches: passes its tool calls to `serve`, holds no port.
    install  sets Bach up: the .venv, its requirements, the Node path, and Claude.
             --claude true, --local true, or both. Run it with any Python 3.11 or newer.
    agent   the local model in the terminal: the same engine as the chat page.
    eval     the evaluation suite against the local model (Max is not needed).
    claude   adds Bach to Claude Desktop, and prints the line that adds it to Claude Code.
    download puts a model in models/: a name from models/catalog.toml, a Hugging Face repo,
             or a link (--use: and sets it in bachmcp.toml). A sound model by its name
             (laion-clap-freesound, laion-clap2-m, laion-clap2-l, laion-clap-music-speech, laion-clap-general, laion-clap-small, ced-base, ced-mini) goes into models/audio/, and
             --use sets it in [audio].
    models   lists the models in models/, and the ones the catalogue knows by name.

Usage:
    python py/main.py install --claude true --local true
    python py/main.py run
    python py/main.py serve --stdio
    python py/main.py download qwen3.8-27b-4bit --use
    python py/main.py download unsloth/Qwen3.8-27B-GGUF:Q4_K_M
    python py/main.py download https://huggingface.co/mlx-community/Qwen3-8B-4bit
    python py/main.py download laion-clap-freesound --use
    python py/main.py download ced-base --use
    python py/main.py eval --runs 3 --case neapolitan,trio
    python py/main.py run --config other.toml
"""

from __future__ import annotations

import argparse
import os
import sys


def _usual_path() -> None:
    """Max starts this with its own bare PATH (/usr/bin:/bin:...), not the terminal's: add the
    places installers put commands (llama-server, node, claude ...) when they are there."""
    have = os.environ.get("PATH", "").split(os.pathsep)
    home = os.path.expanduser("~")
    extra = [d for d in ("/opt/homebrew/bin", "/opt/homebrew/sbin", "/usr/local/bin",
                         os.path.join(home, ".local", "bin"), os.path.join(home, "bin"))
             if d not in have and os.path.isdir(d)]
    if extra:
        os.environ["PATH"] = os.pathsep.join([p for p in have if p] + extra)


_usual_path()

if sys.argv[1:2] == ["install"]:  # before the imports below: nothing else is there yet, maybe not even Python 3.11
    from bach_mcp.install import main as install
    sys.exit(install(sys.argv[2:]))

from bach_mcp.bridge.max import BridgeBusy  # noqa: E402
from bach_mcp.config import ConfigError, load_config  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(prog="bach", description="Bach: compose in bach.roll with a model.")
    parser.add_argument("command", nargs="?", default="serve",
                        choices=["run", "serve", "connect", "agent", "eval", "claude", "download", "models", "freesound-login", "plugins"],
                        help="run = local model + chat page. serve = the tools for Claude (default). "
                             "connect = what Claude Desktop launches. "
                             "agent = local model in the terminal. eval = evaluation suite. claude = register in Claude. "
                             "download = a model into models/. models = list them. "
                             "plugins = scan and test your AU/VST3 plugins (plugins list: what is on).")
    parser.add_argument("repo", nargs="?", default="",
                        help="download: a name from models/catalog.toml, a Hugging Face repo (user/name[:QUANT]) or a link.")
    parser.add_argument("--use", action="store_true", help="download: also set the model in bachmcp.toml.")
    parser.add_argument("--force", action="store_true", help="plugins: probe every plugin again.")
    parser.add_argument("--config", default="", help="the config file (default: bachmcp.toml in the repository).")
    parser.add_argument("--stdio", action="store_true", help="serve: over stdio, for a host that starts Bach itself.")
    parser.add_argument("--runs", type=int, default=5, help="eval: runs per case (default 5).")
    parser.add_argument("--case", default="", help="eval: only these cases, comma-separated.")
    args = parser.parse_args()
    sys.stdout.reconfigure(line_buffering=True)

    try:
        config = load_config(args.config)
        if args.command == "run":
            from bach_mcp.chat import web
            web.run(config)
        elif args.command == "agent":
            from bach_mcp.chat import terminal
            terminal.run(config)
        elif args.command == "eval":
            from bach_mcp.chat.evaluate import run_suite
            run_suite(config, runs=args.runs, only=[c.strip() for c in args.case.split(",") if c.strip()])
        elif args.command == "download":
            from bach_mcp.utilities import download
            if not args.repo:
                raise ConfigError("download needs a model: a name (python py/main.py models lists them), "
                                  "a Hugging Face repo or a link")
            info = download.download(args.repo)
            if info.format in download.SOUND_FORMATS:
                key = download.SOUND_KEYS[info.format]
                print(f"Done: {info.name} in models/audio ({info.gigabytes}).")
                if args.use:
                    download.use_in_config(info, config.source)
                    print(f"bachmcp.toml now uses it: [audio] {key} = \"{info.name}\" (restart Bach to load it).")
                else:
                    print(f"To use it, set in bachmcp.toml: [audio] {key} = \"{info.name}\" (or download again with --use).")
                return
            print(f"Done: models/{info.name} ({info.format}, {info.gigabytes}).")
            if args.use:
                download.use_in_config(info, config.source)
                print(f"bachmcp.toml now uses it: [model] model = \"{info.name}\" ({info.format}).")
            else:
                print(f"To use it, set in bachmcp.toml: [model] model = \"{info.name}\" "
                      "(or download again with --use).")
        elif args.command == "models":
            from bach_mcp.utilities.download import in_use, list_models, load_catalog
            models = list_models()
            print(f"In models/ ({len(models)}):")
            for m in models:
                used = " (in use)" if in_use(m, config) else ""
                print(f"  {m.name:40s} {m.format or 'not a model':6s} {m.gigabytes:>9s}{used}")
            print("\nBy name (python py/main.py download <name> --use):")
            for e in load_catalog().values():
                mark = "downloaded" if e.downloaded() else f"{e.size_gb:.1f} GB"
                print(f"  {e.name:18s} {e.format:6s} {mark:>10s}  {e.note}")
            from bach_mcp.utilities.download import sound_models
            used = set(sound_models(config).values())
            print("\nSound models in use, [audio] in bachmcp.toml: " + (", ".join(sorted(used)) or "none"))
        elif args.command == "plugins":
            from bach_mcp.audio_processing import plugins
            playground = os.environ.get("BACHMCP_PLAYGROUND", "") or os.path.join(plugins.PACKAGE, "playground")
            sys.exit(plugins.main(["list" if args.repo == "list" else "scan", playground] + (["--force"] if args.force else [])))
        elif args.command == "freesound-login":
            import webbrowser
            from bach_mcp.audio_processing.freesound import Freesound
            fs = Freesound(config.audio)
            url = fs.authorize_url()
            print(f"Log in and authorize bach-mcp, then paste the code shown (or the whole address of the page):\n  {url}")
            webbrowser.open(url)
            fs.login(input("code: "))  # the same object: it keeps the PKCE verifier
            print(f"Logged in to Freesound as {fs.me().get('username', '?')}.")
        elif args.command == "claude":
            from bach_mcp import claude
            print(claude.register_desktop())
            print("Claude Code, either of:")
            print("  the Bach Max starts:     " + claude.claude_code_commands(config)[0])
            print("  its own Bach:            " + claude.claude_code_commands(config)[1])
        elif args.command == "connect":
            from bach_mcp import claude
            claude.connect(config)
        else:
            from bach_mcp import claude
            claude.serve(config, stdio=args.stdio)
    except (ConfigError, BridgeBusy) as exc:
        sys.exit(f"Bach: {exc}")
    except RuntimeError as exc:  # the model server stopped or never became ready
        sys.exit(f"Bach: {exc}")
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
