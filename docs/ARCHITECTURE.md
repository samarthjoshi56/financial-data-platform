# Architecture

## Decisions
- Python 3.12+, FastAPI, SQLAlchemy 2, Pydantic, and Pandas form the backend.
- SQLite is for local development only. PostgreSQL is the persistent production store.
- Pandas handles batch normalization and validation. Keep long-running ETL outside HTTP requests.
- BigQuery is an optional analytical warehouse target.
- Airflow schedules repeatable batch jobs. Pipeline functions must also run from the CLI and tests.
- Next.js is a separate frontend deployment. The browser calls a separately deployed FastAPI service.
- Vercel hosts the UI and short API requests. Airflow/ETL workers run outside serverless request handlers.
- All demo data is synthetic and deterministic.

## Data flow
Synthetic generator or CSV -> ingestion -> Pandas normalization -> validation -> SQLAlchemy -> SQL analytics -> FastAPI -> Next.js dashboard.

## Production boundaries
Use managed PostgreSQL. Keep BigQuery service credentials server-side and least-privileged. Never log secrets or payment identifiers. Add authentication and authorization before exposing non-demo operational data.
