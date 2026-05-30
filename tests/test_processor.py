from pathlib import Path

from voiceshell.processor import Processor, build_command_vocabulary


def test_processes_spoken_ls_flags() -> None:
    result = Processor().process("ell ess dash el ah")
    assert result.action == "run"
    assert result.command == "ls -la"


def test_processes_pipe() -> None:
    result = Processor().process("ell ess pipe grep py")
    assert result.action == "run"
    assert result.command == "ls | grep py"


def test_strips_stt_sentence_punctuation() -> None:
    assert Processor().process("History.").command == "history"
    assert Processor().process("First,").command == "first"


def test_normalizes_minus_as_dash() -> None:
    result = Processor().process("ell ess minus el")
    assert result.action == "run"
    assert result.command == "ls -l"


def test_blocks_unknown_transcript_command() -> None:
    result = Processor().process("first")
    assert result.action == "block"
    assert "unknown command" in result.reason


def test_blocks_bad_moonshine_transcript() -> None:
    result = Processor().process("Alice minus Alarty.")
    assert result.action == "block"
    assert result.command == "alice - alarty"


def test_allows_shell_builtin() -> None:
    result = Processor().process("history")
    assert result.action == "run"


def test_blocks_dangerous_command() -> None:
    result = Processor().process("rm -rf star")
    assert result.action == "block"
    assert result.command == "rm -rf *"


def test_blocks_shell_parse_error() -> None:
    result = Processor().process("echo 'unterminated")
    assert result.action == "block"
    assert "shell parse error" in result.reason


def test_loads_policy_config(tmp_path: Path) -> None:
    policy_path = tmp_path / "policy.toml"
    policy_path.write_text(
        """
[policy]
default = "run"
blocked_patterns = ["git clean *"]
confirm_patterns = ["rm *"]
""".strip(),
        encoding="utf-8",
    )

    processor = Processor.load(policy_path, load_shell_vocabulary=False)
    assert processor.process("git clean -fd").action == "block"
    assert processor.process("rm file.txt").action == "confirm"


def test_uses_custom_command_vocabulary() -> None:
    processor = Processor(command_vocabulary=frozenset({"customcmd"}))
    assert processor.process("customcmd").action == "run"
    assert processor.process("missingcmd").action == "block"


def test_command_vocabulary_includes_basic_commands() -> None:
    vocabulary = build_command_vocabulary(load_shell_vocabulary=False)
    assert "cd" in vocabulary
    assert "ls" in vocabulary
