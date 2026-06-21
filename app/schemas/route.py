from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, date, time
import enum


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


class RouteSiteOrderBase(BaseModel):
    site_id: int
    order_index: int
    estimated_arrival_time: Optional[time] = None
    expected_weight_kg: Optional[float] = None


class RouteSiteOrderCreate(RouteSiteOrderBase):
    pass


class RouteSiteOrderResponse(RouteSiteOrderBase):
    id: int

    class Config:
        from_attributes = True


class RouteBase(BaseModel):
    route_code: str = Field(..., max_length=50)
    route_name: str = Field(..., max_length=200)
    route_type: Optional[str] = "fixed"
    district: Optional[str] = Field(None, max_length=100)
    estimated_duration_minutes: Optional[int] = None
    estimated_distance_km: Optional[float] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    status: Optional[RouteStatus] = RouteStatus.ACTIVE
    description: Optional[str] = None


class RouteCreate(RouteBase):
    site_orders: List[RouteSiteOrderCreate] = []


class RouteUpdate(BaseModel):
    route_name: Optional[str] = None
    route_type: Optional[str] = None
    district: Optional[str] = None
    estimated_duration_minutes: Optional[int] = None
    estimated_distance_km: Optional[float] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    status: Optional[RouteStatus] = None
    description: Optional[str] = None


class RouteResponse(RouteBase):
    id: int
    site_orders: List[RouteSiteOrderResponse] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RouteAssignmentBase(BaseModel):
    assignment_date: date
    shift: Optional[str] = "morning"
    route_id: Optional[int] = None
    vehicle_id: int
    driver_id: int
    co_driver_id: Optional[int] = None
    planned_start_time: Optional[datetime] = None
    planned_end_time: Optional[datetime] = None
    status: Optional[AssignmentStatus] = AssignmentStatus.SCHEDULED
    remark: Optional[str] = None


class AssignmentCreate(RouteAssignmentBase):
    pass


class AssignmentUpdate(BaseModel):
    shift: Optional[str] = None
    vehicle_id: Optional[int] = None
    driver_id: Optional[int] = None
    co_driver_id: Optional[int] = None
    planned_start_time: Optional[datetime] = None
    planned_end_time: Optional[datetime] = None
    actual_start_time: Optional[datetime] = None
    actual_end_time: Optional[datetime] = None
    status: Optional[AssignmentStatus] = None
    remark: Optional[str] = None


class AssignmentResponse(RouteAssignmentBase):
    id: int
    actual_start_time: Optional[datetime] = None
    actual_end_time: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AdHocTaskBase(BaseModel):
    task_type: Optional[str] = "collection"
    site_id: int
    assignment_id: Optional[int] = None
    priority: Optional[AdHocPriority] = AdHocPriority.NORMAL
    requested_by: Optional[str] = Field(None, max_length=100)
    scheduled_time: Optional[datetime] = None
    description: Optional[str] = None
    estimated_weight_kg: Optional[float] = None


class AdHocTaskCreate(AdHocTaskBase):
    pass


class AdHocTaskUpdate(BaseModel):
    assignment_id: Optional[int] = None
    priority: Optional[AdHocPriority] = None
    scheduled_time: Optional[datetime] = None
    completed_time: Optional[datetime] = None
    status: Optional[str] = None
    description: Optional[str] = None
    actual_weight_kg: Optional[float] = None


class AdHocTaskResponse(AdHocTaskBase):
    id: int
    task_code: Optional[str] = None
    request_time: datetime
    completed_time: Optional[datetime] = None
    status: str
    actual_weight_kg: Optional[float] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class GpsTrackPointBase(BaseModel):
    assignment_id: Optional[int] = None
    vehicle_id: int
    timestamp: datetime
    longitude: float
    latitude: float
    speed_kmh: Optional[float] = None
    heading: Optional[float] = None


class GpsTrackPointCreate(GpsTrackPointBase):
    pass


class GpsTrackPointResponse(GpsTrackPointBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class CheckInRecordBase(BaseModel):
    assignment_id: int
    site_id: int
    check_in_type: Optional[CheckInType] = CheckInType.ARRIVAL
    check_in_time: datetime
    longitude: Optional[float] = None
    latitude: Optional[float] = None
    accuracy_meters: Optional[float] = None
    photo_url: Optional[str] = Field(None, max_length=500)
    remark: Optional[str] = None


class CheckInRecordCreate(CheckInRecordBase):
    pass


class CheckInRecordResponse(CheckInRecordBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
