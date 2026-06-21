from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from typing import Optional, List
from datetime import date, datetime

from app.database import get_db
from app.config import settings
from app.models.weighing import WeighingPair
from app.models.site import Site
from app.models.vehicle import Vehicle
from app.models.billing import BillingRecord
from app.models.route import RouteAssignment, AssignmentStatus
from app.models.violation import ViolationRecord

router = APIRouter(prefix="/reports", tags=["报表统计"])


@router.get("/district-production", summary="区域产量报表")
def district_production_report(
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    district: Optional[str] = Query(None, description="行政区(可选)"),
    db: Session = Depends(get_db),
):
    query = db.query(
        Site.district,
        Site.garbage_type,
        func.sum(WeighingPair.net_weight_kg).label("total_weight_kg"),
        func.count(WeighingPair.id).label("trip_count"),
    ).join(
        WeighingPair, WeighingPair.site_id == Site.id
    )

    if start_date:
        query = query.filter(WeighingPair.weigh_date >= start_date)
    if end_date:
        query = query.filter(WeighingPair.weigh_date <= end_date)
    if district:
        query = query.filter(Site.district == district)

    results = query.group_by(Site.district, Site.garbage_type).all()

    data = {}
    for r in results:
        key = r.district or "未知区域"
        if key not in data:
            data[key] = {
                "district": key,
                "total_weight_kg": 0,
                "total_weight_ton": 0,
                "trip_count": 0,
                "by_garbage_type": {},
            }
        data[key]["total_weight_kg"] += r.total_weight_kg or 0
        data[key]["trip_count"] += r.trip_count or 0
        data[key]["total_weight_ton"] = round(data[key]["total_weight_kg"] / 1000, 2)
        data[key]["by_garbage_type"][r.garbage_type] = round((r.total_weight_kg or 0) / 1000, 2)

    return {
        "report_type": "district_production",
        "start_date": start_date,
        "end_date": end_date,
        "data": list(data.values()),
    }


@router.get("/vehicle-utilization", summary="车辆利用率报表")
def vehicle_utilization_report(
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    vehicle_id: Optional[int] = Query(None, description="车辆ID(可选)"),
    db: Session = Depends(get_db),
):
    vehicles = db.query(Vehicle).all()
    if vehicle_id:
        vehicles = [v for v in vehicles if v.id == vehicle_id]

    result = []
    for v in vehicles:
        assignments_query = db.query(RouteAssignment).filter(
            RouteAssignment.vehicle_id == v.id,
            RouteAssignment.status == AssignmentStatus.COMPLETED,
        )
        if start_date:
            assignments_query = assignments_query.filter(RouteAssignment.assignment_date >= start_date)
        if end_date:
            assignments_query = assignments_query.filter(RouteAssignment.assignment_date <= end_date)

        completed_assignments = assignments_query.all()

        total_working_hours = 0.0
        total_distance_km = 0.0
        trip_count = len(completed_assignments)

        for a in completed_assignments:
            if a.actual_start_time and a.actual_end_time:
                delta = a.actual_end_time - a.actual_start_time
                total_working_hours += delta.total_seconds() / 3600

        weight_query = db.query(
            func.sum(WeighingPair.net_weight_kg)
        ).filter(
            WeighingPair.vehicle_id == v.id
        )
        if start_date:
            weight_query = weight_query.filter(WeighingPair.weigh_date >= start_date)
        if end_date:
            weight_query = weight_query.filter(WeighingPair.weigh_date <= end_date)

        total_weight = weight_query.scalar() or 0

        load_rate = 0.0
        if v.load_capacity_kg and trip_count > 0:
            avg_weight = total_weight / trip_count
            load_rate = round(avg_weight / v.load_capacity_kg * 100, 2)

        days_diff = 1
        if start_date and end_date:
            days_diff = (end_date - start_date).days + 1
        utilization_rate = round(min(100, trip_count / days_diff / 2 * 100), 2)

        result.append({
            "vehicle_id": v.id,
            "plate_number": v.plate_number,
            "vehicle_type": v.vehicle_type,
            "load_capacity_kg": v.load_capacity_kg,
            "trip_count": trip_count,
            "total_weight_kg": round(total_weight, 2),
            "total_weight_ton": round(total_weight / 1000, 2),
            "total_working_hours": round(total_working_hours, 2),
            "average_load_rate_pct": load_rate,
            "utilization_rate_pct": utilization_rate,
        })

    return {
        "report_type": "vehicle_utilization",
        "start_date": start_date,
        "end_date": end_date,
        "data": result,
    }


@router.get("/carbon-emission", summary="碳排估算报表(占位)")
def carbon_emission_report(
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    db: Session = Depends(get_db),
):
    """
    碳排放估算（占位实现）

    计算公式（简化版）：
    碳排放量 = 总运输重量(吨) × 运输距离系数 × 碳排放因子

    注：此处为占位实现，实际应结合车辆油耗、行驶里程等数据精确计算。
    """
    query = db.query(
        Site.garbage_type,
        func.sum(WeighingPair.net_weight_kg).label("total_weight_kg"),
        func.count(WeighingPair.id).label("trip_count"),
    ).join(
        WeighingPair, WeighingPair.site_id == Site.id
    )

    if start_date:
        query = query.filter(WeighingPair.weigh_date >= start_date)
    if end_date:
        query = query.filter(WeighingPair.weigh_date <= end_date)

    results = query.group_by(Site.garbage_type).all()

    total_weight_kg = sum(r.total_weight_kg or 0 for r in results)
    total_weight_ton = total_weight_kg / 1000

    estimated_distance_per_trip_km = 20
    total_trips = sum(r.trip_count or 0 for r in results)
    total_distance_km = total_trips * estimated_distance_per_trip_km

    carbon_emission_kg = total_weight_ton * settings.CARBON_EMISSION_FACTOR * estimated_distance_per_trip_km

    by_type = []
    for r in results:
        weight_ton = (r.total_weight_kg or 0) / 1000
        emission = weight_ton * settings.CARBON_EMISSION_FACTOR * estimated_distance_per_trip_km
        by_type.append({
            "garbage_type": r.garbage_type,
            "weight_ton": round(weight_ton, 2),
            "trip_count": r.trip_count,
            "carbon_emission_kg": round(emission, 2),
            "carbon_emission_ton": round(emission / 1000, 4),
        })

    return {
        "report_type": "carbon_emission",
        "method": "估算(占位)",
        "start_date": start_date,
        "end_date": end_date,
        "carbon_emission_factor": settings.CARBON_EMISSION_FACTOR,
        "summary": {
            "total_weight_ton": round(total_weight_ton, 2),
            "total_trips": total_trips,
            "estimated_distance_km": total_distance_km,
            "carbon_emission_kg": round(carbon_emission_kg, 2),
            "carbon_emission_ton": round(carbon_emission_kg / 1000, 4),
        },
        "by_garbage_type": by_type,
        "note": "此为占位估算，实际碳排应基于车辆油耗、行驶里程等精确数据计算",
    }


@router.get("/site-ranking", summary="站点产量排名")
def site_production_ranking(
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    district: Optional[str] = Query(None, description="行政区"),
    limit: int = Query(20, description="排名数量"),
    db: Session = Depends(get_db),
):
    query = db.query(
        WeighingPair.site_id,
        Site.site_name,
        Site.site_code,
        Site.district,
        Site.site_type,
        func.sum(WeighingPair.net_weight_kg).label("total_weight_kg"),
        func.count(WeighingPair.id).label("trip_count"),
    ).join(Site, Site.id == WeighingPair.site_id)

    if start_date:
        query = query.filter(WeighingPair.weigh_date >= start_date)
    if end_date:
        query = query.filter(WeighingPair.weigh_date <= end_date)
    if district:
        query = query.filter(Site.district == district)

    results = query.group_by(
        WeighingPair.site_id,
    ).order_by(
        func.sum(WeighingPair.net_weight_kg).desc()
    ).limit(limit).all()

    data = []
    for i, r in enumerate(results, 1):
        data.append({
            "rank": i,
            "site_id": r.site_id,
            "site_code": r.site_code,
            "site_name": r.site_name,
            "district": r.district,
            "site_type": r.site_type,
            "total_weight_kg": round(r.total_weight_kg or 0, 2),
            "total_weight_ton": round((r.total_weight_kg or 0) / 1000, 2),
            "trip_count": r.trip_count,
        })

    return {
        "report_type": "site_ranking",
        "start_date": start_date,
        "end_date": end_date,
        "limit": limit,
        "data": data,
    }


@router.get("/billing-summary", summary="计费汇总报表")
def billing_summary_report(
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    site_id: Optional[int] = Query(None, description="站点ID"),
    db: Session = Depends(get_db),
):
    query = db.query(
        BillingRecord.billing_type,
        func.sum(BillingRecord.total_amount).label("total_amount"),
        func.count(BillingRecord.id).label("record_count"),
        func.sum(BillingRecord.weight_kg).label("total_weight_kg"),
    )

    if start_date:
        query = query.filter(BillingRecord.billing_date >= start_date)
    if end_date:
        query = query.filter(BillingRecord.billing_date <= end_date)
    if site_id:
        query = query.filter(BillingRecord.site_id == site_id)

    results = query.group_by(BillingRecord.billing_type).all()

    by_type = []
    grand_total = 0
    grand_weight = 0
    grand_count = 0

    for r in results:
        amount = r.total_amount or 0
        weight = r.total_weight_kg or 0
        count = r.record_count or 0

        grand_total += amount
        grand_weight += weight
        grand_count += count

        by_type.append({
            "billing_type": r.billing_type,
            "total_amount": round(amount, 2),
            "record_count": count,
            "total_weight_kg": round(weight, 2),
            "total_weight_ton": round(weight / 1000, 2),
        })

    return {
        "report_type": "billing_summary",
        "start_date": start_date,
        "end_date": end_date,
        "summary": {
            "grand_total_amount": round(grand_total, 2),
            "total_record_count": grand_count,
            "total_weight_ton": round(grand_weight / 1000, 2),
        },
        "by_billing_type": by_type,
    }


@router.get("/violation-statistics", summary="违规统计报表")
def violation_statistics_report(
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    db: Session = Depends(get_db),
):
    from app.models.violation import ViolationType, ViolationStatus

    query = db.query(
        ViolationRecord.violation_type,
        ViolationRecord.status,
        func.count(ViolationRecord.id).label("count"),
        func.sum(ViolationRecord.penalty_amount).label("total_penalty"),
    )

    if start_date:
        query = query.filter(ViolationRecord.created_at >= start_date)
    if end_date:
        query = query.filter(ViolationRecord.created_at <= end_date)

    results = query.group_by(
        ViolationRecord.violation_type,
        ViolationRecord.status,
    ).all()

    by_type = {}
    total_count = 0
    total_penalty = 0

    for r in results:
        vtype = r.violation_type
        if vtype not in by_type:
            by_type[vtype] = {
                "violation_type": vtype,
                "total_count": 0,
                "total_penalty": 0,
                "by_status": {},
            }
        by_type[vtype]["total_count"] += r.count
        by_type[vtype]["total_penalty"] += r.total_penalty or 0
        by_type[vtype]["by_status"][r.status] = r.count

        total_count += r.count
        total_penalty += r.total_penalty or 0

    return {
        "report_type": "violation_statistics",
        "start_date": start_date,
        "end_date": end_date,
        "summary": {
            "total_violations": total_count,
            "total_penalty_amount": round(total_penalty, 2),
        },
        "by_type": list(by_type.values()),
    }
