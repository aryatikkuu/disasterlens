"""One-shot AI help for citizens: rumour checks, photo checks and family plans."""

from typing import Literal

from pydantic import BaseModel

from ..config import LANGUAGES
from ..models import PhotoCheck, PlaceStatus
from ..services.rivers import RiverService
from .checks import ask_twice, wrong_letters
from .facts import describe_gauges, describe_place
from .gemini import Gemini, file_part
from .numbers import TRY_AGAIN, unknown_numbers


class RumourVerdict(BaseModel):
    verdict: Literal["matches_official", "not_in_official_data", "contradicts_official", "unclear"]
    explanation: str
    based_on: list[str]  # which of the given facts the verdict rests on


class Household(BaseModel):
    """Counts and yes/no needs only, so no personal details are ever sent or stored."""

    people: int = 1
    children: int = 0
    elderly: int = 0
    medicines: bool = False
    mobility_needs: bool = False
    pets: bool = False


class FamilyPlan(BaseModel):
    do_now: list[str]
    pack: list[str]
    leave_when: str


class CitizenHelper:
    """Each answer rests on the place's real status and the live gauges."""

    def __init__(self, gemini: Gemini, rivers: RiverService):
        self._gemini = gemini
        self._rivers = rivers

    def check_rumour(self, claim: str, place: PlaceStatus, language: str) -> RumourVerdict:
        facts = (
            f'"{claim}"\n\n'
            f"Official facts for their place:\n{describe_place(place)}\n\n"
            f"Official river gauges across Sri Lanka:\n{describe_gauges(self._rivers.current())}\n\n"
        )
        prompt = (
            f"A person in Sri Lanka heard this and wants to know if it is true:\n{facts}"
            "Compare the claim with these facts only. 'not_in_official_data' means the facts neither "
            "confirm nor deny it; do not call it false. "
            "Give the explanation in two or three sentences, and the facts it rests on. "
            f"Write all of it in {LANGUAGES[language]}, and put those facts into {LANGUAGES[language]} too.\n"
        )
        asked = f'In {place.place.district or "Sri Lanka"}, someone heard: "{claim}"'

        def ask(note: str) -> RumourVerdict:
            return self._gemini.ask(
                "rumour_check", prompt + note, RumourVerdict, "place status and live gauges",
                asked="" if note else asked,  # so it counts once
            )

        def problem(verdict: RumourVerdict) -> str:
            if unknown_numbers(" ".join([verdict.explanation, *verdict.based_on]), facts):
                return TRY_AGAIN
            return wrong_letters(verdict.explanation, language)

        return ask_twice(ask, problem)

    def check_photo(self, photo: str) -> PhotoCheck:
        prompt = (
            "A citizen sent this photo during a flood alert. Say whether it shows flooding, how deep "
            "the water is compared with a person, and whether anyone looks in danger. Use 'unclear' "
            "when you cannot tell. Give a one-sentence summary in English for the duty officer."
        )
        return self._gemini.ask("photo_check", prompt, PhotoCheck, "citizen photo", [file_part(photo)])

    def family_plan(self, household: Household, place: PlaceStatus, language: str) -> FamilyPlan:
        prompt = (
            f"Make a short flood plan for this household:\n{household.model_dump_json()}\n\n"
            f"Facts for their place:\n{describe_place(place)}\n\n"
            "Give at most 5 things to do now, at most 8 things to pack, and one sentence on when "
            f"to leave, tied to the official warning levels. Write in {LANGUAGES[language]}.\n"
        )
        return ask_twice(
            lambda note: self._gemini.ask("family_plan", prompt + note, FamilyPlan, "place status"),
            lambda plan: wrong_letters(" ".join([*plan.do_now, *plan.pack, plan.leave_when]), language),
        )
