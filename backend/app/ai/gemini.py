"""The one door to Gemini. Every answer is logged with what it was based on."""

import base64
from collections.abc import Sequence
from typing import TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

from ..config import HOTLINES
from ..services.records import AuditLog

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


class AiUnavailable(RuntimeError):
    """Raised when no Gemini key is set. The data features keep working without one."""


class Gemini:
    """Asks Gemini for answers in a fixed shape (a pydantic model) and logs each one."""

    def __init__(self, model: str, audit: AuditLog, enabled: bool):
        self.model = model
        self._audit = audit
        self._client = genai.Client() if enabled else None  # reads the key from the environment

    def ask(
        self, kind: str, prompt: str, shape: type[Answer], source: str, files: Sequence[types.Part] = ()
    ) -> Answer:
        """Send the prompt (and any files), return the parsed answer, and log it."""
        response = self.ready().models.generate_content(
            model=self.model,
            contents=[*files, prompt],
            config=types.GenerateContentConfig(
                system_instruction=RULES, response_mime_type="application/json", response_schema=shape
            ),
        )
        answer = response.parsed or shape.model_validate_json(response.text)
        self.log(kind, source, prompt, answer.model_dump_json())
        return answer

    def ready(self) -> genai.Client:
        """The Gemini client, or AiUnavailable if no key is set."""
        if self._client is None:
            raise AiUnavailable("Set GEMINI_API_KEY to use the AI features.")
        return self._client

    def log(self, kind: str, source: str, prompt: str, output: str) -> None:
        self._audit.record(kind, self.model, source, prompt, output)


def file_part(data_url: str) -> types.Part:
    """Turn a browser data URL ("data:image/jpeg;base64,...") into a file Gemini can read."""
    header, encoded = data_url.split(",", 1)
    mime_type = header.removeprefix("data:").split(";")[0]
    return types.Part.from_bytes(data=base64.b64decode(encoded), mime_type=mime_type)
