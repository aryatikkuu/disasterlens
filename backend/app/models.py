"""The shared vocabulary of the app: every record the services store, return or send."""

import re
import uuid
from typing import Literal

from pydantic import BaseModel, computed_field

from .clock import seconds
from .config import Language

Trend = Literal["rising", "falling", "not changing"]
STEADY_PER_HOUR = 0.02  # a river changing less than this is not rising or falling


def new_id() -> str:
    return uuid.uuid4().hex[:12]


class Phrase(BaseModel):
    """A sentence with gaps, e.g. "There is no river gauge within {km} km.", and what fills them.
    The web app can translate it (web/lib/translations.json); as text it reads in English."""

    text: str
    values: dict[str, str | int] = {}

    def __str__(self) -> str:
        return self.text.format(**self.values)


def phrase(text: str, **values: str | int) -> Phrase:
    return Phrase(text=text, values=values)


class Severity(BaseModel):
    """One step on a hazard's warning ladder, e.g. "Minor flood"."""

    rank: int  # 0 is normal; higher is worse; -1 means it cannot be judged
    key: str
    label: str
    colour: str


# --- river gauges ---------------------------------------------------------------


class Gauge(BaseModel):
    """A river gauge station and the levels where its warnings start."""

    id: str
    name: str
    basin: str
    lat: float
    lon: float
    steps: list[float] | None = None  # e.g. [alert, minor flood, major flood]; None if unpublished
    district: str | None = None

    @staticmethod
    def id_for(name: str) -> str:
        """Turn a station name into a stable id, e.g. "Nagalagam Street" -> "nagalagam-street"."""
        return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


class Reading(BaseModel):
    gauge_id: str
    time: int
    level: float


class ReadingDay(BaseModel):
    """All readings of one gauge on one UTC day, stored as one document to keep reads cheap."""

    id: str
    gauge_id: str
    day: str  # "2026-12-05"
    points: dict[str, float] = {}  # time (as text) -> level


class GaugeStatus(BaseModel):
    gauge: Gauge
    time: int
    level: float
    severity: Severity
    rise_per_hour: float | None  # negative when falling; None without enough readings
    fresh: bool  # read lately enough to show there is no danger now

    @computed_field
    @property
    def trend(self) -> Trend:
        rise = self.rise_per_hour or 0
        return "rising" if rise > STEADY_PER_HOUR else "falling" if rise < -STEADY_PER_HOUR else "not changing"


class GaugeHistory(BaseModel):
    gauge_id: str
    points: list[tuple[int, float, int]]  # (time, level, severity rank)


class Replay(BaseModel):
    """A past flood's real river readings, to watch on the map. Never mixed with what is happening now."""

    gauges: list[Gauge]
    history: list[GaugeHistory]
    reached: dict[str, list[int | None]]  # gauge id -> when it first reached each of its warning levels
    facts: list[Phrase]  # what happened, in short sentences


# --- a place on the map ---------------------------------------------------------


class Place(BaseModel):
    name: str
    names: dict[Language, str] = {}  # its Sinhala and Tamil names, where known
    near: bool = False  # the point is only near the town or village it is named after
    district: str | None
    lat: float
    lon: float


class HelpPlace(BaseModel):
    kind: str
    name: str
    lat: float
    lon: float
    distance_km: float
    phone: str | None = None


class Rain(BaseModel):
    next_24h_mm: float
    next_72h_mm: float
    severity: Severity


class RiverOutlook(BaseModel):
    """How likely a river is to reach Alert level in the next 24 hours. An estimate, not an official warning."""

    gauge: Gauge
    level: float  # the river's level now
    rain_mm: float  # the rain forecast at the gauge for the next 24 hours
    chance: Severity  # "Low", "Possible" or "Likely"
    text: Phrase  # the same in a sentence


class TownRain(BaseModel):
    """The rain forecast for a district's main town."""

    place: Place
    mm: float  # in the next 24 hours


class FloodRisk(BaseModel):
    """How likely an area is to flood in the next 3 days. An estimate, not an official warning."""

    area: Place  # a DS division, and its middle
    risk: Severity  # "Low risk", "Medium risk" or "High risk"
    rain_mm: float  # the rain forecast there for the next 3 days
    rain_steps: list[float]  # how much rain makes the risk medium, then high


class Outlook(BaseModel):
    """What may come: the rain around the country and the rivers that may rise in the next 24 hours, and the
    areas that may flood in the next 3 days."""

    id: str
    time: int
    rain: list[TownRain] = []
    rivers: list[RiverOutlook]  # every river at a normal level, the likeliest to rise first
    tested: list[Phrase]  # how often that was right about the past
    areas: list[FloodRisk] = []  # every area, the most at risk first
    areas_tested: list[Phrase] = []

    def rising(self) -> list[RiverOutlook]:
        """The rivers that may reach Alert level."""
        return [river for river in self.rivers if river.chance.rank > 0]

    def at_risk(self) -> list[FloodRisk]:
        """The areas that may flood."""
        return [area for area in self.areas if area.risk.rank > 0]


class FloodArea(BaseModel):
    """Land that was under water in a past flood, from an official flood map. Not a forecast."""

    basin: str  # spelled as the gauge service spells it, so it matches gauges on the same river
    year: int
    name: str  # e.g. "Kelani Ganga flood 2016 (major)"
    geometry: dict  # a GeoJSON Polygon or MultiPolygon


class ModelledFlood(BaseModel):
    """A see-through picture of where a modelled 1-in-100-year flood could reach, and where it
    sits on the map. From a computer model, not an official map."""

    south: float
    west: float
    north: float
    east: float
    image: str  # a PNG data URL


# --- warnings, reports and the AI log -------------------------------------------


class WarningText(BaseModel):
    """A warning in three languages, with the Sinhala and Tamil read back in English
    so an officer who reads only English can still check them before approving."""

    level: str  # a severity key, e.g. "minor"
    districts: list[str]
    en: str
    si: str
    ta: str
    si_back: str
    ta_back: str


class Draft(BaseModel):
    """What the AI wrote for an officer to check: a warning, or an answer to what people are asking."""

    kind: Literal["warning", "answer"] = "warning"
    text: WarningText
    source: str  # what it was drafted from: a DMC report's link, the river gauges, or what people asked
    unknown_numbers: list[str] | None = None  # numbers in the text but not in the facts; None if not checked


class PublicWarning(Draft):
    """A saved draft, shown to citizens once an officer has approved it."""

    id: str
    status: Literal["draft", "published"]
    drafted_at: int
    approved_by: str | None = None
    approved_at: int | None = None


class MetWarning(BaseModel):
    """A weather warning from the Department of Meteorology, in its own words in three languages."""

    id: str
    event: str  # e.g. "Heavy Rain"
    level: str  # "yellow", "amber" or "red"
    rank: int  # 1 for yellow up to 3 for red
    label: str  # e.g. "Amber Warning (Be Prepared)"
    colour: str
    headline: dict[Language, str]
    description: dict[Language, str]
    starts: int
    until: int
    districts: list[str]
    divisions: list[str]  # DS divisions named on top of the districts
    unplaced: list[str]  # named DS divisions whose outline could not be found, so not on the map
    geometry: dict | None  # the warned area as a GeoJSON MultiPolygon, when the warning has one


class DmcReport(BaseModel, frozen=True):
    """A report on the Disaster Management Centre's site."""

    title: str
    kind: str
    published: str  # e.g. "2026-12-08 12:30"
    url: str

    @property
    def time(self) -> int:
        return seconds(self.published, "%Y-%m-%d %H:%M")


class StormPoint(BaseModel):
    """Where a storm was, or is expected to be."""

    time: int
    lat: float
    lon: float


class OfficialWarning(BaseModel):
    """A landslide, flood or storm warning, read from an official report on the DMC's site."""

    kind: Literal["landslide", "flood", "storm"]
    rank: int  # 1 for yellow, 2 for amber, 3 for red: the highest anywhere, or the level at one place
    starts: int
    until: int
    url: str  # the report
    areas: dict[str, int] = {}  # each DS division it is for, and its level there; none for a storm
    unplaced: list[str] = []  # named DS divisions that could not be found on the map
    river: str = ""  # a flood's
    extends: int = 0  # when the earlier warning it extends was to end, if it names no areas of its own
    text: str = ""  # what the report says about a storm, in English
    path: list[StormPoint] = []  # a storm's


class WarningBoard(BaseModel):
    """The official warnings on the DMC's site."""

    id: str
    time: int  # when they were read
    warnings: list[OfficialWarning] = []
    unread: list[DmcReport] = []  # reports the app could not read, so people are sent to them
    checked: bool = True  # false when they were not read lately, so there may be more
    delayed: bool = False  # true when read from a copy of the DMC's site, which can be a few hours behind


class SavedMetWarning(BaseModel):
    """A Met warning as saved for the map's history: found by its end time, and kept whole as
    JSON text, as Firestore cannot store the outline's lists inside lists."""

    id: str
    until: int
    warning: str  # the MetWarning as JSON


class PhotoCheck(BaseModel):
    """What the AI sees in a citizen's photo. An estimate for officers to verify."""

    shows_flooding: bool
    water_depth: Literal["none", "ankle", "knee", "waist", "above_waist", "unclear"]
    people_in_danger: bool
    summary: str


class Report(BaseModel):
    """A citizen report from the map: what they see, and whether they need rescue."""

    id: str
    time: int
    lat: float
    lon: float
    text: str = ""
    sos: bool = False
    people: int | None = None
    photo: str | None = None  # a small JPEG as a data URL
    check: PhotoCheck | None = None
    seen_at: int | None = None  # when an officer marked it as seen


class AuditEntry(BaseModel):
    """One AI answer, kept with what it was based on so anyone can check it later."""

    id: str
    time: int
    kind: str
    model: str
    source: str
    prompt: str
    output: str
    asked: str = ""  # a person's own question or rumour, if that is what it answers


class Topic(BaseModel):
    """One thing many people are asking, for an officer to answer."""

    question: str  # in English
    messages: list[str]  # what people wrote, in their own words


class PlaceStatus(BaseModel):
    """Everything a citizen sees for the place they picked."""

    place: Place
    severity: Severity  # the worst of the river, the rain (the Met warning, or else the forecast) and official warnings
    headline: str  # what the level means, e.g. "Be ready", or what could not be checked
    reasons: list[Phrase]  # short, plain sentences
    advice: list[str]  # a few short steps
    gauge: GaugeStatus | None  # the nearest, if it is near enough to say something about this place
    gauge_distance_km: float | None
    rain: Rain | None
    outlook: RiverOutlook | None  # whether the river near here may rise; None if it can't be estimated
    flood_risk: FloodRisk | None  # whether this area may flood; None if it can't be estimated
    warnings: list[PublicWarning]  # warnings and answers approved by a DMC officer in this app
    official: list[OfficialWarning]  # from the reports on the DMC's site, each with its level here
    official_checked: bool  # false when those could not be read lately, so there may be more
    met_warnings: list[MetWarning]  # from the Department of Meteorology
    met_checked: bool  # false when its warnings could not be read lately, so there may be more
