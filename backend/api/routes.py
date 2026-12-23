"""REST API router with bearer authentication and role-based access."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Header, Response, status

from backend.ai_evaluator.schemas import GradingSummary
from backend.api.schemas import (
    AkunCreateInput,
    AkunPublic,
    Alat,
    AlatInput,
    LoginInput,
    LoginResponse,
    LoanInput,
    LogSummary,
    PasswordResetInput,
    Peminjaman,
    StatusUpdate,
    UmpanBalik,
    UmpanBalikInput,
    UmpanBalikStatusUpdate,
)
from backend.audit_log.interfaces import ILogTracker
from backend.business_logic.interfaces import IAuthService, LabService
from backend.dependencies import get_auth_service, get_lab_service, get_log_tracker
from backend.exceptions import AuthenticationError, AuthorizationError

router = APIRouter()


def get_current_user(
    authorization: str | None = Header(default=None),
    auth: IAuthService = Depends(get_auth_service),
) -> dict[str, Any]:
    """Resolve the Authorization bearer header to a public account."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthenticationError("Token autentikasi diperlukan.")
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise AuthenticationError("Token autentikasi diperlukan.")
    return auth.authenticate(token)


def require_admin(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    """Allow only admin accounts."""
    if user.get("role") != "admin":
        raise AuthorizationError()
    return user


def _loan_owner(user: dict[str, Any]) -> dict[str, Any] | None:
    return user if user.get("role") == "kelas" else None


# ------------------------------------------------------------------- auth


@router.post("/api/auth/login", response_model=LoginResponse)
def login(
    payload: LoginInput, auth: IAuthService = Depends(get_auth_service)
) -> dict:
    return auth.login(payload.username, payload.password)


@router.get("/api/auth/me", response_model=AkunPublic)
def me(user: dict[str, Any] = Depends(get_current_user)) -> dict:
    return user


# ------------------------------------------------------------------- akun


@router.get("/api/akun", response_model=list[AkunPublic])
def list_akun(
    _: dict[str, Any] = Depends(require_admin),
    auth: IAuthService = Depends(get_auth_service),
) -> list[dict]:
    return auth.list_akun()


@router.post("/api/akun", response_model=AkunPublic, status_code=status.HTTP_201_CREATED)
def create_akun(
    payload: AkunCreateInput,
    _: dict[str, Any] = Depends(require_admin),
    auth: IAuthService = Depends(get_auth_service),
) -> dict:
    return auth.create_akun(payload.model_dump())


@router.patch("/api/akun/{akun_id}/password", response_model=AkunPublic)
def reset_password_akun(
    akun_id: int,
    payload: PasswordResetInput,
    _: dict[str, Any] = Depends(require_admin),
    auth: IAuthService = Depends(get_auth_service),
) -> dict:
    return auth.reset_password(akun_id, payload.password)


@router.delete("/api/akun/{akun_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_akun(
    akun_id: int,
    _: dict[str, Any] = Depends(require_admin),
    auth: IAuthService = Depends(get_auth_service),
) -> Response:
    auth.delete_akun(akun_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ------------------------------------------------------------------- alat


@router.get("/api/alat", response_model=list[Alat])
def list_alat(
    _: dict[str, Any] = Depends(get_current_user),
    service: LabService = Depends(get_lab_service),
) -> list[dict]:
    return service.list_alat()


@router.post("/api/alat", response_model=Alat, status_code=status.HTTP_201_CREATED)
def create_alat(
    payload: AlatInput,
    _: dict[str, Any] = Depends(require_admin),
    service: LabService = Depends(get_lab_service),
) -> dict:
    return service.create_alat(payload.model_dump())


@router.get("/api/alat/{alat_id}", response_model=Alat)
def get_alat(
    alat_id: int,
    _: dict[str, Any] = Depends(get_current_user),
    service: LabService = Depends(get_lab_service),
) -> dict:
    return service.get_alat(alat_id)


@router.put("/api/alat/{alat_id}", response_model=Alat)
def update_alat(
    alat_id: int,
    payload: AlatInput,
    _: dict[str, Any] = Depends(require_admin),
    service: LabService = Depends(get_lab_service),
) -> dict:
    return service.update_alat(alat_id, payload.model_dump())


@router.delete("/api/alat/{alat_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_alat(
    alat_id: int,
    _: dict[str, Any] = Depends(require_admin),
    service: LabService = Depends(get_lab_service),
) -> Response:
    service.delete_alat(alat_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ------------------------------------------------------------- peminjaman


@router.get("/api/peminjaman", response_model=list[Peminjaman])
def list_peminjaman(
    _: dict[str, Any] = Depends(require_admin),
    service: LabService = Depends(get_lab_service),
) -> list[dict]:
    return service.list_peminjaman()


@router.get("/api/peminjaman/saya", response_model=list[Peminjaman])
def list_peminjaman_saya(
    user: dict[str, Any] = Depends(get_current_user),
    service: LabService = Depends(get_lab_service),
) -> list[dict]:
    return service.list_peminjaman_by_akun(int(user["id"]))


@router.post(
    "/api/peminjaman", response_model=Peminjaman, status_code=status.HTTP_201_CREATED
)
def create_peminjaman(
    payload: LoanInput,
    user: dict[str, Any] = Depends(get_current_user),
    service: LabService = Depends(get_lab_service),
) -> dict:
    return service.create_peminjaman(payload.model_dump(), akun=_loan_owner(user))


@router.get("/api/peminjaman/{peminjaman_id}", response_model=Peminjaman)
def get_peminjaman(
    peminjaman_id: int,
    user: dict[str, Any] = Depends(get_current_user),
    service: LabService = Depends(get_lab_service),
) -> dict:
    loan = service.get_peminjaman(peminjaman_id)
    if user.get("role") != "admin" and loan.get("akun_id") != user.get("id"):
        raise AuthorizationError("Anda hanya dapat melihat peminjaman milik akun ini.")
    return loan


@router.patch("/api/peminjaman/{peminjaman_id}/status", response_model=Peminjaman)
def change_status(
    peminjaman_id: int,
    payload: StatusUpdate,
    _: dict[str, Any] = Depends(require_admin),
    service: LabService = Depends(get_lab_service),
) -> dict:
    return service.change_status(peminjaman_id, payload.status)


@router.post(
    "/api/peminjaman/{peminjaman_id}/evaluate", response_model=GradingSummary
)
def evaluate_peminjaman(
    peminjaman_id: int,
    _: dict[str, Any] = Depends(require_admin),
    service: LabService = Depends(get_lab_service),
) -> dict:
    return service.evaluate(peminjaman_id)


# -------------------------------------------------------------- umpan balik


@router.get("/api/umpan-balik", response_model=list[UmpanBalik])
def list_umpan_balik(
    _: dict[str, Any] = Depends(require_admin),
    service: LabService = Depends(get_lab_service),
) -> list[dict]:
    return service.list_umpan_balik()


@router.post(
    "/api/umpan-balik", response_model=UmpanBalik, status_code=status.HTTP_201_CREATED
)
def create_umpan_balik(
    payload: UmpanBalikInput,
    user: dict[str, Any] = Depends(get_current_user),
    service: LabService = Depends(get_lab_service),
) -> dict:
    return service.create_umpan_balik(
        payload.alat_id, payload.model_dump(), akun=_loan_owner(user)
    )


@router.patch("/api/umpan-balik/{feedback_id}/status", response_model=UmpanBalik)
def change_umpan_balik_status(
    feedback_id: int,
    payload: UmpanBalikStatusUpdate,
    _: dict[str, Any] = Depends(require_admin),
    service: LabService = Depends(get_lab_service),
) -> dict:
    return service.change_umpan_balik_status(feedback_id, payload.status)


# ------------------------------------------------------------------- logs


@router.get("/api/logs/summary", response_model=LogSummary)
def logs_summary(
    _: dict[str, Any] = Depends(require_admin),
    tracker: ILogTracker = Depends(get_log_tracker),
) -> dict:
    return tracker.get_summary()
