import { api, endpoints } from '../api.js';

export async function renderSessionDetail(container, params = {}) {
  const sessionId = params.id;
  if (!sessionId) {
    container.innerHTML = '<div class="panel" style="color: var(--error-red)">Invalid Session Descriptor</div>';
    return;
  }

  document.getElementById('page-title').innerHTML = `
        <span style="color: var(--text-muted)">Session /</span> sess_${sessionId.split('-')[0]}
    `;

  container.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px;">
            <div style="display: flex; gap: 16px; align-items: center;">
                <span id="session-badge" class="badge">Loading...</span>
                <span id="session-time" style="color: var(--text-secondary); font-size: 0.9rem;"></span>
            </div>
            <div style="display: flex; gap: 12px;">
                <button class="btn btn-secondary" onclick="window.appNavigate('sessions')"><i data-feather="arrow-left"></i> Back</button>
                <button class="btn btn-primary" id="btn-diagnose"><i data-feather="activity"></i> Run Diagnostics</button>
            </div>
        </div>

        <div class="kpi-grid" id="session-meta"></div>
        <div id="diagnosis-panel"></div>

        <div style="display: grid; grid-template-columns: 2fr 1fr; gap: 24px;">
            
            <!-- Waterfall Trace Canvas -->
            <div class="panel" style="padding: 0; display: flex; flex-direction: column; height: 600px;">
                <div style="padding: 16px 24px; border-bottom: 1px solid var(--border-color); display: flex; justify-content: space-between; align-items: center;">
                    <div style="font-weight: 600; font-size: 0.95rem;">Trace Spans</div>
                    <div style="display: flex; gap: 8px;">
                        <button class="btn btn-secondary" style="padding: 4px 8px;"><i data-feather="zoom-in" ></i></button>
                        <button class="btn btn-secondary" style="padding: 4px 8px;"><i data-feather="zoom-out" ></i></button>
                    </div>
                </div>
                <div id="waterfall-container" style="flex: 1; overflow-y: auto; padding: 24px; background-color: #0E151C;">
                    <!-- Spans injected here -->
                </div>
            </div>

            <!-- Event Log / Properties Sidebar -->
            <div class="panel" style="padding: 0; display: flex; flex-direction: column; height: 600px;">
                <div style="padding: 16px 20px; border-bottom: 1px solid var(--border-color); font-weight: 600; font-size: 0.95rem;">
                    Event Log
                </div>
                <div id="event-log-container" style="flex: 1; overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 16px;">
                    <!-- Event cards injected here -->
                </div>
            </div>
        </div>
    `;

  document.getElementById('btn-diagnose').addEventListener('click', async (e) => {
    try {
      e.target.disabled = true;
      e.target.innerHTML = '<span class="spinner" style="width:14px; height:14px; margin:0; border-width:2px; border-top-color:#fff"></span> Diagnosing...';
      await api.post(endpoints.sessionDiagnose(sessionId), {});
      window.showToast("Diagnostics complete.");
      setTimeout(() => window.appNavigate('session-detail', { id: sessionId }), 500);
    } catch (err) {
      window.showToast("Diagnosis failed.", true);
      e.target.innerHTML = '<i data-feather="activity"></i> Run Diagnostics';
      e.target.disabled = false;
    }
  });

  try {
    const [session, spansObj, diagnosis] = await Promise.all([
      api.get(endpoints.sessionDetail(sessionId)),
      api.get(endpoints.sessionSpans(sessionId)),
      api.get(endpoints.sessionDiagnosisDetail(sessionId))
    ]);

    // Header Meta
    const isHealthy = session.health_score >= 70 && !session.tags.includes('Anomaly_Detected');
    const badge = document.getElementById('session-badge');
    badge.className = isHealthy ? 'badge badge-success' : 'badge badge-error';
    badge.innerText = isHealthy ? 'SUCCESS' : 'ANOMALY DETECTED';

    document.getElementById('session-time').innerText = `Started ${new Date(session.start_time).toLocaleTimeString()} • Duration: ${session.duration_ms ? (session.duration_ms / 1000).toFixed(2) + 's' : 'Running'}`;

    document.getElementById('session-meta').innerHTML = `
            <div class="kpi-card" style="background: var(--bg-surface)">
                <div class="kpi-label">Input Tokens</div>
                <div class="kpi-value">${(session.total_tokens || 0).toLocaleString()}</div>
            </div>
            <div class="kpi-card" style="background: var(--bg-surface)">
                <div class="kpi-label">Cost Attribution</div>
                <div class="kpi-value">$${(session.total_cost || 0).toFixed(4)}</div>
            </div>
            <div class="kpi-card" style="background: var(--bg-surface)">
                <div class="kpi-label">Health Score</div>
                <div class="kpi-value" style="color: ${isHealthy ? 'var(--success-green)' : 'var(--error-red)'}">${session.health_score ?? '--'}%</div>
            </div>
        `;

    // Render Diagnostics if any
    if (diagnosis && diagnosis.findings && diagnosis.findings.length > 0) {
      let flist = diagnosis.findings.map(f => `
                <div style="background: var(--bg-surface); border: 1px solid var(--border-color); border-left: 4px solid ${f.severity === 'critical' ? 'var(--error-red)' : 'var(--warning-yellow)'}; border-radius: 6px; padding: 16px; margin-bottom: 12px;">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                        <strong style="color: ${f.severity === 'critical' ? 'var(--error-red)' : 'var(--warning-yellow)'}; font-size: 0.9rem; text-transform: uppercase;">${f.detector}</strong>
                        <span style="color: var(--text-muted); font-size: 0.8rem;">Confidence: ${f.confidence * 100}%</span>
                    </div>
                    <p style="color: var(--text-secondary); font-size: 0.9rem; margin-bottom: 8px;">${f.description}</p>
                    <div style="font-family: var(--font-mono); font-size: 0.75rem; color: var(--text-muted)">Nodes: ${f.nodes.map(n => n.split('-')[0]).join(', ')}</div>
                </div>
            `).join('');

      document.getElementById('diagnosis-panel').innerHTML = flist;
    }

    // Waterfall Renderer
    const spans = spansObj.spans || [];
    const waterfall = document.getElementById('waterfall-container');
    const eventLog = document.getElementById('event-log-container');

    if (spans.length === 0) {
      waterfall.innerHTML = '<div style="color: var(--text-muted); text-align:center; padding: 40px;">No execution spans recorded.</div>';
      return;
    }

    // Tree build
    const spanMap = {};
    const roots = [];
    spans.forEach(s => { s.children = []; spanMap[s.span_id] = s; });
    spans.forEach(s => {
      if (s.parent_span_id && spanMap[s.parent_span_id]) {
        spanMap[s.parent_span_id].children.push(s);
      } else roots.push(s);
    });

    const minTime = new Date(spans[0].start_time).getTime();
    const maxTime = Math.max(...spans.map(s => s.end_time ? new Date(s.end_time).getTime() : new Date(s.start_time).getTime() + 10));
    const totalDuration = Math.max(maxTime - minTime, 1);

    let eventLogHtml = '';

    function renderSpan(span, depth = 0) {
      let leftPct = 0;
      let widthPct = 5;

      if (span.start_time) {
        const sT = new Date(span.start_time).getTime();
        leftPct = ((sT - minTime) / totalDuration) * 100;
        if (span.end_time) {
          const eT = new Date(span.end_time).getTime();
          widthPct = Math.max(((eT - sT) / totalDuration) * 100, 1);
        }
      }
      if (leftPct + widthPct > 100) widthPct = 100 - leftPct;

      let color = 'var(--text-secondary)';
      let icon = 'hexagon';
      if (span.span_type === 'LLM_CALL') { color = 'var(--accent-blue)'; icon = 'cpu'; }
      if (span.span_type === 'TOOL_CALL') { color = 'var(--warning-yellow)'; icon = 'tool'; }
      if (span.span_type === 'AGENT_STEP') { color = 'var(--success-green)'; icon = 'user'; }

      const attrs = typeof span.attributes === 'string' ? JSON.parse(span.attributes) : (span.attributes || {});
      if (attrs.status === 'error') color = 'var(--error-red)';

      const label = attrs.name || attrs.function || attrs.tool_name || span.span_type;
      const durationTxt = span.duration_ms ? `${span.duration_ms.toFixed(0)}ms` : '';

      // Sidebar Event Card
      if (span.span_type === 'LLM_CALL' || span.span_type === 'TOOL_CALL' || attrs.status === 'error') {
        eventLogHtml += `
                    <div style="background: var(--bg-base); border: 1px solid var(--border-color); border-radius: 6px; overflow: hidden;">
                        <div style="padding: 10px 14px; background: rgba(255,255,255,0.02); border-bottom: 1px solid var(--border-color); display: flex; align-items: center; justify-content: space-between;">
                            <div style="display: flex; align-items: center; gap: 8px; font-size: 0.8rem; font-weight: 600; color: var(--text-primary); text-transform: uppercase;">
                                <i data-feather="${icon}" style="width: 14px; color: ${color}"></i>
                                ${span.span_type.replace('_', ' ')}
                            </div>
                            <span style="font-size: 0.75rem; color: var(--text-muted)">+${(new Date(span.start_time).getTime() - minTime)}ms</span>
                        </div>
                        <div style="padding: 14px;">
                            ${span.span_type === 'LLM_CALL' && attrs.messages ? `<pre style="font-size: 0.75rem; max-height: 150px; overflow-y: auto; margin-bottom: 10px; border-color: #334155">${JSON.stringify(attrs.messages[0], null, 2)}</pre>` : ''}
                            ${span.span_type === 'TOOL_CALL' ? `<div style="font-size: 0.85rem; color: var(--warning-yellow); margin-bottom: 8px; font-family: var(--font-mono)">call: ${label}(${attrs.args || ''})</div>` : ''}
                            ${attrs.response ? `<pre style="font-size: 0.75rem; max-height: 150px; border-color: rgba(0, 230, 118, 0.2); color: #94A3B8;">${typeof attrs.response === 'string' ? attrs.response : JSON.stringify(attrs.response, null, 2)}</pre>` : ''}
                            ${attrs.error ? `<div style="color: var(--error-red); font-size: 0.85rem; padding: 8px; background: rgba(255, 59, 48, 0.1); border-radius: 4px; border: 1px solid rgba(255,59,48,0.3);">${attrs.error}</div>` : ''}
                        </div>
                    </div>
                `;
      }

      let html = `
                <div style="margin-bottom: 12px;">
                    <div style="display: flex; margin-left: ${depth * 24}px; margin-bottom: 4px;">
                        <div style="width: 200px; flex-shrink: 0; font-size: 0.85rem; font-weight: 500; color: var(--text-primary); display: flex; align-items: center; gap: 8px;">
                            <i data-feather="${icon}" style="width: 14px; color: ${color}"></i>
                            <span style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 160px;">${label}</span>
                        </div>
                        <div style="flex: 1; position: relative; display: flex; align-items: center;">
                            <div style="width: 100%; height: 1px; background: rgba(255,255,255,0.05); position: absolute;"></div>
                            <div style="margin-left: ${leftPct}%; width: ${widthPct}%; height: 8px; background: ${color}; border-radius: 4px; box-shadow: 0 0 8px ${color}40; z-index: 2; position: relative;"></div>
                            <span style="font-size: 0.75rem; color: var(--text-muted); position: absolute; left: ${leftPct + widthPct}%; margin-left: 8px;">${durationTxt}</span>
                        </div>
                    </div>
                </div>
            `;

      span.children.sort((a, b) => new Date(a.start_time).getTime() - new Date(b.start_time).getTime());
      span.children.forEach(c => { html += renderSpan(c, depth + 1); });
      return html;
    }

    let traceHtml = '';
    roots.sort((a, b) => new Date(a.start_time).getTime() - new Date(b.start_time).getTime());
    roots.forEach(r => { traceHtml += renderSpan(r); });

    waterfall.innerHTML = traceHtml;
    eventLog.innerHTML = eventLogHtml || '<div style="color: var(--text-muted); text-align:center; padding: 20px;">No detailed events logged.</div>';

    if (window.feather) feather.replace();

  } catch (e) {
    container.innerHTML += `<div class="panel" style="border-color: var(--error-red); color: var(--error-red);">Error loading trace: ${e.message}</div>`;
    console.error(e);
  }
}
