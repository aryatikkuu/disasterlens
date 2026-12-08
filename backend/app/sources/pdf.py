"""Reading the text in PDF reports."""

from io import BytesIO
from typing import NamedTuple

from pypdf import PageObject, PdfReader
from pypdf.errors import PyPdfError


class Piece(NamedTuple):
    """A piece of text and where it is. Pieces sort in reading order."""

    page: int
    down: float
    across: float
    text: str


def text_of(pdf: bytes) -> str:
    """The words and numbers in a PDF, or nothing if it is a scanned picture."""
    return "\n".join(page.extract_text() for page in _pages(pdf)).strip()


def pieces_of(pdf: bytes) -> list[Piece]:
    """Every piece of text in a PDF and where it is, to read a table by its columns."""
    return sorted(piece for number, page in enumerate(_pages(pdf)) for piece in _pieces(number, page))


def _pieces(number: int, page: PageObject) -> list[Piece]:
    found = []

    def keep(text: str, page_matrix: list[float], text_matrix: list[float], *_) -> None:
        """Called by pypdf for each piece. The two matrices together say where it is, upwards from the bottom."""
        if text.strip():
            across = text_matrix[4] * page_matrix[0] + page_matrix[4]
            up = text_matrix[5] * page_matrix[3] + page_matrix[5]
            found.append(Piece(number, -up, across, text.strip()))

    page.extract_text(visitor_text=keep)
    return found


def _pages(pdf: bytes) -> list[PageObject]:
    """The pages of a PDF, or none if it is broken."""
    try:
        return list(PdfReader(BytesIO(pdf)).pages)
    except PyPdfError:
        return []
