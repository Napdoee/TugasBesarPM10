# Role B: frontend, rendering, docs

Edit only Person B files (CONTRACT, "Ownership"). Use the service interface;
never reimplement rules. While A is unfinished, work against the Phase 0 stubs.

## Tasks, in order
1. `presentation/routes.py`: all pages; show DomainError messages, not tracebacks.
2. Templates, one CSS file, one JS file. Indonesian copy, usable at 360 px.
   - `/alat`: create, edit, delete
   - `/peminjaman`: form, list, approve / reject / return, "Evaluasi AI"
   - `/monitoring`: online count, message/activity history, automatic server
     updates, connection status, ping, reconnect
3. `/csr` (fetch with loading and error states) and `/ssr` (server-rendered
   data present in the initial HTML) with the same markup and data.
4. ADR-001 layering and injection; ADR-002 timeout, retry, fallback; ADR-003
   WebSocket protocol; ADR-004 CSR vs SSR rendering and performance. Each has
   Context, Decision, Consequences, Status.
5. README: background, features, mermaid architecture, structure, local setup
   (venv, requirements, `.env`, uvicorn; no Docker), API and page tables, the 10
   practicum topics mapped to files, Git notes, Lighthouse table. The 10 topics:
   1. Python Immutable Data Structure and Log Tracker
   2. SOLID: SRP, OCP, LSP (Python)
   3. Five SOLID Principles (adds ISP, DIP; Python)
   4. Git Version Control and Environment Configuration
   5. Layered Architecture and Error Handling in Python
   6. REST API and Pydantic Validation with FastAPI
   7. AI Evaluator with Pydantic and Abstract Interface
   8. Retry, Exponential Backoff, and Fallback Service
   9. WebSocket, Real-Time Monitoring, and Server Push
   10. CSR, SSR, and Lighthouse
   Topics 2 and 3 map to `backend/business_logic/solid/` (Python, no Java).
6. `tests/test_rendering.py`: pages return 200; a seeded tool name is in `/ssr`
   HTML and absent from `/csr` HTML.

## Lighthouse
Mobile, Fast 3G, `/csr` and `/ssr`. Record FCP and LCP for both; put the
CSR vs SSR comparison table, short analysis, and screenshots in README.
If Chrome is unavailable, write the steps and leave TODO.

## Done when
The frontend checks in TESTING.md pass. Report files created, observed page
status codes, the pytest summary and anything incomplete.
