"""Floods: the Irrigation Department's three river levels, plus heavy rain."""

from ..models import Severity
from .profile import HazardProfile

GREEN, AMBER, ORANGE, RED = "#2e7d32", "#f9a825", "#ef6c00", "#c62828"

FLOOD = HazardProfile(
    key="flood",
    name="Flood",
    # Each gauge publishes its own alert, minor flood and major flood levels.
    levels=(
        Severity(rank=0, key="normal", label="Normal", colour=GREEN),
        Severity(rank=1, key="alert", label="Alert", colour=AMBER),
        Severity(rank=2, key="minor", label="Minor flood", colour=ORANGE),
        Severity(rank=3, key="major", label="Major flood", colour=RED),
    ),
    # Rain in the next 24 hours, in the steps the Department of Meteorology's forecasts use.
    rain_levels=(
        Severity(rank=0, key="light", label="No heavy rain", colour=GREEN),
        Severity(rank=1, key="fairly_heavy", label="Fairly heavy rain", colour=AMBER),
        Severity(rank=2, key="heavy", label="Heavy rain", colour=ORANGE),
        Severity(rank=3, key="very_heavy", label="Very heavy rain", colour=RED),
    ),
    rain_steps_mm=(75, 100, 150),
    # When the Department of Meteorology has one of these warnings out for a place, its level
    # (yellow, amber, red) sets the rain level there instead of the forecast.
    met_events=("Heavy Rain",),
    # Where no official map shows water reaching before, heavy rain (amber) means "Be ready", as
    # the Met's own amber says "Be Prepared". Very heavy rain (red) is never lowered.
    rain_needs_history=2,
    # What each level means for a family, in a few words, then what to do. Kept short on purpose.
    headlines=("No flood danger now", "Be ready", "Get ready to leave", "Danger: move to safety"),
    advice=(
        ("Know where your nearest high ground is.", "Keep important papers in a waterproof bag."),
        ("Pack papers, medicines, water and a torch.", "Charge your phone.", "Listen for DMC news."),
        ("Move valuables up high.", "Check on elderly neighbours.", "Leave if officials tell you to."),
        ("Go to high ground or a safe centre now.", "Never walk or drive through moving water.",
         "Call 117 if you need help."),
    ),
)
