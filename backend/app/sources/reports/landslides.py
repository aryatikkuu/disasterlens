"""The National Building Research Institute's landslide warnings: a table of districts, with a column of DS
divisions for each level."""

import re

from ...clock import seconds
from ...models import DmcReport, OfficialWarning
from ..met_warnings import LEVELS
from ..pdf import Piece, pieces_of, text_of
from .reader import AreaReader, search

WHEN = r"(\d\d:\d\d) ?hrs\.? on (\d\d\.\d\d\.\d{4})"  # some have a full stop after "hrs"
MARKS = re.compile(r"[*↑↓]")  # newly added, or moved up or down a level
CELL = "Divisional Sec"  # how the words that end every cell start; nothing in a column is further left
NUDGE = 3  # how far left of its column a word may start


def _spaced(words: str) -> str:
    """Words as they come out of a PDF, with spaces in odd places."""
    return r"\s*".join(map(re.escape, words.replace(" ", "")))


# The words that end every cell. Only the names before them matter.
ENDING = re.compile(_spaced("Divisional Secretariat Division(s) (DSD) and surrounding areas") + r"\s*\.?")


class LandslideReader(AreaReader):
    listed = "landslide"
    titles = re.compile("")  # everything in that list
    newest_only = True

    def read(self, report: DmcReport, pdf: bytes) -> OfficialWarning:
        times = search(rf"From {WHEN} To {WHEN}", re.sub(r"\s+", " ", text_of(pdf)))
        starts, until = (seconds(f"{day} {clock}", "%d.%m.%Y %H:%M") for clock, day in (times.group(1, 2), times.group(3, 4)))
        named = [(name, rank) for rank, text in _columns(pieces_of(pdf)).items() for name in _names(text)]
        return OfficialWarning(kind="landslide", url=report.url, starts=starts, until=until, **self._areas(named))


def _columns(pieces: list[Piece]) -> dict[int, str]:
    """The words in the table's yellow (1), amber (2) and red (3) columns."""
    headers = {
        rank: piece for rank, level in enumerate(LEVELS, 1) for piece in pieces
        if re.match(rf"Level\s*{rank}\s*\({level}\)", piece.text, re.I)
    }
    end = next((piece for piece in pieces if piece.text.startswith("Note")), None)
    if len(headers) < len(LEVELS) or not end:
        raise ValueError("The landslide table has changed.")
    top = max(headers.values())
    table = [piece for piece in pieces if top[:2] < piece[:2] < end[:2]]
    lefts = {piece.across for piece in table if piece.text.startswith(CELL)}

    def column(piece: Piece) -> int | None:
        """Which column a word is in: its cell starts at the nearest left edge, and a header is in the middle of
        its column. The districts are left of them all."""
        left = max((left for left in lefts if left <= piece.across + NUDGE), default=None)
        return left and next((rank for rank, header in headers.items() if header.across >= left), None)

    words = {rank: [] for rank in headers}
    for piece in table:
        if rank := column(piece):
            words[rank].append(piece.text)
    return {rank: " ".join(found) for rank, found in words.items()}


def _names(text: str) -> list[str]:
    """The DS divisions named in a column."""
    listed = re.split(r",|\band\b", MARKS.sub(" ", ENDING.sub(",", text)))
    names = [re.sub(r"\s+", " ", name).strip() for name in listed]
    if any(re.search(_spaced("Division"), name) for name in names):
        raise ValueError("The landslide table has changed.")
    return [name for name in names if name]
