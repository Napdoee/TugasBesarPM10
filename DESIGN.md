# DESIGN.md
# Lab Komputer — Dashboard Design System

## 1. Product Overview

**Product Name:** Lab Komputer  
**Product Type:** Laboratory Management Dashboard  
**Platform:** Web Application  
**Primary Language:** Indonesian

Lab Komputer is a centralized laboratory management application designed to manage equipment inventory, class borrowing requests, approval workflows, equipment condition feedback, and real-time laboratory monitoring.

The interface prioritizes operational clarity, fast navigation, and efficient information processing rather than marketing or promotional content.

### Primary Objectives

- Provide an overview of laboratory equipment and stock availability.
- Simplify equipment inventory management with catalog images.
- Centralize borrowing requests, approval workflows, and eligibility evaluation.
- Collect and track equipment condition feedback from class accounts.
- Provide real-time monitoring of connected users and pending requests via WebSocket.
- Display application HTTP activity summaries and borrowing reports.
- Maintain consistent and accessible interfaces across all pages.

### Target Users & Roles

**1. Akun Kelas (`kelas`)**
- Shared account per class (`nama_kelas`), authenticated via `/login`.
- Browse equipment catalog (`/ssr`, `/csr`, `/alat/:id`) with stock status and images.
- Submit borrowing requests and receive a unique borrowing token.
- View own class borrowing history (`/peminjaman`).
- Submit equipment condition feedback (`baik`, `rusak`, `error`).

**2. Admin / Asisten Laboratorium (`admin`)**
- Full operational console with persistent sidebar navigation.
- Manage equipment inventory (`/alat`, `/alat/baru`, `/alat/:id/edit`).
- Review, approve, reject, mark returned, and evaluate borrowing requests (`/peminjaman`, `/laporan`).
- Manage class accounts (`/akun`).
- Handle equipment condition feedback (`/umpan-balik`).
- Monitor real-time WebSocket connections (`/monitoring`) and HTTP activity logs (`/logs`).

---

## 2. Design Direction

### Design Concept

Create a modern administrative dashboard inspired by professional inventory management systems and operational control panels, paired with a clean, welcoming catalog experience for class accounts.

The visual direction should feel:

- Professional and functional.
- Minimal without looking empty.
- Structured and information-dense for admin; clear and visual for class users.
- Clean with clear visual hierarchy.
- Calm and comfortable for extended use.
- Consistent across all application pages.

Avoid generic SaaS landing page aesthetics.

### Design Principles

1. **Information First** — Prioritize important operational information over decoration.
2. **Clear Hierarchy** — Use typography, spacing, and contrast to distinguish information.
3. **Functional Components** — Every interactive element must have a clear purpose.
4. **Consistent Patterns** — Reuse components and visual patterns across pages.
5. **Progressive Disclosure** — Show essential information first and detailed information when needed.
6. **Responsive by Default** — Maintain usability on desktop, tablet, and mobile (`360px+`).

---

## 3. Visual Identity

### Color Palette

| Token | Hex | Usage |
|---|---|---|
| Graphite 950 | `#14181B` | Admin sidebar and dark surfaces |
| Graphite 900 | `#1B2024` | Primary text |
| Graphite 800 | `#1D2328` | Secondary dark surfaces & active sidebar item |
| Graphite 700 | `#2A3138` | Headings and dark elements |
| Graphite 500 | `#4A555E` | Secondary labels |
| Graphite 300 | `#8B959D` | Muted text |
| Graphite 100 | `#D9DEE2` | Borders and separators |
| Paper | `#F7F6F2` | Main application background |
| Paper White | `#FFFEFB` | Cards, topbars, and content surfaces |
| Text Secondary | `#56616A` | Secondary text |
| Teal | `#0F766E` | Primary actions and highlights |
| Teal Dark | `#0B5750` | Hover and active states |
| Teal Light | `#D8ECE9` | Success and selected surfaces |
| Amber | `#A16207` | Pending and low-stock warnings |
| Red | `#B42318` | Errors and rejected states |
| Green | `#15803D` | Positive operational indicators |

### Color Usage Rules

- Use warm paper (`#F7F6F2`) as the main background.
- Use paper white (`#FFFEFB`) for cards, topbar, tables, and forms.
- Use graphite (`#14181B` / `#1D2328`) for the admin sidebar.
- Use teal (`#0F766E`) for primary actions and active indicators.
- Use amber for pending requests and stock warnings.
- Use red only for errors, destructive actions, and rejected states.
- Never rely on color alone to communicate status.

### Typography

Primary font: **IBM Plex Sans** (self-hosted)  
Monospaced font: **IBM Plex Mono** (self-hosted)

| Element | Font | Weight |
|---|---|---|
| Page heading | IBM Plex Sans | 700 |
| Section heading | IBM Plex Sans | 600 |
| Body text | IBM Plex Sans | 400 |
| Navigation | IBM Plex Sans | 500 |
| Statistics | IBM Plex Mono | 600 |
| Tokens and IDs | IBM Plex Mono | 400 |
| Technical logs | IBM Plex Mono | 400 |

Use `tabular-nums` for statistics, stock quantities, and timestamps.

### Shape and Surface

- Compact rounded corners (`6px` controls, `12px` cards/dialogs, `9999px` pills).
- Subtle `1px` borders (`#D9DEE2`) instead of heavy shadows.
- Flat, clean card surfaces without gradients, glassmorphism, or decorative glows.

---

## 4. Application Layout

### Admin Shell (`role === 'admin'`)

Persistent dark graphite sidebar (`w-64`, sticky on desktop `lg+`, slide-over drawer on mobile `< lg`) combined with a sticky contextual topbar (`#FFFEFB`) and scrollable main content area.

Sidebar navigation groups:
- **Ikhtisar**: Dasbor (`/ssr`), Monitoring Real-time (`/monitoring`), Laporan (`/laporan`)
- **Manajemen Laboratorium**: Katalog Alat (`/alat`), Peminjaman (`/peminjaman`), Umpan Balik (`/umpan-balik`)
- **Sistem & Rendering**: Katalog (CSR) (`/csr`), Kelola Akun (`/akun`), Log Aktivitas (`/logs`)

Sidebar footer displays real authenticated user (`username` and `role`) with logout action. Topbar displays breadcrumb, page title, quick `+ Tambah Alat` action, and role badge.

### Class Account Shell (`role === 'kelas'`)

Clean sticky topbar navbar (`#FFFEFB`) with brand mark, primary links (**Beranda** `/ssr`, **Katalog Alat** `/csr`, **Pinjaman Saya** `/peminjaman`), class badge (`Kelas <nama_kelas>`), and logout button. Collapses into a mobile menu on `< lg` viewports.

### Login Shell (`!user`)

Minimal top header with brand identity and centered authentication card.

---

## 5. Page Specifications

- **Dasbor Laboratorium (`/ssr`)**:
  - **Admin**: 4 KPI cards (`Jenis Alat`, `Stok Tersedia`, `Sedang Dipinjam`, `Menunggu Verifikasi`), `Status Stok Barang` with progress meters, `Stok Perlu Perhatian` (low/exhausted items), `Peminjaman Terbaru`, and `Umpan Balik Terbaru`.
  - **Kelas**: Welcome portal card with class summary, visual 6-item catalog preview with images & stock meters, and recent class loans.
- **Katalog Alat CSR (`/csr`)**: Client-side rendered catalog fetching `/api/alat`, search & category filter, loading skeletons, error/empty states, image cards (`16:10`), stock meters, and accessible `<dialog>` modals for borrowing and condition feedback.
- **Kelola Alat (`/alat`, `/alat/baru`, `/alat/:id/edit`)**: Admin inventory CRUD with image preview and confirmation on delete.
- **Detail Alat (`/alat/:id`)**: Dominant tool image, category/stock metadata, borrowing form, and condition feedback form.
- **Manajemen Peminjaman (`/peminjaman`)**: Admin full queue with Approve/Reject/Return transitions and inline AI Evaluator (`Evaluasi` vs `Fallback` badge); Class view shows own loans (`Pinjaman Saya`).
- **Umpan Balik (`/umpan-balik`)**: Admin summary KPIs, status filters (`Semua`, `Baru`, `Ditangani`), and status toggle.
- **Kelola Akun (`/akun`)**: Admin form to create shared class accounts and table to reset password or delete class accounts.
- **Monitoring Real-time (`/monitoring`)**: Live WebSocket `/ws` connection status, online count, last update timestamp (`Pembaruan terakhir`), pending queue, and chronological event log.
- **Laporan (`/laporan`)**: Borrowing summary counts and full table with AI evaluation trigger.
- **Log Aktivitas (`/logs`)**: In-memory HTTP request summary KPIs, horizontal status distribution bars, and endpoint lists per status.

---

## 6. Technical Implementation Constraints

**Backend**
- Python 3.11+, FastAPI, Pydantic v2, Uvicorn, SQLite / PostgreSQL (Supabase).
- HMAC-SHA256 bearer token auth and RBAC (`admin`, `kelas`).

**Frontend**
- Node.js Express + EJS templates (`frontend/views/`).
- Tailwind CSS v4 (`frontend/src/input.css` compiled to `frontend/public/styles.css`).
- Vanilla JavaScript (`frontend/public/js/`), no React/Vue/Bootstrap/TW-Elements.
- WebSocket API for `/monitoring`.

### Data Integrity & Security

- Escape all user-provided content (`textContent` in DOM updates, `<%= %>` in EJS).
- Never invent statistics, trends, or fabricated real-time data.
- Keep business logic and authorization enforcement in the FastAPI backend.
- Maintain CSP `self` compatibility (self-hosted fonts, local JS/CSS).
