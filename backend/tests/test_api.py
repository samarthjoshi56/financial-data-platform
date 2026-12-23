import os
os.environ["DATABASE_URL"]="sqlite:///./test_financial_data.db"
os.environ["APP_ENV"]="test"
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base,engine
from app.seed import seed

def setup_module():
    Base.metadata.drop_all(bind=engine); Base.metadata.create_all(bind=engine); seed(reset=True,count=40)

def test_health_is_synthetic():
    with TestClient(app) as c:
        r=c.get("/health")
    assert r.status_code==200 and r.json()["synthetic_data"] is True

def test_overview_contract():
    with TestClient(app) as c:r=c.get("/api/v1/overview")
    assert r.status_code==200 and r.json()["transaction_count"]==40

def test_transaction_limit_is_bounded():
    with TestClient(app) as c:r=c.get("/api/v1/transactions?limit=1000")
    assert r.status_code==422
