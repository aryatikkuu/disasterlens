"""Weather warnings from the Department of Meteorology's public CAP feed (free, no key).

CAP is the international standard format for public alerts. The feed lists the warnings in force
now, in Sinhala, Tamil and English, written by the Department itself. Each warning's own file
adds the times, the districts and DS divisions it covers, and an outline of the area. The outline
covers only the districts, so the named DS divisions' own outlines are added to it.

The warning files turn away bursts of requests, so each is read once, and again only when the
Department changes the warning. The lists are read every five minutes.
"""

import re
import threading
import xml.etree.ElementTree as ET
from datetime import datetime

from ..cache import cached
from ..config import LANGUAGES
from ..geo import inside, polygons
from ..models import MetWarning
from .ds_divisions import DsDivisions, letters
from .http import client

BASE = "https://was.meteo.gov.lk/cap"
LEVELS = ("yellow", "amber", "red")  # the Department's three levels, mildest first
COLOURS = {"yellow": "#fbc02d", "amber": "#ff8f00", "red": "#d32f2f"}
LABEL = re.compile(r"(Yellow|Amber|Red) Warning \([^)]*\)")  # e.g. "Amber Warning (Be Prepared)"
# The list ends each text with its status and end time, e.g. " Status: Active. Valid until: 07
# December 2026, 11:00 AM." (in each language). The page shows these itself.
STATUS_AND_END = re.compile(r"\s*[^.:]+:\s*[^.:]+\.\s*[^.:]+:\s*\d{1,2} [^:]+:\d{2} [AP]M\.?$")
FIVE_MINUTES, DAY = 5 * 60, 24 * 3600


class MetWarnings:
    """The warnings in force now, and the ones covering a place."""

    def __init__(self, divisions: DsDivisions):
        self._divisions = divisions
        self._turn = threading.Lock()

    def current(self) -> list[MetWarning]:
        with self._turn:  # one refresh at a time, so the feed is never asked twice at once
            lists = {language: _items(self._list(language)) for language in LANGUAGES}
            return [self._warning(cap_id, lists) for cap_id in lists["en"]]

    def covering(self, lat: float, lon: float, district: str | None) -> list[MetWarning]:
        """Warnings whose area (their outline and named DS divisions) holds the point, or that
        name its district."""
        wanted = letters(district or "")
        return [
            warning for warning in self.current()
            if (warning.geometry and inside(lat, lon, warning.geometry))
            or wanted in map(letters, warning.districts)
        ]

    @cached(seconds=FIVE_MINUTES)
    def _list(self, language: str) -> str:
        """The list of warnings in force, in one language. Kept as text, which is never empty,
        so it is cached even when there are no warnings."""
        return _get(f"{BASE}/{language}/rss.xml")

    def _warning(self, cap_id: str, lists: dict[str, dict[str, ET.Element]]) -> MetWarning:
        """One warning: its words from the lists, its area and times from its own file."""
        english = lists["en"][cap_id]
        items = {language: found.get(cap_id, english) for language, found in lists.items()}  # English if missing
        label = _label(english.findtext("title", ""))
        level = label.split()[0].lower()
        return MetWarning(
            id=cap_id,
            event=english.findtext("category", ""),
            level=level,
            rank=LEVELS.index(level) + 1,
            label=label,
            colour=COLOURS[level],
            headline={language: item.findtext("title", "") for language, item in items.items()},
            description={language: _text(item) for language, item in items.items()},
            **self._area(cap_id, version=_text(english)),
        )

    @cached(seconds=DAY)
    def _area(self, cap_id: str, version: str) -> dict:
        """When the warning starts and ends, and where it covers, from its English file. `version`
        is its text in the list, so the file is read again only when the Department changes it."""
        info = _parse(_get(f"{BASE}/en/{cap_id}.xml")).find("{*}info")
        area = "\n".join(part.findtext("{*}areaDesc", "") for part in info.iterfind("{*}area"))
        divisions = _listed("Divisional Secretariats", area)
        outlines = [self._divisions.outline(name) for name in divisions]
        shapes = _outline(info) + [polygon for outline in outlines if outline for polygon in polygons(outline)]
        return {
            "starts": _seconds(info.findtext("{*}onset") or info.findtext("{*}effective")),
            "until": _seconds(info.findtext("{*}expires")),
            "districts": _listed("Districts", area),
            "divisions": divisions,
            "unplaced": [name for name, outline in zip(divisions, outlines) if not outline],
            "geometry": {"type": "MultiPolygon", "coordinates": shapes} if shapes else None,
        }


def _get(url: str) -> str:
    response = client.get(url)
    response.raise_for_status()
    return response.text


def _parse(text: str) -> ET.Element:
    """Read XML, turning a broken file into a ValueError like any other bad answer."""
    try:
        return ET.fromstring(text)
    except ET.ParseError as error:
        raise ValueError(f"Unreadable warning feed: {error}") from error


def _items(feed: str) -> dict[str, ET.Element]:
    """Each warning in a list by its id, from its link (".../cap/en/8b6c23c4.xml" -> "8b6c23c4")."""
    found = {}
    for item in _parse(feed).iter("item"):
        match = re.search(r"/([0-9a-f-]+)\.xml$", item.findtext("link", ""))
        if match:
            found[match.group(1)] = item
    return found


def _text(item: ET.Element) -> str:
    """A warning's description, without the status and end time the list adds to it."""
    return STATUS_AND_END.sub("", item.findtext("description", "").strip())


def _label(title: str) -> str:
    """The level part of a title, e.g. "Amber Warning (Be Prepared) - Heavy Rain (Today)" ->
    "Amber Warning (Be Prepared)"."""
    match = LABEL.search(title)
    if not match:
        raise ValueError(f"No warning level in {title!r}")
    return match.group(0)


def _seconds(text: str | None) -> int:
    """A CAP time such as "2026-12-07T11:00:00+05:30" as seconds since 1970."""
    return int(datetime.fromisoformat(text).timestamp()) if text else 0


def _listed(heading: str, area: str) -> list[str]:
    """The names after a heading in the area text, e.g. "Districts: Ampara, Badulla"."""
    match = re.search(rf"^{heading}:\s*(.+)$", area, re.M)
    return [name.strip() for name in match.group(1).split(",")] if match else []


def _outline(info: ET.Element) -> list:
    """The warning's own outline, as GeoJSON polygons. CAP lists "lat,lon" pairs; GeoJSON wants [lon, lat]."""
    return [
        [[[float(lon), float(lat)] for lat, lon in (pair.split(",") for pair in polygon.text.split())]]
        for polygon in info.iterfind("{*}area/{*}polygon") if polygon.text
    ]
