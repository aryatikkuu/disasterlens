"""The one door to Gemini. Every answer is logged with what it was based on."""

import base64
import logging
from collections.abc import Sequence
from functools import lru_cache
from typing import TypeVar

from google import genai
from google.adk.models import FallbackModel
from google.genai import errors, types
from pydantic import BaseModel

from ..config import HOTLINES
from ..services.records import AuditLog

log = logging.getLogger(__name__)

Answer = TypeVar("Answer", bound=BaseModel)

# The ground rules for every AI feature, so they cannot drift apart.
RULES = f"""You help Sri Lanka's Disaster Management Centre keep people safe from floods.
- Use only the facts you are given or get from your tools. Never invent water levels, rain amounts,
  places, times or other numbers, and keep every number exactly as given.
- If the facts do not answer something, say so plainly instead of guessing.
- Write for someone scared and in a hurry: short, calm sentences in everyday words a child could
  follow, in the language asked for. Put what to do first. No jargon (no "gauge", "return period",
  "inundation"); say "river level", "a very big flood", "water".
- If someone may be in danger now, give them the emergency numbers:
  {", ".join(f"{number} ({name})" for number, name in HOTLINES.items())}."""


SPEECH_STYLE = "calm, clear and slow, like a public safety announcement"


class AiUnavailable(RuntimeError):
    """Raised when no Gemini key is set. The data features keep working without one."""


class AiFailed(RuntimeError):
    """Raised when Gemini could not do what was asked."""


class Gemini:
    """Asks Gemini for answers in a fixed shape (a pydantic model), or to read a text aloud, and logs each one.
    If a model is busy or over its limit, the next one in `models` answers instead."""

    def __init__(self, models: list[str], speech_model: str, audit: AuditLog, enabled: bool):
        self.models = models
        self._speech_model = speech_model
        self._audit = audit
        self._client = genai.Client() if enabled else None  # reads the key from the environment

    def ask(
        self, kind: str, prompt: str, shape: type[Answer], source: str,
        files: Sequence[types.Part] = (), asked: str = "",
    ) -> Answer:
        """Send the prompt (and any files), return the parsed answer, and log it. `asked` is the
        person's own question, if it answers one."""
        config = types.GenerateContentConfig(
            system_instruction=RULES, response_mime_type="application/json", response_schema=shape
        )
        model, response = self._generate([*files, prompt], config)
        answer = response.parsed or shape.model_validate_json(response.text)
        self.log(kind, model, source, prompt, answer.model_dump_json(), asked)
        return answer

    def _generate(
        self, contents: list, config: types.GenerateContentConfig
    ) -> tuple[str, types.GenerateContentResponse]:
        """Try each model in turn, as Google's FallbackModel does for the assistant. Returns the
        name of the one that answered, and its answer."""
        client = self.ready()
        *firsts, last = self.models
        for model in firsts:
            try:
                return model, client.models.generate_content(model=model, contents=contents, config=config)
            except errors.APIError as error:
                if error.code not in FallbackModel.DEFAULT_STATUS_CODES:
                    raise
                log.warning("%s failed (%s), so the next model is asked", model, error.code)
        return last, client.models.generate_content(model=last, contents=contents, config=config)

    @lru_cache(maxsize=20)  # a warning is read aloud to many people, and Google's free limit is small
    def speak(self, text: str) -> bytes:
        """Read a text aloud in its own language, as a WAV file."""
        client = self.ready()
        try:
            spoken = client.interactions.create(
                model=self._speech_model,
                input=[{"type": "user_input", "content": [{
                    "type": "text", "text": text, "annotations": [{"type": "speech_metadata", "style": SPEECH_STYLE}],
                }]}],
                response_format={"type": "audio"},  # a WAV file
                generation_config={"speech_config": [{"voice": "Kore"}]},
                store=False,
                api_version="v1beta",
            )
        except Exception as error:  # this call's own error classes are private to Google's library
            raise AiFailed(f"The text could not be read aloud: {error}") from error
        if not spoken.output_audio:
            raise AiFailed("The text could not be read aloud: no sound came back.")
        self.log("speech", self._speech_model, "the text on screen", text, "(sound)")
        return base64.b64decode(spoken.output_audio.data)

    def ready(self) -> genai.Client:
        """The Gemini client, or AiUnavailable if no key is set."""
        if self._client is None:
            raise AiUnavailable("Set GEMINI_API_KEY to use the AI features.")
        return self._client

    def log(self, kind: str, model: str, source: str, prompt: str, output: str, asked: str = "") -> None:
        self._audit.record(kind=kind, model=model, source=source, prompt=prompt, output=output, asked=asked)


def file_part(data_url: str) -> types.Part:
    """Turn a browser data URL ("data:image/jpeg;base64,...") into a file Gemini can read."""
    header, encoded = data_url.split(",", 1)
    mime_type = header.removeprefix("data:").split(";")[0]
    return types.Part.from_bytes(data=base64.b64decode(encoded), mime_type=mime_type)
