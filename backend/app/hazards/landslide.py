"""Landslides: the National Building Research Institute's three warning levels."""

from ..models import Severity
from .flood import AMBER, GREEN, ORANGE, RED
from .profile import HazardProfile

LANDSLIDE = HazardProfile(
    levels=(
        Severity(rank=0, key="normal", label="Normal", colour=GREEN),
        Severity(rank=1, key="landslide_yellow", label="Landslide warning: Yellow", colour=AMBER),
        Severity(rank=2, key="landslide_amber", label="Landslide warning: Amber", colour=ORANGE),
        Severity(rank=3, key="landslide_red", label="Landslide warning: Red", colour=RED),
    ),
    headlines=("", "Watch for landslides", "Get ready to leave steep slopes", "Leave steep slopes now"),
    advice=(
        (),
        ("Stay away from steep slopes.", "Watch for cracks in the ground, leaning trees and muddy water.",
         "If you see them, leave and call 117."),
        ("If you live on or below a steep slope, get ready to leave.", "Pack papers, medicines, water and a torch.",
         "If you see cracks in the ground, leaning trees or muddy water, leave now."),
        ("If you live on or below a steep slope, leave now.", "Go to a safe centre, away from slopes.",
         "Call 117 if you need help."),
    ),
)
