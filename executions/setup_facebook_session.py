"""
Facebook Session Setup — Run this once to log in and save cookies.

Usage: python -m executions.setup_facebook_session

This opens a visible browser window. Log into the Team Facebook Business
account, then close the browser. Cookies are saved automatically.
"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

COOKIES_PATH = Path(__file__).parent.parent / "data" / "cookies.json"


def main():
    print("Opening Facebook login...")
    print("1. Log into the Team Facebook Business account")
    print("2. Once logged in and you see the feed, CLOSE the browser window")
    print("   Cookies will be saved automatically.\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # Visible browser
        context = browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()
        page.goto("https://www.facebook.com/login")

        # Wait for user to log in and navigate (up to 5 minutes)
        try:
            page.wait_for_url("**/facebook.com/**", timeout=300000)
            # Give extra time for full load after login
            page.wait_for_timeout(5000)
        except Exception:
            pass

        # Save cookies
        cookies = context.cookies()
        COOKIES_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(COOKIES_PATH, "w") as f:
            json.dump(cookies, f, indent=2)

        browser.close()

    print(f"\nCookies saved ({len(cookies)} entries)")
    print("Session setup complete. You can now run the scraper.")


if __name__ == "__main__":
    main()
