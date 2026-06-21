from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models.site import Site, SiteType, SiteStatus
from app.schemas.site import (
    SiteCreate, SiteUpdate, SiteResponse, SiteBlacklistRequest
)

router = APIRouter(prefix="/sites", tags=["站点台账"])


@router.post("/", response_model=SiteResponse, summary="创建清运站点")
def create_site(site: SiteCreate, db: Session = Depends(get_db)):
    db_site = db.query(Site).filter(Site.site_code == site.site_code).first()
    if db_site:
        raise HTTPException(status_code=400, detail="站点编码已存在")

    db_site = Site(**site.model_dump())
    db.add(db_site)
    db.commit()
    db.refresh(db_site)
    return db_site


@router.get("/", response_model=List[SiteResponse], summary="站点列表")
def list_sites(
    site_type: Optional[SiteType] = Query(None, description="站点类型"),
    district: Optional[str] = Query(None, description="行政区"),
    status: Optional[SiteStatus] = Query(None, description="状态"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(Site)
    if site_type:
        query = query.filter(Site.site_type == site_type)
    if district:
        query = query.filter(Site.district == district)
    if status:
        query = query.filter(Site.status == status)
    return query.offset(skip).limit(limit).all()


@router.get("/{site_id}", response_model=SiteResponse, summary="站点详情")
def get_site(site_id: int, db: Session = Depends(get_db)):
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="站点不存在")
    return site


@router.put("/{site_id}", response_model=SiteResponse, summary="更新站点")
def update_site(site_id: int, site_update: SiteUpdate, db: Session = Depends(get_db)):
    db_site = db.query(Site).filter(Site.id == site_id).first()
    if not db_site:
        raise HTTPException(status_code=404, detail="站点不存在")

    update_data = site_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_site, key, value)

    db.commit()
    db.refresh(db_site)
    return db_site


@router.delete("/{site_id}", summary="删除站点")
def delete_site(site_id: int, db: Session = Depends(get_db)):
    db_site = db.query(Site).filter(Site.id == site_id).first()
    if not db_site:
        raise HTTPException(status_code=404, detail="站点不存在")
    db.delete(db_site)
    db.commit()
    return {"message": "删除成功"}


@router.post("/{site_id}/blacklist", response_model=SiteResponse, summary="加入黑名单")
def add_to_blacklist(
    site_id: int,
    request: SiteBlacklistRequest,
    db: Session = Depends(get_db),
):
    db_site = db.query(Site).filter(Site.id == site_id).first()
    if not db_site:
        raise HTTPException(status_code=404, detail="站点不存在")

    db_site.is_blacklisted = True
    db_site.blacklist_reason = request.reason
    db_site.status = SiteStatus.BLACKLISTED
    db.commit()
    db.refresh(db_site)
    return db_site


@router.post("/{site_id}/unblacklist", response_model=SiteResponse, summary="移出黑名单")
def remove_from_blacklist(site_id: int, db: Session = Depends(get_db)):
    db_site = db.query(Site).filter(Site.id == site_id).first()
    if not db_site:
        raise HTTPException(status_code=404, detail="站点不存在")

    db_site.is_blacklisted = False
    db_site.blacklist_reason = None
    db_site.status = SiteStatus.ACTIVE
    db.commit()
    db.refresh(db_site)
    return db_site
