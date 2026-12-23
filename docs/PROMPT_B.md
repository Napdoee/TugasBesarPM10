# Role B: frontend (Node.js/Express/EJS/Tailwind), rendering, docs

Edit only Person B files (`docs/CONTRACT.md`, "Ownership").

## Tasks, in order
1. `frontend/src/server.js`: Express server, HttpOnly `lab_token` cookie auth (`/login`, `/logout`), `/api/*` proxy to `BACKEND_URL` with Bearer header, role-based page guards (`admin` vs `kelas`).
2. `frontend/views/` and `frontend/public/`: EJS templates, Tailwind CSS v4 (`styles.css`), vanilla JS (`csr.js`, `monitoring.js`, `pages.js`, `confirm.js`), SVG tool images + `placeholder.svg`. Indonesian copy, usable at 360 px.
   - `/alat` & `/alat/:id`: catalog with images, create/edit/delete for `admin`.
   - `/peminjaman`: loan form, own loans for `kelas`, full queue + approve/reject/return/"Evaluasi AI" for `admin`.
   - `/umpan-balik`: condition feedback form, admin status handling.
   - `/akun`: shared class account management (`admin`).
   - `/monitoring`: admin WebSocket monitoring (online count, 5 s tick, ping, reconnect backoff).
   - `/logs`: admin HTTP audit summary.
3. `/csr` and `/ssr`: same catalog & images, client fetch vs server-rendered HTML.
4. `docs/ADR-001.md`..`ADR-004.md`, `docs/LIGHTHOUSE.md`, `docs/TESTING.md`, `README.md`.
5. `tests/test_rendering.py`: verify frontend views/scripts and backend `/api/alat` contract.

## Done when
Frontend and integration checks in `docs/TESTING.md` pass.
