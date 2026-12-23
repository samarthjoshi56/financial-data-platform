"""Batch ingestion and independent processor-to-ledger reconciliation."""
import json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.domain import FeedBatch, RawFeedRecord, ReconciliationException
REQUIRED = {"source_record_id", "transaction_ref", "amount", "currency", "event_time"}
SOURCES = {"processor", "ledger"}
CURRENCIES = {"USD", "EUR", "GBP", "INR"}
def process_feed(db: Session, path: str | Path, source_name: str, batch_ref: str) -> dict:
    if source_name not in SOURCES: raise ValueError("source_name must be processor or ledger")
    existing = db.scalar(select(FeedBatch).where(FeedBatch.batch_ref == batch_ref, FeedBatch.source_name == source_name))
    if existing: return batch_summary(existing, duplicate_submission=True)
    batch = FeedBatch(batch_ref=batch_ref, source_name=source_name, file_name=Path(path).name, status="processing")
    db.add(batch); db.flush()
    frame = pd.read_csv(path); batch.rows_received = len(frame)
    missing = REQUIRED - set(frame.columns)
    if missing:
        batch.status = "failed"; batch.error_message = "Missing columns: " + ", ".join(sorted(missing))
        batch.completed_at = datetime.now(timezone.utc); db.commit(); raise ValueError(batch.error_message)
    accepted = rejected = 0; seen: set[str] = set()
    for row in frame.to_dict(orient="records"):
        ref = str(row.get("transaction_ref", "")).strip(); source_id = str(row.get("source_record_id", "")).strip()
        try:
            amount = float(row["amount"]); event_time = pd.to_datetime(row["event_time"], utc=True, errors="raise")
            currency = str(row["currency"]).upper()
            if not ref or not source_id or amount <= 0 or currency not in CURRENCIES: raise ValueError("invalid_required_field")
            if ref in seen: raise ValueError("duplicate_transaction_in_feed")
            seen.add(ref)
            payload = {**row, "transaction_ref": ref, "source_record_id": source_id, "amount": round(amount, 2), "currency": currency, "event_time": event_time.isoformat()}
            db.add(RawFeedRecord(batch_ref=batch_ref, source_name=source_name, source_record_id=source_id, transaction_ref=ref, payload=json.dumps(payload, sort_keys=True, default=str)))
            accepted += 1
        except Exception: rejected += 1
    batch.rows_accepted = accepted; batch.rows_rejected = rejected
    batch.status = "completed" if rejected == 0 else ("completed_with_rejections" if accepted else "failed")
    batch.completed_at = datetime.now(timezone.utc); db.commit()
    return batch_summary(batch)
def batch_summary(batch: FeedBatch, duplicate_submission: bool = False) -> dict:
    return {"batch_ref": batch.batch_ref, "source_name": batch.source_name, "status": batch.status, "rows_received": batch.rows_received, "rows_accepted": batch.rows_accepted, "rows_rejected": batch.rows_rejected, "duplicate_submission": duplicate_submission}
def reconcile_batch(db: Session, batch_ref: str, tolerance: float = 0.01) -> dict:
    batches = db.scalars(select(FeedBatch).where(FeedBatch.batch_ref == batch_ref)).all()
    if not {"processor", "ledger"}.issubset({b.source_name for b in batches}):
        return {"batch_ref": batch_ref, "status": "awaiting_both_feeds", "exceptions": [], "message": "Upload processor and ledger feeds with the same batch_ref."}
    records = db.scalars(select(RawFeedRecord).where(RawFeedRecord.batch_ref == batch_ref)).all()
    feeds = {"processor": {}, "ledger": {}}
    for record in records: feeds[record.source_name][record.transaction_ref] = json.loads(record.payload)
    p, l = feeds["processor"], feeds["ledger"]; found = []
    for ref in sorted(set(p) | set(l)):
        a, b = p.get(ref), l.get(ref)
        if a is None: kind = "missing_in_processor"
        elif b is None: kind = "missing_in_ledger"
        elif a["currency"] != b["currency"]: kind = "currency_mismatch"
        elif abs(float(a["amount"]) - float(b["amount"])) > tolerance: kind = "amount_mismatch"
        else: continue
        existing = db.scalar(select(ReconciliationException).where(ReconciliationException.batch_ref == batch_ref, ReconciliationException.transaction_ref == ref, ReconciliationException.exception_type == kind))
        if not existing: db.add(ReconciliationException(batch_ref=batch_ref, transaction_ref=ref, exception_type=kind, processor_amount=float(a["amount"]) if a else None, ledger_amount=float(b["amount"]) if b else None))
        found.append({"transaction_ref": ref, "exception_type": kind, "processor_amount": float(a["amount"]) if a else None, "ledger_amount": float(b["amount"]) if b else None})
    db.commit()
    matched = len(set(p) & set(l)) - sum(x["exception_type"] in {"amount_mismatch", "currency_mismatch"} for x in found)
    return {"batch_ref": batch_ref, "status": "matched" if not found else "review_required", "processor_count": len(p), "ledger_count": len(l), "matched_count": matched, "exception_count": len(found), "exceptions": found}
def operational_status(db: Session) -> dict:
    batches = db.scalars(select(FeedBatch).order_by(FeedBatch.started_at.desc()).limit(20)).all()
    exceptions = db.scalars(select(ReconciliationException).where(ReconciliationException.status == "open")).all()
    return {"batches": [batch_summary(x) for x in batches], "open_exceptions": len(exceptions), "recent_exceptions": [{"batch_ref": x.batch_ref, "transaction_ref": x.transaction_ref, "exception_type": x.exception_type, "processor_amount": x.processor_amount, "ledger_amount": x.ledger_amount, "status": x.status} for x in exceptions[:100]]}
