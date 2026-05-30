# Project Rules

1. Follow the Unix philosophy: do one thing and do it well.

VoiceShell is a literal voice-to-shell companion. It should turn spoken shell
commands into shell commands, then run them locally. It is not a general
assistant, an intent engine, or a natural-language task planner.

Keep the runtime shape simple:

1. Moonshine hears speech.
2. Processor cleans/translates speech, checks whether it is a real command, and
   applies the narrow danger policy.
3. Executor runs accepted commands in a persistent local shell.

Do not translate vague requests like "show me Python files modified today" into
invented commands. The user should speak the command they mean to run, and
VoiceShell should preserve that intent as directly as possible.

Safety checks should be explicit and narrow. Avoid paternalistic workflows,
global confirmation gates, or hidden command rewriting. If a command is blocked
or delayed, the reason should be concrete and visible.

The safety policy must be user-configurable. Keep built-in defaults small and
transparent, then load additional allow/block rules from a plain configuration
file so users can adapt VoiceShell to their own shell habits and risk tolerance.
Prefer a readable format such as TOML or YAML over policy embedded directly in
code.

The CLI command is `voiceshell`. The user should start it once and remain inside
its prompt while issuing spoken shell commands. `Ctrl+C` should cleanly stop the
program and tear down the persistent shell session.

Build v1 as a Python CLI. Do not put FastAPI, an HTTP server, a web frontend, or
a database in the core command path unless the product direction changes. The
low-latency path should stay in one local process: microphone input, Moonshine
speech-to-text, processor, and shell execution.

Keep the CLI minimal. Normal use should be `voiceshell`. The only regular CLI
flag should be `--debug` for troubleshooting microphone and transcription
progress. Put optional tuning such as language, Moonshine model, microphone
device, update interval, and policy path in `~/.config/voiceshell/config.toml`.
