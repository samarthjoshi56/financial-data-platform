from datetime import datetime
from pydantic import BaseModel, ConfigDict

class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    transaction_ref: str
    merchant_name: str
    category: str
    amount: float
    currency: str
    status: str
    event_time: datetime
    batch_id: str

class OverviewOut(BaseModel):
    transaction_count: int
    total_volume: float
    approval_rate: float
    decline_rate: float
    currency: str
    synthetic: bool = True
