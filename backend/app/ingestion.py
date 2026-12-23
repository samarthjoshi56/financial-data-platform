from pathlib import Path
import pandas as pd
from sqlalchemy.orm import Session
from app.models import Transaction

REQUIRED={"transaction_ref","token_ref","merchant_id","merchant_name","category","amount","currency","status","event_time","batch_id"}
ALLOWED_CURRENCIES={"USD","EUR","GBP","INR"}
ALLOWED_STATUSES={"approved","declined","reversed","pending"}

def validate_frame(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    missing=sorted(REQUIRED-set(frame.columns))
    if missing: raise ValueError(f"Missing required columns: {', '.join(missing)}")
    data=frame.copy()
    issues=[]
    data["amount"]=pd.to_numeric(data["amount"],errors="coerce")
    data["event_time"]=pd.to_datetime(data["event_time"],utc=True,errors="coerce")
    invalid=(data["amount"].isna())|(data["amount"]<=0)|data["event_time"].isna()
    for idx in data.index[invalid]:
        issues.append({"row":int(idx),"reason":"invalid_amount_or_event_time"})
    data=data.loc[~invalid]
    invalid_currency=~data["currency"].isin(ALLOWED_CURRENCIES)
    for idx in data.index[invalid_currency]:
        issues.append({"row":int(idx),"reason":"unsupported_currency"})
    data=data.loc[~invalid_currency]
    invalid_status=~data["status"].isin(ALLOWED_STATUSES)
    for idx in data.index[invalid_status]:
        issues.append({"row":int(idx),"reason":"invalid_status"})
    data=data.loc[~invalid_status]
    duplicate=data["transaction_ref"].duplicated(keep="first")
    for idx in data.index[duplicate]:
        issues.append({"row":int(idx),"reason":"duplicate_in_batch"})
    data=data.loc[~duplicate]
    data=data.dropna(subset=["transaction_ref","token_ref","merchant_id","merchant_name","category","batch_id"])
    return data,list(issues)

def ingest_csv(db:Session,path:str|Path) -> dict:
    frame=pd.read_csv(path)
    clean,issues=validate_frame(frame)
    inserted=0; skipped_existing=0
    for row in clean.to_dict(orient="records"):
        exists=db.query(Transaction.id).filter(Transaction.transaction_ref==str(row["transaction_ref"])).first()
        if exists:
            skipped_existing+=1
            continue
        db.add(Transaction(**{**row,"transaction_ref":str(row["transaction_ref"]),"event_time":row["event_time"].to_pydatetime(),"amount":float(row["amount"])}))
        inserted+=1
    db.commit()
    return {"rows_received":len(frame),"rows_inserted":inserted,"rows_skipped_existing":skipped_existing,
            "rows_rejected":len(issues),"issues":issues,"batch_ids":sorted(clean["batch_id"].astype(str).unique().tolist())}
