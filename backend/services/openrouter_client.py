"""OpenRouter client for AI Dating Coach.

Handles both text-only requests (DeepSeek) and vision requests (GPT-4o-mini).
"""
import os
import json
import base64
import logging
from pathlib import Path
from typing import Any, Optional

import httpx

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEBUG_LOG = Path(__file__).resolve().parent.parent / "data" / "debug.log"
DEBUG_LOG.parent.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("openrouter")


def _log_debug(msg: str) -> None:
    try:
        with DEBUG_LOG.open("a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass


REPORT_SCHEMA = {
    "name": "dating_coach_report",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "title": {"type": "string"},
            "summary": {"type": "string"},
            "scores": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "response_chance": {"type": "integer", "minimum": 0, "maximum": 100},
                    "interest": {"type": "integer", "minimum": 0, "maximum": 100},
                    "meeting_chance": {"type": "integer", "minimum": 0, "maximum": 100},
                    "chemistry": {"type": "integer", "minimum": 0, "maximum": 100},
                    "ghosting_risk": {"type": "integer", "minimum": 0, "maximum": 100},
                    "profile_strength": {"type": "integer", "minimum": 0, "maximum": 100},
                    "photo_quality": {"type": "integer", "minimum": 0, "maximum": 100},
                    "bio_quality": {"type": "integer", "minimum": 0, "maximum": 100},
                },
                "required": [
                    "response_chance", "interest", "meeting_chance", "chemistry",
                    "ghosting_risk", "profile_strength", "photo_quality", "bio_quality",
                ],
            },
            "positive_signals": {"type": "array", "items": {"type": "string"}},
            "negative_signals": {"type": "array", "items": {"type": "string"}},
            "diagnosis": {"type": "string"},
            "next_step": {"type": "string"},
            "message_suggestions": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "safe": {"type": "string"},
                    "casual": {"type": "string"},
                    "flirty": {"type": "string"},
                    "specific": {"type": "string"},
                },
                "required": ["safe", "casual", "flirty", "specific"],
            },
            "donts": {"type": "array", "items": {"type": "string"}},
            "profile_tips": {"type": "array", "items": {"type": "string"}},
        },
        "required": [
            "title", "summary", "scores", "positive_signals", "negative_signals",
            "diagnosis", "next_step", "message_suggestions", "donts", "profile_tips",
        ],
    },
}


def build_system_prompt(language: str, no_pressure: bool, more_flirty: bool) -> str:
    lang_label = "Polish" if language == "pl" else "English"
    tone_notes = []
    if no_pressure:
        tone_notes.append("Use a low-pressure, non-needy tone. Avoid sounding desperate.")
    if more_flirty:
        tone_notes.append("Lean into playful, flirty wording in the suggested messages.")
    tone_text = " ".join(tone_notes) if tone_notes else "Use a balanced, confident tone."

    return (
        f"You are 'AI Dating Coach', an expert dating advisor analyzing conversations "
        f"and profiles from dating apps (Tinder/Bumble/Hinge style). "
        f"You produce HONEST, DATA-DRIVEN analyses. {tone_text} "
        f"All textual fields in your JSON response MUST be written in {lang_label}. "
        f"Scores are integers 0-100. 'ghosting_risk' is the probability the conversation "
        f"dies (higher = worse). All message_suggestions must be short (1-3 sentences), "
        f"natural, and ready to send. 'donts' lists behaviors to avoid. 'profile_tips' "
        f"gives actionable improvements. Be specific, never generic."
    )


def build_user_content(
    mode: str,
    contact_name: str,
    text: str,
    image_b64_list: list[str],
) -> Any:
    mode_label = {
        "conversation": "CONVERSATION ANALYSIS",
        "profile": "PROFILE ANALYSIS",
        "photos": "PHOTOS ANALYSIS",
        "full": "FULL ANALYSIS (profile + photos + conversation)",
    }.get(mode, "ANALYSIS")

    prompt_text = (
        f"Mode: {mode_label}\n"
        f"Contact: {contact_name or '(unnamed)'}\n\n"
        f"User-provided context / conversation:\n"
        f"---\n{text or '(none — analyze attached image(s) only)'}\n---\n\n"
        f"Return a detailed JSON report following the schema. Tailor advice to the mode."
    )

    if not image_b64_list:
        return prompt_text

    content = [{"type": "text", "text": prompt_text}]
    for b64 in image_b64_list:
        content.append({
            "type": "image_url",
            "image_url": {"url": b64},
        })
    return content


async def call_openrouter(
    *,
    mode: str,
    contact_name: str,
    text: str,
    image_b64_list: list[str],
    language: str,
    no_pressure: bool,
    more_flirty: bool,
) -> dict:
    api_key = os.environ["OPENROUTER_API_KEY"]
    model_text = os.environ.get("OPENROUTER_MODEL_TEXT", "deepseek/deepseek-chat-v3-0324")
    model_vision = os.environ.get("OPENROUTER_MODEL_VISION", "openai/gpt-4o-mini")

    has_image = len(image_b64_list) > 0
    model = model_vision if has_image else model_text

    system_prompt = build_system_prompt(language, no_pressure, more_flirty)
    user_content = build_user_content(mode, contact_name, text, image_b64_list)

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": REPORT_SCHEMA,
        },
        "temperature": 0.7,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://dating-coach.local",
        "X-Title": "AI Dating Coach",
    }

    _log_debug(f"[openrouter] model={model} mode={mode} lang={language} images={len(image_b64_list)}")

    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(
                f"{OPENROUTER_BASE_URL}/chat/completions",
                headers=headers,
                json=payload,
            )
    except httpx.HTTPError as e:
        _log_debug(f"[openrouter] transport error: {e}")
        raise RuntimeError(f"OpenRouter transport error: {e}")

    if resp.status_code != 200:
        body = resp.text[:500]
        _log_debug(f"[openrouter] status={resp.status_code} body={body}")
        raise RuntimeError(f"OpenRouter HTTP {resp.status_code}: {body}")

    data = resp.json()
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as e:
        _log_debug(f"[openrouter] malformed response: {data}")
        raise RuntimeError(f"Malformed OpenRouter response: {e}")

    if isinstance(content, list):
        # Some models return content as list of segments
        content = "".join(seg.get("text", "") for seg in content if isinstance(seg, dict))

    if not isinstance(content, str):
        raise RuntimeError("OpenRouter returned non-string content")

    # Clean potential markdown code fences
    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[: -3]
        cleaned = cleaned.strip()
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()

    try:
        report = json.loads(cleaned)
    except json.JSONDecodeError as e:
        _log_debug(f"[openrouter] json decode failed: {e} content={content[:500]}")
        raise RuntimeError(f"AI returned invalid JSON: {e}")

    return report
