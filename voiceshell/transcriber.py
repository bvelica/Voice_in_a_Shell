from __future__ import annotations

import queue
import threading
from dataclasses import dataclass


@dataclass(frozen=True)
class MoonshineConfig:
    language: str = "en"
    model: str = "tiny-streaming"
    device: int | None = None
    update_interval: float = 0.25
    debug: bool = False


class MoonshineTranscriber:
    def __init__(self, config: MoonshineConfig) -> None:
        self._config = config
        self._events: queue.Queue[str | Exception | None] = queue.Queue()
        self._stop_requested = threading.Event()
        self._mic_transcriber = None
        self._started = False

    def listen_once(self) -> str | None:
        if self._stop_requested.is_set():
            return None

        self._ensure_started()

        while True:
            if self._stop_requested.is_set():
                return None

            try:
                event = self._events.get(timeout=2)
            except queue.Empty:
                self._debug("waiting for speech...")
                continue

            if event is None:
                return None

            if isinstance(event, Exception):
                raise event

            transcript = event.strip()
            if transcript:
                return transcript

    def request_stop(self) -> None:
        self._stop_requested.set()
        self._events.put(None)

    def close(self, timeout: float = 2.0) -> None:
        self.request_stop()
        if self._mic_transcriber is None:
            return

        mic_transcriber = self._mic_transcriber

        def stop_and_close() -> None:
            if self._started:
                try:
                    mic_transcriber.stop()
                except Exception as error:
                    self._debug(f"mic stop failed: {error}")
            try:
                mic_transcriber.close()
            except Exception as error:
                self._debug(f"mic close failed: {error}")

        close_thread = threading.Thread(target=stop_and_close, daemon=True)
        close_thread.start()
        close_thread.join(timeout)
        if close_thread.is_alive():
            self._debug("mic close timed out")

        self._started = False
        self._mic_transcriber = None

    def _ensure_started(self) -> None:
        if self._started:
            return

        from moonshine_voice import get_model_for_language, string_to_model_arch
        from moonshine_voice.mic_transcriber import MicTranscriber
        from moonshine_voice.transcriber import Error, LineCompleted, LineStarted, LineTextChanged

        wanted_model_arch = None
        if self._config.model != "auto":
            wanted_model_arch = string_to_model_arch(self._config.model)

        self._debug("loading Moonshine model...")
        model_path, model_arch = get_model_for_language(
            wanted_language=self._config.language,
            wanted_model_arch=wanted_model_arch,
        )
        self._debug(f"model ready: {model_arch.name} at {model_path}")
        mic_transcriber = MicTranscriber(
            model_path=model_path,
            model_arch=model_arch,
            update_interval=self._config.update_interval,
            device=self._config.device,
        )

        def listener(event: object) -> None:
            if self._stop_requested.is_set():
                return

            if isinstance(event, LineCompleted):
                self._debug(f"complete: {event.line.text}")
                self._events.put(event.line.text)
            elif isinstance(event, LineTextChanged):
                self._debug(f"partial: {event.line.text}")
            elif isinstance(event, LineStarted):
                self._debug("speech detected")
            elif isinstance(event, Error):
                self._events.put(event.error)

        mic_transcriber.add_listener(listener)
        print("mic: starting", flush=True)
        mic_transcriber.start()
        print("mic: ready", flush=True)
        self._mic_transcriber = mic_transcriber
        self._started = True

    def _debug(self, message: str) -> None:
        if self._config.debug:
            print(f"debug: {message}", flush=True)
