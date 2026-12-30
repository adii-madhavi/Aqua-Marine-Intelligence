# Aqua Marine Intelligence

A lightweight Django decision-support workspace for recording coastal water observations and screening reference species profiles. It is **rule-based educational software**, not an AI prediction, a live sensor monitor, or validated biological guidance.

## Run locally (Python 3.11–3.14; tested on 3.14)

Clone the repository and enter its directory. Use Python 3.14 or a supported Python 3.11+ release.

PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8794
```

macOS/Linux:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8794
```

Open http://127.0.0.1:8794/. No API key or live internet service is needed after installation. Use the sample reading link, create your own local account, and load three synthetic observations from the dashboard. The sample installer is idempotent and does not create a default user or password. Use the sign-in and sign-out flows to revisit your records.

## How it works

1. The public dashboard accepts temperature in °C and salinity in ppt.
2. Candidate profiles pass only if the stored temperature range overlaps the reading ±2 °C **and** its reference salinity differs by at most 5 ppt. Both bounds are inclusive. Each result shows the two gaps and a source.
3. A signed-in user can save an observation, optionally include both coordinates, view the coordinate plot and export their own full CSV history. Click an individual coordinate to view an external map; the rest of the dashboard is offline.
4. The threshold flag is REVIEW when temperature exceeds 30 °C or salinity exceeds 40 ppt. WITHIN LIMITS merely means those two demonstration thresholds were not exceeded. It does not certify the water as safe or suitable.

Try 28 °C and 20 ppt: Demo profiles A and B match. B is exactly on both tolerances, whereas C has a reference salinity of 25.1 ppt and is excluded. pH/oxygen reference values appear for context; they are not measured or screened. The reference profiles are explicitly synthetic and not based on real species research. To retain the original six named species examples, optionally run `python manage.py seed_legacy_profiles`. These values are reproduced from the previous project database and clearly marked unverified; no biological accuracy is asserted.

An administrator can add documented reference profiles using Django admin:

```bash
python manage.py createsuperuser
```

Then visit /admin/. Add species name, temperature window, reference salinity, pH, oxygen and the provenance or citation. Real suitability requires local species research, oxygen/pH, contaminant and disease assessment, seasonal trends and expert review.

## Architecture

Django URL routing → validated Django forms → screening rules / SQLite ORM → escaped server-rendered templates or JSON APIs. Each observation has an account owner, a timestamp and a synthetic-data indicator. All writing routes require CSRF protection. Record endpoints require authentication and return only the authenticated account's records. No third-party JavaScript, external geocoder, hidden location access, or default coordinates.

| Endpoint | Method | Purpose |
|---|---|---|
| /dashboard/ | GET/POST | Screen / save own record |
| /api/recommend/?temp=28&salinity=20 | GET | Rule matches or 400 for invalid readings |
| /api/species/ | GET | Reference catalogue (first 500) |
| /api/add-record/ | POST | Authenticated JSON creation (location, temperature, salinity, optional lat/lng pair) |
| /api/get-all-records/ | GET | Authenticated own records (latest 500) |
| /export/ | GET | Authenticated CSV of own history |

For session-authenticated API clients: obtain cookies/CSRF token from a GET of the landing/dashboard, then submit JSON with the X-CSRFToken header. POST /api/signup/ and /api/login/ accept username/password; neither bypasses CSRF.

## Verification

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Tests cover the inclusive threshold, absent/malformed/non-finite inputs, seeded profiles, auth and ownership, missing coordinates, CSRF, safe rendering and CSV formula escaping, and the server-rendered form. The CI workflow runs tests and migration checks on push/PR after publication approval.

## Deployment checklist

Local quickstart uses Django development mode, loopback-only hosts, and an ephemeral development key. In production:

- Set `AQUA_ENV=production`, a strong unique `DJANGO_SECRET_KEY`, exact `DJANGO_ALLOWED_HOSTS`, and HTTPS origins in `DJANGO_CSRF_TRUSTED_ORIGINS` if required. No secrets belong in Git. Rotate the previously committed development key if it was ever used outside development.
- Point `AQUA_DB_PATH` at durable, private storage; run migrations and seed only if you want the synthetic examples. Do not ship the old checked-in db.sqlite3, which is no longer tracked in new commits but remains in historical Git objects.
- Run `python manage.py collectstatic --noinput` and configure your HTTPS reverse proxy to serve /static/ from staticfiles and forward other traffic to `waitress-serve --listen=127.0.0.1:8794 aqua_backend.wsgi:application`. Enable `DJANGO_TRUST_HTTPS_PROXY=1` only if the trusted proxy strips incoming X-Forwarded-Proto and sets it itself.
- Run `python manage.py check --deploy` with real production settings. Enable reverse-proxy rate limits for sign-up/login, backups, dependency monitoring, HTTPS and operational logs before exposing the app.
- SQLite is suitable for the small demonstration, not validated high-concurrency operation. No public deployment, real-world biosafety validation or performance SLA is represented.

### Existing local database migration

For a previously used local database, back it up first and set AQUA_DB_PATH explicitly to a copy while migrating. Legacy records have no account association and are deliberately not visible in any user's dashboard. A trusted admin must review ownership before assigning them. Older default coordinates and historical status flags are unverified and should be reviewed; do not blindly import them as field measurements. The new default database is aqua.sqlite3 and remains ignored by Git.
