# Deployment and environment modes

## Vercel projects
Two Vercel projects are connected to this GitHub repository:
- `financial-data-platform-web`: root directory `frontend/`, Next.js.
- `financial-data-platform-api`: root directory `backend/`, FastAPI/Python, Mumbai region.

## Current hosted demo mode
The API uses `APP_ENV=demo` and `DATABASE_URL=sqlite:////tmp/financial_data.db`. This is intentional for a public synthetic-data portfolio demo. Vercel's temporary filesystem is not persistent and each function instance can have its own database. Do not use this mode for real users or persistent records.

The API is synthetic-only and CORS is open because it serves public demo data with credentials disabled. Do not add customer or production data.

## Persistent production mode
1. Provision managed PostgreSQL.
2. Set API `APP_ENV=production`.
3. Set API `DATABASE_URL` to the managed PostgreSQL connection string.
4. Set API `CORS_ORIGINS` to the exact frontend origin(s), not `*`.
5. Apply database migrations before release.
6. Deploy the API and verify `/health`, overview, transaction, quality, and reconciliation endpoints.
7. Set frontend `NEXT_PUBLIC_API_BASE_URL` to the API's stable HTTPS domain and redeploy.

The backend refuses to start in production if it sees a SQLite URL. This prevents an accidental release that appears to persist data but does not.
