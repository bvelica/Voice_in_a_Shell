# VoiceShell

VoiceShell is a tiny Linux voice-to-bash companion for running spoken shell
commands locally, safely, and with just enough paranoia.

`voiceshell` is a tiny Linux voice-to-bash companion.

Start it once, speak commands, let `voiceshell` normalize them, check them,
and send them to a persistent shell session. This is for when your hands are
busy or you cannot type.

Exit with `Ctrl+C`.

I am building this mostly for myself, but I hope it can be useful to others as well.

## Development

Install runtime dependencies:

```bash
venv/bin/pip install -r requirements.txt
venv/bin/pip install -e .
```

Run with microphone input:

```bash
venv/bin/voiceshell
```

Run with microphone and transcription progress:

```bash
venv/bin/voiceshell --debug
```

VoiceShell defaults to English and Moonshine's `tiny-streaming` model for low
latency. Optional tuning belongs in `~/.config/voiceshell/config.toml`, not CLI
flags.

Install test dependencies and run tests:

```bash
venv/bin/pip install -r requirements-dev.txt
venv/bin/python -m pytest tests -q
```
