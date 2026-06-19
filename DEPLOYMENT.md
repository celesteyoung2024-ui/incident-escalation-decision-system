# Deployment Guide

## Recommended Path: Render

This app is deployment-ready for a simple portfolio launch on Render.

### Why Render

- Good fit for a FastAPI portfolio app.
- Supports a simple `uvicorn` start command.
- The included `render.yaml` documents the free web service path.
- A persistent disk can be added later if you want stable SQLite data across restarts.

## Required Files

- `requirements.txt`
- `Procfile`
- `render.yaml`
- `.env.example`
- `app/main.py`
- `app/database.py`
- `migrations/`

## Render Settings

Use these settings if creating the service manually:

| Setting | Value |
| --- | --- |
| Runtime | Python |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health check path | `/healthz` |
| Environment variable | Leave empty for free demo |
| Disk mount path | Leave empty for free demo |

## Deploy Steps

1. Push this project folder to a GitHub repository.
2. In Render, create a new Web Service from that repository.
3. Use the build and start commands above, or import the included `render.yaml` as a Blueprint.
4. Deploy.
5. Open `/healthz` first, then `/executive-summary`.

## Optional Stable SQLite Data

For a paid/stable demo, add:

| Setting | Value |
| --- | --- |
| Disk mount path | `/var/data` |
| Disk size | `1 GB` |
| Environment variable | `INCIDENT_DB_PATH=/var/data/incidents.db` |

Without a persistent disk, Render may reset SQLite data on restart or redeploy. That is acceptable for a portfolio demo because the app seeds realistic data at startup.

## Local Production Smoke Test

```powershell
$env:INCIDENT_DB_PATH="data\local-production.db"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

Then verify:

```text
http://127.0.0.1:8010/healthz
http://127.0.0.1:8010/executive-summary
```

## Notes

SQLite is fine for a portfolio MVP. For a real internal platform, the next production step would be Postgres, role-based auth, and CI-backed migrations.
