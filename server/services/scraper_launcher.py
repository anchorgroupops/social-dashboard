"""Launches the Facebook scraper as an isolated subprocess."""
import subprocess
import sys
import logging
from pathlib import Path

logger = logging.getLogger("anchor.scraper")

PROJECT_ROOT = Path(__file__).parent.parent.parent


def launch_scraper():
    """Spawn scrape_facebook.py as a subprocess. Non-blocking to the main app."""
    script = PROJECT_ROOT / "executions" / "scrape_facebook.py"
    logger.info("Launching scraper subprocess...")

    try:
        result = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=300,  # 5 min max
        )

        if result.returncode == 0:
            logger.info("Scraper completed successfully")
            logger.info(result.stdout)
        else:
            logger.error(f"Scraper failed (exit {result.returncode})")
            logger.error(result.stderr)

    except subprocess.TimeoutExpired:
        logger.error("Scraper timed out after 5 minutes")
    except Exception as e:
        logger.error(f"Failed to launch scraper: {e}")
