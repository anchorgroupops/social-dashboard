"""AI Drafter — sends scraped content to Gemini 2.5 Flash and saves drafts."""
import re
import logging
from server.database import SessionLocal
from server.models import DiscoveredContent, Draft
from server.config import settings

logger = logging.getLogger("anchor.drafter")

VIBES = {
    "fb_feed": (
        "You are a social media marketer for The Anchor Group, a Florida-based "
        "real estate team in Palm Coast. Generate a Facebook share commentary for "
        "the following post.\n\n"
        "Rules:\n"
        "- 1-3 sentences. Warm, friendly, community-focused.\n"
        "- Subtle nod to real estate or local lifestyle.\n"
        "- NO credit line. NO em dashes. Use emojis naturally (1-2 max).\n"
        "- Occasional anchor puns if fitting.\n"
        "- Match tone to the original post (somber, excited, serious, playful).\n"
        "- Output ONLY the commentary text, nothing else."
    ),
    "ig_story": (
        "You are a social media marketer for The Anchor Group. Generate an "
        "Instagram caption for the following shared content.\n\n"
        "Rules:\n"
        "- 2-4 sentences. Descriptive, lifestyle-focused, high energy.\n"
        "- Use paragraph breaks. NO em dashes. Natural emojis.\n"
        "- Must end with these three lines:\n"
        '  📷 Credit: {{page_name}}: {{page_link}}\n'
        '  🔗 See the original post: {{post_url}}\n'
        "  ❤️ Love seeing our community shine? Follow us for more Palm Coast "
        "happenings, events, and dream-home inspiration!\n"
        "- Output ONLY the caption text, nothing else."
    ),
    "professional": (
        "You are a professional real estate advisor at The Anchor Group, by LPT "
        "Realty. Generate a LinkedIn-style post about the following content.\n\n"
        "Rules:\n"
        "- 2-3 sentences. Polished, insightful.\n"
        "- Connect to local market value, community growth, or quality of life.\n"
        "- End with subtle CTA: Contact us at (386) 280-5374 or visit "
        "TheAnchor.Group.\n"
        "- NO em dashes. Minimal emojis (0-1).\n"
        "- Output ONLY the post text, nothing else."
    ),
}

# Simple scam detection patterns
SCAM_PATTERNS = [
    r"bit\.ly/",
    r"tinyurl\.com/",
    r"wire\s*transfer",
    r"send\s*(me\s*)?money",
    r"DM\s*me\s*for\s*(details|info|price)",
    r"free\s*(iphone|gift\s*card|giveaway)",
]


def is_suspicious(text: str) -> bool:
    if not text:
        return False
    for pattern in SCAM_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    return False


def call_gemini(system_prompt: str, user_content: str) -> str:
    """Call Gemini 2.5 Flash and return the generated text."""
    from google import genai

    client = genai.Client(api_key=settings.gemini_api_key)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=user_content,
        config=genai.types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.8,
            max_output_tokens=500,
        ),
    )
    return response.text.strip()


def generate_drafts_for_item(db, item: DiscoveredContent):
    """Generate 3 vibe drafts for a single discovered content item."""
    if is_suspicious(item.post_text):
        logger.warning(f"Suspicious content dismissed: {item.post_url}")
        item.status = "dismissed"
        db.commit()
        return

    user_content = f"Original post text:\n{item.post_text}\n\nPost URL: {item.post_url}"

    for vibe_name, system_prompt in VIBES.items():
        # Substitute template vars for ig_story
        prompt = system_prompt.replace("{{page_name}}", item.page_name or "")
        prompt = prompt.replace("{{page_link}}", item.page_link or "")
        prompt = prompt.replace("{{post_url}}", item.post_url or "")

        try:
            generated = call_gemini(prompt, user_content)
            draft = Draft(
                discovery_id=item.id,
                vibe=vibe_name,
                generated_text=generated,
                model_used="gemini-2.5-flash",
            )
            db.add(draft)
            logger.info(f"Generated {vibe_name} draft for discovery #{item.id}")
        except Exception as e:
            logger.error(f"Gemini error for {vibe_name} on #{item.id}: {e}")

    item.status = "drafted"
    db.commit()


def generate_all_drafts():
    """Process all 'new' discovered content."""
    db = SessionLocal()
    try:
        items = db.query(DiscoveredContent).filter(DiscoveredContent.status == "new").all()
        logger.info(f"Generating drafts for {len(items)} new items")
        for item in items:
            generate_drafts_for_item(db, item)
    finally:
        db.close()


def regenerate_single(discovery_id: int, vibe: str):
    """Regenerate a single vibe draft for one item."""
    db = SessionLocal()
    try:
        item = db.query(DiscoveredContent).filter(DiscoveredContent.id == discovery_id).first()
        if not item:
            return

        # Delete existing draft for this vibe
        db.query(Draft).filter(
            Draft.discovery_id == discovery_id,
            Draft.vibe == vibe,
        ).delete()
        db.commit()

        system_prompt = VIBES[vibe]
        prompt = system_prompt.replace("{{page_name}}", item.page_name or "")
        prompt = prompt.replace("{{page_link}}", item.page_link or "")
        prompt = prompt.replace("{{post_url}}", item.post_url or "")

        user_content = f"Original post text:\n{item.post_text}\n\nPost URL: {item.post_url}"
        generated = call_gemini(prompt, user_content)

        draft = Draft(
            discovery_id=discovery_id,
            vibe=vibe,
            generated_text=generated,
            model_used="gemini-2.5-flash",
        )
        db.add(draft)
        db.commit()
    finally:
        db.close()
