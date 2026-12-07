"""A small time-limited cache, so busy pages do not hammer free public services."""

import threading
import time
from collections.abc import Callable
from functools import wraps
from typing import Any


MOST = 1000  # results kept for each function, so a busy day can't fill the memory


def cached(seconds: int) -> Callable:
    """Remember a function's result for each set of arguments, for `seconds`.

    Empty results are not remembered, so a busy server is simply asked again next time.
    """

    def decorate(func: Callable) -> Callable:
        results: dict[tuple, tuple[float, Any]] = {}
        lock = threading.Lock()

        @wraps(func)
        def wrapper(*args, **kwargs):
            key = (args, tuple(sorted(kwargs.items())))
            with lock:
                hit = results.get(key)
            if hit and hit[0] > time.monotonic():
                return hit[1]
            value = func(*args, **kwargs)
            if value:
                with lock:
                    results.pop(key, None)  # so the oldest always comes first
                    results[key] = (time.monotonic() + seconds, value)
                    if len(results) > MOST:
                        del results[next(iter(results))]
            return value

        return wrapper

    return decorate
