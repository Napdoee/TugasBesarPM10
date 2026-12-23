# Panduan Menjalankan Server

Aplikasi terdiri dari dua server terpisah:
1. **Backend** (`backend/main.py`): FastAPI + Uvicorn (REST API & WebSocket).
2. **Frontend** (`frontend/src/server.js`): Node.js + Express + EJS + Tailwind CSS v4.

## Prasyarat

- Python 3.11+ dengan virtual environment `.venv`
- Node.js 18+ (`npm`)

## 1. Setup Awal (Sekali Saja)

### Backend (Python)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Isi `.env` minimal (untuk lokal SQLite, biarkan `DATABASE_URL=` kosong):
- `SECRET_TOKEN`: string acak untuk sign token sesi
- `ADMIN_USERNAME=admin`
- `ADMIN_PASSWORD=admin123`
- `APP_HOST=127.0.0.1` dan `APP_PORT=8000`
- `FRONTEND_HOST=0.0.0.0` (atau IP spesifik) dan `FRONTEND_PORT=3000`
- `BACKEND_URL=http://127.0.0.1:8000`
- `LAB_DB_PATH=backend/data/lab.db`

### Frontend (Node.js)

```powershell
cd frontend
npm install
npm run build:css
cd ..
```

## 2. Menjalankan Server (2 Terminal)

### Terminal 1 — Backend (Port 8000)

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

> Catatan: selalu pakai `.\.venv\Scripts\python.exe` (bukan `python` global).

### Terminal 2 — Frontend (Port 3000)

```powershell
$env:PORT="3000"
$env:BACKEND_URL="http://127.0.0.1:8000"
node frontend/src/server.js
```

### Jika Port 8000 / 3000 Sudah Dipakai

Gunakan port alternatif (`8010` dan `3010`):

```powershell
# Terminal 1 (Backend)
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8010

# Terminal 2 (Frontend)
$env:PORT="3010"
$env:BACKEND_URL="http://127.0.0.1:8010"
node frontend/src/server.js
```

## 3. Akses & Akun

- **Frontend**: `http://127.0.0.1:3000/login` (atau `:3010/login`)
- **Backend Health**: `http://127.0.0.1:8000/health` (atau `:8010/health`)
- **Swagger API Docs**: `http://127.0.0.1:8000/docs` (atau `:8010/docs`)
- **Login Admin Default**: `admin` / `admin123`
- **Akun Kelas**: belum ada secara default; login sebagai `admin`, buka `/akun`, lalu buat akun untuk tiap kelas (`role: kelas`).

## 4. Reset Data Lokal & Tes

Hapus database SQLite lokal jika ingin mulai dari data seed awal:

```powershell
Remove-Item -Path "backend/data/*.db" -Force -ErrorAction SilentlyContinue
```

Jalankan test suite dan demo SOLID:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m backend.business_logic.solid.demo
```
