"""Which areas may flood in the next 3 days, from the rain forecast and the rivers now.

An area is a Divisional Secretariat (DS) division. How much rain it takes for each one to flood was learnt from
past floods, in flood_risk_training.py. The estimate never changes a place's warning level, and is always
called an estimate.
"""

from functools import cache

from pydantic import BaseModel

from ..files import DATA
from ..hazards import steps_crossed
from ..models import FloodRisk, Phrase, Place, Severity
from ..sources.ds_divisions import DsDivisions
from ..sources.weather import RainForecast
from .rivers import RiverService

FILE = DATA / "flood_risk.json"
SQUARE = 0.25  # degrees, about 28 km: the rain is asked for once in each square this big, as in what was learnt

# Purple, as it is neither a warning level's colour nor water's, so an estimate is never mistaken for a warning.
LEVELS = (
    Severity(rank=0, key="low", label="Low risk", colour="#d9cdea"),
    Severity(rank=1, key="medium", label="Medium risk", colour="#a64bd6"),
    Severity(rank=2, key="high", label="High risk", colour="#4a0078"),
)

# Whatever the rain, the warning levels that make the risk medium, then high: of a river in the area (Alert, then
# Minor flood), and of one place in it (Alert, then the worst).
RIVER_STEPS, PLACE_STEPS = (1, 2), (1, 3)


class Area(BaseModel):
    place: Place
    rain_steps: list[float]  # the rain in 3 days that makes the risk medium, then high


class FloodLessons(BaseModel):
    """What was learnt from past floods, saved in app/data."""

    areas: list[Area]
    tested: list[Phrase]  # how often it was right about the past


@cache
def lessons() -> FloodLessons:
    return FloodLessons.model_validate_json(FILE.read_text(encoding="utf-8"))


class FloodRiskService:
    """Compares the rain on its way to each area with the rain that has brought floods there."""

    def __init__(self, divisions: DsDivisions, weather: RainForecast, rivers: RiverService):
        self._divisions = divisions
        self._weather = weather
        self._rivers = rivers

    def everywhere(self) -> list[FloodRisk]:
        """Every area, the most at risk first."""
        rivers = self._high_rivers()
        risks = [self._risk(area, rivers) for area in lessons().areas]
        return sorted(risks, key=lambda risk: (-risk.risk.rank, -risk.rain_mm / risk.rain_steps[0]))

    def at(self, lat: float, lon: float, level: Severity) -> FloodRisk | None:
        """The area a point is in, or None at sea. The point's own rain and warning level count too, so the risk
        never makes them look small."""
        name = self._divisions.at(lat, lon)
        area = next((area for area in lessons().areas if area.place.name == name), None)
        return area and self._risk(area, self._high_rivers(), self._rain(lat, lon), level.rank)

    def _risk(
        self, area: Area, rivers: dict[str | None, int], place_mm: float = 0, place_rank: int = 0
    ) -> FloodRisk:
        """The worst of the risk from the rain, from a river that is already high, and from a place's warning level."""
        rain_mm = max(place_mm, self._rain(*square(area.place)))
        rank = max(
            steps_crossed(rain_mm, area.rain_steps),
            steps_crossed(rivers.get(area.place.name, 0), RIVER_STEPS),
            steps_crossed(place_rank, PLACE_STEPS),
        )
        return FloodRisk(area=area.place, risk=LEVELS[rank], rain_mm=rain_mm, rain_steps=area.rain_steps)

    def _rain(self, lat: float, lon: float) -> float:
        """The rain on its way in 3 days."""
        return self._weather.rain_mm(lat, lon)[1]

    def _high_rivers(self) -> dict[str | None, int]:
        """The areas where a river is above normal now, and the worst rank there."""
        high = sorted((s for s in self._rivers.current() if s.severity.rank > 0), key=lambda s: s.severity.rank)
        return {self._divisions.at(s.gauge.lat, s.gauge.lon): s.severity.rank for s in high}


def square(place: Place) -> tuple[float, float]:
    """The middle (lat, lon) of the square a place is in."""
    return round(place.lat / SQUARE) * SQUARE, round(place.lon / SQUARE) * SQUARE
