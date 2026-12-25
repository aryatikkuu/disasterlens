import asyncio
from unittest.mock import Mock, AsyncMock

import pytest

from app.api.citizen import Intent, Message, message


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
    assert app.gemini.ask.called == ai
    app.reports.add.assert_not_called()
    if kind == "question":
        assert response == {"kind": kind, "answer": "reply"}
    elif kind == "rumour":
        assert response == {"kind": kind, "result": "verdict"}
    else:
        assert response == {"kind": "report", "rescue": kind == "rescue"}
