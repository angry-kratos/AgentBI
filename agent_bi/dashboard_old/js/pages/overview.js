import { api, endpoints } from '../api.js';

export async function renderOverview(container) {
    document.getElementById('page-title').innerText = "Observability Overview";

    container.innerHTML = `
        <div style="margin-bottom: 24px; color: var(--text-secondary); font-size: 0.95rem;">
            Real-time diagnostics and cost attribution for production AI clusters.
        </div>
        
        <div class="kpi-grid" id="kpi-container">
            <!-- KPIs injected here -->
        </div>

        <div style="display: grid; grid-template-columns: 1fr 2fr; gap: 24px; margin-bottom: 24px;">
            <div class="panel">
                <div class="panel-header">
                    <div class="panel-title">Cost Breakdown by Model <i data-feather="info" style="width: 14px; color: var(--text-muted)"></i></div>
                </div>
                <!-- Semi-circle chart container -->
                <div style="height: 200px; display: flex; align-items: center; justify-content: center; position: relative;">
                    <canvas id="costChart"></canvas>
                    <div style="position: absolute; text-align: center; margin-top: 15px;">
                        <div style="font-size: 1.25rem; font-weight: 700;">$0</div>
                        <div style="font-size: 0.65rem; color: var(--text-muted); font-weight: 600; letter-spacing: 1px;">TOTAL</div>
                    </div>
                </div>
                <!-- Legend -->
                <div id="cost-legend" style="margin-top: 20px;"></div>
            </div>

            <div class="panel">
                <div class="panel-header">
                    <div class="panel-title">Token & Session Trends</div>
                    <div class="badge badge-success">Live Analysis</div>
                </div>
                <div style="height: 250px;">
                    <canvas id="trendChart"></canvas>
                </div>
            </div>
        </div>
        
        <div class="panel">
            <div class="panel-header">
                <div class="panel-title">Active Projects & Telemetry Sources</div>
                <a href="#projects" style="color: var(--accent-blue); text-decoration: none; font-size: 0.85rem; font-weight: 500;">View All Deployments →</a>
            </div>
            <div id="recent-projects-table"></div>
        </div>
    `;

    try {
        const stats = await api.get(endpoints.stats);
        const projectsData = await api.get(endpoints.projects);

        let hs = stats.avg_health_score !== null ? stats.avg_health_score : 100;
        let hsTrend = hs >= 90 ? 'trend-up' : 'trend-down';
        let hsIcon = hs >= 90 ? '<i data-feather="check-circle" style="width:16px"></i>' : '<i data-feather="alert-triangle" style="width:16px"></i>';

        let cost = (stats.total_cost || 0);
        let tokens = (stats.total_tokens || 0);

        // Inject KPIs
        document.getElementById('kpi-container').innerHTML = `
            <div class="kpi-card">
                <div class="kpi-label" style="display:flex; justify-content: space-between">
                    Total Tokens <i data-feather="loader" style="width:14px; color: var(--accent-blue)"></i>
                </div>
                <div class="kpi-value">${tokens > 1000 ? (tokens / 1000).toFixed(1) + 'k' : tokens}</div>
                <div class="kpi-trend trend-up">↗ +Active</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label" style="display:flex; justify-content: space-between">
                    Total Spend <i data-feather="dollar-sign" style="width:14px; color: var(--accent-blue)"></i>
                </div>
                <div class="kpi-value">$${cost.toFixed(4)}</div>
                <div class="kpi-trend trend-up">↗ Tracking</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label" style="display:flex; justify-content: space-between">
                    Analyzed Sessions <i data-feather="activity" style="width:14px; color: var(--accent-blue)"></i>
                </div>
                <div class="kpi-value">${stats.total_sessions || 0}</div>
                <div class="kpi-trend trend-up">↗ Ingesting</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label" style="display:flex; justify-content: space-between">
                    System Health <i data-feather="shield" style="width:14px; color: var(--accent-blue)"></i>
                </div>
                <div class="kpi-value">${hs}%</div>
                <div class="kpi-trend ${hsTrend}">${hsIcon} Stability</div>
            </div>
        `;

        if (window.feather) feather.replace();

        // Chart.js Implementations (Doughnut Cost Breakdown)
        const ctxDoughnut = document.getElementById('costChart').getContext('2d');
        new Chart(ctxDoughnut, {
            type: 'doughnut',
            data: {
                labels: ['Local qwen3.5:4b', 'Other Models'],
                datasets: [{
                    data: [100, 0], // Mock distribution since local model is free
                    backgroundColor: ['#1A90FF', '#00D2FF'],
                    borderWidth: 0,
                    cutout: '80%'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                rotation: -90,
                circumference: 180,
            }
        });

        document.getElementById('cost-legend').innerHTML = `
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; font-size: 0.85rem;">
                <div><span style="display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #1A90FF; margin-right: 8px;"></span> Local / Free Models</div>
                <div style="font-weight: 600;">$0.00</div>
            </div>
        `;

        // Chart.js Line Chart (Mock Sparkline for Token usage vs Sessions)
        const ctxLine = document.getElementById('trendChart').getContext('2d');
        new Chart(ctxLine, {
            type: 'line',
            data: {
                labels: ['00:00', '04:00', '08:00', '12:00', '16:00', '20:00', '24:00'],
                datasets: [{
                    label: 'Tokens',
                    data: [0, 10, 5, 25, 10, 50, tokens],
                    borderColor: '#00D2FF',
                    backgroundColor: 'rgba(0, 210, 255, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4,
                    pointRadius: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: { display: false },
                    x: {
                        grid: { display: false, color: '#232D38' },
                        ticks: { color: '#5A6B7C', font: { size: 10, family: 'Inter' } }
                    }
                },
                plugins: { legend: { display: false } }
            }
        });

        // Project Table Injection
        const tableBody = projectsData.projects.slice(0, 5).map(p => `
            <tr>
                <td>
                    <div style="font-weight: 600; color: var(--text-primary); display: flex; align-items: center;">
                        <i data-feather="cpu" style="width: 14px; margin-right: 8px; color: var(--text-secondary)"></i> ${p.name}
                    </div>
                </td>
                <td><span class="badge" style="background: var(--bg-surface-hover); border: 1px solid var(--border-color); color: var(--text-secondary)">${p.framework}</span></td>
                <td style="font-family: var(--font-mono); font-size: 0.8rem; color: var(--text-muted)">${p.project_id.split('-')[0]}</td>
                <td><span class="badge badge-success">ACTIVE</span></td>
            </tr>
        `).join('');

        document.getElementById('recent-projects-table').innerHTML = `
            <table class="data-table">
                <thead>
                    <tr>
                        <th>AGENT CLUSTER</th>
                        <th>KERNEL</th>
                        <th>HASH ID</th>
                        <th>STATUS</th>
                    </tr>
                </thead>
                <tbody>${tableBody || '<tr><td colspan="4" style="text-align: center; color: var(--text-muted);">No deployments monitored</td></tr>'}</tbody>
            </table>
        `;
        if (window.feather) feather.replace();

    } catch (e) {
        window.showToast("Failed to load global metrics", true);
        console.error(e);
    }
}
