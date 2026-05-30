from voiceshell.transcriber import MoonshineConfig, MoonshineTranscriber


def test_transcriber_stop_request_wakes_listener_without_starting_mic() -> None:
    transcriber = MoonshineTranscriber(MoonshineConfig())
    transcriber.request_stop()
    assert transcriber.listen_once() is None
