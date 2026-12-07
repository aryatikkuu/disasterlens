"""The data files that come with the app, in app/data."""

import json
from pathlib import Path
from typing import Any

DATA = Path(__file__).parent / "data"


def read_json(file: Path) -> Any:
    return json.loads(file.read_text(encoding="utf-8"))


def save_json(file: Path, content: Any) -> int:
    """Save it as small as possible. Returns its size in bytes."""
    file.write_text(json.dumps(content, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return file.stat().st_size
