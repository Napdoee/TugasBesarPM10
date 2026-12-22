"""HTML page routes owned by Person B (frontend).

Pages read through the injected service interfaces; no SQL and no business
rules live here. Form payloads are validated with the same Pydantic schemas
the REST API uses, and validation failures are translated into Indonesian
messages before the page is rendered again.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, quote

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from backend.api.schemas import AlatInput, LoanInput
from backend.audit_log.interfaces import ILogTracker
from backend.business_logic.interfaces import LabService
from backend.dependencies import get_lab_service, get_log_tracker
from backend.exceptions import DomainError

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))

router = APIRouter()

STATUS_LABEL = {
    "menunggu": "Menunggu",
    "disetujui": "Disetujui",
    "ditolak": "Ditolak",
    "dikembalikan": "Dikembalikan",
}

AKSI_STATUS = {
    "setujui": "disetujui",
    "tolak": "ditolak",
    "kembalikan": "dikembalikan",
}

ALAT_PESAN = {
    "nama": "Nama alat minimal 3 karakter.",
    "kategori": "Kategori wajib diisi.",
    "stok_total": "Stok total minimal 0.",
    "deskripsi": "Deskripsi harus berupa teks.",
}

LOAN_PESAN = {
    "nim": "NIM harus berupa 10 angka.",
    "nama": "Nama peminjam minimal 3 karakter.",
    "ruang_lab": "Ruang lab harus salah satu dari LAB_A, LAB_B, LAB_C.",
    "tanggal": "Tanggal harus format YYYY-MM-DD dan tidak boleh di masa lalu.",
    "jam_ke": "Jam ke harus antara 1 sampai 8.",
    "alat_id": "Alat wajib dipilih.",
    "jumlah": "Jumlah minimal 1.",
    "keperluan": "Keperluan minimal 3 karakter.",
}


async def _form(request: Request) -> dict[str, Any]:
    """Read a submitted urlencoded form as a flat dict of strings.

    Parsed with the standard library so the pages need no extra dependency
    such as python-multipart; multipart bodies are not accepted.
    """
    body = (await request.body()).decode("utf-8", "replace")
    return dict(parse_qsl(body, keep_blank_values=True))


def _pesan_validasi(exc: ValidationError, peta: dict[str, str]) -> list[str]:
    """Translate Pydantic validation errors into Indonesian messages."""
    hasil: list[str] = []
    for error in exc.errors():
        field = str(error["loc"][0]) if error["loc"] else ""
        hasil.append(peta.get(field, f"Isian {field or 'formulir'} tidak valid."))
    return hasil


def _angka(form: dict[str, Any], nama: str) -> int:
    """Read an integer form field; empty or invalid input becomes -1."""
    try:
        return int(str(form.get(nama) or "").strip())
    except ValueError:
        return -1


def _konteks(request: Request, **extra: Any) -> dict[str, Any]:
    """Common template context: flash message, status labels, page title."""
    konteks: dict[str, Any] = {
        "ok": request.query_params.get("ok", ""),
        "errors": [],
        "status_label": STATUS_LABEL,
        "page_title": "Dasbor",
    }
    konteks.update(extra)
    return konteks


def _redirect(path: str, pesan: str) -> RedirectResponse:
    return RedirectResponse(url=f"{path}?ok={quote(pesan)}", status_code=303)


def _render_alat(
    request: Request,
    service: LabService,
    *,
    alat: list[dict[str, Any]] | None = None,
    errors: list[str] | None = None,
    form: dict[str, Any] | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "alat.html",
        _konteks(
            request,
            page_title="Katalog Alat",
            alat=alat if alat is not None else service.list_alat(),
            errors=errors or [],
            form=form or {},
        ),
        status_code=status_code,
    )


def _render_peminjaman(
    request: Request,
    service: LabService,
    *,
    errors: list[str] | None = None,
    form: dict[str, Any] | None = None,
    evaluasi_id: int | None = None,
    evaluations: dict[str, Any] | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "peminjaman.html",
        _konteks(
            request,
            page_title="Peminjaman",
            alat=service.list_alat(),
            peminjaman=service.list_peminjaman(),
            errors=errors or [],
            form=form or {},
            evaluasi_id=evaluasi_id,
            evaluations=evaluations,
        ),
        status_code=status_code,
    )


@router.get("/", response_class=HTMLResponse)
def halaman_dasbor(
    request: Request,
    service: LabService = Depends(get_lab_service),
    tracker: ILogTracker = Depends(get_log_tracker),
) -> HTMLResponse:
    """Dashboard: stock readout, approval queue, and activity counters."""
    alat = service.list_alat()
    peminjaman = service.list_peminjaman()
    antrean = [p for p in peminjaman if p["status"] == "menunggu"][:6]
    kritis = sorted(
        (a for a in alat if a["stok_tersedia"] * 5 <= a["stok_total"]),
        key=lambda a: (a["stok_tersedia"], a["id"]),
    )[:6]
    ringkasan = tracker.get_summary()
    return templates.TemplateResponse(
        request,
        "index.html",
        _konteks(
            request,
            page_title="Dasbor",
            alat=alat,
            peminjaman=peminjaman,
            antrean=antrean,
            kritis=kritis,
            ringkasan=ringkasan,
            total_stok=sum(a["stok_total"] for a in alat),
            total_tersedia=sum(a["stok_tersedia"] for a in alat),
            menunggu=len([p for p in peminjaman if p["status"] == "menunggu"]),
        ),
    )


@router.get("/alat", response_class=HTMLResponse)
def halaman_alat(
    request: Request, service: LabService = Depends(get_lab_service)
) -> HTMLResponse:
    """Tool catalog with create, edit, and delete."""
    return _render_alat(request, service)


@router.post("/alat", response_class=HTMLResponse)
async def tambah_alat(
    request: Request, service: LabService = Depends(get_lab_service)
) -> HTMLResponse:
    """Create a tool from the catalog form."""
    form = await _form(request)
    payload = {
        "nama": form.get("nama", "").strip(),
        "kategori": form.get("kategori", "").strip(),
        "stok_total": _angka(form, "stok_total"),
        "deskripsi": form.get("deskripsi", "").strip(),
    }
    try:
        valid = AlatInput.model_validate(payload)
    except ValidationError as exc:
        return _render_alat(
            request,
            service,
            errors=_pesan_validasi(exc, ALAT_PESAN),
            form=payload,
            status_code=422,
        )
    try:
        service.create_alat(valid.model_dump())
    except DomainError as exc:
        return _render_alat(
            request, service, errors=[str(exc)], form=payload, status_code=422
        )
    return _redirect("/alat", "Alat berhasil ditambahkan.")


@router.get("/alat/{alat_id}", response_class=HTMLResponse)
def detail_alat(
    request: Request, alat_id: int, service: LabService = Depends(get_lab_service)
) -> HTMLResponse:
    """Tool detail with edit form and the loans that reference it."""
    try:
        alat = service.get_alat(alat_id)
    except DomainError as exc:
        return templates.TemplateResponse(
            request,
            "error.html",
            _konteks(
                request,
                page_title="Alat tidak ditemukan",
                kode=404,
                pesan=str(exc),
            ),
            status_code=404,
        )
    peminjaman = [
        p for p in service.list_peminjaman() if p["alat_id"] == alat["id"]
    ]
    return templates.TemplateResponse(
        request,
        "alat_detail.html",
        _konteks(
            request,
            page_title=alat["nama"],
            alat=alat,
            peminjaman=peminjaman,
        ),
    )


@router.post("/alat/{alat_id}/ubah", response_class=HTMLResponse)
async def ubah_alat(
    request: Request, alat_id: int, service: LabService = Depends(get_lab_service)
) -> HTMLResponse:
    """Update a tool from the detail page form."""
    form = await _form(request)
    payload = {
        "nama": form.get("nama", "").strip(),
        "kategori": form.get("kategori", "").strip(),
        "stok_total": _angka(form, "stok_total"),
        "deskripsi": form.get("deskripsi", "").strip(),
    }
    try:
        valid = AlatInput.model_validate(payload)
    except ValidationError as exc:
        return _render_alat(
            request,
            service,
            errors=_pesan_validasi(exc, ALAT_PESAN),
            form=payload,
            status_code=422,
        )
    try:
        service.update_alat(alat_id, valid.model_dump())
    except DomainError as exc:
        return _render_alat(
            request, service, errors=[str(exc)], form=payload, status_code=422
        )
    return _redirect(f"/alat/{alat_id}", "Perubahan alat berhasil disimpan.")


@router.post("/alat/{alat_id}/hapus", response_class=HTMLResponse)
async def hapus_alat(
    request: Request, alat_id: int, service: LabService = Depends(get_lab_service)
) -> HTMLResponse:
    """Delete a tool that has no loans."""
    try:
        service.delete_alat(alat_id)
    except DomainError as exc:
        return _render_alat(request, service, errors=[str(exc)], status_code=422)
    return _redirect("/alat", "Alat berhasil dihapus.")


@router.get("/peminjaman", response_class=HTMLResponse)
def halaman_peminjaman(
    request: Request, service: LabService = Depends(get_lab_service)
) -> HTMLResponse:
    """Loan form plus the loan queue with approval actions."""
    return _render_peminjaman(request, service)


@router.post("/peminjaman", response_class=HTMLResponse)
async def tambah_peminjaman(
    request: Request, service: LabService = Depends(get_lab_service)
) -> HTMLResponse:
    """Submit a loan request."""
    form = await _form(request)
    payload = {
        "nim": form.get("nim", "").strip(),
        "nama": form.get("nama", "").strip(),
        "ruang_lab": form.get("ruang_lab", "").strip(),
        "tanggal": form.get("tanggal", "").strip(),
        "jam_ke": _angka(form, "jam_ke"),
        "alat_id": _angka(form, "alat_id"),
        "jumlah": _angka(form, "jumlah"),
        "keperluan": form.get("keperluan", "").strip(),
    }
    try:
        valid = LoanInput.model_validate(payload)
    except ValidationError as exc:
        return _render_peminjaman(
            request,
            service,
            errors=_pesan_validasi(exc, LOAN_PESAN),
            form=payload,
            status_code=422,
        )
    try:
        peminjaman = service.create_peminjaman(valid.model_dump())
    except DomainError as exc:
        return _render_peminjaman(
            request, service, errors=[str(exc)], form=payload, status_code=422
        )
    return _redirect(
        "/peminjaman",
        f"Peminjaman #{peminjaman['id']} tercatat. Token: {peminjaman['token']}",
    )


@router.post("/peminjaman/{peminjaman_id}/status", response_class=HTMLResponse)
async def ubah_status_peminjaman(
    request: Request,
    peminjaman_id: int,
    service: LabService = Depends(get_lab_service),
) -> HTMLResponse:
    """Approve, reject, or return a loan."""
    form = await _form(request)
    status_baru = AKSI_STATUS.get(form.get("aksi", ""), "")
    if not status_baru:
        return _render_peminjaman(
            request,
            service,
            errors=["Aksi peminjaman tidak dikenali."],
            status_code=422,
        )
    try:
        service.change_status(peminjaman_id, status_baru)
    except DomainError as exc:
        return _render_peminjaman(request, service, errors=[str(exc)], status_code=422)
    return _redirect(
        "/peminjaman",
        f"Status peminjaman #{peminjaman_id} diubah ke {STATUS_LABEL[status_baru]}.",
    )


@router.post("/peminjaman/{peminjaman_id}/evaluasi", response_class=HTMLResponse)
def evaluasi_peminjaman(
    request: Request,
    peminjaman_id: int,
    service: LabService = Depends(get_lab_service),
) -> HTMLResponse:
    """Run the AI evaluation for one loan and show the summary."""
    try:
        ringkasan = service.evaluate(peminjaman_id)
    except DomainError as exc:
        return _render_peminjaman(
            request, service, errors=[str(exc)], status_code=422
        )
    return _render_peminjaman(
        request,
        service,
        evaluasi_id=peminjaman_id,
        evaluations=ringkasan,
    )


@router.get("/monitoring", response_class=HTMLResponse)
def halaman_monitoring(request: Request) -> HTMLResponse:
    """Live monitoring page driven by the WebSocket feed."""
    return templates.TemplateResponse(
        request, "monitoring.html", _konteks(request, page_title="Monitoring")
    )


@router.get("/logs", response_class=HTMLResponse)
def halaman_logs(
    request: Request, tracker: ILogTracker = Depends(get_log_tracker)
) -> HTMLResponse:
    """Activity log summary page."""
    return templates.TemplateResponse(
        request,
        "logs.html",
        _konteks(request, page_title="Log Aktivitas", ringkasan=tracker.get_summary()),
    )


@router.get("/csr", response_class=HTMLResponse)
def halaman_csr(request: Request) -> HTMLResponse:
    """Client-side rendered catalog: data arrives through fetch."""
    return templates.TemplateResponse(
        request,
        "csr.html",
        _konteks(request, page_title="Katalog (CSR)", alat=None),
    )


@router.get("/ssr", response_class=HTMLResponse)
def halaman_ssr(
    request: Request, service: LabService = Depends(get_lab_service)
) -> HTMLResponse:
    """Server-side rendered catalog: data is already in the HTML."""
    return templates.TemplateResponse(
        request,
        "ssr.html",
        _konteks(request, page_title="Katalog (SSR)", alat=service.list_alat()),
    )


@router.get("/{path:path}", response_class=HTMLResponse)
def halaman_tidak_ditemukan(request: Request, path: str) -> HTMLResponse:
    """Friendly 404 page for unknown addresses."""
    return templates.TemplateResponse(
        request,
        "error.html",
        _konteks(
            request,
            page_title="Halaman tidak ditemukan",
            kode=404,
            pesan=f"Alamat /{path} tidak tersedia.",
        ),
        status_code=404,
    )
