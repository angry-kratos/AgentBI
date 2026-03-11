"""Safety and anomaly routes."""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter
from sqlmodel import select

from agent_bi.api.models.contracts import SafetyAnomaliesResponse
from agent_bi.api.models.database import DetectorHitRecord, DiagnosisReportRecord, get_session
from agent_bi.api.routes.common import close_stale_sessions

router = APIRouter()


@router.get("/v1/safety/anomalies", response_model=SafetyAnomaliesResponse)
async def get_safety_anomalies(severity: Optional[str] = None):
    with get_session() as db:
        close_stale_sessions(db)
        hits = db.exec(select(DetectorHitRecord).order_by(DetectorHitRecord.created_at.desc()).limit(200)).all()
        all_findings = [
            {
                "detector": hit.detector,
                "severity": hit.severity.lower(),
                "confidence": hit.confidence,
                "description": hit.description,
                "session_id": hit.session_id,
                "detected_at": str(hit.created_at),
            }
            for hit in hits
        ]
        if not all_findings:
            reports = db.exec(
                select(DiagnosisReportRecord).order_by(DiagnosisReportRecord.created_at.desc()).limit(50)
            ).all()
            for report in reports:
                findings = json.loads(report.findings) if report.findings else []
                for finding in findings:
                    finding["session_id"] = report.session_id
                    finding["detected_at"] = str(report.created_at)
                    all_findings.append(finding)

        if severity:
            all_findings = [
                finding
                for finding in all_findings
                if finding.get("severity", "").upper() == severity.upper()
            ]

        distribution: dict[str, int] = {}
        severity_counts = {"CRITICAL": 0, "WARNING": 0, "INFO": 0}
        for finding in all_findings:
            detector = finding.get("detector", "unknown")
            distribution[detector] = distribution.get(detector, 0) + 1
            level = finding.get("severity", "INFO").upper()
            if level in severity_counts:
                severity_counts[level] += 1

        return {
            "anomalies": all_findings[:20],
            "total_anomalies": len(all_findings),
            "critical_count": severity_counts["CRITICAL"],
            "warning_count": severity_counts["WARNING"],
            "distribution": distribution,
        }
