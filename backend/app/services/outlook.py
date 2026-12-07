"""What may come: the rain around the country, which rivers may reach Alert level in the next 24 hours, from how
high each one is now and the rain forecast, and which areas may flood (flood_risk.py).

The estimate for the rivers was learnt from past river readings, in outlook_training.py. It never changes a place's
warning level, and is always called an estimate.
"""

from collections import defaultdict
from functools import cache
from math import exp, sqrt
from statistics import mean

from pydantic import BaseModel

from ..clock import HOUR, now
from ..files import DATA
from ..models import Gauge, GaugeStatus, Outlook, Phrase, Place, RiverOutlook, Severity, TownRain, phrase
from ..sources.geocode import Geocoder
from ..sources.weather import RainForecast
from ..store import Collection
from . import flood_risk
from .rivers import TREND_WINDOW, RiverService

FILE = DATA / "outlook.json"
LATEST = "latest"  # only the latest estimate is kept
KEPT = HOUR  # it is worked out every 15 minutes; if that fails for this long, there is no estimate

# Not the warning levels' colours, so an estimate is never mistaken for one of them.
LOW = Severity(rank=0, key="low", label="Low", colour="#78909c")
POSSIBLE = Severity(rank=1, key="possible", label="Possible", colour="#5c6bc0")
LIKELY = Severity(rank=2, key="likely", label="Likely", colour="#283593")
POSSIBLE_FROM, LIKELY_FROM = 0.2, 0.5


class Lessons(BaseModel):
    """What was learnt from the past (a logistic regression), saved in app/data."""

    usual: dict[str, float]  # each gauge's usual level: its median
    base: float
    weights: list[float]  # how much each of the `signs` counts
    tested: list[Phrase]  # how often it was right about the past

    def chance(self, signs: list[float]) -> float:
        """How likely a river is to reach Alert level, from 0 to 1."""
        return 1 / (1 + exp(-self.base - sum(weight * sign for weight, sign in zip(self.weights, signs))))


@cache
def lessons() -> Lessons:
    return Lessons.model_validate_json(FILE.read_text(encoding="utf-8"))


class OutlookService:
    """Works out the outlook in the collect job, as asking for the rain at every gauge, town and area takes a while."""

    def __init__(
        self, rivers: RiverService, weather: RainForecast, areas: flood_risk.FloodRiskService, geocoder: Geocoder,
        saved: Collection[Outlook],
    ):
        self._rivers = rivers
        self._weather = weather
        self._areas = areas
        self._geocoder = geocoder
        self._saved = saved

    def save(self) -> int:
        """Save the rain in every main town, an estimate for every river that is at a normal level now, the
        likeliest to rise first, and one for every area. Returns how many rivers."""
        usual = lessons().usual
        statuses = [status for status in self._rivers.current() if status.gauge.id in usual]
        gauges = [status.gauge for status in statuses]
        rain = {gauge.id: self._next_day(gauge) for gauge in gauges}
        over_river = river_rain(gauges, rain)

        def chance(status: GaugeStatus) -> float:
            gauge = status.gauge
            return lessons().chance(signs(
                gauge.steps[0], usual[gauge.id], status.level, status.rise_per_hour, rain[gauge.id], over_river[gauge.basin]
            ))

        normal = [s for s in statuses if s.fresh and s.severity.rank == 0 and usual[s.gauge.id] < s.gauge.steps[0]]
        chances = sorted(((chance(status), status) for status in normal), key=lambda item: -item[0])
        rivers = [_river(status, chance, rain[status.gauge.id]) for chance, status in chances]
        towns = [TownRain(place=town, mm=self._next_day(town)) for town in self._geocoder.main_towns()]
        self._saved.put(Outlook(
            id=LATEST, time=now(), rain=towns, rivers=rivers, tested=lessons().tested,
            areas=self._areas.everywhere(), areas_tested=flood_risk.lessons().tested,
        ))
        return len(rivers)

    def _next_day(self, spot: Gauge | Place) -> float:
        """The rain expected there in the next 24 hours, in millimetres."""
        return self._weather.rain_mm(round(spot.lat, 3), round(spot.lon, 3))[0]

    def current(self) -> Outlook | None:
        """The latest estimate, or None if there has not been one lately."""
        saved = self._saved.get(LATEST)
        return saved if saved and now() - saved.time < KEPT else None

    def at(self, gauge: Gauge) -> RiverOutlook | None:
        """The estimate for one gauge, or None if it is already high or can't be estimated."""
        outlook = self.current()
        return next((river for river in outlook.rivers if river.gauge.id == gauge.id), None) if outlook else None


def signs(
    alert: float, usual: float, level: float, rise_per_hour: float | None, rain_mm: float, river_rain_mm: float
) -> list[float]:
    """What the estimate goes by: how far the river is on its way from its usual level (0) to Alert (1), how
    much of that way it rose in the last 3 hours, and the rain forecast for the next 24 hours, at the gauge and
    over the whole river. The rain's square root is used, as the first 50 mm matter more than the next."""
    way = alert - usual
    return [
        _limited((level - usual) / way),
        _limited((rise_per_hour or 0) * TREND_WINDOW / HOUR / way),
        sqrt(rain_mm),
        sqrt(river_rain_mm),
    ]


def river_rain(gauges: list[Gauge], rain: dict[str, float]) -> dict[str, float]:
    """The rain over each river: the average at its gauges."""
    amounts = defaultdict(list)
    for gauge in gauges:
        amounts[gauge.basin].append(rain[gauge.id])
    return {river: mean(mm) for river, mm in amounts.items()}


def in_words(chance: float) -> Severity:
    return LIKELY if chance >= LIKELY_FROM else POSSIBLE if chance >= POSSIBLE_FROM else LOW


def _river(status: GaugeStatus, chance: float, rain_mm: float) -> RiverOutlook:
    gauge, words = status.gauge, in_words(chance)
    return RiverOutlook(gauge=gauge, level=status.level, rain_mm=rain_mm, chance=words, text=_sentence(gauge, words))


def _sentence(gauge: Gauge, chance: Severity) -> Phrase:
    where = {"river": gauge.basin, "gauge": gauge.name}
    if chance == LIKELY:
        return phrase("The {river} at {gauge} is likely to rise to Alert level.", **where)
    if chance == POSSIBLE:
        return phrase("The {river} at {gauge} could rise to Alert level.", **where)
    return phrase("The {river} at {gauge} will probably stay below Alert level.", **where)


def _limited(share: float) -> float:
    """Keep a freak reading from deciding everything."""
    return max(-1.0, min(1.5, share))
