"""Reading official warnings out of the reports on the DMC's site, with one reader for each kind of warning."""

from .floods import FloodReader
from .landslides import LandslideReader
from .reader import WarningReader
from .storms import StormReader

__all__ = ["FloodReader", "LandslideReader", "StormReader", "WarningReader"]
