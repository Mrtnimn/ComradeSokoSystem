# ComradeSoko

**A Kenyan student marketplace for universities, colleges, TVETs, and polytechnics — built around the student semester lifecycle: moving in, swapping mid-stay, and clearing out before graduation.**

- **Live Web App:** [comradesoko.vercel.app](https://comradesoko.vercel.app)
- **Live API & Docs:** [comradesoko-api.onrender.com/api/docs/](https://comradesoko-api.onrender.com/api/docs/)
- **Health Check:** [comradesoko-api.onrender.com/api/health/](https://comradesoko-api.onrender.com/api/health/)

---

## Overview 

### Why ComradeSoko Exists (The Problem)
Every semester across Kenyan universities, colleges, TVETs, and polytechnics, thousands of students face the same two bottlenecks:
1. **Incoming freshers** spend days and extra money hunting down mattresses, kettles, study lamps, calculators, and first-year textbooks from scattered WhatsApp groups.
2. **Graduating or shifting students** struggle to sell bulky hostel furniture and appliances before move-out day, often leaving items behind or selling at steep losses.

General classifieds and noisy WhatsApp groups bury student items under unrelated listings from across the country. **ComradeSoko** solves this by organizing listings by **institution** (universities, colleges, TVETs, and polytechnics) and **student lifecycle stage**:

| Stage | Who It Helps | What Makes It Different |
|---|---|---|
| **Fresher Starter** | Incoming first-years | Curated day-one hostel essentials (mattresses, induction cookers, calculators, lab coats, textbooks) near your institution. |
| **Mid-Stay Swaps** | Continuing students | Buy, sell, or swap laptops, routers, bicycles, and academic services within your institution. |
| **Leavers' Clearance** | Finalists & moving students | Includes a **move-out deadline (`available_until`)** sorted by urgency so incoming buyers pick up items before departure. |

### How It Works for Students (3 Simple Steps)
1. **Find what you need:** Search by keyword, institution, category, listing type (*For Sale*, *Swap*, *Wanted*), or price.
2. **Tap "I'm interested":** Authenticated buyers send a short message; ComradeSoko emails the seller and generates a prefilled WhatsApp (`wa.me`) link so negotiations continue where students already chat.
3. **Meet in person & pay directly:** Students inspect the item in daylight at a safe spot near their institution and settle directly. Sellers can optionally promote a listing to the top of search results using **M-Pesa Express (STK Push)** in this sandbox demo.

### Scope, Trust & Honest Boundaries
- **Privacy by default:** Seller phone numbers and email addresses are **never** exposed in public listing or seller API responses. Contact details are only shared through the authenticated *"I'm interested"* workflow.
- **`.ac.ke` student email badge:** Accounts registered with a `.ac.ke` email receive a **Student email** badge. We deliberately chose domain validation over uploading national/student ID photos to protect student privacy under Kenya's Data Protection Act, 2019 (see tradeoffs below).
- **M-Pesa Sandbox Only:** Listing promotion payments (`KES 20` for `7 days`) run on **Safaricom Daraja Sandbox**. Taking real money in production requires a registered business PayBill/Till and Safaricom Go-Live approval.
- **No escrow or delivery:** ComradeSoko does not hold buyer funds between students; buyers and sellers meet in person at their institution.

---

## Technical Architecture & Developer's Guide

### Tech Stack

| Layer | Technology | Rationale |
|---|---|---|
| **Backend** | Python, Django 6.1, Django REST Framework, SimpleJWT, `django-filter`, `drf-spectacular` | Clean modular separation, strong ORM constraints, built-in Admin moderation, and auto-generated OpenAPI/Swagger docs. |
| **Database** | SQLite (dev) / PostgreSQL (prod) via `dj-database-url` | Zero-friction local setup with seamless switch to managed Postgres in production; queries avoid Postgres-only extensions so behavior matches across environments. |
| **Media** | Cloudinary (direct browser upload via server-generated SHA-1 signature) | Keeps image bytes off the Django server and applies on-the-fly resizing (`f_auto,q_auto,w_600,h_450`) to save mobile data. |
| **Payments** | Safaricom Daraja 3.0 M-Pesa Express (STK Push + STK Query, Sandbox) | Asynchronous STK initiation, DB-shared OAuth token cache, idempotent callback handling, and conservative reconciliation. |
| **Frontend** | React 19, Vite 8, React Router 7, Axios, Plain CSS + Design Tokens (`tokens.css`) | Small production bundle (`~120 kB` gzipped JS) with zero UI-kit overhead, WCAG-checked contrast, and mobile-first (`360px`) responsiveness. |
| **Hosting** | Render (Django + Gunicorn + WhiteNoise + Postgres) & Vercel (React SPA) | Free-tier friendly deployment with cold-start tolerance built into the client. |

### System Architecture

```mermaid
flowchart LR
    User["Student Browser (Mobile/Desktop)"] -->|"Static SPA (HTTPS)"| Vercel["Vercel (React+Vite)"]
    Vercel -->|"REST JSON+JWT Bearer (60s timeout)"| Render["Render Web Service (Django+DRF+Gunicorn)"]
    User -->|"Signed Direct Upload (No Auth Header)"| Cloudinary["Cloudinary CDN"]
    Render -->|"ORM via DATABASE_URL"| Postgres[("PostgreSQL (Prod)/SQLite (Dev)")]
    Render -->|"OAuth/STK Push/STK Query"| Daraja["Safaricom Daraja 3.0 (Sandbox)"]
    Daraja -->|"Async POST /api/payments/callback/&lt;token&gt;/"| Render
    Render -->|"Email Notification (SMTP/Console)"| Seller["Seller Inbox"]
```

### Django Modular Dependency Graph
Backend apps enforce strict **one-way dependencies** so payment or inquiry logic never leaks back into identity or catalog models:

```mermaid
flowchart TD
    payments["payments (DarajaToken, FeaturedPayment)"] --> catalog["catalog (Category, Listing, ListingImage, ListingReport)"]
    interests["interests (Interest)"] --> catalog
    catalog --> accounts["accounts (Custom User, Institution)"]
```

- **`accounts`**: Custom `User` model (`email` login, `username = None`, normalized Kenyan phone `254XXXXXXXXX`, `institution` FK, `is_email_verified`, auto-generated seller `slug`), `Institution`, JWT auth, and public seller summary.
- **`catalog`**: `Category`, `Listing` (indexed on `status`, `featured_until`, `institution`, `lifecycle_stage`, `price_kes`, `available_until`), `ListingImage`, `ListingReport`, Cloudinary SHA-1 signature endpoint, and `seed_demo` management command.
- **`interests`**: `Interest` (unique per `(listing, buyer)`), seller/active-listing validation, email trigger, and server-side prefilled `https://wa.me/...` link generation.
- **`payments`**: `DarajaToken` (shared OAuth cache), `FeaturedPayment`, STK Push client, idempotent callback handler, and `reconcile_payments` / `daraja_smoke` management commands.

### M-Pesa STK Push & Reconciliation Flow

```mermaid
sequenceDiagram
    actor Seller
    participant FE as React (MyListingsPage)
    participant API as Django (payments)
    participant DB as PostgreSQL
    participant MPesa as Daraja Sandbox

    Seller->>FE: Click "Feature with M-Pesa" & submit phone
    FE->>API: POST /api/payments/feature/
    API->>DB: Check ownership, active status & 60s phone cooldown
    API->>DB: Read shared DarajaToken (refresh only if expired)
    API->>MPesa: POST /mpesa/stkpush/v1/processrequest (Amount=int, Nairobi TZ)
    MPesa-->>API: 200 {CheckoutRequestID, ResponseCode: "0"}
    API->>DB: Create FeaturedPayment (status="pending")
    API-->>FE: 201 FeaturedPayment (start 60s UI button cooldown)

    par Async Callback (Primary)
        MPesa->>API: POST /api/payments/callback/<token>/
        API->>API: Constant-time token check & payload validation
        API->>DB: Lock row; ignore if final; verify Decimal amount
        alt ResultCode == 0 and amount >= expected
            API->>DB: Mark "paid" & extend listing.featured_until (+7 days)
        else ResultCode == 1032
            API->>DB: Mark "cancelled"
        else Other non-zero ResultCode
            API->>DB: Mark "failed"
        end
        API-->>MPesa: 200 {"ResultCode": 0, "ResultDesc": "Accepted"}
    and Polling / Fallback Query
        FE->>API: GET /api/payments/<id>/ (or ?reconcile=1)
        opt Pending >= 20s or manual check
            API->>MPesa: POST /mpesa/stkpushquery/v1/query
            API->>DB: Apply definitive ResultCode conservatively
        end
        API-->>FE: Updated status (reloads My Listings on "paid")
    end
```

---

### Key Engineering Decisions & Trade-Offs

1. **Shared DB-Backed Daraja OAuth Cache (`DarajaToken`) + Single Retry on `404.001.03`:**
   - Safaricom's Daraja docs specify that requesting a new OAuth token **invalidates any previously issued token**. Storing the token per worker process in memory would cause workers to invalidate each other's tokens. `DarajaToken` keeps one token per environment in the database with a 60-second expiry buffer, and `_post_daraja` retries **once** with `force_refresh=True` if Daraja returns `404.001.03`.
2. **Idempotent Callbacks & Conservative STK Query Reconciliation:**
   - Callbacks validate a path secret (`DARAJA_CALLBACK_TOKEN`) using `secrets.compare_digest`, look up `FeaturedPayment` by unique `checkout_request_id` under `select_for_update()`, verify `Decimal(str(paid_amount)) >= Decimal(amount_kes)`, and ignore duplicate callbacks on already-finalized payments—always acknowledging with `200 {"ResultCode": 0, "ResultDesc": "Accepted"}`.
   - When polling or running `reconcile_payments`, non-definitive/in-progress Daraja responses leave the payment `pending` rather than falsely failing it, and stale prompts expire after a configurable window (`--expire-minutes 20`).
3. **Resilient Frontend Auth & Cold-Start Handling ([client.js](file:///c:/Users/USER/Desktop/ComradeSokoSystem/frontend/src/api/client.js), [AuthContext.jsx](file:///c:/Users/USER/Desktop/ComradeSokoSystem/frontend/src/context/AuthContext.jsx)):**
   - Access tokens live only in memory; refresh tokens live in `localStorage` (with no `dangerouslySetInnerHTML` anywhere in the codebase).
   - A single shared `refreshPromise` prevents concurrent 401 responses from triggering parallel `/auth/refresh/` calls.
   - `isLoading` initializes synchronously from `Boolean(getStoredRefreshToken())` so `ProtectedRoute` never prematurely redirects to `/login` before hydration finishes.
   - Requests use a **60-second timeout** (triggering a non-intrusive `"The server is waking up"` banner after 3 seconds on Render's free tier) with **no automatic retry on `POST` requests** to prevent duplicate listings/interests/payments.
   - Network or offline failures during hydration preserve the stored refresh token and display a retry prompt instead of logging the user out.
4. **Query-Count Discipline & Active Featured Ordering:**
   - `ListingViewSet.get_queryset()` uses `select_related('seller', 'institution', 'category')`, `prefetch_related('images')`, and a portable `Case`/`When` annotation (`is_currently_featured = featured_until > now`) ordered by `('-is_currently_featured', '-created_at')` so expired featured listings never stay pinned above newer listings.
5. **Known MVP Trade-Offs (Documented Intentionally):**
   - **Domain-only `.ac.ke` check:** `RegisterSerializer` checks the email suffix without an SMTP confirmation loop; UI labels this **"Student email"** rather than "Verified".
   - **Client-side logout:** `SIMPLE_JWT` runs with `ROTATE_REFRESH_TOKENS = False` (no token blacklist table in MVP).
   - **Substring search (`icontains`):** Chosen over Postgres-only full-text/trigram search for SQLite/Postgres parity.

---

### API Endpoints Reference

Full interactive OpenAPI schema is served at `/api/docs/` and `/api/schema/`.

| Group | Method & Path | Auth | Notes |
|---|---|---|---|
| **Health** | `GET /api/health/` | Public | Returns `{"status": "ok"}` for Render health checks. |
| **Auth & Sellers** | `POST /api/auth/register/` | Public | Creates user, normalizes Kenyan phone, checks `.ac.ke`, returns JWT pair. |
| | `POST /api/auth/login/` | Public | Returns JWT access + refresh tokens. |
| | `POST /api/auth/refresh/` | Public | Exchanges refresh token for a new access token. |
| | `GET / PATCH /api/auth/me/` | Bearer | Read/update profile (`phone` normalized to `254XXXXXXXXX`). |
| | `GET /api/institutions/` | Public | Paginated list of Kenyan universities, colleges, TVETs, polytechnics. |
| | `GET /api/sellers/<slug>/` | Public | Public seller metadata + active listings (never exposes email/phone). |
| **Catalog** | `GET /api/categories/` | Public | Marketplace categories. |
| | `GET / POST /api/listings/` | Public / Bearer | Filterable (`institution`, `category`, `kind`, `listing_type`, `lifecycle_stage`, `min_price`, `max_price`, `available_before`), searchable, paginated. |
| | `GET / PATCH / DELETE /api/listings/<slug>/` | Public / Owner | Owner-only mutation permissions. |
| | `GET /api/listings/mine/` | Bearer | Seller's own active, sold, and removed listings. |
| | `POST /api/listings/<slug>/mark-sold/` | Owner | Marks listing `sold`. |
| | `POST /api/listings/<slug>/report/` | Bearer | Submits moderation `ListingReport` visible in Django Admin. |
| | `POST /api/uploads/cloudinary-signature/` | Bearer | Throttled (`30/hour`); returns signed params for direct Cloudinary upload (`503` if unconfigured). |
| **Interests** | `POST /api/interests/` | Bearer | Throttled (`20/hour`); blocks self-interest & inactive listings; emails seller + returns `wa.me` URL. |
| | `GET /api/interests/inbox/` | Bearer | Seller-only inbox of incoming buyer inquiries. |
| **Payments** | `GET /api/payments/config/` | Public | Returns configured `featured_price_kes` and `featured_days`. |
| | `POST /api/payments/feature/` | Bearer | Throttled (`15/hour`) + 60s phone cooldown; initiates Daraja STK Push. |
| | `GET /api/payments/<id>/` | Owner | Returns payment status; triggers STK Query reconciliation when `?reconcile=1` or pending >= 20s. |
| | `POST /api/payments/callback/<token>/` | Daraja | Validated against `DARAJA_CALLBACK_TOKEN`; idempotently processes STK callback. |

---

### Local Development Setup

#### Prerequisites
- Python 3.12+ (tested with Python 3.13.7)
- Node.js 20+ and `npm`

#### 1. Backend Setup (`backend/`)

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Generate a local `SECRET_KEY` and set it in `backend/.env` (never commit `.env`) through this PowerShell command:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Minimum local `backend/.env` values:
- `SECRET_KEY` (generated above)
- `DEBUG=True`
- `ALLOWED_HOSTS=127.0.0.1,localhost`
- `CORS_ALLOWED_ORIGINS=http://localhost:5173`
- Optional services (the app still boots without them and returns `503` on the specific upload/payment endpoint if missing):
  - `CLOUDINARY_URL` - required only for live image uploads
  - `DARAJA_ENV=sandbox`, `DARAJA_CONSUMER_KEY`, `DARAJA_CONSUMER_SECRET`, `DARAJA_SHORTCODE=174379`, `DARAJA_PASSKEY`, `DARAJA_CALLBACK_URL`, `DARAJA_CALLBACK_TOKEN` — required only for live STK Push tests

Run migrations, seed sample campus data, and start the API server:

```powershell
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 8000
```

> **Note:** `seed_demo` seeds 7 Kenyan institutions, 8 categories, 6 demo users, and 45 realistic listings. Reset demo user passwords in Django Admin (`/admin/`) before exposing any seeded database publicly.

#### 2. Frontend Setup (`frontend/`)

```powershell
cd frontend
npm install
Copy-Item .env.example .env
# In frontend/.env: VITE_API_URL=http://127.0.0.1:8000/api
npm run dev -- --port 5173
```

Open `http://localhost:5173`.

#### Useful Management Commands (`backend/`)
- `python manage.py seed_demo` — Idempotently seeds institutions, categories, demo accounts, and 45 listings (and backfills `sample.jpg` demo images if updated).
- `python manage.py reconcile_payments` — Queries pending M-Pesa payments older than `--min-age-minutes 2` via STK Query and expires stale ones past `--expire-minutes 20`.
- `python manage.py daraja_smoke --phone 254708374149 --amount 1` — Live sandbox smoke check for OAuth + STK Push (pass `--query <CheckoutRequestID>` to test STK Query).

---

### Automated Verification

```powershell
# Backend (44 unit & integration tests with mocked Cloudinary/Daraja HTTP calls)
cd backend
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe manage.py test

# Frontend (ESLint + Vite production bundle)
cd frontend
npm run lint
npm run build
```

---

### Deployment Guide (Render + Vercel)

1. **Backend on Render:**
   - Root Directory: `backend`
   - Build Command: `./build.sh` (installs requirements, runs `collectstatic`, `migrate`, and `seed_demo`)
   - Start Command: `gunicorn csoko.wsgi:application`
   - Set environment variables: `SECRET_KEY` (unique prod value), `DEBUG=False`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS=https://comradesoko.vercel.app`, `DATABASE_URL` (Render PostgreSQL), `CLOUDINARY_URL`, `DARAJA_*` (with a dedicated production `DARAJA_CALLBACK_TOKEN` and `DARAJA_CALLBACK_URL=https://comradesoko-api.onrender.com/api/payments/callback`).
2. **Frontend on Vercel:**
   - Root Directory: `frontend` (includes [vercel.json](file:///c:/Users/USER/Desktop/ComradeSokoSystem/frontend/vercel.json) for SPA client-side routing rewrites)
   - Build Command: `npm run build`, Output Directory: `dist`
   - Environment Variable: `VITE_API_URL=https://comradesoko-api.onrender.com/api`

---

### Portfolio Demo Script (3 Minutes)
1. **Student Lifecycle Entry (`/`)**: Show the Home instant search, category chips, lifecycle carousel, and **Fresher Starter** vs **Leavers' Clearance** (`available_until` move-out deadlines).
2. **Student Account & Privacy (`Register` / `/browse`)**: Point out the `.ac.ke` **Student email** badge and show that public `/api/listings/` and `/s/<slug>` responses contain **no** seller email or phone number.
3. **Create Listing & Direct Cloudinary Upload (`/listings/new`)**: Upload an image directly to Cloudinary (no auth header leaked) and publish a listing.
4. **Buyer Interest Flow (`/listings/:slug`)**: Click **"I'm interested"** → show the seller notification email/inbox (`/inbox`) and the prefilled `wa.me` WhatsApp link.
5. **M-Pesa Express Featured Payment (`/my-listings`)**: Click **"Feature with M-Pesa"**, enter Safaricom's sandbox test number **`254708374149`**, explain *"Safaricom's sandbox simulates prompts rather than ringing real phones, so I use the test number and show the live callback"*, and open Django Admin **Featured payments** to show the `CheckoutRequestID` and `Raw callback` payload arriving from Safaricom.
