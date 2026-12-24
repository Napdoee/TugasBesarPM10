# Sistem Pengelolaan Laboratorium Komputer

A two-server web application for managing computer laboratory equipment loans,
role-based access control, tool condition feedback, and real-time monitoring:

- **Backend (`backend/`)**: Python FastAPI JSON REST API + WebSocket server with
  layered architecture, SQLite fallback (`LAB_DB_PATH`) or PostgreSQL/Supabase
  (`DATABASE_URL`), PBKDF2-SHA256 + HMAC-SHA256 bearer auth, AI eligibility
  evaluation with retry/fallback, and in-memory HTTP audit logging.
- **Frontend (`frontend/`)**: Node.js Express + EJS + Tailwind CSS v4 server
  that stores the session token in an HttpOnly `lab_token` cookie, proxies
  `/api/*` requests to `BACKEND_URL`, and renders all Indonesian UI pages
  including `/ssr` and `/csr`.

Both servers are decoupled so they can run locally or deploy as separate
Railway services.

## Fitur Utama

- **Authentication & RBAC**:
  - `admin` (lab assistant): full access to tool CRUD, class account
    management, loan approval/rejection/return, AI evaluation, condition
    feedback handling, live WebSocket monitoring, and HTTP log summary.
  - `kelas` (one shared account per class): view tool catalog with images and
    live stock, submit loan requests, view own class loans, and submit tool
    condition feedback.
- **Tool Catalog & Images**: CRUD with Indonesian validation messages; every tool
  displays an image (`gambar_url` or `/images/placeholder.svg`).
- **Loan Lifecycle**: atomic stock reservation on creation (`menunggu` ->
  `disetujui` / `ditolak`, `disetujui` -> `dikembalikan`) with `uuid4().hex`
  token.
- **Condition Feedback (`umpan_balik`)**: classes report tool condition
  (`baik`, `rusak`, `error`) and admins mark reports `ditangani`.
- **AI Evaluator & Resilience**: `MockAIEvaluator` behind `IAIEvaluator` with
  `RetryFallbackEvaluator` (1 initial + 3 retries, 0.2/0.4/0.8 s exponential
  backoff, 2 s timeout, JSONL logging to `logs/application.json`, labelled
  fallback).
- **Live Monitoring (`WS /ws?token=`)**: admin-only WebSocket with online
  counter, 5 s `tick` updates, `ping`/`pong`, and exponential reconnect backoff.
- **Audit Log (`/api/logs/summary`)**: immutable `LogEntry` namedtuple tracker
  summarizing HTTP requests by status code, endpoints, and unique IPs.
- **CSR vs SSR Comparison (`/csr` vs `/ssr`)**: same catalog and images,
  measured with Chrome Lighthouse 12.8.2 under mobile Fast 3G throttling.

## Arsitektur

```mermaid
flowchart TD
    browser["Browser (EJS / Tailwind / Vanilla JS)"]
    subgraph fe["Frontend Server (Node.js + Express, port 3000)"]
        express["frontend/src/server.js<br/>HttpOnly lab_token cookie + /api/* proxy"]
        views["frontend/views/*.ejs<br/>/login, /, /alat, /peminjaman, /umpan-balik, /akun, /monitoring, /logs, /csr, /ssr"]
        fejs["frontend/public/js/<br/>csr.js, monitoring.js, pages.js, confirm.js"]
    end
    subgraph be["Backend Server (FastAPI + Uvicorn, port 8000)"]
        api["backend/api/routes.py<br/>REST API + RBAC"]
        ws["backend/websocket/routes.py<br/>WS /ws?token= (admin)"]
        audit["AuditLogMiddleware<br/>backend/audit_log/middleware.py"]
        auth["AuthService<br/>backend/business_logic/auth_service.py"]
        service["LabServiceImpl<br/>backend/business_logic/service.py"]
        retry["RetryFallbackEvaluator<br/>backend/retry_fallback/resilient.py"]
        repo["LabRepository<br/>backend/data_access/repository.py"]
        db["Database (SQLite / PostgreSQL)"]
    end

    browser --> express
    express --> views
    browser --> fejs
    fejs -->|"fetch /api/* (via Express proxy)"| express
    fejs -->|"WS /ws?token="| ws
    express -->|"HTTP + Bearer token"| api
    api --> auth
    api --> service
    ws --> auth
    ws --> service
    audit -->|"HTTP only"| api
    service --> retry
    service --> repo
    auth --> repo
    repo --> db
```

Layering rule: `api / websocket -> business_logic -> data_access`. Routes contain
no SQL and no business rules; services depend on `abc.ABC` interfaces injected
via constructors in `backend/dependencies.py`. See `docs/ADR-001.md`.

## Struktur Proyek

```text
.
├── .env.example
├── .gitignore
├── PANDUAN-TIM.md
├── README.md
├── requirements.txt
├── backend/
│   ├── config.py
│   ├── dependencies.py
│   ├── exceptions.py
│   ├── main.py
│   ├── security.py
│   ├── ai_evaluator/
│   ├── api/
│   ├── audit_log/
│   ├── business_logic/
│   │   ├── auth_service.py
│   │   ├── interfaces.py
│   │   ├── service.py
│   │   └── solid/            # Python SOLID demo (SRP, OCP, LSP, ISP, DIP)
│   ├── data/                 # SQLite *.db (gitignored)
│   ├── data_access/
│   ├── presentation/         # Minimal stub router
│   ├── retry_fallback/
│   └── websocket/
├── frontend/
│   ├── package.json
│   ├── tailwind.config.js
│   ├── src/
│   │   └── server.js
│   ├── views/
│   │   ├── partials/         # header.ejs, footer.ejs
│   │   ├── login.ejs, index.ejs, alat.ejs, alat_detail.ejs
│   │   ├── peminjaman.ejs, umpan_balik.ejs, akun.ejs
│   │   ├── monitoring.ejs, logs.ejs, csr.ejs, ssr.ejs, error.ejs
│   └── public/
│       ├── styles.css        # Compiled Tailwind CSS v4
│       ├── fonts/
│       ├── images/           # Tool SVGs + placeholder.svg
│       └── js/               # csr.js, monitoring.js, pages.js, confirm.js
├── docs/
│   ├── ADR-001.md .. ADR-004.md
│   ├── CONTRACT.md
│   ├── ERD.md
│   ├── LIGHTHOUSE.md
│   ├── PRD.md
│   ├── PROMPT_A.md
│   ├── PROMPT_B.md
│   └── TESTING.md
└── tests/
```

## Menjalankan Secara Lokal

Docker is **not** required. Run the FastAPI backend and Express frontend in two
terminals:

```bash
# 1. Backend setup (Python 3.11+)
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn backend.main:app --reload --port 8000

# 2. Frontend setup (Node.js 22+)
cd frontend
npm install
npm run build:css
BACKEND_URL=http://127.0.0.1:8000 FRONTEND_PORT=3000 node src/server.js
```

Default admin credentials on first run (from `.env.example`): `admin` /
`admin123` (configurable via `ADMIN_USERNAME` and `ADMIN_PASSWORD`).
Open <http://127.0.0.1:3000/login>. Backend health check is at
<http://127.0.0.1:8000/health> and Swagger docs at <http://127.0.0.1:8000/docs>.

Notes on `.env`:
- `.env` is gitignored and must never be committed.
- `SECRET_TOKEN` signs HMAC-SHA256 bearer tokens and is never printed or logged.
- Leave `DATABASE_URL=` empty for local SQLite (`LAB_DB_PATH=backend/data/lab.db`),
  or set `DATABASE_URL` for PostgreSQL / Supabase.

## Halaman dan API

Frontend pages (`frontend/src/server.js`):

| Path | Role | Purpose |
|---|---|---|
| `/login`, `/logout` | Public | Sign in and clear `lab_token` cookie |
| `/` | `admin`, `kelas` | Dashboard: stock totals, active queue, low-stock tools |
| `/alat` | `admin`, `kelas` | Tool catalog with images (CRUD forms for `admin`) |
| `/alat/:id` | `admin`, `kelas` | Tool detail, edit form (`admin`), related loans |
| `/peminjaman` | `admin`, `kelas` | Loan request form; all loans + actions for `admin`, own loans for `kelas` |
| `/umpan-balik` | `admin`, `kelas` | Submit condition feedback; view all & mark `ditangani` (`admin`) |
| `/akun` | `admin` | Manage shared class accounts (`kelas`) |
| `/monitoring` | `admin` | Live WebSocket queue, online counter, activity log |
| `/logs` | `admin` | HTTP audit log summary |
| `/csr` | `admin`, `kelas` | Client-side rendered catalog (`fetch('/api/alat')`) |
| `/ssr` | `admin`, `kelas` | Server-side rendered catalog (rendered in initial HTML) |

REST & WebSocket endpoints (`backend/api/routes.py`, `backend/websocket/routes.py`):

| Method and path | Role | Success | Errors |
|---|---|---|---|
| `GET /health` | Public | 200 `{"status":"ok","dependencies":{"db":"ok"}}` | 503 |
| `POST /api/auth/login` | Public | 200 `LoginResponse` | 401, 422 |
| `GET /api/auth/me` | Any auth | 200 `AkunPublic` | 401 |
| `GET /api/akun` | `admin` | 200 `[AkunPublic]` | 401, 403 |
| `POST /api/akun` | `admin` | 201 `AkunPublic` | 401, 403, 409, 422 |
| `PATCH /api/akun/{id}/password` | `admin` | 200 `AkunPublic` | 401, 403, 404, 422 |
| `DELETE /api/akun/{id}` | `admin` | 204 | 401, 403, 404, 422 |
| `GET /api/alat` | Any auth | 200 `[Alat]` | 401 |
| `POST /api/alat` | `admin` | 201 `Alat` | 401, 403, 422 |
| `GET /api/alat/{id}` | Any auth | 200 `Alat` | 401, 404 |
| `PUT /api/alat/{id}` | `admin` | 200 `Alat` | 401, 403, 404, 422 |
| `DELETE /api/alat/{id}` | `admin` | 204 | 401, 403, 404, 409 |
| `POST /api/peminjaman` | Any auth | 201 `Peminjaman` | 401, 404, 409, 422 |
| `GET /api/peminjaman` | `admin` | 200 `[Peminjaman]` | 401, 403 |
| `GET /api/peminjaman/saya` | Any auth | 200 `[Peminjaman]` | 401 |
| `GET /api/peminjaman/{id}` | Any auth | 200 `Peminjaman` (`kelas` own only) | 401, 403, 404 |
| `PATCH /api/peminjaman/{id}/status` | `admin` | 200 `Peminjaman` | 401, 403, 404, 409, 422 |
| `POST /api/peminjaman/{id}/evaluate` | `admin` | 200 `GradingSummary` | 401, 403, 404 |
| `GET /api/umpan-balik` | `admin` | 200 `[UmpanBalik]` | 401, 403 |
| `POST /api/umpan-balik` | Any auth | 201 `UmpanBalik` | 401, 404, 422 |
| `PATCH /api/umpan-balik/{id}/status` | `admin` | 200 `UmpanBalik` | 401, 403, 404, 422 |
| `GET /api/logs/summary` | `admin` | 200 `LogSummary` | 401, 403 |
| `WS /ws?token=<bearer>` | `admin` | `welcome` / `online` / `tick` / `pong` | `4401`, `4403` |

## Topik Praktikum (10 Modul)

| # | Topic | Implementation Files |
|---|---|---|
| 1 | Python Immutable Data Structure and Log Tracker | `backend/audit_log/models.py` (`LogEntry` namedtuple), `backend/audit_log/tracker.py` (`MemoryLogTracker`), `backend/audit_log/interfaces.py`, `backend/audit_log/middleware.py` |
| 2 | SOLID: SRP, OCP, LSP (Python, no Java) | `backend/business_logic/solid/processor.py`, `printer.py`, `storage.py`, `interfaces.py` (`ITaxCalculator`, `DosenTax`, `StaffTax`, `MahasiswaTax`) |
| 3 | Five SOLID Principles: adds ISP and DIP (Python, no Java) | `backend/business_logic/solid/interfaces.py` (`IReportGenerator`, `IDataExporter`), `demo.py`, `printer.py`, `storage.py` |
| 4 | Git Version Control and Environment Configuration | `backend/config.py` (`python-dotenv`, `Settings`), `.env.example`, `.gitignore`, Git branch/PR history |
| 5 | Layered Architecture and Error Handling in Python | `backend/business_logic/service.py`, `auth_service.py`, `backend/data_access/repository.py`, `backend/exceptions.py`, `backend/dependencies.py`, `docs/ADR-001.md` |
| 6 | REST API and Pydantic Validation with FastAPI | `backend/api/routes.py`, `backend/api/schemas.py`, `backend/main.py`, `backend/security.py` |
| 7 | AI Evaluator with Pydantic and Abstract Interface | `backend/ai_evaluator/interfaces.py`, `mock.py`, `schemas.py` (`GradingSummary`), `fallback.py` |
| 8 | Retry, Exponential Backoff, and Fallback Service | `backend/retry_fallback/resilient.py` (`RetryFallbackEvaluator`), `jsonl_logger.py`, `docs/ADR-002.md` |
| 9 | WebSocket, Real-Time Monitoring, and Server Push | `backend/websocket/manager.py`, `routes.py`, `frontend/public/js/monitoring.js`, `frontend/views/monitoring.ejs`, `docs/ADR-003.md` |
| 10 | CSR, SSR, and Lighthouse | `frontend/src/server.js` (`/csr`, `/ssr`), `frontend/views/csr.ejs`, `frontend/views/ssr.ejs`, `frontend/public/js/csr.js`, `docs/ADR-004.md`, `docs/LIGHTHOUSE.md` |

## Perbandingan CSR vs SSR (Lighthouse)

Measured on the Node.js Express/EJS/Tailwind frontend (`http://127.0.0.1:3010`)
backed by FastAPI (`http://127.0.0.1:8010`) using Lighthouse `12.8.2`, mobile
form factor (`412x823`, DPR `1.75`), and simulated Fast 3G throttling
(`rttMs=150`, `throughputKbps=1638.4`, `cpuSlowdownMultiplier=4`). Full commands
and raw metrics are in `docs/LIGHTHOUSE.md`.

| Metric | `/csr` | `/ssr` |
|---|---|---|
| Performance score | 0.95 | 0.99 |
| FCP (First Contentful Paint) | 1509.56 ms (1.5 s) | 1512.84 ms (1.5 s) |
| LCP (Largest Contentful Paint) | 2034.56 ms (2.0 s) | 1737.84 ms (1.7 s) |
| CLS (Cumulative Layout Shift) | 0.123 | 0 |
| TBT (Total Blocking Time) | 0 ms | 0 ms |
| Network requests | 15 | 13 |

Analysis: both pages reach FCP at ~1.5 s, because the initial HTML document is
small in both cases. After FCP, `/ssr` wins on LCP (`1.7 s` vs `2.0 s`),
visual stability (`0` vs `0.123` CLS), and network efficiency (`13` vs `15`
requests) because tool rows and `<img src="...">` elements are already in the
server-rendered HTML, whereas `/csr` must wait for `frontend/public/js/csr.js`
to fetch `/api/alat` and replace the loading placeholder.

## Pengujian

```bash
# Full automated suite (SQLite; Postgres tests opt-in via TEST_DATABASE_URL)
.venv\Scripts\python.exe -m pytest -q

# SOLID demonstration
.venv\Scripts\python.exe -m backend.business_logic.solid.demo
```

Observed results:
- SQLite suite: **110 passed, 5 skipped** (Postgres tests skipped when `TEST_DATABASE_URL` is unset).
- PostgreSQL 17.6 integration suite (`tests/test_postgres.py`): **5 passed**.
- Live two-server HTTP smoke (`:8010` backend + `:3010` frontend): **68/68 checks passed**.
