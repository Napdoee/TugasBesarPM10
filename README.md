# Sistem Pengelolaan Laboratorium Komputer

A FastAPI application for managing laboratory equipment loans: one place to see
the tool catalog, submit and validate loan requests, watch the approval queue,
and review activity. Students browse the catalog and submit requests; the lab
assistant manages tools, approves or rejects and returns loans, watches the
queue in real time, and reads the request log. The application runs locally
with `uvicorn` against a local SQLite file; there is no Docker, no external
service, and no login.

Feature list:

- Tool catalog CRUD with Indonesian validation messages.
- Loan requests with a token, atomic stock reservation, and a status lifecycle
  (`menunggu` → `disetujui` / `ditolak`, `disetujui` → `dikembalikan`).
- Eligibility evaluation returning grade, score, notes, and source.
- Resilient evaluator: timeout, retry with exponential backoff, labelled
  fallback.
- Live monitoring over WebSocket with an online counter and a queue that
  refreshes every 5 s.
- In-memory activity log summarised by status code, endpoint, and unique IP.
- A CSR and an SSR page rendering the same catalog, compared with Lighthouse.

## Arsitektur

```mermaid
flowchart TD
    subgraph presentasi["Presentasi"]
        pages["backend/presentation/routes.py<br/>halaman HTML"]
        rest["backend/api/routes.py<br/>router REST"]
        ws["backend/websocket/routes.py<br/>WS /ws"]
        audit["AuditLogMiddleware<br/>backend/audit_log/middleware.py"]
    end
    subgraph logika["Business logic"]
        service["LabServiceImpl<br/>backend/business_logic/service.py"]
        retry["RetryFallbackEvaluator<br/>backend/retry_fallback/resilient.py"]
        solid["Modul SOLID<br/>backend/business_logic/solid/"]
    end
    subgraph akses["Data access"]
        repo["SqliteLabRepository<br/>backend/data_access/repository.py"]
        db["Database sqlite3<br/>backend/data_access/database.py"]
    end
    tracker["MemoryLogTracker<br/>backend/audit_log/tracker.py"]
    mock["MockAIEvaluator<br/>backend/ai_evaluator/mock.py"]
    wiring["backend/dependencies.py<br/>get_lab_service / get_log_tracker / get_connection_manager"]

    pages -->|"Depends"| service
    rest -->|"Depends"| service
    ws --> service
    audit --> tracker
    wiring -.->|"constructor injection"| service
    wiring -.->|"constructor injection"| tracker
    wiring -.->|"constructor injection"| ws
    service --> retry
    retry --> mock
    service --> repo
    repo --> db
    solid -.->|"pola yang sama"| service
```

Layering rule: `presentation -> business_logic -> data_access`. Routes contain
no SQL and no business rules; the service depends only on `abc.ABC`
interfaces (`LabService`, `ILabRepository`, `IAIEvaluator`, `ILogTracker`),
and every collaborator is passed in through a constructor.

Wiring lives only in `backend/dependencies.py`, which exposes
`get_lab_service()`, `get_log_tracker()`, and `get_connection_manager()`.
Routes reach them with FastAPI `Depends`. See `docs/ADR-001.md`.

## Struktur Proyek

```text
.
├── .env.example
├── .gitignore
├── AGENTS.md
├── CLAUDE.md
├── PANDUAN-TIM.md
├── README.md
├── requirements.txt
├── backend/
│   ├── __init__.py
│   ├── config.py
│   ├── dependencies.py
│   ├── exceptions.py
│   ├── utils.py
│   ├── ai_evaluator/
│   │   ├── __init__.py
│   │   ├── fallback.py
│   │   ├── interfaces.py
│   │   ├── mock.py
│   │   └── schemas.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── schemas.py
│   ├── audit_log/
│   │   ├── __init__.py
│   │   ├── interfaces.py
│   │   ├── middleware.py
│   │   ├── models.py
│   │   ├── stub.py
│   │   └── tracker.py
│   ├── business_logic/
│   │   ├── __init__.py
│   │   ├── interfaces.py
│   │   ├── service.py
│   │   ├── stub.py
│   │   └── solid/
│   │       ├── __init__.py
│   │       ├── demo.py
│   │       ├── interfaces.py
│   │       ├── printer.py
│   │       ├── processor.py
│   │       └── storage.py
│   ├── data/
│   │   └── lab.db            # SQLite file, created on first run, gitignored
│   ├── data_access/
│   │   ├── __init__.py
│   │   ├── database.py
│   │   ├── interfaces.py
│   │   ├── repository.py
│   │   └── schema.py
│   ├── presentation/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── retry_fallback/
│   │   ├── __init__.py
│   │   ├── jsonl_logger.py
│   │   └── resilient.py
│   ├── static/
│   │   ├── app.js
│   │   ├── fonts/
│   │   └── style.css
│   ├── templates/
│   │   ├── alat.html
│   │   ├── alat_detail.html
│   │   ├── base.html
│   │   ├── csr.html
│   │   ├── error.html
│   │   ├── index.html
│   │   ├── logs.html
│   │   ├── monitoring.html
│   │   ├── peminjaman.html
│   │   ├── ssr.html
│   │   └── partials/
│   │       ├── katalog_tabel.html
│   │       └── macros.html
│   └── websocket/
│       ├── __init__.py
│       ├── manager.py
│       └── routes.py
├── docs/
│   ├── ADR-001.md
│   ├── ADR-002.md
│   ├── ADR-003.md
│   ├── ADR-004.md
│   ├── CONTRACT.md
│   ├── ERD.md
│   ├── LIGHTHOUSE.md
│   ├── PHASE0.md
│   ├── PRD.md
│   ├── PROMPT_A.md
│   ├── PROMPT_B.md
│   └── TESTING.md
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── helpers.py
    ├── test_api.py
    ├── test_audit_log.py
    ├── test_config.py
    ├── test_data_access.py
    ├── test_evaluator_retry.py
    ├── test_rendering.py
    ├── test_solid.py
    └── test_websocket.py
```

## Menjalankan Secara Lokal

Docker is **not** required, and there is **no external service**: the
application uses a local SQLite file (`backend/data/lab.db` by default).

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn backend.main:app --reload --port 8000
```

Notes on `.env`:

- `.env` is gitignored and must never be committed; only `.env.example` is
  tracked.
- `SECRET_TOKEN` is read by `backend/config.py` with `python-dotenv` and is
  never printed, logged, or returned by any endpoint.
- `APP_HOST=127.0.0.1`, `APP_PORT=8000`, `LAB_DB_PATH=backend/data/lab.db`;
  relative paths resolve from the repository root.

Health check: <http://127.0.0.1:8000/health> returns
`{"status":"ok","dependencies":{"db":"ok"}}` (503 with `"db":"error"` when the
database is unreachable). API documentation is at `/docs`.

## Halaman dan API

HTML pages (all served by `backend/presentation/routes.py`):

| Path | Purpose |
|---|---|
| `/` | Dashboard: stock totals, approval queue, tools with low stock, request counters. |
| `/alat` | Tool catalog with create, edit, and delete forms. |
| `/alat/{id}` | Tool detail with the edit form and the loans that reference the tool. |
| `/peminjaman` | Loan form, loan queue, approve / reject / return actions, and "Evaluasi AI". |
| `/monitoring` | Live monitoring: online counter, connection status, pending queue, activity history. |
| `/logs` | Activity log summary: requests per status code, endpoints per status, unique IPs. |
| `/csr` | Client-side rendered catalog: empty table body filled by `fetch('/api/alat')`. |
| `/ssr` | Server-side rendered catalog: the same rows already present in the HTML. |

REST endpoints (from `docs/CONTRACT.md`):

| Method and path | Success | Errors |
|---|---|---|
| `GET /health` | 200 `{"status":"ok","dependencies":{"db":"ok"}}` | 503 |
| `GET /api/alat` | 200 [Alat] | |
| `POST /api/alat` | 201 Alat | 422 |
| `GET /api/alat/{id}` | 200 Alat | 404 |
| `PUT /api/alat/{id}` | 200 Alat | 404, 422 |
| `DELETE /api/alat/{id}` | 204 (empty body) | 404, 409 |
| `POST /api/peminjaman` | 201 Peminjaman | 404, 409, 422 |
| `GET /api/peminjaman` | 200 [Peminjaman], newest first | |
| `GET /api/peminjaman/{id}` | 200 Peminjaman | 404 |
| `PATCH /api/peminjaman/{id}/status` | 200 Peminjaman | 404, 409, 422 |
| `POST /api/peminjaman/{id}/evaluate` | 200 GradingSummary | 404 |
| `GET /api/logs/summary` | 200 LogSummary | |
| `WS /ws` | WebSocket handshake, then `welcome` / `online` / `tick` / `pong` frames | |

## Topik Praktikum

| # | Topic | Files |
|---|---|---|
| 1 | Python Immutable Data Structure and Log Tracker | `backend/audit_log/models.py` (immutable `LogEntry` namedtuple), `backend/audit_log/tracker.py` (`MemoryLogTracker`, `Counter` / `defaultdict` / `set`), `backend/audit_log/interfaces.py`, `backend/audit_log/middleware.py` |
| 2 | SOLID: SRP, OCP, LSP (Python, no Java) | `backend/business_logic/solid/processor.py` (SRP), `backend/business_logic/solid/printer.py`, `backend/business_logic/solid/storage.py`, `backend/business_logic/solid/interfaces.py` (`ITaxCalculator`, `DosenTax`, `StaffTax`, `MahasiswaTax`) |
| 3 | Five SOLID Principles: adds ISP and DIP (Python, no Java) | `backend/business_logic/solid/interfaces.py` (`IReportGenerator`, `IDataExporter`), `backend/business_logic/solid/demo.py` (swappable implementations), `backend/business_logic/solid/printer.py`, `backend/business_logic/solid/storage.py` |
| 4 | Git Version Control and Environment Configuration | `backend/config.py` (`python-dotenv`, `Settings`), `.env.example`, `.gitignore`, branch and commit history |
| 5 | Layered Architecture and Error Handling in Python | `backend/business_logic/service.py`, `backend/business_logic/interfaces.py`, `backend/data_access/repository.py`, `backend/exceptions.py`, `backend/dependencies.py`, `docs/ADR-001.md` |
| 6 | REST API and Pydantic Validation with FastAPI | `backend/api/routes.py`, `backend/api/schemas.py` (`AlatInput`, `LoanInput`, `Peminjaman`, `LogSummary`), `backend/main.py` |
| 7 | AI Evaluator with Pydantic and Abstract Interface | `backend/ai_evaluator/interfaces.py` (`IAIEvaluator`), `backend/ai_evaluator/mock.py` (`MockAIEvaluator`), `backend/ai_evaluator/schemas.py` (`GradingSummary`), `backend/ai_evaluator/fallback.py` |
| 8 | Retry, Exponential Backoff, and Fallback Service | `backend/retry_fallback/resilient.py` (`RetryFallbackEvaluator`), `backend/retry_fallback/jsonl_logger.py` (`JsonlAttemptLogger`), `backend/ai_evaluator/fallback.py`, `docs/ADR-002.md` |
| 9 | WebSocket, Real-Time Monitoring, and Server Push | `backend/websocket/manager.py` (`ConnectionManager`), `backend/websocket/routes.py`, `backend/static/app.js` (ping, reconnect backoff), `backend/templates/monitoring.html`, `docs/ADR-003.md` |
| 10 | CSR, SSR, and Lighthouse | `backend/presentation/routes.py` (`/csr`, `/ssr`), `backend/templates/csr.html`, `backend/templates/ssr.html`, `backend/templates/partials/katalog_tabel.html`, `backend/static/app.js`, `docs/ADR-004.md` |

Topics 2 and 3 are implemented in Python only; there is no Java code in this
project.

## Catatan Git

- Branches: `feat/backend-core` and `feat/audit-log` for the backend,
  `feat/frontend-ui` for the frontend.
- Merge order: backend first, then frontend, then `feat/audit-log` with
  `--no-ff` so the audit-log merge keeps its own commit.
- Commits and pull requests use imperative English messages. No force-push.
- `.env`, `*.db`, and `logs/` are never committed (see `.gitignore`).
- Tag `v1.0.0` after the integration check in `docs/TESTING.md` passes.

## Perbandingan CSR vs SSR (Lighthouse)

Both pages render the same catalog with the same markup
(`backend/templates/partials/katalog_tabel.html`). `/csr` ships an empty table
body plus a `<template>` prototype row and fills the rows through
`fetch('/api/alat')` in `backend/static/app.js`; `/ssr` ships the rows already
in the HTML.

Measured with Lighthouse 13.9.1, mobile form factor, simulated "Fast 3G"
throttling. The full commands, the raw audit values, and the complete analysis
are in `docs/LIGHTHOUSE.md`; the rendering decision itself is recorded in
`docs/ADR-004.md`.

| Metric | `/csr` | `/ssr` |
|---|---|---|
| Performance score | 0.79 | 1.00 |
| FCP (First Contentful Paint) | 905.56 ms (0.9 s) | 906.99 ms (0.9 s) |
| LCP (Largest Contentful Paint) | 905.56 ms (0.9 s) | 906.99 ms (0.9 s) |

To reproduce: start the server with `uvicorn backend.main:app --port 8000`,
then run Lighthouse on `http://127.0.0.1:8000/csr` and on
`http://127.0.0.1:8000/ssr` with mobile emulation and the "Fast 3G" simulated
throttling profile. The exact command lines, including the explicit RTT,
throughput, and CPU-slowdown flags, are in `docs/LIGHTHOUSE.md`.

Analysis: both pages paint at essentially the same moment — about 0.9 s on the
throttled link — so at first paint neither rendering strategy wins; the
document itself is a single small HTML response, and the difference between
905.56 ms (CSR) and 906.99 ms (SSR) is inside run-to-run noise for a local
server. The real gap shows up in what happens *after* the first paint, and
there the SSR page is clearly better: its score is 1.00 against 0.79 for CSR,
because the SSR rows are already in the HTML, while the CSR page has to issue a
second request to `/api/alat` after the document arrives (visible in the
network log: 8 requests for CSR versus 7 for SSR) and rebuild the table
client-side, which produces a cumulative layout shift of 0.489 on CSR against
0.001 on SSR — that CLS is the single largest deduction on the CSR page. In
other words, on a throttled connection SSR wins on *perceived* stability and on
time-to-interactive rather than on the raw paint timer, while CSR pays a full
extra round trip for data the server already had in hand.

One caveat for the `/csr` numbers: the catalog content itself only arrives
through `fetch('/api/alat')` executed by `backend/static/app.js`, which
Lighthouse does not count toward FCP or LCP — a headless Chrome run with the
JavaScript enabled confirms the table does populate client-side (14
`baris-alat` rows rendered, seeded tool names present, the loading notice
hidden), but that client-side work is invisible to the paint metrics. The CSR
page's real user cost is therefore slightly worse than its 0.9 s LCP suggests.

## Pengujian

```bash
python -m pytest -q
python -m backend.business_logic.solid.demo
```

`python -m pytest -q` runs the whole suite. The frontend checks live in
`tests/test_rendering.py`:

```bash
python -m pytest -q tests/test_rendering.py
```

The SOLID demo prints the evidence for SRP, OCP, LSP, ISP, DIP, polymorphism,
and constructor injection:

```bash
python -m backend.business_logic.solid.demo
```

`docs/TESTING.md` additionally requires, on port 8010 for the backend and
port 8011 for the frontend:

- Backend: `/health` 200, a valid loan 201, NIM `"123"` 422, too many items
  409, unknown tool 404, `/api/logs/summary` 200.
- Frontend: every page returns 200.
