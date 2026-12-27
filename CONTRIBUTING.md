# Contributing to AgentBI

Thanks for helping improve AgentBI. This repository is currently an open-source alpha, so clarity, reproducibility, and honest documentation matter as much as feature velocity.

## Local Setup

### Backend

```bash
pip install -e .[dev]
```

### Frontend

```bash
cd frontend
npm install
```

## Development Commands

### Start the local UI/API

```bash
agentbi ui
```

### Start the API directly

```bash
uvicorn agent_bi.api.main:app --reload
```

### Run the backend test suite

```bash
pytest -q
```

### Run release verification

```bash
agentbi verify-release
```

### Run local benchmarks

```bash
agentbi benchmark --sessions 250 --spans-per-session 8
```

### Build the frontend

```bash
cd frontend
npm run build
```

## Pull Requests

Please keep pull requests focused and include:

- a short summary of the user-visible change
- tests or a clear verification note
- docs updates if public behavior changes
- screenshots for dashboard changes when helpful

## Ground Rules

- Prefer the public `agentbi` facade over internal imports in examples and docs.
- Keep AgentBI local-first by default.
- Treat `docs/CONSTITUTION.md` as the internal architecture memory file.
- Mark alpha or experimental behavior honestly instead of overclaiming readiness.
