# Warehouse and dbt models

These BigQuery-oriented dbt models are the analytical layer. The FastAPI app uses PostgreSQL/SQLite for operational queries; do not treat that store as a substitute for a warehouse.

1. Load validated batches into BigQuery dataset `financial_raw`, table `transactions`.
2. Configure a dbt BigQuery profile outside source control.
3. Run `dbt deps`, `dbt seed` (if used), `dbt run`, and `dbt test`.
4. Partition daily facts by transaction date and cluster by currency and merchant.

All sample data must remain synthetic. Never commit cloud credentials or a populated production profile.
