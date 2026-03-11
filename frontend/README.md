# AgentBI Frontend

This is the active AgentBI dashboard. It consumes the backend contracts defined in [API_SURFACE.md](API_SURFACE.md) and is the only frontend that should receive new product work.

## Development

```bash
npm install
npm run dev
```

The Vite dev server expects the FastAPI backend to be running separately.

## Production build

```bash
npm run build
```

The FastAPI SPA routes in `agent_bi/api/routes/spa.py` serve `frontend/dist` when the build output exists.

## Primary views

- `/dashboard`: KPI overview and trend views
- `/sessions`: session history with filtering and drilldown
- `/sessions/:sessionId`: spans, TTFT, chunk counts, events, and detector flags
- `/analytics`: model and cost analysis
- `/diagnostics`: health and anomaly summaries
- `/safety`: detector-oriented views
- `/projects` and `/onboard`: onboarding and project registration flows

## Verification

The root CLI release check includes a frontend build when `node_modules` is installed:

```bash
agentbi verify-release
```
