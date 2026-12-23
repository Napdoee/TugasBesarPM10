# Role A: backend, auth/RBAC, evaluator, resilience, WebSocket

Edit only Person A files (`docs/CONTRACT.md`, "Ownership").

## Tasks, in order
1. `backend/config.py` and `security.py`: load `.env` with `python-dotenv`, expose `APP_HOST`, `APP_PORT`, `LAB_DB_PATH`, `DATABASE_URL`, `SECRET_TOKEN`, `ADMIN_USERNAME`, `ADMIN_PASSWORD` without logging secrets; PBKDF2-SHA256 password hashing and HMAC-SHA256 token signing/verification.
2. `data_access/`: SQLite fallback and PostgreSQL/Supabase support (`akun`, `alat` with `gambar_url`, `peminjaman` with `akun_id`/`nama_kelas`, `umpan_balik`, `jadwal`).
3. `business_logic/`: `LabServiceImpl`, `AuthService`, and `solid/` (Python SOLID module: SRP, OCP, LSP, ISP, DIP).
4. `api/`: Pydantic models, auth/RBAC dependencies (`get_current_user`, `require_admin`), REST endpoints, and `DomainError` HTTP status mapping in `backend/main.py`.
5. `ai_evaluator/` and `retry_fallback/`: `MockAIEvaluator`, `RetryFallbackEvaluator` (4 attempts, 0.2/0.4/0.8 s backoff, 2 s timeout, fallback), JSONL logging to `logs/application.json`.
6. `websocket/`: `WS /ws?token=` (admin-only, `4401`/`4403`), online broadcast, 5 s tick, ping/pong, dead-client removal.
7. `audit_log/`: immutable `LogEntry` namedtuple, `MemoryLogTracker`, `AuditLogMiddleware`, `/api/logs/summary`.
8. Tests: `tests/test_security.py`, `test_api.py`, `test_data_access.py`, `test_postgres.py`, `test_evaluator_retry.py`, `test_websocket.py`, `test_audit_log.py`, `test_solid.py`, `test_config.py`.

## Done when
Backend checks in `docs/TESTING.md` pass.
