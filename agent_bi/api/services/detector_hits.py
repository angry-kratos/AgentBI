from __future__ import annotations

from datetime import datetime

from sqlmodel import select

from agent_bi.api.models.database import DetectorHitRecord


def replace_detector_hits(db, *, session_id: str, project_id: str, findings: list[dict]) -> None:
    existing = db.exec(select(DetectorHitRecord).where(DetectorHitRecord.session_id == session_id)).all()
    for record in existing:
        db.delete(record)
    for finding in findings:
        db.add(
            DetectorHitRecord(
                session_id=session_id,
                project_id=project_id,
                detector=finding.get("detector", "unknown"),
                severity=str(finding.get("severity", "info")).upper(),
                confidence=finding.get("confidence"),
                description=finding.get("description", ""),
                created_at=datetime.utcnow(),
            )
        )
