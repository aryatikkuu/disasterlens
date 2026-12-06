"""Everything a citizen sees for the place they tap on the map."""

from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import TypeVar

import httpx

from ..hazards import NOT_CHECKED, HazardProfile
from ..models import FloodArea, GaugeStatus, HelpPlace, MetWarning, PlaceStatus, Rain, Severity, now
from ..sources.flood_maps import FloodMaps
from ..sources.flood_model import DEPTHS, FloodModel
from ..sources.geocode import Geocoder
from ..sources.help import HelpFinder
from ..sources.met_warnings import covering
from ..sources.weather import RainForecast
from .met_archive import MetArchive
from .records import WarningDesk
from .rivers import RiverService

STEADY_PER_HOUR = 0.02  # smaller changes than this count as steady, not rising or falling
SRI_LANKA_TIME = timezone(timedelta(hours=5, minutes=30))

Result = TypeVar("Result")


class PlaceService:
    """Joins the river, the rain (the Department of Meteorology's warning, or else the forecast),
    past floods (or, without an official map, the flood model) and official warnings for one
    point, plus nearby help.

    The warning level and every reason come from rules on real data, never from the AI.
    """

    def __init__(
        self,
        rivers: RiverService,
        weather: RainForecast,
        geocoder: Geocoder,
        help_finder: HelpFinder,
        flood_maps: FloodMaps,
        flood_model: FloodModel,
        met: MetArchive,
        warnings: WarningDesk,
        hazard: HazardProfile,
    ):
        self._rivers = rivers
        self._weather = weather
        self._geocoder = geocoder
        self._help_finder = help_finder
        self._flood_maps = flood_maps
        self._flood_model = flood_model
        self._met = met
        self._warnings = warnings
        self._hazard = hazard

    def status(self, lat: float, lon: float) -> PlaceStatus:
        lat, lon = _nearby(lat, lon)
        place = self._geocoder.name_of(lat, lon)
        nearest = self._rivers.nearest(lat, lon)
        gauge, distance = nearest if nearest else (None, None)
        rain = _or_fallback(lambda: self.rain(lat, lon), None)
        met = _or_fallback(lambda: covering(self._met.in_force(), lat, lon, place.district), [])
        met_rain = [warning for warning in met if self._hazard.sets_rain(warning)]
        past_floods = _or_fallback(lambda: self._flood_maps.covering(lat, lon), None)
        flooded_before = past_floods is None or bool(past_floods)  # maps not reachable: stay on the safe side
        rain_level = self._rain_level(met_rain, rain, flooded_before)
        met_checked = self._met.up_to_date()
        unchecked = _unchecked(gauge, met_rain, met_checked, rain)
        severity = max(
            [s for s in (gauge and gauge.severity, rain_level) if s], key=lambda s: s.rank, default=NOT_CHECKED
        )
        if unchecked and severity.rank <= 0:
            severity = NOT_CHECKED  # never say "No danger now" without checking both the river and the rain
        return PlaceStatus(
            place=place,
            severity=severity,
            headline=self._hazard.headline_for(severity, unchecked),
            reasons=[
                *unchecked.values(),
                *_reasons(nearest, met_rain, rain, past_floods or [], self._flood_model.depth_class(lat, lon)),
            ],
            advice=self._hazard.advice_for(severity),
            gauge=gauge,
            gauge_distance_km=distance,
            rain=rain,
            warnings=self._warnings.active(place.district),
            met_warnings=[warning.model_copy(update={"geometry": None}) for warning in met],  # the map has it
            met_checked=met_checked,
        )

    def help(self, lat: float, lon: float) -> list[HelpPlace]:
        """Hospitals, police and fire stations nearby. Asked for separately, as free map
        servers can be slow and the warning should never wait for them."""
        lat, lon = _nearby(lat, lon)
        return _or_fallback(lambda: self._help_finder.near(lat, lon), [])

    def rain(self, lat: float, lon: float) -> Rain:
        next_24h, next_72h = self._weather.rain_mm(lat, lon)
        return Rain(next_24h_mm=next_24h, next_72h_mm=next_72h, severity=self._hazard.assess_rain(next_24h))

    def _rain_level(self, met_rain: list[MetWarning], rain: Rain | None, flooded_before: bool) -> Severity | None:
        """The level the rain sets here: the Department of Meteorology's own warning first, else the
        forecast. Heavy rain counts as Alert where water has not reached before."""
        level = self._hazard.assess_met(met_rain) if met_rain else rain and rain.severity
        return level and self._hazard.rain_here(level, flooded_before)


def _unchecked(
    gauge: GaugeStatus | None, met_rain: list[MetWarning], met_checked: bool, rain: Rain | None
) -> dict[str, str]:
    """What could not be checked, the river or the rain, each with a sentence that says so."""
    missing = {}
    if not gauge:
        missing["river"] = "We have no river readings right now."
    if not met_rain and not met_checked:
        missing["rain"] = "We can't read the Department of Meteorology's warnings right now."
    elif not met_rain and not rain:
        missing["rain"] = "We can't get the rain forecast right now."
    return missing


def _reasons(
    nearest: tuple[GaugeStatus, float] | None,
    met_rain: list[MetWarning],
    rain: Rain | None,
    past_floods: list[FloodArea],
    modelled_depth: int,
) -> list[str]:
    """Why the place has its level, in short plain sentences built from the numbers.
    The exact numbers stay in the details below them."""
    reasons = []
    if nearest:  # named with its distance, as the nearest gauge may be on another river
        gauge, km = nearest
        where = f"The nearest river gauge, {gauge.gauge.name} on the {gauge.gauge.basin} ({_distance(km)} away),"
        reasons.append(
            f"{where} has no warning levels set." if gauge.severity.rank < 0
            else f"{where} is at {gauge.severity.label} level and {_trend(gauge.rise_per_hour)}."
        )
    if met_rain:  # the Department's own warning comes first; the forecast only fills the gaps
        reasons += [
            f"The Department of Meteorology has {_a(warning.label)} for {warning.event.lower()} here"
            f"{_from(warning.starts)}."
            for warning in met_rain
        ]
    elif rain:
        reasons.append(
            "No heavy rain is expected in the next day." if rain.severity.rank == 0
            else f"A weather forecast shows {rain.severity.label.lower()} in the next day "
            f"({round(rain.next_24h_mm)} mm). This is an estimate, not an official warning."
        )
    if past_floods:
        reasons.append(f"Water reached this spot in {_past(past_floods)}.")
    elif modelled_depth:  # official maps come first; the model only fills the gaps
        reasons.append(  # calm on purpose: it is a rare worst case, not a warning
            f"Worst case only: in a very rare, very big flood, water might reach this spot "
            f"(about {DEPTHS[modelled_depth]}). This is a computer estimate, not a warning."
        )
    return reasons


def _trend(rise_per_hour: float | None) -> str:
    rise = rise_per_hour or 0
    return "rising" if rise > STEADY_PER_HOUR else "falling" if rise < -STEADY_PER_HOUR else "not changing"


def _distance(km: float) -> str:
    return "less than 1 km" if km < 1 else f"{round(km)} km"


def _past(floods: list[FloodArea]) -> str:
    """e.g. "the Kelani Ganga floods of 1989 and 2016"."""
    years: dict[str, set[int]] = {}
    for flood in floods:
        years.setdefault(flood.basin, set()).add(flood.year)
    return _and([
        f"the {river} flood{'s' if len(found) > 1 else ''} of {_and([str(year) for year in sorted(found)])}"
        for river, found in years.items()
    ])


def _a(label: str) -> str:
    """Put "a" or "an" before a label, e.g. "an Amber Warning (Be Prepared)"."""
    return f"{'an' if label[0] in 'AEIOU' else 'a'} {label}"


def _from(starts: int) -> str:
    """When a warning that has not started yet starts, e.g. " from 7 Dec, 11:00 AM" (Sri Lanka time)."""
    if starts <= now():
        return ""
    return datetime.fromtimestamp(starts, SRI_LANKA_TIME).strftime(" from %-d %b, %-I:%M %p")


def _and(items: list[str]) -> str:
    """["a", "b", "c"] -> "a, b and c"."""
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def _nearby(lat: float, lon: float) -> tuple[float, float]:
    """Round to about 100 m, so taps close together share cached answers."""
    return round(lat, 3), round(lon, 3)


def _or_fallback(call: Callable[[], Result], fallback: Result) -> Result:
    """Use the fallback when a free public service is busy, so the rest of the page still works."""
    try:
        return call()
    except (httpx.HTTPError, ValueError, KeyError):
        return fallback
