import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.pipeline import process_feed, reconcile_batch, resolve_exception, operational_status
def test_independent_feeds_detect_missing_and_amount_mismatch(tmp_path):
    engine=create_engine("sqlite://"); Base.metadata.create_all(engine); Session=sessionmaker(bind=engine)
    processor=tmp_path/"processor.csv"; ledger=tmp_path/"ledger.csv"
    pd.DataFrame([{"source_record_id":"p1","transaction_ref":"tx1","amount":10,"currency":"USD","event_time":"2026-12-20T10:00:00Z"},{"source_record_id":"p2","transaction_ref":"tx2","amount":20,"currency":"USD","event_time":"2026-12-20T10:00:00Z"}]).to_csv(processor,index=False)
    pd.DataFrame([{"source_record_id":"l1","transaction_ref":"tx1","amount":13,"currency":"USD","event_time":"2026-12-20T10:01:00Z"},{"source_record_id":"l3","transaction_ref":"tx3","amount":30,"currency":"USD","event_time":"2026-12-20T10:00:00Z"}]).to_csv(ledger,index=False)
    with Session() as db:
        assert process_feed(db,processor,"processor","batch-1")["rows_accepted"] == 2
        assert process_feed(db,ledger,"ledger","batch-1")["rows_accepted"] == 2
        result=reconcile_batch(db,"batch-1")
    assert result["status"]=="review_required"
    assert {x["exception_type"] for x in result["exceptions"]}=={"amount_mismatch","missing_in_ledger","missing_in_processor"}\n    exception_id=result["exceptions"][0]["id"]\n    assert resolve_exception(db, exception_id, "Reviewed against settlement evidence")["status"] == "resolved"
