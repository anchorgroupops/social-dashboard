"""
Anchor Social OS — Entry Point

Starts the FastAPI server with APScheduler background jobs.
Usage: python run.py
"""
import logging
import uvicorn
from server.app import create_app
from schedules.jobs import create_scheduler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("anchor")

app = create_app()

# Start APScheduler
scheduler = create_scheduler()
scheduler.start()
logger.info("APScheduler started with jobs: scrape_sources, generate_drafts, execute_posts")


if __name__ == "__main__":
    uvicorn.run(
        "run:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
