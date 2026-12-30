# DisasterLens

## Emergency guide and commands

Independent demo. No reports go to emergency dispatch. SOS opens a guide with real Sri Lankan phone links. Only use them for an actual emergency. After the first successful HTTPS visit and service worker installation, opening the home page offline shows the safety guide. Live warnings and submissions require a connection.

Start Dictate, then say “delete that” to undo the latest dictated phrase (otherwise the selection or last word), “read my answer aloud” to hear the latest answer, or “stop listening”. Browser and language support vary. Voice commands never place calls or send reports.

## Voice editing

After choosing a place, type or dictate one message. The backend classifies it using Gemini when configured, with basic keyword routing when unavailable. Questions and claims use the assistant and official-data checker respectively. A possible flood or rescue report opens a draft. Add details, check the SOS setting and select Send report to confirm.

Use HTTPS or localhost and allow microphone access. Dictation depends on browser speech recognition and language support. Your browser may send audio to its speech service. If recognition fails, type in the same field.

A two-way flood warning line for Sri Lanka, which also shows its official landslide and cyclone warnings. Officers approve AI-drafted warnings in Sinhala, Tamil and English. Citizens say where they are, see the danger and what to do, ask questions by text or voice, check rumours and send reports.

**Numbers come from the data; Gemini only writes the words.** Code checks every number Gemini writes against the data: drafts show officers the numbers to check, and a rumour check or an assistant's answer with a number that isn't in the data is never shown. Every AI answer is logged with its source, and no warning reaches citizens until an officer approves it.

![How DisasterLens works: public data feeds rules that set the danger, Gemini writes the words, officers approve, and citizens ask back](docs/architecture.png)

The diagram is made from `docs/architecture.html`; the command to remake the image is at the top of that file.

## Screens

**`/` for citizens**, in English, Sinhala or Tamil

First it asks for a language and where you are: type a town or village, or use your location. (Or skip that, and see the map of the whole country.) Then, for that place:

- **The danger in a few huge words**, on the warning level's colour: the flood's or, if it is worse, an official landslide warning's. Then any official landslide, flood or storm warning, and three answers: is the river flooding now, could it flood soon, and is rain coming. Then what to do. A Listen button reads it and the AI's answers aloud, for people who can't read them.
- **Official warnings** in force there: landslides, river floods, cyclones and other storms at sea, the weather, and anything the DMC approved here.
- **Whether it could flood in the next 3 days**: Low, Medium or High risk, drawn as the rain on its way against how much has brought floods to that area before. It was learnt from 15 years of recorded floods, and is always called an estimate.
- **The rain** in the next 24 hours and 3 days.
- **The river nearby**, drawn as water against the lines where each level starts, and whether it may rise. That estimate, from the river's level and the rain forecast, was tested on a year of past readings: it saw 166 of 222 rises coming, usually about 14 hours before. It is always called an estimate.
- **Help**: ask a question (text or voice), the nearest hospitals, police and fire stations, report flooding or ask for rescue (photo or SOS), check a rumour, and make a family plan.

Beside it is the map, with five tabs:

- **Rivers**: the 40 river gauges, coloured by level, with the high rivers named ("Mahaweli Ganga: Alert") and those that may rise marked ▲. A slider looks back over 30 days. It also shows the area of any heavy-rain warning, the help nearby, and, in blue, land that flooded before, for rivers above normal and the place's own river. Rivers without an official flood map show a modelled 1-in-100-year flood instead, labelled as an estimate.
- **Floods**: all 330 DS divisions, coloured by their risk in the next 3 days, or in yellow, amber or red where there is an official flood warning, with the rivers that are high now.
- **Landslides**: the DS divisions with an official landslide warning in yellow, amber or red, or in grey where it has just ended.
- **Storm**: where a cyclone or other storm is now, how far it is from the place, and where it is expected to be each day after. The map opens on it when there is a storm warning.
- **Rain**: the forecast for the next 24 hours, in the main town of each of the 25 districts.

There is also a replay of Cyclone Ditwah (November 2025) from the real river readings: 19 of 39 gauges reached Major flood. It shows when the app would have warned your place.

The place is kept in the address, so the link can be shared and the back button works.

**`/officer/` for officers**, linked as "For DMC officers" on the first screen and below each place (needs the officer key, when one is set)

- The current situation, including the areas that may flood, and every official warning with the areas it covers.
- Draft warnings from live gauges, the rivers that may rise, or a DMC report (PDF), check them with English read-backs, edit, then approve.
- What people are asking: Gemini sorts the last 48 hours of questions and rumours into topics and drafts an answer to each. Once an officer approves it, people there see it, and the rumour check and assistant use it.
- Citizen reports and SOS calls, with a button that tells the sender an officer has seen it, and the log of every AI answer.

## Run locally

The API: from the project folder, set it up, then start it. With `COLLECT_EVERY_MINUTES` set it loads the last month of readings when it starts, then collects every 15 minutes:

```bash
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
```

```bash
GEMINI_API_KEY=your-key COLLECT_EVERY_MINUTES=15 .venv/bin/uvicorn app.main:app --port 8000
```

The web app: in a second terminal, from the project folder, then open http://localhost:3000:

```bash
cd web && npm install && npm run dev
```

Tests, from `backend`. Add `TEST_DATABASE_URL=postgresql://…` (an empty test database) to test the Postgres store too:

```bash
.venv/bin/python -m pytest
```

Data jobs, run from `backend` with `.venv/bin/python -m app.cli <job>`:

| Job | Does |
|---|---|
| `backfill` | Loads the last month of river readings. Safe to run again |
| `collect` | Saves the latest readings and official warnings, and works out which rivers may rise and which areas may flood |
| `outlook` | Teaches and tests the estimate of which rivers may rise, on all past readings. Run it again now and then |
| `flood-risk` | Teaches and tests the estimate of which areas may flood, on past floods and rain. Takes an hour or two, as the free rain history is slow to give |
| `ditwah` | Rebuilds the saved Cyclone Ditwah replay |
| `flood-model` | Rebuilds the saved flood model grid |
| `ds-divisions` | Rebuilds the saved DS division outlines |
| `help-places` | Rebuilds the saved list of hospitals, police and fire stations |
| `place-names` | Rebuilds the saved list of towns and villages, and the district outlines |

## Settings

| Variable | Use |
|---|---|
| `GEMINI_API_KEY` | Turns on the AI features. Without it, the data still works |
| `GEMINI_MODEL` | Default `gemini-4-hydrogen` |
| `GEMINI_BACKUP_MODEL` | Answers when that one is busy, over its limit or too slow. Default `gemini-3.5-flash-lite` |
| `GEMINI_SPEECH_MODEL` | Reads warnings aloud. Default `gemini-3.8-flash-tts` |
| `GOOGLE_GEMINI_BASE_URL` | Sends the Gemini calls to another address, which must forward them to Google. Only needed if Google refuses the server's location (see Render below) |
| `GOOGLE_MAPS_API_KEY` | Nearest help from Google Places. Without it, the saved OpenStreetMap list is used |
| `OFFICER_KEY` | Locks the officer page and the data jobs. Empty leaves them open, which is only for your own computer. **Set it in any shared deployment** |
| `STORE` | `sqlite` (default), `postgres` or `firestore` |
| `SQLITE_PATH` | The SQLite file. Default `disasterlens.db` |
| `DATABASE_URL` | The Postgres address, when `STORE=postgres` |
| `GOOGLE_APPLICATION_CREDENTIALS_JSON` | For `STORE=firestore` when the app is not on Google Cloud (such as on Roar): a service account's key file, pasted whole, with the Firestore User role on the project. Not needed on Cloud Run |
| `COLLECT_EVERY_MINUTES` | Runs the data jobs inside the app, for hosts without a timer: the backfill when it starts, then collect every so many minutes. `0` (default) leaves them to an outside timer |
| `WEB_DIR` | The built web app the API serves at `/`. Default `../web/out` |
| `CORS_ORIGINS` | Web addresses allowed to call the API. Default `http://localhost:3000` |
| `NEXT_PUBLIC_API_URL` | For the web app: where the API is. `http://localhost:8000` in development, empty when the API serves the web app itself |

## Deploy on Render (free plan)

The live copy runs at https://disasterlens-1cni.onrender.com, on Render's free plan in Singapore. Render asks for a card to check the account, even on the free plan; it holds $1 and does not charge it.

1. On render.com choose **New > Web Service**, then **Public Git Repository**, and paste `https://github.com/aryatikkuu/disasterlens`. Render finds the Dockerfile.
2. Pick region **Singapore** and instance type **Free**. The form starts on a paid one.
3. Add these variables, then click **Deploy web service**:

   | Variable | Value |
   |---|---|
   | `STORE` | `sqlite` |
   | `COLLECT_EVERY_MINUTES` | `15` |
   | `OFFICER_KEY` | Click **Generate** |
   | `GEMINI_API_KEY` | Your Gemini key. It can be added later, and the app restarts with it |

4. When the build finishes, open the app's link. Each start loads the last month of river data, which takes a few minutes. The officer key is under the service's **Environment** tab.
5. A public Git address does not deploy new pushes by itself. After pushing, click **Manual Deploy** on the service.

If the AI features fail with "User location is not supported", Google is refusing that server's address. It did this to the live copy, in Singapore, in December 2026. A free Render page can forward the calls instead:

1. Choose **New > Static Site** with this repository. Build command `mkdir -p relay && echo DisasterLens > relay/index.html`, publish directory `relay`.
2. Under **Redirects/Rewrites** add a **Rewrite** from `/SECRET/*` to `https://generativelanguage.googleapis.com/*`. Make `SECRET` a long random word, so strangers can't use up your bandwidth.
3. On the app's **Environment** tab, set `GOOGLE_GEMINI_BASE_URL` to `https://YOUR-STATIC-SITE.onrender.com/SECRET`.

To keep data while the app sleeps, choose **New > Blueprint** with this repository instead. `render.yaml` adds a free Postgres database, which Render deletes 30 days after it is made unless upgraded.

Limits and costs of the free plan:

- The app sleeps after 15 minutes without visitors and takes about a minute to wake. With SQLite, everything saved (readings, approved warnings, reports) is wiped each time it sleeps, restarts or redeploys. The river history is loaded again when it wakes, but Met warnings that start and end while it sleeps are missed.
- Each workspace gets 750 free hours a month, more than one app can use. If they run out, Render pauses the app rather than charging.
- Keep the build spend limit at $0 (**Workspace settings > Build Pipeline**). Past 500 free minutes a month, builds then stop rather than charge.
- Bandwidth is the one cost that can reach the card: 5 GB a month is free, then $0.15 per GB, with no cap. A first visit is about 0.9 MB, and a half-minute Listen about 3 MB with the forwarding page above. Render emails before the limit. Delete the service when it is no longer needed.

## Deploy on Google Cloud

Needs a Google Cloud project with billing, and the `gcloud` tool signed in with `gcloud init`. Run these in order, in one terminal, from this folder.

Turn on the services and create the database:

```bash
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com firestore.googleapis.com cloudscheduler.googleapis.com secretmanager.googleapis.com
```

```bash
gcloud firestore databases create --location=asia-south1
```

Save the Gemini key (paste it and press Enter; it is not shown) and a new officer key as secrets. Keep the officer key it prints:

```bash
read -s GEMINI_KEY && printf %s "$GEMINI_KEY" | gcloud secrets create gemini-key --data-file=-
```

```bash
KEY=$(openssl rand -hex 16) && echo "Officer key: $KEY" && printf %s "$KEY" | gcloud secrets create officer-key --data-file=-
```

Let the app build itself, read the secrets and use the database:

```bash
PROJECT=$(gcloud config get-value project) && SA=$(gcloud projects describe $PROJECT --format='value(projectNumber)')-compute@developer.gserviceaccount.com
```

```bash
for role in run.builder secretmanager.secretAccessor datastore.user; do gcloud projects add-iam-policy-binding $PROJECT --member=serviceAccount:$SA --role=roles/$role; done
```

Deploy (new permissions can take a couple of minutes to work, so wait a moment first), load the last month, and collect every 15 minutes:

```bash
gcloud run deploy disasterlens --source . --region asia-south1 --allow-unauthenticated --set-env-vars STORE=firestore --set-secrets GEMINI_API_KEY=gemini-key:latest,OFFICER_KEY=officer-key:latest
```

```bash
URL=$(gcloud run services describe disasterlens --region asia-south1 --format='value(status.url)') && curl -X POST -H "X-Officer-Key: $KEY" $URL/jobs/backfill
```

```bash
gcloud scheduler jobs create http disasterlens-collect --location asia-south1 --schedule "*/15 * * * *" --uri $URL/jobs/collect --http-method POST --headers X-Officer-Key=$KEY
```

## Data

| Source | Gives |
|---|---|
| Irrigation Department gauge service (ArcGIS) | Live levels for about the last 7 days, and each gauge's alert, minor and major flood levels |
| github.com/nuuuwan/lk_irrigation | The last 28 days of the same gauges, so the history covers a month from the start, Cyclone Ditwah's readings for the replay, and every reading since November 2025 to teach the estimate of which rivers may rise. Licence MIT |
| Irrigation Department flood maps (ArcGIS) | The land 17 past floods reached on 15 rivers |
| EU Copernicus GloFAS global river flood hazard maps (JRC) | A modelled 1-in-100-year flood at about 90 m, for rivers without an official map. Licence ODbL 1.0: the Sri Lanka grid in `backend/app/data` is made from it and shared under the same licence |
| Department of Meteorology warning feed (CAP, was.meteo.gov.lk) | Weather warnings in force now, in Sinhala, Tamil and English, with their districts, DS divisions and area outline. Public, no key. The feed keeps no past warnings, so each collect run saves them, and the slider shows them from the day collecting began |
| geoBoundaries, Sri Lanka DS divisions (OCHA, from the Survey Department) | The outlines of all 330 DS divisions, to place the DS divisions a warning names and to show which areas may flood. Licence CC BY 3.0 IGO; a trimmed copy is in `backend/app/data` |
| dmc.gov.lk | Official reports (PDF). The app reads three kinds of warning out of them: landslides (National Building Research Institute), river floods (Irrigation Department) and storms (Department of Meteorology). Officers can draft from any of them. Where that site can't be reached, as from some hosts, the reports come from github.com/nuuuwan/lk_dmc (licence MIT), a copy made about every 2 hours, and the app says new warnings may be late. A copy over 3 hours old is not used |
| MET Norway (api.met.no) | Rain forecast, used where the Department of Meteorology has no warning. Free, no key, worldwide. Licence CC BY 4.0. It asks apps to say who they are, so a copy of this app should put its own link in `backend/app/sources/weather.py` |
| DesInventar, the UN's disaster database (desinventar.net) | Floods recorded in each DS division since 1974, from the DMC. Only used by the `flood-risk` job, which downloads it (18 MB) and saves only how much rain floods each area. We found no licence on the site |
| Open-Meteo (previous-runs-api and archive-api.open-meteo.com) | Past rain from ECMWF: forecasts as they were given at the time, and the rain that fell (ERA5). Only used by the `outlook` and `flood-risk` jobs. Free for non-commercial use, no key. Licence CC BY 4.0 |
| OpenStreetMap towns and villages (Overpass API) and district outlines (geoBoundaries) | Place search, place names, districts and the island on the first screen. 6,880 places and 25 districts are saved in `backend/app/data`, so they work when public services are busy. Licence ODbL 1.0, shared under the same licence |
| OpenStreetMap Nominatim | Searches for names that are not on that list |
| OpenStreetMap hospitals, police and fire stations (Overpass API) / Google Places | Nearest help. The public Overpass servers are often too busy to ask live, so Sri Lanka's 1,418 places are saved in `backend/app/data`. Licence ODbL 1.0, shared under the same licence |
| OpenStreetMap map tiles | The base map, shown in grey so the coloured marks stand out |

## Rules to confirm with the DMC

These are prototype choices, not official rules:

| Rule | Where |
|---|---|
| Where the Department of Meteorology has a Heavy Rain warning, its yellow, amber and red set the rain level (Alert, Minor flood and Major flood ranks). Elsewhere the forecast is used and called an estimate. Other Met warnings, such as thunderstorms, are listed but do not set the level | `backend/app/hazards/flood.py`, `backend/app/services/places.py` |
| Rain levels from the forecast at 75, 100 and 150 mm in 24 hours | `backend/app/hazards/flood.py` |
| A Met warning covers a place inside its outline, in a district it names, or in a DS division it names. DS names are matched allowing for different spellings, plus a short list of checked aliases (such as Avissawella for Seethawaka). Names still not found are shown to officers to check by hand | `backend/app/sources/met_warnings.py`, `backend/app/sources/ds_divisions.py` |
| Official landslide warnings set a place's level when they are worse than its flood level. They cover whole DS divisions, so the advice is for people on or below steep slopes. One that ended in the last 12 hours with no new one is still listed, and the place says to call 117 rather than that there is no danger | `backend/app/services/places.py`, `backend/app/services/official.py` |
| Official flood warnings (yellow, amber, red) count as Alert, Minor flood and Major flood where an official flood map or the flood model says water could reach, and one level lower, but at least Alert, elsewhere in the DS divisions they name | `backend/app/hazards/profile.py` |
| A storm warning is shown to everyone, with whether to go to sea, but does not set a place's level: the rain it brings does, through the rain and river data. Only storms the Department of Meteorology warns Sri Lanka about are shown | `backend/app/sources/reports/storms.py` |
| The reports are read by their usual wording and table layout. One that can't be read is linked to, never guessed at, and if they have not been read for an hour the app says so. DS divisions newer than the map's outlines, such as Nildandahinna, warn the ones they were made from. A flood warning whose end date is before its start, which has happened, counts for 48 hours. A withdrawal notice ends the earlier flood warnings for the rivers it lists | `backend/app/sources/reports` |
| "No flood danger now" shows only when the river, the Met warnings (read in the last hour) and the rain forecast could all be checked. The river counts as checked when the nearest gauge has warning levels, is within 40 km and reported in the last 6 hours. Otherwise the place says what can't be checked. A known danger always shows | `backend/app/services/places.py` |
| The Sinhala and Tamil on the citizen screens were drafted with AI and still need checking by people who speak them. Warnings from the Department of Meteorology are in its own words. Towns without a Sinhala or Tamil name in OpenStreetMap are shown in English | `web/lib/translations.json` |
| Gauges can go silent in a flood, as 13 of 39 did for a day or more in Cyclone Ditwah. A reading over 6 hours old can still show danger, but never that there is none. After 48 hours the river's level is not known, and after 7 days the gauge is left out. While the nearest gauge is silent, the next ones within 40 km are used too, up to the first that still reports | `backend/app/services/rivers.py` |
| The estimate of which rivers may rise is a logistic regression on four things: how close the river is to Alert, how fast it rose in the last 3 hours, and the rain forecast for the next 24 hours at the gauge and over the river. It says Possible from a 20% chance and Likely from 50%. It never changes a place's level | `backend/app/services/outlook.py` |
| It was tested two months at a time, after learning only from the other months. When it said Possible the river rose 28 times out of 100, and for Likely 55, so most of its Possibles are false alarms. In November and December 2025, with Cyclone Ditwah, it saw 40 of 46 rises coming. It can't see street floods, or rivers without a gauge | `backend/app/services/outlook_training.py` |
| The estimate of which areas may flood is a logistic regression on two things: the rain in 3 days, and how often floods were recorded in or within 15 km of the area from 2005 to 2019. Medium risk starts at a 5% chance and High at 20%, saved as millimetres of rain for each area. A river at Alert in the area makes it at least Medium, and at Minor flood High. A place's own warning makes it at least Medium there, and the worst one High. It never changes a place's level | `backend/app/services/flood_risk.py` |
| It was tested a year at a time, after learning only from the other years. When it said High there was a flood 24 times out of 100, for Medium 8 and for Low 1, and it saw 51 of 100 floods coming. That test used the rain that fell, as forecasts from those years are not kept, so with real forecasts it will probably do worse. With the forecasts given before Cyclone Ditwah, it would have said High at 26 of the 28 gauges that reached Minor flood, in the 3 days before. Records name a whole DS division, so it can't say which street | `backend/app/services/flood_risk_training.py` |
| An area's rain is the forecast at the middle of a square of about 28 km, as in what was learnt. A place uses its own forecast instead when that is more | `backend/app/services/flood_risk.py` |
| The Cyclone Ditwah replay uses today's warning levels, and river levels only: no rain or official warnings from then | `backend/app/services/replay.py` |
| Approved warnings and answers show for 24 hours | `backend/app/services/records.py` |
| A number Gemini writes must be in the facts it was given, exactly or rounded. Numbers written as words are not checked, and neither are family plans, which use general amounts such as litres of water | `backend/app/ai/numbers.py` |
| Sinhala and Tamil answers must be mostly in their own letters. One that is not is asked for once more, and then not shown | `backend/app/ai/checks.py` |
| A lone odd reading is smoothed out; the newest reading is kept as measured | `backend/app/services/rivers.py` |
| A place's flood level is the worst of its nearest gauge, its rain and any official flood warning. A high gauge counts at any distance, as it may be upstream. The reason names that gauge and how far it is, as it may be on another river | `backend/app/services/places.py` |
| Heavy rain (a Met amber warning, or 100 mm forecast) sets only Alert ("Be ready"), unless an official flood map shows water reached the place before. Places on rivers without an official map get Alert too. Very heavy rain (red, or 150 mm) is never lowered | `backend/app/hazards/flood.py`, `backend/app/services/places.py` |
| A river's past flood areas are shaded when any gauge on it is above normal, or when it is the picked place's river. They show where water reached before, not a forecast, and are simplified to about 50 m | `web/lib/floods.ts`, `backend/app/sources/flood_maps.py` |
| On rivers without an official map, the flood model is drawn within 15 km of a gauge above normal or of the picked place. A place's reasons mention the model only when no official map covers it | `backend/app/sources/flood_model.py`, `web/lib/floods.ts` |
| Nearest help is the 10 closest places within 10 km | `backend/app/sources/help.py` |
| Gauge levels are shown as published, without units (some gauges use feet) | — |

## Privacy

There are no logins, and no names or phone numbers are asked for.

| What | Who gets it |
|---|---|
| Questions, rumours and family plans | Google's Gemini, and officers through the AI log |
| A report's photo | Gemini and officers |
| Initial Send | Gemini may classify the text. Classification prompts are excluded from the officer audit. Questions and claims still use the usual AI log. |
| Open report draft | Bypasses classification. Only Send report submits the report, including its location, to the app dashboard. |
| Dictation | Browser speech service. DisasterLens receives the edited text only when submitted. |

On Gemini's free tier, `gemini-4-hydrogen` allows 20 requests a day, and one question to the assistant usually takes two or more. After that `gemini-3.5-flash-lite` answers, with 500 a day. Read-aloud allows 10 new texts a day.

On the free tier, Google may also use what it is sent to improve its products, so the screens tell people to leave out private details.

## How the code is laid out

| Folder | Holds |
|---|---|
| `backend/app/sources` | One reader for each public data source |
| `backend/app/services` | The app's work: rivers, places, warnings, reports and the data jobs |
| `backend/app/ai` | Gemini: warning drafts, people's questions, reading aloud, rumour checks, photo checks, family plans, and the ADK assistant that answers questions |
| `backend/app/hazards` | Each hazard's levels, headlines and advice: floods and landslides |
| `backend/app/store` | One small database contract, with SQLite, Postgres and Firestore versions |
| `backend/app/api` | The web routes |
| `backend/app/container.py` | Where every part is created and connected |
| `web/app` | The citizen and officer pages |
| `web/components`, `web/lib` | Page parts, and the map, data and language helpers |
| `web/app/globals.css` | The whole look, with its colours and sizes at the top |
| `web/lib/translations.json` | The Sinhala and Tamil for everything citizens read, next to its English |

## Adding a hazard

Add one `HazardProfile` (levels, headlines, advice and, if rain sets it, how) next to `backend/app/hazards/flood.py`. For a new kind of official report, add a `WarningReader` in `backend/app/sources/reports`. Then join it to a place's level in `backend/app/services/places.py`, as landslides are. Anything new to draw on the map is a `MapLayer` (`web/lib/map.ts`); the map itself doesn't change.

## AI tools used to build this

Code written with Claude Code (Anthropic) and Google Antigravity. The app uses Gemini, Google ADK and, optionally, Google Maps.
