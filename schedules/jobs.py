"""APScheduler job definitions."""
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from server.config import settings

logger = logging.getLogger("anchor.scheduler")


def create_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone="US/Eastern")

    # Job 1: Scrape Facebook sources daily
    scheduler.add_job(
        _run_scraper,
        trigger=CronTrigger(
            hour=settings.scrape_schedule_hour,
            minute=settings.scrape_schedule_minute,
        ),
        id="scrape_sources",
        name="Scrape Facebook Sources",
        replace_existing=True,
    )

    # Job 2: Generate AI drafts daily (30 min after scrape)
    scheduler.add_job(
        _run_drafter,
        trigger=CronTrigger(
            hour=settings.draft_schedule_hour,
            minute=settings.draft_schedule_minute,
        ),
        id="generate_drafts",
        name="Generate AI Drafts",
        replace_existing=True,
    )

    # Job 3: Execute due posts every 5 minutes
    scheduler.add_job(
        _run_executor,
        trigger=IntervalTrigger(minutes=5),
        id="execute_posts",
        name="Execute Due Posts",
        replace_existing=True,
    )

    return scheduler


def _run_scraper():
    logger.info("Scheduled job: scrape_sources")
    from server.services.scraper_launcher import launch_scraper
    launch_scraper()


def _run_drafter():
    logger.info("Scheduled job: generate_drafts")
    from server.services.ai_drafter import generate_all_drafts
    generate_all_drafts()


def _run_executor():
    from server.services.postiz_bridge import execute_due_posts
    execute_due_posts()
