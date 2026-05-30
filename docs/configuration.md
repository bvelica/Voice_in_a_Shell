# Configuration

Normal use should not require flags:

```text
voiceshell
```

The only regular CLI flag is:

```text
voiceshell --debug
```

Use `--debug` when checking whether the microphone, Moonshine model, or
transcription stream is doing work.

Optional tuning belongs in:

```text
~/.config/voiceshell/config.toml
```

Example:

```toml
[moonshine]
language = "en"
model = "tiny-streaming"
update_interval = 0.25
# mic_device = 3

[processor]
load_shell_vocabulary = true

[policy]
path = "~/.config/voiceshell/policy.toml"
```

Defaults should be good enough for the first version:

- English transcription
- Moonshine `tiny-streaming`
- system default microphone
- command vocabulary from Bash builtins, `PATH`, and `compgen -c`
- `~/.config/voiceshell/policy.toml`

VoiceShell skips `/mnt/...` PATH entries when building the local command
vocabulary. This keeps WSL systems from spending a long time scanning Windows
PATH directories. If `compgen -c` is slow or shell startup is noisy, the
processor falls back to the builtins and local PATH vocabulary.
