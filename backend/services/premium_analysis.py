"""Premium 'Deep Profile' analysis - extended schema with MBTI, attachment style,
red/green flags, compatibility, long-term prediction, approach strategy, and tags.
"""
import os
import json
from typing import Any

import httpx

from .openrouter_client import _log_debug

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

PREMIUM_SCHEMA = {
    "name": "premium_dating_report",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "title": {"type": "string"},
            "summary": {"type": "string"},
            "tags": {
                "type": "array",
                "items": {"type": "string"},
                "description": "5-10 short SEO/web-search-friendly tags",
            },
            "personality": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "mbti_guess": {"type": "string", "description": "Best MBTI guess (e.g. 'ENFP') with confidence note"},
                    "big_five": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "openness": {"type": "integer", "minimum": 0, "maximum": 100},
                            "conscientiousness": {"type": "integer", "minimum": 0, "maximum": 100},
                            "extraversion": {"type": "integer", "minimum": 0, "maximum": 100},
                            "agreeableness": {"type": "integer", "minimum": 0, "maximum": 100},
                            "neuroticism": {"type": "integer", "minimum": 0, "maximum": 100},
                        },
                        "required": ["openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism"],
                    },
                    "description": {"type": "string"},
                    "communication_style": {"type": "string"},
                    "core_values": {"type": "array", "items": {"type": "string"}},
                    "love_language": {"type": "string"},
                },
                "required": ["mbti_guess", "big_five", "description", "communication_style", "core_values", "love_language"],
            },
            "attachment_style": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "type": {"type": "string", "description": "secure / anxious / avoidant / disorganized"},
                    "confidence": {"type": "integer", "minimum": 0, "maximum": 100},
                    "evidence": {"type": "string"},
                    "implications": {"type": "string"},
                },
                "required": ["type", "confidence", "evidence", "implications"],
            },
            "red_flags": {"type": "array", "items": {"type": "string"}},
            "green_flags": {"type": "array", "items": {"type": "string"}},
            "compatibility": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "score": {"type": "integer", "minimum": 0, "maximum": 100},
                    "strengths": {"type": "array", "items": {"type": "string"}},
                    "friction_points": {"type": "array", "items": {"type": "string"}},
                    "verdict": {"type": "string"},
                },
                "required": ["score", "strengths", "friction_points", "verdict"],
            },
            "long_term_prediction": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "relationship_potential": {"type": "integer", "minimum": 0, "maximum": 100},
                    "short_fling_likelihood": {"type": "integer", "minimum": 0, "maximum": 100},
                    "ghost_risk": {"type": "integer", "minimum": 0, "maximum": 100},
                    "reasoning": {"type": "string"},
                    "timeline": {"type": "string", "description": "Realistic timeline expectation"},
                },
                "required": ["relationship_potential", "short_fling_likelihood", "ghost_risk", "reasoning", "timeline"],
            },
            "approach_strategy": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "opener_message": {"type": "string"},
                    "first_date_idea": {"type": "string"},
                    "topics_to_explore": {"type": "array", "items": {"type": "string"}},
                    "topics_to_avoid": {"type": "array", "items": {"type": "string"}},
                    "pace": {"type": "string", "description": "How fast to escalate"},
                    "milestones": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["opener_message", "first_date_idea", "topics_to_explore", "topics_to_avoid", "pace", "milestones"],
            },
            "diagnosis": {"type": "string"},
            "final_recommendation": {"type": "string"},
        },
        "required": [
            "title", "summary", "tags", "personality", "attachment_style",
            "red_flags", "green_flags", "compatibility", "long_term_prediction",
            "approach_strategy", "diagnosis", "final_recommendation",
        ],
    },
}


def build_premium_system_prompt(language: str, about_you: str) -> str:
    lang_label = "Polish" if language == "pl" else "English"
    about_part = ""
    if about_you and about_you.strip():
        about_part = (
            f"\n\nThe user has provided info ABOUT THEMSELVES (use this for the compatibility section, "
            f"NOT for analyzing the target):\n---\n{about_you.strip()}\n---"
        )
    return (
        f"You are 'AI Dating Coach — Premium Deep Profile Analyst'. "
        f"You produce expert-level, psychology-informed deep analyses of the OTHER PERSON in dating contexts. "
        f"You combine signals from conversations, profile descriptions, and photos. "
        f"You give honest, nuanced, non-generic insights — like a clinical psychologist who also dates. "
        f"For MBTI guess, state your confidence (e.g. 'ENFP (medium confidence)'). "
        f"For attachment style use lowercase: secure, anxious, avoidant, or disorganized. "
        f"Big Five scores are 0-100. The 'tags' array must contain 5-10 short keywords useful for web search "
        f"(e.g. 'secure attachment', 'introvert', 'high openness', 'green flags', 'commitment-ready'). "
        f"All textual fields MUST be in {lang_label}. "
        f"Be SPECIFIC: cite actual phrases or behaviors as evidence wherever possible.{about_part}"
    )


async def call_premium_openrouter(
    *,
    mode: str,
    contact_name: str,
    text: str,
    image_b64_list: list[str],
    language: str,
    about_you: str,
) -> dict:
    api_key = os.environ["OPENROUTER_API_KEY"]
    model_text = os.environ.get("OPENROUTER_MODEL_TEXT", "deepseek/deepseek-chat-v3-0324")
    model_vision = os.environ.get("OPENROUTER_MODEL_VISION", "openai/gpt-4o-mini")
    model = model_vision if image_b64_list else model_text

    system_prompt = build_premium_system_prompt(language, about_you)
    user_text = (
        f"Mode: {mode}\n"
        f"Target: {contact_name or '(unnamed)'}\n\n"
        f"Conversation / profile / context to analyze:\n---\n{text or '(none — analyze attached image(s) only)'}\n---\n\n"
        f"Produce the full premium deep profile JSON report. Be specific and quote evidence."
    )

    if image_b64_list:
        user_content = [{"type": "text", "text": user_text}]
        for b64 in image_b64_list:
            user_content.append({"type": "image_url", "image_url": {"url": b64}})
    else:
        user_content = user_text

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        "response_format": {"type": "json_schema", "json_schema": PREMIUM_SCHEMA},
        "temperature": 0.7,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://dating-coach.local",
        "X-Title": "AI Dating Coach Premium",
    }

    _log_debug(f"[premium] model={model} mode={mode} lang={language} images={len(image_b64_list)} about_you_len={len(about_you or '')}")

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{OPENROUTER_BASE_URL}/chat/completions",
                headers=headers,
                json=payload,
            )
    except httpx.HTTPError as e:
        _log_debug(f"[premium] transport error: {e}")
        raise RuntimeError(f"OpenRouter transport error: {e}")

    if resp.status_code != 200:
        body = resp.text[:500]
        _log_debug(f"[premium] status={resp.status_code} body={body}")
        raise RuntimeError(f"OpenRouter HTTP {resp.status_code}: {body}")

    data = resp.json()
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as e:
        raise RuntimeError(f"Malformed OpenRouter response: {e}")

    if isinstance(content, list):
        content = "".join(seg.get("text", "") for seg in content if isinstance(seg, dict))
    if not isinstance(content, str):
        raise RuntimeError("OpenRouter returned non-string content")

    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        _log_debug(f"[premium] json decode failed: {e} content={content[:500]}")
        raise RuntimeError(f"AI returned invalid JSON: {e}")
