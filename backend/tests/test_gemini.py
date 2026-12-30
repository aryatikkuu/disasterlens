"""Answers and reading aloud, with a stand-in for Gemini."""

import base64
from types import SimpleNamespace

import httpx2
import pytest
from google.genai import errors
from pydantic import BaseModel

from app.ai.gemini import REST, AgentModels, AiFailed, AiUnavailable, Gemini
from app.clock import now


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


class Reply(BaseModel):
    text: str


class FakeModels:
    """Stands in for Gemini's client: the first model fails, and the rest answer."""

    def __init__(self, error: Exception):
        self._error = error
        self.models = self

    def generate_content(self, model: str, **request) -> SimpleNamespace:
        if model == "first-model":
            raise self._error
        return SimpleNamespace(parsed=Reply(text="Be ready."))


def gemini(client: FakeVoice | FakeModels | None, log: list) -> Gemini:
    made = Gemini(["first-model", "backup-model"], "voice-model", SimpleNamespace(record=lambda **entry: log.append(entry)), enabled=False)
    made._client = client
    return made


@pytest.mark.parametrize("error", [errors.APIError(429, {}), httpx2.ReadTimeout("too slow")])
def test_the_backup_model_answers_when_the_first_is_over_its_limit_or_too_slow(error):
    log = []
    assert gemini(FakeModels(error), log).ask("rumour", "Is it true?", Reply, "the data").text == "Be ready."
    [entry] = log
    assert entry["model"] == "backup-model"


def test_a_model_that_failed_is_asked_last_for_a_while(monkeypatch):
    made = gemini(FakeModels(httpx2.ReadTimeout("too slow")), [])
    made.ask("rumour", "Is it true?", Reply, "the data")
    assert made.in_order() == ["backup-model", "first-model"]
    monkeypatch.setattr("app.ai.gemini.now", lambda: now() + REST)
    assert made.in_order() == ["first-model", "backup-model"]


def test_the_assistant_stops_asking_a_model_that_failed():
    made = gemini(None, [])
    models = AgentModels(made)
    assert not models._should_fall_back(errors.APIError(400, {}))
    assert made.in_order()[0] == "first-model"
    assert models._should_fall_back(httpx2.ReadTimeout("too slow"))
    assert made.in_order()[0] == "backup-model"


def test_the_backup_model_is_not_asked_about_a_bad_request():
    with pytest.raises(errors.APIError):
        gemini(FakeModels(errors.APIError(400, {})), []).ask("rumour", "Is it true?", Reply, "the data")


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
