from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, Enum
from sqlalchemy.sql import func
import enum

from app.database import Base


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


class Site(Base):
    __tablename__ = "sites"

    id = Column(Integer, primary_key=True, index=True)
    site_code = Column(String(50), unique=True, index=True, nullable=False)
    site_name = Column(String(200), nullable=False)
    site_type = Column(Enum(SiteType), nullable=False, index=True)
    garbage_type = Column(Enum(GarbageType), nullable=False)

    address = Column(String(500), nullable=False)
    district = Column(String(100), index=True)
    longitude = Column(Float)
    latitude = Column(Float)

    contact_person = Column(String(100))
    contact_phone = Column(String(50))

    container_count = Column(Integer, default=1)
    container_capacity_liters = Column(Float, default=240)
    daily_expected_weight_kg = Column(Float)

    billing_cycle = Column(String(50), default="monthly")

    status = Column(Enum(SiteStatus), default=SiteStatus.ACTIVE)
    is_blacklisted = Column(Boolean, default=False)
    blacklist_reason = Column(Text)

    contract_id = Column(Integer, index=True)

    remark = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
