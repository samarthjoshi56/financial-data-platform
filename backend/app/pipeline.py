"""Batch ingestion and independent processor-to-ledger reconciliation."""
import json
from datetime import datetime, timezone
from pathlib import Path
import math
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.domain import FeedBatch, RawFeedRecord, ReconciliationException, RejectedFeedRecord, ExceptionAudit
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
    accepted = rejected = 0; seen: set[str] = set(); seen_source_ids: set[str] = set()
    for row_number, row in enumerate(frame.to_dict(orient="records"), start=2):
        ref = str(row.get("transaction_ref", "")).strip(); source_id = str(row.get("source_record_id", "")).strip()
        try:
            amount = float(row["amount"]); event_time = pd.to_datetime(row["event_time"], utc=True, errors="raise")
            currency = str(row["currency"]).upper()
            if not ref or not source_id: raise ValueError("missing_transaction_or_source_record_id")
            if not math.isfinite(amount) or amount <= 0: raise ValueError("amount_must_be_finite_and_positive")
            if currency not in CURRENCIES: raise ValueError("unsupported_currency")
            if ref in seen: raise ValueError("duplicate_transaction_in_feed")
            if source_id in seen_source_ids: raise ValueError("duplicate_source_record_id_in_feed")
            seen.add(ref); seen_source_ids.add(source_id)
            payload = {**row, "transaction_ref": ref, "source_record_id": source_id, "amount": round(amount, 2), "currency": currency, "event_time": event_time.isoformat()}
            db.add(RawFeedRecord(batch_ref=batch_ref, source_name=source_name, source_record_id=source_id, transaction_ref=ref, payload=json.dumps(payload, sort_keys=True, default=str)))
            accepted += 1
        except Exception as exc:
            db.add(RejectedFeedRecord(batch_ref=batch_ref, source_name=source_name, row_number=row_number, reason=str(exc)[:200] or "invalid_record", payload=json.dumps(row, sort_keys=True, default=str)))
            rejected += 1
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
        elif str(a["currency"]).upper() != str(b["currency"]).upper(): kind = "currency_mismatch"
        elif abs(float(a["amount"]) - float(b["amount"])) > tolerance: kind = "amount_mismatch"
        else: continue
        existing = db.scalar(select(ReconciliationException).where(ReconciliationException.batch_ref == batch_ref, ReconciliationException.transaction_ref == ref, ReconciliationException.exception_type == kind))
        if not existing:
            existing = ReconciliationException(batch_ref=batch_ref, transaction_ref=ref, exception_type=kind, processor_amount=float(a["amount"]) if a else None, ledger_amount=float(b["amount"]) if b else None)
            db.add(existing); db.flush()
        found.append({"id": existing.id, "transaction_ref": ref, "exception_type": kind, "processor_amount": float(a["amount"]) if a else None, "ledger_amount": float(b["amount"]) if b else None})
    db.commit()
    matched = len(set(p) & set(l)) - sum(x["exception_type"] in {"amount_mismatch", "currency_mismatch"} for x in found)
    return {"batch_ref": batch_ref, "status": "matched" if not found else "review_required", "processor_count": len(p), "ledger_count": len(l), "matched_count": matched, "exception_count": len(found), "exceptions": found}
def operational_status(db: Session) -> dict:
    batches = db.scalars(select(FeedBatch).order_by(FeedBatch.started_at.desc()).limit(20)).all()
    exceptions = db.scalars(select(ReconciliationException).where(ReconciliationException.status == "open")).all()
    rejected = db.scalars(select(RejectedFeedRecord).order_by(RejectedFeedRecord.created_at.desc()).limit(100)).all()
    return {"batches": [batch_summary(x) for x in batches], "open_exceptions": len(exceptions), "recent_exceptions": [{"id": x.id, "batch_ref": x.batch_ref, "transaction_ref": x.transaction_ref, "exception_type": x.exception_type, "processor_amount": x.processor_amount, "ledger_amount": x.ledger_amount, "status": x.status} for x in exceptions[:100]], "rejected_rows": [{"batch_ref": x.batch_ref, "source_name": x.source_name, "row_number": x.row_number, "reason": x.reason} for x in rejected]}

def resolve_exception(db: Session, exception_id: int, note: str) -> dict:
    item = db.get(ReconciliationException, exception_id)
    if item is None:
        raise LookupError("Reconciliation exception not found")
    if item.status == "resolved":
        return {"id": item.id, "status": item.status, "message": "Already resolved"}
    item.status = "resolved"
    db.add(ExceptionAudit(exception_id=item.id, action="resolved", note=note))
    db.commit()
    return {"id": item.id, "status": item.status}
