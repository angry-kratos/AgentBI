from __future__ import annotations

import argparse
import runpy
import sys
from pathlib import Path

import agentbi


def _normalize_command(command_args: list[str]) -> list[str]:
    if command_args and command_args[0] == "--":
        return command_args[1:]
    return command_args


def _run_python_target(command_args: list[str]) -> int:
    command_args = _normalize_command(command_args)
    if not command_args:
        raise SystemExit("No Python target was provided to the bootstrap runner.")

    target = command_args[0]
    if target == "-m":
        if len(command_args) < 2:
            raise SystemExit("Expected a module name after `-m`.")
        module_name = command_args[1]
        sys.argv = [module_name, *command_args[2:]]
        runpy.run_module(module_name, run_name="__main__", alter_sys=True)
        return 0

    if target == "-c":
        if len(command_args) < 2:
            raise SystemExit("Expected inline code after `-c`.")
        sys.argv = ["-c", *command_args[2:]]
        exec(command_args[1], {"__name__": "__main__", "__package__": None})
        return 0

    script_path = Path(target).resolve()
    sys.argv = [str(script_path), *command_args[1:]]
    runpy.run_path(str(script_path), run_name="__main__")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Internal AgentBI bootstrap runner")
    parser.add_argument("--project-name")
    parser.add_argument("--project-path")
    parser.add_argument("--api-url")
    parser.add_argument("--no-register", action="store_true")
    parser.add_argument("--no-auto-instrument", action="store_true")
    parser.add_argument("command_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()

    project_path = str(Path(args.project_path or Path.cwd()).resolve())

    agentbi.init(
        project_name=args.project_name,
        project_path=project_path,
        api_url=args.api_url,
        register=not args.no_register,
        auto_instrument=not args.no_auto_instrument,
    )
    try:
        return _run_python_target(args.command_args)
    finally:
        agentbi.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
