/**
 * App — SPA router and API client for AgentBI Dashboard.
 */
const App = {
    API_BASE: window.location.origin,
    currentPage: 'overview',
    currentArg: null,

    /**
     * Make an API call.
     */
    async api(path, options = {}) {
        const url = this.API_BASE + path;
        const resp = await fetch(url, {
            headers: { 'Content-Type': 'application/json' },
            ...options,
        });
        if (!resp.ok) throw new Error(`API ${resp.status}: ${resp.statusText}`);
        return resp.json();
    },

    /**
     * Navigate to a page.
     */
    navigate(page, arg = null) {
        this.currentPage = page;
        this.currentArg = arg;
        this._render();

        // Update sidebar active state
        document.querySelectorAll('.nav-item').forEach(item => {
            item.classList.toggle('active', item.dataset.page === page || (page === 'session_detail' && item.dataset.page === 'sessions'));
        });

        // Update URL hash
        window.location.hash = arg ? `${page}/${arg}` : page;
    },

    /**
     * Render the current page.
     */
    async _render() {
        const container = document.getElementById('page-container');

        switch (this.currentPage) {
            case 'overview':
                await OverviewPage.render(container);
                break;
            case 'sessions':
                await SessionsPage.render(container);
                break;
            case 'session_detail':
                await SessionDetailPage.render(container, this.currentArg);
                break;
            default:
                container.innerHTML = '<div class="empty-state"><div class="empty-icon">?</div>Page not found</div>';
        }
    },

    /**
     * Initialize the app.
     */
    init() {
        // Setup navigation clicks
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', () => {
                const page = item.dataset.page;
                if (page) this.navigate(page);
            });
        });

        // Parse URL hash
        const hash = window.location.hash.slice(1);
        if (hash) {
            const parts = hash.split('/');
            this.navigate(parts[0], parts[1] || null);
        } else {
            this.navigate('overview');
        }

        // Handle browser back/forward
        window.addEventListener('hashchange', () => {
            const hash = window.location.hash.slice(1);
            const parts = hash.split('/');
            this.currentPage = parts[0] || 'overview';
            this.currentArg = parts[1] || null;
            this._render();
        });
    },
};

// Boot
document.addEventListener('DOMContentLoaded', () => App.init());
