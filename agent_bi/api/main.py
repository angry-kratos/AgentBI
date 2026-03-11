"""FastAPI application assembly for AgentBI."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agent_bi.api.models.database import create_tables
from agent_bi.api.routes.analytics import router as analytics_router
from agent_bi.api.routes.diagnostics import router as diagnostics_router
from agent_bi.api.routes.ingest import router as ingest_router
from agent_bi.api.routes.onboard import router as onboard_router
from agent_bi.api.routes.safety import router as safety_router
from agent_bi.api.routes.sessions import router as sessions_router
from agent_bi.api.routes.spa import router as spa_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: create DB tables. Shutdown: cleanup."""
    create_tables()
    yield


app = FastAPI(
    title="AgentBI - Agent Observability Platform",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(onboard_router)
app.include_router(ingest_router)
app.include_router(sessions_router)
app.include_router(analytics_router)
app.include_router(safety_router)
app.include_router(diagnostics_router)
app.include_router(spa_router)
