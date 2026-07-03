"""Mongo client singletons + collection accessors."""
from motor.motor_asyncio import AsyncIOMotorClient

from .config import MONGO_URL, DB_NAME

mongo_client = AsyncIOMotorClient(MONGO_URL)
db = mongo_client[DB_NAME]

reports_col = db["dating_reports"]
payments_col = db["payment_transactions"]
entitlements_col = db["entitlements"]
shares_col = db["report_shares"]
leads_col = db["leads"]
webhook_events_col = db["stripe_webhook_events"]
