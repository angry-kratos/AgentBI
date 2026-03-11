"""Generate and validate framework-specific connectors."""

from __future__ import annotations

import ast
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from agent_bi.core.enums import FrameworkType
from agent_bi.core.models import ProjectAnalysis


def get_template_name(framework: str) -> str:
    if framework == FrameworkType.CREWAI:
        return "crewai_connector.py.j2"
    if framework in {FrameworkType.LANGCHAIN, FrameworkType.LANGGRAPH}:
        return "langchain_connector.py.j2"
    if framework == FrameworkType.AUTOGPT:
        return "autogpt_connector.py.j2"
    return "custom_connector.py.j2"


def validate_connector(code: str) -> dict[str, object]:
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return {"valid": False, "errors": [f"Syntax error: {exc.msg} at line {exc.lineno}"]}

    imported_modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.append(node.module)

    has_init = any(isinstance(node, ast.FunctionDef) and node.name == "init_agentbi" for node in tree.body)
    errors = []
    if not has_init:
        errors.append("Connector must define init_agentbi().")
    if "agentbi" not in imported_modules:
        errors.append("Connector must import the canonical agentbi runtime.")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "imports": sorted(set(imported_modules)),
    }


def generate_connector(project_path: str, analysis: ProjectAnalysis) -> tuple[str, str, dict[str, object]]:
    templates_dir = Path(__file__).resolve().parent / "templates"
    env = Environment(loader=FileSystemLoader(str(templates_dir)))

    template_name = get_template_name(analysis.framework)
    try:
        template = env.get_template(template_name)
    except Exception:
        template = env.get_template("custom_connector.py.j2")

    code = template.render(
        framework=analysis.framework,
        llm_provider=analysis.llm_provider,
        agents=[agent.name for agent in analysis.agents],
        tools=analysis.tools,
        entry_point=analysis.entry_point or "main.py",
        project_name=Path(project_path).name,
        communication_pattern=analysis.communication_pattern or "unknown",
    )

    validation = validate_connector(code)
    if not validation["valid"]:
        raise ValueError("; ".join(validation["errors"]))

    out_path = Path(project_path) / "agentbi_connector.py"
    out_path.write_text(code, encoding="utf-8")
    return str(out_path), code, validation
