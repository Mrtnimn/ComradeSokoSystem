# ComradeSoko

**A student campus marketplace for Kenya built around the student lifecycle: moving in, swapping mid-semester, and clearing out before graduation.**

- **Live Web App:** [https://comradesoko.vercel.app](https://comradesoko.vercel.app)
- **Live API & Interactive Docs:** [https://comradesoko-api.onrender.com/api/docs/](https://comradesoko-api.onrender.com/api/docs/)
- **Health Check:** [https://comradesoko-api.onrender.com/api/health/](https://comradesoko-api.onrender.com/api/health/)

> **Important Scope & Payment Notice:**
> M-Pesa featured-listing payments run on **Safaricom Daraja Sandbox only**. Production M-Pesa acceptance requires a registered business PayBill or Till number and Safaricom Go-Live approval. Buyers and sellers settle item purchases in person on campus—there is no escrow or in-app delivery.

---

## Part 1: Overview (For Hiring Managers, Instructors & Campus Users)

### What Problem Does ComradeSoko Solve?
Every semester across Kenyan universities, colleges, and TVETs, thousands of graduating or transferring students sell mattresses, induction cookers, textbooks, study desks, and laptops at the exact same time incoming first-year students are arriving and buying those exact items. Existing channels—crowded WhatsApp groups and generic classifieds—lose posts in chat noise, lack campus filtering, and expose phone numbers publicly.

**ComradeSoko** structures campus buying and selling around three predictable student moments:

1. **Fresher Starter (`/fresher-starter`)**: Day-one hostel essentials (mattresses, kettles, calculators, first-year books) from seniors at your own institution.
2. **Mid-Stay Swaps (`/browse`)**: Buy, sell, swap, or post "Wanted" requests for laptops, routers, lab coats, and tutoring mid-semester.
3. **Leavers' Clearance (`/leavers-clearance`)**: Outgoing students attach an `available_until` move-out date so incoming students can pick up items before graduation or hostel clearance.

### Key User Features
- **Instant Campus Search & Filtering:** Filter by institution (universities, colleges, TVETs, polytechnics), category, item/service kind, sale/swap/wanted type, lifecycle stage, and KES price range.
- **Student Email Trust Badge:** Users who register with a `.ac.ke` institutional email receive a **Student email** badge. *(Design trade-off: we check the `.ac.ke` domain rather than collecting national/student ID photos to avoid holding sensitive ID documents under Kenya's Data Protection Act, 2019.)*
- **Privacy-First Contact (`"I'm interested"`):** Public listing and seller pages (`/s/<slug>`) never expose emails or phone numbers. When a logged-in buyer taps **"I'm interested"**, ComradeSoko records the interest, emails the seller, shows the inquiry in the seller's **Inbox**, and gives the buyer a pre-filled WhatsApp (`https://wa.me/...`) link.
- **Seller Controls:** Post listings with up to 5 photos (uploaded directly to Cloudinary), edit items, mark items as **Sold**, or report suspicious listings for Django Admin moderation.
- **Featured Listings via M-Pesa Express (Sandbox):** Sellers can promote active listings to the top of browse results for 7 days (default KES 20, configurable) via M-Pesa STK Push.

### 5-Minute Live Demo Script
1. **Home & Lifecycle Browse:** Open [https://comradesoko.vercel.app](https://comradesoko.vercel.app), search `"Casio"` from the Hero bar, or tap a category chip and visit **Fresher Starter** and **Leavers' Clearance**.
2. **Account & Trust Boundary:** Register with a `.ac.ke` email (or log in) and note the **Student email** badge. Open `/api/listings/` or `/s/<slug>` to confirm no `email` or `phone` fields are exposed publicly.
3. **Post & Connect:** Create a listing with Cloudinary photos, then (from a second buyer account) tap **"I'm interested"** to see the seller email notification, seller **Inbox**, and pre-filled `wa.me` link.
4. **M-Pesa Featured Flow (Sandbox):** In **My Listings**, click **"Feature with M-Pesa"**, enter Safaricom's sandbox test number `254708374149` *(Safaricom's sandbox does not send prompts to real phones, so we use their test number and show the live callback arriving)*, and watch the status poll update from `pending` to the callback result recorded in Django Admin (**Featured payments**).

---

## Part 2: Technical Architecture (For Engineers & Reviewers)

### System Architecture

```mermaid
flowchart LR
    User["Student Browser (Mobile / Desktop)"] -->|"HTTPS SPA"| Vercel["React 19 + Vite (Vercel)"]
    Vercel -->|"JWT REST API (Axios)"| Render["Django 6 + DRF (Render / Gunicorn)"]
    Vercel -->|"Signed Direct Upload"| Cloudinary["Cloudinary CDN"]
    Render -->|"dj-database-url"| DB["PostgreSQL (Prod) / SQLite (Dev)"]
    Render -->|"OAuth, STK Push, STK Query"| Daraja["Safaricom Daraja Sandbox"]
    Daraja -->|"Async POST /api/payments/callback/<token>/"| Render
    Render -->|"Email Notification"| Email["SMTP / Console Email Backend"]
```

### Tech Stack
- **Backend:** Python 3.13, Django 6.1, Django REST Framework, `djangorestframework-simplejwt`, `django-filter`, `drf-spectacular` (OpenAPI/Swagger), `django-cors-headers`, `dj-database-url`, `psycopg[binary]`, `whitenoise`, `gunicorn`, `requests`, `python-dotenv`.
- **Database:** SQLite in local development (`DATABASE_URL` empty); PostgreSQL in production via `DATABASE_URL` (no Postgres-only SQL features; search uses portable `icontains`).
- **Media:** Direct browser-to-Cloudinary uploads authorized by a server-side SHA-1 signature (`POST /api/uploads/cloudinary-signature/`).
- **Frontend:** React 19, Vite 8, React Router 7, Axios, custom CSS design tokens (`frontend/src/styles/tokens.css`, zero external UI kit).

### Backend App Structure & Dependency Direction
Dependencies are strictly one-way to prevent circular imports and isolate payment/auth logic:

```text
payments ──▶ catalog ──▶ accounts
interests ──▶ catalog ──▶ accounts
```

| App | Responsibility | Key Models |
|---|---|---|
| `accounts` | Custom email-login `User` (auto seller `slug`, Kenyan phone normalization `254XXXXXXXXX`, `.ac.ke` check) & Kenyan institutions | `User`, `Institution` |
| `catalog` | Listings, categories, Cloudinary image URLs, moderation reports, active-featured query annotation, `seed_demo` | `Category`, `Listing`, `ListingImage`, `ListingReport` |
| `interests` | Authenticated buyer interest creation, seller email notification, server-side `wa.me` link builder, seller inbox | `Interest` |
| `payments` | Shared `DarajaToken` cache, M-Pesa Express STK Push, idempotent callback handler, STK Query reconciliation | `DarajaToken`, `FeaturedPayment` |

### Key Engineering Decisions & Safeguards
- **Shared Daraja OAuth Token Store:** Safaricom invalidates prior OAuth tokens whenever a new token is requested. `DarajaToken` caches the active token in the database across workers, and `_post_daraja` refreshes once and retries on `404.001.03`.
- **Idempotent Callbacks & Trust-the-Record Verification:** `DarajaCallbackView` validates a constant-time `DARAJA_CALLBACK_TOKEN` path segment, matches `CheckoutRequestID` inside `transaction.atomic()` with `select_for_update()`, ignores duplicate callbacks on final-state payments (`200 {"ResultCode": 0, "ResultDesc": "Accepted"}`), and validates `Decimal(str(paid_amount)) >= Decimal(locked.amount_kes)` before extending `listing.featured_until`.
- **60-Second Same-Phone Lock Guard & Rate Throttling:** Prevents Daraja's `Unable to lock subscriber` error by blocking duplicate `pending` prompts for the same phone within 60 seconds, backed by DRF `ScopedRateThrottle` (`15/hour`) and a 60s UI cooldown.
- **Conservative STK Query Reconciliation:** `GET /api/payments/<id>/` (after 20s or `?reconcile=1`) and `python manage.py reconcile_payments` query Daraja for delayed callbacks, branching on `(errorCode, errorMessage)` and expiring stale prompts without falsely failing in-flight transactions.
- **Frontend Auth & Cold-Start Resilience:** Access tokens stay in memory; refresh tokens sit in `localStorage`. One shared refresh promise prevents concurrent 401 refresh races, `isLoading` blocks premature redirects during hydration, and network/timeout errors (60s timeout + `"server is waking up"` banner) preserve the session with a retry prompt instead of logging the user out.

### API Endpoints

| Method & Path | Auth | Purpose |
|---|---|---|
| `GET /api/health/` | Public | Service health check (`{"status": "ok"}`) |
| `GET /api/docs/` | Public | Swagger UI OpenAPI documentation |
| `POST /api/auth/register/` | Public | Register user, normalize Kenyan phone, check `.ac.ke` domain |
| `POST /api/auth/login/` | Public | Obtain JWT access & refresh pair |
| `POST /api/auth/refresh/` | Public | Refresh JWT access token |
| `GET/PATCH /api/auth/me/` | Authenticated | Read or update current user profile & phone |
| `GET /api/institutions/` | Public | List Kenyan universities, colleges, TVETs & polytechnics |
| `GET /api/categories/` | Public | List marketplace categories |
| `GET /api/sellers/<slug>/` | Public | Public seller profile & active listings (no email/phone) |
| `GET/POST /api/listings/` | Public read / Auth write | Search, filter, paginate listings; create listing |
| `GET/PATCH/DELETE /api/listings/<slug>/` | Public read / Owner write | Retrieve, update, or delete listing |
| `GET /api/listings/mine/` | Authenticated | Seller's own listings across all statuses |
| `POST /api/listings/<slug>/mark-sold/` | Owner | Mark active listing as sold |
| `POST /api/listings/<slug>/report/` | Authenticated | Submit moderation report |
| `POST /api/uploads/cloudinary-signature/` | Authenticated | Generate signed Cloudinary upload parameters |
| `POST /api/interests/` | Authenticated | Record buyer interest, email seller, return `wa.me` link |
| `GET /api/interests/inbox/` | Authenticated | Seller's received buyer interests |
| `GET /api/payments/config/` | Public | Current `featured_price_kes` and `featured_days` |
| `POST /api/payments/feature/` | Authenticated (Owner) | Initiate M-Pesa Express STK Push (`15/hour` throttle) |
| `GET /api/payments/<id>/` | Authenticated (Owner) | Poll payment status & trigger STK Query reconciliation |
| `POST /api/payments/callback/<token>/` | Callback token | Idempotent Daraja STK Push callback receiver |

---

### Local Development Setup

#### 1. Backend (`backend/`)
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # Fill in SECRET_KEY and optional Cloudinary/Daraja keys
python manage.py migrate
python manage.py seed_demo    # Seeds 7 institutions, 8 categories, 6 demo users, 45 listings
python manage.py runserver 8000
```

#### 2. Frontend (`frontend/`)
```powershell
cd frontend
npm install
Copy-Item .env.example .env   # VITE_API_URL=http://127.0.0.1:8000/api
npm run dev
```

#### 3. Verification & Management Commands
```powershell
# Backend checks & automated test suite (44 tests with mocked HTTP)
cd backend
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe manage.py test

# Reconcile stale pending payments (expires prompts older than 20 minutes by default)
.\venv\Scripts\python.exe manage.py reconcile_payments

# Live Daraja sandbox smoke test (requires DARAJA_* credentials in backend/.env)
.\venv\Scripts\python.exe manage.py daraja_smoke --phone 254708374149 --amount 1

# Frontend lint & production bundle
cd frontend
npm run lint
npm run build
```

---

### Environment Variables (Names Only)

**Backend (`backend/.env`):**
- **Django:** `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`
- **Database:** `DATABASE_URL` *(empty = SQLite; set to PostgreSQL URL in production)*
- **Cloudinary:** `CLOUDINARY_URL`
- **Email:** `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`
- **Daraja (Sandbox):** `DARAJA_ENV`, `DARAJA_CONSUMER_KEY`, `DARAJA_CONSUMER_SECRET`, `DARAJA_SHORTCODE`, `DARAJA_PASSKEY`, `DARAJA_CALLBACK_URL`, `DARAJA_CALLBACK_TOKEN`, `FEATURED_PRICE_KES`, `FEATURED_DAYS`

**Frontend (`frontend/.env`):**
- `VITE_API_URL` *(e.g. `http://127.0.0.1:8000/api` locally or `https://comradesoko-api.onrender.com/api` in production)*

---

### Deployment Notes
- **Frontend (Vercel):** Configured with [frontend/vercel.json](file:///c:/Users/USER/Desktop/ComradeSokoSystem/frontend/vercel.json) SPA rewrites (`/(.*) -> /index.html`).
- **Backend (Render):** [backend/build.sh](file:///c:/Users/USER/Desktop/ComradeSokoSystem/backend/build.sh) installs dependencies, runs `collectstatic --no-input`, applies `migrate`, and runs idempotent `seed_demo` automatically on deploy (no paid Render Shell required).
