from datetime import datetime, date, timedelta
import random
import uuid

from app.database import SessionLocal, Base, engine
from app.models.site import Site, SiteType, GarbageType, SiteStatus
from app.models.vehicle import Vehicle, Driver, VehicleMaintenance, VehicleType, VehicleStatus, DriverStatus, MaintenanceType
from app.models.route import Route, RouteSiteOrder, RouteAssignment, AdHocTask, GpsTrackPoint, CheckInRecord, AssignmentStatus
from app.models.weighing import WeighingRecord, WeighingPair, WeighingDirection, WeighingStatus
from app.models.billing import Contract, PriceTier, BillingRecord, BillingType, ContractStatus, BillingStatus
from app.models.violation import ViolationRecord, MixedWasteDetection, BlacklistLog, ViolationType, ViolationStatus


def init_db():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        if db.query(Site).count() > 0:
            print("数据库已存在数据，跳过初始化")
            return

        print("开始初始化示例数据...")

        _create_sites(db)
        _create_vehicles_and_drivers(db)
        _create_routes(db)
        _create_contracts(db)
        _create_assignments(db)
        _create_weighings(db)
        _create_violations(db)

        db.commit()
        print("示例数据初始化完成！")
    except Exception as e:
        db.rollback()
        print(f"初始化失败: {e}")
        raise
    finally:
        db.close()


def _create_sites(db):
    sites_data = [
        {"code": "R-001", "name": "阳光花园小区", "type": SiteType.RESIDENTIAL, "garbage": GarbageType.DOMESTIC,
         "address": "朝阳区阳光路88号", "district": "朝阳区", "containers": 20, "capacity": 240, "expected": 2000},
        {"code": "R-002", "name": "翠湖家园小区", "type": SiteType.RESIDENTIAL, "garbage": GarbageType.DOMESTIC,
         "address": "海淀区翠湖路12号", "district": "海淀区", "containers": 15, "capacity": 240, "expected": 1500},
        {"code": "C-001", "name": "万达广场商业综合体", "type": SiteType.COMMERCIAL, "garbage": GarbageType.DOMESTIC,
         "address": "朝阳区建国路88号", "district": "朝阳区", "containers": 50, "capacity": 660, "expected": 8000},
        {"code": "C-002", "name": "国贸中心", "type": SiteType.COMMERCIAL, "garbage": GarbageType.DOMESTIC,
         "address": "朝阳区国贸北路1号", "district": "朝阳区", "containers": 30, "capacity": 660, "expected": 5000},
        {"code": "C-003", "name": "中关村软件园", "type": SiteType.COMMERCIAL, "garbage": GarbageType.DOMESTIC,
         "address": "海淀区中关村大街27号", "district": "海淀区", "containers": 40, "capacity": 660, "expected": 6000},
        {"code": "K-001", "name": "簋街餐饮街", "type": SiteType.KITCHEN, "garbage": GarbageType.KITCHEN,
         "address": "东城区东直门内大街", "district": "东城区", "containers": 30, "capacity": 120, "expected": 3000},
        {"code": "K-002", "name": "王府井美食城", "type": SiteType.KITCHEN, "garbage": GarbageType.KITCHEN,
         "address": "东城区王府井大街138号", "district": "东城区", "containers": 25, "capacity": 120, "expected": 2500},
        {"code": "K-003", "name": "三里屯太古里", "type": SiteType.KITCHEN, "garbage": GarbageType.KITCHEN,
         "address": "朝阳区三里屯路19号", "district": "朝阳区", "containers": 20, "capacity": 120, "expected": 2000},
    ]

    for s in sites_data:
        site = Site(
            site_code=s["code"],
            site_name=s["name"],
            site_type=s["type"],
            garbage_type=s["garbage"],
            address=s["address"],
            district=s["district"],
            longitude=116.4 + random.uniform(-0.1, 0.1),
            latitude=39.9 + random.uniform(-0.1, 0.1),
            contact_person=f"张经理{random.randint(1, 100)}",
            contact_phone=f"138{random.randint(10000000, 99999999)}",
            container_count=s["containers"],
            container_capacity_liters=s["capacity"],
            daily_expected_weight_kg=s["expected"],
            status=SiteStatus.ACTIVE,
        )
        db.add(site)

    db.flush()
    print(f"  创建了 {len(sites_data)} 个站点")


def _create_vehicles_and_drivers(db):
    vehicles_data = [
        {"plate": "京A12345", "type": VehicleType.COMPACTOR, "brand": "中联重科压缩车", "capacity": 8000, "tare": 12000},
        {"plate": "京A23456", "type": VehicleType.COMPACTOR, "brand": "宇通压缩车", "capacity": 10000, "tare": 14000},
        {"plate": "京A34567", "type": VehicleType.KITCHEN_TRUCK, "brand": "程力餐厨车", "capacity": 5000, "tare": 8000},
        {"plate": "京A45678", "type": VehicleType.KITCHEN_TRUCK, "brand": "楚胜餐厨车", "capacity": 6000, "tare": 9000},
        {"plate": "京A56789", "type": VehicleType.DUMP_TRUCK, "brand": "东风自卸车", "capacity": 15000, "tare": 10000},
    ]

    for v in vehicles_data:
        vehicle = Vehicle(
            plate_number=v["plate"],
            vehicle_type=v["type"],
            brand_model=v["brand"],
            load_capacity_kg=v["capacity"],
            tare_weight_kg=v["tare"],
            purchase_date=date(2023, 1, 1),
            mileage_km=random.randint(5000, 50000),
            status=VehicleStatus.OPERATIONAL,
            gps_device_id=f"GPS-{v['plate']}",
        )
        db.add(vehicle)

    drivers_data = [
        {"no": "D001", "name": "王建国", "license": "A2"},
        {"no": "D002", "name": "李明强", "license": "A2"},
        {"no": "D003", "name": "张师傅", "license": "A1A2"},
        {"no": "D004", "name": "刘卫东", "license": "A2"},
        {"no": "D005", "name": "陈大伟", "license": "B2"},
    ]

    for d in drivers_data:
        driver = Driver(
            employee_no=d["no"],
            name=d["name"],
            gender="男",
            id_card=f"11010119{random.randint(70, 90)}{random.randint(1, 12):02d}{random.randint(1, 28):02d}{random.randint(1000, 9999)}",
            phone=f"139{random.randint(10000000, 99999999)}",
            license_type=d["license"],
            license_no=f"110000{random.randint(100000, 999999)}",
            license_expiry=date(2030, 12, 31),
            hire_date=date(2022, 1, 1),
            status=DriverStatus.ACTIVE,
        )
        db.add(driver)

    db.flush()
    print(f"  创建了 {len(vehicles_data)} 辆车和 {len(drivers_data)} 名司机")


def _create_routes(db):
    sites = db.query(Site).all()
    site_map = {s.site_code: s for s in sites}

    routes_data = [
        {"code": "RT-001", "name": "朝阳生活垃圾1号线", "district": "朝阳区",
         "sites": ["R-001", "C-001", "C-002"], "duration": 180, "distance": 25},
        {"code": "RT-002", "name": "海淀生活垃圾2号线", "district": "海淀区",
         "sites": ["R-002", "C-003"], "duration": 120, "distance": 18},
        {"code": "RT-003", "name": "东城餐厨垃圾1号线", "district": "东城区",
         "sites": ["K-001", "K-002"], "duration": 150, "distance": 20},
        {"code": "RT-004", "name": "朝阳餐厨垃圾2号线", "district": "朝阳区",
         "sites": ["K-003"], "duration": 90, "distance": 12},
    ]

    for r_data in routes_data:
        route = Route(
            route_code=r_data["code"],
            route_name=r_data["name"],
            district=r_data["district"],
            estimated_duration_minutes=r_data["duration"],
            estimated_distance_km=r_data["distance"],
            status="active",
        )
        db.add(route)
        db.flush()

        for idx, site_code in enumerate(r_data["sites"]):
            site = site_map.get(site_code)
            if site:
                order = RouteSiteOrder(
                    route_id=route.id,
                    site_id=site.id,
                    order_index=idx + 1,
                )
                db.add(order)

    db.flush()
    print(f"  创建了 {len(routes_data)} 条线路")


def _create_contracts(db):
    sites = db.query(Site).all()

    contracts = [
        {"no": "CT-2024-001", "site_idx": 0, "type": BillingType.PER_TON, "price": 280, "desc": "居民小区按吨计费"},
        {"no": "CT-2024-002", "site_idx": 2, "type": BillingType.PER_TON, "price": 320, "desc": "商业综合体按吨阶梯价"},
        {"no": "CT-2024-003", "site_idx": 5, "type": BillingType.YEARLY_PACKAGE, "price": 0,
         "quota_ton": 1000, "quota_trips": 300, "over_price": 350, "desc": "餐饮街包年合同"},
        {"no": "CT-2024-004", "site_idx": 6, "type": BillingType.PER_TRIP, "price": 200, "desc": "美食城按次计费"},
    ]

    for c_data in contracts:
        site = sites[c_data["site_idx"]]
        contract = Contract(
            contract_no=c_data["no"],
            site_id=site.id,
            customer_name=site.site_name,
            billing_type=c_data["type"],
            start_date=date(2024, 1, 1),
            end_date=date(2024, 12, 31),
            unit_price=c_data["price"],
            yearly_quota_ton=c_data.get("quota_ton"),
            yearly_quota_trips=c_data.get("quota_trips"),
            over_quota_unit_price=c_data.get("over_price"),
            status=ContractStatus.ACTIVE,
            description=c_data["desc"],
        )
        db.add(contract)
        db.flush()

        site.contract_id = contract.id

        if c_data["type"] == BillingType.PER_TON and c_data["no"] == "CT-2024-002":
            tiers = [
                {"name": "0-5吨", "min": 0, "max": 5000, "price": 350},
                {"name": "5-10吨", "min": 5000, "max": 10000, "price": 300},
                {"name": "10吨以上", "min": 10000, "max": None, "price": 250},
            ]
            for t in tiers:
                tier = PriceTier(
                    contract_id=contract.id,
                    tier_name=t["name"],
                    min_weight_kg=t["min"],
                    max_weight_kg=t["max"],
                    unit_price=t["price"],
                )
                db.add(tier)

    db.flush()
    print(f"  创建了 {len(contracts)} 份合同")


def _create_assignments(db):
    vehicles = db.query(Vehicle).all()
    drivers = db.query(Driver).all()
    routes = db.query(Route).all()

    today = date.today()

    for day_offset in range(7):
        work_date = today - timedelta(days=day_offset)
        if work_date.weekday() >= 5:
            continue

        for i, route in enumerate(routes[:2]):
            vehicle = vehicles[i % len(vehicles)]
            driver = drivers[i % len(drivers)]

            start = datetime.combine(work_date, datetime.min.time()).replace(hour=6)
            end = start + timedelta(minutes=route.estimated_duration_minutes or 120)

            assignment = RouteAssignment(
                assignment_date=work_date,
                shift="morning",
                route_id=route.id,
                vehicle_id=vehicle.id,
                driver_id=driver.id,
                planned_start_time=start,
                planned_end_time=end,
                actual_start_time=start,
                actual_end_time=end,
                status=AssignmentStatus.COMPLETED if day_offset > 0 else AssignmentStatus.IN_PROGRESS,
            )
            db.add(assignment)

    db.flush()
    print(f"  创建了排班任务")


def _create_weighings(db):
    assignments = db.query(RouteAssignment).filter(
        RouteAssignment.status == AssignmentStatus.COMPLETED
    ).all()
    sites = db.query(Site).all()
    vehicles = db.query(Vehicle).all()

    for i, assignment in enumerate(assignments):
        site = sites[i % len(sites)]
        vehicle = db.query(Vehicle).filter(Vehicle.id == assignment.vehicle_id).first()
        if not vehicle:
            continue

        work_date = assignment.assignment_date
        ticket_no = f"WT{work_date.strftime('%Y%m%d')}{i+1:04d}"

        tare = vehicle.tare_weight_kg or 10000
        net_weight = random.uniform(2000, min(vehicle.load_capacity_kg, 8000))
        gross = tare + net_weight

        idem_key_in = f"V{vehicle.id}_{work_date}_{ticket_no}_IN"
        idem_key_out = f"V{vehicle.id}_{work_date}_{ticket_no}_OUT"

        in_time = datetime.combine(work_date, datetime.min.time()).replace(hour=7, minute=30)
        out_time = in_time + timedelta(minutes=random.randint(60, 120))

        in_record = WeighingRecord(
            weighing_no=f"W{work_date.strftime('%Y%m%d')}{uuid.uuid4().hex[:4].upper()}IN",
            idempotency_key=idem_key_in,
            vehicle_id=vehicle.id,
            driver_id=assignment.driver_id,
            site_id=site.id,
            assignment_id=assignment.id,
            garbage_type=site.garbage_type,
            direction=WeighingDirection.INBOUND,
            gross_weight_kg=tare,
            tare_weight_kg=tare,
            net_weight_kg=0,
            weigh_time=in_time,
            weigh_date=work_date,
            status=WeighingStatus.COMPLETED,
        )
        db.add(in_record)
        db.flush()

        is_overloaded = net_weight > vehicle.load_capacity_kg * 0.9
        out_record = WeighingRecord(
            weighing_no=f"W{work_date.strftime('%Y%m%d')}{uuid.uuid4().hex[:4].upper()}OUT",
            idempotency_key=idem_key_out,
            vehicle_id=vehicle.id,
            driver_id=assignment.driver_id,
            site_id=site.id,
            assignment_id=assignment.id,
            garbage_type=site.garbage_type,
            direction=WeighingDirection.OUTBOUND,
            gross_weight_kg=gross,
            tare_weight_kg=tare,
            net_weight_kg=net_weight,
            weigh_time=out_time,
            weigh_date=work_date,
            is_overloaded=is_overloaded,
            overload_ratio=round(net_weight / vehicle.load_capacity_kg, 4) if vehicle.load_capacity_kg else 0,
            status=WeighingStatus.OVERLOADED if is_overloaded else WeighingStatus.COMPLETED,
        )
        db.add(out_record)
        db.flush()

        pair = WeighingPair(
            pair_no=f"P{work_date.strftime('%Y%m%d')}{uuid.uuid4().hex[:4].upper()}",
            vehicle_id=vehicle.id,
            site_id=site.id,
            assignment_id=assignment.id,
            inbound_record_id=in_record.id,
            outbound_record_id=out_record.id,
            garbage_type=site.garbage_type,
            gross_weight_kg=gross,
            tare_weight_kg=tare,
            net_weight_kg=net_weight,
            weigh_date=work_date,
            in_time=in_time,
            out_time=out_time,
            status="completed",
            is_billed=False,
        )
        db.add(pair)

    db.flush()
    print(f"  创建了称重记录")


def _create_violations(db):
    sites = db.query(Site).filter(Site.site_type == "kitchen").all()
    vehicles = db.query(Vehicle).all()

    for i, site in enumerate(sites[:3]):
        detection = MixedWasteDetection(
            detection_no=f"MW202401{i+1:02d}001",
            site_id=site.id,
            vehicle_id=vehicles[i % len(vehicles)].id,
            detection_time=datetime(2024, 1, 15 + i, 10, 30),
            detection_source="ai_camera",
            expected_type="kitchen",
            detected_type="mixed",
            confidence_score=0.85 + random.uniform(-0.1, 0.1),
            mixed_ratio=random.uniform(0.1, 0.3),
            severity="minor" if i < 2 else "major",
            is_verified=i > 0,
        )
        db.add(detection)

    violations_data = [
        {"type": ViolationType.MIXED_WASTE, "site_idx": 0, "desc": "餐厨垃圾中混入大量塑料包装"},
        {"type": ViolationType.OVERLOAD, "vehicle_idx": 0, "desc": "车辆超载15%"},
        {"type": ViolationType.MISSED_PICKUP, "site_idx": 1, "desc": "漏收1次"},
    ]

    for i, v_data in enumerate(violations_data):
        violation = ViolationRecord(
            violation_no=f"V202401{15+i:02d}00{i+1}",
            violation_type=v_data["type"],
            status=ViolationStatus.CONFIRMED if i < 2 else ViolationStatus.REPORTED,
            site_id=sites[v_data.get("site_idx", 0)].id if "site_idx" in v_data else None,
            vehicle_id=vehicles[v_data.get("vehicle_idx", 0)].id if "vehicle_idx" in v_data else None,
            description=v_data["desc"],
            penalty_amount=500 if v_data["type"] == ViolationType.MIXED_WASTE else 200,
            penalty_points=2 if v_data["type"] == ViolationType.MIXED_WASTE else 1,
        )
        db.add(violation)

    db.flush()
    print(f"  创建了违规记录")


if __name__ == "__main__":
    init_db()
