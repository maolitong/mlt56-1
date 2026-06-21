from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, Date, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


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


class ViolationRecord(Base):
    __tablename__ = "violation_records"

    id = Column(Integer, primary_key=True, index=True)
    violation_no = Column(String(50), unique=True, index=True, nullable=False)

    violation_type = Column(Enum(ViolationType), nullable=False, index=True)
    status = Column(Enum(ViolationStatus), default=ViolationStatus.REPORTED, index=True)

    site_id = Column(Integer, ForeignKey("sites.id"), index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), index=True)
    assignment_id = Column(Integer, ForeignKey("route_assignments.id"), index=True)
    weighing_id = Column(Integer, ForeignKey("weighing_records.id"), index=True)

    reported_by = Column(String(100))
    reported_time = Column(DateTime, server_default=func.now())

    description = Column(Text)
    evidence_url = Column(String(500))

    penalty_amount = Column(Float, default=0)
    penalty_points = Column(Integer, default=0)

    handler = Column(String(100))
    handle_time = Column(DateTime)
    handle_remark = Column(Text)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class MixedWasteDetection(Base):
    __tablename__ = "mixed_waste_detections"

    id = Column(Integer, primary_key=True, index=True)
    detection_no = Column(String(50), unique=True, index=True)

    site_id = Column(Integer, ForeignKey("sites.id"), nullable=False, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), index=True)

    detection_time = Column(DateTime, nullable=False, index=True)
    detection_source = Column(String(50), default="ai_camera")

    expected_type = Column(String(50))
    detected_type = Column(String(50))
    confidence_score = Column(Float)

    mixed_ratio = Column(Float)
    severity = Column(String(50), default="minor")

    photo_url = Column(String(500))
    description = Column(Text)

    is_verified = Column(Boolean, default=False)
    verified_by = Column(String(100))
    verified_time = Column(DateTime)
    verified_result = Column(String(50))

    violation_id = Column(Integer, ForeignKey("violation_records.id"), index=True)

    created_at = Column(DateTime, server_default=func.now())


class BlacklistLog(Base):
    __tablename__ = "blacklist_logs"

    id = Column(Integer, primary_key=True, index=True)

    site_id = Column(Integer, ForeignKey("sites.id"), nullable=False, index=True)
    action = Column(String(20), nullable=False)

    reason = Column(Text)
    operator = Column(String(100))
    expire_date = Column(Date)

    created_at = Column(DateTime, server_default=func.now())
