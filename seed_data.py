"""
AgentBI — Enhanced Seed Data Script.
Populates the database with realistic multi-session telemetry data
through the REST API so all dashboard pages have real data to display.
"""
import requests
import uuid
import time
import json
import random
from datetime import datetime, timedelta

API = "http://localhost:8000"

MODELS = ["gpt-4o", "gpt-4", "claude-3.5-sonnet", "llama-3-70b", "mistral-large"]
AGENTS = ["Logic Planner", "Data Extractor", "Summarizer", "Code Interpreter", "Web Searcher"]
TOOLS = ["vector_search", "web_search", "python_repl", "sql_query", "email_send", "file_read"]
COST_PER_TOKEN = {
    "gpt-4o": 0.0000025, "gpt-4": 0.00003, "claude-3.5-sonnet": 0.000003,
    "llama-3-70b": 0.0, "mistral-large": 0.000002,
}

def ts(base: datetime, offset_s: float) -> str:
    return (base + timedelta(seconds=offset_s)).isoformat()

def make_llm_span(parent_id, now, t, model=None, agent=None):
    model = model or random.choice(MODELS)
    agent = agent or random.choice(AGENTS)
    prompt_tokens = random.randint(500, 4000)
    completion_tokens = random.randint(50, 500)
    total = prompt_tokens + completion_tokens
    cost = total * COST_PER_TOKEN.get(model, 0.00001)
    dur = random.randint(300, 3000)
    return {
        "span_id": str(uuid.uuid4()),
        "parent_span_id": parent_id,
        "span_type": "LLM_CALL",
        "start_time": ts(now, t),
        "end_time": ts(now, t + dur / 1000),
        "duration_ms": dur,
        "attributes": {
            "function": "openai.chat.completions.create",
            "model": model, "provider": "openai", "agent_name": agent,
            "prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
        },
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total,
        "cost_usd": round(cost, 6),
    }, t + dur / 1000 + 0.1

def make_tool_span(parent_id, now, t, tool_name=None):
    tool = tool_name or random.choice(TOOLS)
    dur = random.randint(100, 2000)
    return {
        "span_id": str(uuid.uuid4()),
        "parent_span_id": parent_id,
        "span_type": "TOOL_CALL",
        "start_time": ts(now, t),
        "end_time": ts(now, t + dur / 1000),
        "duration_ms": dur,
        "attributes": {"function": tool, "args": f"('query_{random.randint(1,100)}',)", "tool_name": tool},
    }, t + dur / 1000 + 0.1


def seed_rich_session(session_offset_hours=0, status="completed", model_pref=None, agent_pref=None, has_error=False):
    """Seed a session with varied spans."""
    session_id = str(uuid.uuid4())
    project_id = "demo-project"
    now = datetime.utcnow() - timedelta(hours=session_offset_hours)

    root_id = str(uuid.uuid4())
    agent_name = agent_pref or random.choice(AGENTS)
    model = model_pref or random.choice(MODELS)

    spans = [{
        "span_id": root_id, "parent_span_id": None, "span_type": "AGENT_STEP",
        "start_time": ts(now, 0), "end_time": ts(now, 15),
        "attributes": {"function": agent_name, "agent_name": agent_name, "args": f"task_{random.randint(1,50)}"},
    }]

    t = 0.5
    num_steps = random.randint(2, 6)
    for i in range(num_steps):
        llm_span, t = make_llm_span(root_id, now, t, model=model, agent=agent_name)
        spans.append(llm_span)
        if random.random() > 0.4:
            tool_span, t = make_tool_span(root_id, now, t)
            spans.append(tool_span)

    if has_error:
        spans.append({
            "span_id": str(uuid.uuid4()), "parent_span_id": root_id,
            "span_type": "ERROR", "start_time": ts(now, t), "end_time": ts(now, t + 0.1),
            "attributes": {"function": "error_handler", "error": random.choice(["TimeoutError", "MaxRetriesExceeded", "ConnectionRefused", "RateLimitExceeded"])},
        })

    # Add a message span
    spans.append({
        "span_id": str(uuid.uuid4()), "parent_span_id": root_id,
        "span_type": "MESSAGE", "start_time": ts(now, t), "end_time": ts(now, t + 0.1),
        "duration_ms": 100,
        "attributes": {"function": "final_response", "content_preview": f"Completed task with {len(spans)} steps.", "agent_name": agent_name},
    })

    resp = requests.post(f"{API}/v1/ingest", json={
        "session_id": session_id, "project_id": project_id,
        "organization_id": "demo-org", "spans": spans,
    })

    if status == "completed":
        requests.post(f"{API}/v1/sessions/{session_id}/end")

    return session_id


def seed_anomalous_session():
    """Session with tool thrashing (same tool 5x) and context bloat."""
    session_id = str(uuid.uuid4())
    now = datetime.utcnow() - timedelta(minutes=random.randint(5, 120))
    root_id = str(uuid.uuid4())
    spans = [{
        "span_id": root_id, "parent_span_id": None, "span_type": "AGENT_STEP",
        "start_time": ts(now, 0), "end_time": ts(now, 30),
        "attributes": {"function": "troubleshoot_agent", "agent_name": "Troubleshooter", "args": "debug issue"},
    }]

    t, prompt_tokens = 1.0, 9200
    for i in range(5):
        prompt_tokens += 1800
        spans.append({
            "span_id": str(uuid.uuid4()), "parent_span_id": root_id,
            "span_type": "LLM_CALL",
            "start_time": ts(now, t), "end_time": ts(now, t + 1.5), "duration_ms": 1500,
            "attributes": {"function": "openai.chat.completions.create", "model": "gpt-4", "agent_name": "Troubleshooter"},
            "prompt_tokens": prompt_tokens, "completion_tokens": 60,
            "total_tokens": prompt_tokens + 60,
            "cost_usd": round((prompt_tokens + 60) * 0.00003, 6),
        })
        t += 2.0
        spans.append({
            "span_id": str(uuid.uuid4()), "parent_span_id": root_id,
            "span_type": "TOOL_CALL",
            "start_time": ts(now, t), "end_time": ts(now, t + 1.0), "duration_ms": 1000,
            "attributes": {"function": "vector_search", "tool_name": "vector_search", "args": "('query',)"},
        })
        t += 1.5

    spans.append({
        "span_id": str(uuid.uuid4()), "parent_span_id": root_id,
        "span_type": "ERROR",
        "start_time": ts(now, t), "end_time": ts(now, t + 0.1),
        "attributes": {"function": "handle_error", "error": "MaxRetriesExceeded"},
    })

    resp = requests.post(f"{API}/v1/ingest", json={
        "session_id": session_id, "project_id": "demo-project",
        "organization_id": "demo-org", "spans": spans,
    })
    requests.post(f"{API}/v1/sessions/{session_id}/end")
    return session_id


def seed_project():
    """Create a demo project record."""
    try:
        # Check if already exists
        resp = requests.get(f"{API}/v1/projects")
        if resp.status_code == 200 and resp.json().get("projects"):
            print("  Project already exists, skipping.")
            return
    except:
        pass

    # We insert via direct DB since onboard requires an actual project scan
    from agent_bi.api.models.database import ProjectRecord, get_session, create_tables
    create_tables()
    with get_session() as db:
        from sqlmodel import select
        existing = db.exec(select(ProjectRecord).where(ProjectRecord.project_id == "demo-project")).first()
        if existing:
            print("  Project already exists in DB.")
            return
        record = ProjectRecord(
            project_id="demo-project",
            name="Sample Multi-Agent System",
            path="c:\\Users\\Akarsh Jha\\Desktop\\xe\\ai_dash\\sample_agents_project",
            framework="custom",
            llm_provider="openai",
            agents_json=json.dumps([
                {"name": "Logic Planner", "role": "Plans execution steps", "tools": ["web_search"], "file_path": "main.py"},
                {"name": "Data Extractor", "role": "Extracts data from sources", "tools": ["vector_search", "sql_query"], "file_path": "main.py"},
                {"name": "Summarizer", "role": "Synthesizes findings", "tools": [], "file_path": "main.py"},
                {"name": "Code Interpreter", "role": "Executes code", "tools": ["python_repl"], "file_path": "main.py"},
                {"name": "Web Searcher", "role": "Searches the web", "tools": ["web_search"], "file_path": "main.py"},
            ]),
            tools_json=json.dumps(["web_search", "vector_search", "python_repl", "sql_query", "email_send", "file_read"]),
            entry_point="main.py",
            communication_pattern="sequential",
            connector_path="agentbi_connector.py",
            analysis_summary="Multi-agent system with 5 agents: Logic Planner, Data Extractor, Summarizer, Code Interpreter, Web Searcher. Uses OpenAI GPT-4 with custom tool integrations.",
            created_at=datetime.utcnow(),
            last_scanned_at=datetime.utcnow(),
        )
        db.add(record)
        db.commit()
        print("  ✓ Project record created.")


def run_diagnosis(session_id: str):
    """Trigger diagnosis."""
    try:
        resp = requests.post(f"{API}/v1/sessions/{session_id}/diagnose")
        if resp.status_code == 200:
            time.sleep(0.5)
            diag = requests.get(f"{API}/v1/sessions/{session_id}/diagnosis").json()
            score = diag.get("health_score")
            findings = diag.get("findings", [])
            print(f"    Session {session_id[:8]}... Score: {score}, Findings: {len(findings)}")
    except Exception as e:
        print(f"    Diagnosis failed for {session_id[:8]}...: {e}")


if __name__ == "__main__":
    print("=" * 60)
    print("  AgentBI — Seeding Rich Demo Data")
    print("=" * 60)

    try:
        # 1. Create project
        print("\n[1] Creating demo project...")
        seed_project()

        # 2. Seed varied sessions
        print("\n[2] Seeding sessions...")
        session_ids = []

        # Healthy sessions (diverse models, agents, time offsets)
        for i in range(8):
            sid = seed_rich_session(
                session_offset_hours=random.uniform(0, 23),
                model_pref=MODELS[i % len(MODELS)],
                agent_pref=AGENTS[i % len(AGENTS)],
            )
            session_ids.append(sid)
            print(f"    ✓ Healthy session {sid[:8]}...")

        # Running sessions
        for i in range(2):
            sid = seed_rich_session(session_offset_hours=0, status="running")
            session_ids.append(sid)
            print(f"    ✓ Running session {sid[:8]}...")

        # Error sessions
        for i in range(3):
            sid = seed_rich_session(
                session_offset_hours=random.uniform(1, 12),
                has_error=True,
            )
            session_ids.append(sid)
            print(f"    ✓ Error session {sid[:8]}...")

        # Anomalous sessions
        anom_ids = []
        for i in range(2):
            sid = seed_anomalous_session()
            session_ids.append(sid)
            anom_ids.append(sid)
            print(f"    ✓ Anomalous session {sid[:8]}...")

        # 3. Run diagnosis on anomalous + error sessions
        print("\n[3] Running diagnostics...")
        for sid in anom_ids:
            run_diagnosis(sid)
        # Also diagnose 3 random healthy sessions
        for sid in random.sample(session_ids[:8], min(3, len(session_ids))):
            run_diagnosis(sid)

        # 4. Verify
        print("\n[4] Verifying stats...")
        stats = requests.get(f"{API}/v1/stats").json()
        print(f"    Total sessions:  {stats.get('total_sessions', 0)}")
        print(f"    Total tokens:    {stats.get('total_tokens', 0)}")
        print(f"    Total cost:      ${stats.get('total_cost', 0)}")
        print(f"    Avg latency:     {stats.get('avg_latency', 0)}s")
        print(f"    Anomalies:       {stats.get('anomaly_count', 0)}")

        print(f"\n{'=' * 60}")
        print("  ✓ Seeding complete! Open http://localhost:5173/dashboard")
        print(f"{'=' * 60}")

    except requests.exceptions.ConnectionError:
        print("\n❌ Cannot connect to API at http://localhost:8000")
        print("   Start the backend first: python -m uvicorn agent_bi.api.main:app --port 8000")
    except Exception as e:
        print(f"\n❌ Failed to seed: {e}")
        import traceback
        traceback.print_exc()
