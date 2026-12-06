"""Every sentence and label the server sends to citizens has a Sinhala and a Tamil version, which the
web app keeps. (The web app's own text is checked by its type check.)"""

import ast
import inspect
import json
import re
from pathlib import Path

from app.config import HOTLINES
from app.hazards import FLOOD, NOT_CHECKED, UNKNOWN
from app.services import places
from app.sources.flood_maps import LAYERS
from app.sources.flood_model import DEPTHS
from app.sources.geocode import _districts
from app.sources.help import KINDS

TRANSLATIONS = json.loads(
    (Path(__file__).parents[2] / "web/lib/translations.json").read_text(encoding="utf-8")
)


def place_texts() -> list[str]:
    """Every sentence and headline written in places.py."""
    nodes = list(ast.walk(ast.parse(inspect.getsource(places))))
    sentences = [n.args[0].value for n in nodes if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "phrase"]
    headlines = [n.slice.value for n in nodes if isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant)]
    return sentences + [text for text in headlines if isinstance(text, str)]


def gaps(text: str) -> set[str]:
    return set(re.findall(r"{(\w+)}", text))


SERVER_TEXTS = [
    *place_texts(),
    *(places._trend(rise) for rise in (-1, 0, 1)),
    *(level.label for level in (*FLOOD.levels, *FLOOD.rain_levels, UNKNOWN, NOT_CHECKED)),
    *FLOOD.headlines,
    *(step for rank in range(-1, 4) for step in FLOOD.advice_for(NOT_CHECKED.model_copy(update={"rank": rank}))),
    *FLOOD.met_events, *HOTLINES.values(), *DEPTHS.values(), *KINDS.values(),
    *LAYERS.values(), *(name for name, _ in _districts()),
]


def test_what_the_server_says_is_translated():
    assert [text for text in SERVER_TEXTS if text not in TRANSLATIONS] == []


def test_both_translations_fill_the_same_gaps():
    for english, translated in TRANSLATIONS.items():
        assert {language for language, text in translated.items() if text} == {"si", "ta"}, english
        assert gaps(translated["si"]) == gaps(translated["ta"]) == gaps(english), english
