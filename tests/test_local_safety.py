"""Checks that the local API and database are only touched by local use."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from agent_bi.api.main import app

ROOT = Path(__file__).resolve().parents[1]


def test_other_websites_cannot_read_the_local_api():
    client = TestClient(app)
    response = client.get("/v1/projects", headers={"Origin": "https://example.com"})
    assert "access-control-allow-origin" not in response.headers


def test_local_dev_server_can_read_the_local_api():
    client = TestClient(app)
    for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        response = client.get("/v1/projects", headers={"Origin": origin})
        assert response.headers["access-control-allow-origin"] == origin


def test_release_check_leaves_no_session_in_the_users_database(tmp_path):
    db_path = tmp_path / "user.db"
    code = (
        "from agent_bi.release import run_release_checks\n"
        "result = run_release_checks(include_frontend=False, include_onboarding=False)\n"
        "assert result['status'] == 'passed', result\n"
    )
    env = {
        **os.environ,
        "DATABASE_URL": f"sqlite:///{db_path.as_posix()}",
        "AGENTBI_DEAD_LETTER_PATH": str(tmp_path / "dead_letters.jsonl"),
    }
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, check=True, timeout=120)

    if db_path.exists():
        with sqlite3.connect(db_path) as connection:
            assert connection.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0
