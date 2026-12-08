"""Every sentence and label the server sends to citizens has a Sinhala and a Tamil version, which the
web app keeps. (The web app's own text is checked by its type check.)"""

import ast
import inspect
import json
import re
from pathlib import Path
from typing import get_args

from app.ai.numbers import UNSURE
from app.config import HOTLINES
from app.hazards import FLOOD, LANDSLIDE, UNKNOWN
from app.hazards.profile import UNKNOWN_ADVICE
from app.models import OfficialWarning, Trend
from app.services import flood_risk, flood_risk_training, outlook, outlook_training, places, replay
from app.sources.flood_maps import LAYERS
from app.sources.flood_model import DEPTHS
from app.sources.geocode import _districts
from app.sources.help import KINDS
from app.sources.met_warnings import LEVELS

TRANSLATIONS = json.loads(
    (Path(__file__).parents[2] / "web/lib/translations.json").read_text(encoding="utf-8")
)


def texts_in(module) -> list[str]:
    """Every sentence and headline written in a module."""
    nodes = list(ast.walk(ast.parse(inspect.getsource(module))))
    sentences = [n.args[0].value for n in nodes if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "phrase"]
    headlines = [  # places.py keeps them as missing["headline"] = reason
        n.slice.value for n in nodes if isinstance(n, ast.Subscript) and getattr(n.value, "id", "") == "missing"
    ]
    return sentences + headlines


def gaps(text: str) -> set[str]:
    return set(re.findall(r"{(\w+)}", text))


SERVER_TEXTS = [
    *texts_in(places), *texts_in(replay), *texts_in(outlook), *texts_in(outlook_training),
    *texts_in(flood_risk_training), UNSURE,
    *(chance.label for chance in (outlook.LOW, outlook.POSSIBLE, outlook.LIKELY, *flood_risk.LEVELS)),
    *get_args(Trend),
    *(level.label for level in (*FLOOD.levels, *FLOOD.rain_levels, *LANDSLIDE.levels, UNKNOWN)),
    *FLOOD.headlines, *LANDSLIDE.headlines[1:],
    *(step for hazard in (FLOOD, LANDSLIDE) for steps in (*hazard.advice, UNKNOWN_ADVICE) for step in steps),
    *get_args(OfficialWarning.model_fields["kind"].annotation), *map(str.capitalize, LEVELS),
    *FLOOD.met_events, *HOTLINES.values(), *DEPTHS.values(), *KINDS.values(),
    *LAYERS.values(), *(name for name, _ in _districts()),
]


def test_what_the_server_says_is_translated():
    assert [text for text in SERVER_TEXTS if text not in TRANSLATIONS] == []


def test_both_translations_fill_the_same_gaps():
    for english, translated in TRANSLATIONS.items():
        assert {language for language, text in translated.items() if text} == {"si", "ta"}, english
        assert gaps(translated["si"]) == gaps(translated["ta"]) == gaps(english), english
