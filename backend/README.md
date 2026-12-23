# FastAPI backend

Run from this directory:
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m app.seed --reset
uvicorn app.main:app --reload
```

Development startup seeds deterministic synthetic data. Production startup does not seed data. Use PostgreSQL for hosted persistence.

Endpoints: `/health`, `/api/v1/overview`, `/api/v1/transactions`, `/api/v1/volume`, `/api/v1/quality`, `/api/v1/reconciliation`.
