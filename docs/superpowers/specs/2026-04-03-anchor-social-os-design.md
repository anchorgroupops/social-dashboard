# Anchor Group Social Media OS — Design Spec

**Date:** 2026-04-03
**Status:** Draft
**Author:** Joel + Claude
**Architecture:** Approach C — FastAPI + APScheduler Workers with subprocess isolation

---

## 1. Overview

A self-hosted dashboard that scrapes Facebook for shareable community content, generates AI drafts using Gemini 2.5 Flash, and allows a manager to review, edit, and schedule posts across FB, IG, and LinkedIn. Designed to run on a Raspberry Pi.

**Core principle:** No posts go live without manual "Approve" or "Schedule" clicks (Human-in-the-Loop).

### Tech Stack
- **Backend:** FastAPI (Python 3.11+)
- **Frontend:** React 18 + Tailwind CSS 3 (dark mode)
- **Database:** SQLite with WAL mode
- **Scraping:** Playwright (headless Chromium, subprocess-isolated)
- **AI:** Google Gemini 2.5 Flash
- **Scheduling:** APScheduler (in-process)
- **Publishing:** Postiz (self-hosted, future bridge)

### Target Demographics
- Women, age 35-64 (per Facebook Business insights)
- Palm Coast / Flagler County / Central Florida market

---

## 2. Project Structure

Follows Jack Roberts' three-layer architecture: instructions (SOPs) / navigation (API) / executions (scripts).

```
anchor-social-os/
├── claude.md                     # Project constitution
├── .env                          # GEMINI_API_KEY, DB_PATH, etc.
├── .gitignore
├── requirements.txt
├── run.py                        # Entry point: uvicorn + APScheduler boot
│
├── instructions/                 # SOPs as markdown
│   ├── event-share-sop.md
│   ├── brand-voice.md
│   └── prompt-templates/
│       ├── fb-share.md
│       ├── ig-caption.md
│       └── professional.md
│
├── server/                       # FastAPI (navigation layer)
│   ├── __init__.py
│   ├── app.py                    # FastAPI factory, CORS, static mount
│   ├── config.py                 # Settings from .env
│   ├── database.py               # SQLite + WAL mode setup
│   ├── models.py                 # SQLAlchemy + Pydantic models
│   ├── routers/
│   │   ├── discovery.py          # CRUD for scraped content
│   │   ├── drafts.py             # CRUD for AI drafts, trigger generation
│   │   ├── scheduler.py          # CRUD for scheduled posts
│   │   └── health.py             # System health + scraper status
│   └── services/
│       ├── ai_drafter.py         # Gemini 2.5 Flash integration
│       ├── scraper_launcher.py   # Spawns scraper as subprocess
│       └── postiz_bridge.py      # Future: POST to Postiz API
│
├── executions/                   # Deterministic scripts (tools layer)
│   ├── scrape_facebook.py        # Playwright scraper (subprocess)
│   ├── generate_drafts.py        # Raw content → Gemini → drafts
│   └── export_scheduled.py       # Export approved posts for Postiz
│
├── temporary/                    # Scraped image cache, intermediaries
│   └── .gitkeep
│
├── data/
│   ├── anchor_social.db          # SQLite database
│   ├── cookies.json              # Team FB session (gitignored)
│   └── source_urls.json          # Facebook pages to scrape
│
├── frontend/                     # React + Tailwind SPA
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   ├── src/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   ├── api/
│   │   │   └── client.ts         # Fetch wrappers
│   │   ├── components/
│   │   │   ├── Layout.tsx        # Dark shell, sidebar, topbar
│   │   │   ├── DigestCard.tsx    # Original vs. AI drafts
│   │   │   ├── DraftEditor.tsx   # Inline editing
│   │   │   ├── SchedulePicker.tsx
│   │   │   ├── ApproveButton.tsx
│   │   │   └── StatusPulse.tsx   # Idle/Working/Error indicator
│   │   ├── pages/
│   │   │   ├── DailyDigest.tsx   # Main card grid view
│   │   │   ├── Scheduled.tsx     # Approved post queue
│   │   │   └── Settings.tsx      # Source URLs, schedule config
│   │   └── styles/
│   │       └── globals.css
│   └── dist/                     # Built output, served by FastAPI
│
└── schedules/
    └── jobs.py                   # APScheduler job definitions
```

---

## 3. Database Schema

SQLite with WAL mode enabled for concurrent read support.

### 3.1 discovered_content

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | Auto-increment |
| source_url | TEXT NOT NULL | Facebook page URL scraped from |
| post_url | TEXT UNIQUE NOT NULL | Canonical post URL (dedup key) |
| post_text | TEXT | Original post text |
| image_urls | TEXT | JSON array of image URLs |
| page_name | TEXT | Original page name |
| page_link | TEXT | Original page link |
| scraped_at | TIMESTAMP | Default CURRENT_TIMESTAMP |
| status | TEXT | 'new' / 'drafted' / 'dismissed' |

### 3.2 drafts

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | Auto-increment |
| discovery_id | INTEGER FK | References discovered_content(id) |
| vibe | TEXT NOT NULL | 'fb_feed' / 'ig_story' / 'professional' |
| generated_text | TEXT NOT NULL | Raw AI output |
| model_used | TEXT | Default 'gemini-2.5-flash' |
| created_at | TIMESTAMP | Default CURRENT_TIMESTAMP |
| edited_text | TEXT | Manager's edits (NULL = untouched) |
| status | TEXT | 'pending' / 'approved' / 'rejected' |

### 3.3 scheduled_posts

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | Auto-increment |
| draft_id | INTEGER FK | References drafts(id) |
| platform | TEXT NOT NULL | 'facebook' / 'instagram' / 'linkedin' |
| scheduled_time | TIMESTAMP NOT NULL | When to publish |
| image_urls | TEXT | JSON array of images to attach |
| final_text | TEXT NOT NULL | Approved/edited text |
| status | TEXT | 'queued' / 'sent' / 'failed' / 'cancelled' |
| postiz_job_id | TEXT | Postiz response ID (future) |
| sent_at | TIMESTAMP | Actual send time |
| error_message | TEXT | Error details if failed |
| created_at | TIMESTAMP | Default CURRENT_TIMESTAMP |

**Dedup:** `post_url UNIQUE` constraint on discovered_content — scraper upserts, never duplicates.

---

## 4. Discovery Engine (Playwright Scraper)

### 4.1 Execution Flow

1. APScheduler fires `scrape_sources` job (default: daily 7:00 AM ET)
2. `scraper_launcher.py` spawns `executions/scrape_facebook.py` as a subprocess
3. Script loads `data/cookies.json` (Team FB Business session)
4. Launches Playwright headless Chromium
5. Visits each URL in `data/source_urls.json`
6. For each page: scrolls to load recent posts, extracts content
7. Upserts into `discovered_content` (skip if `post_url` exists)
8. Exits with status code — parent logs success/failure

### 4.2 Facebook Session Management

- **Setup:** Manual login via `playwright codegen facebook.com` → export `cookies.json`
- **Runtime:** `context.add_cookies(json.load(open('data/cookies.json')))`
- **Expiry:** If cookies fail → scraper logs error, health endpoint returns `session_expired`, dashboard shows warning banner
- **Account:** Team Facebook Business page login (single session)

### 4.3 DOM Extraction Strategy

Facebook's DOM changes frequently. Resilient selectors:

- Post container: `div[role="article"]`
- Post text: innerText on the post body div
- Images: `img[src]` within the article container
- Post link: timestamp anchor `a[href*="/posts/"]` or `a[href*="/permalink/"]`
- Page name: profile link text within the post header

### 4.4 Source URL Configuration

`data/source_urls.json`:
```json
[
  {
    "name": "Flagler County News",
    "url": "https://www.facebook.com/FlaglerCountyNews",
    "max_posts": 5
  },
  {
    "name": "Palm Coast Community",
    "url": "https://www.facebook.com/PalmCoastCommunity",
    "max_posts": 5
  }
]
```

Manager can add/remove sources via the Settings page.

---

## 5. AI Drafter (Gemini 2.5 Flash)

### 5.1 Execution Flow

1. Triggered after scraping completes, or manually via API (`POST /api/drafts/generate`)
2. Fetches all `discovered_content` where `status = 'new'`
3. For each item, runs scam check (suspicious URLs → `status = 'dismissed'`)
4. Sends 3 requests to Gemini with vibe-specific system prompts
5. Saves each response as a row in `drafts`
6. Updates `discovered_content.status` to `'drafted'`

### 5.2 System Prompts by Vibe

**fb_feed** (Standard FB share — matches existing SOP):
> You are a social media marketer for The Anchor Group, a Florida-based real estate team in Palm Coast. Generate a Facebook share commentary for this post.
> Rules: 1-3 sentences. Warm, friendly, community-focused. Subtle nod to real estate or local lifestyle. NO credit line. NO em dashes (the "\u2014" character). Use emojis naturally (1-2 max). Occasional anchor puns if fitting. Match tone to the original post (somber, excited, serious, playful).

**ig_story** (High energy IG caption):
> You are a social media marketer for The Anchor Group. Generate an Instagram caption for this shared content.
> Rules: 2-4 sentences. Descriptive, lifestyle-focused, high energy. Use paragraph breaks. NO em dashes. Natural emojis. Must end with:
> 📷 Credit: {page_name}: {page_link}
> 🔗 See the original post: {post_url}
> ❤️ Love seeing our community shine? Follow us for more Palm Coast happenings, events, and dream-home inspiration!

**professional** (LinkedIn/closing style):
> You are a professional real estate advisor at The Anchor Group, by LPT Realty. Generate a LinkedIn-style post about this content.
> Rules: 2-3 sentences. Polished, insightful. Connect to local market value, community growth, or quality of life. End with subtle CTA: Contact us at (386) 280-5374 or visit TheAnchor.Group. NO em dashes. Minimal emojis (0-1).

### 5.3 Scam Detection

Before drafting, check if post text contains:
- Shortened URLs (bit.ly, tinyurl, etc.) without recognizable domains
- Known scam patterns (wire transfer, "DM me", suspicious giveaways)
- External links to non-verified domains

If flagged: set `status = 'dismissed'`, skip drafting, log reason.

---

## 6. Manager Dashboard (React UI)

### 6.1 Dark Mode Brand Adaptation

The brand's 60-30-10 rule inverted for a dark admin dashboard:

| Role | Color | Token | Usage |
|------|-------|-------|-------|
| 60% Dominant | `#0A1A1A` | `anchor-dark` | Page background, main surfaces |
| 30% Secondary | `#046568` | `anchor-teal` | Cards, sidebar, nav, borders |
| 10% Accent | `#82C8C3` | `anchor-aqua` | Buttons, badges, active states, links |
| Primary text | `#F7ECE1` | `anchor-sand` | Body text, labels |
| Headings | `#FFFFFF` | white | Page titles, card headers |

Typography (web equivalents):
- Headings: Serif stack (Playfair Display as Collier proxy, fallback Georgia)
- Body/subheads: Inter (Dax Pro proxy, clean sans-serif)

### 6.2 Pages

**Daily Digest (`/`)** — Main view
- Card grid of today's scraped content
- Each DigestCard has:
  - Left panel: Original post (text excerpt + image thumbnail)
  - Right panel: Tabbed vibes (FB Feed | IG Story | Professional)
  - Each tab: read-only text → click "Edit" → inline textarea
  - Action row: [Approve & Schedule] [Reject] [Regenerate]
- Filter bar: date picker, status filter (new/drafted/approved)
- StatusPulse in top bar: Idle / Scraping / Drafting / Error

**Scheduled Queue (`/scheduled`)** — Approved posts
- Table sorted by scheduled_time
- Columns: Platform, Preview Text, Scheduled Time, Status, Actions
- Status badges: Queued (aqua), Sent (green), Failed (red), Cancelled (gray)
- Actions: Cancel (queued only), Retry (failed only)

**Settings (`/settings`)**
- Source URLs: add/remove/reorder Facebook pages to scrape
- Schedule: time picker for daily scrape (default 7:00 AM)
- Session health: green/red indicator for cookies.json validity
- Manual trigger buttons: [Run Scraper Now] [Generate Drafts Now]

### 6.3 Key Components

| Component | Purpose |
|-----------|---------|
| `Layout` | Dark shell with sidebar nav + top bar |
| `DigestCard` | Original content vs. AI drafts comparison |
| `DraftEditor` | Inline contentEditable with save/cancel |
| `SchedulePicker` | Date + time + platform checkboxes modal |
| `ApproveButton` | Opens SchedulePicker, then POSTs to API |
| `StatusPulse` | Animated dot + label showing system state |

---

## 7. Execution & Postiz Bridge

### 7.1 APScheduler Jobs

| Job ID | Schedule | Action |
|--------|----------|--------|
| `scrape_sources` | Daily 7:00 AM ET | Spawn `scrape_facebook.py` subprocess |
| `generate_drafts` | Daily 7:30 AM ET | Run `generate_drafts.py` |
| `execute_posts` | Every 5 minutes | Check `scheduled_posts` for due items |

### 7.2 Post Execution Flow

1. `execute_posts` queries: `SELECT * FROM scheduled_posts WHERE scheduled_time <= NOW() AND status = 'queued'`
2. For each post:
   - **MVP (no Postiz):** Mark as `status = 'sent'`, log to console (dry-run mode)
   - **With Postiz:** POST to `http://postiz-host:5000/api/posts` with platform, text, images
3. On success: `status = 'sent'`, `sent_at = NOW()`
4. On failure: `status = 'failed'`, `error_message` populated
5. No automatic retries — HITL constraint (manual retry via dashboard)

### 7.3 Postiz Integration Plan

Postiz is a self-hosted social media scheduler (MIT licensed) that handles OAuth to FB/IG/LinkedIn.

- Deploy Postiz on same Pi or separate machine on LAN
- Configure FB/IG/LinkedIn OAuth tokens in Postiz admin
- `postiz_bridge.py` handles: POST new posts, GET post status, DELETE cancelled posts
- Bridge is behind a feature flag — disabled until Postiz is deployed

---

## 8. API Endpoints

### Discovery
- `GET /api/discovery` — List scraped content (filterable by status, date)
- `GET /api/discovery/{id}` — Single item with related drafts
- `POST /api/discovery/scrape` — Trigger manual scrape
- `PATCH /api/discovery/{id}` — Update status (dismiss)

### Drafts
- `GET /api/drafts` — List drafts (filterable by vibe, status)
- `GET /api/drafts/{id}` — Single draft
- `POST /api/drafts/generate` — Trigger AI generation for new content
- `PUT /api/drafts/{id}` — Update edited_text, status
- `POST /api/drafts/{id}/regenerate` — Re-run AI for single item

### Scheduled Posts
- `GET /api/scheduled` — List scheduled posts (filterable by status, platform)
- `POST /api/scheduled` — Create (from approved draft + schedule time + platform)
- `PATCH /api/scheduled/{id}` — Update time, cancel
- `POST /api/scheduled/{id}/retry` — Retry failed post

### System
- `GET /api/health` — DB status, scraper status, session health, last scrape time

---

## 9. Constraints & Decisions

1. **HITL mandatory:** Nothing publishes without explicit Approve + Schedule
2. **Single FB session:** Team Business account only, stored in `cookies.json` (gitignored)
3. **Pi-optimized:** SQLite (no Postgres), single process entry point, subprocess isolation for heavy tasks
4. **Dry-run default:** Post execution logs but doesn't actually publish until Postiz bridge is configured
5. **No auto-retry:** Failed posts require manual retry (prevents spam)
6. **Dedup by post_url:** Same post scraped twice = no duplicate rows
7. **WAL mode:** Enables concurrent reads while scraper writes
