import { api, endpoints } from '../api.js';

export async function renderSessions(container, params = {}) {
  document.getElementById('page-title').innerText = "Trace Explorer";

  let filterStr = params.project_id ? `?project_id=${params.project_id}` : '';

  container.innerHTML = `
        <div class="panel" style="padding: 0; overflow: hidden;">
            <div style="padding: 16px 20px; border-bottom: 1px solid var(--border-color); display: flex; justify-content: space-between; align-items: center; background-color: var(--bg-base);">
                <div style="font-weight: 600; font-size: 0.95rem;">
                    Recent Telemetry Traces
                    ${params.project_id ? `<span class="badge" style="margin-left: 12px; background: var(--bg-surface); border: 1px solid var(--border-color); color: var(--accent-blue);">Filter: ${params.project_id.split('-')[0]} <a href="#sessions" style="color: inherit; text-decoration: none; margin-left:8px">✕</a></span>` : ''}
                </div>
            </div>
            
            <div id="sessions-table-container">
                <div style="padding: 40px; text-align: center;">
                    <div class="spinner" style="margin: 0 auto 16px;"></div>
                    <div style="color: var(--text-muted); font-size: 0.9rem;">Querying Databanks...</div>
                </div>
            </div>
        </div>
    `;

  try {
    const data = await api.get(endpoints.sessions + filterStr);
    const sessions = data.sessions || [];

    if (sessions.length === 0) {
      document.getElementById('sessions-table-container').innerHTML = `
                <div style="padding: 60px; text-align: center;">
                    <i data-feather="inbox" style="width: 48px; height: 48px; color: var(--border-color); margin-bottom: 20px;"></i>
                    <p style="color: var(--text-muted); font-size: 0.95rem;">No traces recorded in this cluster.</p>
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
                        <th>SESSION ID</th>
                        <th>HEALTH</th>
                        <th>TOKENS</th>
                        <th>SPANS</th>
                        <th>COMPLETED UTC</th>
                        <th>ACTIONS</th>
                    </tr>
                </thead>
                <tbody>
        `;

    sessions.forEach(s => {
      let rs = s.session_id.split('-')[0];
      let hs = s.health_score !== null ? s.health_score : 100;
      let badgeClass = 'badge-success';
      let statusLabel = 'HEALTHY';

      if (hs < 70 || s.tags.includes('Anomaly_Detected')) {
        badgeClass = 'badge-error';
        statusLabel = 'CRITICAL';
      } else if (s.status !== 'completed') {
        badgeClass = 'badge-warning';
        statusLabel = 'RUNNING';
      }

      let hsColor = hs < 70 ? 'var(--error-red)' : 'var(--success-green)';

      html += `
                <tr style="cursor: pointer;" onclick="window.appNavigate('session-detail', {id: '${s.session_id}'})">
                    <td><span class="badge ${badgeClass}">${statusLabel}</span></td>
                    <td style="font-family: var(--font-mono); color: var(--text-secondary);">sess_${rs}</td>
                    <td>
                        <div style="display: flex; align-items: center; gap: 8px;">
                            <div style="width: 40px; height: 6px; background: var(--bg-highlight); border-radius: 3px; overflow: hidden;">
                                <div style="width: ${hs}%; height: 100%; background: ${hsColor};"></div>
                            </div>
                            <span style="font-weight: 600; font-size: 0.85rem;">${hs}%</span>
                        </div>
                    </td>
                    <td style="font-weight: 500;">${(s.total_tokens || 0).toLocaleString()}</td>
                    <td>${s.span_count}</td>
                    <td style="color: var(--text-muted); font-size: 0.8rem;">${new Date(s.end_time || s.start_time).toLocaleString()}</td>
                    <td><button class="btn btn-secondary" style="padding: 4px 10px; font-size: 0.75rem;">Inspect</button></td>
                </tr>
            `;
    });

    html += `</tbody></table>`;
    document.getElementById('sessions-table-container').innerHTML = html;

  } catch (e) {
    document.getElementById('sessions-table-container').innerHTML = `
            <div style="padding: 20px; color: var(--error-red); text-align: center;">Error loading sessions: ${e.message}</div>
        `;
  }
}
