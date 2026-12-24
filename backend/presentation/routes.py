"""Minimal backend index route.

The user interface lives in the separate Node.js frontend server; this backend
only exposes the REST API, WebSocket monitoring endpoint, and health check.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

router = APIRouter()


@router.get("/", response_model=None)
def api_index() -> dict[str, Any]:
    return {
        "name": "Lab Management API",
        "version": "1.0.0",
        "docs": "/docs",
        "openapi": "/openapi.json",
        "health": "/health",
    }
