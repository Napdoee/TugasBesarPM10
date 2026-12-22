# Role A: backend, evaluator, resilience, WebSocket

Edit only Person A files (CONTRACT, "Ownership"). Run PHASE0.md first if needed.

## Tasks, in order
1. `backend/config.py` and `data_access/`: load `.env` with `python-dotenv` and
   expose `APP_HOST`, `APP_PORT`, `LAB_DB_PATH`, `DATABASE_URL`, and `SECRET_TOKEN`
   without ever logging or returning the secrets; use PostgreSQL when
   `DATABASE_URL` is set and SQLite at `LAB_DB_PATH` when it is empty; then schema,
   constraints, seed and repository per ERD.
2. `business_logic/`: all rules, errors and status transitions; no HTTP code.
   Include `solid/` (Python SOLID module: SRP, OCP, LSP, ISP, DIP) per CONTRACT.
3. `api/`: Pydantic models and endpoints; map each DomainError to its status.
4. `ai_evaluator/`: GradingSummary validated through Pydantic,
   `IAIEvaluator(ABC).evaluate(peminjaman, alat)`, and a deterministic
   MockAIEvaluator with a `fail_times` parameter; score from quantity relative to
   `stok_total`, schedule conflict and `keperluan` detail per CONTRACT.
5. `retry_fallback/`: initial attempt plus 3 retries, delays 0.2 / 0.4 / 0.8 s,
   2 s timeout per attempt, then a fallback with `source="fallback"`.
   Log one JSON object per line to logs/application.json (timestamp, service,
   attempt, status, fallback_activated). Delays are injectable.
6. `websocket/`: manager, online broadcast, 5 s tick, ping/pong, removal of dead clients.
7. `audit_log/` (branch `feat/audit-log`): `LogEntry` namedtuple (ip_address,
   endpoint, status_code), `ILogTracker`, MemoryLogTracker using Counter,
   defaultdict(list) and set; middleware and `/api/logs/summary`.
8. Tests: every error, every status code, invalid Pydantic input (422),
   concurrent loans on the last item, double return, retry success / recover /
   fallback, WebSocket, log summary, SOLID module. Use a temporary database through `LAB_DB_PATH`.
   PostgreSQL integration tests use `TEST_DATABASE_URL` and are skipped when it is unset.

## Done when
The backend checks in TESTING.md pass. Report files created, the pytest summary
line, observed status codes and any deviation from CONTRACT.
