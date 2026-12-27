# AgentBI v0.1.0a1 Release Notes

## Highlights

- Canonical public runtime via `agentbi`
- OTel-backed telemetry internals with local SQLite export by default
- Sessions, events, spans, diagnostics, KPIs, TTFT, and model or agent scorecards
- Onboarding and connector generation for existing codebases
- Local release verification and benchmark commands

## Install

```bash
pip install -e .[dev]
```

## Recommended Commands

```bash
pytest -q
agentbi --help
agentbi verify-release
agentbi benchmark --sessions 250 --spans-per-session 8
```

## Known Limitations

- alpha release with partial framework breadth
- onboarding quality varies by codebase complexity
- local-first design is stable, but broader deployment ergonomics are still evolving

## Roadmap Themes

- stronger example validation
- broader provider and framework coverage
- richer session drilldown and detector trend views
- improved beta packaging and docs
