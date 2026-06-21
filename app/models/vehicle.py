from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, Date, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


class VehicleType(str, enum.Enum):
    COMPACTOR = "compactor"
    DUMP_TRUCK = "dump_truck"
    KITCHEN_TRUCK = "kitchen_truck"
    SWEEPER = "sweeper"
    SPRINKLER = "sprinkler"


class VehicleStatus(str, enum.Enum):
    OPERATIONAL = "operational"
    MAINTENANCE = "maintenance"
    REPAIR = "repair"
    DECOMMISSIONED = "decommissioned"


class DriverStatus(str, enum.Enum):
    ACTIVE = "active"
    ON_LEAVE = "on_leave"
    SUSPENDED = "suspended"
    RESIGNED = "resigned"


class MaintenanceType(str, enum.Enum):
    ROUTINE = "routine"
    REPAIR = "repair"
    INSPECTION = "inspection"
    OVERHAUL = "overhaul"


class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)
    plate_number = Column(String(50), unique=True, index=True, nullable=False)
    vehicle_type = Column(Enum(VehicleType), nullable=False, index=True)
    brand_model = Column(String(200))

    load_capacity_kg = Column(Float, nullable=False)
    tare_weight_kg = Column(Float)

    purchase_date = Column(Date)
    mileage_km = Column(Float, default=0)
    last_maintenance_date = Column(Date)
    next_maintenance_date = Column(Date)

    status = Column(Enum(VehicleStatus), default=VehicleStatus.OPERATIONAL, index=True)
    gps_device_id = Column(String(100))

    remark = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    maintenances = relationship("VehicleMaintenance", back_populates="vehicle", cascade="all, delete-orphan")


class Driver(Base):
    __tablename__ = "drivers"

    id = Column(Integer, primary_key=True, index=True)
    employee_no = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(100), nullable=False)
    gender = Column(String(10))
    id_card = Column(String(50), unique=True, index=True)
    phone = Column(String(50))

    license_type = Column(String(50))
    license_no = Column(String(50))
    license_expiry = Column(Date)

    hire_date = Column(Date)
    daily_max_hours = Column(Float, default=10.0)
    status = Column(Enum(DriverStatus), default=DriverStatus.ACTIVE, index=True)

    remark = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class VehicleMaintenance(Base):
    __tablename__ = "vehicle_maintenances"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False, index=True)
    maintenance_type = Column(Enum(MaintenanceType), nullable=False)
    maintenance_date = Column(Date, nullable=False, index=True)
    end_date = Column(Date)

    mileage_km = Column(Float)
    cost = Column(Float)
    description = Column(Text)
    workshop = Column(String(200))
    items = Column(Text)

    status = Column(String(50), default="completed")

    created_at = Column(DateTime, server_default=func.now())

    vehicle = relationship("Vehicle", back_populates="maintenances")
