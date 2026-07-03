"""SSE streaming for the standard /api/analyze endpoint.

OpenRouter supports streaming via Server-Sent Events. We forward partial
content chunks to the client and, after the full JSON is assembled, persist
the report and emit a `done` event with the report id.
"""
import os
import json
import asyncio
import uuid
from datetime import datetime, timezone
from typing import AsyncIterator

import httpx

from .openrouter_client import (
    OPENROUTER_BASE_URL,
    REPORT_SCHEMA,
    build_system_prompt,
    build_user_content,
    _log_debug,
)


def _sse(event: str, data) -> str:
    if not isinstance(data, str):
        data = json.dumps(data, ensure_ascii=False)
    return f"event: {event}\ndata: {data}\n\n"


async def stream_analyze(
    *,
    mode: str,
    contact_name: str,
    text: str,
    image_b64_list: list[str],
    language: str,
    no_pressure: bool,
    more_flirty: bool,
    persist_cb,
) -> AsyncIterator[str]:
    """Yield SSE events. ``persist_cb(report_dict) -> str report_id`` saves the
    report after parsing and returns the new id."""
    api_key = os.environ["OPENROUTER_API_KEY"]
    model_text = os.environ.get("OPENROUTER_MODEL_TEXT", "deepseek/deepseek-chat-v3-0324")
    model_vision = os.environ.get("OPENROUTER_MODEL_VISION", "openai/gpt-4o-mini")
    model = model_vision if image_b64_list else model_text

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": build_system_prompt(language, no_pressure, more_flirty)},
            {"role": "user", "content": build_user_content(mode, contact_name, text, image_b64_list)},
        ],
        "response_format": {"type": "json_schema", "json_schema": REPORT_SCHEMA},
        "temperature": 0.7,
        "stream": True,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://dating-coach.local",
        "X-Title": "AI Dating Coach (stream)",
    }

    yield _sse("start", {"model": model, "lang": language, "mode": mode})

    accumulated = []
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                f"{OPENROUTER_BASE_URL}/chat/completions",
                headers=headers,
                json=payload,
            ) as resp:
                if resp.status_code != 200:
                    body = (await resp.aread()).decode(errors="replace")[:400]
                    _log_debug(f"[stream] openrouter status={resp.status_code} body={body}")
                    yield _sse("error", {"detail": f"OpenRouter HTTP {resp.status_code}"})
                    return

                async for raw_line in resp.aiter_lines():
                    if not raw_line:
                        continue
                    line = raw_line.strip()
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue
                    try:
                        delta = chunk["choices"][0]["delta"].get("content")
                    except (KeyError, IndexError):
                        delta = None
                    if delta:
                        accumulated.append(delta)
                        yield _sse("chunk", {"text": delta})
                        # Force flush
                        await asyncio.sleep(0)
    except httpx.HTTPError as e:
        _log_debug(f"[stream] transport error: {e}")
        yield _sse("error", {"detail": f"transport: {e}"})
        return

    full_text = "".join(accumulated).strip()
    cleaned = full_text
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()
    try:
        report = json.loads(cleaned)
    except json.JSONDecodeError as e:
        _log_debug(f"[stream] json parse failed: {e} text={full_text[:300]}")
        yield _sse("error", {"detail": f"AI returned invalid JSON: {e}"})
        return

    try:
        report_id = await persist_cb(report)
    except Exception as e:
        _log_debug(f"[stream] persist failed: {e}")
        yield _sse("error", {"detail": "persist failed"})
        return

    yield _sse("done", {"id": report_id})
