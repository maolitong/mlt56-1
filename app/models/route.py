from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, Date, Time, Enum, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class RouteStatus(str, enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    INACTIVE = "inactive"


class AssignmentStatus(str, enum.Enum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class CheckInType(str, enum.Enum):
    ARRIVAL = "arrival"
    DEPARTURE = "departure"
    CHECKPOINT = "checkpoint"


class AdHocPriority(str, enum.Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class Route(Base):
    __tablename__ = "routes"

    id = Column(Integer, primary_key=True, index=True)
    route_code = Column(String(50), unique=True, index=True, nullable=False)
    route_name = Column(String(200), nullable=False)
    route_type = Column(String(50), default="fixed")

    district = Column(String(100), index=True)
    estimated_duration_minutes = Column(Integer)
    estimated_distance_km = Column(Float)

    start_time = Column(Time)
    end_time = Column(Time)

    status = Column(Enum(RouteStatus), default=RouteStatus.ACTIVE)
    description = Column(Text)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    site_orders = relationship("RouteSiteOrder", back_populates="route", cascade="all, delete-orphan", order_by="RouteSiteOrder.order_index")


class RouteSiteOrder(Base):
    __tablename__ = "route_site_orders"

    id = Column(Integer, primary_key=True, index=True)
    route_id = Column(Integer, ForeignKey("routes.id"), nullable=False, index=True)
    site_id = Column(Integer, ForeignKey("sites.id"), nullable=False, index=True)
    order_index = Column(Integer, nullable=False)

    estimated_arrival_time = Column(Time)
    expected_weight_kg = Column(Float)

    route = relationship("Route", back_populates="site_orders")


class RouteAssignment(Base):
    __tablename__ = "route_assignments"

    id = Column(Integer, primary_key=True, index=True)
    assignment_date = Column(Date, nullable=False, index=True)
    shift = Column(String(50), default="morning")

    route_id = Column(Integer, ForeignKey("routes.id"), index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=False, index=True)
    co_driver_id = Column(Integer, ForeignKey("drivers.id"))

    planned_start_time = Column(DateTime)
    planned_end_time = Column(DateTime)
    actual_start_time = Column(DateTime)
    actual_end_time = Column(DateTime)

    status = Column(Enum(AssignmentStatus), default=AssignmentStatus.SCHEDULED, index=True)
    remark = Column(Text)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class AdHocTask(Base):
    __tablename__ = "ad_hoc_tasks"

    id = Column(Integer, primary_key=True, index=True)
    task_code = Column(String(50), unique=True, index=True)
    task_type = Column(String(50), default="collection")

    site_id = Column(Integer, ForeignKey("sites.id"), nullable=False, index=True)
    assignment_id = Column(Integer, ForeignKey("route_assignments.id"), index=True)

    priority = Column(Enum(AdHocPriority), default=AdHocPriority.NORMAL)
    requested_by = Column(String(100))
    request_time = Column(DateTime, server_default=func.now())

    scheduled_time = Column(DateTime)
    completed_time = Column(DateTime)

    status = Column(String(50), default="pending", index=True)
    description = Column(Text)

    estimated_weight_kg = Column(Float)
    actual_weight_kg = Column(Float)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class GpsTrackPoint(Base):
    __tablename__ = "gps_track_points"

    id = Column(Integer, primary_key=True, index=True)
    assignment_id = Column(Integer, ForeignKey("route_assignments.id"), index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False, index=True)

    timestamp = Column(DateTime, nullable=False, index=True)
    longitude = Column(Float, nullable=False)
    latitude = Column(Float, nullable=False)

    speed_kmh = Column(Float)
    heading = Column(Float)

    created_at = Column(DateTime, server_default=func.now())


class CheckInRecord(Base):
    __tablename__ = "check_in_records"

    id = Column(Integer, primary_key=True, index=True)
    assignment_id = Column(Integer, ForeignKey("route_assignments.id"), nullable=False, index=True)
    site_id = Column(Integer, ForeignKey("sites.id"), nullable=False, index=True)

    check_in_type = Column(Enum(CheckInType), default=CheckInType.ARRIVAL)
    check_in_time = Column(DateTime, nullable=False)

    longitude = Column(Float)
    latitude = Column(Float)
    accuracy_meters = Column(Float)

    photo_url = Column(String(500))
    remark = Column(Text)

    created_at = Column(DateTime, server_default=func.now())
