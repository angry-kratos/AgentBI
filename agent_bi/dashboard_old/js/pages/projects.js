import { api, endpoints } from '../api.js';

export async function renderProjects(container) {
    document.getElementById('page-title').innerText = "Monitored Deployments";

    container.innerHTML = `
        <div class="panel" style="padding: 0; overflow: hidden; margin-bottom: 24px;">
            <div style="padding: 16px 20px; border-bottom: 1px solid var(--border-color); display: flex; justify-content: space-between; align-items: center; background-color: var(--bg-base);">
                <div style="font-weight: 600; font-size: 0.95rem;">Active Clusters</div>
                <button class="btn btn-primary" onclick="window.appNavigate('onboard')"><i data-feather="plus"></i> New Project</button>
            </div>
            
            <div id="projects-table-container">
                <div style="padding: 40px; text-align: center;">
                    <div class="spinner" style="margin: 0 auto 16px;"></div>
                    <div style="color: var(--text-muted); font-size: 0.9rem;">Loading Deployments...</div>
                </div>
            </div>
        </div>
    `;

    try {
        const data = await api.get(endpoints.projects);
        const projects = data.projects || [];

        if (projects.length === 0) {
            document.getElementById('projects-table-container').innerHTML = `
                <div style="padding: 60px; text-align: center;">
                    <i data-feather="server" style="width: 48px; height: 48px; color: var(--border-color); margin-bottom: 20px;"></i>
                    <h3 style="margin-bottom: 8px; font-weight: 600;">No Active Deployments</h3>
                    <p style="color: var(--text-muted); font-size: 0.95rem; margin-bottom: 24px;">Connect your first Agentic Workflow to start receiving telemetry.</p>
                    <button class="btn btn-primary" onclick="window.appNavigate('onboard')" style="margin: 0 auto;"><i data-feather="plus"></i> Onboard Project</button>
                </div>
            `;
            if (window.feather) feather.replace();
            return;
        }

        let html = `
            <table class="data-table">
                <thead style="background-color: var(--bg-base);">
                    <tr>
                        <th>STATUS</th>
                        <th>PROJECT HASH</th>
                        <th>NAME & PATH</th>
                        <th>FRAMEWORK</th>
                        <th>AGENTS</th>
                        <th>ACTIONS</th>
                    </tr>
                </thead>
                <tbody>
        `;

        projects.forEach(p => {
            const numAgents = p.analysis && p.analysis.agents ? p.analysis.agents.length : 0;
            const fwBadge = `<span class="badge" style="background: var(--bg-highlight); border: 1px solid rgba(26,144,255,0.2); color: var(--text-primary);">${p.framework}</span>`;

            html += `
                <tr>
                    <td><span class="badge badge-success">ACTIVE</span></td>
                    <td style="font-family: var(--font-mono); color: var(--text-secondary);">${p.project_id.split('-')[0]}</td>
                    <td>
                        <div style="font-weight: 600; color: var(--text-primary); margin-bottom: 4px;">${p.name}</div>
                        <div style="font-size: 0.75rem; color: var(--text-muted); font-family: var(--font-mono)">${p.path}</div>
                    </td>
                    <td>${fwBadge}</td>
                    <td style="font-weight: 600; color: var(--accent-cyan)">${numAgents} Discovered</td>
                    <td>
                        <button class="btn btn-secondary" style="padding: 4px 10px; font-size: 0.75rem;" onclick="window.appNavigate('sessions', {project_id: '${p.project_id}'})">
                            View Traces
                        </button>
                    </td>
                </tr>
            `;
        });

        html += `</tbody></table>`;
        document.getElementById('projects-table-container').innerHTML = html;
        if (window.feather) feather.replace();

    } catch (e) {
        document.getElementById('projects-table-container').innerHTML = `
            <div style="padding: 20px; color: var(--error-red); text-align: center;">Error loading projects: ${e.message}</div>
        `;
    }
}
