from __future__ import annotations

import os
import logging
from pathlib import Path
from typing import Any

import requests

from agent_bi.core.config import Config
from agent_bi.telemetry.hooks.custom import (
    agent,
    operation,
    task,
    tool,
    trace,
    trace_agent,
    trace_tool,
    workflow,
)
from agent_bi.telemetry.core import bootstrap_telemetry

logger = logging.getLogger(__name__)

_STATE: dict[str, Any] = {
    "initialized": False,
    "project_id": None,
    "project_name": None,
    "project_path": None,
    "api_url": None,
    "session_id": None,
    "registered": False,
}


def _default_project_name(project_name: str | None, project_path: str | None) -> str:
    if project_name:
        return project_name
    if project_path:
        return Path(project_path).resolve().name
    return Path.cwd().name


def _default_project_path(project_path: str | None) -> str:
    return str(Path(project_path or Path.cwd()).resolve())


def _api_url(api_url: str | None) -> str:
    return api_url or Config.api_url()


def register_project(
    project_name: str | None = None,
    project_path: str | None = None,
    *,
    api_url: str | None = None,
    framework: str = "pypi_sdk",
    llm_provider: str = "self_hosted",
    entry_point: str | None = None,
    communication_pattern: str | None = None,
    analysis_summary: str = "Registered via the AgentBI package flow.",
) -> dict[str, Any]:
    resolved_name = _default_project_name(project_name, project_path)
    resolved_path = _default_project_path(project_path)
    payload = {
        "name": resolved_name,
        "path": resolved_path,
        "framework": framework,
        "llm_provider": llm_provider,
        "entry_point": entry_point,
        "communication_pattern": communication_pattern,
        "analysis_summary": analysis_summary,
    }

    response = requests.post(
        f"{_api_url(api_url)}/v1/projects/register",
        json=payload,
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


def init(
    project_name: str | None = None,
    project_path: str | None = None,
    *,
    api_url: str | None = None,
    framework: str = "pypi_sdk",
    llm_provider: str = "self_hosted",
    entry_point: str | None = None,
    communication_pattern: str | None = None,
    auto_instrument: bool = True,
    register: bool = True,
) -> dict[str, Any]:
    resolved_name = _default_project_name(project_name, project_path)
    resolved_path = _default_project_path(project_path)
    resolved_api_url = _api_url(api_url)
    resolved_entry_point = entry_point or Config.entry_point()

    os.environ["AGENTBI_API_URL"] = resolved_api_url

    from agent_bi.telemetry.collector import get_collector

    if _STATE["initialized"]:
        collector = get_collector()
        return {
            "project_id": _STATE["project_id"],
            "project_name": _STATE["project_name"],
            "project_path": _STATE["project_path"],
            "api_url": _STATE["api_url"],
            "session_id": _STATE["session_id"] or collector.session_id,
            "registered": _STATE["registered"],
        }

    registration: dict[str, Any] | None = None
    if register:
        try:
            registration = register_project(
                project_name=resolved_name,
                project_path=resolved_path,
                api_url=resolved_api_url,
                framework=framework,
                llm_provider=llm_provider,
                entry_point=resolved_entry_point,
                communication_pattern=communication_pattern,
                analysis_summary="Registered via the unified AgentBI runtime.",
            )
        except requests.RequestException as exc:
            logger.warning("Project registration skipped: %s", exc)

    project_id = (registration or {}).get("project_id") or resolved_name
    os.environ["AGENTBI_PROJECT_ID"] = project_id

    bootstrap_telemetry(
        project_id=project_id,
        project_name=resolved_name,
        framework=framework,
        llm_provider=llm_provider,
    )

    from agent_bi.telemetry.interceptor import auto_instrument as activate_auto_instrument

    collector = get_collector()
    if auto_instrument:
        activate_auto_instrument()

    _STATE["initialized"] = True
    _STATE["project_id"] = project_id
    _STATE["project_name"] = resolved_name
    _STATE["project_path"] = resolved_path
    _STATE["api_url"] = resolved_api_url
    _STATE["session_id"] = collector.session_id
    _STATE["registered"] = bool(registration)

    logger.info("Package telemetry active for %s (%s).", resolved_name, project_id)

    return {
        "project_id": project_id,
        "project_name": resolved_name,
        "project_path": resolved_path,
        "api_url": resolved_api_url,
        "session_id": collector.session_id,
        "registered": bool(registration),
    }


def shutdown() -> None:
    from agent_bi.telemetry.collector import get_collector

    try:
        get_collector().shutdown()
    except Exception:
        pass
    finally:
        _STATE.update(
            {
                "initialized": False,
                "project_id": None,
                "project_name": None,
                "project_path": None,
                "api_url": None,
                "session_id": None,
                "registered": False,
            }
        )


__all__ = [
    "agent",
    "init",
    "operation",
    "register_project",
    "shutdown",
    "task",
    "tool",
    "trace",
    "trace_agent",
    "trace_tool",
    "workflow",
]
