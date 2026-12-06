"""Everything a citizen sees for the place they tap on the map."""

from collections.abc import Callable
from typing import TypeVar

import httpx

from ..hazards import UNKNOWN, HazardProfile
from ..models import FloodArea, GaugeStatus, HelpPlace, Place, PlaceStatus, Rain
from ..sources.flood_maps import FloodMaps
from ..sources.flood_model import DEPTHS, FloodModel
from ..sources.geocode import Nominatim
from ..sources.help import HelpFinder
from ..sources.weather import OpenMeteo
from .records import WarningDesk
from .rivers import RiverService

STEADY_PER_HOUR = 0.02  # smaller changes than this count as steady, not rising or falling

Result = TypeVar("Result")


class PlaceService:
    """Joins the river, the rain forecast, past floods (or, without an official map, the flood
    model) and approved warnings for one point, plus nearby help.

    The warning level and every reason come from rules on real data, never from the AI.
    """

    def __init__(
        self,
        rivers: RiverService,
        weather: OpenMeteo,
        geocoder: Nominatim,
        help_finder: HelpFinder,
        flood_maps: FloodMaps,
        flood_model: FloodModel,
        warnings: WarningDesk,
        hazard: HazardProfile,
    ):
        self._rivers = rivers
        self._weather = weather
        self._geocoder = geocoder
        self._help_finder = help_finder
        self._flood_maps = flood_maps
        self._flood_model = flood_model
        self._warnings = warnings
        self._hazard = hazard

    def status(self, lat: float, lon: float) -> PlaceStatus:
        lat, lon = _nearby(lat, lon)
        place = _or_fallback(lambda: self._geocoder.name_of(lat, lon), Place(
            name="Selected place", district=None, lat=lat, lon=lon
        ))
        nearest = self._rivers.nearest(lat, lon)
        gauge, distance = nearest if nearest else (None, None)
        rain = _or_fallback(lambda: self.rain(lat, lon), None)
        past_floods = _or_fallback(lambda: self._flood_maps.covering(lat, lon), [])
        severity = max(
            [s for s in (gauge and gauge.severity, rain and rain.severity) if s], key=lambda s: s.rank, default=UNKNOWN
        )
        return PlaceStatus(
            place=place,
            severity=severity,
            headline=self._hazard.headline_for(severity),
            reasons=_reasons(gauge, rain, past_floods, self._flood_model.depth_class(lat, lon)),
            advice=self._hazard.advice_for(severity),
            gauge=gauge,
            gauge_distance_km=distance,
            rain=rain,
            warnings=self._warnings.active(place.district),
        )

    def help(self, lat: float, lon: float) -> list[HelpPlace]:
        """Hospitals, police and fire stations nearby. Asked for separately, as free map
        servers can be slow and the warning should never wait for them."""
        lat, lon = _nearby(lat, lon)
        return _or_fallback(lambda: self._help_finder.near(lat, lon), [])

    def rain(self, lat: float, lon: float) -> Rain:
        next_24h, next_72h = self._weather.rain_mm(lat, lon)
        return Rain(next_24h_mm=next_24h, next_72h_mm=next_72h, severity=self._hazard.assess_rain(next_24h))


def _reasons(
    gauge: GaugeStatus | None,
    rain: Rain | None,
    past_floods: list[FloodArea],
    modelled_depth: int,
) -> list[str]:
    """Why the place has its level, in short plain sentences built from the numbers.
    The exact numbers stay in the details below them."""
    reasons = []
    if gauge and gauge.severity.rank < 0:
        reasons.append(f"The {gauge.gauge.basin} near you is measured, but has no warning levels set.")
    elif gauge:
        reasons.append(
            f"The {gauge.gauge.basin} near you is at {gauge.severity.label} level and {_trend(gauge.rise_per_hour)}."
        )
    if rain:
        reasons.append(
            "No heavy rain is expected in the next day." if rain.severity.rank == 0
            else f"{rain.severity.label} is expected in the next day ({round(rain.next_24h_mm)} mm)."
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


def _past(floods: list[FloodArea]) -> str:
    """e.g. "the Kelani Ganga floods of 1989 and 2016"."""
    years: dict[str, set[int]] = {}
    for flood in floods:
        years.setdefault(flood.basin, set()).add(flood.year)
    return _and([
        f"the {river} flood{'s' if len(found) > 1 else ''} of {_and([str(year) for year in sorted(found)])}"
        for river, found in years.items()
    ])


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
