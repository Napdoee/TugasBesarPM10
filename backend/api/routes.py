"""REST API router backed by the injected LabService."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status

from backend.ai_evaluator.schemas import GradingSummary
from backend.api.schemas import (
    Alat,
    AlatInput,
    LoanInput,
    LogSummary,
    Peminjaman,
    StatusUpdate,
)
from backend.audit_log.interfaces import ILogTracker
from backend.business_logic.interfaces import LabService
from backend.dependencies import get_lab_service, get_log_tracker

router = APIRouter()


@router.get("/api/alat", response_model=list[Alat])
def list_alat(service: LabService = Depends(get_lab_service)) -> list[dict]:
    return service.list_alat()


@router.post("/api/alat", response_model=Alat, status_code=status.HTTP_201_CREATED)
def create_alat(
    payload: AlatInput, service: LabService = Depends(get_lab_service)
) -> dict:
    return service.create_alat(payload.model_dump())


@router.get("/api/alat/{alat_id}", response_model=Alat)
def get_alat(alat_id: int, service: LabService = Depends(get_lab_service)) -> dict:
    return service.get_alat(alat_id)


@router.put("/api/alat/{alat_id}", response_model=Alat)
def update_alat(
    alat_id: int,
    payload: AlatInput,
    service: LabService = Depends(get_lab_service),
) -> dict:
    return service.update_alat(alat_id, payload.model_dump())


@router.delete("/api/alat/{alat_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_alat(
    alat_id: int, service: LabService = Depends(get_lab_service)
) -> Response:
    service.delete_alat(alat_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/api/peminjaman", response_model=list[Peminjaman])
def list_peminjaman(service: LabService = Depends(get_lab_service)) -> list[dict]:
    return service.list_peminjaman()


@router.post(
    "/api/peminjaman", response_model=Peminjaman, status_code=status.HTTP_201_CREATED
)
def create_peminjaman(
    payload: LoanInput, service: LabService = Depends(get_lab_service)
) -> dict:
    return service.create_peminjaman(payload.model_dump())


@router.get("/api/peminjaman/{peminjaman_id}", response_model=Peminjaman)
def get_peminjaman(
    peminjaman_id: int, service: LabService = Depends(get_lab_service)
) -> dict:
    return service.get_peminjaman(peminjaman_id)


@router.patch("/api/peminjaman/{peminjaman_id}/status", response_model=Peminjaman)
def change_status(
    peminjaman_id: int,
    payload: StatusUpdate,
    service: LabService = Depends(get_lab_service),
) -> dict:
    return service.change_status(peminjaman_id, payload.status)


@router.post(
    "/api/peminjaman/{peminjaman_id}/evaluate", response_model=GradingSummary
)
def evaluate_peminjaman(
    peminjaman_id: int, service: LabService = Depends(get_lab_service)
) -> dict:
    return service.evaluate(peminjaman_id)


@router.get("/api/logs/summary", response_model=LogSummary)
def logs_summary(tracker: ILogTracker = Depends(get_log_tracker)) -> dict:
    return tracker.get_summary()
