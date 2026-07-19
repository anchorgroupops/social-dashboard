# CLAUDE.md — Social-Media-Dashboard

**North Star:** Give The Anchor Group a human-in-the-loop social media pipeline: discover relevant Facebook content, generate branded AI drafts, and let a manager approve and schedule posts — all from a single self-hosted dashboard.

The Anchor Group (real estate) social media dashboard scrapes Facebook for shareable content and generates AI-written post drafts via Gemini 2.5 Flash. A manager reviews and manually approves/schedules each post before it publishes — no automated posting without human sign-off.

---

## Operating Principles (Karpathy)
- **Data First**: define schemas and data contracts before writing code
- **Surgical Changes**: only touch what was explicitly asked — no unrequested cleanup
- **Simplicity First**: simplest working solution; no premature abstractions
- **Goal-Driven**: validate output against North Star before declaring done
- **One Task Per Message**: single clear purpose per prompt yields better results

---

## Stack
- **Backend**: Python 3.12, FastAPI, APScheduler, SQLite (WAL), Playwright
- **AI**: Gemini 2.5 Flash via `server/services/ai_drafter.py`
- **Frontend**: React + TypeScript (Vite + Tailwind CSS), dark mode
- **Scraper**: subprocess-isolated Playwright via `server/services/scraper_launcher.py`
- **DB**: `data/anchor_social.db` — WAL mode; session auth via `data/cookies.json`

---

## Project Structure
```
CLAUDE.md                        — this file; project overview, brand tokens, key rules
run.py                           — entry point: starts FastAPI + APScheduler
server/app.py                    — FastAPI app setup and router registration
server/config.py                 — env/config loading
server/database.py               — SQLite connection and schema helpers
server/models.py                 — Pydantic/SQLAlchemy models
server/routers/discovery.py      — FB content discovery endpoints
server/routers/drafts.py         — AI draft CRUD endpoints
server/routers/scheduler.py      — schedule/approve post endpoints
server/routers/health.py         — health check
server/services/ai_drafter.py    — Gemini 2.5 Flash draft generation
server/services/scraper_launcher.py — subprocess isolation for Playwright
server/services/postiz_bridge.py — Postiz integration (publishing bridge)
executions/                      — deterministic scraper scripts (subprocess only)
instructions/prompt-templates/   — SOP prompt templates for AI drafts
frontend/src/                    — React + TypeScript UI source
data/anchor_social.db            — SQLite database (WAL mode) — DO NOT COMMIT
data/cookies.json                — FB session cookies — DO NOT COMMIT
```

---

## Brand Tokens
Keep these consistent across all frontend components — do not change without explicit approval.

| Token | Hex | Role |
|---|---|---|
| Clear Water | `#046568` | 30% secondary (teal) |
| Pearl Aqua | `#82C8C3` | 10% accent (aqua) |
| Sandy Shore | `#F7ECE1` | text on dark (cream) |
| Dark Surface | `#0A1A1A` | 60% dominant (dark mode bg) |

---

## Working Rules
1. **Start the app**: `python run.py` from project root — this starts both FastAPI and APScheduler together.
2. **Scraper isolation**: always launch Playwright via `scraper_launcher.py` as a subprocess — never import or call scraper code in-process.
3. **HITL is mandatory**: no post may be published without a manual Approve + Schedule action in the UI.
4. **Deduplication**: scraped posts deduplicate on the `post_url` UNIQUE constraint — do not bypass or remove it.
5. **No em dashes**: AI-generated draft copy must never contain em dashes (--). Strip or replace before saving; do not add them to prompt templates.

---

## What NOT to Do
- Do not publish or schedule posts programmatically without a human approval step — no auto-posting under any circumstances.
- Do not commit `data/cookies.json`, `data/anchor_social.db`, or any `.env` files to version control.
- Do not run the Playwright scraper in-process — it must always be subprocess-isolated via `scraper_launcher.py`.
- Do not change brand color tokens without explicit approval — defined above, must stay consistent across frontend.
- Do not allow em dashes through in generated draft text or add them to prompt templates in `instructions/prompt-templates/`.

---

## Available Skills (global `~/.claude/skills/`)
- `n8n-workflow-reviewer` — structured 5-category audit of n8n workflow JSON
- `n8n-code-javascript` / `n8n-code-python` — Code node patterns and gotchas
- `n8n-expression-syntax` — Expression syntax reference and common mistakes
- `n8n-mcp-tools-expert` / `n8n-node-configuration` / `n8n-validation-expert` / `n8n-workflow-patterns` — Full n8n toolkit
- `audit-website-skill` — Website quality audit
- `infinite-memory` — Pinecone vector memory for long-term recall
- `front-end-qa-auditor` — Frontend quality review
- `session-wrap-up` — end-of-session ritual: store decisions to NotebookLM, update memory.md
- `dream` — nightly memory consolidation (auto-runs via .dream-pending flag)

---

## Self-Improvement Rule
When you make a mistake that should not repeat, update this file immediately with a rule to prevent it. Keep this file under 200 lines.


## Available Skills
- **/grill-me** — checkpoint-to-disk interview: extract plan/design from your head before building. One question at a time, every answer saved immediately.
