from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, Integer, String, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (Index("ix_transactions_event_time", "event_time"), Index("ix_transactions_status", "status"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    transaction_ref: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    token_ref: Mapped[str] = mapped_column(String(64), index=True)
    merchant_id: Mapped[str] = mapped_column(String(40), index=True)
    merchant_name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(60))
    amount: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    status: Mapped[str] = mapped_column(String(20), index=True)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    batch_id: Mapped[str] = mapped_column(String(64), index=True)

class DataQualityRun(Base):
    __tablename__ = "data_quality_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    rows_checked: Mapped[int] = mapped_column(Integer)
    error_count: Mapped[int] = mapped_column(Integer)
    warning_count: Mapped[int] = mapped_column(Integer)
    score: Mapped[float] = mapped_column(Float)

class ReconciliationResult(Base):
    __tablename__ = "reconciliation_results"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[str] = mapped_column(String(64), index=True)
    run_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    source_count: Mapped[int] = mapped_column(Integer)
    ledger_count: Mapped[int] = mapped_column(Integer)
    matched_count: Mapped[int] = mapped_column(Integer)
    missing_count: Mapped[int] = mapped_column(Integer)
    variance_amount: Mapped[float] = mapped_column(Float)
