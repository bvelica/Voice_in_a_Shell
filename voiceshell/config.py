from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path


DEFAULT_POLICY_PATH = Path.home() / ".config" / "voiceshell" / "policy.toml"


@dataclass(frozen=True)
class AppConfig:
    language: str = "en"
    model: str = "tiny-streaming"
    mic_device: int | None = None
    update_interval: float = 0.25
    policy_path: Path = DEFAULT_POLICY_PATH
    load_shell_vocabulary: bool = True

    @classmethod
    def load(cls, path: Path | None = None) -> "AppConfig":
        config_path = path or default_config_path()
        if not config_path.exists():
            return cls()

        with config_path.open("rb") as config_file:
            raw_config = tomllib.load(config_file)

        moonshine = raw_config.get("moonshine", {})
        processor = raw_config.get("processor", {})
        policy = raw_config.get("policy", {})

        policy_path = policy.get("path")
        return cls(
            language=moonshine.get("language", "en"),
            model=moonshine.get("model", "tiny-streaming"),
            mic_device=moonshine.get("mic_device"),
            update_interval=float(moonshine.get("update_interval", 0.25)),
            policy_path=Path(policy_path).expanduser()
            if policy_path
            else DEFAULT_POLICY_PATH,
            load_shell_vocabulary=bool(processor.get("load_shell_vocabulary", True)),
        )


def default_config_path() -> Path:
    return Path.home() / ".config" / "voiceshell" / "config.toml"
