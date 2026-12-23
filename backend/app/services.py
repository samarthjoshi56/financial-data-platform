from datetime import datetime, timedelta, timezone
import pandas as pd
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models import Transaction

def overview(db: Session) -> dict:
    total,volume=db.query(func.count(Transaction.id),func.coalesce(func.sum(Transaction.amount),0)).one()
    approved=db.query(func.count(Transaction.id)).filter(Transaction.status=="approved").scalar() or 0
    declined=db.query(func.count(Transaction.id)).filter(Transaction.status=="declined").scalar() or 0
    n=total or 1
    return {"transaction_count":total,"total_volume":round(float(volume),2),
      "approval_rate":round(approved/n*100,1),"decline_rate":round(declined/n*100,1),"currency":"USD","synthetic":True}

def quality_report(db: Session) -> dict:
    rows=db.query(Transaction).all()
    frame=pd.DataFrame([{"ref":r.transaction_ref,"amount":r.amount,"currency":r.currency,"merchant":r.merchant_id,"status":r.status} for r in rows])
    if frame.empty: return {"score":100.0,"rows_checked":0,"error_count":0,"warning_count":0,"checks":[]}
    checks=[("unique_transaction_reference",int(frame.ref.duplicated().sum())),
      ("positive_amount",int((frame.amount<=0).sum())),
      ("supported_currency",int((~frame.currency.isin(["USD","EUR","GBP","INR"])).sum())),
      ("valid_status",int((~frame.status.isin(["approved","declined","reversed","pending"])).sum())),
      ("merchant_reference_present",int(frame.merchant.isna().sum()))]
    errors=sum(n for _,n in checks); score=round(max(0,100*(1-errors/max(1,len(frame)*len(checks)))),2)
    return {"score":score,"rows_checked":len(frame),"error_count":errors,"warning_count":0,
      "checks":[{"name":name,"failed_rows":n,"status":"pass" if n==0 else "fail"} for name,n in checks]}

def daily_volume(db: Session, days: int=14) -> list[dict]:
    since=datetime.now(timezone.utc)-timedelta(days=days)
    rows=db.query(Transaction).filter(Transaction.event_time>=since).all()
    frame=pd.DataFrame([{"day":r.event_time.date().isoformat(),"amount":r.amount} for r in rows])
    if frame.empty:return []
    grouped=frame.groupby("day",as_index=False).agg(transaction_count=("amount","count"),volume=("amount","sum"))
    return [{"date":r.day,"transactions":int(r.transaction_count),"volume":round(float(r.volume),2)} for r in grouped.itertuples()]

def reconciliation_report(db: Session) -> dict:
    rows=db.query(Transaction).all()
    batches=len({r.batch_id for r in rows})
    # A source batch is not proof of settlement. Do not report a match until
    # independent ledger records are supplied to the comparison endpoint.
    return {"batch_count":batches,"matched":0,"missing":0,"variance":0.0,"status":"awaiting_ledger"}
