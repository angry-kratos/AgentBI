# AgentBI Frontend

This is the active AgentBI dashboard. It is served by the FastAPI app through `agentbi ui` when `frontend/dist` exists.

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

Recommended Node.js version: `20.19+` or `22.12+`.

## Primary views

- `/dashboard`
- `/sessions`
- `/sessions/:sessionId`
- `/analytics`
- `/diagnostics`
- `/safety`
- `/projects`
- `/onboard`
- `/install`

## Release check

The root release gate will include a frontend build when dependencies are installed:

```bash
agentbi verify-release
```
