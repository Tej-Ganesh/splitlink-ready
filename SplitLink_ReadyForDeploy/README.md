# SplitLink AI - Ready for Deploy (Amazon + Google Vision hooks)

This repository is prepared for deployment to Render (or similar hosting). It includes:

- Flask backend (backend/app.py)
- Google Vision helper (backend/services/google_vision.py)
- Amazon Product Advertising stub (backend/services/amazon_pa.py)
- Simple frontend (frontend/index.html)
- DB schema (backend/schema.sql)
- Ingest script (backend/ingest.py) to import marketplace CSVs and match clicks (demo)

## Quickstart (Local)
1. Create virtualenv and install deps:
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r backend/requirements.txt
   ```
2. Start app:
   ```bash
   python backend/app.py
   ```
3. Initialize DB:
   ```bash
   curl -X POST http://127.0.0.1:5000/init
   ```
4. Open http://127.0.0.1:5000

## Deploy to Render (one-click flow)
1. Create a GitHub repo and push this project (create new repo, upload files).
2. On Render, click **New → Web Service** → Connect your GitHub repo.
3. Use these settings:
   - Environment: **Python 3**
   - Build Command: `pip install -r backend/requirements.txt`
   - Start Command: `python backend/app.py`
   - Set environment variables (Render dashboard):
     - `SECRET_KEY` (random string)
     - `JWT_SECRET` (random string)
     - `AMAZON_ACCESS_KEY` (if using)
     - `AMAZON_SECRET_KEY`
     - `AMAZON_ASSOC_TAG`
     - `GOOGLE_API_KEY` (or set GOOGLE_APPLICATION_CREDENTIALS)
     - `CLICK_DB` (optional, default clicks_deploy.db)
4. Deploy — Render will give you a public URL.

## How to enable real Google Vision
- Option A (API key): Set `GOOGLE_API_KEY` env var. The helper uses the REST endpoint.
- Option B (service account): upload JSON key file and set `GOOGLE_APPLICATION_CREDENTIALS` to its path on the server.

## How to enable Amazon Product Advertising API
- Register and get `AMAZON_ACCESS_KEY`, `AMAZON_SECRET_KEY` and `AMAZON_ASSOC_TAG`.
- Implement the signed request in `backend/services/amazon_pa.py` or use `python-amazon-paapi` library.

## Notes
- This repo uses SQLite for simplicity. For production, use PostgreSQL and update `DB_PATH` env var.
- Replace placeholder affiliate tag before going public.
- Secure secrets in Render environment settings.
