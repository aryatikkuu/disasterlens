"""The AI's numbers are checked against the facts: in drafts, rumour checks and the assistant's answers."""

import asyncio
from types import SimpleNamespace

import pytest
from google.adk.agents import BaseAgent
from google.adk.events import Event
from google.adk.runners import InMemoryRunner
from google.genai import types

from app.ai.assistant import APP, Assistant
from app.ai.citizen import CitizenHelper, RumourVerdict
from app.ai.drafter import WarningDrafter
from app.ai.checks import wrong_letters
from app.ai.gemini import AiFailed
from app.ai.numbers import unknown_numbers
from app.hazards import FLOOD, UNKNOWN
from app.models import Place, PlaceStatus, WarningText
from app.sources.geocode import Geocoder

from .fakes import FakeGemini

FACTS = "The river is at 4.35 at 23:02. Rain: 112.6 mm. People affected: 1,250."


@pytest.mark.parametrize("text, unknown", [
    ("The river is at 4.35, about 4.", []),
    ("Around 113 mm of rain. 1250 people.", []),
    ("Call 117 within the next 24 hours.", []),
    ("1. Go up high.\n2) Take water.", []),
    ("ගඟ මීටර් 4.35යි.", []),
    ("The river will reach 9 by 11 pm, and 9 tomorrow.", ["9", "11"]),
    ("No numbers.", []),
])
def test_numbers_that_are_not_in_the_facts_are_found(text, unknown):
    assert unknown_numbers(text, FACTS) == unknown


def test_officers_are_told_which_numbers_in_a_draft_to_check(monkeypatch):
    def to_check(written: str, report: str) -> list[str] | None:
        """The numbers an officer is told to check in a draft made from a DMC report with this text."""
        monkeypatch.setattr("app.ai.drafter.text_of", lambda pdf: report)
        text = WarningText(level="alert", districts=[], en=written, si="", ta="", si_back="", ta_back="")
        dmc = SimpleNamespace(pdf=lambda url: b"%PDF")
        drafter = WarningDrafter(FakeGemini(text), dmc, None, None, None, None, None, FLOOD)
        return drafter.from_report("url", note="Shelter at school 12").unknown_numbers

    assert to_check("River at 4.35. Go to school 12.", FACTS) == []
    assert to_check("River at 9.", FACTS) == ["9"]
    assert to_check("River at 9.", "") is None  # a scanned report, so nothing to check against


def check_rumour(*explanations: str) -> tuple[RumourVerdict, FakeGemini]:
    gemini = FakeGemini(*(RumourVerdict(verdict="unclear", explanation=text, based_on=[]) for text in explanations))
    place = PlaceStatus(
        place=Place(name="P", district="Galle", lat=6, lon=80), severity=UNKNOWN, headline="h", reasons=[], advice=[],
        gauge=None, gauge_distance_km=None, rain=None, outlook=None, flood_risk=None, warnings=[], met_warnings=[],
        met_checked=True, official=[], official_checked=True,
    )
    return CitizenHelper(gemini, SimpleNamespace(current=lambda: [])).check_rumour("It will reach 10 m", place, "en"), gemini


def test_a_rumour_answer_with_made_up_numbers_is_written_again_and_then_dropped():
    verdict, gemini = check_rumour("It will reach 7 m.", "Officials have not said 10 m.")
    assert verdict.explanation == "Officials have not said 10 m."
    assert len(gemini.prompts) == 2
    with pytest.raises(AiFailed):
        check_rumour("It will reach 7 m.", "It will reach 8 m.")


class FakeAgent(BaseAgent):
    """Stands in for the assistant's agent: one tool answer, then its replies in order."""

    replies: list[str]

    async def _run_async_impl(self, context):
        tool = types.Part.from_function_response(name="place_status", response={"result": FACTS})
        yield Event(author=self.name, content=types.Content(role="user", parts=[tool]))
        yield Event(author=self.name, content=types.Content(role="model", parts=[types.Part(text=self.replies.pop(0))]))


def ask(*replies: str, audio: types.Part | None = None, language: str = "en") -> str:
    log = SimpleNamespace(models=["m"], in_order=lambda: ["m"], failed=lambda model: None, ready=lambda: None, log=lambda *entry, **more: None)
    assistant = Assistant(log, None, None, None, Geocoder())
    assistant._runner = InMemoryRunner(agent=FakeAgent(name="fake", replies=list(replies)), app_name=APP)
    return asyncio.run(assistant.ask("s", "Is it safe at 6?", 6.9, 80.0, language, audio))


def test_the_assistant_never_gives_a_made_up_number():
    assert ask("It is at 4.35 now, not 6.") == "It is at 4.35 now, not 6."
    assert ask("It is at 9 now.", "It is at 4.35 now.") == "It is at 4.35 now."
    with pytest.raises(AiFailed):
        ask("It is at 9 now.", "It is at 8 now.")


GARBLED = "මෙlhi wathura abayawak nathuwa ithin subadha thiyenawa;eth thundara tharjanaya thiyenawa."
SINHALA = "දැන් ගංවතුර උවදුරක් නැත. Hanwella අසල ජල මට්ටම 4.35 යි."


def test_sinhala_in_english_letters_is_written_again_and_then_dropped():
    assert wrong_letters(GARBLED, "si") and not wrong_letters(SINHALA, "si")
    assert wrong_letters("මෙu ස්ථානයේද දැනට ගංවතුර උවදුරක් නැත.", "si") and wrong_letters("ළgඅH ළgඅH", "si")
    assert not wrong_letters("SMSයක් එවන්න.", "si")
    assert wrong_letters(SINHALA, "ta") and not wrong_letters("It is safe.", "en")
    assert ask(GARBLED, SINHALA, language="si") == SINHALA
    with pytest.raises(AiFailed):
        ask(GARBLED, GARBLED, language="si")


def test_a_voice_note_may_have_its_own_numbers():
    voice = types.Part.from_bytes(data=b"x", mime_type="audio/webm")
    assert ask("You asked: is 77 safe?\nIt is at 4.35.", audio=voice).endswith("4.35.")
