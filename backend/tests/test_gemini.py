"""Reading a text aloud, with a stand-in for Gemini."""

import base64
from types import SimpleNamespace

import pytest

from app.ai.gemini import AiFailed, AiUnavailable, Gemini


class FakeVoice:
    """Stands in for Gemini's client: answers with one sound, or fails."""

    def __init__(self, sound: bytes | None = None):
        self._sound = sound
        self.calls = 0
        self.interactions = self

    def create(self, **request) -> SimpleNamespace:
        self.calls += 1
        if self._sound is None:
            raise OSError("limit reached")
        return SimpleNamespace(output_audio=SimpleNamespace(data=base64.b64encode(self._sound).decode()))


def gemini(client: FakeVoice | None, log: list) -> Gemini:
    made = Gemini("text-model", "voice-model", SimpleNamespace(record=lambda **entry: log.append(entry)), enabled=False)
    made._client = client
    return made


def test_a_text_is_read_aloud_once_and_logged():
    voice, log = FakeVoice(b"RIFF"), []
    reader = gemini(voice, log)
    assert reader.speak("Be ready.") == reader.speak("Be ready.") == b"RIFF"
    assert voice.calls == 1
    [entry] = log
    assert (entry["kind"], entry["model"], entry["prompt"]) == ("speech", "voice-model", "Be ready.")


def test_a_failure_is_said_and_not_remembered():
    voice = FakeVoice()
    reader = gemini(voice, [])
    for _ in range(2):
        with pytest.raises(AiFailed):
            reader.speak("Be ready.")
    assert voice.calls == 2


def test_without_a_key_nothing_is_read():
    with pytest.raises(AiUnavailable):
        gemini(None, []).speak("Be ready.")
