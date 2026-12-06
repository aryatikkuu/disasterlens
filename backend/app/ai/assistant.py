"""The citizen assistant: a Google ADK agent that answers typed or spoken questions.

The agent can only see real data through its tools, and every answer is logged.
"""

from google.adk.agents import Agent
from google.adk.runners import InMemoryRunner
from google.genai import types

from ..config import LANGUAGES
from ..services.places import PlaceService
from ..services.rivers import RiverService
from ..sources.geocode import Geocoder
from .facts import describe_gauges
from .gemini import RULES, Gemini

APP = "disasterlens"
USER = "citizen"  # no logins: each browser keeps its own random session id

INSTRUCTION = RULES + """
You are DisasterLens, a flood helper for people in Sri Lanka.
- Before answering about a place, call place_status for it. Use find_place when the person names one.
- Approved official warnings are the final word: repeat them and never contradict them.
- Answer in 3 to 5 short sentences, in the language the message asks for.
- If the person sent a voice note, start by repeating their question in one short line."""


class Assistant:
    """Keeps one conversation per browser session, in memory."""

    def __init__(self, gemini: Gemini, places: PlaceService, rivers: RiverService, geocoder: Geocoder):
        self._gemini = gemini
        self._geocoder = geocoder
        agent = Agent(
            name="disasterlens_helper",
            model=gemini.model,
            instruction=INSTRUCTION,
            tools=_tools(places, rivers, geocoder),
        )
        self._runner = InMemoryRunner(agent=agent, app_name=APP)

    async def ask(
        self, session_id: str, question: str, lat: float, lon: float, language: str,
        audio: types.Part | None = None,
    ) -> str:
        self._gemini.ready()
        sessions = self._runner.session_service
        if not await sessions.get_session(app_name=APP, user_id=USER, session_id=session_id):
            await sessions.create_session(app_name=APP, user_id=USER, session_id=session_id)

        context = f"(The person is looking at latitude {lat}, longitude {lon}. Reply in {LANGUAGES[language]}.)"
        parts = [types.Part(text=f"{context}\n{question}"), *([audio] if audio else [])]
        answer, tools_used = "", []
        async for event in self._runner.run_async(
            user_id=USER, session_id=session_id, new_message=types.Content(role="user", parts=parts)
        ):
            tools_used += [call.name for call in event.get_function_calls()]
            if event.is_final_response() and event.content and event.content.parts:
                answer = "".join(part.text or "" for part in event.content.parts)

        heard = question or answer.split("\n")[0]  # a voice note's answer starts by repeating the question
        self._gemini.log(
            "assistant", "tools: " + (", ".join(tools_used) or "none"), question or "(voice note)", answer,
            asked=f'In {self._geocoder.name_of(lat, lon).district or "Sri Lanka"}, someone asked: "{heard}"',
        )
        return answer


def _tools(places: PlaceService, rivers: RiverService, geocoder: Geocoder) -> list:
    """The agent's tools. Each reads real data; the agent only puts it into words."""

    def place_status(latitude: float, longitude: float) -> dict:
        """Flood warning level and its reasons, the nearest river gauge, the rain forecast,
        and approved official warnings for a place in Sri Lanka."""
        status = places.status(latitude, longitude)
        return status.model_dump(mode="json") | {"reasons": [str(reason) for reason in status.reasons]}

    def nearest_help(latitude: float, longitude: float) -> list[dict]:
        """Hospitals, police and fire stations near a place, nearest first."""
        return [place.model_dump() for place in places.help(latitude, longitude)]

    def rivers_above_normal() -> str:
        """Every river gauge in Sri Lanka that is above its normal level right now."""
        return describe_gauges(rivers.current())

    def find_place(name: str) -> list[dict]:
        """Find a town or village in Sri Lanka by name, to get its latitude and longitude."""
        return [place.model_dump() for place in geocoder.search(name)]

    return [place_status, nearest_help, rivers_above_normal, find_place]
