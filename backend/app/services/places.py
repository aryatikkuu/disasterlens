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
            reasons=_reasons(gauge, distance, rain, past_floods, self._flood_model.depth_class(lat, lon)),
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
    distance: float | None,
    rain: Rain | None,
    past_floods: list[FloodArea],
    modelled_depth: int,
) -> list[str]:
    """Plain sentences explaining the warning level, built from the numbers."""
    reasons = []
    if gauge:
        rise = gauge.rise_per_hour or 0
        trend = "rising" if rise > STEADY_PER_HOUR else "falling" if rise < -STEADY_PER_HOUR else "steady"
        reasons.append(
            f"The nearest river gauge, {gauge.gauge.name} on the {gauge.gauge.basin} ({distance} km away), "
            f"is at {gauge.severity.label.lower()} level and {trend}."
        )
    if rain:
        reasons.append(
            f"{rain.next_24h_mm} mm of rain is forecast in the next 24 hours ({rain.severity.label.lower()})."
        )
    if past_floods:
        reasons.append(
            "Official flood maps show water reached this place in the "
            + ", ".join(area.name for area in past_floods) + "."
        )
    elif modelled_depth:  # official maps come first; the model only fills the gaps
        reasons.append(
            "A global flood model (EU Copernicus, not an official map) shows a 1-in-100-year flood "
            f"could reach this place, about {DEPTHS[modelled_depth]} deep."
        )
    return reasons


def _nearby(lat: float, lon: float) -> tuple[float, float]:
    """Round to about 100 m, so taps close together share cached answers."""
    return round(lat, 3), round(lon, 3)


def _or_fallback(call: Callable[[], Result], fallback: Result) -> Result:
    """Use the fallback when a free public service is busy, so the rest of the page still works."""
    try:
        return call()
    except (httpx.HTTPError, ValueError, KeyError):
        return fallback
