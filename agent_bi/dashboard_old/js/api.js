/**
 * AgentBI - API Client
 */
const API_BASE = '/v1';

export const api = {
    async get(endpoint) {
        try {
            const res = await fetch(`${API_BASE}${endpoint}`);
            if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`);
            return await res.json();
        } catch (e) {
            console.error('[API GET Error]', e);
            throw e;
        }
    },

    async post(endpoint, data) {
        try {
            const res = await fetch(`${API_BASE}${endpoint}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });
            if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`);
            return await res.json();
        } catch (e) {
            console.error('[API POST Error]', e);
            throw e;
        }
    }
};

export const endpoints = {
    stats: '/stats',
    projects: '/projects',
    onboard: '/onboard',
    sessions: '/sessions',
    sessionDetail: (id) => `/sessions/${id}`,
    sessionSpans: (id) => `/sessions/${id}/spans`,
    sessionDiagnose: (id) => `/sessions/${id}/diagnose`,
    sessionDiagnosisDetail: (id) => `/sessions/${id}/diagnosis`
};
