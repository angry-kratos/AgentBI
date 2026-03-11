/**
 * Mini chart components for KPI dashboards.
 */
const Charts = {
    /**
     * Render a horizontal bar distribution chart into a container element.
     * @param {HTMLElement} container
     * @param {Object} data - { label: count, ... }
     * @param {Object} colorMap - { label: cssColor, ... }
     */
    renderDistribution(container, data, colorMap = {}) {
        container.innerHTML = '';
        const entries = Object.entries(data).sort((a, b) => b[1] - a[1]);
        if (entries.length === 0) {
            container.innerHTML = '<div class="empty-state"><div class="empty-icon">∅</div>No data</div>';
            return;
        }

        const max = Math.max(...entries.map(e => e[1]));
        const chart = document.createElement('div');
        chart.className = 'dist-chart';

        const defaultColors = {
            'AGENT_STEP': '#00d4ff',
            'LLM_CALL': '#b829dd',
            'TOOL_CALL': '#00ff41',
            'MEMORY_READ': '#0affef',
            'MEMORY_WRITE': '#0affef',
            'PROMPT_COMPOSE': '#ccff00',
            'ARTIFACT_CHANGE': '#ff6600',
            'MESSAGE': '#808080',
            'ERROR': '#ff0040',
        };

        for (const [label, count] of entries) {
            const bar = document.createElement('div');
            bar.className = 'dist-bar';
            const pct = max > 0 ? (count / max) * 100 : 0;
            bar.style.height = Math.max(pct, 5) + '%';
            bar.style.background = colorMap[label] || defaultColors[label] || '#00ff41';
            bar.style.opacity = '0.7';

            const countEl = document.createElement('span');
            countEl.className = 'dist-count';
            countEl.textContent = count;
            bar.appendChild(countEl);

            const labelEl = document.createElement('span');
            labelEl.className = 'dist-label';
            labelEl.textContent = label.replace('_', ' ').slice(0, 8);
            bar.appendChild(labelEl);

            bar.title = `${label}: ${count}`;
            chart.appendChild(bar);
        }

        container.appendChild(chart);
    },

    /**
     * Render a circular health gauge.
     */
    renderHealthGauge(container, score) {
        if (score === null || score === undefined) {
            container.innerHTML = '<span style="color:var(--text-muted)">N/A</span>';
            return;
        }
        const color = score >= 80 ? '#00ff41' : score >= 60 ? '#00d4ff' : score >= 40 ? '#ff6600' : '#ff0040';
        const circumference = 2 * Math.PI * 40;
        const offset = circumference - (score / 100) * circumference;

        container.innerHTML = `
      <svg width="100" height="100" viewBox="0 0 100 100">
        <circle cx="50" cy="50" r="40" fill="none" stroke="rgba(255,255,255,0.05)" stroke-width="6"/>
        <circle cx="50" cy="50" r="40" fill="none" stroke="${color}" stroke-width="6"
                stroke-dasharray="${circumference}" stroke-dashoffset="${offset}"
                stroke-linecap="round" transform="rotate(-90 50 50)"
                style="filter: drop-shadow(0 0 6px ${color}); transition: stroke-dashoffset 1s ease;"/>
        <text x="50" y="50" text-anchor="middle" dominant-baseline="central"
              fill="${color}" font-family="Orbitron" font-size="18" font-weight="700"
              style="filter: drop-shadow(0 0 4px ${color});">${score}</text>
      </svg>
    `;
    }
};
