# DisasterLens

A two-way flood warning line for Sri Lanka. Officers approve AI-drafted warnings in Sinhala, Tamil and English. Citizens see their area on a map, ask questions by text or voice, check rumours and send reports.

**Numbers come from the data; Gemini only writes the words.** Every AI answer is logged with its source, and nothing reaches citizens until an officer approves it.

## Screens

| Screen | What it does |
|---|---|
| `/` citizens | A map of 40 river gauges with a 30-day slider. Rivers that are high are labelled in words, such as "Mahaweli Ganga: Alert". When a river is above normal, the land its past floods reached is shaded blue. Rivers without an official flood map show a modelled 1-in-100-year flood instead, labelled calmly as a worst-case estimate. The Department of Meteorology's warnings in force now are listed and shaded on the map. Hospitals, police and fire stations near the picked place show as pictures (🏥 👮 🚒). Tap or search a place to see its level, reasons (including whether past floods reached it), official warnings (the Department of Meteorology's and the DMC's), a 30-day river chart, rain forecast and nearest help. You can also ask (text or voice), check a rumour, report (photo or SOS) or make a family plan |
| `/officer/` officers | The current situation, including the Department of Meteorology's warnings and the districts and DS divisions they cover. Draft warnings from live gauges or a DMC PDF, check them with English read-backs, edit, then approve. Also shows citizen reports and SOS calls, and the AI log |

## Run locally

```bash
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m app.cli backfill          # once: loads the last month of readings
GEMINI_API_KEY=... .venv/bin/uvicorn app.main:app --port 8000
```

```bash
cd web && npm install && npm run dev            # http://localhost:3000
```

Tests: `cd backend && .venv/bin/python -m pytest` (add `TEST_DATABASE_URL=postgresql://…` to test the Postgres store too)

## Settings

| Variable | Use |
|---|---|
| `GEMINI_API_KEY` | Turns on the AI features. Without it, the data still works |
| `GEMINI_MODEL` | Default `gemini-4-hydrogen` |
| `GOOGLE_MAPS_API_KEY` | Nearest help from Google Places. Without it, the saved OpenStreetMap list is used |
| `OFFICER_KEY` | Required for officer and job routes. **Set it in any shared deployment** |
| `STORE` | `sqlite` (default), `postgres` or `firestore` |
| `DATABASE_URL` | The Postgres address, when `STORE=postgres` |
| `COLLECT_EVERY_MINUTES` | Runs the collect job inside the app, for hosts without a timer. `0` (default) leaves it to an outside timer |

## Deploy on Render (free, no card)

1. Put this repository on GitHub.
2. On render.com, sign in with GitHub, choose **New > Blueprint** and pick the repository. Render reads `render.yaml`.
3. Check that the app and the database both say **Free**, paste your Gemini key when asked, and apply.
4. When the build finishes, open the app's link. The officer key is under the app's **Environment** tab.

The app loads the last month of river data each time it starts, then collects every 15 minutes while it is awake. Limits of the free plan:

- The app sleeps after 15 minutes without visitors and takes about a minute to wake. Met warnings that start and end while it sleeps are not saved.
- Render deletes free databases 30 days after they are created, unless upgraded to a paid plan.

## Deploy on Google Cloud

```bash
gcloud firestore databases create --location=asia-south1
gcloud run deploy disasterlens --source . --region asia-south1 --allow-unauthenticated \
  --set-env-vars STORE=firestore --set-secrets GEMINI_API_KEY=gemini-key:latest,OFFICER_KEY=officer-key:latest
curl -X POST -H "X-Officer-Key: $KEY" https://<service-url>/jobs/backfill
gcloud scheduler jobs create http disasterlens-collect --location asia-south1 --schedule "*/15 * * * *" \
  --uri https://<service-url>/jobs/collect --http-method POST --headers X-Officer-Key=$KEY
```

## Data

| Source | Gives |
|---|---|
| Irrigation Department gauge service (ArcGIS) | Live levels and each gauge's alert, minor and major flood levels |
| Irrigation Department flood maps (ArcGIS) | The land 17 past floods reached on 15 rivers |
| EU Copernicus GloFAS global river flood hazard maps (JRC) | A modelled 1-in-100-year flood at about 90 m, for rivers without an official map. Licence ODbL 1.0: the Sri Lanka grid in `backend/app/data` is made from it and shared under the same licence. Refresh it with `python -m app.cli flood-model` |
| github.com/nuuuwan/lk_irrigation | The last 28 days of the same gauges |
| dmc.gov.lk | Official reports (PDF) for drafting |
| Department of Meteorology warning feed (CAP, was.meteo.gov.lk) | Weather warnings in force now, in Sinhala, Tamil and English, with their districts, DS divisions and area outline. Public, no key. The feed keeps no past warnings, so the collect job saves them every 15 minutes and the slider shows them from the day it first ran |
| geoBoundaries, Sri Lanka DS divisions (OCHA, from the Survey Department) | The outlines of all 330 DS divisions, to place the DS divisions a Met warning names. Licence CC BY 3.0 IGO; the trimmed copy in `backend/app/data` is refreshed with `python -m app.cli ds-divisions` |
| Open-Meteo | Rain forecast, used where the Department of Meteorology has no warning |
| OpenStreetMap Nominatim | Place names and districts |
| OpenStreetMap hospitals, police and fire stations (through the Overpass API) / Google Places | Nearest help. The public Overpass servers are often too busy to ask live, so Sri Lanka's 1,418 places are saved in `backend/app/data` (licence ODbL 1.0, shared under the same licence). Refresh with `python -m app.cli help-places` |
| OpenStreetMap map tiles | The base map, shown in grey so the coloured marks stand out |

## Rules to confirm with the DMC

These are prototype choices, not official rules:

| Rule | Where |
|---|---|
| Where the Department of Meteorology has a Heavy Rain warning, its yellow, amber and red set the rain level (Alert, Minor flood and Major flood ranks). Elsewhere the forecast is used and called an estimate | `backend/app/hazards/flood.py`, `backend/app/services/places.py` |
| Rain levels from the forecast at 75, 100 and 150 mm in 24 hours | `backend/app/hazards/flood.py` |
| A Met warning covers a place inside its outline, in a district it names, or in a DS division it names. DS names are matched allowing for different spellings, plus a short list of checked aliases (such as Avissawella for Seethawaka). Names still not found are shown to officers to check by hand | `backend/app/sources/met_warnings.py`, `backend/app/sources/ds_divisions.py` |
| Approved warnings show for 24 hours | `backend/app/services/records.py` |
| A lone odd reading is smoothed out; the newest reading is kept as measured | `backend/app/services/rivers.py` |
| A place's level is the worse of its nearest gauge (any distance) and its rain | `backend/app/services/places.py` |
| A river's past flood areas are shaded when any gauge on it is above normal. They show where water reached before, not a forecast, and are simplified to about 50 m | `web/lib/floods.ts`, `backend/app/sources/flood_maps.py` |
| On rivers without an official map, the flood model is drawn within 15 km of a gauge above normal or of the picked place. A place's reasons mention the model only when no official map covers it | `backend/app/sources/flood_model.py`, `web/lib/floods.ts` |
| Gauge levels are shown as published, without units (some gauges use feet) | — |

## Adding a hazard

Add one `HazardProfile` (levels, rain steps, advice) next to `backend/app/hazards/flood.py`. The rules, map and chart read it from there.

## AI tools used to build this

Code written with Claude Code (Anthropic). The app uses Gemini, Google ADK and, optionally, Google Maps.
