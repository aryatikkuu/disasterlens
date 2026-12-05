"""The three records people act on: warnings, citizen reports, and the AI log."""

from collections.abc import Callable

from ..models import AuditEntry, PhotoCheck, PublicWarning, Report, WarningText, new_id, now
from ..store import Collection

HOUR = 3600
WARNING_HOURS = 24  # an approved warning shows to citizens for a day, unless replaced sooner


class WarningDesk:
    """Warnings move from an AI draft to an officer's approval. Only approved ones reach citizens."""

    def __init__(self, warnings: Collection[PublicWarning]):
        self._warnings = warnings

    def add_draft(self, text: WarningText, source: str) -> PublicWarning:
        return self._warnings.put(PublicWarning(
            id=new_id(), status="draft", text=text, source=source, drafted_at=now()
        ))

    def approve(self, warning_id: str, officer: str, text: WarningText) -> PublicWarning:
        """Publish a draft with the officer's edits, and record who approved it."""
        warning = self._warnings.get(warning_id)
        if warning is None:
            raise KeyError(warning_id)
        return self._warnings.put(warning.model_copy(update={
            "status": "published", "text": text, "approved_by": officer, "approved_at": now()
        }))

    def recent(self, hours: int = 72) -> list[PublicWarning]:
        """Drafts and published warnings, newest first, for the officer console."""
        return self._warnings.since("drafted_at", now() - hours * HOUR)

    def active(self, district: str | None = None) -> list[PublicWarning]:
        """Published warnings citizens should see: for their district, or island-wide."""
        published = self._warnings.since("approved_at", now() - WARNING_HOURS * HOUR)
        wanted = (district or "").lower()
        return [
            warning for warning in published
            if not warning.text.districts or wanted in (d.lower() for d in warning.text.districts)
        ]


class ReportInbox:
    """Citizen reports from the map. SOS calls come first for officers."""

    def __init__(self, reports: Collection[Report], check_photo: Callable[[str], PhotoCheck] | None):
        self._reports = reports
        self._check_photo = check_photo  # None when the AI is switched off

    def add(self, report: Report) -> Report:
        if report.photo and self._check_photo:
            report.check = self._check_photo(report.photo)
        return self._reports.put(report)

    def recent(self, hours: int = 48) -> list[Report]:
        reports = self._reports.since("time", now() - hours * HOUR)
        return sorted(reports, key=lambda report: not report.sos)  # stable: still newest first


class AuditLog:
    """Every AI answer, with what it was based on, so it can be checked later."""

    def __init__(self, entries: Collection[AuditEntry]):
        self._entries = entries

    def record(self, kind: str, model: str, source: str, prompt: str, output: str) -> None:
        self._entries.put(AuditEntry(
            id=new_id(), time=now(), kind=kind, model=model, source=source, prompt=prompt, output=output
        ))

    def recent(self, hours: int = 72) -> list[AuditEntry]:
        return self._entries.since("time", now() - hours * HOUR)
