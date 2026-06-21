from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models.vehicle import Vehicle, Driver, VehicleMaintenance, VehicleType, VehicleStatus, DriverStatus
from app.schemas.vehicle import (
    VehicleCreate, VehicleUpdate, VehicleResponse,
    DriverCreate, DriverUpdate, DriverResponse,
    MaintenanceCreate, MaintenanceUpdate, MaintenanceResponse,
)

router = APIRouter(tags=["车辆与司机档案"])


vehicle_router = APIRouter(prefix="/vehicles", tags=["车辆档案"])
driver_router = APIRouter(prefix="/drivers", tags=["司机档案"])
maintenance_router = APIRouter(prefix="/maintenances", tags=["车辆维保"])

router.include_router(vehicle_router)
router.include_router(driver_router)
router.include_router(maintenance_router)


@vehicle_router.post("/", response_model=VehicleResponse, summary="创建车辆档案")
def create_vehicle(vehicle: VehicleCreate, db: Session = Depends(get_db)):
    db_vehicle = db.query(Vehicle).filter(Vehicle.plate_number == vehicle.plate_number).first()
    if db_vehicle:
        raise HTTPException(status_code=400, detail="车牌号已存在")

    db_vehicle = Vehicle(**vehicle.model_dump())
    db.add(db_vehicle)
    db.commit()
    db.refresh(db_vehicle)
    return db_vehicle


@vehicle_router.get("/", response_model=List[VehicleResponse], summary="车辆列表")
def list_vehicles(
    vehicle_type: Optional[VehicleType] = Query(None, description="车辆类型"),
    status: Optional[VehicleStatus] = Query(None, description="状态"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(Vehicle)
    if vehicle_type:
        query = query.filter(Vehicle.vehicle_type == vehicle_type)
    if status:
        query = query.filter(Vehicle.status == status)
    return query.offset(skip).limit(limit).all()


@vehicle_router.get("/{vehicle_id}", response_model=VehicleResponse, summary="车辆详情")
def get_vehicle(vehicle_id: int, db: Session = Depends(get_db)):
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail="车辆不存在")
    return vehicle


@vehicle_router.put("/{vehicle_id}", response_model=VehicleResponse, summary="更新车辆")
def update_vehicle(vehicle_id: int, vehicle_update: VehicleUpdate, db: Session = Depends(get_db)):
    db_vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not db_vehicle:
        raise HTTPException(status_code=404, detail="车辆不存在")

    update_data = vehicle_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_vehicle, key, value)

    db.commit()
    db.refresh(db_vehicle)
    return db_vehicle


@vehicle_router.delete("/{vehicle_id}", summary="删除车辆")
def delete_vehicle(vehicle_id: int, db: Session = Depends(get_db)):
    db_vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not db_vehicle:
        raise HTTPException(status_code=404, detail="车辆不存在")
    db.delete(db_vehicle)
    db.commit()
    return {"message": "删除成功"}


@driver_router.post("/", response_model=DriverResponse, summary="创建司机档案")
def create_driver(driver: DriverCreate, db: Session = Depends(get_db)):
    db_driver = db.query(Driver).filter(Driver.employee_no == driver.employee_no).first()
    if db_driver:
        raise HTTPException(status_code=400, detail="工号已存在")

    if driver.id_card:
        existing = db.query(Driver).filter(Driver.id_card == driver.id_card).first()
        if existing:
            raise HTTPException(status_code=400, detail="身份证号已存在")

    db_driver = Driver(**driver.model_dump())
    db.add(db_driver)
    db.commit()
    db.refresh(db_driver)
    return db_driver


@driver_router.get("/", response_model=List[DriverResponse], summary="司机列表")
def list_drivers(
    status: Optional[DriverStatus] = Query(None, description="状态"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(Driver)
    if status:
        query = query.filter(Driver.status == status)
    return query.offset(skip).limit(limit).all()


@driver_router.get("/{driver_id}", response_model=DriverResponse, summary="司机详情")
def get_driver(driver_id: int, db: Session = Depends(get_db)):
    driver = db.query(Driver).filter(Driver.id == driver_id).first()
    if not driver:
        raise HTTPException(status_code=404, detail="司机不存在")
    return driver


@driver_router.put("/{driver_id}", response_model=DriverResponse, summary="更新司机")
def update_driver(driver_id: int, driver_update: DriverUpdate, db: Session = Depends(get_db)):
    db_driver = db.query(Driver).filter(Driver.id == driver_id).first()
    if not db_driver:
        raise HTTPException(status_code=404, detail="司机不存在")

    update_data = driver_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_driver, key, value)

    db.commit()
    db.refresh(db_driver)
    return db_driver


@driver_router.delete("/{driver_id}", summary="删除司机")
def delete_driver(driver_id: int, db: Session = Depends(get_db)):
    db_driver = db.query(Driver).filter(Driver.id == driver_id).first()
    if not db_driver:
        raise HTTPException(status_code=404, detail="司机不存在")
    db.delete(db_driver)
    db.commit()
    return {"message": "删除成功"}


@maintenance_router.post("/", response_model=MaintenanceResponse, summary="创建维保记录")
def create_maintenance(maintenance: MaintenanceCreate, db: Session = Depends(get_db)):
    db_vehicle = db.query(Vehicle).filter(Vehicle.id == maintenance.vehicle_id).first()
    if not db_vehicle:
        raise HTTPException(status_code=404, detail="车辆不存在")

    db_maintenance = VehicleMaintenance(**maintenance.model_dump())
    db.add(db_maintenance)
    db.commit()
    db.refresh(db_maintenance)
    return db_maintenance


@maintenance_router.get("/", response_model=List[MaintenanceResponse], summary="维保记录列表")
def list_maintenances(
    vehicle_id: Optional[int] = Query(None, description="车辆ID"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(VehicleMaintenance)
    if vehicle_id:
        query = query.filter(VehicleMaintenance.vehicle_id == vehicle_id)
    return query.order_by(VehicleMaintenance.maintenance_date.desc()).offset(skip).limit(limit).all()


@maintenance_router.get("/{maintenance_id}", response_model=MaintenanceResponse, summary="维保详情")
def get_maintenance(maintenance_id: int, db: Session = Depends(get_db)):
    maintenance = db.query(VehicleMaintenance).filter(VehicleMaintenance.id == maintenance_id).first()
    if not maintenance:
        raise HTTPException(status_code=404, detail="维保记录不存在")
    return maintenance


@maintenance_router.put("/{maintenance_id}", response_model=MaintenanceResponse, summary="更新维保记录")
def update_maintenance(maintenance_id: int, maintenance_update: MaintenanceUpdate, db: Session = Depends(get_db)):
    db_maintenance = db.query(VehicleMaintenance).filter(VehicleMaintenance.id == maintenance_id).first()
    if not db_maintenance:
        raise HTTPException(status_code=404, detail="维保记录不存在")

    update_data = maintenance_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_maintenance, key, value)

    db.commit()
    db.refresh(db_maintenance)
    return db_maintenance
