"""Only officer-approved warnings reach citizens, and only in the districts they name."""

from app.clock import now
from app.models import Draft, PublicWarning, Report, WarningText, new_id
from app.services.records import ReportInbox, WarningDesk
from app.store import Collection
from app.store.sqlite import SqliteStore


def text(districts: list[str]) -> WarningText:
    return WarningText(level="alert", districts=districts, en="e", si="s", ta="t", si_back="sb", ta_back="tb")


def draft_for(districts: list[str]) -> Draft:
    return Draft(text=text(districts), source="test")


def test_drafts_stay_hidden_until_approved(tmp_path):
    desk = WarningDesk(Collection(SqliteStore(str(tmp_path / "t.db")), "warnings", PublicWarning))
    draft = desk.add_draft(draft_for(["Colombo"]))
    assert desk.active("Colombo") == []

    desk.approve(draft.id, "Officer A", text(["Colombo"]))

    [published] = desk.active("Colombo")
    assert published.approved_by == "Officer A"
    assert desk.active("Galle") == []


def test_island_wide_warnings_reach_everyone(tmp_path):
    desk = WarningDesk(Collection(SqliteStore(str(tmp_path / "t.db")), "warnings", PublicWarning))
    desk.approve(desk.add_draft(draft_for([])).id, "Officer A", text([]))
    assert len(desk.active("Galle")) == 1 and len(desk.active(None)) == 1


def test_sos_reports_come_first(tmp_path):
    inbox = ReportInbox(Collection(SqliteStore(str(tmp_path / "t.db")), "reports", Report), None)
    inbox.add(Report(id=new_id(), time=now(), lat=7, lon=80, text="water rising"))
    inbox.add(Report(id=new_id(), time=now() - 60, lat=7, lon=80, sos=True))
    assert inbox.recent()[0].sos
