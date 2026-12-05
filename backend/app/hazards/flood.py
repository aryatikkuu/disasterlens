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
        Severity(rank=0, key="light", label="Light or no rain", colour=GREEN),
        Severity(rank=1, key="fairly_heavy", label="Fairly heavy rain", colour=AMBER),
        Severity(rank=2, key="heavy", label="Heavy rain", colour=ORANGE),
        Severity(rank=3, key="very_heavy", label="Very heavy rain", colour=RED),
    ),
    rain_steps_mm=(75, 100, 150),
    advice=(
        "No flood warning here now. Know your nearest high ground and keep important papers "
        "in a waterproof bag.",
        "Get ready: keep documents, medicines, water and a torch together, charge your phone "
        "and follow DMC news.",
        "Flooding is possible. Move valuables up, be ready to leave, check on elderly "
        "neighbours, and leave if officials tell you to.",
        "Serious flooding. Go to high ground or a safe centre if told to, never walk or drive "
        "through flowing water, and call 117 if you need help.",
    ),
)
