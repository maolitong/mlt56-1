from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import enum


class SiteType(str, enum.Enum):
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    KITCHEN = "kitchen"


class GarbageType(str, enum.Enum):
    DOMESTIC = "domestic"
    RECYCLABLE = "recyclable"
    HAZARDOUS = "hazardous"
    KITCHEN = "kitchen"
    BULKY = "bulky"


class SiteStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    BLACKLISTED = "blacklisted"


class SiteBase(BaseModel):
    site_code: str = Field(..., max_length=50)
    site_name: str = Field(..., max_length=200)
    site_type: SiteType
    garbage_type: GarbageType
    address: str = Field(..., max_length=500)
    district: Optional[str] = Field(None, max_length=100)
    longitude: Optional[float] = None
    latitude: Optional[float] = None
    contact_person: Optional[str] = Field(None, max_length=100)
    contact_phone: Optional[str] = Field(None, max_length=50)
    container_count: Optional[int] = 1
    container_capacity_liters: Optional[float] = 240
    daily_expected_weight_kg: Optional[float] = None
    billing_cycle: Optional[str] = "monthly"
    status: Optional[SiteStatus] = SiteStatus.ACTIVE
    contract_id: Optional[int] = None
    remark: Optional[str] = None


class SiteCreate(SiteBase):
    pass


class SiteUpdate(BaseModel):
    site_name: Optional[str] = None
    garbage_type: Optional[GarbageType] = None
    address: Optional[str] = None
    district: Optional[str] = None
    longitude: Optional[float] = None
    latitude: Optional[float] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    container_count: Optional[int] = None
    container_capacity_liters: Optional[float] = None
    daily_expected_weight_kg: Optional[float] = None
    billing_cycle: Optional[str] = None
    status: Optional[SiteStatus] = None
    contract_id: Optional[int] = None
    remark: Optional[str] = None


class SiteResponse(SiteBase):
    id: int
    is_blacklisted: bool = False
    blacklist_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SiteBlacklistRequest(BaseModel):
    reason: str = Field(..., max_length=500)
