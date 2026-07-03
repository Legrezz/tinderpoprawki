"""AI Dating Coach FastAPI backend — composition root.

Routes are split across modules under ``routers/``:
- routers/auth.py     — /api/auth/*, /api/leads (login, guest token, email capture)
- routers/analyze.py  — /api/analyze, /api/analyze/premium, /api/analyze/stream,
                        /api/analyze/premium/stream
- routers/reports.py  — /api/reports/*, /api/share/*, /api/stats
- routers/payments.py — /api/payments/*
- routers/webhooks.py — /api/webhook/stripe (subscription lifecycle)
"""
import logging

from fastapi import APIRouter, FastAPI
from starlette.middleware.cors import CORSMiddleware

from core.config import CORS_ORIGINS
from core.db import mongo_client
from routers.analyze import router as analyze_router
from routers.auth import router as auth_router
from routers.newsletter import router as newsletter_router
# from routers.payments import router as payments_router
from routers.reports import router as reports_router
#from routers.webhooks import router as webhooks_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("dating-coach")

app = FastAPI(title="AI Dating Coach API")
api = APIRouter(prefix="/api")


@api.get("/")
async def root():
    return {"app": "AI Dating Coach", "ok": True}


api.include_router(auth_router)
api.include_router(analyze_router)
api.include_router(reports_router)
#api.include_router(payments_router)
#api.include_router(webhooks_router)
api.include_router(newsletter_router)

app.include_router(api)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown():
    mongo_client.close()
