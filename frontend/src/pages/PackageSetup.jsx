import React, { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, CheckCircle2, FolderRoot, Package, Rocket, Terminal } from 'lucide-react';
import { Card, PageIntro } from '../components/ui';
import { registerProject } from '../services/api';

export default function PackageSetup() {
  const [projectName, setProjectName] = useState('');
  const [projectPath, setProjectPath] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const snippet = useMemo(() => {
    const name = projectName.trim() || 'my-agent-system';
    const path = projectPath.trim() || '.';
    return `pip install agent-bi

import agentbi

agentbi.init(
    project_name="${name}",
    project_path=r"${path}",
)
`;
  }, [projectName, projectPath]);

  async function handleRegister() {
    if (!projectName.trim()) {
      setError('Project name is required.');
      return;
    }

    setLoading(true);
    setError('');
    try {
      const response = await registerProject({
        name: projectName.trim(),
        path: projectPath.trim() || '.',
        framework: 'pypi_sdk',
        llm_provider: 'self_hosted',
        analysis_summary: 'Registered from the PyPI setup flow.',
      });
      setResult(response);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Project registration failed');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageIntro
        eyebrow="PyPI setup"
        title="Package-based AgentBI integration"
        description="This is the default path. Register the local project, install the package, add one startup call, and run your code normally."
      />

      <div className="grid gap-6 xl:grid-cols-[0.95fr_1.05fr]">
        <Card className="space-y-5">
          <div>
            <p className="eyebrow">Project</p>
            <h2 className="mt-1 text-xl font-semibold text-white">Register a tracked codebase</h2>
          </div>

          <label className="block">
            <span className="mb-2 block text-sm text-slate-400">Project name</span>
            <input
              className="input-shell"
              value={projectName}
              onChange={(event) => setProjectName(event.target.value)}
              placeholder="sample_agents_project"
            />
          </label>

          <label className="block">
            <span className="mb-2 block text-sm text-slate-400">Project path</span>
            <input
              className="input-shell font-mono"
              value={projectPath}
              onChange={(event) => setProjectPath(event.target.value)}
              placeholder={"C:\\Users\\Akarsh Jha\\Desktop\\xe\\ai_dash\\sample_agents_project"}
            />
          </label>

          {error ? <div className="rounded-3xl border border-rose-400/20 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">{error}</div> : null}

          <button className="primary-button w-full" onClick={handleRegister} disabled={loading}>
            <FolderRoot className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            {loading ? 'Registering project' : 'Register project'}
          </button>

          {result ? (
            <div className="rounded-[28px] border border-emerald-400/20 bg-emerald-500/10 p-5">
              <div className="flex items-center gap-3">
                <CheckCircle2 className="h-5 w-5 text-emerald-300" />
                <div>
                  <p className="font-semibold text-white">{result.project_name}</p>
                  <p className="text-sm text-slate-300">
                    Project ID: <span className="font-mono text-cyan-200">{result.project_id}</span>
                  </p>
                </div>
              </div>
            </div>
          ) : null}
        </Card>

        <Card className="space-y-5">
          <div>
            <p className="eyebrow">Code</p>
            <h2 className="mt-1 text-xl font-semibold text-white">Startup snippet</h2>
          </div>

          <div className="grid gap-3 md:grid-cols-3">
            <div className="rounded-3xl border border-white/10 bg-white/5 p-4">
              <Package className="h-5 w-5 text-cyan-300" />
              <p className="mt-3 text-sm font-semibold text-white">Install</p>
              <p className="mt-2 text-sm text-slate-400">Ship the package into the app environment.</p>
            </div>
            <div className="rounded-3xl border border-white/10 bg-white/5 p-4">
              <Terminal className="h-5 w-5 text-cyan-300" />
              <p className="mt-3 text-sm font-semibold text-white">Initialize</p>
              <p className="mt-2 text-sm text-slate-400">Call `agentbi.init(...)` at the top of your entrypoint.</p>
            </div>
            <div className="rounded-3xl border border-white/10 bg-white/5 p-4">
              <Rocket className="h-5 w-5 text-cyan-300" />
              <p className="mt-3 text-sm font-semibold text-white">Run</p>
              <p className="mt-2 text-sm text-slate-400">Execute the app normally and let telemetry stream in.</p>
            </div>
          </div>

          <pre className="overflow-auto rounded-[28px] border border-white/10 bg-slate-950/75 p-5 font-mono text-xs leading-6 text-cyan-100">
            {snippet}
          </pre>

          <div className="flex flex-wrap gap-3">
            <Link className="primary-button" to="/projects">
              Open project registry
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link className="secondary-button" to="/onboard">
              Use AI-assisted onboarding instead
            </Link>
          </div>
        </Card>
      </div>
    </div>
  );
}
