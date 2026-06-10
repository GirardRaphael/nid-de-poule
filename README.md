# Nid-de-poule

Mobile-first pothole reporting, route awareness, community confirmation, and road
repair analytics.

## Local Setup

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

In another terminal:

```powershell
.\.venv\Scripts\python.exe -m http.server 8080 --directory frontend
```

Open `http://127.0.0.1:8080`.

## Configuration

- `DATABASE_URL`: SQLAlchemy URL. Defaults to `sqlite:///./nid_de_poule.db`.
- `CORS_ORIGINS`: comma-separated frontend origins. Defaults to local ports 5500
  and 8080 only.
- `window.NID_API_URL`: optional frontend override for the API base URL.

Run migrations before starting the API. The application deliberately does not mutate
the schema during import.

## Verification

```powershell
$env:PYTHONPATH = "backend"
.\.venv\Scripts\python.exe -m pytest backend\tests -q
node --check frontend\app.js
git diff --check
```

## Main Rules

- Active hazards are `reported`, `confirmed`, or `reappeared`.
- Repaired and disputed hazards do not appear in route alerts or active road damage.
- A device has one observation per pothole; a later observation updates that vote.
- Road identity is case-insensitive through normalized road and city keys.
- Services flush related changes; API routes commit the full operation once.

See [ARCHITECTURE.md](ARCHITECTURE.md) for extension guidance.
