"""
Facebook scraper — runs as a subprocess, isolated from the main FastAPI process.

Usage:
    python -m executions.scrape_facebook

Flow:
    1. Load cookies (personal FB account)
    2. Visit the business page's "following" list to discover source pages
    3. Visit each followed page and scrape recent posts
    4. Upsert into discovered_content (dedup by post_url)

Reads: data/cookies.json, data/source_urls.json
Writes: discovered_content rows in data/anchor_social.db
"""
import json
import sys
import sqlite3
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PwTimeout


PROJECT_ROOT = Path(__file__).parent.parent
COOKIES_PATH = PROJECT_ROOT / "data" / "cookies.json"
CONFIG_PATH = PROJECT_ROOT / "data" / "source_urls.json"
DB_PATH = PROJECT_ROOT / "data" / "anchor_social.db"
CACHE_PATH = PROJECT_ROOT / "data" / "followed_pages_cache.json"


def load_cookies() -> list[dict]:
    if not COOKIES_PATH.exists():
        print("[SCRAPER] ERROR: cookies.json not found. Run setup first:")
        print("         python -m executions.setup_facebook_session")
        sys.exit(1)
    with open(COOKIES_PATH, "r") as f:
        return json.load(f)


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        return {"mode": "auto", "following_url": "", "max_posts_per_page": 3}
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)


def discover_followed_pages(page, following_url: str) -> list[dict]:
    """Visit the business page's Following list and extract all followed page URLs."""
    print(f"[SCRAPER] Discovering followed pages from {following_url}")

    try:
        page.goto(following_url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(4000)
    except PwTimeout:
        print("[SCRAPER] Timeout loading following page")
        return _load_cache()

    # Scroll to load all followed pages (Facebook lazy-loads them)
    prev_count = 0
    for i in range(20):  # Max 20 scrolls
        page.evaluate("window.scrollBy(0, 1500)")
        page.wait_for_timeout(2000)

        # Count current links to detect when we've loaded everything
        links = page.query_selector_all('a[href*="facebook.com/"]')
        if len(links) == prev_count and i > 2:
            break  # No new content loaded
        prev_count = len(links)

    # Extract page links from the following list
    # Facebook's following page shows profile links for each followed page
    followed = []
    seen_urls = set()

    # Look for links within the main content area
    all_links = page.query_selector_all('a[role="link"][href*="facebook.com/"]')
    if not all_links:
        # Fallback: broader selector
        all_links = page.query_selector_all('a[href*="facebook.com/"]')

    for link in all_links:
        href = link.get_attribute("href") or ""
        text = link.inner_text().strip()

        # Skip non-page links (login, help, settings, self, etc.)
        if not href or not text:
            continue
        if any(skip in href for skip in [
            "/login", "/help", "/settings", "/privacy", "/policies",
            "/groups/", "/events/", "/watch/", "/marketplace/",
            "/AnchorGrouplpt",  # Skip self
            "?", "#",
        ]):
            continue

        # Normalize URL
        clean_url = href.split("?")[0].rstrip("/")
        if clean_url in seen_urls:
            continue

        # Must look like a page URL (facebook.com/PageName)
        parts = clean_url.replace("https://www.facebook.com/", "").replace("https://facebook.com/", "")
        if "/" in parts or not parts:
            continue  # Skip deep links

        seen_urls.add(clean_url)
        followed.append({
            "name": text[:100],  # Cap name length
            "url": clean_url,
        })

    print(f"[SCRAPER] Discovered {len(followed)} followed pages")

    # Cache the results so we have a fallback if discovery fails next time
    if followed:
        _save_cache(followed)

    return followed


def _save_cache(pages: list[dict]):
    with open(CACHE_PATH, "w") as f:
        json.dump({"cached_at": datetime.utcnow().isoformat(), "pages": pages}, f, indent=2)


def _load_cache() -> list[dict]:
    if CACHE_PATH.exists():
        with open(CACHE_PATH, "r") as f:
            data = json.load(f)
            print(f"[SCRAPER] Using cached following list from {data.get('cached_at', 'unknown')}")
            return data.get("pages", [])
    return []


def upsert_post(cursor: sqlite3.Cursor, post: dict) -> bool:
    """Insert or ignore (dedup by post_url)."""
    cursor.execute(
        """INSERT OR IGNORE INTO discovered_content
           (source_url, post_url, post_text, image_urls, page_name, page_link, scraped_at, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            post["source_url"],
            post["post_url"],
            post.get("post_text"),
            json.dumps(post.get("image_urls", [])),
            post.get("page_name"),
            post.get("page_link"),
            datetime.utcnow().isoformat(),
            "new",
        ),
    )
    return cursor.rowcount > 0


def scrape_page(page, source: dict, max_posts: int = 3) -> list[dict]:
    """Scrape a single Facebook page for recent posts."""
    url = source["url"]
    posts = []

    print(f"[SCRAPER] Visiting {source['name']} ({url})")
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(3000)
    except PwTimeout:
        print(f"[SCRAPER] Timeout loading {url}, skipping")
        return posts

    # Scroll to load posts
    for _ in range(3):
        page.evaluate("window.scrollBy(0, 1000)")
        page.wait_for_timeout(1500)

    # Extract articles
    articles = page.query_selector_all('div[role="article"]')
    print(f"[SCRAPER]   Found {len(articles)} articles")

    for article in articles[:max_posts]:
        try:
            post = extract_post(article, source)
            if post and post.get("post_url"):
                posts.append(post)
        except Exception as e:
            print(f"[SCRAPER]   Error extracting post: {e}")
            continue

    return posts


def extract_post(article, source: dict) -> dict | None:
    """Extract text, images, and link from a single article element."""
    # Get post text
    post_text = ""
    text_divs = article.query_selector_all(
        '[data-ad-preview="message"], [data-ad-comet-preview="message"]'
    )
    if text_divs:
        post_text = text_divs[0].inner_text()
    else:
        post_text = article.inner_text()
        lines = post_text.strip().split("\n")
        post_text = "\n".join(lines[:15])

    if not post_text or len(post_text.strip()) < 10:
        return None

    # Get images (skip profile pics, emojis, icons)
    image_urls = []
    imgs = article.query_selector_all("img")
    for img in imgs:
        src = img.get_attribute("src") or ""
        if "scontent" in src and "emoji" not in src:
            # Skip tiny images (likely icons/profile pics)
            width = img.get_attribute("width")
            if width and int(width) < 50:
                continue
            image_urls.append(src)

    # Get post link
    post_url = ""
    link_selectors = [
        'a[href*="/posts/"]',
        'a[href*="/permalink/"]',
        'a[href*="/photos/"]',
    ]
    for selector in link_selectors:
        links = article.query_selector_all(selector)
        if links:
            href = links[0].get_attribute("href") or ""
            post_url = href.split("?")[0]
            if not post_url.startswith("http"):
                post_url = f"https://www.facebook.com{post_url}"
            break

    if not post_url:
        # Fallback: look for any link with /posts/ or /permalink/
        for link in article.query_selector_all("a[href]"):
            href = link.get_attribute("href") or ""
            if "/posts/" in href or "/permalink/" in href:
                post_url = href.split("?")[0]
                if not post_url.startswith("http"):
                    post_url = f"https://www.facebook.com{post_url}"
                break

    if not post_url:
        return None

    return {
        "source_url": source["url"],
        "post_url": post_url,
        "post_text": post_text.strip(),
        "image_urls": image_urls,
        "page_name": source.get("name", ""),
        "page_link": source.get("url", ""),
    }


def main():
    cookies = load_cookies()
    config = load_config()
    max_posts = config.get("max_posts_per_page", 3)

    # Ensure DB table exists
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS discovered_content (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_url TEXT NOT NULL,
            post_url TEXT UNIQUE NOT NULL,
            post_text TEXT,
            image_urls TEXT,
            page_name TEXT,
            page_link TEXT,
            scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'new'
        )
    """)
    conn.commit()

    total_new = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        )
        context.add_cookies(cookies)
        pw_page = context.new_page()

        # Step 1: Discover pages to scrape
        sources = []
        if config.get("mode") == "auto" and config.get("following_url"):
            sources = discover_followed_pages(pw_page, config["following_url"])

        # Add any manual sources
        manual = config.get("manual_sources", [])
        if manual:
            sources.extend(manual)

        if not sources:
            # Try cache as last resort
            sources = _load_cache()

        if not sources:
            print("[SCRAPER] No sources found. Add sources or check following_url config.")
            browser.close()
            conn.close()
            sys.exit(1)

        print(f"[SCRAPER] Scraping {len(sources)} pages (max {max_posts} posts each)")

        # Step 2: Scrape each page
        for source in sources:
            if not source.get("url"):
                continue
            posts = scrape_page(pw_page, source, max_posts)
            cursor = conn.cursor()
            for post in posts:
                was_new = upsert_post(cursor, post)
                if was_new:
                    total_new += 1
            conn.commit()
            print(f"[SCRAPER]   {source['name']}: {len(posts)} found, {total_new} new total")

        browser.close()

    conn.close()
    print(f"\n[SCRAPER] Done. {total_new} new posts saved across {len(sources)} pages.")
    sys.exit(0)


if __name__ == "__main__":
    main()
