# Roadmap

## Foundation
- [x] Architecture and design decisions
- [x] FastAPI API and relational models
- [x] Deterministic synthetic data generator
- [x] Quality checks and reconciliation summary
- [x] Dashboard foundation
- [x] Unit tests and setup docs

## Data engineering
- [ ] CSV ingestion with idempotency and batch audit
- [ ] Incremental processing and late-arriving events
- [ ] Airflow DAG, retries, and backfills
- [ ] BigQuery staging and curated models
- [ ] dbt models and data tests

## Production hardening
- [ ] Alembic migrations
- [ ] Authentication and role-based access
- [ ] Structured logs, metrics, tracing, alerts
- [ ] Rate limiting and security headers
- [ ] CI security scans and load tests

## Release
- [ ] Provision managed PostgreSQL
- [ ] Deploy frontend and API to Vercel
- [ ] Configure environment variables and CORS
- [ ] Preview smoke tests and production verification
