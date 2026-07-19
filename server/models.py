from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, Text, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pydantic import BaseModel
from server.database import Base


# ──────────────────────────────────────────────
# SQLAlchemy ORM Models
# ──────────────────────────────────────────────

class DiscoveredContent(Base):
    __tablename__ = "discovered_content"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    post_url: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    post_text: Mapped[Optional[str]] = mapped_column(Text)
    image_urls: Mapped[Optional[str]] = mapped_column(Text)  # JSON array
    page_name: Mapped[Optional[str]] = mapped_column(String(255))
    page_link: Mapped[Optional[str]] = mapped_column(Text)
    scraped_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    status: Mapped[str] = mapped_column(String(20), default="new")

    drafts: Mapped[list["Draft"]] = relationship(back_populates="discovery", cascade="all, delete-orphan")


class Draft(Base):
    __tablename__ = "drafts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    discovery_id: Mapped[int] = mapped_column(Integer, ForeignKey("discovered_content.id"), nullable=False)
    vibe: Mapped[str] = mapped_column(String(20), nullable=False)  # fb_feed | ig_story | professional
    generated_text: Mapped[str] = mapped_column(Text, nullable=False)
    model_used: Mapped[str] = mapped_column(String(50), default="gemini-2.5-flash")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    edited_text: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="pending")

    discovery: Mapped["DiscoveredContent"] = relationship(back_populates="drafts")
    scheduled_posts: Mapped[list["ScheduledPost"]] = relationship(back_populates="draft")


class ScheduledPost(Base):
    __tablename__ = "scheduled_posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    draft_id: Mapped[int] = mapped_column(Integer, ForeignKey("drafts.id"), nullable=False)
    platform: Mapped[str] = mapped_column(String(20), nullable=False)
    scheduled_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    image_urls: Mapped[Optional[str]] = mapped_column(Text)  # JSON array
    final_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="queued")
    postiz_job_id: Mapped[Optional[str]] = mapped_column(String(100))
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    draft: Mapped["Draft"] = relationship(back_populates="scheduled_posts")


# ──────────────────────────────────────────────
# Pydantic Schemas (API request/response)
# ──────────────────────────────────────────────

class DiscoveryOut(BaseModel):
    id: int
    source_url: str
    post_url: str
    post_text: Optional[str] = None
    image_urls: Optional[str] = None
    page_name: Optional[str] = None
    page_link: Optional[str] = None
    scraped_at: datetime
    status: str

    model_config = {"from_attributes": True}


class DraftOut(BaseModel):
    id: int
    discovery_id: int
    vibe: str
    generated_text: str
    model_used: str
    created_at: datetime
    edited_text: Optional[str] = None
    status: str

    model_config = {"from_attributes": True}


class DraftUpdate(BaseModel):
    edited_text: Optional[str] = None
    status: Optional[str] = None


class ScheduledPostOut(BaseModel):
    id: int
    draft_id: int
    platform: str
    scheduled_time: datetime
    image_urls: Optional[str] = None
    final_text: str
    status: str
    postiz_job_id: Optional[str] = None
    sent_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ScheduleCreate(BaseModel):
    draft_id: int
    platform: str
    scheduled_time: datetime
    image_urls: Optional[str] = None


class DiscoveryWithDrafts(DiscoveryOut):
    drafts: list[DraftOut] = []


class HealthResponse(BaseModel):
    status: str
    db_ok: bool
    session_valid: bool
    last_scrape: Optional[datetime] = None
    pending_posts: int = 0
