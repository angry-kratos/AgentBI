"""Analytics routes backed by raw spans for now."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Query
from sqlmodel import select

from agent_bi.api.models.contracts import (
    AgentScorecardResponse,
    AnalyticsResponse,
    ModelScorecardResponse,
    OverviewKPIResponse,
    StatsResponse,
    TTFTAnalyticsResponse,
)
from agent_bi.api.models.database import (
    AgentKPIRecord,
    MetricRollupHourRecord,
    MetricRollupMinuteRecord,
    ModelKPIRecord,
    ProjectRecord,
    SessionKPIRecord,
    SessionRecord,
    SpanRecord,
    get_session,
)
from agent_bi.api.routes.common import close_stale_sessions
from agent_bi.telemetry.core.semconv import MetricNames

router = APIRouter()


@router.get("/v1/kpis/overview", response_model=OverviewKPIResponse)
async def get_overview_kpis(project_id: Optional[str] = None):
    with get_session() as db:
        close_stale_sessions(db)
        session_stmt = select(SessionRecord)
        kpi_stmt = select(SessionKPIRecord)
        agent_stmt = select(AgentKPIRecord)
        model_stmt = select(ModelKPIRecord)
        project_stmt = select(ProjectRecord)
        if project_id:
            session_stmt = session_stmt.where(SessionRecord.project_id == project_id)
            kpi_stmt = kpi_stmt.where(SessionKPIRecord.project_id == project_id)
            agent_stmt = agent_stmt.where(AgentKPIRecord.project_id == project_id)
            model_stmt = model_stmt.where(ModelKPIRecord.project_id == project_id)
            project_stmt = project_stmt.where(ProjectRecord.project_id == project_id)

        sessions = db.exec(session_stmt).all()
        session_kpis = db.exec(kpi_stmt).all()
        agent_kpis = db.exec(agent_stmt).all()
        model_kpis = db.exec(model_stmt).all()
        projects = db.exec(project_stmt).all()

        scores = [session.health_score for session in sessions if session.health_score is not None]
        avg_health = round(sum(scores) / len(scores), 2) if scores else None
        ttfts = [record.avg_ttft_ms for record in session_kpis if record.avg_ttft_ms is not None]
        durations = [record.session_duration_ms for record in session_kpis if record.session_duration_ms is not None]
        anomaly_sessions = sum(1 for session in sessions if "Anomaly_Detected" in session.tags_list)

        return {
            "total_sessions": len(sessions),
            "total_projects": len(projects),
            "total_tokens": sum(record.total_tokens for record in session_kpis),
            "total_cost": round(sum(record.total_cost for record in session_kpis), 4),
            "avg_health_score": avg_health,
            "avg_session_duration_ms": round(sum(durations) / len(durations), 2) if durations else 0.0,
            "avg_ttft_ms": round(sum(ttfts) / len(ttfts), 2) if ttfts else None,
            "anomaly_rate": round((anomaly_sessions / len(sessions)) * 100, 2) if sessions else 0.0,
            "active_agents": len(agent_kpis),
            "active_models": len(model_kpis),
        }


@router.get("/v1/analytics/ttft", response_model=TTFTAnalyticsResponse)
async def get_ttft_analytics(project_id: Optional[str] = None):
    with get_session() as db:
        close_stale_sessions(db)
        model_stmt = select(ModelKPIRecord)
        if project_id:
            model_stmt = model_stmt.where(ModelKPIRecord.project_id == project_id)
        models = db.exec(model_stmt).all()

        rollup_stmt = select(MetricRollupMinuteRecord).where(MetricRollupMinuteRecord.metric_name == MetricNames.TTFT)
        if project_id:
            rollup_stmt = rollup_stmt.where(MetricRollupMinuteRecord.project_id == project_id)
        rollups = db.exec(rollup_stmt.order_by(MetricRollupMinuteRecord.bucket_start)).all()

        distribution = [
            {
                "time": record.bucket_start.strftime("%H:%M"),
                "avg_ttft_ms": round(record.value_sum / record.point_count, 2) if record.point_count else 0.0,
                "count": record.point_count,
            }
            for record in rollups[-24:]
        ]
        leaderboard = [
            {
                "provider": record.provider,
                "model": record.model_name,
                "avg_ttft_ms": record.avg_ttft_ms or 0.0,
                "avg_generation_ms": record.avg_generation_ms or 0.0,
                "llm_calls": record.llm_calls,
            }
            for record in sorted(models, key=lambda item: (item.avg_ttft_ms or 0.0))
        ]
        ttfts = [record.avg_ttft_ms for record in models if record.avg_ttft_ms is not None]
        summary = {
            "avg_ttft_ms": round(sum(ttfts) / len(ttfts), 2) if ttfts else None,
            "best_ttft_ms": min(ttfts) if ttfts else None,
            "worst_ttft_ms": max(ttfts) if ttfts else None,
            "tracked_models": len(models),
        }
        return {"summary": summary, "distribution": distribution, "leaderboard": leaderboard}


@router.get("/v1/kpis/agents", response_model=AgentScorecardResponse)
async def get_agent_scorecards(project_id: Optional[str] = None):
    with get_session() as db:
        stmt = select(AgentKPIRecord)
        if project_id:
            stmt = stmt.where(AgentKPIRecord.project_id == project_id)
        records = db.exec(stmt).all()
        return {
            "agents": [
                {
                    "agent_name": record.agent_name,
                    "runs": record.runs,
                    "total_tokens": record.total_tokens,
                    "total_cost": round(record.total_cost, 4),
                    "avg_latency_ms": record.avg_latency_ms,
                    "avg_ttft_ms": record.avg_ttft_ms,
                }
                for record in sorted(records, key=lambda item: (-item.runs, item.agent_name))
            ]
        }


@router.get("/v1/kpis/models", response_model=ModelScorecardResponse)
async def get_model_scorecards(project_id: Optional[str] = None):
    with get_session() as db:
        stmt = select(ModelKPIRecord)
        if project_id:
            stmt = stmt.where(ModelKPIRecord.project_id == project_id)
        records = db.exec(stmt).all()
        return {
            "models": [
                {
                    "provider": record.provider,
                    "model_name": record.model_name,
                    "llm_calls": record.llm_calls,
                    "total_tokens": record.total_tokens,
                    "total_cost": round(record.total_cost, 4),
                    "avg_ttft_ms": record.avg_ttft_ms,
                    "avg_generation_ms": record.avg_generation_ms,
                }
                for record in sorted(records, key=lambda item: ((item.avg_ttft_ms or 0.0), -item.llm_calls))
            ]
        }


@router.get("/v1/analytics", response_model=AnalyticsResponse)
async def get_analytics(
    scope: str = Query("global", pattern="^(global|session)$"),
    session_id: Optional[str] = None,
):
    with get_session() as db:
        close_stale_sessions(db)
        model_colors = ["#13A4EC", "#3B82F6", "#93C5FD", "#60A5FA", "#818CF8"]
        if scope == "session" and session_id:
            session_kpi = db.exec(select(SessionKPIRecord).where(SessionKPIRecord.session_id == session_id)).first()
            spans = db.exec(select(SpanRecord).where(SpanRecord.session_id == session_id)).all()
            cost_by_model: dict[str, float] = {}
            cost_by_agent: dict[str, float] = {}
            for span in spans:
                attrs = span.attrs
                model = attrs.get("gen_ai.request.model") or attrs.get("model", "unknown")
                agent = attrs.get("agent.name") or attrs.get("agent_name") or attrs.get("function", "unknown")
                if span.span_type == "LLM_CALL":
                    cost_by_model[model] = cost_by_model.get(model, 0.0) + (span.cost_usd or 0.0)
                if span.cost_usd:
                    cost_by_agent[agent] = cost_by_agent.get(agent, 0.0) + (span.cost_usd or 0.0)
            total_cost = round(session_kpi.total_cost if session_kpi else 0.0, 4)
            total_tokens_all = session_kpi.total_tokens if session_kpi else 0
            session_count = 1 if session_kpi else 0
            active_agents = len(cost_by_agent)
        else:
            models = db.exec(select(ModelKPIRecord)).all()
            agents = db.exec(select(AgentKPIRecord)).all()
            session_kpis = db.exec(select(SessionKPIRecord)).all()
            cost_by_model = {record.model_name: record.total_cost for record in models}
            cost_by_agent = {record.agent_name: record.total_cost for record in agents}
            total_cost = round(sum(record.total_cost for record in session_kpis), 4)
            total_tokens_all = sum(record.total_tokens for record in session_kpis)
            session_count = len(session_kpis)
            active_agents = len(agents)

        cost_by_model_list = [
            {"name": name, "value": round(value, 4), "color": model_colors[index % len(model_colors)]}
            for index, (name, value) in enumerate(sorted(cost_by_model.items(), key=lambda item: -item[1]))
        ]
        cost_by_agent_list = [
            {"name": name, "cost": round(value, 4)}
            for name, value in sorted(cost_by_agent.items(), key=lambda item: -item[1])
        ]

        tool_rollups = db.exec(select(MetricRollupHourRecord).where(MetricRollupHourRecord.metric_name == MetricNames.TOOL_CALLS)).all()
        tool_calls_by_hour: dict[str, int] = {}
        for record in tool_rollups:
            hour_key = record.bucket_start.strftime("%H:00")
            tool_calls_by_hour[hour_key] = tool_calls_by_hour.get(hour_key, 0) + int(record.value_sum)
        all_hours = [f"{hour:02d}:00" for hour in range(24)]
        tool_calls_series = [{"time": hour, "calls": tool_calls_by_hour.get(hour, 0)} for hour in all_hours]

        return {
            "cost_by_model": cost_by_model_list,
            "cost_by_agent": cost_by_agent_list,
            "tool_calls_series": tool_calls_series,
            "total_cost": round(total_cost, 4),
            "total_tokens": total_tokens_all,
            "session_count": session_count,
            "active_agents": active_agents,
        }


@router.get("/v1/stats", response_model=StatsResponse)
async def get_stats(project_id: Optional[str] = None):
    with get_session() as db:
        close_stale_sessions(db)
        stmt = select(SessionRecord)
        if project_id:
            stmt = stmt.where(SessionRecord.project_id == project_id)
        sessions = db.exec(stmt).all()
        kpi_stmt = select(SessionKPIRecord)
        if project_id:
            kpi_stmt = kpi_stmt.where(SessionKPIRecord.project_id == project_id)
        session_kpis = db.exec(kpi_stmt).all()

        total = len(sessions)
        scores = [session.health_score for session in sessions if session.health_score is not None]
        avg_health = round(sum(scores) / len(scores), 1) if scores else None

        status_dist = {}
        for session in sessions:
            status_dist[session.status] = status_dist.get(session.status, 0) + 1

        anomaly_count = sum(1 for session in sessions if "Anomaly_Detected" in session.tags_list)
        total_tokens = sum(record.total_tokens for record in session_kpis)
        total_cost = round(sum(record.total_cost for record in session_kpis), 4)
        total_spans = sum(session.span_count or 0 for session in sessions)

        span_stmt = select(SpanRecord)
        if project_id:
            span_stmt = span_stmt.where(SpanRecord.project_id == project_id)
        all_spans = db.exec(span_stmt).all()
        span_dist = {}
        for span in all_spans:
            span_dist[span.span_type] = span_dist.get(span.span_type, 0) + 1

        durations = [record.session_duration_ms for record in session_kpis if record.session_duration_ms]
        avg_latency = round(sum(durations) / len(durations) / 1000, 2) if durations else 0

        trend_data = []
        sessions_by_hour: dict[str, dict] = {}
        kpi_by_session = {record.session_id: record for record in session_kpis}
        for session in sessions:
            record = kpi_by_session.get(session.session_id)
            if session.start_time:
                hour = session.start_time.strftime("%H:00") if hasattr(session.start_time, "strftime") else "00:00"
                if hour not in sessions_by_hour:
                    sessions_by_hour[hour] = {"sessions": 0, "tokens": 0}
                sessions_by_hour[hour]["sessions"] += 1
                sessions_by_hour[hour]["tokens"] += (record.total_tokens if record else 0)

        for hour in [f"{i:02d}:00" for i in range(24)]:
            data = sessions_by_hour.get(hour, {"sessions": 0, "tokens": 0})
            trend_data.append({"time": hour, "value": data["tokens"], "sessions": data["sessions"]})

        return {
            "total_sessions": total,
            "total_spans": total_spans,
            "total_tokens": total_tokens,
            "total_cost": total_cost,
            "avg_health_score": avg_health,
            "avg_latency": avg_latency,
            "status_distribution": status_dist,
            "anomaly_count": anomaly_count,
            "span_type_distribution": span_dist,
            "trend_data": trend_data,
        }
