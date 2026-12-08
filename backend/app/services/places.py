"""Everything a citizen sees for the place they tap on the map."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import TypeVar

import httpx

from ..clock import DAY, HOUR, local_time, now
from ..hazards import LANDSLIDE, UNKNOWN, HazardProfile
from ..models import (
    FloodArea, GaugeStatus, HelpPlace, MetWarning, OfficialWarning, Phrase, PlaceStatus, Rain, Severity, phrase,
)
from ..sources.flood_maps import FloodMaps
from ..sources.flood_model import DEPTHS, FloodModel
from ..sources.geocode import Geocoder
from ..sources.help import HelpFinder
from ..sources.met_warnings import LEVELS, covering
from ..sources.weather import RainForecast
from .flood_risk import FloodRiskService
from .met_archive import MetArchive
from .official import OfficialWarnings
from .outlook import OutlookService
from .records import WarningDesk
from .rivers import KNOWN, NEAR_KM, RiverService

NearGauges = list[tuple[GaugeStatus, float]]  # each gauge and how far it is in km, nearest first
Result = TypeVar("Result")


class PlaceService:
    """Joins the river, the rain (the Department of Meteorology's warning, or else the forecast),
    past floods (or, without an official map, the flood model) and official warnings for one
    point, plus the outlook for its river and area, and nearby help.

    The warning level and every reason come from rules on real data, never from the AI. It is the flood's or, if
    that is worse, the landslide's.
    """

    def __init__(
        self,
        rivers: RiverService,
        outlook: OutlookService,
        flood_risk: FloodRiskService,
        weather: RainForecast,
        geocoder: Geocoder,
        help_finder: HelpFinder,
        flood_maps: FloodMaps,
        flood_model: FloodModel,
        met: MetArchive,
        official: OfficialWarnings,
        warnings: WarningDesk,
        hazard: HazardProfile,
    ):
        self._rivers = rivers
        self._outlook = outlook
        self._flood_risk = flood_risk
        self._weather = weather
        self._geocoder = geocoder
        self._help_finder = help_finder
        self._flood_maps = flood_maps
        self._flood_model = flood_model
        self._met = met
        self._official = official
        self._warnings = warnings
        self._hazard = hazard

    def status(self, lat: float, lon: float) -> PlaceStatus:
        lat, lon = _nearby(lat, lon)
        place = self._geocoder.name_of(lat, lon)
        gauges = self._rivers.near(lat, lon)
        gauge, distance = gauges[0] if gauges and gauges[0][1] <= NEAR_KM else (None, None)
        with ThreadPoolExecutor() as pool:  # all at once, as each can take a second or two
            asked = (
                pool.submit(_or_fallback, lambda: self.rain(lat, lon), None),
                pool.submit(_or_fallback, lambda: covering(self._met.in_force(), lat, lon, place.district), []),
                pool.submit(_or_fallback, lambda: self._flood_maps.covering(lat, lon), None),
            )
        rain, met, past_floods = (answer.result() for answer in asked)
        met_rain = [warning for warning in met if self._hazard.sets_rain(warning)]
        flooded_before = past_floods is None or bool(past_floods)  # maps not reachable: stay on the safe side
        rain_level = self._rain_level(met_rain, rain, flooded_before)
        depth = self._flood_model.depth_class(lat, lon)
        official = self._official.at(lat, lon)
        warned = _warned(official)
        levels = [status.severity for status, _ in gauges] + ([rain_level] if rain_level else [])
        if "flood" in warned:
            levels.append(self._hazard.warned_here(warned["flood"], can_reach=flooded_before or depth > 0))
        flood = max(levels, key=lambda level: level.rank, default=UNKNOWN)
        met_checked = self._met.up_to_date()
        unchecked = _unchecked(gauges, met_rain, met_checked, rain, official)
        if unchecked and flood.rank <= 0:
            flood = UNKNOWN  # never say there is no danger without checking both the river and the rain
        dangers = [(self._hazard, flood)]
        if "landslide" in warned:
            dangers.append((LANDSLIDE, LANDSLIDE.levels[warned["landslide"]]))
        dangers.sort(key=lambda danger: danger[1].rank, reverse=True)  # the worst first
        hazard, severity = dangers[0]
        reporting = next((status.gauge for status, km in gauges if status.fresh and km <= NEAR_KM), None)
        reasons = _reasons(gauges, met_rain, rain, past_floods or [], depth)
        return PlaceStatus(
            place=place,
            severity=severity,
            headline=next(iter(unchecked)) if severity == UNKNOWN else hazard.headline_for(severity),
            reasons=[
                *map(_official_reason, (warning for warning in official if warning.kind in warned)),
                *unchecked.values(), *(reason for reason in reasons if reason not in unchecked.values()),
            ],
            advice=list(dict.fromkeys(hazard.advice_for(severity) + [  # and the first step for the other danger, once
                other.advice_for(level)[0] for other, level in dangers[1:] if level.rank > 0
            ])),
            gauge=gauge,
            gauge_distance_km=distance,
            rain=rain,
            outlook=reporting and self._outlook.at(reporting),
            flood_risk=_or_fallback(lambda: self._flood_risk.at(lat, lon, flood), None),
            warnings=self._warnings.active(place.district),
            official=official,
            official_checked=self._official.current().checked,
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


def _warned(official: list[OfficialWarning]) -> dict[str, int]:
    """The highest level of each kind of official warning in force."""
    ranked = sorted(official, key=lambda warning: warning.rank)
    return {warning.kind: warning.rank for warning in ranked if warning.until > now()}


def _unchecked(
    gauges: NearGauges, met_rain: list[MetWarning], met_checked: bool, rain: Rain | None,
    official: list[OfficialWarning],
) -> dict[str, Phrase]:
    """What could not be checked, the slopes, the rain or the river: a headline for each, and why."""
    missing = {}
    ended = next((warning for warning in official if warning.kind == "landslide" and warning.until <= now()), None)
    if ended:
        missing["Landslides: call 117 to check"] = phrase(
            "The landslide warning here ended at {time}. There may be a new one.", time=local_time(ended.until)
        )
    if not met_rain and not (met_checked and rain):
        missing["We can't check the rain right now"] = (
            phrase("We can't get the rain forecast right now.") if met_checked
            else phrase("We can't read the Department of Meteorology's warnings right now.")
        )
    gauge, km = gauges[0] if gauges else (None, None)
    if not gauge:
        missing["We can't check the river right now"] = phrase("We have no river readings right now.")
    elif km > NEAR_KM:
        missing["No river gauge near here"] = phrase("There is no river gauge within {km} km.", km=NEAR_KM)
    elif not gauge.fresh:
        missing["We can't check the river right now"] = _gauge_reason(gauge, km)
    elif gauge.severity == UNKNOWN:
        missing["We can't check the river here"] = _gauge_reason(gauge, km)
    return missing


def _reasons(
    gauges: NearGauges,
    met_rain: list[MetWarning],
    rain: Rain | None,
    past_floods: list[FloodArea],
    modelled_depth: int,
) -> list[Phrase]:
    """Why the place has its level, in short plain sentences built from the numbers.
    The exact numbers stay in the details below them."""
    reasons = [_gauge_reason(gauge, km) for gauge, km in gauges]
    if met_rain:  # the Department's own warning comes first; the forecast only fills the gaps
        reasons += [_met_reason(warning) for warning in met_rain]
    elif rain:
        reasons.append(
            phrase("No heavy rain is expected in the next day.") if rain.severity.rank == 0
            else phrase(
                "Weather forecast for the next day: {rain} ({mm} mm). This is an estimate, not an official warning.",
                rain=rain.severity.label, mm=round(rain.next_24h_mm),
            )
        )
    if past_floods:
        reasons += [
            phrase("Water from the {river} reached this spot in {years}.", river=river, years=years)
            for river, years in _past(past_floods).items()
        ]
    elif modelled_depth:  # official maps come first; the model only fills the gaps
        reasons.append(phrase(  # calm on purpose: it is a rare worst case, not a warning
            "Worst case only: in a very rare, very big flood, water might reach this spot (about {depth}). "
            "This is a computer estimate, not a warning.",
            depth=DEPTHS[modelled_depth],
        ))
    return reasons


def _gauge_reason(status: GaugeStatus, km: float) -> Phrase:
    """What one gauge says: which it is, on which river and how far, as it may be on another river."""
    gauge, age = status.gauge, now() - status.time
    which = {"gauge": gauge.name, "river": gauge.basin, "km": max(1, round(km))}
    if age > KNOWN:
        return phrase(
            "The river gauge {gauge} on the {river} ({km} km away) has not reported for {days} days.",
            days=round(age / DAY), **which,
        )
    if status.severity == UNKNOWN:
        return phrase("The river gauge {gauge} on the {river} ({km} km away) has no warning levels set.", **which)
    if not status.fresh:
        return phrase(
            "The river gauge {gauge} on the {river} ({km} km away) last reported {hours} hours ago, at {level} level.",
            hours=round(age / HOUR), level=status.severity.label, **which,
        )
    return phrase(
        "The river gauge {gauge} on the {river} ({km} km away) is at {level} level and {trend}.",
        level=status.severity.label, trend=status.trend, **which,
    )


def _met_reason(warning: MetWarning) -> Phrase:
    """A warning from the Department of Meteorology and, if it has not started yet, when it starts."""
    what = {"label": warning.label, "event": warning.event}
    if warning.starts <= now():
        return phrase("Department of Meteorology warning here: {label}, {event}.", **what)
    starts = local_time(warning.starts)
    return phrase("Department of Meteorology warning here from {starts}: {label}, {event}.", starts=starts, **what)


def _official_reason(warning: OfficialWarning) -> Phrase:
    """A landslide, flood or storm warning from the DMC's site, e.g. "Official landslide warning: Red, until …"."""
    return phrase(
        "Official {kind} warning: {level}, until {time}.",
        kind=warning.kind, level=LEVELS[warning.rank - 1].capitalize(), time=local_time(warning.until),
    )


def _past(floods: list[FloodArea]) -> dict[str, str]:
    """The years each river flooded here, e.g. {"Kelani Ganga": "1989, 2016"}."""
    years: dict[str, set[int]] = {}
    for flood in floods:
        years.setdefault(flood.basin, set()).add(flood.year)
    return {river: ", ".join(map(str, sorted(found))) for river, found in years.items()}


def _nearby(lat: float, lon: float) -> tuple[float, float]:
    """Round to about 100 m, so taps close together share cached answers."""
    return round(lat, 3), round(lon, 3)


def _or_fallback(call: Callable[[], Result], fallback: Result) -> Result:
    """Use the fallback when a free public service is busy, so the rest of the page still works."""
    try:
        return call()
    except (httpx.HTTPError, ValueError, KeyError):
        return fallback
