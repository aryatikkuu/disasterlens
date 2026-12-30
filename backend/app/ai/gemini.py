"""The one door to Gemini. Every answer is logged with what it was based on."""

import base64
import logging
from collections.abc import Sequence
from functools import lru_cache
from typing import TypeVar

import httpx2  # what Google's library sends its requests with
from google import genai
from google.adk.models import FallbackModel
from google.genai import errors, types
from pydantic import BaseModel, PrivateAttr

from ..clock import now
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


TIME_LIMIT = 40_000  # milliseconds to wait for one answer; Google's library would wait for ever
QUICK_LIMIT = 10_000  # the same, while there is another model to ask instead
REST = 10 * 60  # seconds a model that failed is asked last, so not everyone waits for it
SPEECH_STYLE = "calm, clear and slow, like a public safety announcement"


class AiUnavailable(RuntimeError):
    """Raised when no Gemini key is set. The data features keep working without one."""


class AiFailed(RuntimeError):
    """Raised when Gemini could not do what was asked."""


def worth_asking_another(error: Exception) -> bool:
    """Whether another model may do better: this one is busy, over its limit or too slow."""
    if isinstance(error, errors.APIError):
        return error.code in FallbackModel.DEFAULT_STATUS_CODES
    return isinstance(error, httpx2.TransportError)  # no answer in time, or the connection broke


class AgentModels(FallbackModel):
    """The models for a Google ADK agent, tried in turn. An answer takes several requests, so a model that
    fails one is asked last from then on, as in `Gemini`."""

    _gemini: "Gemini" = PrivateAttr()

    def __init__(self, gemini: "Gemini"):
        super().__init__(models=gemini.in_order())
        self._gemini = gemini

    def _should_fall_back(self, error: BaseException) -> bool:
        if not worth_asking_another(error):
            return False
        self._gemini.failed(self.models[0])
        return True

    async def generate_content_async(self, llm_request, stream=False):
        self.models = self._gemini.in_order()
        quick = self.models[0] == self._gemini.models[0]
        llm_request.config.http_options = types.HttpOptions(timeout=QUICK_LIMIT if quick else TIME_LIMIT)
        async for response in super().generate_content_async(llm_request, stream):
            yield response


class Gemini:
    """Asks Gemini for answers in a fixed shape (a pydantic model), or to read a text aloud, and logs each one.
    If a model is busy or over its limit, the next one in `models` answers instead."""

    def __init__(self, models: list[str], speech_model: str, audit: AuditLog, enabled: bool):
        self.models = models
        self._failed: dict[str, int] = {}  # when each model last failed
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
            system_instruction=RULES, response_mime_type="application/json", response_schema=shape,
        )
        model, response = self._generate([*files, prompt], config)
        answer = response.parsed or shape.model_validate_json(response.text)
        # Routing may include a draft the user never confirms. Keep it out of the officer audit.
        if kind != "intent":
            self.log(kind, model, source, prompt, answer.model_dump_json(), asked)
        return answer

    def failed(self, model: str) -> None:
        """Ask this model last for a while."""
        self._failed[model] = now()

    def in_order(self) -> list[str]:
        """The models in the order to ask them: any that failed lately come last."""
        return sorted(self.models, key=lambda model: now() - self._failed.get(model, 0) < REST)

    def _generate(
        self, contents: list, config: types.GenerateContentConfig
    ) -> tuple[str, types.GenerateContentResponse]:
        """Try each model in turn, as AgentModels does for the assistant. Returns the name of the one
        that answered, and its answer."""
        client = self.ready()
        *firsts, last = self.in_order()
        quick = TIME_LIMIT if len(contents) > 1 else QUICK_LIMIT  # a photo or a report takes longer to read

        def answer(model: str, limit: int) -> types.GenerateContentResponse:
            limited = config.model_copy(update={"http_options": types.HttpOptions(timeout=limit)})
            return client.models.generate_content(model=model, contents=contents, config=limited)

        for model in firsts:
            try:
                return model, answer(model, quick)
            except (errors.APIError, httpx2.TransportError) as error:
                if not worth_asking_another(error):
                    raise
                self.failed(model)
                log.warning("%s failed, so the next model is asked: %r", model, error)
        return last, answer(last, TIME_LIMIT)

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
