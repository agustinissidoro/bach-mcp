"""
config.py
---------
bachmcp.toml -> one Config object. It is read once, by main.py, and handed down:
no other module reads bachmcp.toml or the environment for its settings.

    [model]       which model runs locally; its runtime (mlx or gguf) follows from the model
    [generation]  reply limit, sampling, reasoning: sent with every request
    [chat]        the skill, tool rounds per answer, instrument docs, the browser
    [claude]      the Claude that answers prompts from Max (claude -p): model, effort, prompt
    [server]      Bach's own address: the chat page and /mcp; tool logging
    [max]         the UDP ports of the patch
    [algo]        the Node.js that checks algorithms; the explanation after one
    [audio]       buffer instances: the models that name a sound (tagger, CLAP), Freesound's key

Where files go is not set here: the patch sends the playground (set_playground).

Unknown keys are rejected, so a typo cannot be silently ignored. The model
settings are checked only when a model is started: Claude's door never
depends on them.

Models live in models/ at the root of the repository, one folder per model
(`python py/main.py download <repo>` puts them there). [model] model can name
one of them, give any path, or name a Hugging Face repo.
"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field, fields
from typing import Any, List, Optional

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_CONFIG_PATH = os.path.join(REPO_ROOT, "bachmcp.toml")
LOCAL_CONFIG_NAME = "bachmcp.local.toml"  # next to bachmcp.toml, git-ignored: keys and other secrets, read on top of it
MODELS_DIR = os.path.join(REPO_ROOT, "models")
AUDIO_MODELS_DIR = os.path.join(MODELS_DIR, "audio")  # the sound models (download laion-clap-freesound ...)

BACKENDS = ("mlx", "gguf")
REASONING = ("off", "on")
EFFORTS = ("", "low", "medium", "high", "xhigh", "max")  # Claude Code's --effort; "" = the model's default


class ConfigError(ValueError):
    """A problem in bachmcp.toml, phrased for the person editing it."""


@dataclass
class ModelConfig:
    model: str = ""                  # a folder in models/, a path, or a Hugging Face repo
    context_size: int = 65536        # gguf: memory reserved for the conversation (mlx grows as needed)
    extra_args: List[str] = field(default_factory=list)


@dataclass
class GenerationConfig:
    max_tokens: int = 16384
    temperature: float = 0.7
    top_p: float = 0.8
    top_k: int = 20
    presence_penalty: float = 1.5
    reasoning: str = "off"


@dataclass
class ChatConfig:
    skill_file: str = ""
    max_tool_rounds: int = 8
    max_tool_rounds_buffer: int = 16   # a buffer instance's: its looks, plans step and refusals need more rounds
    docs: bool = True
    open_browser: bool = True

    def tool_rounds(self, mode: str) -> int:
        """The rounds of tools of one answer in this mode (prompt/modes.py): a buffer instance's own number."""
        return self.max_tool_rounds_buffer if mode == "buffer" else self.max_tool_rounds


@dataclass
class ClaudeConfig:
    claude_model: str = ""           # Claude Code's --model: an alias ("opus", "sonnet") or a full name; "" = the account's default
    claude_effort: str = ""          # Claude Code's --effort (EFFORTS); "" = the model's default
    claude_code_prompt: bool = True  # keep Claude Code's own system prompt and add the skill to it; false: the skill alone


@dataclass
class ServerConfig:
    host: str = "127.0.0.1"
    port: int = 8090
    tool_log: bool = True


@dataclass
class MaxConfig:
    send_port: int = 3000
    receive_port: int = 3001


@dataclass
class AlgoConfig:
    node: str = "node"
    verbose: bool = True               # after send_algorithm the model explains the algorithm and its parameters


@dataclass
class AudioConfig:
    tagger_model: str = "ced-base"       # a sound model of models/catalog.toml (or a Hugging Face repo): AudioSet labels
    clap_model: str = "laion-clap-freesound"  # a CLAP of models/catalog.toml: sound and words compared (Freesound's space)
    pitch_model: str = "penn"            # a pitch model of models/catalog.toml: the pitch of a sound, if it has one
    fx_model: str = "fxencoder-plusplus"  # an effects model of models/catalog.toml: how a sound was processed (style)
    database: str = ""                   # the sound database a buffer instance's code may read (audio_corpus):
                                         # a bachmcp.database file; empty: the one .db in databases/
    sound_analysis: bool = True        # describe the source (and result) of a buffer instance to the model
    plugin_scan: str = "once"          # the user's AU/VST3 plugins (allow_vst): "once" scanned at the first start
                                       # (once per installation), "start" looked at again at every start, "off" never;
                                       # by hand: python py/main.py plugins [--force]. Switches: <playground>/plugins/<name>.json
    freesound_api_key: str = ""        # https://freesound.org/apiv2/apply: "Client secret/Api key"
    freesound_client_id: str = ""      # the same page: "Client id" (for the login that downloads originals)
    freesound_redirect_uri: str = ""   # the credential's callback URL; empty: Freesound's own page that shows the code

    def model_path(self, name: str) -> str:
        """Where `download <name>` puts a sound model: models/audio/<its repo's name>. A name of
        models/catalog.toml is read there; anything else is taken for a repo."""
        name = name.strip()
        if not name:
            return ""
        from .utilities.download import load_catalog
        entry = load_catalog().get(name.lower())
        repo = entry.repo if entry is not None else name
        return os.path.join(AUDIO_MODELS_DIR, repo.split("/")[-1])


# Keys that are gone, and what took their place.
_REMOVED = {
    ("model", "backend"): "Bach reads it from the model",
    ("max", "buffer"): "each instance has its own file in the playground (set_playground from the patch)",
    ("algo", "dir"): "algorithms go to the playground (set_playground from the patch)",
    ("algo", "one_line_description"): "send_algorithm always asks for the // comment that opens the file",
    ("chat", "system_prompt"): "it is [claude] claude_code_prompt now",
}


@dataclass
class Config:
    model: ModelConfig = field(default_factory=ModelConfig)
    generation: GenerationConfig = field(default_factory=GenerationConfig)
    chat: ChatConfig = field(default_factory=ChatConfig)
    claude: ClaudeConfig = field(default_factory=ClaudeConfig)
    server: ServerConfig = field(default_factory=ServerConfig)
    max: MaxConfig = field(default_factory=MaxConfig)
    algo: AlgoConfig = field(default_factory=AlgoConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    source: str = ""

    # ── Derived values ──────────────────────────────────────────────────── #

    @property
    def url(self) -> str:
        """Where Bach answers: the chat page at /, the tools at /mcp."""
        return f"http://{self.server.host}:{self.server.port}"

    @property
    def mcp_url(self) -> str:
        return f"{self.url}/mcp"

    def headless_mcp_url(self, mode: str) -> str:
        """The tools of one mode ("score" or "algo") without the skill as instructions, for the
        `claude -p` Bach starts itself: it gets its instance's part of the skill as its system
        prompt instead, as the local model does."""
        return f"{self.url}/mcp/headless/{mode}"

    @property
    def model_path(self) -> str:
        """[model] model as the model server gets it: a local folder or file if there is one
        (in models/, or the path given), else the Hugging Face repo as written."""
        value = self.model.model.strip()
        if not value:
            return ""
        for candidate in (os.path.join(MODELS_DIR, value), _from_repo(value)):
            if os.path.exists(candidate):
                if os.path.isdir(candidate) and model_format(candidate) == "gguf":
                    return gguf_in(candidate)
                return candidate
        return _from_repo(value) if self.model_names_a_path else value

    @property
    def model_names_a_path(self) -> bool:
        """[model] model is written as a path (not a Hugging Face repo), whether or not it exists."""
        value = self.model.model.strip()
        return value.startswith(("/", "~", ".", "models/")) or value.lower().endswith(".gguf")

    @property
    def backend(self) -> str:
        """The runtime the model needs, read from the model itself, so it is never set by hand:
        "gguf" for a .gguf file or a folder with one, or a repo named GGUF or with a :QUANT;
        "mlx" for a folder of .safetensors weights, or any other repo."""
        if self.model_is_local:
            return model_format(self.model_path) or "mlx"
        value = self.model.model.strip()
        return "gguf" if ":" in value or "gguf" in value.lower() else "mlx"

    @property
    def model_is_local(self) -> bool:
        return bool(self.model_path) and os.path.exists(self.model_path)

    def skill_source(self) -> str:
        """The skill file with its mode markers: [chat] skill_file, else the built-in one,
        with the wording [algo] verbose chooses (see prompt/skill.py)."""
        from .prompt.skill import read_skill, with_built_in, with_verbosity
        if not self.chat.skill_file:
            return with_built_in(with_verbosity(read_skill(), self.algo.verbose), self.algo.verbose)
        path = _from_repo(self.chat.skill_file)
        try:
            return with_built_in(with_verbosity(read_skill(path), self.algo.verbose), self.algo.verbose)
        except OSError as exc:
            raise ConfigError(f"[chat] skill_file: cannot read {path} ({exc.strerror})") from None

    def system_prompt(self, mode: Optional[str] = None) -> str:
        """The skill for a mode ("score" or "algo", see prompt/modes.py), or all of it."""
        from .prompt.skill import skill_for
        return skill_for(self.skill_source(), mode)

    def check_model(self) -> None:
        """Raise ConfigError if [model] cannot start a model. Called only when one is started."""
        m = self.model
        if not m.model.strip():
            raise ConfigError("no model: [model] model in bachmcp.toml is empty. Get one with "
                              "`python py/main.py download <repo> --use`, or name a folder in models/")
        if self.model_is_local:
            if model_format(self.model_path) not in BACKENDS:
                raise ConfigError(f"{m.model} holds no model: no .safetensors (mlx) or .gguf (gguf) file in it")
        elif self.model_names_a_path:
            raise ConfigError(f"[model] model: no such file or folder {m.model} (models are in {MODELS_DIR})")
        if self.backend == "gguf" and self.generation.max_tokens >= m.context_size:
            raise ConfigError("[generation] max_tokens must be smaller than [model] context_size")


def model_format(path: str) -> str:
    """ "mlx" for a folder with .safetensors weights, "gguf" for a .gguf file or a folder with one, else ""."""
    if os.path.isfile(path):
        return "gguf" if path.lower().endswith(".gguf") else ""
    if not os.path.isdir(path):
        return ""
    names = os.listdir(path)
    if any(n.endswith(".safetensors") for n in names):
        return "mlx"
    if any(n.lower().endswith(".gguf") for n in names):
        return "gguf"
    return ""


def gguf_in(folder: str) -> str:
    """The .gguf file llama-server loads from a folder: the first part of a split model, or the only file."""
    files = sorted(n for n in os.listdir(folder) if n.lower().endswith(".gguf") and "mmproj" not in n.lower())
    return os.path.join(folder, files[0]) if files else folder


def _from_repo(path: str) -> str:
    """A path from bachmcp.toml: absolute as it is, otherwise relative to the repository."""
    path = os.path.expanduser(path)
    return path if os.path.isabs(path) else os.path.join(REPO_ROOT, path)


def set_key(path: str, section_name: str, key_name: str, value: str) -> None:
    """Set one text key of one section of bachmcp.toml, keeping every comment. Raises ConfigError
    when the file has no such key."""
    import re
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    section, done = "", False
    for i, line in enumerate(lines):
        header = re.match(r"\s*\[([^\]]+)\]", line)
        if header:
            section = header.group(1).strip()
            continue
        key = re.match(rf'(\s*{re.escape(key_name)}\s*=\s*)"[^"]*"', line)
        if section == section_name and key:
            lines[i] = f'{key.group(1)}"{value}"{line[key.end():]}'
            done = True
    if not done:
        raise ConfigError(f"could not find [{section_name}] {key_name} in {path}: set it by hand")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def _fill(section: Any, values: Any, name: str) -> None:
    if not isinstance(values, dict):
        raise ConfigError(f"[{name}] must be a table")
    known = {f.name: f for f in fields(section)}
    for key, value in values.items():
        if (name, key) in _REMOVED:
            raise ConfigError(f"[{name}] {key} is no longer set: {_REMOVED[name, key]}. Remove that line")
        if key not in known:
            raise ConfigError(f"[{name}] unknown key \"{key}\". Known keys: {', '.join(known)}")
        current = getattr(section, key)
        if isinstance(current, bool) != isinstance(value, bool):
            raise ConfigError(f"[{name}] {key} must be {'true or false' if isinstance(current, bool) else 'a value, not true/false'}")
        if isinstance(current, (int, float)) and not isinstance(current, bool):
            if not isinstance(value, (int, float)):
                raise ConfigError(f"[{name}] {key} must be a number, got {value!r}")
            value = type(current)(value)
        elif isinstance(current, str) and not isinstance(value, str):
            raise ConfigError(f"[{name}] {key} must be text in quotes, got {value!r}")
        elif isinstance(current, list) and not isinstance(value, list):
            raise ConfigError(f"[{name}] {key} must be a list, got {value!r}")
        setattr(section, key, value)


def load_config(path: str = "") -> Config:
    """Load bachmcp.toml, then bachmcp.local.toml beside it (if any) on top. A missing default file
    yields the built-in defaults."""
    explicit = bool(path)
    path = os.path.expanduser(path) if path else DEFAULT_CONFIG_PATH
    config = Config(source=path)
    if not os.path.exists(path):
        if explicit:
            raise ConfigError(f"config file not found: {path}")
        config.source = "(built-in defaults)"
        return config
    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"{path}: {exc}") from None

    sections = {f.name for f in fields(Config)} - {"source"}
    local = os.path.join(os.path.dirname(path), LOCAL_CONFIG_NAME)   # secrets, not in git: on top
    layers = [(path, data)]
    if os.path.exists(local):
        try:
            with open(local, "rb") as f:
                layers.append((local, tomllib.load(f)))
        except tomllib.TOMLDecodeError as exc:
            raise ConfigError(f"{local}: {exc}") from None
    for where, layer in layers:
        for name, values in layer.items():
            if name not in sections:
                raise ConfigError(f"{os.path.basename(where)}: unknown section [{name}]. "
                                  f"Known sections: {', '.join(sorted(sections))}")
            _fill(getattr(config, name), values, name)

    if config.generation.reasoning not in REASONING:
        raise ConfigError(f"[generation] reasoning must be \"off\" or \"on\", got {config.generation.reasoning!r}")
    if config.claude.claude_effort not in EFFORTS:
        raise ConfigError(f"[claude] claude_effort must be one of {', '.join(repr(e) for e in EFFORTS)}, got {config.claude.claude_effort!r}")
    return config


__all__ = ["Config", "ConfigError", "load_config", "set_key", "model_format", "REPO_ROOT", "MODELS_DIR", "AUDIO_MODELS_DIR", "BACKENDS"]
