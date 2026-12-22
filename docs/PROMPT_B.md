# Role B: frontend, rendering, Docker, docs

Edit only Person B files (CONTRACT, "Ownership"). Use the service interface;
never reimplement rules. While A is unfinished, work against the Phase 0 stubs.

## Tasks, in order
1. `presentation/routes.py`: all pages; show DomainError messages, not tracebacks.
2. Templates, one CSS file, one JS file. Indonesian copy, usable at 360 px.
   - `/alat`: create, edit, delete
   - `/peminjaman`: form, list, approve / reject / return, "Evaluasi AI"
   - `/monitoring`: status, online count, message history, ping, reconnect
3. `/csr` (fetch with loading and error states) and `/ssr` (server-rendered) with
   the same markup and data.
4. ADR-001 layering and injection; ADR-002 timeout, retry, fallback; ADR-003
   WebSocket protocol; ADR-004 rendering and Cache-Control. Each has Context,
   Decision, Consequences, Status.
5. Dockerfile (python:3.12-slim, host 0.0.0.0), .dockerignore, docker-compose.yml
   with env_file and a /health check written in Python (the image has no curl).
6. README: background, features, mermaid architecture, structure, setup, API and
   page tables, 10 practicum topics mapped to files (ask the user for the list),
   Git notes, Lighthouse table.
7. `tests/test_rendering.py`: pages return 200; a seeded tool name is in `/ssr`
   HTML and absent from `/csr` HTML.

## Lighthouse
Mobile, Fast 3G, FCP and LCP for `/csr` and `/ssr`, before and after Cache-Control
headers. If Chrome is unavailable, write the steps and leave TODO.

## Done when
The frontend checks in TESTING.md pass. Report files created, observed page
status codes, the pytest summary and anything incomplete.
