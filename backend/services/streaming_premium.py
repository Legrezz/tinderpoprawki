"""SSE streaming for /api/analyze/premium/stream.

Strategy:
1. Stream the OpenRouter response token-by-token (text/event-stream).
2. Buffer the partial JSON, run a lightweight section parser after every chunk
   that detects top-level keys becoming "complete" (string / object / array
   balanced at depth 1 inside the root object).
3. Emit a ``section`` event the moment each top-level field is fully assembled.
4. After the stream finishes (``[DONE]``), do a final ``json.loads`` for the
   canonical report and persist via ``persist_cb``. Emit ``done`` with the id.

This gives the frontend a progressive reveal experience for premium reports
(sections like ``personality``, ``attachment_style``, ``red_flags``,
``compatibility``, ``long_term_prediction``, ``approach_strategy`` appearing
one by one as the model produces them).
"""
import os
import json
import asyncio
from typing import AsyncIterator, Awaitable, Callable, Optional, Set

import httpx

from .openrouter_client import OPENROUTER_BASE_URL, _log_debug
from .premium_analysis import PREMIUM_SCHEMA, build_premium_system_prompt


def _sse(event: str, data) -> str:
    if not isinstance(data, str):
        data = json.dumps(data, ensure_ascii=False)
    return f"event: {event}\ndata: {data}\n\n"


def _extract_completed_sections(buffer: str, already_emitted: Set[str]) -> list[tuple[str, object]]:
    """Scan `buffer` (a partial JSON-stringified object) and return a list of
    (key, parsed_value) for top-level keys whose value is fully closed and
    hasn't been emitted yet.

    We walk character-by-character respecting strings/escapes and track brace/
    bracket depth. Once we find a value at depth-1 that completes, we slice it
    out and ``json.loads`` it.
    """
    out: list[tuple[str, object]] = []
    i = 0
    n = len(buffer)
    if n < 2 or buffer[0] != "{":
        return out

    i = 1  # skip opening '{'

    while i < n:
        # ---- Look for a key at depth 0 (inside root) ----
        # skip whitespace / commas
        while i < n and buffer[i] in " \t\n\r,":
            i += 1
        if i >= n or buffer[i] == "}":
            break
        if buffer[i] != '"':
            # Malformed or partial — stop
            break
        # parse key string
        key_start = i + 1
        i += 1
        esc = False
        while i < n:
            c = buffer[i]
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                break
            i += 1
        if i >= n:
            break
        key = buffer[key_start:i]
        i += 1  # past closing "
        # skip whitespace + colon
        while i < n and buffer[i] in " \t\n\r":
            i += 1
        if i >= n or buffer[i] != ":":
            break
        i += 1
        while i < n and buffer[i] in " \t\n\r":
            i += 1
        if i >= n:
            break

        value_start = i
        first = buffer[i]
        value_end = -1

        if first == '"':
            # string
            i += 1
            in_str_local = True
            esc = False
            while i < n:
                c = buffer[i]
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str_local = False
                    value_end = i + 1
                    break
                i += 1
            if value_end < 0:
                break  # incomplete
        elif first in "{[":
            opener = first
            closer = "}" if opener == "{" else "]"
            depth_local = 1
            i += 1
            esc = False
            in_str_local = False
            while i < n and depth_local > 0:
                c = buffer[i]
                if in_str_local:
                    if esc:
                        esc = False
                    elif c == "\\":
                        esc = True
                    elif c == '"':
                        in_str_local = False
                elif c == '"':
                    in_str_local = True
                elif c == opener:
                    depth_local += 1
                elif c == closer:
                    depth_local -= 1
                    if depth_local == 0:
                        value_end = i + 1
                        i += 1
                        break
                i += 1
            if value_end < 0:
                break  # incomplete container
        else:
            # number / bool / null — scan until comma / closing '}'
            esc = False
            while i < n and buffer[i] not in ",}\n\r ":
                i += 1
            if i >= n:
                break
            value_end = i

        raw = buffer[value_start:value_end]
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            break
        if key not in already_emitted:
            out.append((key, parsed))
        i = value_end
    return out


async def stream_analyze_premium(
    *,
    mode: str,
    contact_name: str,
    text: str,
    image_b64_list: list[str],
    language: str,
    about_you: str,
    persist_cb: Callable[[dict], Awaitable[str]],
    on_error_cb: Optional[Callable[[], Awaitable[None]]] = None,
) -> AsyncIterator[str]:
    api_key = os.environ.get("OPENROUTER_API_KEY", "")
    model_text = os.environ.get("OPENROUTER_MODEL_TEXT", "deepseek/deepseek-chat-v3-0324")
    model_vision = os.environ.get("OPENROUTER_MODEL_VISION", "openai/gpt-4o-mini")
    model = model_vision if image_b64_list else model_text

    if not api_key:
        if on_error_cb:
            await on_error_cb()
        yield _sse("error", {"detail": "OPENROUTER_API_KEY not configured"})
        return

    system_prompt = build_premium_system_prompt(language, about_you)
    user_text = (
        f"Mode: {mode}\nTarget: {contact_name or '(unnamed)'}\n\n"
        f"Conversation / profile / context to analyze:\n---\n"
        f"{text or '(none — analyze attached image(s) only)'}\n---\n\n"
        "Produce the full premium deep profile JSON report. Be specific and quote evidence. "
        "IMPORTANT: emit fields in this order for streaming: title, summary, tags, personality, "
        "attachment_style, red_flags, green_flags, compatibility, long_term_prediction, "
        "approach_strategy, diagnosis, final_recommendation."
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
        "stream": True,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://dating-coach.local",
        "X-Title": "AI Dating Coach Premium (stream)",
    }

    yield _sse("start", {"model": model, "mode": mode, "lang": language, "tier": "premium"})

    buffer_chars: list[str] = []
    emitted: Set[str] = set()
    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            async with client.stream(
                "POST",
                f"{OPENROUTER_BASE_URL}/chat/completions",
                headers=headers,
                json=payload,
            ) as resp:
                if resp.status_code != 200:
                    body = (await resp.aread()).decode(errors="replace")[:400]
                    _log_debug(f"[premium-stream] HTTP {resp.status_code} {body}")
                    if on_error_cb:
                        await on_error_cb()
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
                    if not delta:
                        continue
                    buffer_chars.append(delta)
                    full_so_far = "".join(buffer_chars).strip()
                    # strip markdown code fence if present
                    scan = full_so_far
                    if scan.startswith("```"):
                        scan = scan.split("\n", 1)[1] if "\n" in scan else ""
                        if scan.startswith("json"):
                            scan = scan[4:].lstrip()
                    # detect newly-complete top-level sections
                    new_sections = _extract_completed_sections(scan, emitted)
                    for key, value in new_sections:
                        emitted.add(key)
                        yield _sse("section", {"key": key, "value": value})
                        await asyncio.sleep(0)
    except httpx.HTTPError as e:
        _log_debug(f"[premium-stream] transport error: {e}")
        if on_error_cb:
            await on_error_cb()
        yield _sse("error", {"detail": f"transport: {e}"})
        return

    full_text = "".join(buffer_chars).strip()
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
        _log_debug(f"[premium-stream] json parse failed: {e} text={full_text[:400]}")
        if on_error_cb:
            await on_error_cb()
        yield _sse("error", {"detail": f"AI returned invalid JSON: {e}"})
        return

    # Emit any sections we missed (defensive — shouldn't normally happen)
    for key, value in report.items():
        if key not in emitted:
            yield _sse("section", {"key": key, "value": value})

    try:
        report_id = await persist_cb(report)
    except Exception as e:
        _log_debug(f"[premium-stream] persist failed: {e}")
        if on_error_cb:
            await on_error_cb()
        yield _sse("error", {"detail": "persist failed"})
        return

    yield _sse("done", {"id": report_id})
