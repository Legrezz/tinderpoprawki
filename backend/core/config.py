"""Central config & constants loaded from environment."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

# Mongo
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

# Auth / JWT
JWT_SECRET = os.environ.get("JWT_SECRET", "change-me-jwt")
JWT_ALGO = "HS256"
JWT_EXP_HOURS = int(os.environ.get("JWT_EXP_HOURS", "24"))
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Banzai1989")
OPEN_ACCESS = os.environ.get("OPEN_ACCESS", "false").lower() in {"1", "true", "yes", "on"}
LOGIN_RATE_LIMIT_MAX = int(os.environ.get("LOGIN_RATE_LIMIT_MAX", "5"))
LOGIN_RATE_LIMIT_WINDOW_SEC = int(os.environ.get("LOGIN_RATE_LIMIT_WINDOW_SEC", "900"))

# Stripe
STRIPE_API_KEY = os.environ.get("STRIPE_API_KEY", "")
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "")

# CORS
CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*").split(",")

# Email / newsletter
RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "")
SENDER_EMAIL = os.environ.get("SENDER_EMAIL", "onboarding@resend.dev")
SENDER_NAME = os.environ.get("SENDER_NAME", "AI Dating Coach")
NEWSLETTER_CRON_TOKEN = os.environ.get("NEWSLETTER_CRON_TOKEN", "")
PUBLIC_APP_URL = os.environ.get("PUBLIC_APP_URL", "").rstrip("/")

# Domain
ENTITLEMENT_OWNER = "admin"
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
MAX_IMAGE_BYTES = 8 * 1024 * 1024

# Fixed pricing (PLN). DO NOT accept amounts from frontend.
PACKAGES = {
    "single":  {"amount": 9.99,  "currency": "pln", "kind": "credit", "credits": 1,  "label": "Single premium report"},
    "pack10":  {"amount": 39.00, "currency": "pln", "kind": "credit", "credits": 10, "label": "10 premium credits"},
    "monthly": {"amount": 49.00, "currency": "pln", "kind": "subscription_month", "days": 31, "label": "Monthly unlimited"},
}
