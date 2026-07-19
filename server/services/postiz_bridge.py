"""Postiz Bridge — future integration with self-hosted Postiz instance.

Currently a stub. When POSTIZ_ENABLED=true, this will POST to the Postiz API
to publish content to FB/IG/LinkedIn.
"""
import logging
from datetime import datetime
from server.config import settings
from server.database import SessionLocal
from server.models import ScheduledPost

logger = logging.getLogger("anchor.postiz")


def execute_due_posts():
    """Check for queued posts whose scheduled_time has passed and execute them."""
    db = SessionLocal()
    try:
        now = datetime.utcnow()
        due_posts = (
            db.query(ScheduledPost)
            .filter(
                ScheduledPost.status == "queued",
                ScheduledPost.scheduled_time <= now,
            )
            .all()
        )

        if not due_posts:
            return

        logger.info(f"Found {len(due_posts)} due posts")

        for post in due_posts:
            try:
                if settings.postiz_enabled:
                    send_via_postiz(post)
                else:
                    # Dry-run mode: just mark as sent
                    logger.info(
                        f"[DRY-RUN] Would publish to {post.platform}: "
                        f"{post.final_text[:80]}..."
                    )

                post.status = "sent"
                post.sent_at = datetime.utcnow()
                db.commit()
                logger.info(f"Post #{post.id} marked as sent ({post.platform})")

            except Exception as e:
                post.status = "failed"
                post.error_message = str(e)
                db.commit()
                logger.error(f"Post #{post.id} failed: {e}")

    finally:
        db.close()


def send_via_postiz(post: ScheduledPost):
    """Send a post via the Postiz API. Placeholder for future implementation."""
    import httpx

    response = httpx.post(
        f"{settings.postiz_url}/api/posts",
        json={
            "platform": post.platform,
            "text": post.final_text,
            "images": post.image_urls,
            "scheduled_time": post.scheduled_time.isoformat(),
        },
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    post.postiz_job_id = data.get("id")
