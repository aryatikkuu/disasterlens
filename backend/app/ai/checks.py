"""Checks the AI's Sinhala and Tamil with code: now and then a model writes them in English letters, or half so."""

import re
from collections.abc import Callable
from typing import TypeVar

from ..config import LANGUAGES
from .gemini import AiFailed
from .numbers import UNSURE

Answer = TypeVar("Answer")

LETTERS = {"si": ("\u0d80", "\u0dff"), "ta": ("\u0b80", "\u0bff")}


def wrong_letters(text: str, language: str) -> str:
    """What to tell the AI if a text is not in its language's own letters, or "" if it is fine. English names
    are fine, as in "Hanwella" or "SMSයක්", but an English letter straight after a Sinhala one is a broken word."""
    if language not in LETTERS:
        return ""
    first, last = LETTERS[language]
    letters = [letter for letter in text if letter.isalpha()]
    broken = re.search(f"[{first}-{last}][A-Za-z]", text)
    if not broken and 2 * sum(first <= letter <= last for letter in letters) >= len(letters):
        return ""
    name = LANGUAGES[language]
    return f"Your answer was not in {name} letters. Answer again in everyday {name}, written only in {name} script."


def ask_twice(ask: Callable[[str], Answer], problem: Callable[[Answer], str], failed: str = UNSURE) -> Answer:
    """Ask the AI, and once more with a note on what was wrong. `ask` is given the note, and `problem` finds it."""
    note = ""
    for _ in range(2):
        answer = ask(note)
        note = problem(answer)
        if not note:
            return answer
    raise AiFailed(failed)
