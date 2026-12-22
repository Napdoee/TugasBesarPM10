# Role A: backend, evaluator, resilience, WebSocket

Edit only Person A files (CONTRACT, "Ownership"). Run PHASE0.md first if needed.

## Tasks, in order
1. `data_access/`: schema, constraints, seed and repository per ERD.
2. `business_logic/`: all rules, errors and status transitions; no HTTP code.
3. `api/`: Pydantic models and endpoints; map each DomainError to its status.
4. `ai_evaluator/`: GradingSummary, `IAIEvaluator(ABC).evaluate(peminjaman, alat)`,
   and a deterministic MockAIEvaluator with a `fail_times` parameter. Score from
   quantity relative to stok_total, schedule conflict and `keperluan` detail.
5. `retry_fallback/`: initial attempt plus 3 retries, delays 0.2 / 0.4 / 0.8 s,
   2 s timeout per attempt, then a fallback with `source="fallback"`.
   Log one JSON object per line to logs/application.json (timestamp, service,
   attempt, status, fallback_activated). Delays are injectable.
6. `websocket/`: manager, online broadcast, 5 s tick, ping/pong, removal of dead clients.
7. `audit_log/` (branch `feat/audit-log`): `LogEntry` namedtuple (ip_address,
   endpoint, status_code), `ILogTracker`, MemoryLogTracker using Counter,
   defaultdict(list) and set; middleware and `/api/logs/summary`.
8. Tests: every error, every status code, concurrent loans on the last item,
   double return, retry success / recover / fallback, WebSocket, log summary.
   Use a temporary database through `LAB_DB_PATH`.

## Done when
The backend checks in TESTING.md pass. Report files created, the pytest summary
line, observed status codes and any deviation from CONTRACT.
