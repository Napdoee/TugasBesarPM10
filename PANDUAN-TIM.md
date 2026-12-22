# Panduan Tim

## Urutan kerja
1. Orang A membuat repo, menyalin semua file paket ini ke root, commit ke `main`.
2. Orang A membuka AI agent, jawab "A", lalu minta: "jalankan Phase 0". Push ke `main`.
3. Orang B clone/pull `main`. Sejak titik ini keduanya bisa bekerja bersamaan.
4. Masing-masing membuka AI agent, jawab A atau B, lalu minta: "kerjakan bagianku".
5. Gabungkan PR: **backend dulu**, lalu frontend.
6. Jalankan bagian "Integration check" di `docs/TESTING.md`, lalu beri tag `v1.0.0`.

## Peran
- Orang A: backend, config, SOLID module (Python), evaluator, retry/fallback, WebSocket, audit log.
- Orang B: frontend, rendering/Lighthouse, dokumentasi.
- Docker tidak dipakai; aplikasi berjalan lokal dengan SQLite lokal (fallback) atau PostgreSQL/Supabase lewat `DATABASE_URL`. Tidak memakai Java.

## Kalau AI tidak bertanya A atau B
Claude Code membaca `CLAUDE.md`; banyak agent lain membaca `AGENTS.md`.
Kalau agent-mu tidak membacanya otomatis (atau kamu memakai chat biasa),
ketik: "Baca AGENTS.md dan ikuti dari STEP 0."

## Kalau perlu mengubah kontrak
Beri tahu temanmu, ubah `docs/CONTRACT.md` di PR kecil tersendiri, gabungkan,
lalu keduanya pull `main`.

## Sudah terjawab dari TUGAS FINAL PRAKTIKUM PL.pdf
- **10 topik praktikum**: (1) Python Immutable Data Structure dan Log Tracker,
  (2) SOLID: SRP/OCP/LSP, (3) Lima Prinsip SOLID, (4) Git Version Control dan
  Environment Configuration, (5) Layered Architecture dan Error Handling pada
  Python, (6) REST API dan Validasi Pydantic dengan FastAPI, (7) AI Evaluator
  dengan Pydantic dan Abstract Interface, (8) Retry, Exponential Backoff, dan
  Fallback Service, (9) WebSocket, Real-Time Monitoring, dan Server Push,
  (10) CSR, SSR, dan Lighthouse.
- **Lighthouse**: PDF meminta perbandingan **CSR vs SSR** pada `/csr` dan `/ssr`,
  Chrome Lighthouse, throttling Fast 3G, mencatat FCP dan LCP, plus screenshot
  dan analisis singkat. Bukan tabel before/after header Cache-Control.
- **Status peminjaman dan `tanggal`**: PDF tidak melarang; fitur boleh disesuaikan
  dengan tema, jadi keduanya aman dipakai.
- **Evaluator AI**: PDF memang meminta `MockAIEvaluator` (simulasi AI) yang
  divalidasi dengan skema Pydantic, jadi mock sudah memenuhi ketentuan.
- **Java**: sudah dikonfirmasi ke dosen/asisten bahwa tidak perlu Java; Materi 2
  dan 3 dikerjakan dengan **Python** di `backend/business_logic/solid/` (milik
  Orang A). Docker tidak dipakai; aplikasi jalan lokal dengan SQLite lokal (fallback) atau PostgreSQL/Supabase lewat `DATABASE_URL`.
