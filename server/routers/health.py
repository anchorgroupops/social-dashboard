import json
from pathlib import Path
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from server.database import get_db
from server.config import settings
from server.models import DiscoveredContent, ScheduledPost, HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)):
    # Check DB
    try:
        db.execute(func.count(DiscoveredContent.id).select())
        db_ok = True
    except Exception:
        db_ok = False

    # Check cookies
    cookies_path = Path(settings.project_root) / settings.cookies_path
    session_valid = cookies_path.exists() and cookies_path.stat().st_size > 10

    # Last scrape time
    last = db.query(DiscoveredContent).order_by(desc(DiscoveredContent.scraped_at)).first()
    last_scrape = last.scraped_at if last else None

    # Pending posts count
    pending = db.query(ScheduledPost).filter(ScheduledPost.status == "queued").count()

    return HealthResponse(
        status="ok" if db_ok else "degraded",
        db_ok=db_ok,
        session_valid=session_valid,
        last_scrape=last_scrape,
        pending_posts=pending,
    )
