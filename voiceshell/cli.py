import argparse
import os
import signal
import select
import sys
import threading

from .config import AppConfig, default_config_path
from .executor import Executor
from .processor import Processor
from .transcriber import MoonshineConfig, MoonshineTranscriber


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="voiceshell",
        description="Run spoken shell commands in a persistent local shell.",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Print microphone and transcription progress.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    stdin_watcher_stop = threading.Event()
    previous_sigint = signal.getsignal(signal.SIGINT)
    previous_sigterm = signal.getsignal(signal.SIGTERM)
    interrupted = False
    transcriber: MoonshineTranscriber | None = None
    executor: Executor | None = None

    def handle_interrupt(signum: int, frame: object) -> None:
        nonlocal interrupted
        if interrupted:
            print("\nVoiceShell force stopped.", flush=True)
            os._exit(128 + signum)

        interrupted = True
        print("\nVoiceShell stopping...", flush=True)
        raise KeyboardInterrupt

    try:
        signal.signal(signal.SIGINT, handle_interrupt)
        signal.signal(signal.SIGTERM, handle_interrupt)
        signal.siginterrupt(signal.SIGINT, True)
        signal.siginterrupt(signal.SIGTERM, True)
        _start_stdin_interrupt_watcher(stdin_watcher_stop)

        config = AppConfig.load()
        processor = Processor.load(
            config.policy_path,
            load_shell_vocabulary=config.load_shell_vocabulary,
        )
        transcriber = MoonshineTranscriber(
            MoonshineConfig(
                language=config.language,
                model=config.model,
                device=config.mic_device,
                update_interval=config.update_interval,
                debug=args.debug,
            )
        )

        executor = Executor()

        print("VoiceShell started. Press Ctrl+C to exit.", flush=True)
        if args.debug:
            print(f"debug: config: {default_config_path()}", flush=True)
            print(f"debug: language={config.language} model={config.model}", flush=True)
            if processor.command_vocabulary is not None:
                print(
                    f"debug: command vocabulary={len(processor.command_vocabulary)}",
                    flush=True,
                )
        while True:
            print("listening...", flush=True)
            transcript = transcriber.listen_once()
            if transcript is None:
                break

            result = processor.process(transcript)
            print(f"heard: {transcript}", flush=True)
            print(f"cmd:   {result.command}", flush=True)
            print(f"processor: {result.action} ({result.reason})", flush=True)

            if result.action == "block":
                continue

            if result.action == "confirm":
                answer = input("run? [y/N] ").strip().lower()
                if answer not in {"y", "yes"}:
                    continue

            executor.run(result.command)
    except KeyboardInterrupt:
        pass
    finally:
        stdin_watcher_stop.set()
        try:
            if transcriber is not None:
                transcriber.close()
            if executor is not None:
                executor.close()
        finally:
            signal.signal(signal.SIGINT, previous_sigint)
            signal.signal(signal.SIGTERM, previous_sigterm)

    print()
    print("VoiceShell stopped.", flush=True)
    return 0


def _start_stdin_interrupt_watcher(stop_event: threading.Event) -> None:
    if not sys.stdin.isatty():
        return

    def watch_stdin() -> None:
        fd = sys.stdin.fileno()
        while not stop_event.is_set():
            try:
                readable, _, _ = select.select([fd], [], [], 0.2)
            except OSError:
                return

            if not readable:
                continue

            try:
                data = os.read(fd, 1)
            except OSError:
                return

            if data == b"\x03":
                os.kill(os.getpid(), signal.SIGINT)

    threading.Thread(target=watch_stdin, daemon=True).start()
