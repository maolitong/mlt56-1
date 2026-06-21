from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, date
import uuid

from app.database import get_db
from app.models.violation import (
    ViolationRecord, MixedWasteDetection, BlacklistLog,
    ViolationType, ViolationStatus,
)
from app.models.site import Site, SiteStatus
from app.schemas.violation import (
    ViolationRecordCreate, ViolationRecordUpdate, ViolationRecordResponse,
    MixedWasteDetectionCreate, MixedWasteDetectionResponse,
)

router = APIRouter(tags=["违规风控"])

violation_router = APIRouter(prefix="/violations", tags=["违规记录"])
mixed_waste_router = APIRouter(prefix="/mixed-waste", tags=["混投识别"])
blacklist_router = APIRouter(prefix="/blacklist", tags=["黑名单管理"])

router.include_router(violation_router)
router.include_router(mixed_waste_router)
router.include_router(blacklist_router)


@violation_router.post("/", response_model=ViolationRecordResponse, summary="创建违规记录")
def create_violation(violation: ViolationRecordCreate, db: Session = Depends(get_db)):
    violation_no = f"V{datetime.now().strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"

    db_violation = ViolationRecord(
        **violation.model_dump(),
        violation_no=violation_no,
    )
    db.add(db_violation)
    db.commit()
    db.refresh(db_violation)
    return db_violation


@violation_router.get("/", response_model=List[ViolationRecordResponse], summary="违规记录列表")
def list_violations(
    violation_type: Optional[ViolationType] = Query(None, description="违规类型"),
    status: Optional[ViolationStatus] = Query(None, description="状态"),
    site_id: Optional[int] = Query(None, description="站点ID"),
    vehicle_id: Optional[int] = Query(None, description="车辆ID"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(ViolationRecord)
    if violation_type:
        query = query.filter(ViolationRecord.violation_type == violation_type)
    if status:
        query = query.filter(ViolationRecord.status == status)
    if site_id:
        query = query.filter(ViolationRecord.site_id == site_id)
    if vehicle_id:
        query = query.filter(ViolationRecord.vehicle_id == vehicle_id)
    return query.order_by(ViolationRecord.created_at.desc()).offset(skip).limit(limit).all()


@violation_router.get("/{violation_id}", response_model=ViolationRecordResponse, summary="违规详情")
def get_violation(violation_id: int, db: Session = Depends(get_db)):
    violation = db.query(ViolationRecord).filter(ViolationRecord.id == violation_id).first()
    if not violation:
        raise HTTPException(status_code=404, detail="违规记录不存在")
    return violation


@violation_router.put("/{violation_id}", response_model=ViolationRecordResponse, summary="处理违规")
def update_violation(
    violation_id: int,
    violation_update: ViolationRecordUpdate,
    db: Session = Depends(get_db),
):
    db_violation = db.query(ViolationRecord).filter(ViolationRecord.id == violation_id).first()
    if not db_violation:
        raise HTTPException(status_code=404, detail="违规记录不存在")

    update_data = violation_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_violation, key, value)

    if "status" in update_data and update_data["status"] in [
        ViolationStatus.CONFIRMED, ViolationStatus.RESOLVED, ViolationStatus.DISMISSED
    ]:
        db_violation.handle_time = datetime.now()

    db.commit()
    db.refresh(db_violation)
    return db_violation


@mixed_waste_router.post("/", response_model=MixedWasteDetectionResponse, summary="上报混投识别(占位)")
def create_mixed_waste_detection(detection: MixedWasteDetectionCreate, db: Session = Depends(get_db)):
    detection_no = f"MW{datetime.now().strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"

    db_detection = MixedWasteDetection(
        **detection.model_dump(),
        detection_no=detection_no,
    )
    db.add(db_detection)
    db.commit()
    db.refresh(db_detection)
    return db_detection


@mixed_waste_router.get("/", response_model=List[MixedWasteDetectionResponse], summary="混投识别记录列表")
def list_mixed_waste_detections(
    site_id: Optional[int] = Query(None, description="站点ID"),
    is_verified: Optional[bool] = Query(None, description="是否已核实"),
    severity: Optional[str] = Query(None, description="严重程度"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(MixedWasteDetection)
    if site_id:
        query = query.filter(MixedWasteDetection.site_id == site_id)
    if is_verified is not None:
        query = query.filter(MixedWasteDetection.is_verified == is_verified)
    if severity:
        query = query.filter(MixedWasteDetection.severity == severity)
    return query.order_by(MixedWasteDetection.detection_time.desc()).offset(skip).limit(limit).all()


@mixed_waste_router.post("/{detection_id}/verify", response_model=MixedWasteDetectionResponse, summary="核实混投识别")
def verify_mixed_waste(
    detection_id: int,
    verified_result: str = "confirmed",
    verified_by: str = "",
    db: Session = Depends(get_db),
):
    detection = db.query(MixedWasteDetection).filter(MixedWasteDetection.id == detection_id).first()
    if not detection:
        raise HTTPException(status_code=404, detail="识别记录不存在")

    detection.is_verified = True
    detection.verified_by = verified_by
    detection.verified_time = datetime.now()
    detection.verified_result = verified_result

    if verified_result == "confirmed" and detection.site_id:
        site = db.query(Site).filter(Site.id == detection.site_id).first()
        if site:
            violations_count = db.query(ViolationRecord).filter(
                ViolationRecord.site_id == detection.site_id,
                ViolationRecord.violation_type == ViolationType.MIXED_WASTE,
                ViolationRecord.status == ViolationStatus.CONFIRMED,
            ).count()

            if violations_count >= 3:
                site.is_blacklisted = True
                site.blacklist_reason = "混投违规累计3次以上"
                site.status = SiteStatus.BLACKLISTED

                log = BlacklistLog(
                    site_id=site.id,
                    action="blacklist",
                    reason="混投违规累计3次以上",
                    operator="system",
                )
                db.add(log)

    db.commit()
    db.refresh(detection)
    return detection


@blacklist_router.get("/sites", summary="黑名单站点列表")
def list_blacklisted_sites(db: Session = Depends(get_db)):
    sites = db.query(Site).filter(Site.is_blacklisted == True).all()
    return [
        {
            "id": s.id,
            "site_code": s.site_code,
            "site_name": s.site_name,
            "site_type": s.site_type,
            "district": s.district,
            "blacklist_reason": s.blacklist_reason,
        }
        for s in sites
    ]


@blacklist_router.post("/sites/{site_id}/remove", summary="移出黑名单")
def remove_site_from_blacklist(site_id: int, reason: str = "", db: Session = Depends(get_db)):
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="站点不存在")

    site.is_blacklisted = False
    site.blacklist_reason = None
    site.status = SiteStatus.ACTIVE

    log = BlacklistLog(
        site_id=site.id,
        action="unblacklist",
        reason=reason or "人工解除",
        operator="manual",
    )
    db.add(log)

    db.commit()
    return {"message": "已移出黑名单", "site_id": site_id}


@blacklist_router.get("/logs", summary="黑名单变更日志")
def list_blacklist_logs(
    site_id: Optional[int] = Query(None, description="站点ID"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(BlacklistLog)
    if site_id:
        query = query.filter(BlacklistLog.site_id == site_id)
    return query.order_by(BlacklistLog.created_at.desc()).offset(skip).limit(limit).all()
