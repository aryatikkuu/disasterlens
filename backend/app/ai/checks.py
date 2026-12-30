"""Checks the AI's Sinhala and Tamil with code: now and then a model writes them in English letters, or half so."""

from collections.abc import Callable
from typing import TypeVar

from ..config import LANGUAGES
from .gemini import AiFailed
from .numbers import UNSURE

Answer = TypeVar("Answer")

LETTERS = {"si": ("\u0d80", "\u0dff"), "ta": ("\u0b80", "\u0bff")}


def wrong_letters(text: str, language: str) -> str:
    """What to tell the AI if most of a text is not in its language's own letters, or "" if it is fine.
    Some English letters are fine, as in the name of a place."""
    if language not in LETTERS:
        return ""
    first, last = LETTERS[language]
    letters = [letter for letter in text if letter.isalpha()]
    if 2 * sum(first <= letter <= last for letter in letters) >= len(letters):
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
