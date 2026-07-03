"""Newsletter router: subscribe / unsubscribe / daily send.

Subscribers live in the existing ``leads`` collection (single source of truth for
emails). New fields added to each lead doc:
- ``newsletter_subscribed`` (bool, default True)
- ``newsletter_lang`` (str, "pl"/"en", default "pl")
- ``unsubscribe_token`` (str, random opaque)

The daily send is exposed in two ways:
1. ``POST /api/newsletter/send-daily`` with header ``X-Cron-Token: <NEWSLETTER_CRON_TOKEN>``
   — designed to be called by an external cron (Vercel, Railway, GitHub Actions).
2. ``POST /api/newsletter/admin/send-daily`` — requires admin JWT (issued via /auth/login).
"""
import asyncio
import hashlib
import secrets
import logging
from datetime import datetime, timezone, date
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr

from core.config import ADMIN_PASSWORD, PUBLIC_APP_URL
from core.db import db, leads_col
from core.security import decode_token, require_auth
from services.coupons import issue_graduate_coupon, build_checkout_url
from services.daily_tip import generate_tip
from services.drip_course import COURSE_LEN, lesson_for_day, lessons_by_lang
from services.mailer import cron_token_ok, render_tip_email, send_email
from services.tips_pool import TIPS_POOL, pick_tip

router = APIRouter()
logger = logging.getLogger("newsletter")

newsletter_log_col = db["newsletter_log"]  # one doc per day: tip used, recipients, status counts


# ---------- Models ----------
class SubscribeRequest(BaseModel):
    email: EmailStr
    lang: Optional[str] = "pl"
    source: Optional[str] = "newsletter-form"


class SubscribeResponse(BaseModel):
    ok: bool
    already_subscribed: bool
    unsubscribe_url: str


class SendTestRequest(BaseModel):
    to: EmailStr
    lang: Optional[str] = "pl"


# ---------- Helpers ----------
def _unsub_token(email: str) -> str:
    # deterministic — same email always gets same token; safer for unsub re-clicks
    salt = hashlib.sha256((email + "newsletter-unsub").encode()).hexdigest()[:24]
    return f"u_{salt}"


def _build_unsub_url(token: str) -> str:
    base = (PUBLIC_APP_URL or "").rstrip("/")
    return f"{base}/api/newsletter/unsubscribe?token={token}"


async def _ensure_admin(request: Request) -> str:
    """Stricter than require_auth: only accepts JWT with sub='admin'."""
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Admin only")
    try:
        payload = decode_token(auth.split(" ", 1)[1].strip())
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")
    if payload.get("sub") != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    return "admin"


# ---------- Endpoints ----------
@router.post("/newsletter/subscribe", response_model=SubscribeResponse)
async def subscribe(body: SubscribeRequest):
    email = body.email.lower().strip()
    lang = body.lang if body.lang in {"pl", "en"} else "pl"
    token = _unsub_token(email)
    existing = await leads_col.find_one({"email": email}, {"_id": 0})
    was_already_subscribed = bool(existing and existing.get("newsletter_subscribed") is True)
    if was_already_subscribed and existing.get("unsubscribe_token"):
        return SubscribeResponse(ok=True, already_subscribed=True,
                                 unsubscribe_url=_build_unsub_url(existing["unsubscribe_token"]))
    update = {
        "$set": {
            "newsletter_subscribed": True,
            "newsletter_lang": lang,
            "unsubscribe_token": token,
            "last_seen_at": datetime.now(timezone.utc).isoformat(),
        },
        "$setOnInsert": {
            "email": email,
            "source": body.source or "newsletter-form",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "visits": 1,
        },
        "$inc": {"subscribe_count": 1},
    }
    # Start the 7-day drip course on first subscribe (or first resub after course was never started)
    if not existing or not existing.get("drip_started_at"):
        update["$set"]["drip_started_at"] = datetime.now(timezone.utc).isoformat()
        update["$set"]["drip_day"] = 0   # 0 = not yet sent day 1
        update["$set"]["drip_completed"] = False
    await leads_col.update_one({"email": email}, update, upsert=True)
    return SubscribeResponse(ok=True, already_subscribed=was_already_subscribed,
                             unsubscribe_url=_build_unsub_url(token))


@router.get("/newsletter/unsubscribe", response_class=HTMLResponse)
async def unsubscribe(token: str):
    doc = await leads_col.find_one({"unsubscribe_token": token}, {"_id": 0})
    if not doc:
        return HTMLResponse(_unsub_html(success=False, lang="pl"), status_code=404)
    await leads_col.update_one(
        {"unsubscribe_token": token},
        {"$set": {"newsletter_subscribed": False,
                  "unsubscribed_at": datetime.now(timezone.utc).isoformat()}},
    )
    return HTMLResponse(_unsub_html(success=True, lang=doc.get("newsletter_lang", "pl"), email=doc.get("email")))


@router.get("/newsletter/stats")
async def stats(_: str = Depends(require_auth)):
    subscribed = await leads_col.count_documents({"newsletter_subscribed": True})
    total_leads = await leads_col.count_documents({})
    drip_in_progress = await leads_col.count_documents({
        "newsletter_subscribed": True,
        "drip_completed": {"$ne": True},
        "drip_started_at": {"$exists": True},
    })
    drip_completed = await leads_col.count_documents({"drip_completed": True})
    last_send = await newsletter_log_col.find_one(
        {"summary": {"$exists": True}}, {"_id": 0}, sort=[("ran_at", -1)],
    )
    return {
        "subscribed_count": subscribed,
        "total_leads": total_leads,
        "drip_in_progress": drip_in_progress,
        "drip_completed_count": drip_completed,
        "last_send": last_send,
        "pool_size_pl": sum(1 for t in TIPS_POOL if t["lang"] == "pl"),
        "pool_size_en": sum(1 for t in TIPS_POOL if t["lang"] == "en"),
        "course_length": COURSE_LEN,
    }


@router.post("/newsletter/admin/send-test")
async def send_test(body: SendTestRequest, request: Request):
    """Admin-only: send a single test newsletter email to any address."""
    await _ensure_admin(request)
    lang = body.lang if body.lang in {"pl", "en"} else "pl"
    tip = await _resolve_tip(lang)
    token = _unsub_token(body.to)
    subject, html, plain = render_tip_email(tip=tip, lang=lang, unsubscribe_url=_build_unsub_url(token))
    result = await send_email(to=body.to, subject=subject, html=html, plain=plain)
    return {"tip_id": tip.get("id"), "tip_topic": tip.get("topic"), "tip_title": tip.get("title"), **result}


@router.get("/newsletter/admin/drip-course")
async def list_drip_course(request: Request, lang: str = "pl"):
    """Admin-only: preview all 7 lessons in given language."""
    await _ensure_admin(request)
    if lang not in {"pl", "en"}:
        lang = "pl"
    return {"lang": lang, "lessons": lessons_by_lang(lang), "length": COURSE_LEN}


@router.post("/newsletter/admin/reset-drip")
async def reset_drip(body: SendTestRequest, request: Request):
    """Admin-only: reset a lead's drip course (so they start from Day 1 again)."""
    await _ensure_admin(request)
    email = body.to.lower().strip()
    res = await leads_col.update_one(
        {"email": email},
        {"$set": {
            "drip_day": 0,
            "drip_started_at": datetime.now(timezone.utc).isoformat(),
            "drip_completed": False,
        }, "$unset": {"drip_last_sent_at": "", "drip_last_lesson_id": "", "drip_completed_at": ""}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"ok": True, "email": email, "drip_day": 0}


@router.post("/newsletter/send-daily")
async def send_daily(
    request: Request,
    x_cron_token: Optional[str] = Header(default=None, alias="X-Cron-Token"),
):
    """Cron-friendly. Authenticated via X-Cron-Token header. No CORS, no JWT."""
    if not cron_token_ok(x_cron_token or ""):
        raise HTTPException(status_code=401, detail="Bad cron token")
    return await _do_send_daily()


@router.post("/newsletter/admin/send-daily")
async def admin_send_daily(request: Request):
    """Same as /send-daily but auth via admin JWT."""
    await _ensure_admin(request)
    return await _do_send_daily()


# ---------- Internals ----------

async def _resolve_tip(lang: str) -> dict:
    """Prefer AI-generated; fall back to pool. Returns a dict guaranteed to have
    title/body/cta/topic/id keys. Rotation is per-lang (separate history).
    """
    try:
        tip = await generate_tip(lang)
    except Exception:  # AI errors must NEVER 500 the cron
        tip = None
    if tip and tip.get("title") and tip.get("body"):
        return tip
    # Fallback: pool rotation — skip tips already used in last 30 days IN THIS LANG.
    recent = newsletter_log_col.find(
        {"lang": lang}, {"_id": 0, "tip_id": 1}
    ).sort("ran_at", -1).limit(30)
    used_ids = [d.get("tip_id") for d in await recent.to_list(length=30) if d.get("tip_id")]
    fallback = pick_tip(lang, used_ids) or TIPS_POOL[0]
    return fallback


async def _do_send_daily() -> dict:
    today = date.today().isoformat()
    summary = {
        "date": today,
        "drip": {"sent": 0, "failed": 0, "per_day": {}},
        "regular": {"pl": {"sent": 0, "failed": 0}, "en": {"sent": 0, "failed": 0}},
    }
    tips_used: dict = {}
    sender_tasks = []

    # ---- 1) Drip lessons: send next lesson to each lead with active course ----
    drip_cursor = leads_col.find(
        {
            "newsletter_subscribed": True,
            "drip_completed": {"$ne": True},
            "drip_day": {"$lt": COURSE_LEN},
        },
        {"_id": 0, "email": 1, "unsubscribe_token": 1, "newsletter_lang": 1, "drip_day": 1},
    )
    drip_recipients: list[dict] = []
    async for sub in drip_cursor:
        drip_recipients.append(sub)

    for sub in drip_recipients:
        email = sub.get("email")
        lang = sub.get("newsletter_lang") or "pl"
        next_day = int(sub.get("drip_day") or 0) + 1   # 1..7
        lesson = lesson_for_day(lang, next_day) or lesson_for_day("pl", next_day)
        if not lesson:
            continue

        # Day 7 → mint a single-use 30%-OFF Stripe coupon and substitute placeholders.
        rendered_lesson = dict(lesson)
        if next_day == COURSE_LEN:
            coupon = await issue_graduate_coupon(email, percent_off=30, ttl_hours=48)
            if coupon:
                ckurl = build_checkout_url(PUBLIC_APP_URL or "", promo_code=coupon["code"], package_id="single")
                rendered_lesson["body"] = (
                    rendered_lesson["body"]
                    .replace("{{coupon_code}}", coupon["code"])
                    .replace("{{coupon_url}}", ckurl)
                )
                rendered_lesson["cta"] = rendered_lesson.get("cta", "Premium analiza")
            else:
                # Strip placeholders gracefully if Stripe failed
                rendered_lesson["body"] = (
                    rendered_lesson["body"]
                    .replace("**KOD: {{coupon_code}}**", "")
                    .replace("**CODE: {{coupon_code}}**", "")
                    .replace("Ważny przez 48h. Jednorazowy. Aktywuj w 1 kliknięciu: {{coupon_url}}", "")
                    .replace("Valid for 48h. One-time use. Activate in one click: {{coupon_url}}", "")
                )

        tok = sub.get("unsubscribe_token") or _unsub_token(email)
        subject, html, plain = render_tip_email(tip=rendered_lesson, lang=lang, unsubscribe_url=_build_unsub_url(tok))

        async def _send_drip(em: str, sj: str, ht: str, pl: str, day: int, le: dict):
            r = await send_email(to=em, subject=sj, html=ht, plain=pl)
            ok = r.get("ok")
            summary["drip"]["sent" if ok else "failed"] += 1
            summary["drip"]["per_day"][str(day)] = summary["drip"]["per_day"].get(str(day), 0) + (1 if ok else 0)
            if ok:
                update_set: dict = {"drip_day": day, "drip_last_sent_at": datetime.now(timezone.utc).isoformat(),
                                    "drip_last_lesson_id": le["id"]}
                if day >= COURSE_LEN:
                    update_set["drip_completed"] = True
                    update_set["drip_completed_at"] = datetime.now(timezone.utc).isoformat()
                await leads_col.update_one({"email": em}, {"$set": update_set})

        sender_tasks.append(_send_drip(email, subject, html, plain, next_day, lesson))

    drip_emails = {s.get("email") for s in drip_recipients}

    # ---- 2) Regular daily tip: every subscriber NOT in drip phase ----
    for lang in ("pl", "en"):
        tip = await _resolve_tip(lang)
        tips_used[lang] = {
            "id": tip.get("id"), "title": tip.get("title"), "topic": tip.get("topic"),
            "source": "ai" if str(tip.get("id", "")).startswith("ai-") else "pool",
        }
        cursor = leads_col.find(
            {
                "newsletter_subscribed": True,
                "newsletter_lang": lang,
                "$or": [{"drip_completed": True}, {"drip_started_at": {"$exists": False}}],
            },
            {"_id": 0, "email": 1, "unsubscribe_token": 1},
        )
        async for sub in cursor:
            email = sub.get("email")
            if email in drip_emails:   # belt + braces: should already be excluded
                continue
            tok = sub.get("unsubscribe_token") or _unsub_token(email)
            subject, html, plain = render_tip_email(tip=tip, lang=lang, unsubscribe_url=_build_unsub_url(tok))

            async def _one(em, sj, ht, pl, lg):
                r = await send_email(to=em, subject=sj, html=ht, plain=pl)
                summary["regular"][lg]["sent" if r.get("ok") else "failed"] += 1
            sender_tasks.append(_one(email, subject, html, plain, lang))

    # Bounded parallelism
    sem = asyncio.Semaphore(8)

    async def gated(task_coro):
        async with sem:
            await task_coro
    await asyncio.gather(*(gated(t) for t in sender_tasks))

    log_doc = {
        "date": today,
        "ran_at": datetime.now(timezone.utc).isoformat(),
        "tips": tips_used,
        "summary": summary,
        "total_attempts": len(sender_tasks),
        "drip_recipients": len(drip_recipients),
    }
    await newsletter_log_col.insert_one({**log_doc})
    for lng, info in tips_used.items():
        await newsletter_log_col.insert_one({
            "date": today, "lang": lng,
            "tip_id": info.get("id"), "tip_title": info.get("title"),
            "kind": "rotation-marker",
            "ran_at": log_doc["ran_at"],
        })
    log_doc.pop("_id", None)
    return log_doc


def _unsub_html(success: bool, lang: str = "pl", email: Optional[str] = None) -> str:
    pl = lang == "pl"
    if success:
        h1 = "Wypisano z newslettera ✓" if pl else "Unsubscribed ✓"
        body = (
            f"Twój email <b>{email or ''}</b> nie będzie już dostawał codziennych tipów. "
            "Możesz wrócić w dowolnym momencie."
        ) if pl else (
            f"Your email <b>{email or ''}</b> will no longer receive daily tips. You can come back anytime."
        )
        back = "Wróć do aplikacji" if pl else "Back to the app"
    else:
        h1 = "Link nieprawidłowy" if pl else "Invalid link"
        body = "Link wypisu nie istnieje lub wygasł." if pl else "This unsubscribe link is invalid or expired."
        back = "Wróć" if pl else "Back"
    back_url = (PUBLIC_APP_URL or "/").rstrip("/")
    return f"""<!doctype html><html><head><meta charset=utf-8><title>{h1}</title>
<style>
  body{{margin:0;font-family:-apple-system,BlinkMacSystemFont,sans-serif;background:#0f1117;color:#fff;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:32px}}
  .card{{max-width:480px;background:#181b24;border:1px solid #222636;border-radius:24px;padding:40px 32px;text-align:center}}
  h1{{margin:0 0 12px;font-size:24px;letter-spacing:-0.5px}}
  p{{margin:0 0 24px;color:#a8adbd;line-height:1.6;font-size:15px}}
  a.btn{{display:inline-block;background:linear-gradient(135deg,#ff4458,#ff6036);color:#fff;text-decoration:none;padding:12px 24px;border-radius:999px;font-weight:700;font-size:14px}}
</style></head>
<body><div class=card><h1>{h1}</h1><p>{body}</p><a class=btn href="{back_url}">{back}</a></div></body></html>"""
