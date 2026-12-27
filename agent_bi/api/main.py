"""FastAPI application assembly for AgentBI."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from agent_bi.api.models.database import create_tables
from agent_bi.api.routes.analytics import router as analytics_router
from agent_bi.api.routes.diagnostics import router as diagnostics_router
from agent_bi.api.routes.ingest import router as ingest_router
from agent_bi.api.routes.onboard import router as onboard_router
from agent_bi.api.routes.safety import router as safety_router
from agent_bi.api.routes.sessions import router as sessions_router
from agent_bi.api.routes.spa import router as spa_router
from agent_bi.core.config import Config


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: create DB tables. Shutdown: cleanup."""
    create_tables()
    yield


app = FastAPI(
    title="AgentBI",
    version="0.1.0a1",
    lifespan=lifespan,
)

# The API has no login and returns stored prompts, so only pages served from this
# machine (such as the Vite dev server) may call it from a browser.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
)

dashboard_dir = Config.dashboard_dir()
assets_dir = dashboard_dir / "assets"
if assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")
public_vite_icon = dashboard_dir / "vite.svg"
if public_vite_icon.exists():
    app.mount("/vite.svg", StaticFiles(directory=str(dashboard_dir)), name="dashboard-public")

app.include_router(onboard_router)
app.include_router(ingest_router)
app.include_router(sessions_router)
app.include_router(analytics_router)
app.include_router(safety_router)
app.include_router(diagnostics_router)
app.include_router(spa_router)
