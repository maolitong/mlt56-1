from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, date
import enum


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


class VehicleBase(BaseModel):
    plate_number: str = Field(..., max_length=50)
    vehicle_type: VehicleType
    brand_model: Optional[str] = Field(None, max_length=200)
    load_capacity_kg: float
    tare_weight_kg: Optional[float] = None
    purchase_date: Optional[date] = None
    mileage_km: Optional[float] = 0
    last_maintenance_date: Optional[date] = None
    next_maintenance_date: Optional[date] = None
    status: Optional[VehicleStatus] = VehicleStatus.OPERATIONAL
    gps_device_id: Optional[str] = Field(None, max_length=100)
    remark: Optional[str] = None


class VehicleCreate(VehicleBase):
    pass


class VehicleUpdate(BaseModel):
    vehicle_type: Optional[VehicleType] = None
    brand_model: Optional[str] = None
    load_capacity_kg: Optional[float] = None
    tare_weight_kg: Optional[float] = None
    purchase_date: Optional[date] = None
    mileage_km: Optional[float] = None
    last_maintenance_date: Optional[date] = None
    next_maintenance_date: Optional[date] = None
    status: Optional[VehicleStatus] = None
    gps_device_id: Optional[str] = None
    remark: Optional[str] = None


class VehicleResponse(VehicleBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DriverBase(BaseModel):
    employee_no: str = Field(..., max_length=50)
    name: str = Field(..., max_length=100)
    gender: Optional[str] = Field(None, max_length=10)
    id_card: Optional[str] = Field(None, max_length=50)
    phone: Optional[str] = Field(None, max_length=50)
    license_type: Optional[str] = Field(None, max_length=50)
    license_no: Optional[str] = Field(None, max_length=50)
    license_expiry: Optional[date] = None
    hire_date: Optional[date] = None
    daily_max_hours: Optional[float] = 10.0
    status: Optional[DriverStatus] = DriverStatus.ACTIVE
    remark: Optional[str] = None


class DriverCreate(DriverBase):
    pass


class DriverUpdate(BaseModel):
    name: Optional[str] = None
    gender: Optional[str] = None
    phone: Optional[str] = None
    license_type: Optional[str] = None
    license_no: Optional[str] = None
    license_expiry: Optional[date] = None
    daily_max_hours: Optional[float] = None
    status: Optional[DriverStatus] = None
    remark: Optional[str] = None


class DriverResponse(DriverBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MaintenanceBase(BaseModel):
    vehicle_id: int
    maintenance_type: MaintenanceType
    maintenance_date: date
    end_date: Optional[date] = None
    mileage_km: Optional[float] = None
    cost: Optional[float] = None
    description: Optional[str] = None
    workshop: Optional[str] = Field(None, max_length=200)
    items: Optional[str] = None
    status: Optional[str] = "scheduled"


class MaintenanceCreate(MaintenanceBase):
    pass


class MaintenanceUpdate(BaseModel):
    maintenance_type: Optional[MaintenanceType] = None
    maintenance_date: Optional[date] = None
    end_date: Optional[date] = None
    mileage_km: Optional[float] = None
    cost: Optional[float] = None
    description: Optional[str] = None
    workshop: Optional[str] = None
    items: Optional[str] = None
    status: Optional[str] = None


class MaintenanceResponse(MaintenanceBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
