from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date

from app.database import get_db
from app.models.billing import Contract, BillingRecord, ContractStatus, BillingStatus, BillingType
from app.models.site import Site
from app.schemas.billing import (
    ContractCreate, ContractUpdate, ContractResponse,
    BillingRecordResponse, BillingCalculateRequest,
)
from app.services.billing_engine import calculate_billing, create_billing_record, refund_billing_record

router = APIRouter(tags=["计费引擎"])

contract_router = APIRouter(prefix="/contracts", tags=["合同管理"])
billing_router = APIRouter(prefix="/billing", tags=["计费记录"])

router.include_router(contract_router)
router.include_router(billing_router)


@contract_router.post("/", response_model=ContractResponse, summary="创建合同")
def create_contract(contract: ContractCreate, db: Session = Depends(get_db)):
    existing = db.query(Contract).filter(Contract.contract_no == contract.contract_no).first()
    if existing:
        raise HTTPException(status_code=400, detail="合同编号已存在")

    if contract.site_id:
        site = db.query(Site).filter(Site.id == contract.site_id).first()
        if not site:
            raise HTTPException(status_code=404, detail="站点不存在")

    contract_data = contract.model_dump(exclude={"price_tiers"})
    db_contract = Contract(**contract_data)

    for tier_data in contract.price_tiers:
        from app.models.billing import PriceTier
        tier = PriceTier(**tier_data.model_dump())
        db_contract.price_tiers.append(tier)

    db.add(db_contract)
    db.commit()
    db.refresh(db_contract)
    return db_contract


@contract_router.get("/", response_model=List[ContractResponse], summary="合同列表")
def list_contracts(
    site_id: Optional[int] = Query(None, description="站点ID"),
    billing_type: Optional[BillingType] = Query(None, description="计费类型"),
    status: Optional[ContractStatus] = Query(None, description="状态"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(Contract)
    if site_id:
        query = query.filter(Contract.site_id == site_id)
    if billing_type:
        query = query.filter(Contract.billing_type == billing_type)
    if status:
        query = query.filter(Contract.status == status)
    return query.order_by(Contract.created_at.desc()).offset(skip).limit(limit).all()


@contract_router.get("/{contract_id}", response_model=ContractResponse, summary="合同详情")
def get_contract(contract_id: int, db: Session = Depends(get_db)):
    contract = db.query(Contract).filter(Contract.id == contract_id).first()
    if not contract:
        raise HTTPException(status_code=404, detail="合同不存在")
    return contract


@contract_router.put("/{contract_id}", response_model=ContractResponse, summary="更新合同")
def update_contract(contract_id: int, contract_update: ContractUpdate, db: Session = Depends(get_db)):
    db_contract = db.query(Contract).filter(Contract.id == contract_id).first()
    if not db_contract:
        raise HTTPException(status_code=404, detail="合同不存在")

    update_data = contract_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_contract, key, value)

    db.commit()
    db.refresh(db_contract)
    return db_contract


@contract_router.delete("/{contract_id}", summary="删除合同")
def delete_contract(contract_id: int, db: Session = Depends(get_db)):
    db_contract = db.query(Contract).filter(Contract.id == contract_id).first()
    if not db_contract:
        raise HTTPException(status_code=404, detail="合同不存在")
    db.delete(db_contract)
    db.commit()
    return {"message": "删除成功"}


@contract_router.get("/{contract_id}/quota", summary="查询合同剩余额度")
def get_contract_quota(contract_id: int, db: Session = Depends(get_db)):
    contract = db.query(Contract).filter(Contract.id == contract_id).first()
    if not contract:
        raise HTTPException(status_code=404, detail="合同不存在")

    remaining_ton = None
    remaining_trips = None

    if contract.yearly_quota_ton is not None:
        remaining_ton = max(0, contract.yearly_quota_ton - (contract.used_quota_ton or 0))
    if contract.yearly_quota_trips is not None:
        remaining_trips = max(0, contract.yearly_quota_trips - (contract.used_quota_trips or 0))

    return {
        "contract_id": contract.id,
        "contract_no": contract.contract_no,
        "billing_type": contract.billing_type,
        "yearly_quota_ton": contract.yearly_quota_ton,
        "used_quota_ton": contract.used_quota_ton or 0,
        "remaining_quota_ton": remaining_ton,
        "yearly_quota_trips": contract.yearly_quota_trips,
        "used_quota_trips": contract.used_quota_trips or 0,
        "remaining_quota_trips": remaining_trips,
    }


@billing_router.post("/calculate", summary="试算费用")
def calculate_fee(request: BillingCalculateRequest, db: Session = Depends(get_db)):
    try:
        result = calculate_billing(db, request.site_id, request.weight_kg, request.billing_date)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@billing_router.post("/generate", response_model=BillingRecordResponse, summary="生成计费记录")
def generate_billing(request: BillingCalculateRequest, db: Session = Depends(get_db)):
    try:
        record = create_billing_record(
            db,
            site_id=request.site_id,
            weight_kg=request.weight_kg,
            billing_date=request.billing_date,
        )
        return record
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@billing_router.get("/records", response_model=List[BillingRecordResponse], summary="计费记录列表")
def list_billing_records(
    contract_id: Optional[int] = Query(None, description="合同ID"),
    site_id: Optional[int] = Query(None, description="站点ID"),
    vehicle_id: Optional[int] = Query(None, description="车辆ID"),
    status: Optional[BillingStatus] = Query(None, description="状态"),
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(BillingRecord)
    if contract_id:
        query = query.filter(BillingRecord.contract_id == contract_id)
    if site_id:
        query = query.filter(BillingRecord.site_id == site_id)
    if vehicle_id:
        query = query.filter(BillingRecord.vehicle_id == vehicle_id)
    if status:
        query = query.filter(BillingRecord.status == status)
    if start_date:
        query = query.filter(BillingRecord.billing_date >= start_date)
    if end_date:
        query = query.filter(BillingRecord.billing_date <= end_date)
    return query.order_by(BillingRecord.billing_date.desc()).offset(skip).limit(limit).all()


@billing_router.get("/records/{record_id}", response_model=BillingRecordResponse, summary="计费记录详情")
def get_billing_record(record_id: int, db: Session = Depends(get_db)):
    record = db.query(BillingRecord).filter(BillingRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="计费记录不存在")
    return record


@billing_router.post("/records/{record_id}/refund", response_model=BillingRecordResponse, summary="退款(返还额度)")
def refund_record(record_id: int, db: Session = Depends(get_db)):
    try:
        record = refund_billing_record(db, record_id)
        return record
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@billing_router.post("/records/{record_id}/pay", response_model=BillingRecordResponse, summary="标记已支付")
def mark_paid(record_id: int, db: Session = Depends(get_db)):
    record = db.query(BillingRecord).filter(BillingRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="计费记录不存在")

    record.status = BillingStatus.PAID
    db.commit()
    db.refresh(record)
    return record
