"""Floods recorded in Sri Lanka since 1974, from DesInventar, the UN's database of disasters. Sri Lanka's
records come from its Disaster Management Centre. Free to download, no key.

Only used to teach the flood risk.
"""

import io
import re
import zipfile
from collections.abc import Iterator
from datetime import date
from typing import NamedTuple

from .http import client

URL = "https://www.desinventar.net/DesInventar/download/DI_export_lka.zip"  # 18 MB
FILE = "DI_export_lka.xml"
PIECE = 1 << 23  # bytes read at once, as the file inside is over a gigabyte
FIELD = re.compile(r"<(\w+)>([^<]*)</\1>")


class PastFlood(NamedTuple):
    division: str  # the DS division's name, in any spelling
    day: date


class FloodRecords:
    """Every recorded flood whose day and DS division are known."""

    def fetch(self) -> list[PastFlood]:
        with zipfile.ZipFile(io.BytesIO(client.get(URL).content)).open(FILE) as xml:
            return [flood for record in _records(xml) for flood in _flood(record)]


def _records(xml: io.BufferedIOBase) -> Iterator[dict[str, str]]:
    """Each record of a flood, as its fields."""
    rest = ""
    while piece := xml.read(PIECE):
        *records, rest = (rest + piece.decode("utf-8", "replace")).split("</TR>")
        yield from (dict(FIELD.findall(record)) for record in records if "FLOOD" in record)


def _flood(record: dict[str, str]) -> Iterator[PastFlood]:
    """The flood in a record, if it is one and says where and when."""
    division = record.get("name2", "").replace("&amp;", "&").split("(")[0].strip()
    if "FLOOD" not in record.get("evento", "") or not division:
        return
    try:
        yield PastFlood(division, date(*(int(record[part]) for part in ("fechano", "fechames", "fechadia"))))
    except (KeyError, ValueError):
        return  # the day is missing
