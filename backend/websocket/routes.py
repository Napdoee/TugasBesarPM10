"""WebSocket endpoint for admin-only real-time monitoring."""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.dependencies import get_auth_service, get_connection_manager

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    token = websocket.query_params.get("token", "")
    try:
        user = get_auth_service().authenticate(token)
    except Exception:
        await websocket.accept()
        await websocket.close(code=4401)
        return
    if user.get("role") != "admin":
        await websocket.accept()
        await websocket.close(code=4403)
        return

    manager = get_connection_manager()
    await manager.connect(websocket)
    try:
        while True:
            message = await websocket.receive_json()
            if isinstance(message, dict) and message.get("type") == "ping":
                await manager.send_pong(websocket)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        await manager.disconnect(websocket)
