from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import Base, engine, get_db
from app import models
from app.seed import seed
from app.schemas import OverviewOut, TransactionOut
from app.reconciliation import ReconciliationRequest, compare_records
from app.services import overview, quality_report, daily_volume, reconciliation_report

settings=get_settings()
@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.app_env=="production" and settings.database_url.startswith("sqlite"):
        raise RuntimeError("Production requires a persistent PostgreSQL DATABASE_URL; SQLite is local-development only.")
    Base.metadata.create_all(bind=engine)
    if settings.app_env in {"development","demo"}: seed()
    yield

app=FastAPI(title="Financial Data Platform API",version="0.1.0",
 description="Synthetic financial transaction analytics.",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=settings.allowed_origins,allow_credentials=False,
 allow_methods=["GET","POST","OPTIONS"],allow_headers=["Content-Type","Authorization"])

@app.get("/health")
def health(): return {"status":"ok","service":"financial-data-platform-api","synthetic_data":True}

@app.get("/api/v1/overview",response_model=OverviewOut)
def get_overview(db:Session=Depends(get_db)): return overview(db)

@app.get("/api/v1/transactions",response_model=list[TransactionOut])
def get_transactions(limit:int=Query(25,ge=1,le=100),status:str|None=None,db:Session=Depends(get_db)):
    q=db.query(models.Transaction)
    if status:q=q.filter(models.Transaction.status==status)
    return q.order_by(models.Transaction.event_time.desc()).limit(limit).all()

@app.get("/api/v1/volume")
def get_volume(days:int=Query(14,ge=1,le=90),db:Session=Depends(get_db)): return daily_volume(db,days)

@app.get("/api/v1/quality")
def get_quality(db:Session=Depends(get_db)): return quality_report(db)

@app.get("/api/v1/reconciliation")
def get_reconciliation(db:Session=Depends(get_db)): return reconciliation_report(db)

@app.post("/api/v1/reconciliation/compare")
def compare_reconciliation(payload:ReconciliationRequest):
    return compare_records(payload.source,payload.ledger,payload.tolerance)
