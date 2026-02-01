"""WebSocket endpoints for real-time progress updates."""
import asyncio
import json
from typing import Dict, Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections for progress updates."""

    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, channel: str = "progress"):
        """Accept a new WebSocket connection."""
        await websocket.accept()
        if channel not in self.active_connections:
            self.active_connections[channel] = set()
        self.active_connections[channel].add(websocket)

    def disconnect(self, websocket: WebSocket, channel: str = "progress"):
        """Remove a WebSocket connection."""
        if channel in self.active_connections:
            self.active_connections[channel].discard(websocket)

    async def broadcast(self, message: dict, channel: str = "progress"):
        """Broadcast a message to all connections in a channel."""
        if channel in self.active_connections:
            disconnected = set()
            for connection in self.active_connections[channel]:
                try:
                    await connection.send_json(message)
                except Exception:
                    disconnected.add(connection)

            # Clean up disconnected clients
            self.active_connections[channel] -= disconnected

    async def send_progress(
        self,
        paper_id: int,
        status: str,
        message: str,
        progress: float = 0,
        details: dict = None
    ):
        """Send a progress update for a paper."""
        await self.broadcast({
            "type": "progress",
            "paper_id": paper_id,
            "status": status,
            "message": message,
            "progress": progress,
            "details": details or {}
        })

    async def send_error(self, paper_id: int, error: str):
        """Send an error message for a paper."""
        await self.broadcast({
            "type": "error",
            "paper_id": paper_id,
            "error": error
        })

    async def send_complete(self, paper_id: int, result: dict = None):
        """Send a completion message for a paper."""
        await self.broadcast({
            "type": "complete",
            "paper_id": paper_id,
            "result": result or {}
        })


# Global connection manager
manager = ConnectionManager()


@router.websocket("/progress")
async def websocket_progress(websocket: WebSocket):
    """WebSocket endpoint for progress updates."""
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive and handle any incoming messages
            try:
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=30.0
                )
                # Handle ping/pong or other client messages
                if data == "ping":
                    await websocket.send_text("pong")
            except asyncio.TimeoutError:
                # Send heartbeat
                try:
                    await websocket.send_json({"type": "heartbeat"})
                except Exception:
                    break
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)


@router.websocket("/paper/{paper_id}")
async def websocket_paper(websocket: WebSocket, paper_id: int):
    """WebSocket endpoint for specific paper updates."""
    channel = f"paper_{paper_id}"
    await manager.connect(websocket, channel)
    try:
        while True:
            try:
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=30.0
                )
                if data == "ping":
                    await websocket.send_text("pong")
            except asyncio.TimeoutError:
                try:
                    await websocket.send_json({"type": "heartbeat"})
                except Exception:
                    break
    except WebSocketDisconnect:
        manager.disconnect(websocket, channel)
    except Exception:
        manager.disconnect(websocket, channel)


def get_manager() -> ConnectionManager:
    """Get the global connection manager."""
    return manager
