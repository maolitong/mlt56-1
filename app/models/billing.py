from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, Date, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class BillingType(str, enum.Enum):
    PER_TON = "per_ton"
    PER_TRIP = "per_trip"
    YEARLY_PACKAGE = "yearly_package"


class ContractStatus(str, enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class BillingStatus(str, enum.Enum):
    PENDING = "pending"
    BILLED = "billed"
    PAID = "paid"
    REFUNDED = "refunded"
    CANCELLED = "cancelled"


class Contract(Base):
    __tablename__ = "contracts"

    id = Column(Integer, primary_key=True, index=True)
    contract_no = Column(String(50), unique=True, index=True, nullable=False)

    site_id = Column(Integer, ForeignKey("sites.id"), index=True)
    customer_name = Column(String(200))

    billing_type = Column(Enum(BillingType), nullable=False, index=True)

    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)

    unit_price = Column(Float)
    currency = Column(String(10), default="CNY")

    yearly_quota_ton = Column(Float)
    yearly_quota_trips = Column(Integer)
    used_quota_ton = Column(Float, default=0)
    used_quota_trips = Column(Integer, default=0)

    over_quota_unit_price = Column(Float)

    status = Column(Enum(ContractStatus), default=ContractStatus.ACTIVE, index=True)

    description = Column(Text)
    remark = Column(Text)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    price_tiers = relationship("PriceTier", back_populates="contract", cascade="all, delete-orphan")
    billing_records = relationship("BillingRecord", back_populates="contract")


class PriceTier(Base):
    __tablename__ = "price_tiers"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id"), nullable=False, index=True)

    tier_name = Column(String(100))
    min_weight_kg = Column(Float, default=0)
    max_weight_kg = Column(Float)

    unit_price = Column(Float, nullable=False)

    contract = relationship("Contract", back_populates="price_tiers")


class BillingRecord(Base):
    __tablename__ = "billing_records"

    id = Column(Integer, primary_key=True, index=True)
    billing_no = Column(String(50), unique=True, index=True, nullable=False)

    contract_id = Column(Integer, ForeignKey("contracts.id"), index=True)
    site_id = Column(Integer, ForeignKey("sites.id"), index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), index=True)
    weighing_pair_id = Column(Integer, ForeignKey("weighing_pairs.id"), index=True)

    billing_type = Column(Enum(BillingType), nullable=False)
    billing_date = Column(Date, nullable=False, index=True)

    weight_kg = Column(Float)
    trips = Column(Integer, default=1)

    unit_price = Column(Float)
    total_amount = Column(Float, nullable=False)

    is_over_quota = Column(Boolean, default=False)
    quota_deducted_ton = Column(Float, default=0)
    quota_deducted_trips = Column(Integer, default=0)

    status = Column(Enum(BillingStatus), default=BillingStatus.BILLED, index=True)

    description = Column(Text)
    remark = Column(Text)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    contract = relationship("Contract", back_populates="billing_records")
