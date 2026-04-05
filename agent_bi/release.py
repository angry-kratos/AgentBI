from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

import agentbi
from agent_bi.api.main import app
from agent_bi.api.models.database import _reset_engine_for_tests
from agent_bi.core.config import Config
from agent_bi.telemetry.collector import _reset_collector_state_for_tests, get_collector


def _run_frontend_build(project_root: Path) -> dict[str, Any]:
    frontend_dir = project_root / "frontend"
    if not frontend_dir.exists():
        return {"status": "skipped", "reason": "frontend directory not found"}

    package_lock = frontend_dir / "package-lock.json"
    node_modules = frontend_dir / "node_modules"
    if not package_lock.exists() or not node_modules.exists():
        return {"status": "skipped", "reason": "frontend dependencies are not installed"}

    npm_executable = "npm.cmd" if os.name == "nt" else "npm"
    command = [npm_executable, "run", "build"]
    try:
        completed = subprocess.run(
            command,
            cwd=frontend_dir,
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        return {"status": "skipped", "reason": "npm is not available on PATH"}
    return {
        "status": "passed" if completed.returncode == 0 else "failed",
        "command": " ".join(command),
        "returncode": completed.returncode,
        "stdout_tail": completed.stdout[-4000:],
        "stderr_tail": completed.stderr[-4000:],
    }


def run_release_checks(*, include_frontend: bool = True, include_onboarding: bool = True) -> dict[str, Any]:
    project_root = Config.project_root()
    original_db_url = Config.DATABASE_URL
    original_project_id = os.environ.get("AGENTBI_PROJECT_ID")
    original_api_url = os.environ.get("AGENTBI_API_URL")

    summary: dict[str, Any] = {"status": "passed", "checks": {}}

    with tempfile.TemporaryDirectory(prefix="agentbi-phase12-") as temp_dir:
        temp_path = Path(temp_dir)
        db_path = temp_path / "agentbi_phase12.db"
        Config.DATABASE_URL = f"sqlite:///{db_path.as_posix()}"
        os.environ["AGENTBI_PROJECT_ID"] = "phase12-verification"
        os.environ["AGENTBI_API_URL"] = "http://127.0.0.1:8000"

        _reset_engine_for_tests()
        _reset_collector_state_for_tests()

        client = TestClient(app)
        try:
            register_response = client.post(
                "/v1/projects/register",
                json={
                    "name": "phase12-verification",
                    "path": str(project_root),
                    "framework": "pypi_sdk",
                    "llm_provider": "self_hosted",
                    "entry_point": str(project_root / "examples" / "release_check" / "main.py"),
                    "analysis_summary": "Phase 12 release verification run.",
                },
            )
            register_response.raise_for_status()
            project_payload = register_response.json()
            summary["checks"]["project_registration"] = {
                "status": "passed",
                "project_id": project_payload["project_id"],
            }

            agentbi.init(
                project_name="phase12-verification",
                project_path=str(project_root),
                register=False,
                auto_instrument=False,
            )

            @agentbi.workflow(name="Phase12Workflow")
            def run_workflow() -> str:
                return run_agent("release-check")

            @agentbi.agent(name="Verifier", role="qa")
            def run_agent(prompt: str) -> str:
                return run_tool(prompt)

            @agentbi.tool(name="echo_tool")
            def run_tool(prompt: str) -> str:
                return f"verified:{prompt}"

            result = run_workflow()
            collector = get_collector()
            collector.flush(force=True)

            sessions_res = client.get("/v1/sessions")
            sessions_res.raise_for_status()
            sessions_payload = sessions_res.json()
            session_id = sessions_payload["sessions"][0]["session_id"]
            summary["checks"]["runtime_pipeline"] = {
                "status": "passed",
                "workflow_result": result,
                "session_id": session_id,
                "session_count": sessions_payload["pagination"]["total"],
            }

            spans_res = client.get(f"/v1/sessions/{session_id}/spans")
            events_res = client.get(f"/v1/sessions/{session_id}/events")
            kpis_res = client.get("/v1/kpis/overview")
            diagnose_res = client.post(f"/v1/sessions/{session_id}/diagnose")
            for response in (spans_res, events_res, kpis_res, diagnose_res):
                response.raise_for_status()

            summary["checks"]["api_queries"] = {
                "status": "passed",
                "span_count": spans_res.json()["pagination"]["total"],
                "event_count": events_res.json()["pagination"]["total"],
                "total_sessions": kpis_res.json()["total_sessions"],
                "diagnose_status": diagnose_res.json()["status"],
            }

            if include_onboarding:
                onboard_res = client.post(
                    "/v1/onboard",
                    json={"project_path": str(project_root / "examples" / "simple_agent")},
                )
                onboard_res.raise_for_status()
                onboard_payload = onboard_res.json()
                summary["checks"]["onboarding"] = {
                    "status": "passed",
                    "project_id": onboard_payload["project_id"],
                    "framework": onboard_payload["analysis"]["framework"],
                    "connector_valid": onboard_payload["connector_validation"]["valid"],
                }

            if include_frontend:
                summary["checks"]["frontend_build"] = _run_frontend_build(project_root)

            if any(check["status"] == "failed" for check in summary["checks"].values()):
                summary["status"] = "failed"
        finally:
            try:
                agentbi.shutdown()
            except Exception:
                pass
            _reset_collector_state_for_tests()
            _reset_engine_for_tests()
            Config.DATABASE_URL = original_db_url
            if original_project_id is None:
                os.environ.pop("AGENTBI_PROJECT_ID", None)
            else:
                os.environ["AGENTBI_PROJECT_ID"] = original_project_id
            if original_api_url is None:
                os.environ.pop("AGENTBI_API_URL", None)
            else:
                os.environ["AGENTBI_API_URL"] = original_api_url

    return summary


def main() -> int:
    result = run_release_checks()
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
