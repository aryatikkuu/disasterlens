"""A hazard profile: the rules that turn real measurements into warning levels.

These rules, never the AI, decide how serious things are.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from ..models import MetWarning, Severity

UNKNOWN = Severity(rank=-1, key="unknown", label="No warning levels", colour="#9e9e9e")


@dataclass(frozen=True)
class HazardProfile:
    """Everything that makes one disaster type different, kept as data.

    Adding a new hazard (landslides next) means adding one more profile, not changing code.
    """

    key: str
    name: str
    levels: tuple[Severity, ...]  # levels[0] is normal; levels[i] starts at a gauge's step i-1
    rain_levels: tuple[Severity, ...]  # same ranks as `levels`
    rain_steps_mm: tuple[float, ...]  # 24-hour rain where each rain level starts
    met_events: tuple[str, ...]  # Department of Meteorology warnings that set the rain level, e.g. "Heavy Rain"
    rain_alone_up_to: int  # the highest rank rain can set where the hazard has not happened before
    headlines: tuple[str, ...]  # what each rank means for a family, in a few words
    advice: tuple[tuple[str, ...], ...]  # a few short steps for each rank

    def assess(self, value: float, steps: Sequence[float] | None) -> Severity:
        """The warning level for a gauge reading, given that gauge's own steps."""
        if not steps:
            return UNKNOWN
        return self.levels[_steps_crossed(value, steps)]

    def assess_rain(self, mm_24h: float) -> Severity:
        """The warning level for the rain expected in the next 24 hours."""
        return self.rain_levels[_steps_crossed(mm_24h, self.rain_steps_mm)]

    def assess_met(self, warnings: Sequence[MetWarning]) -> Severity:
        """The rain level set by the Department of Meteorology's own warnings (yellow, amber, red)."""
        return self.rain_levels[max(warning.rank for warning in warnings)]

    def rain_here(self, rain: Severity, happened_here: bool) -> Severity:
        """The level rain sets for one place. Rain alone is not a flood, so where the hazard has
        not happened before, rain raises a place only up to `rain_alone_up_to`."""
        if happened_here or rain.rank <= self.rain_alone_up_to:
            return rain
        return self.levels[self.rain_alone_up_to]

    def sets_rain(self, warning: MetWarning) -> bool:
        """Whether a Met warning sets this hazard's rain level."""
        return warning.event in self.met_events

    def headline_for(self, severity: Severity) -> str:
        return self.headlines[max(severity.rank, 0)]

    def advice_for(self, severity: Severity) -> list[str]:
        return list(self.advice[max(severity.rank, 0)])


def _steps_crossed(value: float, steps: Sequence[float]) -> int:
    """How many of the ascending steps the value has reached."""
    return sum(value >= step for step in steps)
