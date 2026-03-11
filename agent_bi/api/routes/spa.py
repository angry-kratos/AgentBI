"""Static frontend and SPA fallback routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from agent_bi.core.config import Config

router = APIRouter()

dashboard_dir = Config.dashboard_dir()
assets_dir = dashboard_dir / "assets"
if assets_dir.exists():
    router.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")


@router.get("/")
async def serve_dashboard():
    index = dashboard_dir / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return JSONResponse({"message": "AgentBI API is running. Dashboard not found."})


@router.get("/{full_path:path}")
async def serve_spa(full_path: str):
    if full_path.startswith("v1/") or full_path.startswith("assets/"):
        raise HTTPException(404, "Not found")

    index = dashboard_dir / "index.html"
    if index.exists():
        return FileResponse(str(index))
    raise HTTPException(404, "Dashboard not found")
