# PRD: Sistem Pengelolaan Laboratorium Komputer Prodi SI

Course: Pemrograman Lanjut (SIN442430), final project and final practicum.
Team: 2 students.

## Problem
Lab equipment loans need one place to check stock, submit and validate loan requests, watch the approval queue, report tool condition feedback, and review activity — with role separation between shared class accounts and lab administrators.

## Users
| User | Needs |
|---|---|
| Class account (`kelas`, 1 shared account per class) | Log in, browse tool catalog with images and live stock, submit loans, view own class loans, submit tool condition feedback |
| Lab assistant (`admin`) | Everything in `kelas` plus: manage tools (CRUD + image), manage class accounts, approve/reject/return loans, run AI evaluation, handle feedback, watch live WebSocket monitoring, read HTTP log summary |

## Features and acceptance criteria
| ID | Feature | Accepted when |
|---|---|---|
| F1 | Authentication & RBAC | Admin and shared class accounts log in via `POST /api/auth/login` (PBKDF2-SHA256 + HMAC-SHA256 bearer token); `kelas` cannot access admin endpoints (403) or admin pages |
| F2 | Tool catalog CRUD & images | Create, read, update, delete work (admin); every item has an image (`gambar_url` or `/images/placeholder.svg`); invalid input shows an Indonesian message |
| F3 | Loan request | Valid request returns 201 with token, ties to `akun_id`/`nama_kelas`, and reduces available stock atomically |
| F4 | Loan lifecycle | Admin approves, rejects, returns; reject and return restore stock exactly once |
| F5 | Class condition feedback | Authenticated users submit condition feedback (`baik`, `rusak`, `error`); admin views all and marks `ditangani` |
| F6 | Eligibility evaluation | Admin runs AI evaluation returning grade, score, notes, source |
| F7 | Resilience | Evaluator failure is retried (4 attempts, 0.2/0.4/0.8 s, 2 s timeout), then answered by a labelled fallback |
| F8 | Live monitoring | Admin-only `/monitoring` over `WS /ws?token=`; two tabs show 2 online; queue refreshes every 5 s; reconnects with backoff |
| F9 | Activity log | Admin-only `/logs` summary by status code, endpoints, and unique IPs |
| F10 | Rendering comparison | Separate Node.js/Express/EJS/Tailwind frontend serves `/csr` (client fetch) and `/ssr` (server-rendered); FCP, LCP, CLS, and score recorded and compared via Lighthouse |
| F11 | SOLID module (Python) | `python -m backend.business_logic.solid.demo` runs and demonstrates SRP, OCP, LSP, ISP, DIP, polymorphism, and constructor injection |

## Non-functional
- Layered backend (`api/websocket -> business_logic -> data_access`), constructor injection, `abc.ABC` interfaces.
- Two-server architecture prepared for separate Railway deployments:
  - Backend: FastAPI + Uvicorn (`DATABASE_URL` for PostgreSQL/Supabase, SQLite fallback at `LAB_DB_PATH`).
  - Frontend: Node.js + Express + EJS + Tailwind CSS v4 (`BACKEND_URL` proxy + HttpOnly `lab_token` cookie).
- UI copy in Indonesian, usable at 360 px width.
- Stock stays correct under concurrent requests.
- User input is always escaped when displayed (EJS `<%= %>` autoescape, `textContent` in browser JS).

## Out of scope
- Self-registration for class accounts (admin provisions shared class accounts).
- A real AI provider (mock only, swappable through `IAIEvaluator`).
- Schedule editing (`jadwal` is seed data), notifications, fines.
- Persistent HTTP audit log (in memory, resets on restart).
- Docker or container packaging.
- Java code; Materi 2-3 SOLID are implemented in Python.
