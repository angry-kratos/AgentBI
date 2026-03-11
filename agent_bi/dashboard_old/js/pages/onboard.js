import { api, endpoints } from '../api.js';

export function renderOnboard(container) {
    document.getElementById('page-title').innerText = "Onboard Agentic Workflow";

    container.innerHTML = `
        <div style="max-width: 800px; margin: 0 auto;">
            <div style="text-align: center; margin-bottom: 40px; padding: 20px 0;">
                <h1 style="font-size: 2.5rem; font-weight: 700; letter-spacing: -1px; margin-bottom: 16px;">
                    Observe your <span style="color: var(--accent-cyan);">Agentic Workflows</span>
                </h1>
                <p style="color: var(--text-secondary); font-size: 1.1rem; line-height: 1.6; max-width: 600px; margin: 0 auto;">
                    Professional AI agent observability platform. Monitor, trace, and debug complex multi-agent systems with absolute visibility.
                </p>
            </div>

            <div class="panel" style="border-top: 4px solid var(--accent-blue);">
                <div class="panel-header" style="margin-bottom: 24px; display: flex; align-items: center; gap: 12px;">
                    <div style="width: 32px; height: 32px; background: rgba(26, 144, 255, 0.1); border-radius: 8px; display: flex; align-items: center; justify-content: center;">
                        <i data-feather="cpu" style="color: var(--accent-blue); width: 18px;"></i>
                    </div>
                    <div>
                        <div class="panel-title" style="font-size: 1.1rem;">Local Inference Targeting</div>
                        <div style="font-size: 0.85rem; color: var(--text-muted); margin-top: 4px;">Point the scanner at your repository. We do not upload your code.</div>
                    </div>
                </div>
                
                <form id="onboard-form">
                    <div class="form-group">
                        <label class="form-label">Absolute Project Path</label>
                        <input type="text" class="form-control" id="project_path" placeholder="C:/Users/name/projects/my-agents" required />
                    </div>
                    
                    <div class="form-group">
                        <label class="form-label" style="display: flex; justify-content: space-between;">
                            <span>Force Framework Bypass (Optional)</span>
                            <span class="badge" style="background: var(--bg-base); border: 1px solid var(--border-color); color: var(--text-muted);">AUTO BY DEFAULT</span>
                        </label>
                        <select id="framework_override" class="form-control">
                            <option value="">Auto-Detect via Local LLM</option>
                            <option value="crewai">CrewAI</option>
                            <option value="langchain">LangChain</option>
                            <option value="autogpt">AutoGPT</option>
                            <option value="custom">Custom Python Scripts</option>
                        </select>
                    </div>
                    
                    <div style="display: flex; gap: 16px; margin-top: 32px;">
                        <button type="submit" class="btn btn-primary" style="flex: 1; justify-content: center; padding: 12px; font-size: 1rem;"><i data-feather="scan"></i> Execute Scan Subroutine</button>
                    </div>
                </form>
            </div>
            
            <div id="onboard-results" style="display: none; margin-top: 32px;"></div>
        </div>
    `;

    if (window.feather) feather.replace();

    document.getElementById('onboard-form').addEventListener('submit', async (e) => {
        e.preventDefault();

        const path = document.getElementById('project_path').value;
        const framework = document.getElementById('framework_override').value;
        const btn = e.target.querySelector('button');
        const results = document.getElementById('onboard-results');

        btn.innerHTML = '<span class="spinner" style="width: 18px; height: 18px; margin: 0; border-width: 2px;"></span> <span style="margin-left:8px">Scanning Codebase...</span>';
        btn.disabled = true;

        try {
            const payload = { project_path: path };
            if (framework) payload.framework_override = framework;

            const res = await api.post(endpoints.onboard, payload);

            results.style.display = 'block';
            results.innerHTML = `
                <div class="panel" style="border-top: 4px solid var(--success-green); animation: fadeIn 0.5s ease;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px;">
                        <div style="display: flex; align-items: center; gap: 12px;">
                            <div style="width: 32px; height: 32px; background: rgba(0, 230, 118, 0.1); border-radius: 8px; display: flex; align-items: center; justify-content: center;">
                                <i data-feather="check" style="color: var(--success-green); width: 18px;"></i>
                            </div>
                            <div>
                                <div class="panel-title" style="font-size: 1.1rem;">Instrumentation Ready</div>
                                <div style="font-size: 0.85rem; color: var(--text-muted); margin-top: 4px;">Connector successfully compiled based on AST analysis.</div>
                            </div>
                        </div>
                        <button class="btn btn-secondary" onclick="window.appNavigate('projects')">Go to Projects</button>
                    </div>

                    <div class="kpi-grid">
                        <div class="kpi-card" style="background: var(--bg-base)">
                            <div class="kpi-label">Detected Framework</div>
                            <div style="font-size: 1.25rem; font-weight: 600; color: var(--accent-cyan); text-transform: capitalize;">${res.analysis.framework}</div>
                        </div>
                        <div class="kpi-card" style="background: var(--bg-base)">
                            <div class="kpi-label">Agents Discovered</div>
                            <div style="font-size: 1.25rem; font-weight: 600;">${res.analysis.agents.length}</div>
                        </div>
                        <div class="kpi-card" style="background: var(--bg-base); grid-column: span 2;">
                            <div class="kpi-label">System Summary</div>
                            <div style="font-size: 0.95rem; color: var(--text-secondary); line-height: 1.5;">${res.analysis.summary}</div>
                        </div>
                    </div>
                    
                    <div style="margin-top: 24px;">
                        <div style="font-size: 0.85rem; font-weight: 600; color: var(--text-secondary); margin-bottom: 12px; display: flex; justify-content: space-between;">
                            <span>Generated Connector Payload</span>
                            <span style="font-family: var(--font-mono); color: var(--text-muted); font-weight: 400;">${res.connector_path.split(/\\|\//).pop()}</span>
                        </div>
                        <pre style="border-color: var(--border-color);">${res.connector_preview}</pre>
                    </div>
                    
                    <div style="margin-top: 24px; padding: 16px; background: rgba(26, 144, 255, 0.1); border: 1px solid rgba(26, 144, 255, 0.2); border-radius: 6px; font-size: 0.9rem; color: var(--accent-blue);">
                        <strong>Next Steps:</strong> The connector file has been injected into your repository. Add <code>import agentbi_connector</code> to the very top of your main script and execute it to begin capturing telemetry.
                    </div>
                </div>
            `;
            if (window.feather) feather.replace();
            window.showToast("Project Onboarded Successfully");

        } catch (err) {
            results.style.display = 'block';
            results.innerHTML = `
                <div class="panel" style="border-top: 4px solid var(--error-red);">
                    <div style="display: flex; align-items: center; gap: 12px; color: var(--error-red); margin-bottom: 16px;">
                        <i data-feather="alert-triangle"></i>
                        <span style="font-weight: 600; font-size: 1.1rem;">Analysis Failed</span>
                    </div>
                    <p style="color: var(--text-secondary); line-height: 1.6;">${err.message}</p>
                </div>
            `;
            if (window.feather) feather.replace();
            window.showToast("Onboarding Failed", true);
        } finally {
            btn.innerHTML = '<i data-feather="scan"></i> Execute Scan Subroutine';
            if (window.feather) feather.replace();
            btn.disabled = false;
        }
    });

    // Add a simple fade-in keyframe to the doc dynamically if it doesn't exist
    if (!document.getElementById('anim-style')) {
        const style = document.createElement('style');
        style.id = 'anim-style';
        style.innerHTML = `@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }`;
        document.head.appendChild(style);
    }
}
