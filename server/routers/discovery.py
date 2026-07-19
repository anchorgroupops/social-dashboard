from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from server.database import get_db
from server.models import (
    DiscoveredContent, DiscoveryOut, DiscoveryWithDrafts,
)

router = APIRouter()


@router.get("", response_model=list[DiscoveryOut])
def list_discoveries(
    status: Optional[str] = Query(None),
    date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(DiscoveredContent).order_by(desc(DiscoveredContent.scraped_at))
    if status:
        q = q.filter(DiscoveredContent.status == status)
    if date:
        day = datetime.strptime(date, "%Y-%m-%d")
        next_day = day.replace(hour=23, minute=59, second=59)
        q = q.filter(DiscoveredContent.scraped_at.between(day, next_day))
    return q.limit(limit).all()


@router.get("/{discovery_id}", response_model=DiscoveryWithDrafts)
def get_discovery(discovery_id: int, db: Session = Depends(get_db)):
    item = db.query(DiscoveredContent).filter(DiscoveredContent.id == discovery_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Not found")
    return item


@router.patch("/{discovery_id}", response_model=DiscoveryOut)
def update_discovery_status(
    discovery_id: int,
    status: str = Query(..., description="new|drafted|dismissed"),
    db: Session = Depends(get_db),
):
    item = db.query(DiscoveredContent).filter(DiscoveredContent.id == discovery_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Not found")
    item.status = status
    db.commit()
    db.refresh(item)
    return item


@router.post("/scrape")
def trigger_scrape(background_tasks: BackgroundTasks):
    from server.services.scraper_launcher import launch_scraper
    background_tasks.add_task(launch_scraper)
    return {"message": "Scraper launched in background"}
