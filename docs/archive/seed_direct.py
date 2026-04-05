import uuid
import json
from datetime import datetime, timedelta
from sqlmodel import Session, create_engine
from agent_bi.api.models.database import ProjectRecord, SessionRecord, SpanRecord, get_engine, create_tables

def ts(base: datetime, offset_s: float) -> datetime:
    return base + timedelta(seconds=offset_s)

def seed_db():
    create_tables()
    engine = get_engine()
    
    with Session(engine) as db:
        session_id = str(uuid.uuid4())
        project_id = "demo-project"
        now = datetime.utcnow()
        
        # Insert a Session
        sess = SessionRecord(
            session_id=session_id,
            project_id=project_id,
            organization_id="default",
            start_time=now,
            end_time=now + timedelta(seconds=5),
            status="completed",
            tags_list=["STABLE"],
            health_score=98.5,
            total_tokens=142800000,
            total_cost=12405.12,
            span_count=1
        )
        db.add(sess)
        
        # Insert Spans
        span = SpanRecord(
            span_id=str(uuid.uuid4()),
            session_id=session_id,
            project_id=project_id,
            span_type="AGENT_STEP",
            start_time=now,
            end_time=now + timedelta(seconds=5),
            duration_ms=5000,
            attrs={"function": "research_agent", "args": "weather query"},
            prompt_tokens=400,
            completion_tokens=200,
            total_tokens=600,
            cost_usd=0.012
        )
        db.add(span)
        db.commit()
        print(f"Seeded Session {session_id} directly to DB.")

if __name__ == "__main__":
    seed_db()
