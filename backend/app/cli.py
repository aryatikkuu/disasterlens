"""Run a data job by hand:

    python -m app.cli backfill   # once: load the last month
    python -m app.cli collect    # the latest readings (Cloud Scheduler does this every 15 minutes)
"""

import json
import sys

from .config import load_settings
from .container import build

JOBS = ("collect", "backfill")

if __name__ == "__main__":
    job = sys.argv[1] if len(sys.argv) > 1 else ""
    if job not in JOBS:
        sys.exit(__doc__)
    collector = build(load_settings()).collector
    print(json.dumps(getattr(collector, job)()))
