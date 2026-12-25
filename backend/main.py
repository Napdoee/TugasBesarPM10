"""FastAPI application entry point (REST API and WebSocket backend only)."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend import dependencies
from backend.api.routes import router as api_router
from backend.audit_log.middleware import AuditLogMiddleware
from backend.exceptions import (
    AccountNotFoundError,
    AuthenticationError,
    AuthorizationError,
    DomainError,
    DuplicateAccountError,
    FeedbackNotFoundError,
    InsufficientStockError,
    InvalidAccountError,
    InvalidCredentialsError,
    InvalidFeedbackError,
    InvalidStatusError,
    InvalidStockError,
    InvalidToolNameError,
    LoanNotFoundError,
    ToolInUseError,
    ToolNotFoundError,
)
from backend.presentation.routes import router as presentation_router
from backend.websocket.routes import router as ws_router

DOMAIN_ERROR_STATUS: dict[type[DomainError], int] = {
    InvalidToolNameError: 422,
    InvalidStockError: 422,
    InvalidAccountError: 422,
    InvalidFeedbackError: 422,
    ToolNotFoundError: 404,
    LoanNotFoundError: 404,
    AccountNotFoundError: 404,
    FeedbackNotFoundError: 404,
    InsufficientStockError: 409,
    InvalidStatusError: 409,
    ToolInUseError: 409,
    DuplicateAccountError: 409,
    AuthenticationError: 401,
    InvalidCredentialsError: 401,
    AuthorizationError: 403,
}


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    manager = dependencies.get_connection_manager()
    manager.start_ticker()
    try:
        yield
    finally:
        await manager.stop_ticker()
        dependencies.close_services()


app = FastAPI(
    title="Lab Management API",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    AuditLogMiddleware, tracker=dependencies.get_log_tracker()
)


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    status_code = DOMAIN_ERROR_STATUS.get(type(exc), 400)
    for error_type, mapped_status in DOMAIN_ERROR_STATUS.items():
        if isinstance(exc, error_type):
            status_code = mapped_status
            break
    return JSONResponse(status_code=status_code, content={"detail": str(exc)})


@app.get("/health", response_model=None)
def health() -> Any:
    """Report application health by checking database connectivity."""
    try:
        ok = dependencies.get_lab_service().ping()
    except Exception:
        ok = False
    if ok:
        return {"status": "ok", "dependencies": {"db": "ok"}}
    return JSONResponse(
        status_code=503,
        content={"status": "error", "dependencies": {"db": "error"}},
    )


app.include_router(api_router)
app.include_router(ws_router)
app.include_router(presentation_router)
