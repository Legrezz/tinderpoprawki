"""Reports CRUD + PDF + share + stats."""
import secrets
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from core.db import reports_col, shares_col
from core.security import require_auth
from services.pdf_export import render_standard_pdf, render_premium_pdf

router = APIRouter()


@router.get("/reports")
async def list_reports(
    tag: Optional[str] = None,
    search: Optional[str] = None,
    tier: Optional[str] = None,
    _: str = Depends(require_auth),
):
    q: dict = {}
    if tag:
        q["tags"] = tag
    if tier in {"standard", "premium"}:
        q["tier"] = tier
    if search:
        q["$or"] = [
            {"contact_name": {"$regex": search, "$options": "i"}},
            {"report.title": {"$regex": search, "$options": "i"}},
            {"tags": {"$regex": search, "$options": "i"}},
        ]
    cursor = reports_col.find(q, {"_id": 0}).sort("created_at", -1).limit(300)
    items = []
    async for d in cursor:
        items.append({
            "id": d["id"],
            "tier": d.get("tier", "standard"),
            "title": d.get("report", {}).get("title", "Untitled"),
            "contact_name": d.get("contact_name", ""),
            "mode": d.get("mode", ""),
            "language": d.get("language", "pl"),
            "overall_score": int(d.get("overall_score", 0)),
            "tags": d.get("tags", []),
            "created_at": d.get("created_at", ""),
        })
    return items


@router.get("/reports/{report_id}")
async def get_report(report_id: str, _: str = Depends(require_auth)):
    doc = await reports_col.find_one({"id": report_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Not found")
    return doc


@router.delete("/reports/{report_id}")
async def delete_report(report_id: str, _: str = Depends(require_auth)):
    res = await reports_col.delete_one({"id": report_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Not found")
    await shares_col.delete_many({"report_id": report_id})
    return {"ok": True}


@router.get("/reports/{report_id}/pdf")
async def report_pdf(report_id: str, _: str = Depends(require_auth)):
    doc = await reports_col.find_one({"id": report_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Not found")
    pdf_bytes = render_premium_pdf(doc) if doc.get("tier") == "premium" else render_standard_pdf(doc)
    fname = f"dating-coach-{doc.get('contact_name','report').replace(' ', '_')[:30]}-{report_id[:8]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


@router.post("/reports/{report_id}/share")
async def create_share(report_id: str, _: str = Depends(require_auth)):
    doc = await reports_col.find_one({"id": report_id}, {"_id": 0, "id": 1})
    if not doc:
        raise HTTPException(status_code=404, detail="Not found")
    token = secrets.token_urlsafe(18)
    expires_at = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    await shares_col.insert_one({
        "token": token, "report_id": report_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "expires_at": expires_at,
    })
    return {"token": token, "expires_at": expires_at}


@router.get("/share/{token}")
async def view_shared(token: str):
    share = await shares_col.find_one({"token": token}, {"_id": 0})
    if not share:
        raise HTTPException(status_code=404, detail="Share not found")
    try:
        if datetime.fromisoformat(share["expires_at"]) < datetime.now(timezone.utc):
            raise HTTPException(status_code=410, detail="Share expired")
    except (KeyError, ValueError):
        raise HTTPException(status_code=410, detail="Share invalid")
    doc = await reports_col.find_one({"id": share["report_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Report missing")
    return {
        "report": doc.get("report"),
        "tier": doc.get("tier", "standard"),
        "mode": doc.get("mode"),
        "contact_name": doc.get("contact_name"),
        "language": doc.get("language"),
        "overall_score": doc.get("overall_score"),
        "tags": doc.get("tags", []),
        "created_at": doc.get("created_at"),
        "expires_at": share["expires_at"],
    }


@router.get("/share/{token}/pdf")
async def shared_pdf(token: str):
    share = await shares_col.find_one({"token": token}, {"_id": 0})
    if not share:
        raise HTTPException(status_code=404, detail="Share not found")
    try:
        if datetime.fromisoformat(share["expires_at"]) < datetime.now(timezone.utc):
            raise HTTPException(status_code=410, detail="Share expired")
    except (KeyError, ValueError):
        raise HTTPException(status_code=410, detail="Share invalid")
    doc = await reports_col.find_one({"id": share["report_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Report missing")
    pdf_bytes = render_premium_pdf(doc) if doc.get("tier") == "premium" else render_standard_pdf(doc)
    return Response(content=pdf_bytes, media_type="application/pdf")


@router.get("/stats")
async def stats(_: str = Depends(require_auth)):
    total = await reports_col.count_documents({})
    premium = await reports_col.count_documents({"tier": "premium"})
    pipeline = [{"$group": {"_id": None, "avg": {"$avg": "$overall_score"}}}]
    avg_score = 0
    async for row in reports_col.aggregate(pipeline):
        avg_score = int(round(row.get("avg") or 0))
    last = await reports_col.find_one({}, {"_id": 0, "created_at": 1}, sort=[("created_at", -1)])
    return {
        "total": total,
        "premium": premium,
        "avg_score": avg_score,
        "last_created_at": (last or {}).get("created_at"),
    }
