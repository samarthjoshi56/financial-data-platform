import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.ingestion import validate_frame,ingest_csv

def test_validate_frame_rejects_invalid_and_duplicate_rows():
    frame=pd.DataFrame([
      {"transaction_ref":"a","token_ref":"t1","merchant_id":"m1","merchant_name":"Shop","category":"Retail","amount":"12.50","currency":"USD","status":"approved","event_time":"2026-12-20T10:00:00Z","batch_id":"b1"},
      {"transaction_ref":"a","token_ref":"t1","merchant_id":"m1","merchant_name":"Shop","category":"Retail","amount":"12.50","currency":"USD","status":"approved","event_time":"2026-12-20T10:00:00Z","batch_id":"b1"},
      {"transaction_ref":"b","token_ref":"t2","merchant_id":"m1","merchant_name":"Shop","category":"Retail","amount":"-2","currency":"USD","status":"approved","event_time":"2026-12-20T10:00:00Z","batch_id":"b1"}])
    clean,issues=validate_frame(frame)
    assert len(clean)==1
    assert len(issues)==2

def test_ingest_csv_is_idempotent(tmp_path):
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    Session=sessionmaker(bind=engine)
    csv=tmp_path/"input.csv"
    csv.write_text("transaction_ref,token_ref,merchant_id,merchant_name,category,amount,currency,status,event_time,batch_id\ntx1,t1,m1,Shop,Retail,10,USD,approved,2026-12-20T10:00:00Z,b1\n")
    with Session() as db:
        first=ingest_csv(db,csv);second=ingest_csv(db,csv)
    assert first["rows_inserted"]==1
    assert second["rows_skipped_existing"]==1
