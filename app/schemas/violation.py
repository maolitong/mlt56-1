from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date
import enum


class ViolationType(str, enum.Enum):
    MIXED_WASTE = "mixed_waste"
    OVERLOAD = "overload"
    MISSED_PICKUP = "missed_pickup"
    UNAUTHORIZED_DISPOSAL = "unauthorized_disposal"
    OTHER = "other"


class ViolationStatus(str, enum.Enum):
    REPORTED = "reported"
    CONFIRMED = "confirmed"
    APPEALED = "appealed"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class ViolationRecordBase(BaseModel):
    violation_type: ViolationType
    site_id: Optional[int] = None
    vehicle_id: Optional[int] = None
    driver_id: Optional[int] = None
    assignment_id: Optional[int] = None
    weighing_id: Optional[int] = None
    reported_by: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    evidence_url: Optional[str] = Field(None, max_length=500)
    penalty_amount: Optional[float] = 0
    penalty_points: Optional[int] = 0


class ViolationRecordCreate(ViolationRecordBase):
    pass


class ViolationRecordUpdate(BaseModel):
    status: Optional[ViolationStatus] = None
    description: Optional[str] = None
    penalty_amount: Optional[float] = None
    penalty_points: Optional[int] = None
    handler: Optional[str] = None
    handle_remark: Optional[str] = None


class ViolationRecordResponse(ViolationRecordBase):
    id: int
    violation_no: str
    status: ViolationStatus
    reported_time: datetime
    handler: Optional[str] = None
    handle_time: Optional[datetime] = None
    handle_remark: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MixedWasteDetectionBase(BaseModel):
    site_id: int
    vehicle_id: Optional[int] = None
    detection_time: datetime
    detection_source: Optional[str] = "ai_camera"
    expected_type: Optional[str] = None
    detected_type: Optional[str] = None
    confidence_score: Optional[float] = None
    mixed_ratio: Optional[float] = None
    severity: Optional[str] = "minor"
    photo_url: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = None


class MixedWasteDetectionCreate(MixedWasteDetectionBase):
    pass


class MixedWasteDetectionResponse(MixedWasteDetectionBase):
    id: int
    detection_no: Optional[str] = None
    is_verified: bool = False
    verified_by: Optional[str] = None
    verified_time: Optional[datetime] = None
    verified_result: Optional[str] = None
    violation_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True
