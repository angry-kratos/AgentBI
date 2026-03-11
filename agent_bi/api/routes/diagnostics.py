"""Diagnostics summary routes."""

from __future__ import annotations

import json

from fastapi import APIRouter
from sqlmodel import select

from agent_bi.api.models.contracts import DiagnosticsHealthResponse
from agent_bi.api.models.database import DetectorHitRecord, DiagnosisReportRecord, SessionRecord, SpanRecord, get_session
from agent_bi.api.routes.common import close_stale_sessions

router = APIRouter()


@router.get("/v1/diagnostics/health", response_model=DiagnosticsHealthResponse)
async def get_diagnostics_health():
    with get_session() as db:
        close_stale_sessions(db)
        sessions = db.exec(select(SessionRecord)).all()
        spans = db.exec(select(SpanRecord)).all()
        reports = db.exec(select(DiagnosisReportRecord).order_by(DiagnosisReportRecord.created_at.desc()).limit(20)).all()
        hits = db.exec(select(DetectorHitRecord).order_by(DetectorHitRecord.created_at.desc()).limit(200)).all()

        scores = [session.health_score for session in sessions if session.health_score is not None]
        avg_score = round(sum(scores) / len(scores), 1) if scores else 88.0

        total_sessions = len(sessions) or 1
        error_spans = sum(1 for span in spans if span.span_type == "ERROR")
        total_spans = len(spans) or 1
        reliability = round(max(0, 100 - (error_spans / total_spans) * 100), 1)

        costs = [session.total_cost or 0 for session in sessions]
        avg_cost = sum(costs) / total_sessions
        cost_score = round(max(0, 100 - min(avg_cost * 200, 100)), 1)

        durations = [span.duration_ms for span in spans if span.duration_ms]
        avg_latency = round(sum(durations) / len(durations), 1) if durations else 0
        latency_score = round(max(0, 100 - min(avg_latency / 50, 100)), 1)

        anomaly_sessions = sum(1 for session in sessions if "Anomaly_Detected" in session.tags_list)
        safety_score = round(max(0, 100 - (anomaly_sessions / total_sessions) * 100), 1)

        radar = [
            {"subject": "RELIABILITY", "value": reliability},
            {"subject": "COST", "value": cost_score},
            {"subject": "ACCURACY", "value": min(95, avg_score)},
            {"subject": "SCALABILITY", "value": 80},
            {"subject": "SAFETY", "value": safety_score},
            {"subject": "LATENCY", "value": latency_score},
        ]

        all_findings = []
        if hits:
            all_findings = [
                {
                    "detector": hit.detector,
                    "severity": hit.severity,
                    "description": hit.description,
                }
                for hit in hits
            ]
        else:
            for report in reports:
                findings = json.loads(report.findings) if report.findings else []
                all_findings.extend(findings)

        failure_counts: dict[str, dict] = {}
        for finding in all_findings:
            detector = finding.get("detector", "unknown")
            if detector not in failure_counts:
                failure_counts[detector] = {
                    "count": 0,
                    "severity": finding.get("severity", "INFO"),
                    "description": finding.get("description", ""),
                }
            failure_counts[detector]["count"] += 1

        node_failures = [
            {
                "name": detector,
                "hits": payload["count"],
                "severity": payload["severity"],
                "description": payload["description"],
            }
            for detector, payload in sorted(failure_counts.items(), key=lambda item: -item[1]["count"])
        ][:5]

        rca_summary = ""
        if reports:
            latest = reports[0]
            findings = json.loads(latest.findings) if latest.findings else []
            if findings:
                rca_summary = (
                    f"Analysis detected {len(findings)} issue(s). Primary: "
                    f"{findings[0].get('description', 'N/A')}. "
                    f"Severity: {findings[0].get('severity', 'N/A')}."
                )

        return {
            "health_score": avg_score,
            "radar": radar,
            "avg_latency_ms": avg_latency,
            "cost_per_1k_tokens": round(
                sum(costs) / max(sum(session.total_tokens or 0 for session in sessions), 1) * 1000,
                4,
            ),
            "safety_violations": anomaly_sessions,
            "reliability_index": reliability,
            "node_failures": node_failures,
            "rca_summary": rca_summary,
        }
