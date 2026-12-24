# Testing and definition of done

## Backend (A)
- `.venv\Scripts\python.exe -m pytest -q` passes (SQLite suite: **110 passed, 5 skipped** when `TEST_DATABASE_URL` is unset).
- With `TEST_DATABASE_URL` pointing to PostgreSQL 17+, `tests/test_postgres.py` passes (**5 passed**).
- Live backend smoke on port 8010: `/health` 200; `/api/auth/login` 200; unauthenticated `/api/alat` 401; `kelas` role on admin endpoints 403; valid loan 201; NIM `"123"` 422; too many items 409; unknown tool 404; `/api/logs/summary` 200 (admin).
- `.env` is ignored by Git; `SECRET_TOKEN` and `DATABASE_URL` are read with `python-dotenv` and never printed.
- `.venv\Scripts\python.exe -m backend.business_logic.solid.demo` demonstrates SRP, OCP, LSP, ISP, DIP, polymorphism, and constructor injection in Python.

## Frontend (B)
- `cd frontend && npm run build:css` compiles `frontend/public/styles.css` cleanly.
- `tests/test_rendering.py` passes (checks `frontend/views/` and `frontend/public/js/` structure plus backend API contract).
- Live Express frontend on port 3010 (proxying to backend 8010):
  - `/login` 200; unauthenticated pages redirect 302 to `/login`.
  - Authenticated `admin` can access `/`, `/alat`, `/alat/:id`, `/peminjaman`, `/umpan-balik`, `/akun`, `/monitoring`, `/logs`, `/csr`, `/ssr`.
  - Authenticated `kelas` can access `/`, `/alat`, `/alat/:id`, `/peminjaman`, `/umpan-balik`, `/csr`, `/ssr`, and receives 403 on `/akun`, `/monitoring`, `/logs`.
  - Every catalog item displays an image (`gambar_url` or `/images/placeholder.svg`).

## Integration check
1. `.venv\Scripts\python.exe -m pytest -q`
2. Start backend (`uvicorn backend.main:app --port 8010`) and frontend (`node frontend/src/server.js` on port `3010`).
3. Log in as `admin`, create a tool (with image), create a shared class account, log in as `kelas`, submit a loan and condition feedback.
4. Log back in as `admin`: approve, return (stock restored), mark feedback `ditangani`, run "Evaluasi AI" (grade, score, source).
5. Submit a loan with a bad NIM: an Indonesian error appears.
6. Two tabs on `/monitoring` (admin): online `2`, tick every 5 s; restart backend and both reconnect.
7. Record Lighthouse 12.8.2 results (Fast 3G, `/csr` vs `/ssr`, score, FCP, LCP, CLS) in `docs/LIGHTHOUSE.md` and `README.md`.
8. Delete temporary/local `*.db` files, verify `git status` excludes `.env`, `*.db`, `logs/`, `.venv/`, `frontend/node_modules/`. Tag `v1.0.0`.
