# Architecture

The intended runtime has three layers:

```text
Moonshine -> Processor -> Executor
```

## Runtime Model

The user starts the app once:

```text
voiceshell
```

After that, they remain inside a VoiceShell prompt and speak shell commands. The
spoken command is transcribed, normalized, checked by policy, and sent to an
actual persistent Linux shell.

`Ctrl+C` should cleanly exit VoiceShell and tear down the shell session.

## Implementation Shape

Build v1 as a Python CLI, not a web service.

The low-latency path should stay inside one local process:

```text
Python CLI
  -> Moonshine
  -> Processor
  -> Executor
```

Do not use FastAPI, an HTTP server, a frontend, or a database in the core path
unless the product direction changes. Those tools may become useful later for a
remote UI or browser interface, but they are unnecessary for the first working
VoiceShell.

The CLI should stay minimal:

```text
voiceshell
voiceshell --debug
```

Use `~/.config/voiceshell/config.toml` for optional tuning instead of growing
command-line flags.

## Components

### Moonshine

Use Moonshine as the local speech-to-text engine.

This component should only produce text from audio. It should not decide what
the command means, whether it is valid, or whether it is dangerous.

VoiceShell defaults to Moonshine's `tiny-streaming` model for low latency. The
configuration file can select another model later if needed.

### Processor

The processor turns Moonshine transcript text into a shell command decision.

It owns:

- command-oriented text cleanup
- literal speech-to-shell replacements
- shell parsing
- checking whether the command exists
- configurable danger rules

Command vocabulary comes from Bash builtins, executables on `PATH`, and,
when enabled, `bash -ic 'compgen -c'` so aliases and shell functions can be
recognized without parsing user startup files directly.

The vocabulary builder skips `/mnt/...` PATH entries to avoid slow WSL scans and
falls back cleanly if interactive shell startup is slow or noisy.

Examples:

```text
ell ess dash el ah -> ls -la
pipe -> |
quote hello quote -> 'hello'
```

If the first command word is not a known shell builtin, an executable available
on `PATH`, an assignment, or an explicit path, VoiceShell should not run it.

This catches bad speech-to-text output like:

```text
First,
Alice minus Alarty.
Unless minus L..
```

The processor should be literal and predictable. Avoid transforming broad
natural-language requests into invented commands.

### Executor

The executor runs accepted commands in a persistent local shell session.

This lets normal shell state work as expected:

```text
cd project
export FOO=bar
git status
```

Stateful shell behavior is part of the product.
