"""Hazard profiles: one per disaster type."""

from .flood import FLOOD
from .landslide import LANDSLIDE
from .profile import UNKNOWN, HazardProfile, steps_crossed

__all__ = ["FLOOD", "LANDSLIDE", "UNKNOWN", "HazardProfile", "steps_crossed"]
