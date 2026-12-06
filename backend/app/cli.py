"""Run a data job by hand:

    python -m app.cli backfill      # once: load the last month
    python -m app.cli collect       # the latest readings and Met warnings (Cloud Scheduler: every 15 minutes)
    python -m app.cli flood-model   # once: save Sri Lanka's part of the global flood model
    python -m app.cli ds-divisions  # once: save the DS division outlines
"""

import json
import sys

from .config import load_settings
from .container import build
from .sources.ds_divisions import build_file
from .sources.flood_model import build_grid

if __name__ == "__main__":
    job = sys.argv[1] if len(sys.argv) > 1 else ""
    if job == "flood-model":
        print(json.dumps(build_grid()))
    elif job == "ds-divisions":
        print(json.dumps(build_file()))
    elif job in ("collect", "backfill"):
        print(json.dumps(getattr(build(load_settings()).collector, job)()))
    else:
        sys.exit(__doc__)
