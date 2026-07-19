from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from server.database import get_db
from server.models import Draft, DraftOut, DraftUpdate, DiscoveredContent

router = APIRouter()


@router.get("", response_model=list[DraftOut])
def list_drafts(
    vibe: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    discovery_id: Optional[int] = Query(None),
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(Draft).order_by(desc(Draft.created_at))
    if vibe:
        q = q.filter(Draft.vibe == vibe)
    if status:
        q = q.filter(Draft.status == status)
    if discovery_id:
        q = q.filter(Draft.discovery_id == discovery_id)
    return q.limit(limit).all()


@router.get("/{draft_id}", response_model=DraftOut)
def get_draft(draft_id: int, db: Session = Depends(get_db)):
    draft = db.query(Draft).filter(Draft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Not found")
    return draft


@router.put("/{draft_id}", response_model=DraftOut)
def update_draft(draft_id: int, update: DraftUpdate, db: Session = Depends(get_db)):
    draft = db.query(Draft).filter(Draft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Not found")
    if update.edited_text is not None:
        draft.edited_text = update.edited_text
    if update.status is not None:
        draft.status = update.status
    db.commit()
    db.refresh(draft)
    return draft


@router.post("/generate")
def trigger_generation(background_tasks: BackgroundTasks):
    from server.services.ai_drafter import generate_all_drafts
    background_tasks.add_task(generate_all_drafts)
    return {"message": "Draft generation started in background"}


@router.post("/{draft_id}/regenerate")
def regenerate_draft(draft_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    draft = db.query(Draft).filter(Draft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Not found")
    from server.services.ai_drafter import regenerate_single
    background_tasks.add_task(regenerate_single, draft.discovery_id, draft.vibe)
    return {"message": f"Regenerating {draft.vibe} draft"}
