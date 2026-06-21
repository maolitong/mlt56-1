from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, date
import enum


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


class PriceTierBase(BaseModel):
    tier_name: Optional[str] = Field(None, max_length=100)
    min_weight_kg: float = 0
    max_weight_kg: Optional[float] = None
    unit_price: float


class PriceTierCreate(PriceTierBase):
    pass


class PriceTierResponse(PriceTierBase):
    id: int

    class Config:
        from_attributes = True


class ContractBase(BaseModel):
    contract_no: str = Field(..., max_length=50)
    site_id: Optional[int] = None
    customer_name: Optional[str] = Field(None, max_length=200)
    billing_type: BillingType
    start_date: date
    end_date: date
    unit_price: Optional[float] = None
    currency: Optional[str] = "CNY"
    yearly_quota_ton: Optional[float] = None
    yearly_quota_trips: Optional[int] = None
    over_quota_unit_price: Optional[float] = None
    status: Optional[ContractStatus] = ContractStatus.ACTIVE
    description: Optional[str] = None
    remark: Optional[str] = None


class ContractCreate(ContractBase):
    price_tiers: List[PriceTierCreate] = []


class ContractUpdate(BaseModel):
    customer_name: Optional[str] = None
    billing_type: Optional[BillingType] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    unit_price: Optional[float] = None
    yearly_quota_ton: Optional[float] = None
    yearly_quota_trips: Optional[int] = None
    over_quota_unit_price: Optional[float] = None
    status: Optional[ContractStatus] = None
    description: Optional[str] = None
    remark: Optional[str] = None


class ContractResponse(ContractBase):
    id: int
    used_quota_ton: float = 0
    used_quota_trips: int = 0
    price_tiers: List[PriceTierResponse] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BillingRecordBase(BaseModel):
    contract_id: Optional[int] = None
    site_id: Optional[int] = None
    vehicle_id: Optional[int] = None
    weighing_pair_id: Optional[int] = None
    billing_type: BillingType
    billing_date: date
    weight_kg: Optional[float] = None
    trips: int = 1
    unit_price: Optional[float] = None
    total_amount: float
    description: Optional[str] = None
    remark: Optional[str] = None


class BillingRecordCreate(BillingRecordBase):
    pass


class BillingRecordResponse(BillingRecordBase):
    id: int
    billing_no: str
    is_over_quota: bool = False
    quota_deducted_ton: float = 0
    quota_deducted_trips: int = 0
    status: BillingStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BillingCalculateRequest(BaseModel):
    site_id: int
    weight_kg: float
    billing_date: Optional[date] = None
