import asyncio
from unittest.mock import Mock, AsyncMock

import pytest

from app.api.citizen import Intent, Message, classify, message


@pytest.mark.parametrize("text, kind", [
    ("Water is rising inside my house", "report"),
    ("SOS we are trapped", "rescue"),
    ("Is it true the bridge flooded?", "rumour"),
    ("Will it flood tonight?", "question"),
])
@pytest.mark.parametrize("ai", [True, False])
def test_message(text, kind, ai):
    app = Mock()
    app.settings.ai_enabled = ai
    app.gemini.ask.return_value = Intent(kind=kind)
    app.assistant.ask = AsyncMock(return_value="reply")
    app.citizen.check_rumour.return_value = "verdict"
    data = Message(lat=7, lon=80, session_id="abc", question=text)
    response = asyncio.run(message(app, data))
    assert app.gemini.ask.called == (ai and kind != "rescue")
    app.reports.add.assert_not_called()
    if kind == "question":
        assert response == {"kind": kind, "answer": "reply"}
    elif kind == "rumour":
        assert response == {"kind": kind, "result": "verdict"}
    else:
        assert response == {"kind": "report", "rescue": kind == "rescue"}


@pytest.mark.parametrize("text, expected", [
    ("Could you rescue us? We are trapped", "rescue"),
    ("Will someone rescue us? We are trapped", "rescue"),
    ("SOS! We are trapped, I heard the road is closed", "rescue"),
    ("I heard a bang and now we are trapped", "rescue"),
    ("My street is flooded, can you help?", "report"),
    ("My street is flooded. We're stranded!", "rescue"),
    ("We don’t need rescue", "question"),
    ("There is no flooding here", "question"),
    ("What if we are trapped?", "question"),
])
def test_fallback(text, expected):
    app = Mock()
    app.settings.ai_enabled = False
    assert classify(app, text).kind == expected


def test_intent_draft_not_in_officer_log():
    from app.ai.gemini import Gemini
    audit = Mock()
    client = Gemini([], "", audit, False)
    client._generate = Mock(return_value=("model", Mock(parsed=Intent(kind="report"))))
    client.ask("intent", "private draft", Intent, "Citizen message")
    audit.record.assert_not_called()
    client.ask("other", "ordinary prompt", Intent, "Other")
    audit.record.assert_called_once()


@pytest.mark.parametrize("text", [
    "We’re stranded in our car",
    "Please send help",
    "අපව බේරාගන්න",
    "අපි හිරවෙලා",
    "எங்களைக் காப்பாற்றுங்கள்",
    "நாங்கள் சிக்கியுள்ளோம்",
])
def test_explicit_distress_bypasses_external_ai(text):
    app = Mock()
    app.settings.ai_enabled = True
    assert classify(app, text).kind == "rescue"
    app.gemini.ask.assert_not_called()


@pytest.mark.parametrize("text, expected", [
    ("I heard my street is flooded, is it true?", "rumour"),
    ("Is my house flooded?", "question"),
    ("What should I do if we are trapped?", "question"),
    ("WhatsApp says 'we are trapped' – is this true?", "rumour"),
    ("காப்பாற்றுங்கள் என்பது உண்மையா?", "rumour"),
    ("අපව බේරාගන්න කියන පණිවිඩය ඇත්තද?", "rumour"),
    ("How can I stay safe if we are trapped?", "question"),
    ("What does SOS mean?", "question"),
    ("We aren't trapped", "question"),
    ("Do not send help", "question"),
    ("Water is rising inside", "report"),
])
def test_model_outage_uses_same_fallback(text, expected):
    app = Mock()
    app.settings.ai_enabled = True
    app.gemini.ask.side_effect = TimeoutError()
    assert classify(app, text).kind == expected
    app.gemini.ask.assert_called_once()
