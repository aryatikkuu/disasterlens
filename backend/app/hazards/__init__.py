"""Hazard profiles: one per disaster type. Floods first; landslides can be added the same way."""

from .flood import FLOOD
from .profile import UNKNOWN, HazardProfile, steps_crossed

__all__ = ["FLOOD", "UNKNOWN", "HazardProfile", "steps_crossed"]
