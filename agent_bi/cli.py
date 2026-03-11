import os
import sys
import argparse
import requests
from pathlib import Path

# Base API URL assumed to be running locally
API_URL = os.getenv("AGENTBI_API_URL", "http://localhost:8000")


def cmd_onboard(args):
    """Handle the onboard command."""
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
            
        print(f"\n[AgentBI] Onboarding project at {project_path}...")
        payload = {
            "project_path": project_path,
        }
        if framework:
            payload["framework_override"] = framework
        if llm:
            payload["llm_provider_override"] = llm
            
    else:
        project_path = str(Path(args.path).resolve())
        payload = {
            "project_path": project_path,
        }
        if args.framework:
            payload["framework_override"] = args.framework
        if args.llm_provider:
            payload["llm_provider_override"] = args.llm_provider
            
        print(f"[AgentBI] Onboarding project at {project_path}...")
        if args.framework:
            print(f"[AgentBI] Using manual override: framework={args.framework}")

    # Send to the API
    try:
        url = f"{API_URL}/v1/onboard"
        resp = requests.post(url, json=payload)
        
        if resp.status_code == 200:
            data = resp.json()
            analysis = data.get("analysis", {})
            print(f"\n✅ Success! Project onboarded.")
            print(f"Project ID: {data.get('project_id')}")
            print(f"Detected Framework: {analysis.get('framework')}")
            print(f"Detected Agents: {len(analysis.get('agents', []))}")
            connector_path = data.get('connector_path')
            print(f"\nGenerated Connector: {connector_path}")
            
            print("\nPreview:")
            print("-" * 40)
            print(data.get("connector_preview"))
            print("-" * 40)
            print(f"\nTo activate, add 'import connector' to your entrypoint.")
        else:
            print(f"❌ Error onboard project: {resp.text}")
            
    except requests.exceptions.ConnectionError:
        print(f"❌ Error: Could not connect to AgentBI daemon at {API_URL}.")
        print("Please ensure the daemon is running (`uvicorn agent_bi.api.main:app`).")


def cmd_run(args):
    """Handle the run command for legacy script wrapping."""
    if not args.script_args:
        print("Error: Must provide a command to run (e.g. `agentbi run python main.py`)")
        sys.exit(1)
        
    cmd = args.script_args
    env = os.environ.copy()
    
    # Bootstrap snippet
    bootstrap_code = (
        "import sys; "
        "from agent_bi.telemetry.interceptor import auto_instrument; "
        "auto_instrument(); "
    )
    
    if cmd[0].startswith("python"):
        target_script = cmd[1:]
        if target_script:
            script_path = target_script[0]
            exec_cmd = [cmd[0], "-c", f"{bootstrap_code} import sys; sys.argv = sys.argv[1:]; exec(open(r'{script_path}').read())"] + target_script
            
            print(f"[AgentBI] Auto-instrumenting {script_path}...")
            import subprocess
            result = subprocess.run(exec_cmd, env=env)
            sys.exit(result.returncode)
            
    print("[AgentBI] Warning: Non-python entrypoint. Using basic subprocess wrapping.")
    import subprocess
    result = subprocess.run(cmd, env=env)
    sys.exit(result.returncode)


def cmd_validate(args):
    """Validate a generated connector."""
    connector_file = args.path
    if not os.path.exists(connector_file):
        print(f"❌ Error: File not found {connector_file}")
        sys.exit(1)
        
    print(f"Validating connector {connector_file}...")
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("connector_module", connector_file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        print("✅ Connector syntax and imports are valid.")
    except Exception as e:
        print(f"❌ Validation failed:")
        import traceback
        traceback.print_exc()


def main():
    parser = argparse.ArgumentParser(description="AgentBI v2 CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # Onboard
    onboard_parser = subparsers.add_parser("onboard", help="Onboard a new multi-agent project")
    onboard_parser.add_argument("--path", default=".", help="Path to project root")
    onboard_parser.add_argument("--framework", help="Manual framework override (bypasses LLM)")
    onboard_parser.add_argument("--llm-provider", help="Manual LLM provider override")
    onboard_parser.add_argument("-i", "--interactive", action="store_true", help="Interactive wizard")
    
    # Run
    run_parser = subparsers.add_parser("run", help="Run a python script with legacy auto-instrumentation")
    run_parser.add_argument("script_args", nargs=argparse.REMAINDER)
    
    # Validate
    validate_parser = subparsers.add_parser("validate-connector", help="Dry-run validate a connector")
    validate_parser.add_argument("--path", required=True, help="Path to connector.py")

    verify_parser = subparsers.add_parser("verify-release", help="Run local release readiness checks")
    verify_parser.add_argument("--skip-frontend", action="store_true", help="Skip frontend build verification")
    verify_parser.add_argument("--skip-onboarding", action="store_true", help="Skip onboarding verification")

    benchmark_parser = subparsers.add_parser("benchmark", help="Run local API query benchmarks")
    benchmark_parser.add_argument("--sessions", type=int, default=250, help="Number of seeded sessions")
    benchmark_parser.add_argument("--spans-per-session", type=int, default=8, help="Spans per seeded session")
    
    args = parser.parse_args()
    
    if args.command == "onboard":
        cmd_onboard(args)
    elif args.command == "run":
        cmd_run(args)
    elif args.command == "validate-connector":
        cmd_validate(args)
    elif args.command == "verify-release":
        from agent_bi.release import run_release_checks

        result = run_release_checks(
            include_frontend=not args.skip_frontend,
            include_onboarding=not args.skip_onboarding,
        )
        print(result)
        sys.exit(0 if result["status"] == "passed" else 1)
    elif args.command == "benchmark":
        from agent_bi.benchmarks import benchmark_local_queries

        result = benchmark_local_queries(
            session_count=args.sessions,
            spans_per_session=args.spans_per_session,
        )
        print(result)

if __name__ == "__main__":
    main()
