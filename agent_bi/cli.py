from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

import requests

from agent_bi.core.config import Config


def _print_json(payload) -> None:
    print(json.dumps(payload, indent=2))


def _api_url() -> str:
    return os.getenv("AGENTBI_API_URL", Config.api_url())


def _normalize_command(command_args: list[str]) -> list[str]:
    if command_args and command_args[0] == "--":
        return command_args[1:]
    return command_args


def _is_python_entrypoint(executable: str) -> bool:
    name = Path(executable).name.lower()
    return name.startswith("python") or name == "py"


def _browser_url(host: str, port: int) -> str:
    visible_host = "127.0.0.1" if host in {"0.0.0.0", "::"} else host
    return f"http://{visible_host}:{port}"


def cmd_onboard(args):
    if args.interactive:
        print("Starting interactive onboarding wizard...")
        project_path = input("Enter project path (default: .): ").strip() or "."
        project_path = str(Path(project_path).resolve())

        mode = input("Use LLM auto-detection? (Y/n): ").strip().lower()
        framework = None
        llm = None

        if mode == "n":
            print("Supported frameworks: crewai, langchain, autogen, openai_agents, autogpt, custom")
            framework = input("Enter framework: ").strip()
            print("Supported LLM providers: openai, anthropic, ollama, local, custom")
            llm = input("Enter LLM provider: ").strip()

        payload = {"project_path": project_path}
        if framework:
            payload["framework_override"] = framework
        if llm:
            payload["llm_provider_override"] = llm
    else:
        project_path = str(Path(args.path).resolve())
        payload = {"project_path": project_path}
        if args.framework:
            payload["framework_override"] = args.framework
        if args.llm_provider:
            payload["llm_provider_override"] = args.llm_provider

    print(f"[AgentBI] Onboarding project at {project_path}...")
    if args.framework:
        print(f"[AgentBI] Using manual override: framework={args.framework}")

    try:
        response = requests.post(f"{_api_url()}/v1/onboard", json=payload, timeout=180)
        response.raise_for_status()
    except requests.exceptions.ConnectionError:
        print(f"[AgentBI] Could not connect to AgentBI at {_api_url()}.")
        print("Start the UI/API with `agentbi ui` and try again.")
        sys.exit(1)
    except requests.RequestException as exc:
        print(f"[AgentBI] Onboarding failed: {exc}")
        sys.exit(1)

    data = response.json()
    analysis = data.get("analysis", {})
    print("[AgentBI] Project onboarded successfully.")
    print(f"Project ID: {data.get('project_id')}")
    print(f"Detected framework: {analysis.get('framework')}")
    print(f"Detected agents: {len(analysis.get('agents', []))}")
    print(f"Generated connector: {data.get('connector_path')}")
    print("Preview:")
    print("-" * 40)
    print(data.get("connector_preview"))
    print("-" * 40)
    print("Onboarding is an advanced path. Start with `agentbi init(...)` or `agentbi run -- ...` when possible.")


def cmd_run(args):
    command = _normalize_command(args.command_args)
    if not command:
        print("Error: provide a command to run, for example `agentbi run -- python main.py`.")
        sys.exit(1)

    if not _is_python_entrypoint(command[0]):
        print("[AgentBI] Non-Python entrypoint detected. Launching subprocess without automatic runtime bootstrap.")
        result = subprocess.run(command, check=False)
        sys.exit(result.returncode)

    project_path = str(Path(args.project_path or Path.cwd()).resolve())
    exec_cmd = [
        command[0],
        "-m",
        "agent_bi.bootstrap_runner",
        "--project-path",
        project_path,
        "--api-url",
        args.api_url or _api_url(),
    ]
    if args.project_name:
        exec_cmd.extend(["--project-name", args.project_name])
    if args.no_register:
        exec_cmd.append("--no-register")
    if args.no_auto_instrument:
        exec_cmd.append("--no-auto-instrument")
    exec_cmd.extend(["--", *command[1:]])

    print(f"[AgentBI] Bootstrapping runtime for {project_path}")
    print(f"[AgentBI] Forwarding command: {' '.join(command)}")
    result = subprocess.run(exec_cmd, check=False)
    sys.exit(result.returncode)


def cmd_ui(args):
    host = args.host or "127.0.0.1"
    port = args.port or Config.DASHBOARD_PORT
    url = _browser_url(host, port)
    dashboard_path = Config.dashboard_dir()

    payload = {
        "url": url,
        "api_url": f"{url}/v1",
        "dashboard_build": "present" if (dashboard_path / "index.html").exists() else "missing",
        "dashboard_path": str(dashboard_path),
    }
    if args.print_url:
        _print_json(payload)
        return

    print(f"[AgentBI] Starting local UI/API at {url}")
    if payload["dashboard_build"] == "missing":
        print("[AgentBI] Frontend build not found. The API will still run, and `/` will show a helpful fallback message.")
        print("[AgentBI] Build the dashboard with `cd frontend && npm install && npm run build` when you want the SPA locally.")

    if args.open_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    import uvicorn

    uvicorn.run(
        "agent_bi.api.main:app",
        host=host,
        port=port,
        reload=args.reload,
        log_level=args.log_level,
    )


def cmd_validate(args):
    connector_file = args.path
    if not os.path.exists(connector_file):
        print(f"[AgentBI] File not found: {connector_file}")
        sys.exit(1)

    print(f"[AgentBI] Validating connector {connector_file}...")
    try:
        import importlib.util

        spec = importlib.util.spec_from_file_location("connector_module", connector_file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        print("[AgentBI] Connector syntax and imports are valid.")
    except Exception:
        print("[AgentBI] Connector validation failed.")
        import traceback

        traceback.print_exc()
        sys.exit(1)


def cmd_reset_local_data(args):
    from agent_bi.api.models.database import reset_local_data

    if not args.yes:
        scope = "all local telemetry and project metadata" if args.include_projects else "local telemetry only"
        response = input(f"Delete {scope}? Type 'yes' to continue: ").strip().lower()
        if response != "yes":
            print("[AgentBI] Reset cancelled.")
            return

    deleted = reset_local_data(include_projects=args.include_projects)
    print("[AgentBI] Local data reset complete.")
    _print_json(
        {
            "status": "ok",
            "include_projects": args.include_projects,
            "deleted_rows": deleted,
        }
    )


def main():
    parser = argparse.ArgumentParser(
        description="AgentBI local-first alpha CLI for runtime bootstrap, local UI, onboarding, and verification."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser(
        "run",
        help="Run a Python command with AgentBI bootstrapped first",
    )
    run_parser.add_argument("--project-name", help="Optional runtime project name override")
    run_parser.add_argument("--project-path", help="Project root used for registration and local state")
    run_parser.add_argument("--api-url", help="AgentBI API URL override")
    run_parser.add_argument("--no-register", action="store_true", help="Skip project registration during bootstrap")
    run_parser.add_argument(
        "--no-auto-instrument",
        action="store_true",
        help="Disable automatic provider patching and keep only manual decorators",
    )
    run_parser.add_argument("command_args", nargs=argparse.REMAINDER)

    ui_parser = subparsers.add_parser(
        "ui",
        help="Start the local AgentBI API and SPA serving layer",
    )
    ui_parser.add_argument("--host", help="Bind host for the local server")
    ui_parser.add_argument("--port", type=int, help="Bind port for the local server")
    ui_parser.add_argument("--reload", action="store_true", help="Enable uvicorn reload mode")
    ui_parser.add_argument("--open-browser", action="store_true", help="Open the local URL in a browser after startup")
    ui_parser.add_argument("--print-url", action="store_true", help="Print the resolved local UI metadata and exit")
    ui_parser.add_argument("--log-level", default="info", help="Uvicorn log level")

    onboard_parser = subparsers.add_parser("onboard", help="Scan a codebase and generate an advanced connector")
    onboard_parser.add_argument("--path", default=".", help="Path to the project root")
    onboard_parser.add_argument("--framework", help="Manual framework override")
    onboard_parser.add_argument("--llm-provider", help="Manual LLM provider override")
    onboard_parser.add_argument("-i", "--interactive", action="store_true", help="Interactive onboarding wizard")

    validate_parser = subparsers.add_parser("validate-connector", help="Dry-run validate a generated connector")
    validate_parser.add_argument("--path", required=True, help="Path to connector.py")

    verify_parser = subparsers.add_parser("verify-release", help="Run local release-readiness checks")
    verify_parser.add_argument("--skip-frontend", action="store_true", help="Skip frontend build verification")
    verify_parser.add_argument("--skip-onboarding", action="store_true", help="Skip onboarding verification")

    benchmark_parser = subparsers.add_parser("benchmark", help="Run local API query benchmarks")
    benchmark_parser.add_argument("--sessions", type=int, default=250, help="Number of seeded sessions")
    benchmark_parser.add_argument("--spans-per-session", type=int, default=8, help="Spans per seeded session")

    reset_parser = subparsers.add_parser(
        "reset-local-data",
        help="Delete local telemetry data and optionally tracked project metadata",
    )
    reset_parser.add_argument(
        "--include-projects",
        action="store_true",
        help="Also remove tracked projects and scanned file metadata",
    )
    reset_parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Skip the confirmation prompt",
    )

    args = parser.parse_args()

    if args.command == "run":
        cmd_run(args)
    elif args.command == "ui":
        cmd_ui(args)
    elif args.command == "onboard":
        cmd_onboard(args)
    elif args.command == "validate-connector":
        cmd_validate(args)
    elif args.command == "verify-release":
        from agent_bi.release import run_release_checks

        result = run_release_checks(
            include_frontend=not args.skip_frontend,
            include_onboarding=not args.skip_onboarding,
        )
        _print_json(result)
        sys.exit(0 if result["status"] == "passed" else 1)
    elif args.command == "benchmark":
        from agent_bi.benchmarks import benchmark_local_queries

        result = benchmark_local_queries(
            session_count=args.sessions,
            spans_per_session=args.spans_per_session,
        )
        _print_json(result)
    elif args.command == "reset-local-data":
        cmd_reset_local_data(args)


if __name__ == "__main__":
    main()
