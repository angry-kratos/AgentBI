"""Project onboarding and registration routes."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException
from sqlmodel import select

from agent_bi.api.models.contracts import ProjectDetailResponse, ProjectListResponse
from agent_bi.api.models.database import ProjectFileRecord, ProjectRecord, get_session
from agent_bi.api.routes.common import close_stale_sessions

router = APIRouter()


@router.post("/v1/onboard")
async def onboard_project(request: dict):
    """Scan, analyze, and generate a connector for a project."""
    project_path = request.get("project_path", "")
    framework_override = request.get("framework_override")
    llm_provider_override = request.get("llm_provider_override")

    if not project_path or not Path(project_path).is_dir():
        raise HTTPException(400, f"Invalid project path: {project_path}")

    from agent_bi.onboard.analyzer import analyze_project
    from agent_bi.onboard.connector_gen import generate_connector
    from agent_bi.onboard.scanner import scan_project

    resolved_path = str(Path(project_path).resolve())
    previous_hashes: dict[str, str] = {}
    existing_project = None
    with get_session() as db:
        existing_project = db.exec(select(ProjectRecord).where(ProjectRecord.path == resolved_path)).first()
        if existing_project:
            files = db.exec(select(ProjectFileRecord).where(ProjectFileRecord.project_id == existing_project.project_id)).all()
            previous_hashes = {record.relative_path: record.file_hash or "" for record in files}

    scan_result = scan_project(project_path, previous_hashes=previous_hashes)

    if framework_override:
        from agent_bi.core.models import ProjectAnalysis

        analysis = ProjectAnalysis(
            framework=framework_override,
            framework_confidence=1.0,
            llm_provider=llm_provider_override or "unknown",
            summary=f"Manual override: framework={framework_override}",
        )
    else:
        analysis = analyze_project(scan_result)

    try:
        connector_path, connector_code, connector_validation = generate_connector(project_path, analysis)
    except ValueError as exc:
        raise HTTPException(500, f"Connector generation failed validation: {exc}") from exc

    project_id = existing_project.project_id if existing_project else str(uuid.uuid4())
    project_name = Path(project_path).name

    with get_session() as db:
        record = existing_project or ProjectRecord(
            project_id=project_id,
            name=project_name,
            path=project_path,
            created_at=datetime.utcnow(),
        )
        record.name = project_name
        record.path = project_path
        record.framework = analysis.framework
        record.llm_provider = analysis.llm_provider
        record.agents_json = json.dumps([a.model_dump() for a in analysis.agents], default=str)
        record.tools_json = json.dumps(analysis.tools)
        record.entry_point = analysis.entry_point
        record.communication_pattern = analysis.communication_pattern
        record.connector_path = connector_path
        record.analysis_summary = analysis.summary
        record.last_scanned_at = datetime.utcnow()
        db.add(record)
        existing_files = db.exec(select(ProjectFileRecord).where(ProjectFileRecord.project_id == project_id)).all()
        for file_record in existing_files:
            db.delete(file_record)
        for file_info in scan_result.files:
            db.add(
                ProjectFileRecord(
                    project_id=project_id,
                    file_path=file_info.path,
                    relative_path=file_info.relative_path,
                    role=file_info.role,
                    file_hash=file_info.file_hash,
                    size_bytes=file_info.size_bytes,
                    imports_json=json.dumps(file_info.imports),
                    classes_json=json.dumps(file_info.classes),
                )
            )
        db.commit()

    return {
        "status": "success",
        "project_id": project_id,
        "project_name": project_name,
        "analysis": analysis.model_dump(),
        "connector_path": connector_path,
        "connector_preview": "\n".join(connector_code.split("\n")[:50]),
        "connector_validation": connector_validation,
        "scan_summary": {
            "total_files": scan_result.total_files,
            "changed_files": scan_result.changed_files,
            "unchanged_files": scan_result.unchanged_files,
        },
    }


@router.post("/v1/projects/register")
async def register_project(request: dict):
    """Register a project directly for package-based tracing."""
    project_name = (request.get("name") or "").strip()
    project_path = request.get("path") or ""

    if not project_name:
        raise HTTPException(400, "Project name is required")

    resolved_path = str(Path(project_path or ".").resolve())
    framework = request.get("framework") or "pypi_sdk"
    llm_provider = request.get("llm_provider") or "self_hosted"

    with get_session() as db:
        record = db.exec(select(ProjectRecord).where(ProjectRecord.path == resolved_path)).first()
        created = False

        if not record:
            record = ProjectRecord(
                project_id=str(uuid.uuid4()),
                name=project_name,
                path=resolved_path,
                created_at=datetime.utcnow(),
            )
            created = True

        record.name = project_name
        record.path = resolved_path
        record.framework = framework
        record.llm_provider = llm_provider
        record.connector_path = None
        record.entry_point = request.get("entry_point")
        record.communication_pattern = request.get("communication_pattern")
        record.analysis_summary = request.get("analysis_summary") or "Registered via package setup."
        record.last_scanned_at = datetime.utcnow()

        db.add(record)
        db.commit()
        db.refresh(record)

    return {
        "status": "success",
        "project_id": record.project_id,
        "project_name": record.name,
        "created": created,
    }


@router.get("/v1/projects", response_model=ProjectListResponse)
async def list_projects():
    with get_session() as db:
        close_stale_sessions(db)
        results = db.exec(select(ProjectRecord).order_by(ProjectRecord.created_at.desc())).all()
        return {
            "projects": [
                {
                    "project_id": p.project_id,
                    "name": p.name,
                    "path": p.path,
                    "framework": p.framework,
                    "llm_provider": p.llm_provider,
                    "agents": p.agents,
                    "connector_path": p.connector_path,
                    "created_at": str(p.created_at),
                }
                for p in results
            ]
        }


@router.get("/v1/projects/{project_id}", response_model=ProjectDetailResponse)
async def get_project(project_id: str):
    with get_session() as db:
        close_stale_sessions(db)
        project = db.exec(select(ProjectRecord).where(ProjectRecord.project_id == project_id)).first()
        if not project:
            raise HTTPException(404, "Project not found")
        return {
            "project_id": project.project_id,
            "name": project.name,
            "path": project.path,
            "framework": project.framework,
            "llm_provider": project.llm_provider,
            "agents": project.agents,
            "tools": project.tools,
            "entry_point": project.entry_point,
            "communication_pattern": project.communication_pattern,
            "connector_path": project.connector_path,
            "analysis_summary": project.analysis_summary,
            "created_at": str(project.created_at),
            "last_scanned_at": str(project.last_scanned_at),
        }
