# AI Dating Coach — PRD

## Original Problem Statement
Private (now public) dashboard web app to analyze dating profiles and conversations. AI returns structured JSON reports. No Tinder login, no automation — purely analytical.

## Architecture
- **Stack:** React 19 + FastAPI + MongoDB
- **AI:** OpenRouter — `deepseek/deepseek-chat-v3-0324` (text) + `openai/gpt-4o-mini` (vision), SSE streaming for standard & premium
- **Payments:** Stripe (`emergentintegrations` for one-off + raw `stripe` lib for subscriptions), PLN + USD (crypto)
- **PDF:** ReportLab with branded dark theme + gradient header
- **Auth:** OPEN_ACCESS mode (public app). Auto-issued guest JWTs (24h exp). Admin password retained for legacy/admin tasks with rate limit (5 / 15min / IP).
- **Storage:** MongoDB — `dating_reports`, `payment_transactions`, `entitlements`, `report_shares`, `leads`, `stripe_webhook_events`

## Implemented

### Iteration 1 — MVP
- Auth, 4 analysis modes (conversation/profile/photos/full), JSON-schema reports, 8 score bars, 4 message suggestion tabs, history, PL/EN i18n, Tinder-style dark theme.

### Iteration 2 — Premium, payments, sharing, PDF, tags
- Premium "Deep Profile" analysis (MBTI + Big5, attachment style, red/green flags, compatibility, long-term prediction, approach strategy)
- Stripe payments (single 9.99 PLN, pack10 39 PLN, monthly 49 PLN) + crypto for one-off
- Branded PDF export, public 7-day share links, AI-generated SEO tags, search/filter/tag-cloud history

### Iteration 3 — Subscriptions, streaming, legal
- Real Stripe Subscriptions with cancel_at_period_end
- SSE streaming for standard analyze with progressive text reveal
- Footer + Cookie banner + 3 legal pages

### Iteration 4 — Refactor, hardened webhooks, JWT/rate-limit, premium streaming, public landing (2026-06-25)
- ✅ **Backend refactor**: `server.py` is now a thin composition root (~50 lines). Routes split into `routers/{auth,analyze,reports,payments,webhooks}.py` + shared `core/{config,db,security,rate_limit,domain}.py`.
- ✅ **JWT `exp` claim** (24h, configurable via `JWT_EXP_HOURS`). Expired tokens return 401 "Token expired".
- ✅ **Login rate limit** (5 attempts / 15 min / IP, sliding window, X-Forwarded-For aware). Returns 429 with `Retry-After`. Resets on successful login.
- ✅ **Dedicated Stripe webhook handler** at `/api/webhook/stripe`:
  - Conditional signature verification (uses `STRIPE_WEBHOOK_SECRET` when set, dev fallback when empty)
  - Idempotent (via `stripe_webhook_events` collection, dedup by event id)
  - Handles: `checkout.session.completed`, `customer.subscription.updated`, `customer.subscription.deleted`, `invoice.payment_succeeded`, `invoice.payment_failed`
  - Falls back to emergentintegrations parser for legacy checkout events
  - Self-healing fallback: subscription.updated upserts entitlement when sub_id not yet in DB
  - Read-only introspection: `GET /api/webhook/stripe/recent`
- ✅ **Premium streaming with progressive section reveal**: `POST /api/analyze/premium/stream` (SSE)
- ✅ **Public landing page** at `/` with Tinder-style mockup card + email capture
- ✅ **OPEN_ACCESS mode** + auto guest JWT
- ✅ 19/19 backend tests pass (test_iter4.py)

### Iteration 5 — Newsletter (Resend + AI tip + pool fallback) (2026-06-25)
- ✅ **New router** `routers/newsletter.py` with 6 endpoints: subscribe / unsubscribe (HTML page) / stats / send-daily (cron-token auth) / admin/send-daily (admin JWT) / admin/send-test
- ✅ **Resend integration** (`services/mailer.py`) with **dry-run mode** when `RESEND_API_KEY` is empty
- ✅ **Tip generator** (`services/daily_tip.py`) — OpenRouter call with graceful fallback to hand-curated pool
- ✅ **Tip pool** (`services/tips_pool.py`) — 16 tips (8 PL + 8 EN) across 8 topics
- ✅ **LRU rotation** per-language
- ✅ **Branded HTML email template** with inline CSS + unsubscribe link
- ✅ **Idempotent subscribe / deterministic unsubscribe tokens**
- ✅ **Landing wired** — email submit now also subscribes to newsletter
- ✅ 23/23 newsletter tests + 19/19 iter4 regression PASS

### Iteration 6 — 7-day onboarding drip course (2026-06-25)
- ✅ **New module** `services/drip_course.py` — 14 lessons (7 PL + 7 EN): opener mistake, reading bios, photo audit, red/green flags, asking for a date, decoding ghosting, framework recap + premium CTA on Day 7
- ✅ **Auto-enrolled on subscribe** (`drip_day:0, drip_started_at:<now>, drip_completed:false`); resubscribers preserve progress
- ✅ **Drip-first cron logic** in `_do_send_daily`: each `/api/newsletter/send-daily` invocation first processes drip-eligible leads then sends regular LRU tip to the rest
- ✅ **Mutual exclusion** via mongo query + Python belt-and-braces
- ✅ **Admin tooling**: `GET /api/newsletter/admin/drip-course?lang=pl|en`, `POST /api/newsletter/admin/reset-drip`
- ✅ **Stats enrich**: `drip_in_progress`, `drip_completed_count`, `course_length`
- ✅ **Response shape change** (breaking): `/send-daily` now returns `summary: {drip: {...}, regular: {pl, en}}`
- ✅ **Landing copy** PL/EN ("Email — darmowy 7-dniowy kurs" / "Free 7-day mini course", CTA "Zacznij kurs" / "Start the course")
- ✅ 16/16 iter6 + 58/58 full regression PASS

## Routes
- **Public:** `/`, `/share/:token`, `/legal/{privacy,terms,cookies}`, `/dashboard`, `/analyze`, `/analyze/premium`, `/premium`, `/history`, `/report/:id`, `/billing/success`
- (no `/login` anymore — admin login moved to API-only)

## Backend layout (after iter 4)
```
backend/
├── server.py                       # thin composition root
├── core/
│   ├── config.py                   # env + constants
│   ├── db.py                       # mongo client + collections
│   ├── security.py                 # JWT issue/verify + require_auth (OPEN_ACCESS aware)
│   ├── rate_limit.py               # in-memory sliding window per-IP
│   └── domain.py                   # entitlement helpers, image read, scoring
├── routers/
│   ├── auth.py                     # /api/auth/{login,verify,guest} + /api/leads
│   ├── analyze.py                  # /api/analyze + premium + SSE variants
│   ├── reports.py                  # /api/reports + /api/share + /api/stats
│   ├── payments.py                 # /api/payments/* + apply_payment helper
│   └── webhooks.py                 # /api/webhook/stripe (dedicated)
└── services/
    ├── openrouter_client.py        # text + vision
    ├── premium_analysis.py         # premium schema
    ├── streaming_analyze.py        # standard SSE
    ├── streaming_premium.py        # premium SSE (incremental section parser) — NEW
    ├── stripe_subscriptions.py     # raw stripe subscription wrapper
    └── pdf_export.py
```

## Backlog
- **P1** Real Tinder screenshot end-to-end test (user task — vision endpoint is ready)
- **P1** Replace `usd_map` for crypto with live FX / `STRIPE_FX_*`
- **P1** Surface SSE error toast more prominently on premium streaming UI (currently caught, shown via sonner — already done in iter 4)
- **P2** Move rate-limit from in-memory deque to Redis when horizontal scaling
- **P2** Set `STRIPE_WEBHOOK_SECRET` in production .env to enforce signature verification (currently empty → dev mode with warning log)
- **P2** Atomic `findOneAndUpdate` for `apply_payment` race-safety
- **P2** Salvage strategy in streaming when final JSON parse fails
- **P2** Trace lead/guest subjects in audit logs (instead of always 'admin' on entitlement updates)
- **P3** Multi-user accounts
- **P3** Customer self-service portal beyond cancel/resume

## Key environment vars
- `JWT_SECRET`, `JWT_EXP_HOURS` (default 24)
- `OPEN_ACCESS` (true → app is public, no login required)
- `LOGIN_RATE_LIMIT_MAX`, `LOGIN_RATE_LIMIT_WINDOW_SEC` (defaults 5 / 900)
- `STRIPE_API_KEY`, `STRIPE_WEBHOOK_SECRET` (empty = dev mode)
- `OPENROUTER_API_KEY`, `OPENROUTER_MODEL_TEXT`, `OPENROUTER_MODEL_VISION`
