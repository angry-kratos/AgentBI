import React, { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Bot, CheckCircle2, FileCode2, FolderSearch, Sparkles, Wrench } from 'lucide-react';
import { onboardProject } from '../services/api';
import { Card, PageIntro } from '../components/ui';

const frameworks = [
  { value: '', label: 'Auto-detect framework' },
  { value: 'crewai', label: 'CrewAI' },
  { value: 'langchain', label: 'LangChain / LangGraph' },
  { value: 'openai_agents', label: 'OpenAI Agents SDK' },
  { value: 'custom', label: 'Custom orchestration' },
];

const steps = ['Source', 'Analysis', 'Connector', 'Activation'];

export default function Onboard() {
  const [projectPath, setProjectPath] = useState('');
  const [frameworkOverride, setFrameworkOverride] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [step, setStep] = useState(0);

  const analysis = result?.analysis;
  const activationSnippet = useMemo(() => {
    const connectorName = result?.connector_path?.split(/[\\/]/).pop()?.replace('.py', '') || 'agentbi_connector';
    return `import ${connectorName}\n\n# Keep this import first, then run your app normally.`;
  }, [result]);

  async function handleSubmit() {
    if (!projectPath.trim()) return;
    setLoading(true);
    setError('');
    try {
      const response = await onboardProject(projectPath, frameworkOverride || null);
      setResult(response);
      setStep(1);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Onboarding failed');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageIntro
        eyebrow="Optional onboarding"
        title="AI-assisted onboarding"
        description="Point AgentBI at a local project root, detect the framework and agents with your self-hosted model, then generate a connector without modifying the source tree."
      />

      <Card>
        <div className="grid gap-3 md:grid-cols-4">
          {steps.map((label, index) => (
            <div
              key={label}
              className={`rounded-3xl border px-4 py-4 text-sm transition ${
                index <= step ? 'border-cyan-400/25 bg-cyan-400/10 text-cyan-100' : 'border-white/10 bg-white/5 text-slate-500'
              }`}
            >
              <p className="eyebrow">{`Step ${index + 1}`}</p>
              <p className="mt-2 font-semibold">{label}</p>
            </div>
          ))}
        </div>
      </Card>

      <div className="grid gap-6 xl:grid-cols-[1fr_0.9fr]">
        <Card className="space-y-5">
          <div>
            <p className="eyebrow">Source</p>
            <h2 className="mt-1 text-xl font-semibold text-white">Project input</h2>
          </div>

          <label className="block">
            <span className="mb-2 block text-sm text-slate-400">Project path</span>
            <input
              className="input-shell font-mono"
              value={projectPath}
              onChange={(event) => setProjectPath(event.target.value)}
              placeholder="C:\Users\Akarsh Jha\Desktop\my_agent_system"
            />
          </label>

          <label className="block">
            <span className="mb-2 block text-sm text-slate-400">Framework override</span>
            <select className="input-shell" value={frameworkOverride} onChange={(event) => setFrameworkOverride(event.target.value)}>
              {frameworks.map((item) => (
                <option key={item.label} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>

          {error ? <div className="rounded-3xl border border-rose-400/20 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">{error}</div> : null}

          <button className="primary-button w-full" disabled={loading} onClick={handleSubmit}>
            <FolderSearch className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            {loading ? 'Scanning and analyzing' : 'Scan project'}
          </button>

          <p className="text-sm leading-6 text-slate-400">
            The scanner walks Python files only, extracts structure, and sends summaries to the local LLM. Your project code is not executed. For normal setups, prefer the PyPI import flow from the welcome page.
          </p>
        </Card>

        <Card className="space-y-5">
          <div>
            <p className="eyebrow">Activation</p>
            <h2 className="mt-1 text-xl font-semibold text-white">What this creates</h2>
          </div>
          <div className="space-y-3">
            <div className="rounded-3xl border border-white/10 bg-white/5 p-4">
              <div className="flex items-center gap-3">
                <Sparkles className="h-5 w-5 text-cyan-300" />
                <div>
                  <p className="font-semibold text-white">Framework-aware connector</p>
                  <p className="text-sm text-slate-400">Generated from the detected orchestration style.</p>
                </div>
              </div>
            </div>
            <div className="rounded-3xl border border-white/10 bg-white/5 p-4">
              <div className="flex items-center gap-3">
                <Bot className="h-5 w-5 text-cyan-300" />
                <div>
                  <p className="font-semibold text-white">Agent and tool discovery</p>
                  <p className="text-sm text-slate-400">Stored alongside framework metadata in the local project registry.</p>
                </div>
              </div>
            </div>
            <div className="rounded-3xl border border-white/10 bg-white/5 p-4">
              <div className="flex items-center gap-3">
                <FileCode2 className="h-5 w-5 text-cyan-300" />
                <div>
                  <p className="font-semibold text-white">Connector preview</p>
                  <p className="text-sm text-slate-400">You can inspect the generated import path before wiring it into the app.</p>
                </div>
              </div>
            </div>
          </div>
        </Card>
      </div>

      {analysis ? (
        <div className="grid gap-6 xl:grid-cols-[0.92fr_1.08fr]">
          <Card className="space-y-5">
            <div>
              <p className="eyebrow">Analysis</p>
              <h2 className="mt-1 text-xl font-semibold text-white">Detected architecture</h2>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div className="rounded-3xl border border-white/10 bg-white/5 p-4">
                <p className="eyebrow">Framework</p>
                <p className="mt-3 text-lg font-semibold capitalize text-white">{analysis.framework || 'unknown'}</p>
                <p className="mt-1 text-sm text-slate-400">{Math.round((analysis.framework_confidence || 0) * 100)}% confidence</p>
              </div>
              <div className="rounded-3xl border border-white/10 bg-white/5 p-4">
                <p className="eyebrow">LLM Provider</p>
                <p className="mt-3 text-lg font-semibold capitalize text-white">{analysis.llm_provider || 'unknown'}</p>
                <p className="mt-1 text-sm text-slate-400">{analysis.communication_pattern || 'Flow not inferred yet'}</p>
              </div>
            </div>

            <div className="rounded-3xl border border-white/10 bg-slate-950/50 p-4">
              <p className="eyebrow">Summary</p>
              <p className="mt-3 text-sm leading-6 text-slate-300">{analysis.summary}</p>
            </div>

            <div>
              <div className="mb-3 flex items-center gap-2 text-sm font-medium text-slate-300">
                <Bot className="h-4 w-4 text-cyan-300" />
                Agents
              </div>
              <div className="space-y-3">
                {(analysis.agents || []).map((agent, index) => (
                  <div key={`${agent.name}-${index}`} className="rounded-3xl border border-white/10 bg-white/5 p-4">
                    <p className="font-semibold text-white">{agent.name}</p>
                    <p className="mt-1 text-sm text-slate-400">{agent.role || agent.class_name || 'Role not inferred'}</p>
                    {agent.tools?.length ? <p className="mt-2 text-xs text-cyan-200">{agent.tools.join(', ')}</p> : null}
                  </div>
                ))}
              </div>
            </div>

            <div>
              <div className="mb-3 flex items-center gap-2 text-sm font-medium text-slate-300">
                <Wrench className="h-4 w-4 text-cyan-300" />
                Tools
              </div>
              <div className="flex flex-wrap gap-2">
                {(analysis.tools || []).length ? (
                  analysis.tools.map((tool) => (
                    <span key={tool} className="rounded-full border border-cyan-400/20 bg-cyan-400/10 px-3 py-1 text-xs text-cyan-100">
                      {tool}
                    </span>
                  ))
                ) : (
                  <span className="text-sm text-slate-500">No explicit tools discovered.</span>
                )}
              </div>
            </div>
          </Card>

          <Card className="space-y-5">
            <div>
              <p className="eyebrow">Connector</p>
              <h2 className="mt-1 text-xl font-semibold text-white">Generated output</h2>
            </div>

            <div className="rounded-3xl border border-white/10 bg-white/5 p-4">
              <p className="text-sm text-slate-400">Saved to</p>
              <p className="mt-2 truncate font-mono text-sm text-cyan-300">{result.connector_path}</p>
            </div>

            <pre className="max-h-[28rem] overflow-auto rounded-[28px] border border-white/10 bg-slate-950/70 p-5 font-mono text-xs leading-6 text-cyan-100">
              {result.connector_preview}
            </pre>

            <div className="rounded-[28px] border border-emerald-400/20 bg-emerald-500/10 p-5">
              <div className="flex items-center gap-3">
                <CheckCircle2 className="h-5 w-5 text-emerald-300" />
                <div>
                  <p className="font-semibold text-white">Activation steps</p>
                  <p className="text-sm text-slate-300">Import the connector first, then run your agent system normally.</p>
                </div>
              </div>
              <pre className="mt-4 overflow-auto rounded-2xl border border-white/10 bg-slate-950/60 p-4 font-mono text-xs text-cyan-100">
                {activationSnippet}
              </pre>
            </div>

            <div className="flex flex-wrap gap-3">
              <Link className="primary-button" to="/projects">
                See project registry
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link className="secondary-button" to="/sessions">
                Open sessions
              </Link>
            </div>
          </Card>
        </div>
      ) : null}
    </div>
  );
}
