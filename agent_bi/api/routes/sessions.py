"""Session read and mutation routes."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from sqlmodel import select

from agent_bi.api.models.contracts import (
    ActionResponse,
    DiagnosisResponse,
    EventListResponse,
    PaginationMeta,
    SessionDetailResponse,
    SessionListResponse,
    SpanListResponse,
)
from agent_bi.api.models.database import DiagnosisReportRecord, EventRecord, ProjectRecord, SessionRecord, SpanRecord, get_session
from agent_bi.api.routes.common import close_stale_sessions, parse_datetime

router = APIRouter()


def _span_label(attrs: dict) -> str | None:
    return (
        attrs.get("agent.name")
        or attrs.get("agent_name")
        or attrs.get("workflow.name")
        or attrs.get("workflow_name")
        or attrs.get("operation.name")
        or attrs.get("operation_name")
        or attrs.get("tool.name")
        or attrs.get("tool_name")
        or attrs.get("function")
    )


def _derive_session_summary(session: SessionRecord, spans: list[SpanRecord], project_name: str | None = None) -> dict:
    primary_label = None
    primary_agent = None
    primary_model = None
    llm_call_count = 0

    for span in spans:
        attrs = span.attrs
        if primary_label is None:
            primary_label = _span_label(attrs)
        if primary_agent is None:
            primary_agent = attrs.get("agent.name") or attrs.get("agent_name")
        if span.span_type == "LLM_CALL":
            llm_call_count += 1
            if primary_model is None:
                primary_model = attrs.get("gen_ai.request.model") or attrs.get("model")

    return {
        "session_id": session.session_id,
        "project_id": session.project_id,
        "project_name": project_name,
        "status": session.status,
        "health_score": session.health_score,
        "tags": session.tags_list,
        "start_time": str(session.start_time) if session.start_time else None,
        "end_time": str(session.end_time) if session.end_time else None,
        "total_tokens": session.total_tokens,
        "total_cost": session.total_cost,
        "span_count": session.span_count,
        "primary_label": primary_label,
        "primary_agent": primary_agent,
        "primary_model": primary_model,
        "llm_call_count": llm_call_count,
        "contains_instrumented_llm": llm_call_count > 0,
    }


@router.get("/v1/sessions", response_model=SessionListResponse)
async def list_sessions(
    project_id: Optional[str] = None,
    status: Optional[str] = None,
    tag: Optional[str] = None,
    agent_name: Optional[str] = None,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    with get_session() as db:
        close_stale_sessions(db)
        stmt = select(SessionRecord).order_by(SessionRecord.start_time.desc())
        if project_id:
            stmt = stmt.where(SessionRecord.project_id == project_id)
        if status:
            stmt = stmt.where(SessionRecord.status == status)

        results = db.exec(stmt).all()
        project_ids = sorted({session.project_id for session in results if session.project_id})
        project_names = {}
        if project_ids:
            projects = db.exec(select(ProjectRecord).where(ProjectRecord.project_id.in_(project_ids))).all()
            project_names = {project.project_id: project.name for project in projects}

        start_bound = parse_datetime(date_from)
        end_bound = parse_datetime(date_to)
        candidate_sessions: list[SessionRecord] = []
        for session in results:
            tags = session.tags_list
            if tag and tag not in tags:
                continue
            if start_bound and session.start_time and session.start_time < start_bound:
                continue
            if end_bound and session.start_time and session.start_time > end_bound:
                continue
            if agent_name or provider or model:
                spans = db.exec(select(SpanRecord).where(SpanRecord.session_id == session.session_id)).all()
                matches = False
                for span in spans:
                    attrs = span.attrs
                    if agent_name and (attrs.get("agent.name") or attrs.get("agent_name")) != agent_name:
                        continue
                    if provider and (attrs.get("gen_ai.request.provider") or attrs.get("provider")) != provider:
                        continue
                    if model and (attrs.get("gen_ai.request.model") or attrs.get("model")) != model:
                        continue
                    matches = True
                    break
                if not matches:
                    continue
            candidate_sessions.append(session)

        candidate_ids = [session.session_id for session in candidate_sessions]
        spans_by_session: dict[str, list[SpanRecord]] = {session_id: [] for session_id in candidate_ids}
        if candidate_ids:
            related_spans = db.exec(select(SpanRecord).where(SpanRecord.session_id.in_(candidate_ids))).all()
            for span in related_spans:
                spans_by_session.setdefault(span.session_id, []).append(span)

        sessions = [
            _derive_session_summary(
                session,
                spans_by_session.get(session.session_id, []),
                project_name=project_names.get(session.project_id),
            )
            for session in candidate_sessions
        ]

        total = len(sessions)
        return {
            "sessions": sessions[offset : offset + limit],
            "pagination": PaginationMeta(total=total, limit=limit, offset=offset),
        }


@router.get("/v1/sessions/{session_id}", response_model=SessionDetailResponse)
async def get_session_detail(session_id: str):
    with get_session() as db:
        close_stale_sessions(db)
        session = db.exec(select(SessionRecord).where(SessionRecord.session_id == session_id)).first()
        if not session:
            raise HTTPException(404, "Session not found")
        spans = db.exec(select(SpanRecord).where(SpanRecord.session_id == session_id).order_by(SpanRecord.start_time)).all()
        project = db.exec(select(ProjectRecord).where(ProjectRecord.project_id == session.project_id)).first()
        summary = _derive_session_summary(session, spans, project_name=project.name if project else None)

        return {
            **summary,
            "organization_id": session.organization_id,
            "dag_snapshot": json.loads(session.dag_snapshot) if session.dag_snapshot else None,
        }


@router.get("/v1/sessions/{session_id}/spans", response_model=SpanListResponse)
async def get_session_spans(
    session_id: str,
    span_type: Optional[str] = None,
    agent_name: Optional[str] = None,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    limit: int = Query(500, ge=1, le=5000),
    offset: int = Query(0, ge=0),
):
    with get_session() as db:
        spans = db.exec(
            select(SpanRecord).where(SpanRecord.session_id == session_id).order_by(SpanRecord.start_time)
        ).all()
        filtered = []
        for span in spans:
            attrs = span.attrs
            if span_type and span.span_type != span_type:
                continue
            if agent_name and (attrs.get("agent.name") or attrs.get("agent_name")) != agent_name:
                continue
            if provider and (attrs.get("gen_ai.request.provider") or attrs.get("provider")) != provider:
                continue
            if model and (attrs.get("gen_ai.request.model") or attrs.get("model")) != model:
                continue
            filtered.append(span)
        return {
            "spans": [
                {
                    "span_id": span.span_id,
                    "parent_span_id": span.parent_span_id,
                    "span_type": span.span_type,
                    "start_time": str(span.start_time) if span.start_time else None,
                    "end_time": str(span.end_time) if span.end_time else None,
                    "duration_ms": span.duration_ms,
                    "attributes": span.attrs,
                    "prompt_tokens": span.prompt_tokens,
                    "completion_tokens": span.completion_tokens,
                    "total_tokens": span.total_tokens,
                    "cost_usd": span.cost_usd,
                }
                for span in filtered[offset : offset + limit]
            ],
            "pagination": PaginationMeta(total=len(filtered), limit=limit, offset=offset),
        }


@router.get("/v1/sessions/{session_id}/events", response_model=EventListResponse)
async def get_session_events(
    session_id: str,
    span_id: Optional[str] = None,
    event_type: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    limit: int = Query(200, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    with get_session() as db:
        close_stale_sessions(db)
        stmt = select(EventRecord).where(EventRecord.session_id == session_id)
        if span_id:
            stmt = stmt.where(EventRecord.span_id == span_id)
        if event_type:
            stmt = stmt.where(EventRecord.event_type == event_type)
        stmt = stmt.order_by(EventRecord.timestamp)
        events = db.exec(stmt).all()
        start_bound = parse_datetime(date_from)
        end_bound = parse_datetime(date_to)
        filtered = []
        for event in events:
            if start_bound and event.timestamp and event.timestamp < start_bound:
                continue
            if end_bound and event.timestamp and event.timestamp > end_bound:
                continue
            filtered.append(event)

        return {
            "events": [
                {
                    "event_id": event.event_id,
                    "span_id": event.span_id,
                    "event_type": event.event_type,
                    "timestamp": str(event.timestamp) if event.timestamp else None,
                    "data": json.loads(event.data) if event.data else {},
                }
                for event in filtered[offset : offset + limit]
            ],
            "pagination": PaginationMeta(total=len(filtered), limit=limit, offset=offset),
        }


@router.get("/v1/spans/{span_id}/events", response_model=EventListResponse)
async def get_span_events(
    span_id: str,
    event_type: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    limit: int = Query(200, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):
    with get_session() as db:
        stmt = select(EventRecord).where(EventRecord.span_id == span_id)
        if event_type:
            stmt = stmt.where(EventRecord.event_type == event_type)
        stmt = stmt.order_by(EventRecord.timestamp)
        events = db.exec(stmt).all()
        start_bound = parse_datetime(date_from)
        end_bound = parse_datetime(date_to)
        filtered = []
        for event in events:
            if start_bound and event.timestamp and event.timestamp < start_bound:
                continue
            if end_bound and event.timestamp and event.timestamp > end_bound:
                continue
            filtered.append(event)
        return {
            "events": [
                {
                    "event_id": event.event_id,
                    "span_id": event.span_id,
                    "event_type": event.event_type,
                    "timestamp": str(event.timestamp) if event.timestamp else None,
                    "data": json.loads(event.data) if event.data else {},
                }
                for event in filtered[offset : offset + limit]
            ],
            "pagination": PaginationMeta(total=len(filtered), limit=limit, offset=offset),
        }


@router.get("/v1/sessions/{session_id}/diagnosis", response_model=DiagnosisResponse)
async def get_session_diagnosis(session_id: str):
    with get_session() as db:
        close_stale_sessions(db)
        report = db.exec(
            select(DiagnosisReportRecord)
            .where(DiagnosisReportRecord.session_id == session_id)
            .order_by(DiagnosisReportRecord.created_at.desc())
        ).first()

        if not report:
            return {"findings": [], "health_score": None}

        return {
            "findings": json.loads(report.findings) if report.findings else [],
            "health_score": report.health_score,
            "created_at": str(report.created_at),
        }


@router.post("/v1/sessions/{session_id}/diagnose", response_model=ActionResponse)
async def trigger_diagnosis(session_id: str):
    from agent_bi.api.services.detector_hits import replace_detector_hits
    from agent_bi.intelligence.detectors.core_rules import run_all_detectors
    from agent_bi.intelligence.graph_builder import GraphBuilder

    with get_session() as db:
        session = db.exec(select(SessionRecord).where(SessionRecord.session_id == session_id)).first()
        if not session:
            raise HTTPException(404, "Session not found")

        spans = db.exec(select(SpanRecord).where(SpanRecord.session_id == session_id)).all()
        span_dicts = [
            {
                "span_id": span.span_id,
                "parent_span_id": span.parent_span_id,
                "span_type": span.span_type,
                "start_time": str(span.start_time),
                "end_time": str(span.end_time) if span.end_time else None,
                "attributes": span.attrs,
            }
            for span in spans
        ]
        dag = GraphBuilder.build(span_dicts)
        session.dag_snapshot = json.dumps(dag)

        findings, health_score = run_all_detectors(span_dicts, dag)
        report = DiagnosisReportRecord(
            session_id=session_id,
            findings=json.dumps(findings),
            health_score=health_score,
        )
        db.add(report)
        replace_detector_hits(db, session_id=session_id, project_id=session.project_id, findings=findings)

        session.health_score = health_score
        tags = session.tags_list
        if findings and "Anomaly_Detected" not in tags:
            tags.append("Anomaly_Detected")
            for finding in findings:
                flag = f"Flagged_{finding['detector']}"
                if flag not in tags:
                    tags.append(flag)
            session.tags_list = tags

        db.commit()

    return {"status": "accepted", "message": "Diagnosis job queued."}


@router.post("/v1/sessions/{session_id}/end", response_model=ActionResponse)
async def end_session(session_id: str):
    with get_session() as db:
        session = db.exec(select(SessionRecord).where(SessionRecord.session_id == session_id)).first()
        if not session:
            raise HTTPException(404, "Session not found")
        session.status = "completed"
        session.end_time = datetime.utcnow()
        db.commit()
    return {"status": "ok"}
