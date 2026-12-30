"""The citizen assistant: a Google ADK agent that answers typed or spoken questions.

The agent can only see real data through its tools, code checks every number it writes against that
data, and every answer is logged.
"""

from collections import deque

from google.adk.agents import Agent
from google.adk.runners import InMemoryRunner
from google.genai import types

from ..config import LANGUAGES
from ..services.outlook import OutlookService
from ..services.places import PlaceService
from ..services.rivers import RiverService
from ..sources.geocode import Geocoder
from .checks import wrong_letters
from .facts import describe_gauges, describe_outlook, describe_place
from .gemini import QUICK_LIMIT, RULES, AgentModels, AiFailed, Gemini
from .numbers import TRY_AGAIN, UNSURE, unknown_numbers

APP = "disasterlens"
USER = "citizen"  # no logins: each browser keeps its own random session id
MOST_SESSIONS = 500  # conversations remembered at once; the oldest is forgotten first

INSTRUCTION = RULES + """
You are DisasterLens, which helps people in Sri Lanka with floods, landslides and storms.
- Before answering about a place, call place_status for it. Use find_place when the person names one.
- If they ask whether a place is safe, start with the standard advice for its warning level, then name that level and
  say why. Give all of that advice, and never make the danger sound smaller or bigger than the level.
- Approved official warnings are the final word: repeat them and never contradict them.
- The estimate for the next 24 hours is only an estimate: say so, and say that rivers could rise, never that they will.
- Answer in 3 to 5 short sentences, in the language the message asks for.
- If the person sent a voice note, start by repeating their question in one short line. Never repeat a typed one."""


class Assistant:
    """Keeps one conversation per browser session, in memory."""

    def __init__(
        self, gemini: Gemini, places: PlaceService, rivers: RiverService, outlook: OutlookService, geocoder: Geocoder
    ):
        self._gemini = gemini
        self._geocoder = geocoder
        agent = Agent(
            name="disasterlens_helper",
            model=AgentModels(gemini),
            generate_content_config=types.GenerateContentConfig(http_options=types.HttpOptions(timeout=QUICK_LIMIT)),
            instruction=INSTRUCTION,
            tools=_tools(places, rivers, outlook, geocoder),
        )
        self._runner = InMemoryRunner(agent=agent, app_name=APP)
        self._sessions: deque[str] = deque()  # oldest first

    async def ask(
        self, session_id: str, question: str, lat: float, lon: float, language: str,
        audio: types.Part | None = None,
    ) -> str:
        """Answer a question, or a voice note. An answer with numbers that are not in the data, or not in
        the language's own letters, is written again once, and then not given at all."""
        self._gemini.ready()
        await self._remember(session_id)
        place = self._geocoder.name_of(lat, lon)
        context = f"(The person is looking at latitude {lat}, longitude {lon}. Reply in {LANGUAGES[language]}.)"
        message = [types.Part(text=f"{context}\n{question}"), *([audio] if audio else [])]
        note = ""
        for _ in range(2):
            attempt = [types.Part(text=note)] if note else message
            answer, tools_used, model = await self._run(session_id, attempt)
            # The answer to a voice note starts by repeating the question, which may have its own numbers.
            first_line, _, rest = answer.partition("\n")
            heard, said = (first_line, rest or answer) if audio else (question, answer)
            self._gemini.log(
                "assistant", model, "tools: " + (", ".join(tools_used) or "none"), question or "(voice note)", answer,
                asked=f'In {place.district or "Sri Lanka"}, someone asked: "{heard}"' if not note else "",
            )
            wrong_numbers = unknown_numbers(said, await self._facts(session_id))
            note = TRY_AGAIN if wrong_numbers else wrong_letters(said, language)
            if not note:
                return answer
        raise AiFailed(UNSURE)

    async def _remember(self, session_id: str) -> None:
        """Start a conversation if this is a new one."""
        sessions = self._runner.session_service
        if await sessions.get_session(app_name=APP, user_id=USER, session_id=session_id):
            return
        await sessions.create_session(app_name=APP, user_id=USER, session_id=session_id)
        self._sessions.append(session_id)
        if len(self._sessions) > MOST_SESSIONS:
            await sessions.delete_session(app_name=APP, user_id=USER, session_id=self._sessions.popleft())

    async def _run(self, session_id: str, parts: list[types.Part]) -> tuple[str, list[str], str]:
        """Send the agent a message. Returns its answer, the tools it used to get there, and the model that answered."""
        answer, tools_used, model = "", [], ""
        async for event in self._runner.run_async(
            user_id=USER, session_id=session_id, new_message=types.Content(role="user", parts=parts)
        ):
            tools_used += [call.name for call in event.get_function_calls()]
            if event.is_final_response() and event.content and event.content.parts:
                answer = "".join(part.text or "" for part in event.content.parts)
                model = event.model_version or ""
        return answer, tools_used, model

    async def _facts(self, session_id: str) -> str:
        """Everything the agent was told in this conversation: the person's messages and the tools' data."""
        session = await self._runner.session_service.get_session(app_name=APP, user_id=USER, session_id=session_id)
        told = []
        for event in session.events:
            told += [str(tool.response) for tool in event.get_function_responses()]
            if event.author == "user" and event.content:
                told += [part.text or "" for part in event.content.parts or []]
        return "\n".join(told)


def _tools(places: PlaceService, rivers: RiverService, outlook: OutlookService, geocoder: Geocoder) -> list:
    """The agent's tools. Each reads real data; the agent only puts it into words."""

    def place_status(latitude: float, longitude: float) -> str:
        """Flood warning level and its reasons, the nearest river gauge, the rain forecast,
        and official landslide, flood, storm and weather warnings for a place in Sri Lanka."""
        return describe_place(places.status(latitude, longitude))

    def nearest_help(latitude: float, longitude: float) -> list[dict]:
        """Hospitals, police and fire stations near a place, nearest first."""
        return [place.model_dump() for place in places.help(latitude, longitude)]

    def rivers_above_normal() -> str:
        """Every river gauge in Sri Lanka that is above its normal level right now."""
        return describe_gauges(rivers.current())

    def rivers_that_may_rise() -> str:
        """Every river in Sri Lanka that may rise to Alert level in the next 24 hours. An estimate."""
        return describe_outlook(outlook.current())

    def find_place(name: str) -> list[dict]:
        """Find a town or village in Sri Lanka by name, to get its latitude and longitude."""
        return [place.model_dump() for place in geocoder.search(name)]

    return [place_status, nearest_help, rivers_above_normal, rivers_that_may_rise, find_place]
