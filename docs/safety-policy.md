# Processor Safety Policy

VoiceShell should not try to protect the user from every possible mistake.

The processor safety policy exists to catch clearly dangerous commands while
preserving the user's control. The user is allowed to make risky choices.

## Principles

- Default toward running commands the user intentionally spoke.
- Keep built-in rules small and transparent.
- Avoid global confirmation gates.
- Avoid hidden command rewriting.
- Explain blocked or delayed commands with concrete reasons.
- Let users configure their own policy.

## Configurable Policy

The policy should be loaded from a plain user-editable file, probably:

```text
~/.config/voiceshell/policy.toml
```

TOML is the preferred starting format because it is readable and common in
Python tooling.

Example shape:

```toml
[policy]
default = "run"

blocked_patterns = [
  "rm -rf /",
  "rm -rf *",
  "curl * | sh",
  "wget * | bash",
  "mkfs*",
  "dd if=*",
]

confirm_patterns = [
  "rm *",
  "git clean *",
  "docker system prune *",
]
```

The exact format can change during implementation, but the important decision is
that policy must not be hardcoded only in Python code.

## Confirmation

Confirmation should not be required for normal commands.

The project may support a `confirm` policy action, but it should be configured
explicitly by policy. The default experience should stay fast and direct.
