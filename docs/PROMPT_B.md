# Role B: frontend, Java SOLID module, rendering, docs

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
5. `java-module/`: standalone Java 17+ SOLID module (Materi 2 and 3) per CONTRACT:
   - layout: `java-module/src/Main.java` plus `interfaces/`, `tax/`, `processor/`,
     `printer/`, `storage/` packages.
   - SRP: processor, printer, and storage classes with separate responsibilities.
   - OCP/LSP: `ITaxCalculator` with `DosenTax` (5%), `StaffTax` (2.5%), and one
     additional implementation; all interchangeable without `instanceof`.
   - ISP: separate `IReportGenerator` and `IDataExporter` interfaces.
   - DIP: interface-based supporting services with at least two concrete
     implementations and constructor injection.
   - `Main` prints evidence for every principle and implementation; compile with
     `javac -d java-module/out` and run `java -cp java-module/out Main`.
     Do not commit `.class` files or `java-module/out/`.
6. README: background, features, mermaid architecture, structure, local setup
   (venv, requirements, `.env`, uvicorn; no Docker), API and page tables, the 10
   practicum topics mapped to files, Git notes, Lighthouse table. The 10 topics:
   1. Python Immutable Data Structure and Log Tracker
   2. Java SOLID: SRP, OCP, LSP
   3. Five SOLID Principles in Java (adds ISP, DIP)
   4. Git Version Control and Environment Configuration
   5. Layered Architecture and Error Handling in Python
   6. REST API and Pydantic Validation with FastAPI
   7. AI Evaluator with Pydantic and Abstract Interface
   8. Retry, Exponential Backoff, and Fallback Service
   9. WebSocket, Real-Time Monitoring, and Server Push
   10. CSR, SSR, and Lighthouse
7. `tests/test_rendering.py`: pages return 200; a seeded tool name is in `/ssr`
   HTML and absent from `/csr` HTML.

## Lighthouse
Mobile, Fast 3G, `/csr` and `/ssr`. Record FCP and LCP for both; put the
CSR vs SSR comparison table, short analysis, and screenshots in README.
If Chrome is unavailable, write the steps and leave TODO.

## Done when
The frontend and Java checks in TESTING.md pass. Report files created, observed
page status codes, Java compile/run output, the pytest summary and anything
incomplete.
