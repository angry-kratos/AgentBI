# Frontend Page to API Mapping

This file records the active page-to-endpoint contracts for the local dashboard.

## Routes

- `/`
  - SPA shell or API fallback message
- `/dashboard`
  - `GET /v1/kpis/overview`
  - `GET /v1/projects`
  - `GET /v1/sessions`
  - `GET /v1/safety/anomalies`
  - `GET /v1/analytics/ttft`
- `/projects`
  - `GET /v1/projects`
  - `GET /v1/sessions`
- `/sessions`
  - `GET /v1/sessions`
- `/sessions/:sessionId`
  - `GET /v1/sessions/{session_id}`
  - `GET /v1/sessions/{session_id}/spans`
  - `GET /v1/sessions/{session_id}/events`
  - `GET /v1/sessions/{session_id}/diagnosis`
  - `POST /v1/sessions/{session_id}/diagnose`
- `/analytics`
  - `GET /v1/analytics`
  - `GET /v1/analytics/ttft`
  - `GET /v1/kpis/agents`
  - `GET /v1/kpis/models`
- `/diagnostics`
  - `GET /v1/diagnostics/health`
- `/safety`
  - `GET /v1/safety/anomalies`
- `/install`
  - `POST /v1/projects/register`
- `/onboard`
  - `POST /v1/onboard`

## Source of truth

- routes: `frontend/src/App.jsx`
- API wrappers: `frontend/src/services/api.js`

## Product note

The dashboard is now documented as part of a runtime-first flow:

1. `agentbi ui`
2. `agentbi init(...)` or `agentbi run -- ...`
3. inspect local sessions and analytics
