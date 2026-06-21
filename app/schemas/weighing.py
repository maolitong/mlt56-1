from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date
import enum


class WeighingDirection(str, enum.Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class WeighingStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    OVERLOADED = "overloaded"
    ABNORMAL = "abnormal"
    CANCELLED = "cancelled"


class WeighingRecordBase(BaseModel):
    vehicle_id: int
    driver_id: Optional[int] = None
    site_id: Optional[int] = None
    assignment_id: Optional[int] = None
    garbage_type: str
    direction: WeighingDirection
    gross_weight_kg: Optional[float] = None
    tare_weight_kg: Optional[float] = None
    net_weight_kg: Optional[float] = None
    weighbridge_id: Optional[str] = Field(None, max_length=50)
    weigh_time: datetime
    operator: Optional[str] = Field(None, max_length=100)
    photo_in_url: Optional[str] = Field(None, max_length=500)
    photo_out_url: Optional[str] = Field(None, max_length=500)
    remark: Optional[str] = None


class WeighingRecordCreate(WeighingRecordBase):
    idempotency_key: str = Field(..., max_length=100, description="幂等键，建议格式：车辆ID_日期_称重单号")


class WeighingRecordResponse(WeighingRecordBase):
    id: int
    weighing_no: str
    idempotency_key: str
    status: WeighingStatus
    is_overloaded: bool = False
    overload_ratio: Optional[float] = None
    is_abnormal: bool = False
    abnormal_reason: Optional[str] = None
    weigh_date: date
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class WeighingPairResponse(BaseModel):
    id: int
    pair_no: str
    vehicle_id: int
    site_id: Optional[int] = None
    assignment_id: Optional[int] = None
    garbage_type: Optional[str] = None
    gross_weight_kg: Optional[float] = None
    tare_weight_kg: Optional[float] = None
    net_weight_kg: Optional[float] = None
    weigh_date: date
    in_time: Optional[datetime] = None
    out_time: Optional[datetime] = None
    status: str
    is_billed: bool
    billing_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class WeightReviewRequest(BaseModel):
    record_id: int
    review_result: str = Field(..., description="复核结果：normal/adjusted/cancelled")
    adjusted_weight_kg: Optional[float] = None
    review_remark: Optional[str] = None
