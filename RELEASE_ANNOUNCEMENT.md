# AgentBI Alpha Announcement Draft

AgentBI is now available as an open-source alpha for local-first observability and BI for AI agent systems.

What makes it interesting:

- a canonical Python runtime exposed through `agentbi`
- SQLite-first local persistence with optional OTLP export
- streaming and TTFT telemetry for supported providers
- FastAPI backend plus React dashboard for sessions, analytics, diagnostics, and safety
- onboarding that scans an existing codebase and generates a connector

This alpha is best for:

- local experimentation
- internal evaluation
- early adopter feedback
- teams exploring instrumentation for agent workflows without a cloud-first dependency

Known limits:

- alpha-quality framework coverage
- onboarding is best-effort and may fall back to heuristics
- not yet positioned as enterprise-ready production software
