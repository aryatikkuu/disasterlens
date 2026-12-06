"""Keeps the data fresh from inside the app, for hosts without a separate timer, such as
Render's free plan.

It only runs while the app is awake, and free apps sleep when nobody visits. So each time the
app starts it first loads the last month, which fills any gap in the river history. Met
warnings that started and ended while it slept are missed, as the Met feed keeps no history.
"""

import logging
import threading
import time
from collections.abc import Callable

from .collector import Collector

log = logging.getLogger("uvicorn.error")  # shown in the host's logs beside the server's own lines


class DataTimer:
    """Runs the backfill once, then the collect job every few minutes, in the background."""

    def __init__(self, collector: Collector, every_minutes: int):
        self._collector = collector
        self._every_seconds = every_minutes * 60

    def start(self) -> None:
        threading.Thread(target=self._run, name="data-timer", daemon=True).start()

    def _run(self) -> None:
        _logged(self._collector.backfill)
        while True:
            time.sleep(self._every_seconds)
            _logged(self._collector.collect)


def _logged(job: Callable[[], dict]) -> None:
    """Run one job and log what it did. A failed run is logged and tried again next time,
    so one busy source never stops the timer."""
    try:
        log.info("%s: %s", job.__name__, job())
    except Exception:
        log.exception("%s failed; trying again next time", job.__name__)
