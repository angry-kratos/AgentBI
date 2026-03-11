from __future__ import annotations

import json
from datetime import datetime

from sqlmodel import select

from agent_bi.api.models.database import (
    AgentKPIRecord,
    MetricPointRecord,
    MetricRollupHourRecord,
    MetricRollupMinuteRecord,
    ModelKPIRecord,
    SessionKPIRecord,
    SessionRecord,
    SpanRecord,
)
from agent_bi.core.models import MetricData, SpanData
from agent_bi.telemetry.core.semconv import MetricNames


def _bucket_minute(dt: datetime) -> datetime:
    return dt.replace(second=0, microsecond=0)


def _bucket_hour(dt: datetime) -> datetime:
    return dt.replace(minute=0, second=0, microsecond=0)


def _json_dimensions(attributes: dict) -> str:
    return json.dumps(attributes, default=str, sort_keys=True)


def _upsert_rollup(db, model_cls, *, bucket_start: datetime, project_id: str | None, session_id: str | None, metric_name: str, attributes: dict, value: float) -> None:
    dimensions_json = _json_dimensions(attributes)
    record = db.exec(
        select(model_cls).where(
            model_cls.bucket_start == bucket_start,
            model_cls.project_id == project_id,
            model_cls.session_id == session_id,
            model_cls.metric_name == metric_name,
            model_cls.dimensions_json == dimensions_json,
        )
    ).first()
    if not record:
        record = model_cls(
            bucket_start=bucket_start,
            project_id=project_id,
            session_id=session_id,
            metric_name=metric_name,
            dimensions_json=dimensions_json,
        )
    record.point_count += 1
    record.value_sum += float(value)
    record.value_min = float(value) if record.value_min is None else min(record.value_min, float(value))
    record.value_max = float(value) if record.value_max is None else max(record.value_max, float(value))
    db.add(record)


def record_metric_point(db, metric: MetricData) -> bool:
    existing = db.exec(select(MetricPointRecord).where(MetricPointRecord.metric_id == metric.metric_id)).first()
    if existing:
        return False

    record = MetricPointRecord(
        metric_id=metric.metric_id,
        session_id=metric.session_id,
        project_id=metric.project_id,
        metric_name=metric.name,
        metric_type=metric.metric_type,
        unit=metric.unit,
        value=metric.value,
        timestamp=metric.timestamp,
        attributes_json=json.dumps(metric.attributes, default=str),
    )
    db.add(record)
    _upsert_rollup(
        db,
        MetricRollupMinuteRecord,
        bucket_start=_bucket_minute(metric.timestamp),
        project_id=metric.project_id,
        session_id=metric.session_id,
        metric_name=metric.name,
        attributes=metric.attributes,
        value=metric.value,
    )
    _upsert_rollup(
        db,
        MetricRollupHourRecord,
        bucket_start=_bucket_hour(metric.timestamp),
        project_id=metric.project_id,
        session_id=metric.session_id,
        metric_name=metric.name,
        attributes=metric.attributes,
        value=metric.value,
    )
    return True


def derive_metrics_from_span(span: SpanData) -> list[MetricData]:
    attrs = span.attributes or {}
    timestamp = span.end_time or span.start_time
    metrics: list[MetricData] = []

    if span.span_type == "AGENT_STEP":
        metrics.append(
            MetricData(
                session_id=span.session_id,
                project_id=span.project_id,
                name=MetricNames.AGENT_RUNS,
                value=1,
                timestamp=timestamp,
                attributes={"agent_name": attrs.get("agent.name") or attrs.get("agent_name", "unknown")},
            )
        )
    if span.span_type == "WORKFLOW":
        metrics.append(
            MetricData(
                session_id=span.session_id,
                project_id=span.project_id,
                name=MetricNames.WORKFLOW_RUNS,
                value=1,
                timestamp=timestamp,
                attributes={"workflow_name": attrs.get("workflow.name") or attrs.get("workflow_name", "unknown")},
            )
        )
    if span.span_type == "LLM_CALL":
        metrics.append(
            MetricData(
                session_id=span.session_id,
                project_id=span.project_id,
                name=MetricNames.LLM_CALLS,
                value=1,
                timestamp=timestamp,
                attributes={
                    "provider": attrs.get("gen_ai.request.provider") or attrs.get("provider", "unknown"),
                    "model": attrs.get("gen_ai.request.model") or attrs.get("model", "unknown"),
                },
            )
        )
    if span.span_type == "TOOL_CALL":
        metrics.append(
            MetricData(
                session_id=span.session_id,
                project_id=span.project_id,
                name=MetricNames.TOOL_CALLS,
                value=1,
                timestamp=timestamp,
                attributes={"tool_name": attrs.get("tool.name") or attrs.get("tool_name", "unknown")},
            )
        )
    if span.span_type == "ERROR" or attrs.get("status") == "error":
        metrics.append(
            MetricData(
                session_id=span.session_id,
                project_id=span.project_id,
                name=MetricNames.ERRORS,
                value=1,
                timestamp=timestamp,
                attributes={"span_type": span.span_type},
            )
        )
    if span.total_tokens:
        metrics.append(
            MetricData(
                session_id=span.session_id,
                project_id=span.project_id,
                name=MetricNames.TOKEN_USAGE,
                value=float(span.total_tokens),
                metric_type="histogram",
                timestamp=timestamp,
                attributes={
                    "provider": attrs.get("gen_ai.request.provider") or attrs.get("provider", "unknown"),
                    "model": attrs.get("gen_ai.request.model") or attrs.get("model", "unknown"),
                },
            )
        )
    if span.cost_usd:
        metrics.append(
            MetricData(
                session_id=span.session_id,
                project_id=span.project_id,
                name=MetricNames.COST_USAGE,
                value=float(span.cost_usd),
                metric_type="histogram",
                unit="usd",
                timestamp=timestamp,
                attributes={
                    "provider": attrs.get("gen_ai.request.provider") or attrs.get("provider", "unknown"),
                    "model": attrs.get("gen_ai.request.model") or attrs.get("model", "unknown"),
                },
            )
        )
    if span.duration_ms and span.span_type == "TOOL_CALL":
        metrics.append(
            MetricData(
                session_id=span.session_id,
                project_id=span.project_id,
                name=MetricNames.TOOL_DURATION,
                value=float(span.duration_ms),
                metric_type="histogram",
                unit="ms",
                timestamp=timestamp,
                attributes={"tool_name": attrs.get("tool.name") or attrs.get("tool_name", "unknown")},
            )
        )
    return metrics


def refresh_session_kpi(db, session_id: str) -> None:
    session = db.exec(select(SessionRecord).where(SessionRecord.session_id == session_id)).first()
    if not session:
        return
    spans = db.exec(select(SpanRecord).where(SpanRecord.session_id == session_id)).all()
    metric_points = db.exec(select(MetricPointRecord).where(MetricPointRecord.session_id == session_id)).all()
    ttfts = [point.value for point in metric_points if point.metric_name == MetricNames.TTFT]
    generations = [point.value for point in metric_points if point.metric_name == MetricNames.GENERATION_TIME]

    record = db.exec(select(SessionKPIRecord).where(SessionKPIRecord.session_id == session_id)).first()
    if not record:
        record = SessionKPIRecord(session_id=session_id, project_id=session.project_id)
    record.project_id = session.project_id
    record.agent_runs = sum(1 for span in spans if span.span_type == "AGENT_STEP")
    record.workflow_runs = sum(1 for span in spans if span.span_type == "WORKFLOW")
    record.llm_calls = sum(1 for span in spans if span.span_type == "LLM_CALL")
    record.tool_calls = sum(1 for span in spans if span.span_type == "TOOL_CALL")
    record.error_count = sum(1 for span in spans if span.span_type == "ERROR" or span.attrs.get("status") == "error")
    record.total_tokens = sum(span.total_tokens or 0 for span in spans)
    record.total_cost = sum(span.cost_usd or 0.0 for span in spans)
    if ttfts:
        record.avg_ttft_ms = round(sum(ttfts) / len(ttfts), 3)
    if generations:
        record.avg_generation_ms = round(sum(generations) / len(generations), 3)
    if session.start_time and session.end_time:
        record.session_duration_ms = (session.end_time - session.start_time).total_seconds() * 1000.0
    record.updated_at = datetime.utcnow()
    db.add(record)


def refresh_project_kpis(db, project_id: str) -> None:
    spans = db.exec(select(SpanRecord).where(SpanRecord.project_id == project_id)).all()
    metric_points = db.exec(select(MetricPointRecord).where(MetricPointRecord.project_id == project_id)).all()

    agent_groups: dict[str, dict[str, list[float] | float | int]] = {}
    model_groups: dict[tuple[str, str], dict[str, list[float] | float | int]] = {}

    for span in spans:
        attrs = span.attrs
        agent_name = attrs.get("agent.name") or attrs.get("agent_name")
        if agent_name:
            group = agent_groups.setdefault(agent_name, {"runs": 0, "tokens": 0, "cost": 0.0, "latencies": []})
            group["runs"] += 1
            group["tokens"] += span.total_tokens or 0
            group["cost"] += span.cost_usd or 0.0
            if span.duration_ms:
                group["latencies"].append(span.duration_ms)
        if span.span_type == "LLM_CALL":
            provider = attrs.get("gen_ai.request.provider") or attrs.get("provider", "unknown")
            model_name = attrs.get("gen_ai.request.model") or attrs.get("model", "unknown")
            group = model_groups.setdefault((provider, model_name), {"calls": 0, "tokens": 0, "cost": 0.0, "ttft": [], "generation": []})
            group["calls"] += 1
            group["tokens"] += span.total_tokens or 0
            group["cost"] += span.cost_usd or 0.0

    for point in metric_points:
        attrs = point.attrs
        if point.metric_name == MetricNames.TTFT:
            provider = attrs.get("provider", "unknown")
            model_name = attrs.get("model", "unknown")
            group = model_groups.setdefault((provider, model_name), {"calls": 0, "tokens": 0, "cost": 0.0, "ttft": [], "generation": []})
            group["ttft"].append(point.value)
        if point.metric_name == MetricNames.GENERATION_TIME:
            provider = attrs.get("provider", "unknown")
            model_name = attrs.get("model", "unknown")
            group = model_groups.setdefault((provider, model_name), {"calls": 0, "tokens": 0, "cost": 0.0, "ttft": [], "generation": []})
            group["generation"].append(point.value)

    existing_agents = db.exec(select(AgentKPIRecord).where(AgentKPIRecord.project_id == project_id)).all()
    for record in existing_agents:
        db.delete(record)
    for agent_name, group in agent_groups.items():
        db.add(
            AgentKPIRecord(
                project_id=project_id,
                agent_name=agent_name,
                runs=int(group["runs"]),
                total_tokens=int(group["tokens"]),
                total_cost=float(group["cost"]),
                avg_latency_ms=round(sum(group["latencies"]) / len(group["latencies"]), 3) if group["latencies"] else None,
                updated_at=datetime.utcnow(),
            )
        )

    existing_models = db.exec(select(ModelKPIRecord).where(ModelKPIRecord.project_id == project_id)).all()
    for record in existing_models:
        db.delete(record)
    for (provider, model_name), group in model_groups.items():
        db.add(
            ModelKPIRecord(
                project_id=project_id,
                provider=provider,
                model_name=model_name,
                llm_calls=int(group["calls"]),
                total_tokens=int(group["tokens"]),
                total_cost=float(group["cost"]),
                avg_ttft_ms=round(sum(group["ttft"]) / len(group["ttft"]), 3) if group["ttft"] else None,
                avg_generation_ms=round(sum(group["generation"]) / len(group["generation"]), 3) if group["generation"] else None,
                updated_at=datetime.utcnow(),
            )
        )
