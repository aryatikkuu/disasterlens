"""The three records people act on: warnings, citizen reports, and the AI log."""

from collections.abc import Callable

from ..models import AuditEntry, Draft, PhotoCheck, PublicWarning, Report, WarningText, new_id, now
from ..store import Collection

HOUR = 3600
WARNING_HOURS = 24  # an approved warning or answer shows to citizens for a day, unless replaced sooner


class WarningDesk:
    """Warnings, and answers to what people ask, move from an AI draft to an officer's approval. Only
    approved ones reach citizens."""

    def __init__(self, warnings: Collection[PublicWarning]):
        self._warnings = warnings

    def add_draft(self, draft: Draft) -> PublicWarning:
        return self._warnings.put(PublicWarning(**dict(draft), id=new_id(), status="draft", drafted_at=now()))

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

    def published(self) -> list[PublicWarning]:
        """Every warning and answer citizens somewhere can see now."""
        return self._warnings.since("approved_at", now() - WARNING_HOURS * HOUR)

    def active(self, district: str | None = None) -> list[PublicWarning]:
        """The ones citizens in a district should see: for that district, or island-wide."""
        wanted = (district or "").lower()
        return [
            warning for warning in self.published()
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

    def get(self, report_id: str) -> Report:
        report = self._reports.get(report_id)
        if report is None:
            raise KeyError(report_id)
        return report

    def mark_seen(self, report_id: str) -> Report:
        """Let the person who sent it know that an officer has seen it."""
        return self._reports.put(self.get(report_id).model_copy(update={"seen_at": now()}))


class AuditLog:
    """Every AI answer, with what it was based on, so it can be checked later."""

    def __init__(self, entries: Collection[AuditEntry]):
        self._entries = entries

    def record(self, **entry: str) -> None:
        """Save one answer, given every AuditEntry field but its id and time."""
        self._entries.put(AuditEntry(id=new_id(), time=now(), **entry))

    def recent(self, hours: int = 72) -> list[AuditEntry]:
        return self._entries.since("time", now() - hours * HOUR)
