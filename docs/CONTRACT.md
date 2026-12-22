# CONTRACT: law for both agents

Change it only in a small separate PR, after telling the other person.
Either person may open that PR.

## Stack (fixed)
Python 3.11+, FastAPI, Pydantic v2, Uvicorn (`uvicorn[standard]`), psycopg 3
(PostgreSQL/Supabase) with SQLite fallback, Jinja2, vanilla JS, one CSS file, pytest,
httpx, python-dotenv. No Java. No frontend framework. No Docker; the app runs locally
with SQLite or PostgreSQL, and can use Supabase PostgreSQL through `DATABASE_URL`.

## Ownership
| Person A (backend) | Person B (frontend, docs) |
|---|---|
| backend/main.py, config.py, dependencies.py, requirements.txt | backend/presentation/ (after Phase 0) |
| backend/business_logic/ (incl. solid/), data_access/, api/ | backend/templates/, backend/static/ |
| backend/ai_evaluator/, retry_fallback/, audit_log/, websocket/ | docs/ADR-001..004.md, docs/TESTING.md |
| tests/ (all except test_rendering.py) | tests/test_rendering.py |
| .env.example, .gitignore | README.md |

`backend/presentation/routes.py` is created as an empty router by Person A in
Phase 0 and is owned by Person B from then on. `backend/api/` holds the JSON REST
router, `backend/presentation/` holds the HTML page router, and `backend/main.py`
includes both.

## Rules
- Layers: presentation -> business_logic -> data_access. No SQL or business rules in routes.
- Services depend on `abc.ABC` interfaces, injected through constructors.
  Wiring lives only in `backend/dependencies.py`.
- Never commit `.env`. `.env.example` holds `SECRET_TOKEN=<YOUR_SECRET_TOKEN>`,
  `APP_HOST=127.0.0.1`, `APP_PORT=8000`, `DATABASE_URL=`, and
  `LAB_DB_PATH=backend/data/lab.db`.
  `backend/config.py` loads `.env` with `python-dotenv` and reads `SECRET_TOKEN`
  (Materi 4); never print, log, or return its value. The token is not used for
  authentication because auth is out of scope. Relative paths resolve from the
  repository root.
- Database selection: a non-empty `DATABASE_URL` selects PostgreSQL (for example
  Supabase; `postgres://` and `postgresql+*://` driver prefixes are normalized to
  `postgresql://`); an empty `DATABASE_URL` falls back to SQLite at `LAB_DB_PATH`.
  Both `SECRET_TOKEN` and `DATABASE_URL` are hidden from `Settings` repr/logs.
  PostgreSQL tests are opt-in through `TEST_DATABASE_URL`; regular tests use SQLite.
- Domain errors return `{"detail": str}` with an Indonesian message. Pydantic
  request-validation failures keep FastAPI's default 422 body (English); HTML pages
  translate validation errors into Indonesian copy.
- Code, comments, commits, docs in English. User-facing text in Indonesian.
- Escape all user input (Jinja autoescape; `textContent`, never `innerHTML`, in JS).

## Data model
See `ERD.md`.

## Service interface (B calls these, A implements them)
`backend/dependencies.py` exposes `get_lab_service() -> LabService` and
`get_log_tracker() -> ILogTracker`. Returned records are dicts.

```
LabService.list_alat(), get_alat(id), create_alat(data), update_alat(id, data), delete_alat(id)
LabService.list_peminjaman(), get_peminjaman(id), create_peminjaman(data)
LabService.change_status(id, new_status)
LabService.evaluate(peminjaman_id)
ILogTracker.record_log(entry), get_frequency_by_status(), get_summary()
```

## Errors (all subclass DomainError; message in Indonesian)
| Error | When | HTTP |
|---|---|---|
| InvalidToolNameError | tool name under 3 characters | 422 |
| InvalidStockError | stock below 0 or above stok_total | 422 |
| ToolNotFoundError | unknown tool id | 404 |
| LoanNotFoundError | unknown loan id | 404 |
| InsufficientStockError | jumlah above stok_tersedia | 409 |
| InvalidStatusError | transition not allowed | 409 |
| ToolInUseError | deleting a tool that has loans | 409 |

Error body: `{"detail": str}`; FastAPI's default 422 body is accepted.

Request-schema violations return 422 (FastAPI default body). For
`PATCH /api/peminjaman/{id}/status`, a `status` outside the four allowed strings
is 422; a valid status that is not an allowed transition from the current status
is `InvalidStatusError` (409). An exception raised by the AI evaluator is not a
domain error: the retry/fallback layer handles it and `/evaluate` still returns
200 with a `source="fallback"` summary if every attempt fails.

## REST
| Method and path | Success | Errors |
|---|---|---|
| GET /health | 200 `{"status":"ok","dependencies":{"db":"ok"}}` | 503 |
| GET /api/alat | 200 [Alat] | |
| POST /api/alat (AlatInput) | 201 Alat | 422 |
| GET /api/alat/{id} | 200 Alat | 404 |
| PUT /api/alat/{id} (AlatInput) | 200 Alat | 404, 422 |
| DELETE /api/alat/{id} | 204 | 404, 409 |
| POST /api/peminjaman (LoanInput) | 201 Peminjaman | 404, 409, 422 |
| GET /api/peminjaman | 200 [Peminjaman], newest first | |
| GET /api/peminjaman/{id} | 200 Peminjaman | 404 |
| PATCH /api/peminjaman/{id}/status `{"status": str}` | 200 Peminjaman | 404, 409, 422 |
| POST /api/peminjaman/{id}/evaluate | 200 GradingSummary | 404 |
| GET /api/logs/summary | 200 LogSummary | |

Endpoint details:
- `GET /health` checks database connectivity (`SELECT 1`) and returns 503
  `{"status":"error","dependencies":{"db":"error"}}` on failure.
- `DELETE /api/alat/{id}` returns 204 with an empty body; 409 if any loan references it.
- `POST /api/peminjaman` stores status `menunggu`; a schedule conflict does not reject it.
- `GET /api/peminjaman` sorts newest first: `created_at DESC, id DESC`.
- `POST /api/peminjaman/{id}/evaluate` may be called repeatedly for the same loan.
- `GET /api/logs/summary` excludes its own request from the response (see LogSummary).

## Shapes and validation
- AlatInput: `nama` (min 3), `kategori` (min 1), `stok_total` (int >= 0), `deskripsi`
  (optional, defaults to `""`).
  On create, stok_tersedia = stok_total. On update, stok_tersedia moves by the
  change in stok_total; a negative result raises InvalidStockError.
- Alat: AlatInput + `id`, `stok_tersedia`.
- LoanInput: `nim` (exactly 10 digits), `nama` (min 3), `ruang_lab` (LAB_A, LAB_B, LAB_C),
  `tanggal` (YYYY-MM-DD, not in the past relative to the server's local date; today is
  valid), `jam_ke` (1..8), `alat_id` (>= 1), `jumlah` (>= 1), `keperluan` (min 3).
- Peminjaman: LoanInput + `id`, `status`, `token` (`uuid4().hex`, 32 lowercase hex
  characters), `created_at` (timezone-aware ISO 8601 UTC string).
- GradingSummary: `grade` (A-D), `similarity_score` (0..1), `notes`, `source` (ai, fallback).
  Grades: A >= 0.85, B >= 0.70, C >= 0.55, D otherwise.
  `MockAIEvaluator(fail_times=0)` raises on its first `fail_times` calls, then returns
  a deterministic summary: `ratio = min(jumlah / max(stok_total, 1), 1)`;
  `score = 0.4 + 0.4 * (1 - ratio)`; `+0.15` when `len(keperluan.strip()) >= 20`;
  `-0.25` on a schedule conflict; clamp to 0..1 and round to 2 decimals. `notes` is
  non-empty Indonesian text naming the quantity ratio, conflict flag, and keperluan
  detail; `source` is `"ai"`. The fallback summary has grade `"D"`,
  `similarity_score` `0.0`, non-empty Indonesian notes, and `source="fallback"`.
- LogSummary: `{"total_requests": int, "by_status": {"200": int},
  "endpoints_by_status": {"200": [str]}, "unique_ips": int}`.
  `total_requests` equals the sum of `by_status` counts. `endpoints_by_status` maps
  each observed status-code string to a sorted list of unique request paths (path
  only, without query string). `unique_ips` counts distinct client hosts
  (`request.client.host`, or `"unknown"` if absent). The audit middleware records
  every completed HTTP request (including `/health`, `/docs`, and `/static`);
  WebSocket connections are not logged. A summary response does not include the
  summary request itself, but later summaries do.

## Loan status
`menunggu -> disetujui | ditolak`, `disetujui -> dikembalikan`. Every other
transition, including repeating the current status, raises `InvalidStatusError` (409).
`ditolak` and `dikembalikan` are terminal states.
Creating a loan reserves stock atomically. `ditolak` and `dikembalikan` release it
exactly once; `disetujui` does not change stock. Stock and status change in one
transaction. A schedule conflict never blocks loan creation.

## WebSocket `WS /ws`
| Direction | Message |
|---|---|
| server, on connect | `{"type":"welcome","timestamp":ISO,"online":int}` |
| server, on join or leave | `{"type":"online","timestamp":ISO,"online":int}` |
| server, every 5 s | `{"type":"tick","timestamp":ISO,"online":int,"antrean":[Peminjaman]}` |
| client | `{"type":"ping","timestamp":ISO}` |
| server reply | `{"type":"pong","timestamp":ISO}` |

`antrean` lists loans with status `menunggu`, sorted like `GET /api/peminjaman`
(newest first). `online` is the number of live connections after the event;
`welcome` includes the new connection in that count. `online` is broadcast to all
current clients on join and leave; `tick` is sent to all clients every 5 s. Dead or
failing clients are removed during sends and broadcasts. The client pings every 15 s
and reconnects with backoff (1, 2, 4, max 10 s).

## Evaluation, retry, and fallback
- `IAIEvaluator.evaluate(peminjaman, alat)` returns `GradingSummary` or raises.
- `/api/peminjaman/{id}/evaluate` runs one initial attempt plus up to 3 retries
  (4 attempts total). Delays between attempts are 0.2 s, 0.4 s, 0.8 s, with a 2 s
  timeout per attempt. Delays and sleep/timer hooks are injectable for tests.
- If all 4 attempts fail, return the fallback `GradingSummary` (`source="fallback"`).
- Every attempt appends one JSON line to `logs/application.json` with keys
  `timestamp` (ISO 8601 UTC), `service` (`"ai_evaluator"`), `attempt` (1..4),
  `status` (`"success"`, `"error"`, or `"timeout"`), and `fallback_activated` (`false`).
  After all attempts fail, one final line records `attempt: 4`, `status: "fallback"`,
  and `fallback_activated: true`. The log directory is created on demand.

## SOLID implementation (Person A, Python)
Materi 2 and 3 are implemented in Python (no Java) under
`backend/business_logic/solid/` using only the standard library:
- SRP: separate processor (`processor.py`, calculation logic), printer
  (`printer.py`, report generation and printing), and storage (`storage.py`,
  saves results to a file) classes.
- OCP: `interfaces.py` defines `ITaxCalculator` (`abc.ABC`) with `DosenTax` (5%),
  `StaffTax` (2.5%), and at least one new implementation (for example
  `MahasiswaTax`); the processor is extensible without edits.
- LSP: every `ITaxCalculator` is usable through the same caller contract; no
  `isinstance` checks.
- ISP: `IReportGenerator` and `IDataExporter` are separate ABCs; classes implement
  only what they need.
- DIP: supporting services depend on ABCs with at least two concrete
  implementations and constructor injection; `demo.py` proves implementations are
  swappable.
- `python -m backend.business_logic.solid.demo` prints evidence for every
  implementation and principle; `tests/test_solid.py` covers SRP, OCP, LSP, ISP,
  and DIP.

## Pages
`/`, `/alat`, `/alat/{id}`, `/peminjaman`, `/monitoring`, `/logs`, `/csr`, `/ssr`.
`backend/presentation/routes.py` exports `router`. Static files are at `/static`.

## Git
Branches: A uses `feat/backend-core`, `feat/audit-log`, and `feat/postgres`; B uses
`feat/frontend-ui`. Imperative English commits, PRs, no force-push. Merge
`feat/audit-log` and `feat/postgres` with `--no-ff`. Tag `v1.0.0` after the
integration check.
