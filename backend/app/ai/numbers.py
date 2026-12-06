"""Checks the AI's numbers with code: each one it writes must be in the facts it was given."""

import re

from ..config import HOTLINES

NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
LIST_MARK = re.compile(r"^\s*\d+[.)]\s", re.MULTILINE)  # the "1. " in "1. Go to high ground"
ALWAYS_FINE = {float(number) for number in HOTLINES} | {24.0}  # "the next 24 hours"

TRY_AGAIN = "Your answer had numbers that are not in the facts. Answer again, using only numbers from the facts."
UNSURE = "We can't give a sure answer to that. Please call 117."


def unknown_numbers(text: str, facts: str) -> list[str]:
    """The numbers in a text that are not in the facts, exactly or rounded. Numbers written as words are not seen."""
    given = [_value(number) for number in NUMBER.findall(facts)]
    known = ALWAYS_FINE | {rounded for value in given for rounded in (value, round(value, 1), round(value))}
    written = NUMBER.findall(LIST_MARK.sub("", text))
    return [number for number in dict.fromkeys(written) if _value(number) not in known]


def _value(number: str) -> float:
    return float(number.replace(",", ""))
