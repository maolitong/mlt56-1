import hashlib
from datetime import datetime
from typing import Optional


def generate_idempotency_key(vehicle_id: int, weigh_date: str, ticket_no: str) -> str:
    """
    生成称重幂等键

    设计说明：
    同车同日多次称重的幂等键由三部分组成：
    - vehicle_id: 车辆ID
    - weigh_date: 称重日期 (YYYY-MM-DD)
    - ticket_no: 称重单号/流水号

    这样可以保证：
    1. 同一车辆同一天的不同次称重（不同称重单）是不同的幂等键
    2. 同一称重单重复上报会命中同一幂等键，实现幂等
    3. 结合数据库唯一索引，从根本上防止重复称重记录

    幂等键示例：V001_20240115_WT20240115001
    """
    raw = f"V{vehicle_id}_{weigh_date}_{ticket_no}"
    return raw


def generate_idempotency_hash(vehicle_id: int, weigh_time: datetime, extra: str = "") -> str:
    """
    生成哈希形式的幂等键（当没有业务单号时使用）

    基于车辆ID + 称重时间戳 + 额外信息生成MD5哈希
    """
    raw = f"{vehicle_id}_{weigh_time.isoformat()}_{extra}"
    return hashlib.md5(raw.encode()).hexdigest()


def generate_weighing_no(prefix: str = "W", dt: Optional[datetime] = None) -> str:
    """生成称重单号"""
    if dt is None:
        dt = datetime.now()
    date_str = dt.strftime("%Y%m%d")
    import uuid
    seq = uuid.uuid4().hex[:6].upper()
    return f"{prefix}{date_str}{seq}"
