"""A hazard profile: the rules that turn real measurements into warning levels.

These rules, never the AI, decide how serious things are.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from ..models import MetWarning, Severity

GREY = "#9e9e9e"
UNKNOWN = Severity(rank=-1, key="unknown", label="No warning levels", colour=GREY)  # a gauge's
NOT_CHECKED = Severity(rank=-1, key="not_checked", label="Not known", colour=GREY)  # a place's, with data missing
NOT_CHECKED_ADVICE = ("Listen for DMC news.", "Call 117 to ask.")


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
    rain_needs_history: int  # rain of this rank counts in full only where the hazard has happened before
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
        """The level rain sets for one place. Rain of rank `rain_needs_history` counts one level
        lower where the hazard has not happened before. Worse rain always counts in full."""
        if rain.rank == self.rain_needs_history and not happened_here:
            return self.levels[rain.rank - 1]
        return rain

    def sets_rain(self, warning: MetWarning) -> bool:
        """Whether a Met warning sets this hazard's rain level."""
        return warning.event in self.met_events

    def headline_for(self, severity: Severity, unchecked: Iterable[str] = ()) -> str:
        """What a place's level means or, when there is none, what could not be checked."""
        if severity.rank < 0:
            return f"We can't check the {' or the '.join(unchecked)} right now"
        return self.headlines[severity.rank]

    def advice_for(self, severity: Severity) -> list[str]:
        return list(NOT_CHECKED_ADVICE if severity.rank < 0 else self.advice[severity.rank])


def _steps_crossed(value: float, steps: Sequence[float]) -> int:
    """How many of the ascending steps the value has reached."""
    return sum(value >= step for step in steps)
