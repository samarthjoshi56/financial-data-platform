# Real workflow and operating model

This is a payment-data engineering simulator. It does not process payments and does not use real cardholder data.

## Business problem
A payment processor and an internal settlement ledger can disagree. Finance operations need traceable evidence of what arrived, what passed validation, what matched, and what needs investigation.

## Pipeline
1. Receive processor and ledger CSV feeds for the same batch.
2. Store source records in a raw table with source identity and original payload.
3. Validate required fields, currency, amount, event time, and source record identity.
4. Quarantine invalid rows with source, row number, payload, and rejection reason. Do not silently repair financial values.
5. Reconcile independent feeds by transaction reference, currency, and amount tolerance.
6. Persist exceptions with stable types. Re-running reconciliation must not create duplicate exceptions.\n7. Record resolution notes and an audit event when an operator closes an exception.
7. Publish operational metrics and exception queues.

## Exception types
- missing_in_processor
- missing_in_ledger
- amount_mismatch
- currency_mismatch

## Local run
From the backend directory:
    python -m app.generate_feeds --count 100 --seed 42
    uvicorn app.main:app --reload

Upload both generated files with the same batch reference:
    curl -F "file=@data/feeds/processor.csv" "http://localhost:8000/api/v1/feeds/processor?batch_ref=demo-001"
    curl -F "file=@data/feeds/ledger.csv" "http://localhost:8000/api/v1/feeds/ledger?batch_ref=demo-001"
    curl -X POST "http://localhost:8000/api/v1/reconciliation/run?batch_ref=demo-001"
    curl "http://localhost:8000/api/v1/operations"\n\nResolve an exception after review by posting a note to /api/v1/exceptions/{id}/resolve.

The simulator uses deterministic synthetic data. Never upload real PANs, CVVs, bank credentials, or customer personal data.
