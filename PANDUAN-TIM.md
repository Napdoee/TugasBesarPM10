# Panduan Tim

## Arsitektur & Peran
- **Orang A (Backend)**: `backend/` (FastAPI JSON REST API, auth/RBAC PBKDF2 + HMAC-SHA256, `business_logic/` incl. `solid/`, `data_access/` SQLite + PostgreSQL/Supabase, `ai_evaluator/`, `retry_fallback/`, `websocket/`, `audit_log/`), `tests/` (kecuali `test_rendering.py`).
- **Orang B (Frontend & Docs)**: `frontend/` (Node.js Express + EJS + Tailwind CSS v4, cookie session `lab_token`, `/api/*` proxy, `views/`, `public/js/`, `public/images/`), `docs/`, `README.md`, `tests/test_rendering.py`.
- Docker tidak dipakai; backend dan frontend berjalan sebagai dua server terpisah (siap untuk deployment Railway terpisah) dengan SQLite lokal (fallback) atau PostgreSQL/Supabase lewat `DATABASE_URL`. Tidak memakai Java.

## Menjalankan Lokal
1. Backend: aktifkan `.venv`, salin `.env.example` ke `.env`, jalankan `uvicorn backend.main:app --port 8000`.
2. Frontend: masuk ke `frontend/`, jalankan `npm install`, `npm run build:css`, lalu `node src/server.js` (default port `3000`, `BACKEND_URL=http://127.0.0.1:8000`).
3. Login awal memakai akun admin default dari `.env` (`ADMIN_USERNAME` / `ADMIN_PASSWORD`, default `admin` / `admin123`), lalu admin bisa membuat akun kelas (`role='kelas'`) di halaman `/akun`.

## Kalau perlu mengubah kontrak
Beri tahu temanmu, ubah `docs/CONTRACT.md` di PR kecil tersendiri, gabungkan, lalu keduanya pull `main`.

## Sudah terjawab dari TUGAS FINAL PRAKTIKUM PL.pdf
- **10 topik praktikum**: (1) Python Immutable Data Structure dan Log Tracker, (2) SOLID: SRP/OCP/LSP, (3) Lima Prinsip SOLID, (4) Git Version Control dan Environment Configuration, (5) Layered Architecture dan Error Handling pada Python, (6) REST API dan Validasi Pydantic dengan FastAPI, (7) AI Evaluator dengan Pydantic dan Abstract Interface, (8) Retry, Exponential Backoff, dan Fallback Service, (9) WebSocket, Real-Time Monitoring, dan Server Push, (10) CSR, SSR, dan Lighthouse.
- **Auth & RBAC**: dikonfirmasi dosen diperbolehkan — admin mengelola sistem penuh, sedangkan setiap kelas memakai 1 akun bersama (`kelas`) untuk melihat status alat, mengajukan peminjaman, melihat peminjaman kelasnya, dan mengirim umpan balik kondisi alat.
- **Java**: dikonfirmasi ke dosen/asisten tidak perlu Java; Materi 2 dan 3 dikerjakan dengan **Python** di `backend/business_logic/solid/`.
- **Lighthouse**: membandingkan `/csr` vs `/ssr` di frontend Express (`3010`), Chrome Lighthouse 12.8.2 mobile Fast 3G, mencatat score, FCP, LCP, CLS, serta analisis singkat di `docs/LIGHTHOUSE.md` dan `README.md`.
