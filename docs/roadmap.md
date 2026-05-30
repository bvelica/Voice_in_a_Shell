# Roadmap

## Milestone 1: Command Core

Build the Python CLI command path:

```text
Moonshine -> Processor -> Executor
```

This makes the dangerous and important parts testable around the audio layer.

## Milestone 2: Moonshine Integration

Add Moonshine as the local speech-to-text adapter.

```text
microphone -> Moonshine -> transcript
```

The rest of the system should not depend directly on Moonshine internals.

Status: initial microphone integration is wired through Moonshine's Python
`MicTranscriber`.

## Milestone 3: Processor Rules

Add literal speech-to-shell processor rules.

Examples:

```text
ell ess -> ls
dash el ah -> -la
pipe -> |
quote -> '
double quote -> "
slash -> /
dot -> .
```

Rules should be simple, inspectable, and later configurable if needed.

## Milestone 4: Policy Configuration

Keep built-in processor danger defaults plus user policy config.

Start small. Do not attempt to classify every possible dangerous command.

## Milestone 5: Usable CLI

Provide a minimal command-line interface for everyday use.

Possible commands:

```text
voiceshell
voiceshell --debug
```
