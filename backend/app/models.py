from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text
from datetime import datetime, timezone
from .database import Base


class DatasetMetadata(Base):
    __tablename__ = "dataset_metadata"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    is_demo = Column(Boolean, default=False)
    source_type = Column(String(50), nullable=False)  # "upload" | "uci" | "demo"
    raw_rows = Column(Integer, nullable=False)
    cleaned_rows = Column(Integer, nullable=False)
    uploaded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    cleaning_summary_json = Column(Text, nullable=True)


class TransactionRecord(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, index=True, nullable=False)
    invoice_no = Column(String(64), index=True, nullable=False)
    stock_code = Column(String(64), index=True, nullable=False)
    description = Column(String(512), nullable=True)
    quantity = Column(Integer, nullable=False)
    invoice_date = Column(DateTime, index=True, nullable=False)
    unit_price = Column(Float, nullable=False)
    customer_id = Column(String(64), index=True, nullable=False)
    country = Column(String(128), index=True, nullable=False)
    total_price = Column(Float, nullable=False)
