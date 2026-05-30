from __future__ import annotations

import fnmatch
import os
import re
import shutil
import subprocess
import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import bashlex


PHRASE_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    ("ell ess", "ls"),
    ("dash", "-"),
    ("hyphen", "-"),
    ("minus", "-"),
    ("pipe", "|"),
    ("double quote", '"'),
    ("quote", "'"),
    ("slash", "/"),
    ("backslash", "\\"),
    ("dot", "."),
    ("star", "*"),
    ("asterisk", "*"),
    ("tilde", "~"),
    ("dollar", "$"),
    ("ampersand", "&"),
)

LETTER_REPLACEMENTS: dict[str, str] = {
    "ah": "a",
    "ay": "a",
    "bee": "b",
    "be": "b",
    "cee": "c",
    "see": "c",
    "dee": "d",
    "ee": "e",
    "eff": "f",
    "gee": "g",
    "aitch": "h",
    "eye": "i",
    "jay": "j",
    "kay": "k",
    "el": "l",
    "ell": "l",
    "em": "m",
    "en": "n",
    "oh": "o",
    "pee": "p",
    "cue": "q",
    "queue": "q",
    "are": "r",
    "ess": "s",
    "tee": "t",
    "you": "u",
    "vee": "v",
    "double you": "w",
    "ex": "x",
    "why": "y",
    "zed": "z",
    "zee": "z",
}

SHELL_BUILTINS = {
    "alias",
    "bg",
    "bind",
    "break",
    "builtin",
    "caller",
    "cd",
    "command",
    "compgen",
    "complete",
    "compopt",
    "continue",
    "declare",
    "dirs",
    "disown",
    "echo",
    "enable",
    "eval",
    "exec",
    "exit",
    "export",
    "false",
    "fc",
    "fg",
    "getopts",
    "hash",
    "help",
    "history",
    "jobs",
    "kill",
    "let",
    "local",
    "logout",
    "mapfile",
    "popd",
    "printf",
    "pushd",
    "pwd",
    "read",
    "readarray",
    "readonly",
    "return",
    "set",
    "shift",
    "shopt",
    "source",
    "suspend",
    "test",
    "times",
    "trap",
    "true",
    "type",
    "typeset",
    "ulimit",
    "umask",
    "unalias",
    "unset",
    "wait",
}

DEFAULT_BLOCKED_PATTERNS = (
    "rm -rf /",
    "rm -rf /*",
    "rm -rf *",
    "mkfs*",
    "dd if=*",
    "curl * | sh",
    "curl * | bash",
    "wget * | sh",
    "wget * | bash",
)

DEFAULT_CONFIRM_PATTERNS: tuple[str, ...] = ()
VALID_ACTIONS = {"run", "confirm", "block"}


@dataclass(frozen=True)
class ProcessResult:
    action: str
    command: str
    reason: str


@dataclass(frozen=True)
class Processor:
    default: str = "run"
    blocked_patterns: tuple[str, ...] = DEFAULT_BLOCKED_PATTERNS
    confirm_patterns: tuple[str, ...] = DEFAULT_CONFIRM_PATTERNS
    command_vocabulary: frozenset[str] | None = None

    @classmethod
    def load(cls, policy_path: Path, load_shell_vocabulary: bool = True) -> "Processor":
        command_vocabulary = build_command_vocabulary(load_shell_vocabulary)
        if not policy_path.exists():
            return cls(command_vocabulary=command_vocabulary)

        with policy_path.open("rb") as config_file:
            raw_config = tomllib.load(config_file)

        raw_policy = raw_config.get("policy", {})
        default = raw_policy.get("default", "run")
        if default not in VALID_ACTIONS:
            raise ValueError(f"invalid policy.default: {default}")

        return cls(
            default=default,
            blocked_patterns=tuple(
                raw_policy.get("blocked_patterns", DEFAULT_BLOCKED_PATTERNS)
            ),
            confirm_patterns=tuple(
                raw_policy.get("confirm_patterns", DEFAULT_CONFIRM_PATTERNS)
            ),
            command_vocabulary=command_vocabulary,
        )

    def process(self, transcript: str) -> ProcessResult:
        command = _normalize(transcript)
        if not command:
            return ProcessResult("block", command, "empty transcript")

        try:
            parsed = bashlex.parse(command)
        except bashlex.errors.ParsingError as error:
            return ProcessResult("block", command, f"shell parse error: {error}")

        unknown_command = _first_unknown_command(parsed, self.command_vocabulary)
        if unknown_command is not None:
            return ProcessResult(
                "block",
                command,
                f"unknown command from transcript: {unknown_command}",
            )

        for pattern in self.blocked_patterns:
            if fnmatch.fnmatchcase(command, pattern):
                return ProcessResult("block", command, f"matched blocked pattern: {pattern}")

        for pattern in self.confirm_patterns:
            if fnmatch.fnmatchcase(command, pattern):
                return ProcessResult(
                    "confirm",
                    command,
                    f"matched confirm pattern: {pattern}",
                )

        return ProcessResult(self.default, command, "default policy")


def _normalize(transcript: str) -> str:
    command = transcript.strip().lower()
    if not command:
        return ""
    command = _strip_stt_punctuation(command)

    for spoken, token in PHRASE_REPLACEMENTS:
        command = re.sub(
            rf"\b{re.escape(spoken)}\b",
            lambda match, token=token: token,
            command,
        )

    words = command.split()
    normalized_words = [LETTER_REPLACEMENTS.get(word, word) for word in words]
    command = _collapse_flag_letters(normalized_words)

    command = re.sub(r"\s+([|&;])\s+", r" \1 ", command)
    command = re.sub(r"\s+", " ", command)
    return command.strip()


def _strip_stt_punctuation(command: str) -> str:
    command = re.sub(r"(?<=\w)[,!?]+(?=\s|$)", "", command)
    command = re.sub(r"(?<=\w)\.+(?=\s|$)", "", command)
    return command


def _collapse_flag_letters(words: list[str]) -> str:
    collapsed: list[str] = []
    index = 0
    while index < len(words):
        word = words[index]
        if word == "-":
            flag = "-"
            index += 1
            while index < len(words) and re.fullmatch(r"[a-z]", words[index]):
                flag += words[index]
                index += 1
            collapsed.append(flag)
            continue

        collapsed.append(word)
        index += 1

    return " ".join(collapsed)


@lru_cache(maxsize=2)
def build_command_vocabulary(load_shell_vocabulary: bool = True) -> frozenset[str]:
    commands = set(SHELL_BUILTINS)
    commands.update(_path_commands())
    if load_shell_vocabulary:
        commands.update(_shell_commands())
    return frozenset(command for command in commands if command)


def _path_commands() -> set[str]:
    commands: set[str] = set()
    seen_paths: set[Path] = set()
    for path_entry in os.environ.get("PATH", "").split(os.pathsep):
        if not path_entry:
            continue

        path = Path(path_entry).expanduser()
        if _should_skip_path_entry(path):
            continue
        try:
            resolved_path = path.resolve()
        except OSError:
            continue
        if resolved_path in seen_paths:
            continue
        seen_paths.add(resolved_path)

        path = resolved_path
        if not path.is_dir():
            continue

        try:
            for entry in os.scandir(path):
                if entry.is_file() and os.access(entry.path, os.X_OK):
                    commands.add(entry.name)
        except OSError:
            continue
    return commands


def _shell_commands() -> set[str]:
    try:
        completed = subprocess.run(
            ["/bin/bash", "-ic", "compgen -c"],
            check=False,
            capture_output=True,
            text=True,
            timeout=1,
        )
    except subprocess.TimeoutExpired:
        return set()

    if completed.returncode != 0:
        return set()

    return {
        line.strip()
        for line in completed.stdout.splitlines()
        if _looks_like_command_name(line.strip())
    }


def _first_unknown_command(
    nodes: list[object], command_vocabulary: frozenset[str] | None
) -> str | None:
    for command_name in _command_names(nodes):
        if not _is_known_command(command_name, command_vocabulary):
            return command_name
    return None


def _command_names(nodes: list[object]) -> list[str]:
    names: list[str] = []
    for node in nodes:
        _collect_command_names(node, names)
    return names


def _collect_command_names(node: object, names: list[str]) -> None:
    if getattr(node, "kind", None) == "command":
        for part in getattr(node, "parts", []):
            if getattr(part, "kind", None) == "assignment":
                continue
            if getattr(part, "kind", None) == "word":
                names.append(part.word)
                return

    for part in getattr(node, "parts", []):
        _collect_command_names(part, names)


def _is_known_command(
    command_name: str, command_vocabulary: frozenset[str] | None
) -> bool:
    if command_vocabulary is not None and command_name in command_vocabulary:
        return True
    if _looks_like_assignment(command_name):
        return True
    if "/" in command_name:
        return True
    if command_vocabulary is not None:
        return False
    return command_name in SHELL_BUILTINS or shutil.which(command_name) is not None


def _looks_like_assignment(value: str) -> bool:
    return re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", value) is not None


def _looks_like_command_name(value: str) -> bool:
    return re.fullmatch(r"[A-Za-z0-9_@%+=:,./-]+", value) is not None


def _should_skip_path_entry(path: Path) -> bool:
    return path.parts[:2] == ("/", "mnt")
