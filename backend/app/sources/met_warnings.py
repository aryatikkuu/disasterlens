"""Weather warnings from the Department of Meteorology's public CAP feed (free, no key).

CAP is the international standard format for public alerts. Each warning comes in Sinhala,
Tamil and English, written by the Department itself, with the districts and DS divisions it
covers and an outline of the area. The feed only holds the warnings in force now.
"""

import re
import threading
import xml.etree.ElementTree as ET
from datetime import datetime

from ..cache import cached
from ..config import LANGUAGES
from ..geo import inside
from ..models import MetWarning
from .http import client

BASE = "https://was.meteo.gov.lk/cap"
LEVELS = ("yellow", "amber", "red")  # the Department's three levels, mildest first
COLOURS = {"yellow": "#fbc02d", "amber": "#ff8f00", "red": "#d32f2f"}
LABEL = re.compile(r"(Yellow|Amber|Red) Warning \([^)]*\)")  # e.g. "Amber Warning (Be Prepared)"
FIVE_MINUTES = 5 * 60


class MetWarnings:
    """The warnings in force now, and the ones covering a place."""

    def __init__(self):
        self._turn = threading.Lock()

    def current(self) -> list[MetWarning]:
        with self._turn:  # one refresh at a time, as the feed turns away bursts of requests
            return [self._warning(cap_id) for cap_id in _ids(self._feed())]

    def covering(self, lat: float, lon: float, district: str | None) -> list[MetWarning]:
        """Warnings whose outline holds the point, or that name its district."""
        wanted = _key(district)
        return [
            warning for warning in self.current()
            if (warning.geometry and inside(lat, lon, warning.geometry))
            or wanted in map(_key, warning.districts)
        ]

    @cached(seconds=FIVE_MINUTES)
    def _feed(self) -> str:
        """The list of warnings in force. Kept as text, which is never empty, so it is cached
        even when there are no warnings."""
        return _get(f"{BASE}/en/rss.xml")

    @cached(seconds=FIVE_MINUTES)
    def _warning(self, cap_id: str) -> MetWarning:
        """One warning, in all three languages."""
        info = {language: _parse(_get(f"{BASE}/{language}/{cap_id}.xml")).find("{*}info") for language in LANGUAGES}
        english = info["en"]
        label = _label(english.findtext("{*}headline", ""))
        level = label.split()[0].lower()
        area = "\n".join(part.findtext("{*}areaDesc", "") for part in english.iterfind("{*}area"))
        return MetWarning(
            id=cap_id,
            event=english.findtext("{*}event", ""),
            level=level,
            rank=LEVELS.index(level) + 1,
            label=label,
            colour=COLOURS[level],
            headline={language: part.findtext("{*}headline", "") for language, part in info.items()},
            description={
                language: _without_label(part.findtext("{*}description", "")) for language, part in info.items()
            },
            starts=_seconds(english.findtext("{*}onset") or english.findtext("{*}effective")),
            until=_seconds(english.findtext("{*}expires")),
            districts=_listed("Districts", area),
            divisions=_listed("Divisional Secretariats", area),
            geometry=_outline(english),
        )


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


def _ids(feed: str) -> list[str]:
    """Each warning's id, from its link, e.g. ".../cap/en/8b6c23c4.xml" -> "8b6c23c4"."""
    links = (item.findtext("link", "") for item in _parse(feed).iter("item"))
    return [match.group(1) for link in links if (match := re.search(r"/([0-9a-f-]+)\.xml$", link))]


def _label(headline: str) -> str:
    """The level part of a headline, e.g. "Heavy Rain Amber Warning (Be Prepared)" -> "Amber Warning (Be Prepared)"."""
    match = LABEL.search(headline)
    if not match:
        raise ValueError(f"No warning level in {headline!r}")
    return match.group(0)


def _seconds(text: str | None) -> int:
    """A CAP time such as "2026-12-07T11:00:00+05:30" as seconds since 1970."""
    return int(datetime.fromisoformat(text).timestamp()) if text else 0


def _listed(heading: str, area: str) -> list[str]:
    """The names after a heading in the area text, e.g. "Districts: Ampara, Badulla"."""
    match = re.search(rf"^{heading}:\s*(.+)$", area, re.M)
    return [name.strip() for name in match.group(1).split(",")] if match else []


def _without_label(text: str) -> str:
    """Drop the leading "Warning Description:" (in any language), as the page has its own heading."""
    return re.sub(r"^[^:\n]{1,40}:\s*", "", text.strip())


def _outline(info: ET.Element) -> dict | None:
    """The warned area as a GeoJSON MultiPolygon. CAP lists "lat,lon" pairs; GeoJSON wants [lon, lat]."""
    rings = [
        [[float(lon), float(lat)] for lat, lon in (pair.split(",") for pair in polygon.text.split())]
        for polygon in info.iterfind("{*}area/{*}polygon") if polygon.text
    ]
    return {"type": "MultiPolygon", "coordinates": [[ring] for ring in rings]} if rings else None


def _key(name: str | None) -> str:
    """A name reduced to its letters, so "Nuwara Eliya" matches "Nuwaraeliya"."""
    return re.sub(r"[^a-z]", "", (name or "").lower())
