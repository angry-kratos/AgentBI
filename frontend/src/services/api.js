/**
 * AgentBI - centralized API service layer.
 * All API calls go through here for consistent error handling and base URL config.
 */
import axios from 'axios';

function resolveApiBase() {
    const configured = import.meta.env.VITE_API_BASE_URL;
    if (configured) return configured;

    if (typeof window === 'undefined') {
        return 'http://localhost:8000';
    }

    const { protocol, hostname, port, origin } = window.location;
    if (port === '5173' || port === '4173') {
        return `${protocol}//${hostname}:8000`;
    }

    return origin;
}

const api = axios.create({
    baseURL: resolveApiBase(),
    timeout: 30000,
    headers: { 'Content-Type': 'application/json' },
});

api.interceptors.response.use(
    (res) => res,
    (err) => {
        console.error('[AgentBI API]', err.message, err.config?.url);
        return Promise.reject(err);
    }
);

// Stats
export const getStats = (projectId) =>
    api.get('/v1/stats', { params: projectId ? { project_id: projectId } : {} }).then((r) => r.data);

export const getOverviewKpis = (projectId) =>
    api.get('/v1/kpis/overview', { params: projectId ? { project_id: projectId } : {} }).then((r) => r.data);

// Sessions
export const getSessions = (params = {}) =>
    api.get('/v1/sessions', { params }).then((r) => r.data);

export const getSessionDetail = (sessionId) =>
    api.get(`/v1/sessions/${sessionId}`).then((r) => r.data);

export const getSessionSpans = (sessionId) =>
    api.get(`/v1/sessions/${sessionId}/spans`).then((r) => r.data);

export const getSessionEvents = (sessionId) =>
    api.get(`/v1/sessions/${sessionId}/events`).then((r) => r.data);

export const getSessionDiagnosis = (sessionId) =>
    api.get(`/v1/sessions/${sessionId}/diagnosis`).then((r) => r.data);

export const triggerDiagnosis = (sessionId) =>
    api.post(`/v1/sessions/${sessionId}/diagnose`).then((r) => r.data);

export const endSession = (sessionId) =>
    api.post(`/v1/sessions/${sessionId}/end`).then((r) => r.data);

// Analytics
export const getAnalytics = (scope = 'global', sessionId = null) =>
    api.get('/v1/analytics', { params: { scope, ...(sessionId ? { session_id: sessionId } : {}) } }).then((r) => r.data);

export const getTTFTAnalytics = (projectId = null) =>
    api.get('/v1/analytics/ttft', { params: projectId ? { project_id: projectId } : {} }).then((r) => r.data);

export const getAgentScorecards = (projectId = null) =>
    api.get('/v1/kpis/agents', { params: projectId ? { project_id: projectId } : {} }).then((r) => r.data);

export const getModelScorecards = (projectId = null) =>
    api.get('/v1/kpis/models', { params: projectId ? { project_id: projectId } : {} }).then((r) => r.data);

// Safety
export const getSafetyAnomalies = (severity = null) =>
    api.get('/v1/safety/anomalies', { params: severity ? { severity } : {} }).then((r) => r.data);

// Diagnostics
export const getDiagnosticsHealth = () =>
    api.get('/v1/diagnostics/health').then((r) => r.data);

// Projects
export const getProjects = () =>
    api.get('/v1/projects').then((r) => r.data);

export const getProject = (projectId) =>
    api.get(`/v1/projects/${projectId}`).then((r) => r.data);

export const registerProject = (payload) =>
    api.post('/v1/projects/register', payload).then((r) => r.data);

export const onboardProject = (projectPath, frameworkOverride = null) =>
    api.post('/v1/onboard', {
        project_path: projectPath,
        ...(frameworkOverride ? { framework_override: frameworkOverride } : {}),
    }, {
        timeout: 180000,
    }).then((r) => r.data);

export default api;
