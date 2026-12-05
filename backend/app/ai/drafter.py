"""Drafts public warnings for officers. Nothing is sent until an officer approves it."""

from collections.abc import Sequence

from google.genai import types

from ..hazards import HazardProfile
from ..models import WarningText
from ..services.rivers import RiverService
from ..sources.dmc import DmcReports
from .facts import describe_gauges
from .gemini import Gemini

PROMPT = """Draft a public flood warning from these official facts.

Facts:
{facts}

Officer's note: {note}

Fill in:
- level: the most serious level the facts support, one of: {levels}
- districts: the districts the facts name (an empty list means island-wide)
- en, si, ta: the same warning in English, Sinhala and Tamil, under 80 words each.
  Say what is happening, where, and what people should do now.
- si_back, ta_back: your Sinhala and Tamil warnings translated back into English, sentence by
  sentence, so an officer who reads only English can check them."""


class WarningDrafter:
    """Turns a DMC report or the live gauges into a three-language draft."""

    def __init__(self, gemini: Gemini, dmc: DmcReports, rivers: RiverService, hazard: HazardProfile):
        self._gemini = gemini
        self._dmc = dmc
        self._rivers = rivers
        self._levels = ", ".join(level.key for level in hazard.levels)

    def from_report(self, url: str, note: str = "") -> WarningText:
        """Draft from an official DMC report (the PDF is read by Gemini)."""
        pdf = types.Part.from_bytes(data=self._dmc.pdf(url), mime_type="application/pdf")
        return self._draft("The attached PDF, an official DMC report.", note, url, [pdf])

    def from_gauges(self, note: str = "") -> WarningText:
        """Draft from the river gauges that are above normal right now."""
        return self._draft(describe_gauges(self._rivers.current()), note, "Irrigation Department gauges")

    def _draft(self, facts: str, note: str, source: str, files: Sequence[types.Part] = ()) -> WarningText:
        prompt = PROMPT.format(facts=facts, note=note or "none", levels=self._levels)
        return self._gemini.ask("warning_draft", prompt, WarningText, source, files)
