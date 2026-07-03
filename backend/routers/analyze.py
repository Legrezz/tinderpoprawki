"""Analyze (standard + premium) + SSE streaming endpoints."""
import uuid
import logging
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from core.db import reports_col
from core.domain import (
    auto_tags, consume_for_premium, overall_score, read_images, refund_premium_credit,
)
from core.security import require_auth
from services.openrouter_client import _log_debug, call_openrouter
from services.premium_analysis import call_premium_openrouter
from services.streaming_analyze import stream_analyze
from services.streaming_premium import stream_analyze_premium
from services.static_responses import (
    build_fallback_report,
    enrich_report_with_pools,
    pick_messages_pool,
    build_profile_tips,
    build_donts,
    build_signals,
)

# Optional Pillow for thumbnail generation
try:
    from PIL import Image  # type: ignore
    import io as _io
    import base64 as _base64
    _PIL_OK = True
except Exception:  # pragma: no cover
    _PIL_OK = False


def _thumbnail_b64(image_data_uri: str, max_dim: int = 600, quality: int = 80) -> str:
    """Resize a data URI image to a small JPEG thumbnail. Returns data URI.
    Falls back to original on any failure or when Pillow is not present."""
    if not _PIL_OK or not image_data_uri or not image_data_uri.startswith("data:"):
        return image_data_uri
    try:
        header, b64 = image_data_uri.split(",", 1)
        raw = _base64.b64decode(b64)
        img = Image.open(_io.BytesIO(raw))
        img = img.convert("RGB")
        img.thumbnail((max_dim, max_dim), Image.LANCZOS)
        out = _io.BytesIO()
        img.save(out, format="JPEG", quality=quality, optimize=True)
        return "data:image/jpeg;base64," + _base64.b64encode(out.getvalue()).decode("ascii")
    except Exception:
        return image_data_uri


def _make_thumbnails(image_b64_list, limit: int = 4):
    return [_thumbnail_b64(d) for d in (image_b64_list or [])[:limit]]

router = APIRouter()
logger = logging.getLogger("analyze")


def _bool_flag(v: str) -> bool:
    return (v or "").lower() in {"1", "true", "yes", "on"}


@router.post("/analyze")
async def analyze(
    mode: str = Form(...),
    contact_name: str = Form(""),
    text: str = Form(""),
    language: str = Form("pl"),
    no_pressure: str = Form("false"),
    more_flirty: str = Form("false"),
    images: List[UploadFile] = File(default_factory=list),
    _: str = Depends(require_auth),
):
    if mode not in {"conversation", "profile", "photos", "full"}:
        raise HTTPException(status_code=400, detail="Invalid mode")
    if language not in {"pl", "en"}:
        language = "pl"
    if not text.strip() and not images:
        raise HTTPException(status_code=400, detail="Provide text or at least one image")

    image_b64_list = await read_images(images)
    np_flag = _bool_flag(no_pressure)
    mf_flag = _bool_flag(more_flirty)

    ai_used = True
    try:
        report = await call_openrouter(
            mode=mode, contact_name=contact_name, text=text,
            image_b64_list=image_b64_list, language=language,
            no_pressure=np_flag, more_flirty=mf_flag,
        )
    except RuntimeError as e:
        _log_debug(f"[analyze] AI failed, using fallback DB: {e}")
        report = build_fallback_report(
            mode=mode, contact_name=contact_name, text=text, language=language,
            no_pressure=np_flag, more_flirty=mf_flag,
        )
        ai_used = False

    # Enrich with alternative message pools (variety without extra LLM call)
    report = enrich_report_with_pools(report, language=language)

    report_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    overall = overall_score(report.get("scores", {}) or {})
    tags = auto_tags(report, mode, language)
    if not ai_used:
        tags = (tags or []) + ["fallback"]

    await reports_col.insert_one({
        "id": report_id, "tier": "standard",
        "mode": mode, "contact_name": contact_name, "language": language,
        "no_pressure": np_flag, "more_flirty": mf_flag,
        "has_images": len(image_b64_list) > 0, "image_count": len(image_b64_list),
        "image_thumbnails": _make_thumbnails(image_b64_list),
        "conversation_text": text[:4000],
        "report": report, "overall_score": overall, "tags": tags,
        "ai_used": ai_used,
        "created_at": created_at,
    })
    return {"id": report_id, "report": report, "overall_score": overall, "tags": tags,
            "created_at": created_at, "tier": "standard", "ai_used": ai_used}


@router.post("/analyze/premium")
async def analyze_premium(
    mode: str = Form(...),
    contact_name: str = Form(""),
    text: str = Form(""),
    about_you: str = Form(""),
    language: str = Form("pl"),
    images: List[UploadFile] = File(default_factory=list),
    _: str = Depends(require_auth),
):
    if mode not in {"conversation", "profile", "photos", "full"}:
        raise HTTPException(status_code=400, detail="Invalid mode")
    if language not in {"pl", "en"}:
        language = "pl"
    if not text.strip() and not images:
        raise HTTPException(status_code=400, detail="Provide text or at least one image")

    report_id = str(uuid.uuid4())
    if not await consume_for_premium(report_id):
        raise HTTPException(status_code=402, detail="payment_required")

    image_b64_list = await read_images(images)
    try:
        report = await call_premium_openrouter(
            mode=mode, contact_name=contact_name, text=text,
            image_b64_list=image_b64_list, language=language,
            about_you=about_you,
        )
    except RuntimeError as e:
        await refund_premium_credit()
        _log_debug(f"[premium] failed: {e}")
        raise HTTPException(status_code=502, detail=str(e))

    created_at = datetime.now(timezone.utc).isoformat()
    overall = int(report.get("compatibility", {}).get("score", 0) or 0)
    tags = report.get("tags", []) or []
    if mode not in tags:
        tags.append(mode)
    tags.append(f"lang:{language}")

    await reports_col.insert_one({
        "id": report_id, "tier": "premium",
        "mode": mode, "contact_name": contact_name, "language": language,
        "about_you_provided": bool(about_you.strip()),
        "has_images": len(image_b64_list) > 0, "image_count": len(image_b64_list),
        "image_thumbnails": _make_thumbnails(image_b64_list),
        "conversation_text": text[:4000],
        "report": report, "overall_score": overall, "tags": tags,
        "created_at": created_at,
    })
    return {"id": report_id, "report": report, "overall_score": overall, "tags": tags,
            "created_at": created_at, "tier": "premium"}


# ---------- SSE streaming ----------

SSE_HEADERS = {
    "Cache-Control": "no-cache, no-transform",
    "X-Accel-Buffering": "no",
}


@router.post("/analyze/stream")
async def analyze_stream(
    mode: str = Form(...),
    contact_name: str = Form(""),
    text: str = Form(""),
    language: str = Form("pl"),
    no_pressure: str = Form("false"),
    more_flirty: str = Form("false"),
    images: List[UploadFile] = File(default_factory=list),
    _: str = Depends(require_auth),
):
    if mode not in {"conversation", "profile", "photos", "full"}:
        raise HTTPException(status_code=400, detail="Invalid mode")
    if language not in {"pl", "en"}:
        language = "pl"
    if not text.strip() and not images:
        raise HTTPException(status_code=400, detail="Provide text or at least one image")

    image_b64_list = await read_images(images)
    np_flag = _bool_flag(no_pressure)
    mf_flag = _bool_flag(more_flirty)

    async def persist(report: dict) -> str:
        report_id = str(uuid.uuid4())
        # Enrich report with alternative message pools
        report = enrich_report_with_pools(report, language=language)
        overall = overall_score(report.get("scores", {}) or {})
        tags = auto_tags(report, mode, language)
        await reports_col.insert_one({
            "id": report_id, "tier": "standard",
            "mode": mode, "contact_name": contact_name, "language": language,
            "no_pressure": np_flag, "more_flirty": mf_flag,
            "has_images": len(image_b64_list) > 0, "image_count": len(image_b64_list),
            "image_thumbnails": _make_thumbnails(image_b64_list),
            "conversation_text": text[:4000],
            "report": report, "overall_score": overall, "tags": tags,
            "ai_used": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        return report_id

    return StreamingResponse(
        stream_analyze(
            mode=mode, contact_name=contact_name, text=text,
            image_b64_list=image_b64_list, language=language,
            no_pressure=np_flag, more_flirty=mf_flag,
            persist_cb=persist,
        ),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


@router.post("/analyze/premium/stream")
async def analyze_premium_stream(
    mode: str = Form(...),
    contact_name: str = Form(""),
    text: str = Form(""),
    about_you: str = Form(""),
    language: str = Form("pl"),
    images: List[UploadFile] = File(default_factory=list),
    _: str = Depends(require_auth),
):
    """Stream premium analysis with progressive section reveal.

    SSE events:
      start    -> {model, mode, lang}
      section  -> {key, value}      // emitted per top-level field as it parses
      done     -> {id}
      error    -> {detail}
    """
    if mode not in {"conversation", "profile", "photos", "full"}:
        raise HTTPException(status_code=400, detail="Invalid mode")
    if language not in {"pl", "en"}:
        language = "pl"
    if not text.strip() and not images:
        raise HTTPException(status_code=400, detail="Provide text or at least one image")

    report_id = str(uuid.uuid4())
    if not await consume_for_premium(report_id):
        raise HTTPException(status_code=402, detail="payment_required")

    image_b64_list = await read_images(images)

    async def persist(report: dict) -> str:
        overall = int(report.get("compatibility", {}).get("score", 0) or 0)
        tags = report.get("tags", []) or []
        if mode not in tags:
            tags.append(mode)
        tags.append(f"lang:{language}")
        await reports_col.insert_one({
            "id": report_id, "tier": "premium",
            "mode": mode, "contact_name": contact_name, "language": language,
            "about_you_provided": bool(about_you.strip()),
            "has_images": len(image_b64_list) > 0, "image_count": len(image_b64_list),
            "image_thumbnails": _make_thumbnails(image_b64_list),
            "conversation_text": text[:4000],
            "report": report, "overall_score": overall, "tags": tags,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        return report_id

    async def on_error() -> None:
        await refund_premium_credit()

    return StreamingResponse(
        stream_analyze_premium(
            mode=mode, contact_name=contact_name, text=text,
            image_b64_list=image_b64_list, language=language,
            about_you=about_you,
            persist_cb=persist,
            on_error_cb=on_error,
        ),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


# ---------- Inspirations: fetch extra messages / tips from static DB ----------

@router.get("/inspirations/messages")
async def inspirations_messages(
    tone: str = "casual",
    language: str = "pl",
    count: int = 5,
    _: str = Depends(require_auth),
):
    """Return additional message variants for a given tone, drawn from the
    curated static pool (no LLM call)."""
    if tone not in {"safe", "casual", "flirty", "specific"}:
        raise HTTPException(status_code=400, detail="invalid tone")
    if language not in {"pl", "en"}:
        language = "pl"
    count = max(1, min(20, int(count)))
    return {"tone": tone, "language": language, "items": pick_messages_pool(language, tone, count)}


@router.get("/inspirations/tips")
async def inspirations_tips(
    language: str = "pl",
    count: int = 6,
    _: str = Depends(require_auth),
):
    if language not in {"pl", "en"}:
        language = "pl"
    count = max(1, min(20, int(count)))
    return {
        "language": language,
        "tips": build_profile_tips(language, count),
        "donts": build_donts(language, count),
        "positive_signals": build_signals(language, "positive", count),
        "negative_signals": build_signals(language, "negative", count),
    }
