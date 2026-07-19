from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import asc
from server.database import get_db
from server.models import (
    ScheduledPost, ScheduledPostOut, ScheduleCreate, Draft,
)

router = APIRouter()


@router.get("", response_model=list[ScheduledPostOut])
def list_scheduled(
    status: Optional[str] = Query(None),
    platform: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(ScheduledPost).order_by(asc(ScheduledPost.scheduled_time))
    if status:
        q = q.filter(ScheduledPost.status == status)
    if platform:
        q = q.filter(ScheduledPost.platform == platform)
    return q.limit(limit).all()


@router.post("", response_model=ScheduledPostOut, status_code=201)
def create_scheduled_post(body: ScheduleCreate, db: Session = Depends(get_db)):
    draft = db.query(Draft).filter(Draft.id == body.draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    # Use edited text if available, otherwise the generated text
    final_text = draft.edited_text or draft.generated_text

    post = ScheduledPost(
        draft_id=body.draft_id,
        platform=body.platform,
        scheduled_time=body.scheduled_time,
        image_urls=body.image_urls,
        final_text=final_text,
    )
    draft.status = "approved"
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


@router.patch("/{post_id}", response_model=ScheduledPostOut)
def update_scheduled_post(
    post_id: int,
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    post = db.query(ScheduledPost).filter(ScheduledPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Not found")
    if status == "cancelled" and post.status != "queued":
        raise HTTPException(status_code=400, detail="Can only cancel queued posts")
    if status:
        post.status = status
    db.commit()
    db.refresh(post)
    return post


@router.post("/{post_id}/retry", response_model=ScheduledPostOut)
def retry_post(post_id: int, db: Session = Depends(get_db)):
    post = db.query(ScheduledPost).filter(ScheduledPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Not found")
    if post.status != "failed":
        raise HTTPException(status_code=400, detail="Can only retry failed posts")
    post.status = "queued"
    post.error_message = None
    db.commit()
    db.refresh(post)
    return post
