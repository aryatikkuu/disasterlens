"""Run a data job by hand:

    python -m app.cli backfill      # once: load the last month
    python -m app.cli collect       # the latest readings, Met warnings and outlook (a timer runs it every 15 minutes)
    python -m app.cli flood-model   # once: save Sri Lanka's part of the global flood model
    python -m app.cli ds-divisions  # once: save the DS division outlines
    python -m app.cli help-places   # once: save Sri Lanka's hospitals, police and fire stations
    python -m app.cli ditwah        # once: save Cyclone Ditwah's river readings for the replay
    python -m app.cli outlook       # now and then: teach the river outlook from all past readings
    python -m app.cli flood-risk    # once: teach the flood risk from past floods (takes an hour or two)
    python -m app.cli place-names   # once: save Sri Lanka's towns, villages and district outlines
"""

import json
import sys

from .config import load_settings
from .container import build
from .services.flood_risk_training import build_file as save_flood_risk
from .services.outlook_training import build_file as save_outlook
from .services.replay import build_file as save_ditwah
from .sources.ds_divisions import build_file as save_ds_divisions
from .sources.flood_model import build_grid
from .sources.geocode import build_file as save_place_names
from .sources.help import build_file as save_help_places

SAVE_JOBS = {
    "ditwah": save_ditwah,
    "flood-model": build_grid,
    "flood-risk": save_flood_risk,
    "ds-divisions": save_ds_divisions,
    "help-places": save_help_places,
    "outlook": save_outlook,
    "place-names": save_place_names,
}

if __name__ == "__main__":
    job = sys.argv[1] if len(sys.argv) > 1 else ""
    if job in SAVE_JOBS:
        print(json.dumps(SAVE_JOBS[job]()))
    elif job in ("collect", "backfill"):
        print(json.dumps(getattr(build(load_settings()).collector, job)()))
    else:
        sys.exit(__doc__)
