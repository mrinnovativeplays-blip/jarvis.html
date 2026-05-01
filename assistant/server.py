"""FastAPI server for the desktop assistant."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from assistant.core.engine import AssistantEngine

# Global engine instance
engine: AssistantEngine | None = None


def get_engine() -> AssistantEngine:
    global engine
    if engine is None:
        engine = AssistantEngine()
    return engine


class CommandRequest(BaseModel):
    command: str


class ConfirmationRequest(BaseModel):
    confirmation_id: str
    action: str  # "confirm" or "deny"


class RoutineRequest(BaseModel):
    name: str
    steps: list[str] | None = None
    schedule: str | None = None


class ProtectPathRequest(BaseModel):
    path: str


def create_app() -> FastAPI:
    app = FastAPI(
        title="Desktop Assistant",
        description="Personal AI Desktop Assistant API",
        version="1.0.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Serve static frontend files
    frontend_dir = Path(__file__).parent.parent / "frontend"
    if frontend_dir.exists():
        app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

    # ---- API Routes ----

    @app.get("/")
    async def root() -> HTMLResponse:
        """Serve the frontend."""
        index_path = Path(__file__).parent.parent / "frontend" / "index.html"
        if index_path.exists():
            return HTMLResponse(content=index_path.read_text())
        return HTMLResponse(content="<h1>Desktop Assistant API</h1><p>Frontend not found.</p>")

    @app.get("/api/status")
    async def status() -> dict[str, Any]:
        """Get assistant status."""
        return {"status": "running", **get_engine().get_status()}

    @app.post("/api/command")
    async def run_command(req: CommandRequest) -> dict[str, Any]:
        """Execute a text command."""
        result = get_engine().process_command_text(req.command)
        return result

    @app.post("/api/confirm")
    async def confirm(req: ConfirmationRequest) -> dict[str, Any]:
        """Confirm or deny a pending action."""
        eng = get_engine()
        if req.action == "confirm":
            return eng.confirm_action(req.confirmation_id)
        return eng.deny_action(req.confirmation_id)

    @app.get("/api/help")
    async def help_info() -> dict[str, Any]:
        """Get help information."""
        return get_engine()._get_help()

    @app.get("/api/history")
    async def history(limit: int = 50, module: str | None = None) -> dict[str, Any]:
        """Get action history."""
        entries = get_engine().logger.get_history(limit=limit, module=module)
        return {"success": True, "data": {"history": entries}}

    @app.get("/api/suggestions")
    async def suggestions(q: str = "") -> dict[str, Any]:
        """Get command suggestions."""
        results = get_engine().parser.get_suggestions(q)
        return {"suggestions": results}

    # ---- Routine endpoints ----

    @app.get("/api/routines")
    async def list_routines() -> dict[str, Any]:
        """List all routines."""
        return get_engine().routines.list_routines()

    @app.post("/api/routines")
    async def save_routine(req: RoutineRequest) -> dict[str, Any]:
        """Save a new routine."""
        return get_engine().routines.save_routine(req.name, req.steps)

    @app.post("/api/routines/{name}/run")
    async def run_routine(name: str) -> dict[str, Any]:
        """Run a routine."""
        return get_engine().routines.run_routine(name)

    @app.delete("/api/routines/{name}")
    async def delete_routine(name: str) -> dict[str, Any]:
        """Delete a routine."""
        return get_engine().routines.delete_routine(name)

    @app.post("/api/routines/{name}/schedule")
    async def schedule_routine(name: str, req: RoutineRequest) -> dict[str, Any]:
        """Schedule a routine."""
        return get_engine().routines.schedule_routine(name, req.schedule or "")

    # ---- Safety endpoints ----

    @app.get("/api/safety/protected")
    async def protected_paths() -> dict[str, Any]:
        """Get protected paths."""
        paths = get_engine().safety.get_protected_paths()
        return {"paths": paths}

    @app.post("/api/safety/protect")
    async def protect_path(req: ProtectPathRequest) -> dict[str, Any]:
        """Add a protected path."""
        get_engine().safety.add_protected_path(req.path)
        return {"success": True, "message": f"Protected: {req.path}"}

    @app.post("/api/safety/unprotect")
    async def unprotect_path(req: ProtectPathRequest) -> dict[str, Any]:
        """Remove a protected path."""
        get_engine().safety.remove_protected_path(req.path)
        return {"success": True, "message": f"Unprotected: {req.path}"}

    @app.get("/api/safety/pending")
    async def pending_confirmations() -> dict[str, Any]:
        """Get pending confirmations."""
        return {"confirmations": get_engine().safety.get_pending_confirmations()}

    # ---- Plugin endpoints ----

    @app.get("/api/plugins")
    async def list_plugins() -> dict[str, Any]:
        """List loaded plugins."""
        return {"plugins": get_engine().plugins.list_plugins()}

    @app.post("/api/plugins/reload")
    async def reload_plugins() -> dict[str, Any]:
        """Reload plugins."""
        return get_engine().plugins.reload_plugins()

    # ---- System info endpoints ----

    @app.get("/api/system/info")
    async def system_info() -> dict[str, Any]:
        """Get system information."""
        return get_engine().pc_control.system_info()

    @app.get("/api/system/processes")
    async def processes() -> dict[str, Any]:
        """Get running processes."""
        return get_engine().pc_control.list_processes()

    @app.get("/api/system/battery")
    async def battery() -> dict[str, Any]:
        """Get battery status."""
        return get_engine().pc_control.battery_status()

    @app.get("/api/system/memory")
    async def memory() -> dict[str, Any]:
        """Get memory info."""
        return get_engine().pc_control.memory_info()

    @app.get("/api/system/disk")
    async def disk() -> dict[str, Any]:
        """Get disk info."""
        return get_engine().pc_control.disk_info()

    # ---- Habits/patterns ----

    @app.get("/api/habits")
    async def detect_habits() -> dict[str, Any]:
        """Detect usage patterns."""
        patterns = get_engine().routines.detect_habits()
        log_patterns = get_engine().logger.get_action_patterns()
        return {"habits": patterns, "log_patterns": log_patterns}

    # ---- WebSocket for real-time interaction ----

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        await websocket.accept()
        eng = get_engine()
        try:
            while True:
                data = await websocket.receive_text()
                try:
                    msg = json.loads(data)
                    msg_type = msg.get("type", "command")
                    if msg_type == "command":
                        result = eng.process_command_text(msg.get("text", ""))
                        await websocket.send_json(result)
                    elif msg_type == "confirm":
                        result = eng.confirm_action(msg.get("confirmation_id", ""))
                        await websocket.send_json(result)
                    elif msg_type == "deny":
                        result = eng.deny_action(msg.get("confirmation_id", ""))
                        await websocket.send_json(result)
                    elif msg_type == "status":
                        await websocket.send_json({"type": "status", **eng.get_status()})
                    elif msg_type == "suggestions":
                        suggestions = eng.parser.get_suggestions(msg.get("text", ""))
                        await websocket.send_json({"type": "suggestions", "suggestions": suggestions})
                    else:
                        await websocket.send_json({"error": f"Unknown message type: {msg_type}"})
                except json.JSONDecodeError:
                    # Plain text command
                    result = eng.process_command_text(data)
                    await websocket.send_json(result)
        except WebSocketDisconnect:
            pass

    @app.get("/favicon.ico")
    async def favicon() -> FileResponse:
        fav = Path(__file__).parent.parent / "frontend" / "favicon.ico"
        if fav.exists():
            return FileResponse(str(fav))
        return FileResponse(str(Path(__file__).parent.parent / "frontend" / "favicon.svg"))

    return app
