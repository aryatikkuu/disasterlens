"""Sorting what people ask into topics, and drafting an answer, with a stand-in for Gemini."""

from types import SimpleNamespace

import pytest

from app.ai.drafter import WarningDrafter
from app.ai.listener import Group, Groups, Listener
from app.hazards import FLOOD
from app.models import AuditEntry, Topic, WarningBoard, WarningText
from app.services.records import AuditLog
from app.store import Collection
from app.store.sqlite import SqliteStore

from .fakes import FakeGemini

TEXT = WarningText(level="alert", districts=[], en="e", si="s", ta="t", si_back="sb", ta_back="tb")


@pytest.fixture
def audit(tmp_path) -> AuditLog:
    return AuditLog(Collection(SqliteStore(str(tmp_path / "t.db")), "ai_log", AuditEntry))


def record(audit: AuditLog, *questions: str) -> None:
    for asked in questions:
        audit.record(kind="assistant", model="m", source="s", prompt="p", output="o", asked=asked)


def test_the_code_counts_the_messages_in_each_topic(audit):
    record(audit, "a", "b", "c", "")  # the last is an AI answer nobody asked for, such as a draft
    gemini = FakeGemini(Groups(groups=[
        Group(question="Small?", messages=[1]),
        Group(question="Big?", messages=[2, 3, 3, 99]),  # one twice, and one that does not exist
        Group(question="Nothing?", messages=[0]),
    ]))
    topics = Listener(gemini, audit).topics()
    assert [(topic.question, len(topic.messages)) for topic in topics] == [("Big?", 2), ("Small?", 1)]


def test_gemini_is_not_asked_when_nobody_wrote(audit):
    gemini = FakeGemini(None)
    assert Listener(gemini, audit).topics() == []
    assert gemini.prompts == []


def test_an_answer_is_drafted_from_official_facts():
    gemini = FakeGemini(TEXT)
    drafter = WarningDrafter(
        gemini,
        dmc=None,
        rivers=SimpleNamespace(current=lambda: []),
        outlook=None,
        met=SimpleNamespace(in_force=lambda: [], up_to_date=lambda: False),
        official=SimpleNamespace(current=lambda: WarningBoard(id="latest", time=0, checked=False)),
        warnings=SimpleNamespace(published=lambda: [SimpleNamespace(kind="warning", text=TEXT.model_copy(update={"en": "Leave now."}))]),
        hazard=FLOOD,
    )
    draft = drafter.answer(Topic(question="Will the dam break?", messages=["dam?"]))
    assert (draft.kind, draft.source) == ("answer", "What people asked: Will the dam break?")
    for fact in ("- dam?", "approved by the DMC: Leave now.", "river levels are not known", "Meteorology's warnings can't be read", "landslide, flood and storm warnings can't be read"):
        assert fact in gemini.prompts[0]
