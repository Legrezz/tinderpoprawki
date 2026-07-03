"""AI-generated daily dating tip via OpenRouter (with pool fallback)."""
import json
import os
from typing import Optional

import httpx

from services.openrouter_client import OPENROUTER_BASE_URL, _log_debug

TIP_SCHEMA = {
    "name": "daily_tip",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "topic": {"type": "string", "description": "one of: mbti, attachment, ghosting, opener, profile, conversation, redflags, photos"},
            "title": {"type": "string", "description": "Short catchy title, max 80 chars"},
            "body": {"type": "string", "description": "120-200 words. Concrete, evidence-based, actionable. Address the reader directly."},
            "cta": {"type": "string", "description": "Single line call-to-action that leads the user to open the AI Dating Coach app and run an analysis."},
        },
        "required": ["topic", "title", "body", "cta"],
    },
}

TOPICS = ["mbti", "attachment", "ghosting", "opener", "profile", "conversation", "redflags", "photos"]


async def generate_tip(language: str, topic_hint: Optional[str] = None) -> Optional[dict]:
    """Generate a daily tip via OpenRouter. Returns None on failure (caller falls back to pool)."""
    api_key = os.environ.get("OPENROUTER_API_KEY", "")
    if not api_key:
        return None
    model = os.environ.get("OPENROUTER_MODEL_TEXT", "deepseek/deepseek-chat-v3-0324")
    lang_label = "Polish" if language == "pl" else "English"
    topic = topic_hint or "your choice from: mbti, attachment, ghosting, opener, profile, conversation, redflags, photos"

    system = (
        "You are 'AI Dating Coach' producing daily 1-tip emails for users of an AI-powered dating analyzer. "
        f"Output language: {lang_label}. Tone: confident, smart, non-cringe. Avoid generic platitudes. "
        "Cite a concrete pattern, name a psychology concept if relevant, give an actionable instruction. "
        "Never moralize. End with a CTA that hints at running an analysis in the app."
    )
    user = (
        f"Write today's tip. Topic: {topic}. Title ≤80 chars. Body 120-200 words. "
        "Return strict JSON matching the schema."
    )

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "response_format": {"type": "json_schema", "json_schema": TIP_SCHEMA},
        "temperature": 0.9,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://dating-coach.local",
        "X-Title": "AI Dating Coach Daily Tip",
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(f"{OPENROUTER_BASE_URL}/chat/completions", json=payload, headers=headers)
    except httpx.HTTPError as e:
        _log_debug(f"[daily-tip] transport: {e}")
        return None
    if resp.status_code != 200:
        _log_debug(f"[daily-tip] HTTP {resp.status_code}: {resp.text[:200]}")
        return None
    try:
        content = resp.json()["choices"][0]["message"]["content"]
    except Exception as e:
        _log_debug(f"[daily-tip] malformed: {e}")
        return None
    if isinstance(content, list):
        content = "".join(seg.get("text", "") for seg in content if isinstance(seg, dict))
    cleaned = (content or "").strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()
    try:
        tip = json.loads(cleaned)
    except json.JSONDecodeError as e:
        _log_debug(f"[daily-tip] json parse: {e}")
        return None
    # add a synthetic id so the audit log can dedupe
    tip["id"] = f"ai-{language}-{tip.get('topic','unknown')}-{abs(hash(tip.get('title','')))%99999}"
    return tip
