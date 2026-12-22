# PRD: Sistem Pengelolaan Laboratorium Komputer Prodi SI

Course: Pemrograman Lanjut (SIN442430), final project and final practicum.
Team: 2 students.

## Problem
Lab equipment loans need one place to see stock, submit and validate requests,
watch the queue, and review activity.

## Users
| User | Needs |
|---|---|
| Student (borrower) | See the catalog, submit a loan, receive a token |
| Lab assistant | Manage tools, approve/reject/return loans, watch the queue, read logs |

## Features and acceptance criteria
| ID | Feature | Accepted when |
|---|---|---|
| F1 | Tool catalog CRUD | Create, read, update, delete work; invalid input shows an Indonesian message |
| F2 | Loan request | Valid request returns 201 with token and reduces available stock |
| F3 | Loan lifecycle | Approve, reject, return; reject and return restore stock exactly once |
| F4 | Eligibility evaluation | Returns grade, score, notes, source |
| F5 | Resilience | Evaluator failure is retried, then answered by a labelled fallback |
| F6 | Live monitoring | Two tabs show 2 online; queue refreshes every 5 s; reconnects |
| F7 | Activity log | Summary by status code, endpoints and unique IPs |
| F8 | Rendering comparison | `/csr` and `/ssr` show the same catalog; FCP and LCP recorded and compared |
| F9 | SOLID module (Python) | `python -m backend.business_logic.solid.demo` runs and demonstrates SRP, OCP, LSP, ISP, DIP, polymorphism and constructor injection |

## Non-functional
- Layered: presentation / business_logic / data_access, with constructor injection.
- Runs with `uvicorn`; uses PostgreSQL when `DATABASE_URL` is set (for example
  Supabase hosting) and falls back to a local SQLite database when it is empty. No
  Docker or external services required for local runs.
- UI copy in Indonesian, usable at 360 px width.
- Stock stays correct under concurrent requests.
- User input is always escaped when displayed.

## Out of scope
- Login, roles and authorization. Anyone who can open the app can act as lab
  assistant, so run it locally or on a trusted network only.
- A real AI provider (mock only, swappable through `IAIEvaluator`).
- Schedule editing (jadwal is seed data), notifications, fines.
- Persistent audit log (in memory, resets on restart).
- Docker or container packaging (run locally or on Supabase).
- Java code; Materi 2-3 SOLID are implemented in Python.
