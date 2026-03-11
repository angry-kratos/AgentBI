/**
 * Waterfall timeline component for span visualization.
 */
const Waterfall = {
    /**
     * Render a waterfall chart of spans.
     * @param {HTMLElement} container
     * @param {Array} spans - Array of span objects
     * @param {Array} anomalyNodeIds - Span IDs flagged by detectors
     */
    render(container, spans, anomalyNodeIds = []) {
        container.innerHTML = '';
        if (!spans || spans.length === 0) {
            container.innerHTML = '<div class="empty-state"><div class="empty-icon">⌛</div>No spans recorded</div>';
            return;
        }

        const anomalySet = new Set(anomalyNodeIds);

        // Calculate time bounds
        const times = spans.map(s => new Date(s.start_time).getTime()).filter(t => !isNaN(t));
        const endTimes = spans.filter(s => s.end_time).map(s => new Date(s.end_time).getTime()).filter(t => !isNaN(t));
        const minTime = Math.min(...times);
        const maxTime = Math.max(...times, ...endTimes);
        const totalDuration = maxTime - minTime || 1;

        const waterfall = document.createElement('div');
        waterfall.className = 'waterfall fade-in';

        // Time axis header
        const axisRow = document.createElement('div');
        axisRow.style.cssText = 'display:flex;gap:12px;padding:4px 0 8px;border-bottom:1px solid rgba(0,255,65,0.1);margin-bottom:8px;';
        axisRow.innerHTML = `
      <div style="width:180px;min-width:180px;font-size:0.6rem;color:var(--text-muted);font-family:Orbitron;letter-spacing:2px;text-transform:uppercase;">SPAN</div>
      <div style="flex:1;display:flex;justify-content:space-between;font-size:0.6rem;color:var(--text-muted);font-family:JetBrains Mono;">
        <span>0ms</span>
        <span>${Math.round(totalDuration)}ms</span>
      </div>
    `;
        waterfall.appendChild(axisRow);

        for (const span of spans) {
            const row = document.createElement('div');
            row.className = 'waterfall-row';

            // Label
            const label = document.createElement('div');
            label.className = 'waterfall-label';
            const funcName = span.attributes?.function || span.span_type;
            label.innerHTML = `<span class="span-type span-${span.span_type}" style="padding:2px 6px;font-size:0.55rem;">${span.span_type.replace('_', ' ')}</span> <span style="margin-left:4px;">${funcName}</span>`;

            // Track
            const track = document.createElement('div');
            track.className = 'waterfall-track';

            const startMs = new Date(span.start_time).getTime() - minTime;
            const endMs = span.end_time ? new Date(span.end_time).getTime() - minTime : startMs + 100;
            const duration = endMs - startMs;

            const leftPct = (startMs / totalDuration) * 100;
            const widthPct = Math.max((duration / totalDuration) * 100, 0.5);

            const bar = document.createElement('div');
            bar.className = `waterfall-bar ${span.span_type}`;
            if (anomalySet.has(span.span_id)) {
                bar.classList.add('anomaly');
            }
            bar.style.left = leftPct + '%';
            bar.style.width = widthPct + '%';
            bar.textContent = duration > 0 ? Math.round(duration) + 'ms' : '';

            // Tooltip on hover
            bar.addEventListener('mouseenter', (e) => {
                const tooltip = document.getElementById('tooltip');
                const attrs = span.attributes || {};
                let html = `<strong>${span.span_type}</strong><br>`;
                html += `Function: ${attrs.function || 'N/A'}<br>`;
                html += `Duration: ${Math.round(duration)}ms<br>`;
                if (attrs.model) html += `Model: ${attrs.model}<br>`;
                if (attrs.prompt_tokens) html += `Tokens: ${attrs.prompt_tokens} → ${attrs.completion_tokens}<br>`;
                if (attrs.error) html += `<span style="color:var(--matrix-red)">Error: ${attrs.error}</span><br>`;
                if (anomalySet.has(span.span_id)) html += `<span style="color:var(--matrix-red)">⚠ ANOMALY FLAGGED</span>`;
                tooltip.innerHTML = html;
                tooltip.style.display = 'block';
                tooltip.style.left = e.clientX + 12 + 'px';
                tooltip.style.top = e.clientY - 10 + 'px';
            });
            bar.addEventListener('mouseleave', () => {
                document.getElementById('tooltip').style.display = 'none';
            });

            track.appendChild(bar);
            row.appendChild(label);
            row.appendChild(track);
            waterfall.appendChild(row);
        }

        container.appendChild(waterfall);
    }
};
