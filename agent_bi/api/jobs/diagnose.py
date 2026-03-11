import logging
from sqlmodel import Session

from agent_bi.api.models.database import SessionRecord, DiagnosisReport
from agent_bi.api.database import engine
from agent_bi.api.services.graph_builder import GraphBuilder
from agent_bi.api.services.detectors.core_rules import detect_tool_loop, detect_context_bloat, detect_evidence_mismatch

logger = logging.getLogger(__name__)

def run_diagnostics_pipeline(session_id: str):
    """
    Background job that reads spans, builds the DAG snapshot, runs detectors,
    and saves the Diagnosis Report to Postgres.
    """
    logger.info(f"Starting diagnosis pipeline for session: {session_id}")
    
    with Session(engine) as db:
        session_record = db.get(SessionRecord, session_id)
        if not session_record:
            logger.error(f"Cannot run diagnosis: Session {session_id} not found.")
            return
            
        # 1. Build DAG Snapshot
        builder = GraphBuilder(db, session_id)
        dag_snapshot = builder.build_snapshot()
        
        # Save snapshot back to session so UI renders it quickly
        session_record.dag_snapshot = dag_snapshot
        
        # 2. Run Deterministic Detectors on the DAG
        findings = []
        findings.extend(detect_tool_loop(dag_snapshot))
        findings.extend(detect_context_bloat(dag_snapshot))
        findings.extend(detect_evidence_mismatch(dag_snapshot))
        
        # 3. Compute simple health score (100 - penalties)
        health_score = 100
        for f in findings:
            if f["severity"] == "critical": health_score -= 30
            elif f["severity"] == "high": health_score -= 20
            elif f["severity"] == "warning": health_score -= 10
        
        # Cap at 0
        health_score = max(0, health_score)
        session_record.health_score = health_score
        
        # Add tags to session for easy filtering on the dashboard
        tags = set(session_record.tags or [])
        if any(f["severity"] in ["critical", "high"] for f in findings):
            tags.add("Anomaly_Detected")
        for f in findings:
            tags.add(f"Flagged_{f['detector']}")
        session_record.tags = list(tags)
        
        # 4. Generate & Save Report
        report = DiagnosisReport(
            session_id=session_id,
            findings=findings
        )
        db.add(report)
        
        db.commit()
        logger.info(f"Finished diagnosis pipeline for {session_id}. Score: {health_score}. Findings: {len(findings)}")

