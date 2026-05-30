from pathlib import Path

from voiceshell.config import AppConfig


def test_uses_defaults_when_config_is_missing(tmp_path: Path) -> None:
    config = AppConfig.load(tmp_path / "missing.toml")
    assert config.language == "en"
    assert config.model == "tiny-streaming"
    assert config.mic_device is None
    assert config.load_shell_vocabulary


def test_loads_optional_config(tmp_path: Path) -> None:
    config_path = tmp_path / "config.toml"
    config_path.write_text(
        """
[moonshine]
language = "en"
model = "auto"
mic_device = 3
update_interval = 0.5

[processor]
load_shell_vocabulary = false

[policy]
path = "~/custom-policy.toml"
""".strip(),
        encoding="utf-8",
    )

    config = AppConfig.load(config_path)
    assert config.model == "auto"
    assert config.mic_device == 3
    assert config.update_interval == 0.5
    assert config.policy_path == Path("~/custom-policy.toml").expanduser()
    assert not config.load_shell_vocabulary
