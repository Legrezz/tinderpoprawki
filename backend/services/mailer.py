"""Resend email mailer + HTML newsletter renderer.

Falls back to a "log only" mode when ``RESEND_API_KEY`` is empty so the rest of
the app stays usable in dev/preview environments. All sends are persisted to
``newsletter_sends`` for audit.
"""
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

import resend

from core.config import (
    NEWSLETTER_CRON_TOKEN, PUBLIC_APP_URL, RESEND_API_KEY, SENDER_EMAIL, SENDER_NAME,
)
from core.db import db

logger = logging.getLogger("mailer")
mail_sends_col = db["newsletter_sends"]


def _format_sender() -> str:
    if SENDER_NAME:
        return f"{SENDER_NAME} <{SENDER_EMAIL}>"
    return SENDER_EMAIL


def render_tip_email(*, tip: dict, lang: str, unsubscribe_url: str) -> tuple[str, str, str]:
    """Returns (subject, html, plain_text). Tailwind-free, inline-CSS only."""
    is_pl = lang == "pl"
    cta_label = "Otwórz analizator" if is_pl else "Open the analyzer"
    app_url = (PUBLIC_APP_URL or "").rstrip("/") + "/dashboard"
    unsub_label = "Wypisz się" if is_pl else "Unsubscribe"
    footer_intro = "Dostajesz to bo zostawiłeś/aś email na ai-dating-coach." if is_pl else "You're getting this because you left your email on ai-dating-coach."

    subject = f"💘 {tip['title']}"
    html = f"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"></head>
<body style="margin:0;padding:0;background:#0f1117;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#fff">
<table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="background:#0f1117">
  <tr><td align="center" style="padding:32px 16px">
    <table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;background:#181b24;border:1px solid #222636;border-radius:24px;overflow:hidden">
      <tr>
        <td style="padding:36px 36px 24px 36px;background:linear-gradient(135deg,#ff4458 0%,#fd267a 100%)">
          <div style="font-size:11px;letter-spacing:2px;text-transform:uppercase;color:rgba(255,255,255,0.85);font-weight:700">AI Dating Coach</div>
          <h1 style="margin:8px 0 0 0;font-size:24px;line-height:1.25;font-weight:800;color:#fff">{tip['title']}</h1>
        </td>
      </tr>
      <tr>
        <td style="padding:28px 36px 8px 36px">
          <p style="margin:0 0 18px 0;font-size:15px;line-height:1.65;color:#dcdde6">{tip['body']}</p>
        </td>
      </tr>
      <tr>
        <td align="center" style="padding:12px 36px 32px 36px">
          <a href="{app_url}" style="display:inline-block;background:linear-gradient(135deg,#ff4458 0%,#ff6036 100%);color:#fff;text-decoration:none;padding:14px 28px;border-radius:999px;font-weight:700;font-size:14px;letter-spacing:0.5px">{tip['cta']}</a>
          <p style="margin:14px 0 0 0;font-size:12px;color:#a8adbd">{cta_label} · <a href="{app_url}" style="color:#a8adbd">{app_url}</a></p>
        </td>
      </tr>
      <tr>
        <td style="padding:18px 36px;background:#0f1117;border-top:1px solid #222636">
          <p style="margin:0;font-size:11px;line-height:1.6;color:#6a6f80">
            {footer_intro}<br>
            <a href="{unsubscribe_url}" style="color:#ff4458;text-decoration:underline">{unsub_label}</a> · AI Dating Coach
          </p>
        </td>
      </tr>
    </table>
  </td></tr>
</table>
</body></html>"""
    plain = f"{tip['title']}\n\n{tip['body']}\n\n→ {tip['cta']}\n{app_url}\n\n--\n{footer_intro}\n{unsub_label}: {unsubscribe_url}\n"
    return subject, html, plain


async def send_email(*, to: str, subject: str, html: str, plain: Optional[str] = None) -> dict:
    """Send one email. Records the attempt in `newsletter_sends`.

    If RESEND_API_KEY is empty, runs in dry-run mode (logs + persists with
    status='dry-run'). Returns {ok, status, id?, error?}.
    """
    rec = {
        "to": to,
        "subject": subject,
        "sent_at": datetime.now(timezone.utc).isoformat(),
        "sender": _format_sender(),
    }
    if not RESEND_API_KEY:
        rec["status"] = "dry-run"
        logger.info("[mailer] DRY-RUN to=%s subject=%r (no RESEND_API_KEY)", to, subject)
        await mail_sends_col.insert_one(rec)
        return {"ok": True, "status": "dry-run"}

    resend.api_key = RESEND_API_KEY
    params: dict = {
        "from": _format_sender(),
        "to": [to],
        "subject": subject,
        "html": html,
    }
    if plain:
        params["text"] = plain
    try:
        result = await asyncio.to_thread(resend.Emails.send, params)
        rec["status"] = "sent"
        rec["resend_id"] = (result or {}).get("id")
        await mail_sends_col.insert_one(rec)
        return {"ok": True, "status": "sent", "id": rec.get("resend_id")}
    except Exception as e:  # pragma: no cover — depends on live API
        logger.exception("[mailer] Resend send failed to=%s", to)
        rec["status"] = "failed"
        rec["error"] = str(e)[:400]
        await mail_sends_col.insert_one(rec)
        return {"ok": False, "status": "failed", "error": str(e)}


def cron_token_ok(provided: str) -> bool:
    if not NEWSLETTER_CRON_TOKEN:
        return False
    return provided == NEWSLETTER_CRON_TOKEN
