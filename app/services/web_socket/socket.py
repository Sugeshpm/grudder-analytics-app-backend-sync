"""WebSocket service for broadcasting messages to connected clients."""

from fastapi import WebSocket, WebSocketDisconnect
from app.config.logger import custom_logger
import asyncio

logger = custom_logger()
connections = set()
async def event_broadcast_websocket(websocket: WebSocket, message: str) -> None:
    """Sends a message to a WebSocket connection and handles disconnections."""
    try:
        await websocket.send_text(message)
    except WebSocketDisconnect:
        connections.discard(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")

async def websocket_listener(websocket: WebSocket):
    """Handles WebSocket connections."""
    await websocket.accept()
    connections.add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        connections.discard(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")