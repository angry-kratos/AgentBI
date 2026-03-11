/**
 * AgentBI - Main SPA Router & Logic
 */
import { renderOverview } from './pages/overview.js';
import { renderProjects } from './pages/projects.js';
import { renderOnboard } from './pages/onboard.js';
import { renderSessions } from './pages/sessions.js';
import { renderSessionDetail } from './pages/session_detail.js';

// Simple Hash Router & State
const state = {
    currentRoute: 'overview',
    params: {}
};

const routes = {
    'overview': renderOverview,
    'projects': renderProjects,
    'onboard': renderOnboard,
    'sessions': renderSessions,
    'session-detail': renderSessionDetail
};

function navigate(route, params = {}) {
    state.currentRoute = route;
    state.params = params;

    // Update active nav state
    document.querySelectorAll('#sidebar a').forEach(el => {
        el.classList.remove('active');
        if (el.dataset.route === route) {
            el.classList.add('active');
        }
    });

    // Handle hash visually if we want deep linking (optional)
    let hash = `#${route}`;
    if (params.id) hash += `/${params.id}`;
    window.history.pushState(null, '', hash);

    render();
}

async function render() {
    const container = document.getElementById('page-content');
    const loader = document.getElementById('page-loader');

    container.innerHTML = '';
    container.style.display = 'none';
    loader.style.display = 'flex';

    if (routes[state.currentRoute]) {
        try {
            await routes[state.currentRoute](container, state.params);
            // Re-initialize feather icons if used
            if (window.feather) feather.replace();
        } catch (err) {
            container.innerHTML = `<div class="panel" style="color: var(--error-red)">
                <h2>SYSTEM ERROR</h2>
                <p>${err.message}</p>
            </div>`;
        }
    } else {
        container.innerHTML = '<h2>404 - SECTOR NOT FOUND</h2>';
    }

    loader.style.display = 'none';
    container.style.display = 'block';
}

function handleHashChange() {
    const hash = window.location.hash.slice(1) || 'overview';
    const parts = hash.split('/');
    navigate(parts[0], { id: parts[1] });
}

export function showToast(message, isError = false) {
    const container = document.getElementById('toast-container');
    const t = document.createElement('div');
    t.className = 'panel';
    t.style.position = 'absolute';
    t.style.bottom = '20px';
    t.style.right = '20px';
    t.style.zIndex = '9999';
    t.style.maxWidth = '300px';
    if (isError) t.style.borderColor = 'var(--error-red)';
    t.innerHTML = `<strong>sys.notify:</strong><br>${message}`;
    container.appendChild(t);
    setTimeout(() => { t.remove(); }, 4000);
}

document.addEventListener('DOMContentLoaded', () => {
    // Nav bindings
    document.querySelectorAll('#sidebar a').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            navigate(e.currentTarget.dataset.route);
        });
    });

    // Init Feather icons (load gracefully)
    if (window.feather) feather.replace();

    // Initial route
    handleHashChange();
});

// For global export so pages can navigate 
window.appNavigate = navigate;
window.showToast = showToast;
