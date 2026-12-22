# CONTRACT: law for both agents

Change it only in a small separate PR, after telling the other person.
Either person may open that PR.

## Stack (fixed)
Python 3.11+, FastAPI, Pydantic v2, Uvicorn (`uvicorn[standard]`), sqlite3,
Jinja2, vanilla JS, one CSS file, pytest, httpx, python-dotenv, Docker.
No Java. No frontend framework.

## Ownership
| Person A (backend) | Person B (frontend, Docker, docs) |
|---|---|
| backend/main.py, config.py, dependencies.py, requirements.txt | backend/presentation/ (after Phase 0) |
| backend/business_logic/, data_access/, api/ | backend/templates/, backend/static/ |
| backend/ai_evaluator/, retry_fallback/, audit_log/, websocket/ | docs/ADR-001..004.md, docs/TESTING.md |
| tests/ (all except test_rendering.py) | tests/test_rendering.py |
| .env.example, .gitignore | Dockerfile, docker-compose.yml, .dockerignore, README.md |

## Rules
- Layers: presentation -> business_logic -> data_access. No SQL or business rules in routes.
- Services depend on `abc.ABC` interfaces, injected through constructors.
  Wiring lives only in `backend/dependencies.py`.
- Never commit `.env`. `.env.example` holds `SECRET_TOKEN=<YOUR_SECRET_TOKEN>`,
  `APP_HOST`, `APP_PORT`, `LAB_DB_PATH` (default `backend/data/lab.db`).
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

## Shapes and validation
- AlatInput: `nama` (min 3), `kategori` (min 1), `stok_total` (int >= 0), `deskripsi` (optional).
  On create, stok_tersedia = stok_total. On update, stok_tersedia moves by the
  change in stok_total; a negative result raises InvalidStockError.
- Alat: AlatInput + `id`, `stok_tersedia`.
- LoanInput: `nim` (exactly 10 digits), `nama` (min 3), `ruang_lab` (LAB_A, LAB_B, LAB_C),
  `tanggal` (YYYY-MM-DD, not in the past), `jam_ke` (1..8), `alat_id` (>= 1),
  `jumlah` (>= 1), `keperluan` (min 3).
- Peminjaman: LoanInput + `id`, `status`, `token` (uuid4 hex), `created_at` (ISO 8601).
- GradingSummary: `grade` (A-D), `similarity_score` (0..1), `notes`, `source` (ai, fallback).
- LogSummary: `{"total_requests": int, "by_status": {"200": int},
  "endpoints_by_status": {"200": [str]}, "unique_ips": int}`.

## Loan status
`menunggu -> disetujui | ditolak`, `disetujui -> dikembalikan`.
Creating a loan reserves stock. `ditolak` and `dikembalikan` release it.
Stock and status change in one transaction.

## WebSocket `WS /ws`
| Direction | Message |
|---|---|
| server, on connect | `{"type":"welcome","timestamp":ISO,"online":int}` |
| server, on join or leave | `{"type":"online","timestamp":ISO,"online":int}` |
| server, every 5 s | `{"type":"tick","timestamp":ISO,"online":int,"antrean":[Peminjaman]}` |
| client | `{"type":"ping","timestamp":ISO}` |
| server reply | `{"type":"pong","timestamp":ISO}` |

`antrean` holds loans with status `menunggu`. The client pings every 15 s and
reconnects with backoff (1, 2, 4, max 10 s).

## Pages
`/`, `/alat`, `/alat/{id}`, `/peminjaman`, `/monitoring`, `/logs`, `/csr`, `/ssr`.
`backend/presentation/routes.py` exports `router`. Static files are at `/static`.

## Git
Branches: A uses `feat/backend-core` and `feat/audit-log`; B uses `feat/frontend-ui`.
Imperative English commits, PRs, no force-push. Merge `feat/audit-log` with
`--no-ff`. Tag `v1.0.0` after the integration check.
