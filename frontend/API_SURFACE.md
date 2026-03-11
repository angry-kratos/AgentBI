# Frontend Page to API Mapping

This document records which pages currently depend on which backend endpoints.

## Routes

- `/`: `Welcome.jsx`
  - no API calls
- `/dashboard`: `Dashboard.jsx`
  - `GET /v1/stats`
  - `GET /v1/projects`
  - `GET /v1/sessions`
  - `GET /v1/safety/anomalies`
- `/projects`: `Projects.jsx`
  - `GET /v1/projects`
  - `GET /v1/sessions`
- `/sessions`: `Sessions.jsx`
  - `GET /v1/sessions`
- `/sessions/:sessionId`: `SessionDetail.jsx`
  - `GET /v1/sessions/{session_id}`
  - `GET /v1/sessions/{session_id}/spans`
  - `GET /v1/sessions/{session_id}/events`
  - `GET /v1/sessions/{session_id}/diagnosis`
  - `POST /v1/sessions/{session_id}/diagnose`
- `/analytics`: `Analytics.jsx`
  - `GET /v1/sessions`
  - `GET /v1/analytics`
- `/diagnostics`: `Diagnostics.jsx`
  - `GET /v1/diagnostics/health`
- `/safety`: `Safety.jsx`
  - `GET /v1/safety/anomalies`
- `/install`: `PackageSetup.jsx`
  - `POST /v1/projects/register`
- `/onboard`: `Onboard.jsx`
  - `POST /v1/onboard`
- `/settings`: `Settings.jsx`
  - no API calls today

## Source of truth

- Route definitions live in `frontend/src/App.jsx`
- API client wrappers live in `frontend/src/services/api.js`

## Current gap

- Frontend contracts still point mostly at raw-session and raw-span endpoints
- rollup-backed KPI endpoints do not exist yet
