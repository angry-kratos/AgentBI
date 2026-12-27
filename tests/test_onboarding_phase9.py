from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from sqlmodel import select

from agent_bi.api.main import app
from agent_bi.api.models.database import ProjectFileRecord, ProjectRecord, _reset_engine_for_tests, get_session
from agent_bi.core.config import Config
from agent_bi.core.enums import FrameworkType, LLMProvider
from agent_bi.core.models import ProjectAnalysis
from agent_bi.onboard.analyzer import analyze_project
from agent_bi.onboard.connector_gen import generate_connector
from agent_bi.onboard.scanner import scan_project


def test_scanner_emits_hashes_roles_and_incremental_change_flags(tmp_path):
    project = tmp_path / "sample_project"
    project.mkdir()
    main_file = project / "main.py"
    tool_file = project / "tools.py"
    main_file.write_text("from crewai import Agent\nclass ResearchAgent: pass\n", encoding="utf-8")
    tool_file.write_text("def search_tool(query):\n    return query\n", encoding="utf-8")

    first = scan_project(str(project))
    previous_hashes = {file.relative_path: file.file_hash for file in first.files}
    tool_file.write_text("def search_tool(query):\n    return query.upper()\n", encoding="utf-8")
    second = scan_project(str(project), previous_hashes=previous_hashes)

    files = {file.relative_path: file for file in second.files}
    assert files["main.py"].role == "entry_point"
    assert files["tools.py"].role == "tool"
    assert files["main.py"].changed is False
    assert files["tools.py"].changed is True
    assert second.changed_files == 1
    assert second.unchanged_files == 1


def test_analyzer_heuristics_infer_framework_provider_and_topology(tmp_path, monkeypatch):
    # No model server: the query returns an empty object and the heuristics must stand.
    monkeypatch.setattr("agent_bi.onboard.analyzer._query_ollama", lambda *args, **kwargs: "{}")
    project = tmp_path / "crew_project"
    project.mkdir()
    (project / "main.py").write_text(
        "from crewai import Agent, Crew\nclass ResearchAgent: pass\nclass ReviewAgent: pass\n",
        encoding="utf-8",
    )
    scan_result = scan_project(str(project))
    analysis = analyze_project(scan_result)

    assert analysis.framework == FrameworkType.CREWAI.value
    assert analysis.llm_provider in {LLMProvider.UNKNOWN.value, LLMProvider.OPENAI.value, LLMProvider.OLLAMA.value}
    assert analysis.framework_confidence >= 0.9
    assert analysis.communication_pattern == "hierarchical"
    assert len(analysis.agents) >= 2


def test_connector_generation_uses_canonical_runtime_and_validates(tmp_path):
    project = tmp_path / "connector_project"
    project.mkdir()
    analysis = ProjectAnalysis(
        framework=FrameworkType.CUSTOM.value,
        framework_confidence=0.8,
        llm_provider=LLMProvider.OLLAMA.value,
        entry_point="main.py",
        communication_pattern="sequential",
        summary="test",
    )

    connector_path, code, validation = generate_connector(str(project), analysis)

    assert Path(connector_path).exists()
    assert "import agentbi" in code
    assert "agentbi.init(" in code
    assert validation["valid"] is True


def test_onboard_route_persists_project_files_and_validation(monkeypatch, tmp_path):
    db_path = tmp_path / "agentbi_onboard.db"
    monkeypatch.setattr(Config, "DATABASE_URL", f"sqlite:///{Path(db_path).as_posix()}")
    _reset_engine_for_tests()

    project = tmp_path / "onboard_project"
    project.mkdir()
    (project / "main.py").write_text("class ResearchAgent: pass\n", encoding="utf-8")
    (project / "tooling.py").write_text("def search_tool(q):\n    return q\n", encoding="utf-8")

    client = TestClient(app)
    response = client.post("/v1/onboard", json={"project_path": str(project), "framework_override": "custom"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["connector_validation"]["valid"] is True
    assert payload["scan_summary"]["total_files"] == 2

    with get_session() as db:
        project_record = db.exec(select(ProjectRecord)).first()
        file_records = db.exec(select(ProjectFileRecord).where(ProjectFileRecord.project_id == project_record.project_id)).all()

    assert project_record is not None
    assert len(file_records) == 2
    assert any(record.role == "entry_point" for record in file_records)
