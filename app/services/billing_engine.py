from datetime import date, datetime
from sqlalchemy.orm import Session
from typing import Optional, Tuple

from app.models.billing import Contract, BillingRecord, BillingType, BillingStatus, PriceTier
from app.models.site import Site
from app.models.weighing import WeighingPair


def _calculate_tiered_price(contract: Contract, weight_kg: float) -> float:
    """计算阶梯价"""
    tiers = sorted(contract.price_tiers, key=lambda t: t.min_weight_kg)
    if not tiers:
        return (contract.unit_price or 0) * (weight_kg / 1000)

    total = 0.0
    remaining = weight_kg

    for i, tier in enumerate(tiers):
        tier_min = tier.min_weight_kg
        tier_max = tier.max_weight_kg if tier.max_weight_kg is not None else float('inf')

        if weight_kg <= tier_min:
            break

        weight_in_tier = min(remaining, tier_max - tier_min)
        if weight_in_tier <= 0:
            continue

        total += weight_in_tier * tier.unit_price / 1000
        remaining -= weight_in_tier

        if remaining <= 0:
            break

    return round(total, 2)


def calculate_billing(
    db: Session,
    site_id: int,
    weight_kg: float,
    billing_date: Optional[date] = None,
) -> dict:
    """
    计费引擎核心逻辑

    计费类型：
    1. PER_TON - 按吨计费（支持阶梯价）
    2. PER_TRIP - 按次计费
    3. YEARLY_PACKAGE - 包年合同（带额度扣减）

    包年额度扣减规则：
    - 有年度重量额度时，优先从额度中扣除
    - 有年度次数额度时，每次计1次
    - 超出额度部分按 over_quota_unit_price 计费
    - 额度扣减后生成记录，便于对账
    """
    if billing_date is None:
        billing_date = date.today()

    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise ValueError("站点不存在")

    contract = None
    if site.contract_id:
        contract = db.query(Contract).filter(
            Contract.id == site.contract_id,
            Contract.status == "active",
            Contract.start_date <= billing_date,
            Contract.end_date >= billing_date,
        ).first()

    if not contract:
        contract = db.query(Contract).filter(
            Contract.site_id == site_id,
            Contract.status == "active",
            Contract.start_date <= billing_date,
            Contract.end_date >= billing_date,
        ).first()

    if not contract:
        return {
            "billing_type": "per_ton",
            "unit_price": 0,
            "total_amount": 0,
            "weight_kg": weight_kg,
            "is_over_quota": False,
            "quota_deducted_ton": 0,
            "quota_deducted_trips": 0,
            "contract_id": None,
            "message": "未找到有效合同",
        }

    result = {
        "billing_type": contract.billing_type.value,
        "contract_id": contract.id,
        "weight_kg": weight_kg,
        "total_amount": 0,
        "unit_price": contract.unit_price or 0,
        "is_over_quota": False,
        "quota_deducted_ton": 0,
        "quota_deducted_trips": 0,
    }

    if contract.billing_type == BillingType.PER_TON:
        if contract.price_tiers:
            result["total_amount"] = _calculate_tiered_price(contract, weight_kg)
            result["unit_price"] = None
        else:
            result["total_amount"] = round(weight_kg * (contract.unit_price or 0) / 1000, 2)

    elif contract.billing_type == BillingType.PER_TRIP:
        result["total_amount"] = round(contract.unit_price or 0, 2)
        result["weight_kg"] = weight_kg

    elif contract.billing_type == BillingType.YEARLY_PACKAGE:
        weight_ton = weight_kg / 1000

        if contract.yearly_quota_ton is not None:
            remaining_quota_ton = max(0, contract.yearly_quota_ton - (contract.used_quota_ton or 0))

            if weight_ton <= remaining_quota_ton:
                result["quota_deducted_ton"] = round(weight_ton, 4)
                result["total_amount"] = 0
            else:
                result["quota_deducted_ton"] = round(remaining_quota_ton, 4)
                over_weight_ton = weight_ton - remaining_quota_ton
                over_price = contract.over_quota_unit_price or contract.unit_price or 0
                result["total_amount"] = round(over_weight_ton * over_price, 2)
                result["is_over_quota"] = True

        if contract.yearly_quota_trips is not None:
            remaining_trips = max(0, contract.yearly_quota_trips - (contract.used_quota_trips or 0))
            if remaining_trips > 0:
                result["quota_deducted_trips"] = 1
            else:
                result["is_over_quota"] = True
                if result["total_amount"] == 0:
                    result["total_amount"] = contract.over_quota_unit_price or contract.unit_price or 0

    return result


def create_billing_record(
    db: Session,
    site_id: int,
    weight_kg: float,
    vehicle_id: Optional[int] = None,
    weighing_pair_id: Optional[int] = None,
    billing_date: Optional[date] = None,
) -> BillingRecord:
    """创建计费记录并扣减合同额度"""
    import uuid

    calc = calculate_billing(db, site_id, weight_kg, billing_date)

    billing_no = f"B{date.today().strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"

    record = BillingRecord(
        billing_no=billing_no,
        contract_id=calc.get("contract_id"),
        site_id=site_id,
        vehicle_id=vehicle_id,
        weighing_pair_id=weighing_pair_id,
        billing_type=calc["billing_type"],
        billing_date=billing_date or date.today(),
        weight_kg=weight_kg,
        trips=1,
        unit_price=calc.get("unit_price"),
        total_amount=calc["total_amount"],
        is_over_quota=calc["is_over_quota"],
        quota_deducted_ton=calc.get("quota_deducted_ton", 0),
        quota_deducted_trips=calc.get("quota_deducted_trips", 0),
        status=BillingStatus.BILLED,
    )

    if calc.get("contract_id"):
        contract = db.query(Contract).filter(Contract.id == calc["contract_id"]).first()
        if contract:
            contract.used_quota_ton = (contract.used_quota_ton or 0) + calc.get("quota_deducted_ton", 0)
            contract.used_quota_trips = (contract.used_quota_trips or 0) + calc.get("quota_deducted_trips", 0)

    db.add(record)

    if weighing_pair_id:
        pair = db.query(WeighingPair).filter(WeighingPair.id == weighing_pair_id).first()
        if pair:
            pair.is_billed = True
            pair.billing_id = record.id

    db.commit()
    db.refresh(record)
    return record


def refund_billing_record(db: Session, record_id: int) -> BillingRecord:
    """退回收款并返还额度"""
    record = db.query(BillingRecord).filter(BillingRecord.id == record_id).first()
    if not record:
        raise ValueError("计费记录不存在")
    if record.status == BillingStatus.REFUNDED:
        raise ValueError("记录已退款")

    if record.contract_id:
        contract = db.query(Contract).filter(Contract.id == record.contract_id).first()
        if contract:
            contract.used_quota_ton = max(0, (contract.used_quota_ton or 0) - record.quota_deducted_ton)
            contract.used_quota_trips = max(0, (contract.used_quota_trips or 0) - record.quota_deducted_trips)

    if record.weighing_pair_id:
        pair = db.query(WeighingPair).filter(WeighingPair.id == record.weighing_pair_id).first()
        if pair:
            pair.is_billed = False
            pair.billing_id = None

    record.status = BillingStatus.REFUNDED
    db.commit()
    db.refresh(record)
    return record
