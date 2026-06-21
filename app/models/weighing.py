from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, Date, Enum, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class WeighingDirection(str, enum.Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class WeighingStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    OVERLOADED = "overloaded"
    ABNORMAL = "abnormal"
    CANCELLED = "cancelled"


class WeighingRecord(Base):
    __tablename__ = "weighing_records"

    id = Column(Integer, primary_key=True, index=True)

    weighing_no = Column(String(50), unique=True, index=True, nullable=False)

    idempotency_key = Column(String(100), unique=True, index=True, nullable=False)

    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), index=True)
    site_id = Column(Integer, ForeignKey("sites.id"), index=True)
    assignment_id = Column(Integer, ForeignKey("route_assignments.id"), index=True)

    garbage_type = Column(String(50), nullable=False, index=True)
    direction = Column(Enum(WeighingDirection), nullable=False, index=True)

    gross_weight_kg = Column(Float)
    tare_weight_kg = Column(Float)
    net_weight_kg = Column(Float, index=True)

    weighbridge_id = Column(String(50))
    weigh_time = Column(DateTime, nullable=False, index=True)
    weigh_date = Column(Date, nullable=False, index=True)

    operator = Column(String(100))
    status = Column(Enum(WeighingStatus), default=WeighingStatus.COMPLETED, index=True)

    is_overloaded = Column(Boolean, default=False)
    overload_ratio = Column(Float)

    is_abnormal = Column(Boolean, default=False)
    abnormal_reason = Column(Text)

    photo_in_url = Column(String(500))
    photo_out_url = Column(String(500))

    remark = Column(Text)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("idx_vehicle_date_direction", "vehicle_id", "weigh_date", "direction"),
    )


class WeighingPair(Base):
    __tablename__ = "weighing_pairs"

    id = Column(Integer, primary_key=True, index=True)

    pair_no = Column(String(50), unique=True, index=True, nullable=False)

    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False, index=True)
    site_id = Column(Integer, ForeignKey("sites.id"), index=True)
    assignment_id = Column(Integer, ForeignKey("route_assignments.id"), index=True)

    inbound_record_id = Column(Integer, ForeignKey("weighing_records.id"), index=True)
    outbound_record_id = Column(Integer, ForeignKey("weighing_records.id"), index=True)

    garbage_type = Column(String(50), index=True)

    gross_weight_kg = Column(Float)
    tare_weight_kg = Column(Float)
    net_weight_kg = Column(Float, index=True)

    weigh_date = Column(Date, nullable=False, index=True)
    in_time = Column(DateTime)
    out_time = Column(DateTime)

    status = Column(String(50), default="completed", index=True)

    is_billed = Column(Boolean, default=False, index=True)
    billing_id = Column(Integer, index=True)

    created_at = Column(DateTime, server_default=func.now())
