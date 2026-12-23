from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import Base, engine, get_db
from app import models, domain
from app.seed import seed
from app.schemas import OverviewOut, TransactionOut
from app.reconciliation import ReconciliationRequest, compare_records
from app.pipeline import process_feed, reconcile_batch, operational_status, resolve_exception
from app.services import overview, quality_report, daily_volume, reconciliation_report

settings=get_settings()
@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.app_env=="production" and settings.database_url.startswith("sqlite"):
        raise RuntimeError("Production requires a persistent PostgreSQL DATABASE_URL; SQLite is local-development only.")
    Base.metadata.create_all(bind=engine)
    if settings.app_env in {"development","demo"}: seed()
    yield

app=FastAPI(title="Financial Data Platform API",version="0.2.0",
 description="Synthetic payment-feed ingestion, validation, and reconciliation simulator.",lifespan=lifespan)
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

@app.post("/api/v1/feeds/{source_name}")
async def upload_feed(source_name:str, batch_ref:str=Query(min_length=1,max_length=80),
                      file:UploadFile=File(...), db:Session=Depends(get_db)):
    if source_name not in {"processor","ledger"}:
        raise HTTPException(status_code=404,detail="Feed source must be processor or ledger.")
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=415,detail="Only CSV feed files are accepted.")
    content=await file.read(10_000_001)
    if len(content)>10_000_000:
        raise HTTPException(status_code=413,detail="CSV file exceeds the 10 MB limit.")
    temp_path=None
    try:
        with NamedTemporaryFile(mode="wb",suffix=".csv",delete=False) as temp:
            temp.write(content); temp_path=temp.name
        return process_feed(db,temp_path,source_name,batch_ref)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc))
    finally:
        if temp_path:
            Path(temp_path).unlink(missing_ok=True)
        await file.close()

@app.post("/api/v1/reconciliation/run")
def run_reconciliation(batch_ref:str=Query(min_length=1,max_length=80),
                       tolerance:float=Query(0.01,ge=0,le=10),db:Session=Depends(get_db)):
    return reconcile_batch(db,batch_ref,tolerance)

@app.get("/api/v1/operations")
def get_operations(db:Session=Depends(get_db)):
    return operational_status(db)

class ResolutionRequest(BaseModel):
    note: str = Field(min_length=3, max_length=1000)

@app.post("/api/v1/exceptions/{exception_id}/resolve")
def close_exception(exception_id: int, payload: ResolutionRequest, db: Session = Depends(get_db)):
    try:
        return resolve_exception(db, exception_id, payload.note)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
