"""Shared helpers: entitlement bookkeeping + image upload validation."""
import base64
from datetime import datetime, timezone
from typing import List

from fastapi import HTTPException, UploadFile

from .config import ALLOWED_IMAGE_TYPES, MAX_IMAGE_BYTES, ENTITLEMENT_OWNER
from .db import entitlements_col, reports_col


FREE_START_CREDITS = 1


async def get_entitlements() -> dict:
    doc = await entitlements_col.find_one({"id": ENTITLEMENT_OWNER}, {"_id": 0})
    if not doc:
        doc = {
            "id": ENTITLEMENT_OWNER,
            "credits": FREE_START_CREDITS,
            "free_credits_used": 0,
            "subscription_until": None,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        await entitlements_col.insert_one(doc)
    return doc


def has_active_subscription(ent: dict) -> bool:
    sub_until = ent.get("subscription_until")
    if not sub_until:
        return False
    try:
        return datetime.fromisoformat(sub_until) > datetime.now(timezone.utc)
    except Exception:
        return False


async def consume_credit(report_id: str | None = None) -> bool:
    """
    Consume 1 credit for any analysis.
    If active subscription exists, do not decrease credits.
    """
    ent = await get_entitlements()

    if has_active_subscription(ent):
        return True

    if (ent.get("credits") or 0) > 0:
        await entitlements_col.update_one(
            {"id": ENTITLEMENT_OWNER},
            {
                "$inc": {
                    "credits": -1,
                    "free_credits_used": 1 if (ent.get("free_credits_used") or 0) < FREE_START_CREDITS else 0,
                },
                "$set": {
                    "last_credit_used_at": datetime.now(timezone.utc).isoformat(),
                    "last_report_id": report_id,
                },
            },
        )
        return True

    return False


async def consume_for_premium(report_id: str) -> bool:
    """
    Backward compatibility.
    Premium analysis also consumes 1 credit for now.
    """
    return await consume_credit(report_id)


async def refund_credit() -> None:
    ent = await get_entitlements()
    if not has_active_subscription(ent):
        await entitlements_col.update_one(
            {"id": ENTITLEMENT_OWNER},
            {"$inc": {"credits": 1}},
        )


async def refund_premium_credit() -> None:
    await refund_credit()


async def read_images(images: List[UploadFile]) -> List[str]:
    out: List[str] = []
    for upload in images or []:
        if not upload or not upload.filename:
            continue
        ct = (upload.content_type or "").lower()
        if ct not in ALLOWED_IMAGE_TYPES:
            raise HTTPException(status_code=400, detail=f"Unsupported image type: {ct}")
        raw = await upload.read()
        if len(raw) > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=400, detail="Image too large (max 8MB)")
        b64 = base64.b64encode(raw).decode("ascii")
        mime = "image/jpeg" if ct in {"image/jpg", "image/jpeg"} else ct
        out.append(f"data:{mime};base64,{b64}")
    return out


def overall_score(scores: dict) -> int:
    weights = {
        "response_chance": 1.0,
        "interest": 1.0,
        "meeting_chance": 1.2,
        "chemistry": 1.0,
        "profile_strength": 0.8,
        "photo_quality": 0.7,
        "bio_quality": 0.7,
    }
    total = 0.0
    wsum = 0.0

    for k, w in weights.items():
        v = scores.get(k)
        if isinstance(v, (int, float)):
            total += float(v) * w
            wsum += w

    risk = scores.get("ghosting_risk")
    if isinstance(risk, (int, float)):
        total += (100.0 - float(risk)) * 0.6
        wsum += 0.6

    return int(round(total / wsum)) if wsum else 0


def auto_tags(report: dict, mode: str, language: str) -> List[str]:
    tags = [mode, f"lang:{language}"]
    sc = report.get("scores", {}) or {}

    if isinstance(sc.get("response_chance"), int):
        tags.append(
            "high-response" if sc["response_chance"] >= 70
            else "low-response" if sc["response_chance"] < 40
            else "mid-response"
        )

    if isinstance(sc.get("ghosting_risk"), int) and sc["ghosting_risk"] >= 65:
        tags.append("ghost-risk")

    if isinstance(sc.get("chemistry"), int) and sc["chemistry"] >= 70:
        tags.append("strong-chemistry")

    if isinstance(sc.get("profile_strength"), int) and sc["profile_strength"] < 50:
        tags.append("weak-profile")

    return tags