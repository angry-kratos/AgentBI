/**
 * Interactive DAG Viewer — canvas-based force-directed graph visualization.
 * Renders session DAGs with zoom, pan, node coloring, anomaly highlighting, and tooltips.
 */
const DagViewer = {
    canvas: null,
    ctx: null,
    nodes: [],
    edges: [],
    anomalyIds: new Set(),
    activeFilters: new Set(),
    zoom: 1,
    panX: 0,
    panY: 0,
    dragging: false,
    dragStart: { x: 0, y: 0 },
    hoveredNode: null,
    width: 0,
    height: 0,

    COLORS: {
        'AGENT_STEP': { fill: '#003850', stroke: '#00d4ff', text: '#00d4ff' },
        'LLM_CALL': { fill: '#2a0838', stroke: '#b829dd', text: '#b829dd' },
        'TOOL_CALL': { fill: '#002a08', stroke: '#00ff41', text: '#00ff41' },
        'MEMORY_READ': { fill: '#002a2a', stroke: '#0affef', text: '#0affef' },
        'MEMORY_WRITE': { fill: '#003535', stroke: '#0affef', text: '#0affef' },
        'PROMPT_COMPOSE': { fill: '#1a2a00', stroke: '#ccff00', text: '#ccff00' },
        'ARTIFACT_CHANGE': { fill: '#2a1500', stroke: '#ff6600', text: '#ff6600' },
        'MESSAGE': { fill: '#151515', stroke: '#555555', text: '#888888' },
        'ERROR': { fill: '#2a0010', stroke: '#ff0040', text: '#ff0040' },
    },

    /**
     * Initialize and render the DAG.
     * @param {HTMLElement} container - parent element
     * @param {Object} dag - { nodes, edges, roots, ... }
     * @param {Array} anomalyNodeIds - flagged span IDs
     */
    render(container, dag, anomalyNodeIds = []) {
        if (!dag || !dag.nodes || dag.nodes.length === 0) {
            container.innerHTML = '<div class="empty-state"><div class="empty-icon">⬡</div>No graph data available</div>';
            return;
        }

        this.anomalyIds = new Set(anomalyNodeIds);
        this.activeFilters = new Set();

        // Build container
        container.innerHTML = '';
        const wrapper = document.createElement('div');
        wrapper.className = 'dag-container';

        // Filters
        const filters = document.createElement('div');
        filters.className = 'dag-filters';
        const spanTypes = [...new Set(dag.nodes.map(n => n.type))];
        for (const t of spanTypes) {
            const chip = document.createElement('div');
            chip.className = 'filter-chip active';
            chip.textContent = t.replace('_', ' ');
            chip.dataset.type = t;
            chip.addEventListener('click', () => {
                chip.classList.toggle('active');
                if (chip.classList.contains('active')) {
                    this.activeFilters.delete(t);
                } else {
                    this.activeFilters.add(t);
                }
                this._draw();
            });
            filters.appendChild(chip);
        }
        wrapper.appendChild(filters);

        // Controls
        const controls = document.createElement('div');
        controls.className = 'dag-controls';
        const zoomIn = this._btn('+', () => { this.zoom *= 1.2; this._draw(); });
        const zoomOut = this._btn('−', () => { this.zoom /= 1.2; this._draw(); });
        const reset = this._btn('⟲', () => { this.zoom = 1; this.panX = 0; this.panY = 0; this._draw(); });
        controls.append(zoomIn, zoomOut, reset);
        wrapper.appendChild(controls);

        // Canvas
        const canvas = document.createElement('canvas');
        wrapper.appendChild(canvas);
        container.appendChild(wrapper);

        this.canvas = canvas;
        this.ctx = canvas.getContext('2d');
        this.width = wrapper.clientWidth;
        this.height = 500;
        canvas.width = this.width * 2;  // HiDPI
        canvas.height = this.height * 2;
        canvas.style.width = this.width + 'px';
        canvas.style.height = this.height + 'px';
        this.ctx.scale(2, 2);

        // Layout nodes
        this._layoutNodes(dag);

        // Pan & zoom handlers
        this.zoom = 1;
        this.panX = 0;
        this.panY = 0;
        this._setupInteractions(canvas);

        // Draw
        this._draw();
    },

    /**
     * Hierarchical tree layout from roots downward.
     */
    _layoutNodes(dag) {
        const nodeMap = {};
        this.nodes = dag.nodes.map(n => {
            const obj = { ...n, x: 0, y: 0, w: 130, h: 44 };
            nodeMap[n.id] = obj;
            return obj;
        });

        this.edges = dag.edges.map(e => ({
            ...e,
            sourceNode: nodeMap[e.source],
            targetNode: nodeMap[e.target],
        })).filter(e => e.sourceNode && e.targetNode);

        // Build children map
        const children = {};
        const hasParent = new Set();
        for (const e of this.edges) {
            if (!children[e.source]) children[e.source] = [];
            children[e.source].push(e.target);
            hasParent.add(e.target);
        }

        // Find roots
        const roots = this.nodes.filter(n => !hasParent.has(n.id));
        if (roots.length === 0 && this.nodes.length > 0) roots.push(this.nodes[0]);

        // Assign levels (BFS)
        const levels = {};
        const queue = roots.map(r => ({ id: r.id, level: 0 }));
        const visited = new Set();
        while (queue.length > 0) {
            const { id, level } = queue.shift();
            if (visited.has(id)) continue;
            visited.add(id);
            levels[id] = level;
            const ch = children[id] || [];
            for (const c of ch) {
                if (!visited.has(c)) queue.push({ id: c, level: level + 1 });
            }
        }

        // Assign unvisited nodes
        let maxLevel = Math.max(0, ...Object.values(levels));
        for (const n of this.nodes) {
            if (!(n.id in levels)) {
                maxLevel++;
                levels[n.id] = maxLevel;
            }
        }

        // Group by level
        const byLevel = {};
        for (const n of this.nodes) {
            const lvl = levels[n.id];
            if (!byLevel[lvl]) byLevel[lvl] = [];
            byLevel[lvl].push(n);
        }

        // Position
        const levelGap = 90;
        const nodeGap = 160;
        const startY = 40;
        const centerX = this.width / 2;

        for (const [lvl, nodes] of Object.entries(byLevel)) {
            const totalWidth = nodes.length * nodeGap;
            const startX = centerX - totalWidth / 2 + nodeGap / 2;
            nodes.forEach((n, i) => {
                n.x = startX + i * nodeGap;
                n.y = startY + parseInt(lvl) * levelGap;
            });
        }
    },

    _draw() {
        const ctx = this.ctx;
        const w = this.width;
        const h = this.height;

        ctx.clearRect(0, 0, w, h);

        // Background grid
        ctx.save();
        ctx.strokeStyle = 'rgba(0,255,65,0.03)';
        ctx.lineWidth = 0.5;
        const gridSize = 30;
        for (let x = 0; x < w; x += gridSize) {
            ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
        }
        for (let y = 0; y < h; y += gridSize) {
            ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
        }
        ctx.restore();

        ctx.save();
        ctx.translate(this.panX, this.panY);
        ctx.scale(this.zoom, this.zoom);

        // Draw edges
        for (const edge of this.edges) {
            const src = edge.sourceNode;
            const tgt = edge.targetNode;
            if (!src || !tgt) continue;
            if (this.activeFilters.has(src.type) || this.activeFilters.has(tgt.type)) continue;

            ctx.beginPath();
            ctx.strokeStyle = edge.type === 'temporal_fallback' ? 'rgba(255,102,0,0.3)' : 'rgba(0,255,65,0.15)';
            ctx.lineWidth = 1.5;
            if (edge.type === 'temporal_fallback') ctx.setLineDash([4, 4]);
            else ctx.setLineDash([]);

            const sx = src.x, sy = src.y + src.h / 2;
            const tx = tgt.x, ty = tgt.y - tgt.h / 2;

            // Curved bezier edge
            const midY = (sy + ty) / 2;
            ctx.moveTo(sx, sy);
            ctx.bezierCurveTo(sx, midY, tx, midY, tx, ty);
            ctx.stroke();

            // Arrow
            const angle = Math.atan2(ty - midY, tx - tx);
            ctx.save();
            ctx.translate(tx, ty);
            ctx.fillStyle = ctx.strokeStyle;
            ctx.beginPath();
            ctx.moveTo(0, 0);
            ctx.lineTo(-5, -8);
            ctx.lineTo(5, -8);
            ctx.fill();
            ctx.restore();
        }
        ctx.setLineDash([]);

        // Draw nodes
        for (const node of this.nodes) {
            if (this.activeFilters.has(node.type)) continue;

            const colors = this.COLORS[node.type] || this.COLORS['MESSAGE'];
            const isAnomaly = this.anomalyIds.has(node.id);
            const isHovered = this.hoveredNode === node;

            const x = node.x - node.w / 2;
            const y = node.y - node.h / 2;

            // Anomaly glow
            if (isAnomaly) {
                ctx.save();
                ctx.shadowColor = '#ff0040';
                ctx.shadowBlur = 20;
                ctx.fillStyle = 'rgba(255,0,64,0.1)';
                this._roundRect(ctx, x - 4, y - 4, node.w + 8, node.h + 8, 10);
                ctx.fill();
                ctx.restore();
            }

            // Node background
            ctx.save();
            if (isHovered) {
                ctx.shadowColor = colors.stroke;
                ctx.shadowBlur = 15;
            }
            ctx.fillStyle = colors.fill;
            ctx.strokeStyle = isAnomaly ? '#ff0040' : colors.stroke;
            ctx.lineWidth = isAnomaly ? 2 : 1;
            this._roundRect(ctx, x, y, node.w, node.h, 6);
            ctx.fill();
            ctx.stroke();
            ctx.restore();

            // Node label
            ctx.fillStyle = colors.text;
            ctx.font = '500 9px Orbitron';
            ctx.textAlign = 'center';
            ctx.fillText(node.type.replace('_', ' '), node.x, node.y - 4);

            // Function name
            ctx.fillStyle = 'rgba(255,255,255,0.6)';
            ctx.font = '10px JetBrains Mono';
            const label = (node.label || '').slice(0, 16);
            ctx.fillText(label, node.x, node.y + 10);

            // Duration badge
            if (node.duration_ms !== null && node.duration_ms !== undefined) {
                ctx.fillStyle = 'rgba(255,255,255,0.35)';
                ctx.font = '8px JetBrains Mono';
                ctx.fillText(Math.round(node.duration_ms) + 'ms', node.x, node.y + 20);
            }

            // Root indicator
            if (node.is_root) {
                ctx.fillStyle = colors.stroke;
                ctx.beginPath();
                ctx.arc(x + node.w - 4, y + 4, 3, 0, Math.PI * 2);
                ctx.fill();
            }
        }

        ctx.restore();
    },

    _roundRect(ctx, x, y, w, h, r) {
        ctx.beginPath();
        ctx.moveTo(x + r, y);
        ctx.lineTo(x + w - r, y);
        ctx.quadraticCurveTo(x + w, y, x + w, y + r);
        ctx.lineTo(x + w, y + h - r);
        ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
        ctx.lineTo(x + r, y + h);
        ctx.quadraticCurveTo(x, y + h, x, y + h - r);
        ctx.lineTo(x, y + r);
        ctx.quadraticCurveTo(x, y, x + r, y);
        ctx.closePath();
    },

    _btn(label, onClick) {
        const btn = document.createElement('button');
        btn.className = 'dag-btn';
        btn.textContent = label;
        btn.addEventListener('click', onClick);
        return btn;
    },

    _setupInteractions(canvas) {
        let isPanning = false;
        let lastX = 0, lastY = 0;

        canvas.addEventListener('mousedown', (e) => {
            isPanning = true;
            lastX = e.clientX;
            lastY = e.clientY;
            canvas.style.cursor = 'grabbing';
        });

        canvas.addEventListener('mousemove', (e) => {
            if (isPanning) {
                this.panX += e.clientX - lastX;
                this.panY += e.clientY - lastY;
                lastX = e.clientX;
                lastY = e.clientY;
                this._draw();
            }

            // Hit test for hover
            const rect = canvas.getBoundingClientRect();
            const mx = (e.clientX - rect.left - this.panX) / this.zoom;
            const my = (e.clientY - rect.top - this.panY) / this.zoom;

            let found = null;
            for (const node of this.nodes) {
                if (this.activeFilters.has(node.type)) continue;
                const nx = node.x - node.w / 2;
                const ny = node.y - node.h / 2;
                if (mx >= nx && mx <= nx + node.w && my >= ny && my <= ny + node.h) {
                    found = node;
                    break;
                }
            }

            if (found !== this.hoveredNode) {
                this.hoveredNode = found;
                this._draw();

                const tooltip = document.getElementById('tooltip');
                if (found) {
                    let html = `<strong style="color:${(this.COLORS[found.type] || {}).text || '#fff'}">${found.type}</strong><br>`;
                    html += `ID: ${found.id.slice(0, 8)}...<br>`;
                    if (found.label) html += `Func: ${found.label}<br>`;
                    if (found.duration_ms != null) html += `Duration: ${Math.round(found.duration_ms)}ms<br>`;
                    const attrs = found.attributes || {};
                    if (attrs.model) html += `Model: ${attrs.model}<br>`;
                    if (attrs.prompt_tokens) html += `Tokens: ${attrs.prompt_tokens}→${attrs.completion_tokens}<br>`;
                    if (attrs.error) html += `<span style="color:#ff0040">❌ ${attrs.error}</span><br>`;
                    if (found.is_orphan) html += `<span style="color:#ff6600">⚠ Orphan (temporal fallback)</span><br>`;
                    if (this.anomalyIds.has(found.id)) html += `<span style="color:#ff0040">🔴 ANOMALY FLAGGED</span>`;
                    tooltip.innerHTML = html;
                    tooltip.style.display = 'block';
                    tooltip.style.left = e.clientX + 14 + 'px';
                    tooltip.style.top = e.clientY - 10 + 'px';
                    canvas.style.cursor = 'pointer';
                } else {
                    tooltip.style.display = 'none';
                    canvas.style.cursor = isPanning ? 'grabbing' : 'grab';
                }
            } else if (found) {
                const tooltip = document.getElementById('tooltip');
                tooltip.style.left = e.clientX + 14 + 'px';
                tooltip.style.top = e.clientY - 10 + 'px';
            }
        });

        canvas.addEventListener('mouseup', () => {
            isPanning = false;
            canvas.style.cursor = 'grab';
        });

        canvas.addEventListener('mouseleave', () => {
            isPanning = false;
            document.getElementById('tooltip').style.display = 'none';
        });

        canvas.addEventListener('wheel', (e) => {
            e.preventDefault();
            const factor = e.deltaY > 0 ? 0.9 : 1.1;
            this.zoom *= factor;
            this.zoom = Math.max(0.2, Math.min(3, this.zoom));
            this._draw();
        });
    }
};
