# Project Direction

VoiceShell is a tiny Linux voice-to-shell companion.

The project follows the Unix philosophy: do one thing and do it well. VoiceShell
should take spoken shell commands, turn them into shell commands, and run them
locally.

## What It Is

- A local-first tool for hands-free shell use.
- A literal voice-to-shell bridge.
- A small, composable command-line program.
- A tool for users who already know what command they want to run.

## What It Is Not

- Not a general AI assistant.
- Not a natural-language task planner.
- Not an intent engine that invents shell commands.
- Not a replacement for knowing shell commands.

For example, this is in scope:

```text
User says: ell ess dash el ah
Command:   ls -la
```

This is out of scope:

```text
User says: show me Python files modified today
Command:   find . -name '*.py' -mtime 0
```

The user should speak the command they mean to run. VoiceShell should preserve
that intent as directly as possible.
