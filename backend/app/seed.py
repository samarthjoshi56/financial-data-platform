import argparse, random
from datetime import datetime, timedelta, timezone
from sqlalchemy import delete
from app.database import Base, engine, SessionLocal
from app.models import Transaction

MERCHANTS = [
 ("m_001","Northstar Market","Grocery"),("m_002","Harbor Transit","Travel"),
 ("m_003","Cedar & Stone","Dining"),("m_004","Pixel Works","Electronics"),
 ("m_005","Summit Fitness","Wellness"),("m_006","Paper Trail","Retail")]
STATUSES = ["approved","approved","approved","declined","reversed","pending"]

def seed(reset: bool=False, count: int=500):
    Base.metadata.create_all(bind=engine)
    rng=random.Random(20261223); db=SessionLocal()
    try:
        if reset:
            db.execute(delete(Transaction)); db.commit()
        if db.query(Transaction).count(): return
        now=datetime.now(timezone.utc); batch="demo-batch-2026-12"
        for i in range(count):
            mid,merchant,category=rng.choice(MERCHANTS)
            db.add(Transaction(transaction_ref=f"txn_demo_{i+1:06d}",token_ref=f"tok_demo_{rng.randrange(1,140):04d}",
                merchant_id=mid,merchant_name=merchant,category=category,amount=round(rng.uniform(4.5,480),2),
                currency="USD",status=rng.choice(STATUSES),event_time=now-timedelta(minutes=rng.randrange(0,43200)),batch_id=batch))
        db.commit()
    finally: db.close()

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--reset",action="store_true"); p.add_argument("--count",type=int,default=500)
    a=p.parse_args(); seed(a.reset,a.count)
