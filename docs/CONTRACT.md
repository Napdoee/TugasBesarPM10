# CONTRACT: law for both agents

Change it only in a small separate PR, after telling the other person.
Either person may open that PR.

## Stack (fixed)
- Backend: Python 3.11+, FastAPI, Pydantic v2, Uvicorn (`uvicorn[standard]`), psycopg 3 (PostgreSQL/Supabase) with SQLite fallback, pytest, httpx, python-dotenv.
- Frontend: Node.js 22+, Express, EJS, Tailwind CSS v4 (`@tailwindcss/cli`), vanilla JS (`frontend/public/js/`).
- No Java. No Docker. Backend and frontend run as separate servers and are ready for separate Railway deployments.

## Ownership
| Person A (backend) | Person B (frontend, docs) |
|---|---|
| `backend/main.py`, `config.py`, `dependencies.py`, `security.py`, `exceptions.py` | `frontend/src/server.js`, `frontend/package.json`, `frontend/tailwind.config.*` |
| `backend/business_logic/` (incl. `solid/`, `auth_service.py`), `data_access/`, `api/` | `frontend/views/`, `frontend/public/` |
| `backend/ai_evaluator/`, `retry_fallback/`, `audit_log/`, `websocket/` | `docs/ADR-001..004.md`, `docs/TESTING.md`, `docs/LIGHTHOUSE.md` |
| `tests/` (all except `test_rendering.py`) | `tests/test_rendering.py` |
| `.env.example`, `.gitignore`, `requirements.txt` | `README.md` |

`backend/` serves JSON REST + WebSocket (`WS /ws`) + `/health` + `/docs` only. All HTML pages and static assets live in `frontend/`.

## Rules
- Layers: `api / websocket -> business_logic -> data_access`. No SQL or business rules in routes.
- Services depend on `abc.ABC` interfaces, injected through constructors. Wiring lives only in `backend/dependencies.py`.
- Never commit `.env`, `*.db`, `logs/`, `.venv/`, or `frontend/node_modules/`.
- `.env.example` holds `SECRET_TOKEN=<YOUR_SECRET_TOKEN>`, `ADMIN_USERNAME=admin`, `ADMIN_PASSWORD=admin123`, `APP_HOST=127.0.0.1`, `APP_PORT=8000`, `DATABASE_URL=`, `LAB_DB_PATH=backend/data/lab.db`, `FRONTEND_PORT=3000`, `BACKEND_URL=http://127.0.0.1:8000`, `COOKIE_SECURE=false`.
- `backend/config.py` loads `.env` with `python-dotenv` and reads `SECRET_TOKEN` (Materi 4); never print, log, or return its value. `SECRET_TOKEN` signs HMAC-SHA256 bearer tokens (fallback `dev-secret-change-me`, 8h TTL). `DATABASE_URL` and `SECRET_TOKEN` are hidden from `Settings` repr/logs.
- Database selection: non-empty `DATABASE_URL` selects PostgreSQL (`postgres://` and `postgresql+*://` normalized to `postgresql://`); empty falls back to SQLite at `LAB_DB_PATH`.
- Domain errors return `{"detail": str}` with an Indonesian message. Pydantic request-validation failures keep FastAPI's default 422 body; frontend forms translate validation errors into Indonesian copy.
- Code, comments, commits, docs in English. User-facing text in Indonesian.
- Escape all user input (EJS `<%= %>` autoescape; `textContent`, never `innerHTML`, in browser JS).

## Data model
See `docs/ERD.md`.

## Service interface
`backend/dependencies.py` exposes `get_lab_service() -> LabService`, `get_auth_service() -> IAuthService`, `get_log_tracker() -> ILogTracker`, and `get_connection_manager() -> ConnectionManager`. Returned records are dicts.

```
AuthService.ensure_default_admin(), login(username, password), verify_token(token)
AuthService.list_akun(), create_akun(data), update_password(akun_id, new_password), delete_akun(akun_id)

LabService.list_alat(), get_alat(id), create_alat(data), update_alat(id, data), delete_alat(id)
LabService.list_peminjaman(akun_id=None), get_peminjaman(id), create_peminjaman(data, akun_id=None, nama_kelas="")
LabService.change_status(id, new_status), evaluate(peminjaman_id)
LabService.list_umpan_balik(), create_umpan_balik(data, akun_id=None, nama_kelas=""), update_umpan_balik_status(id, status)

ILogTracker.record_log(entry), get_frequency_by_status(), get_summary()
```

## Errors (all subclass DomainError; message in Indonesian)
| Error | When | HTTP |
|---|---|---|
| `InvalidToolNameError` | tool name under 3 characters | 422 |
| `InvalidStockError` | stock below 0 or above `stok_total` | 422 |
| `InvalidAccountError` | invalid account action (e.g. deleting own admin account) | 422 |
| `InvalidFeedbackError` | invalid feedback payload or status | 422 |
| `AuthenticationError` | missing, invalid, or expired bearer token | 401 |
| `InvalidCredentialsError` | wrong username or password on login | 401 |
| `AuthorizationError` | authenticated `kelas` user accesses admin-only resource | 403 |
| `ToolNotFoundError` | unknown tool id | 404 |
| `LoanNotFoundError` | unknown loan id | 404 |
| `AccountNotFoundError` | unknown account id | 404 |
| `FeedbackNotFoundError` | unknown feedback id | 404 |
| `InsufficientStockError` | `jumlah` above `stok_tersedia` | 409 |
| `InvalidStatusError` | loan transition not allowed | 409 |
| `ToolInUseError` | deleting a tool that has loans or feedback | 409 |
| `DuplicateAccountError` | duplicate `username` or duplicate `nama_kelas` | 409 |

## REST & RBAC
Roles: `admin` (lab assistant) and `kelas` (shared class account, 1 per class).
All `/api/*` endpoints except `POST /api/auth/login` require `Authorization: Bearer <token>`.

| Method and path | Role | Success | Errors |
|---|---|---|---|
| `GET /health` | public | 200 `{"status":"ok","dependencies":{"db":"ok"}}` | 503 |
| `POST /api/auth/login` | public | 200 `LoginResponse` | 401, 422 |
| `GET /api/auth/me` | any auth | 200 `AkunPublic` | 401 |
| `GET /api/akun` | `admin` | 200 `[AkunPublic]` | 401, 403 |
| `POST /api/akun` | `admin` | 201 `AkunPublic` | 401, 403, 409, 422 |
| `PATCH /api/akun/{id}/password` | `admin` | 200 `AkunPublic` | 401, 403, 404, 422 |
| `DELETE /api/akun/{id}` | `admin` | 204 | 401, 403, 404, 422 |
| `GET /api/alat` | any auth | 200 `[Alat]` | 401 |
| `POST /api/alat` | `admin` | 201 `Alat` | 401, 403, 422 |
| `GET /api/alat/{id}` | any auth | 200 `Alat` | 401, 404 |
| `PUT /api/alat/{id}` | `admin` | 200 `Alat` | 401, 403, 404, 422 |
| `DELETE /api/alat/{id}` | `admin` | 204 | 401, 403, 404, 409 |
| `POST /api/peminjaman` | any auth | 201 `Peminjaman` | 401, 404, 409, 422 |
| `GET /api/peminjaman` | `admin` | 200 `[Peminjaman]`, newest first | 401, 403 |
| `GET /api/peminjaman/saya` | any auth | 200 `[Peminjaman]` (own `akun_id`) | 401 |
| `GET /api/peminjaman/{id}` | any auth | 200 `Peminjaman` (`kelas` restricted to own) | 401, 403, 404 |
| `PATCH /api/peminjaman/{id}/status` | `admin` | 200 `Peminjaman` | 401, 403, 404, 409, 422 |
| `POST /api/peminjaman/{id}/evaluate` | `admin` | 200 `GradingSummary` | 401, 403, 404 |
| `GET /api/umpan-balik` | `admin` | 200 `[UmpanBalik]` | 401, 403 |
| `POST /api/umpan-balik` | any auth | 201 `UmpanBalik` | 401, 404, 422 |
| `PATCH /api/umpan-balik/{id}/status` | `admin` | 200 `UmpanBalik` | 401, 403, 404, 422 |
| `GET /api/logs/summary` | `admin` | 200 `LogSummary` | 401, 403 |

## Shapes and validation
- `AlatInput`: `nama` (min 3), `kategori` (min 1), `stok_total` (int >= 0), `deskripsi` (optional, default `""`), `gambar_url` (optional; blank on create -> `/images/placeholder.svg`; blank on update preserves existing; `images/...` -> `/images/...`; invalid scheme -> `/images/placeholder.svg`).
- `Alat`: `AlatInput` + `id`, `stok_tersedia`.
- `LoanInput`: `nim` (10 digits), `nama` (min 3), `ruang_lab` (`LAB_A`, `LAB_B`, `LAB_C`), `tanggal` (YYYY-MM-DD, not in the past), `jam_ke` (1..8), `alat_id` (>= 1), `jumlah` (>= 1), `keperluan` (min 3).
- `Peminjaman`: `LoanInput` + `id`, `akun_id`, `nama_kelas`, `status`, `token` (`uuid4().hex`), `created_at` (ISO 8601 UTC).
- `UmpanBalikInput`: `alat_id` (>= 1), `kondisi` (`baik`, `rusak`, `error`), `pesan` (min 3).
- `GradingSummary`: `grade` (A-D), `similarity_score` (0..1), `notes`, `source` (`ai`, `fallback`).
- `LogSummary`: `{"total_requests": int, "by_status": {"200": int}, "endpoints_by_status": {"200": [str]}, "unique_ips": int}`.

## Loan status
`menunggu -> disetujui | ditolak`, `disetujui -> dikembalikan`. Every other transition raises `InvalidStatusError` (409). Atomic stock reservation on create; `ditolak` and `dikembalikan` restore stock once. Schedule conflict never blocks loan creation.

## WebSocket `WS /ws?token=<bearer>`
Requires `admin` token in `token` query parameter (closes with `4401` on missing/invalid token, `4403` on non-admin).
Frames: `welcome`, `online`, `tick` (every 5 s with `antrean`), client `ping` -> server `pong`.

## Evaluation, retry, and fallback
4 attempts total (1 initial + 3 retries, delays 0.2/0.4/0.8 s, 2 s timeout per attempt), injectable for tests, JSONL log to `logs/application.json`, fallback `grade="D"`, `similarity_score=0.0`, `source="fallback"`.

## SOLID implementation (Python)
Materi 2 and 3 in `backend/business_logic/solid/` (stdlib only): SRP (`processor.py`, `printer.py`, `storage.py`), OCP (`ITaxCalculator`, `DosenTax`, `StaffTax`, `MahasiswaTax`), LSP, ISP (`IReportGenerator`, `IDataExporter`), DIP (constructor injection). Verified via `python -m backend.business_logic.solid.demo` and `tests/test_solid.py`.

## Frontend Pages (Express `frontend/src/server.js`)
- Public: `/login`, `/logout`
- Any authenticated user (`admin` or `kelas`): `/`, `/alat`, `/alat/:id`, `/peminjaman`, `/umpan-balik`, `/csr`, `/ssr`
- `admin` only: `/akun`, `/monitoring`, `/logs`
- Static assets: `/styles.css`, `/js/*.js`, `/images/*.svg`, `/fonts/*.woff2`
- Proxy: `/api/*` forwards to `BACKEND_URL` with `Authorization: Bearer <lab_token>`.
