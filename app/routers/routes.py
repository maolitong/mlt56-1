from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date
import uuid

from app.database import get_db
from app.models.route import (
    Route, RouteSiteOrder, RouteAssignment, AdHocTask,
    GpsTrackPoint, CheckInRecord, RouteStatus, AssignmentStatus, AdHocPriority
)
from app.models.site import Site
from app.models.vehicle import Vehicle, Driver
from app.schemas.route import (
    RouteCreate, RouteUpdate, RouteResponse,
    AssignmentCreate, AssignmentUpdate, AssignmentResponse,
    AdHocTaskCreate, AdHocTaskUpdate, AdHocTaskResponse,
    GpsTrackPointCreate, GpsTrackPointResponse,
    CheckInRecordCreate, CheckInRecordResponse,
)

router = APIRouter(tags=["排班路线"])

route_router = APIRouter(prefix="/routes", tags=["线路管理"])
assignment_router = APIRouter(prefix="/assignments", tags=["排班任务"])
adhoc_router = APIRouter(prefix="/adhoc-tasks", tags=["临时加单"])
gps_router = APIRouter(prefix="/gps-tracks", tags=["GPS轨迹"])
checkin_router = APIRouter(prefix="/checkins", tags=["到点打卡"])

router.include_router(route_router)
router.include_router(assignment_router)
router.include_router(adhoc_router)
router.include_router(gps_router)
router.include_router(checkin_router)


@route_router.post("/", response_model=RouteResponse, summary="创建固定线路")
def create_route(route: RouteCreate, db: Session = Depends(get_db)):
    db_route = db.query(Route).filter(Route.route_code == route.route_code).first()
    if db_route:
        raise HTTPException(status_code=400, detail="线路编码已存在")

    route_data = route.model_dump(exclude={"site_orders"})
    db_route = Route(**route_data)

    for order_data in route.site_orders:
        site_order = RouteSiteOrder(**order_data.model_dump())
        db_route.site_orders.append(site_order)

    db.add(db_route)
    db.commit()
    db.refresh(db_route)
    return db_route


@route_router.get("/", response_model=List[RouteResponse], summary="线路列表")
def list_routes(
    district: Optional[str] = Query(None, description="行政区"),
    status: Optional[RouteStatus] = Query(None, description="状态"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(Route)
    if district:
        query = query.filter(Route.district == district)
    if status:
        query = query.filter(Route.status == status)
    return query.offset(skip).limit(limit).all()


@route_router.get("/{route_id}", response_model=RouteResponse, summary="线路详情")
def get_route(route_id: int, db: Session = Depends(get_db)):
    route = db.query(Route).filter(Route.id == route_id).first()
    if not route:
        raise HTTPException(status_code=404, detail="线路不存在")
    return route


@route_router.put("/{route_id}", response_model=RouteResponse, summary="更新线路")
def update_route(route_id: int, route_update: RouteUpdate, db: Session = Depends(get_db)):
    db_route = db.query(Route).filter(Route.id == route_id).first()
    if not db_route:
        raise HTTPException(status_code=404, detail="线路不存在")

    update_data = route_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_route, key, value)

    db.commit()
    db.refresh(db_route)
    return db_route


@route_router.delete("/{route_id}", summary="删除线路")
def delete_route(route_id: int, db: Session = Depends(get_db)):
    db_route = db.query(Route).filter(Route.id == route_id).first()
    if not db_route:
        raise HTTPException(status_code=404, detail="线路不存在")
    db.delete(db_route)
    db.commit()
    return {"message": "删除成功"}


@assignment_router.post("/", response_model=AssignmentResponse, summary="创建排班任务")
def create_assignment(assignment: AssignmentCreate, db: Session = Depends(get_db)):
    db_vehicle = db.query(Vehicle).filter(Vehicle.id == assignment.vehicle_id).first()
    if not db_vehicle:
        raise HTTPException(status_code=404, detail="车辆不存在")

    db_driver = db.query(Driver).filter(Driver.id == assignment.driver_id).first()
    if not db_driver:
        raise HTTPException(status_code=404, detail="司机不存在")

    if assignment.route_id:
        db_route = db.query(Route).filter(Route.id == assignment.route_id).first()
        if not db_route:
            raise HTTPException(status_code=404, detail="线路不存在")

    db_assignment = RouteAssignment(**assignment.model_dump())
    db.add(db_assignment)
    db.commit()
    db.refresh(db_assignment)
    return db_assignment


@assignment_router.get("/", response_model=List[AssignmentResponse], summary="排班列表")
def list_assignments(
    assignment_date: Optional[date] = Query(None, description="排班日期"),
    vehicle_id: Optional[int] = Query(None, description="车辆ID"),
    driver_id: Optional[int] = Query(None, description="司机ID"),
    status: Optional[AssignmentStatus] = Query(None, description="状态"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(RouteAssignment)
    if assignment_date:
        query = query.filter(RouteAssignment.assignment_date == assignment_date)
    if vehicle_id:
        query = query.filter(RouteAssignment.vehicle_id == vehicle_id)
    if driver_id:
        query = query.filter(RouteAssignment.driver_id == driver_id)
    if status:
        query = query.filter(RouteAssignment.status == status)
    return query.order_by(RouteAssignment.assignment_date.desc()).offset(skip).limit(limit).all()


@assignment_router.get("/{assignment_id}", response_model=AssignmentResponse, summary="排班详情")
def get_assignment(assignment_id: int, db: Session = Depends(get_db)):
    assignment = db.query(RouteAssignment).filter(RouteAssignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="排班任务不存在")
    return assignment


@assignment_router.put("/{assignment_id}", response_model=AssignmentResponse, summary="更新排班")
def update_assignment(assignment_id: int, assignment_update: AssignmentUpdate, db: Session = Depends(get_db)):
    db_assignment = db.query(RouteAssignment).filter(RouteAssignment.id == assignment_id).first()
    if not db_assignment:
        raise HTTPException(status_code=404, detail="排班任务不存在")

    update_data = assignment_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_assignment, key, value)

    db.commit()
    db.refresh(db_assignment)
    return db_assignment


@assignment_router.post("/{assignment_id}/start", response_model=AssignmentResponse, summary="开始任务")
def start_assignment(assignment_id: int, db: Session = Depends(get_db)):
    db_assignment = db.query(RouteAssignment).filter(RouteAssignment.id == assignment_id).first()
    if not db_assignment:
        raise HTTPException(status_code=404, detail="排班任务不存在")
    if db_assignment.status != AssignmentStatus.SCHEDULED:
        raise HTTPException(status_code=400, detail="任务状态不允许开始")

    from datetime import datetime
    db_assignment.actual_start_time = datetime.now()
    db_assignment.status = AssignmentStatus.IN_PROGRESS
    db.commit()
    db.refresh(db_assignment)
    return db_assignment


@assignment_router.post("/{assignment_id}/complete", response_model=AssignmentResponse, summary="完成任务")
def complete_assignment(assignment_id: int, db: Session = Depends(get_db)):
    db_assignment = db.query(RouteAssignment).filter(RouteAssignment.id == assignment_id).first()
    if not db_assignment:
        raise HTTPException(status_code=404, detail="排班任务不存在")

    from datetime import datetime
    db_assignment.actual_end_time = datetime.now()
    db_assignment.status = AssignmentStatus.COMPLETED
    db.commit()
    db.refresh(db_assignment)
    return db_assignment


@adhoc_router.post("/", response_model=AdHocTaskResponse, summary="创建临时加单")
def create_adhoc_task(task: AdHocTaskCreate, db: Session = Depends(get_db)):
    db_site = db.query(Site).filter(Site.id == task.site_id).first()
    if not db_site:
        raise HTTPException(status_code=404, detail="站点不存在")

    task_code = f"ADHOC-{uuid.uuid4().hex[:8].upper()}"
    db_task = AdHocTask(**task.model_dump(), task_code=task_code)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


@adhoc_router.get("/", response_model=List[AdHocTaskResponse], summary="临时加单列表")
def list_adhoc_tasks(
    site_id: Optional[int] = Query(None, description="站点ID"),
    status: Optional[str] = Query(None, description="状态"),
    priority: Optional[AdHocPriority] = Query(None, description="优先级"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(AdHocTask)
    if site_id:
        query = query.filter(AdHocTask.site_id == site_id)
    if status:
        query = query.filter(AdHocTask.status == status)
    if priority:
        query = query.filter(AdHocTask.priority == priority)
    return query.order_by(AdHocTask.created_at.desc()).offset(skip).limit(limit).all()


@adhoc_router.get("/{task_id}", response_model=AdHocTaskResponse, summary="临时加单详情")
def get_adhoc_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(AdHocTask).filter(AdHocTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="临时加单不存在")
    return task


@adhoc_router.put("/{task_id}", response_model=AdHocTaskResponse, summary="更新临时加单")
def update_adhoc_task(task_id: int, task_update: AdHocTaskUpdate, db: Session = Depends(get_db)):
    db_task = db.query(AdHocTask).filter(AdHocTask.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="临时加单不存在")

    update_data = task_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_task, key, value)

    db.commit()
    db.refresh(db_task)
    return db_task


@gps_router.post("/", response_model=GpsTrackPointResponse, summary="上报GPS轨迹点")
def create_gps_track_point(point: GpsTrackPointCreate, db: Session = Depends(get_db)):
    db_point = GpsTrackPoint(**point.model_dump())
    db.add(db_point)
    db.commit()
    db.refresh(db_point)
    return db_point


@gps_router.get("/", response_model=List[GpsTrackPointResponse], summary="GPS轨迹列表")
def list_gps_track_points(
    assignment_id: Optional[int] = Query(None, description="排班任务ID"),
    vehicle_id: Optional[int] = Query(None, description="车辆ID"),
    start_time: Optional[date] = Query(None, description="开始日期"),
    end_time: Optional[date] = Query(None, description="结束日期"),
    skip: int = 0,
    limit: int = 500,
    db: Session = Depends(get_db),
):
    query = db.query(GpsTrackPoint)
    if assignment_id:
        query = query.filter(GpsTrackPoint.assignment_id == assignment_id)
    if vehicle_id:
        query = query.filter(GpsTrackPoint.vehicle_id == vehicle_id)
    if start_time:
        query = query.filter(GpsTrackPoint.timestamp >= start_time)
    if end_time:
        query = query.filter(GpsTrackPoint.timestamp <= end_time)
    return query.order_by(GpsTrackPoint.timestamp).offset(skip).limit(limit).all()


@checkin_router.post("/", response_model=CheckInRecordResponse, summary="到点打卡")
def create_check_in(check_in: CheckInRecordCreate, db: Session = Depends(get_db)):
    db_assignment = db.query(RouteAssignment).filter(RouteAssignment.id == check_in.assignment_id).first()
    if not db_assignment:
        raise HTTPException(status_code=404, detail="排班任务不存在")

    db_site = db.query(Site).filter(Site.id == check_in.site_id).first()
    if not db_site:
        raise HTTPException(status_code=404, detail="站点不存在")

    db_check_in = CheckInRecord(**check_in.model_dump())
    db.add(db_check_in)
    db.commit()
    db.refresh(db_check_in)
    return db_check_in


@checkin_router.get("/", response_model=List[CheckInRecordResponse], summary="打卡记录列表")
def list_check_ins(
    assignment_id: Optional[int] = Query(None, description="排班任务ID"),
    site_id: Optional[int] = Query(None, description="站点ID"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(CheckInRecord)
    if assignment_id:
        query = query.filter(CheckInRecord.assignment_id == assignment_id)
    if site_id:
        query = query.filter(CheckInRecord.site_id == site_id)
    return query.order_by(CheckInRecord.check_in_time.desc()).offset(skip).limit(limit).all()
