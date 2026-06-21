from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date, datetime
import uuid

from app.database import get_db
from app.config import settings
from app.models.weighing import WeighingRecord, WeighingPair, WeighingDirection, WeighingStatus
from app.models.vehicle import Vehicle
from app.models.site import Site
from app.schemas.weighing import (
    WeighingRecordCreate, WeighingRecordResponse,
    WeighingPairResponse, WeightReviewRequest,
)
from app.services.idempotency import generate_weighing_no

router = APIRouter(prefix="/weighings", tags=["称重事件"])


def _check_overload(vehicle: Vehicle, net_weight_kg: float) -> tuple:
    """检查是否超载"""
    if not vehicle.load_capacity_kg or net_weight_kg <= 0:
        return False, 0.0

    ratio = net_weight_kg / vehicle.load_capacity_kg
    is_overloaded = ratio > settings.VEHICLE_LOAD_WARNING_RATIO
    return is_overloaded, round(ratio, 4)


def _check_abnormal_weight(net_weight_kg: float, site: Optional[Site]) -> tuple:
    """检查是否异常重量（过于偏离预期）"""
    if site and site.daily_expected_weight_kg:
        expected = site.daily_expected_weight_kg
        if net_weight_kg > expected * 3 or net_weight_kg < expected * 0.1:
            return True, "重量偏离预期范围"
    if net_weight_kg < 0:
        return True, "净重为负"
    return False, None


@router.post("/records", response_model=WeighingRecordResponse, summary="创建称重记录(带幂等)")
def create_weighing_record(weighing: WeighingRecordCreate, db: Session = Depends(get_db)):
    existing = db.query(WeighingRecord).filter(
        WeighingRecord.idempotency_key == weighing.idempotency_key
    ).first()
    if existing:
        return existing

    db_vehicle = db.query(Vehicle).filter(Vehicle.id == weighing.vehicle_id).first()
    if not db_vehicle:
        raise HTTPException(status_code=404, detail="车辆不存在")

    db_site = None
    if weighing.site_id:
        db_site = db.query(Site).filter(Site.id == weighing.site_id).first()
        if not db_site:
            raise HTTPException(status_code=404, detail="站点不存在")

    weighing_no = generate_weighing_no()
    weigh_date = weighing.weigh_time.date()

    net_weight = weighing.net_weight_kg
    if net_weight is None and weighing.gross_weight_kg and weighing.tare_weight_kg:
        net_weight = weighing.gross_weight_kg - weighing.tare_weight_kg

    is_overloaded, overload_ratio = _check_overload(db_vehicle, net_weight or 0)
    is_abnormal, abnormal_reason = _check_abnormal_weight(net_weight or 0, db_site)

    status = WeighingStatus.COMPLETED
    if is_overloaded:
        status = WeighingStatus.OVERLOADED
    if is_abnormal:
        status = WeighingStatus.ABNORMAL

    db_record = WeighingRecord(
        **weighing.model_dump(exclude={"idempotency_key"}),
        weighing_no=weighing_no,
        idempotency_key=weighing.idempotency_key,
        weigh_date=weigh_date,
        net_weight_kg=net_weight,
        is_overloaded=is_overloaded,
        overload_ratio=overload_ratio,
        is_abnormal=is_abnormal,
        abnormal_reason=abnormal_reason,
        status=status,
    )

    db.add(db_record)
    db.commit()
    db.refresh(db_record)

    _try_pair_weighing(db, db_record)

    return db_record


def _try_pair_weighing(db: Session, record: WeighingRecord):
    """尝试配对进场-出场称重"""
    if record.direction != WeighingDirection.OUTBOUND:
        return

    inbound = db.query(WeighingRecord).filter(
        WeighingRecord.vehicle_id == record.vehicle_id,
        WeighingRecord.weigh_date == record.weigh_date,
        WeighingRecord.direction == WeighingDirection.INBOUND,
        WeighingRecord.id < record.id,
    ).order_by(WeighingRecord.id.desc()).first()

    if not inbound:
        return

    existing_pair = db.query(WeighingPair).filter(
        WeighingPair.inbound_record_id == inbound.id
    ).first()
    if existing_pair:
        return

    net_weight = (record.gross_weight_kg or 0) - (inbound.gross_weight_kg or 0)

    pair_no = f"P{record.weigh_date.strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"

    pair = WeighingPair(
        pair_no=pair_no,
        vehicle_id=record.vehicle_id,
        site_id=record.site_id or inbound.site_id,
        assignment_id=record.assignment_id or inbound.assignment_id,
        inbound_record_id=inbound.id,
        outbound_record_id=record.id,
        garbage_type=record.garbage_type,
        gross_weight_kg=record.gross_weight_kg,
        tare_weight_kg=inbound.gross_weight_kg,
        net_weight_kg=net_weight if net_weight > 0 else 0,
        weigh_date=record.weigh_date,
        in_time=inbound.weigh_time,
        out_time=record.weigh_time,
        status="completed",
    )
    db.add(pair)
    db.commit()


@router.get("/records", response_model=List[WeighingRecordResponse], summary="称重记录列表")
def list_weighing_records(
    vehicle_id: Optional[int] = Query(None, description="车辆ID"),
    site_id: Optional[int] = Query(None, description="站点ID"),
    direction: Optional[WeighingDirection] = Query(None, description="进/出场"),
    status: Optional[WeighingStatus] = Query(None, description="状态"),
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(WeighingRecord)
    if vehicle_id:
        query = query.filter(WeighingRecord.vehicle_id == vehicle_id)
    if site_id:
        query = query.filter(WeighingRecord.site_id == site_id)
    if direction:
        query = query.filter(WeighingRecord.direction == direction)
    if status:
        query = query.filter(WeighingRecord.status == status)
    if start_date:
        query = query.filter(WeighingRecord.weigh_date >= start_date)
    if end_date:
        query = query.filter(WeighingRecord.weigh_date <= end_date)
    return query.order_by(WeighingRecord.weigh_time.desc()).offset(skip).limit(limit).all()


@router.get("/records/{record_id}", response_model=WeighingRecordResponse, summary="称重记录详情")
def get_weighing_record(record_id: int, db: Session = Depends(get_db)):
    record = db.query(WeighingRecord).filter(WeighingRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="称重记录不存在")
    return record


@router.get("/records/idempotency/{key}", response_model=WeighingRecordResponse, summary="按幂等键查询")
def get_weighing_by_idempotency(key: str, db: Session = Depends(get_db)):
    record = db.query(WeighingRecord).filter(WeighingRecord.idempotency_key == key).first()
    if not record:
        raise HTTPException(status_code=404, detail="称重记录不存在")
    return record


@router.get("/pairs", response_model=List[WeighingPairResponse], summary="称重配对列表")
def list_weighing_pairs(
    vehicle_id: Optional[int] = Query(None, description="车辆ID"),
    site_id: Optional[int] = Query(None, description="站点ID"),
    is_billed: Optional[bool] = Query(None, description="是否已计费"),
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(WeighingPair)
    if vehicle_id:
        query = query.filter(WeighingPair.vehicle_id == vehicle_id)
    if site_id:
        query = query.filter(WeighingPair.site_id == site_id)
    if is_billed is not None:
        query = query.filter(WeighingPair.is_billed == is_billed)
    if start_date:
        query = query.filter(WeighingPair.weigh_date >= start_date)
    if end_date:
        query = query.filter(WeighingPair.weigh_date <= end_date)
    return query.order_by(WeighingPair.weigh_date.desc()).offset(skip).limit(limit).all()


@router.post("/review", summary="异常重量复核")
def review_abnormal_weight(request: WeightReviewRequest, db: Session = Depends(get_db)):
    record = db.query(WeighingRecord).filter(WeighingRecord.id == request.record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="称重记录不存在")

    if request.review_result == "normal":
        record.status = WeighingStatus.COMPLETED
        record.is_abnormal = False
        record.abnormal_reason = None
    elif request.review_result == "adjusted":
        if request.adjusted_weight_kg is not None:
            record.net_weight_kg = request.adjusted_weight_kg
        record.status = WeighingStatus.COMPLETED
        record.is_abnormal = False
        record.abnormal_reason = request.review_remark
    elif request.review_result == "cancelled":
        record.status = WeighingStatus.CANCELLED

    if request.review_remark:
        record.remark = (record.remark or "") + f"\n复核备注: {request.review_remark}"

    db.commit()
    db.refresh(record)

    return {"message": "复核完成", "record_id": record.id, "status": record.status}
