import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  Bot,
  FolderKanban,
  HardDrive,
  Package,
  Sparkles,
  Wand2,
} from 'lucide-react';
import { getOverviewKpis, getProjects, getSessions } from '../services/api';
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui';

const quickstartSnippet = `pip install agent-bi

import agentbi

agentbi.init(project_name="my-agent-system", auto_instrument=True)`;

const modeCards = [
  {
    icon: Package,
    title: 'Low-friction runtime',
    body: 'Start with agentbi.init(...) or agentbi run -- <command> and get local telemetry without restructuring your repo.',
  },
  {
    icon: Bot,
    title: 'Manual semantic tracing',
    body: 'Use decorators for orchestrators, agents, and tools when you want richer traces across multi-agent boundaries.',
  },
  {
    icon: Wand2,
    title: 'Advanced onboarding',
    body: 'Scan an existing codebase and generate a connector when you need a best-effort assisted path for a legacy repo.',
  },
];

function getDeviceLabel() {
  if (typeof window === 'undefined') return 'This device';
  const platform = navigator.userAgentData?.platform || navigator.platform || 'Local workstation';
  return `This device · ${platform}`;
}

function getDeviceFingerprint() {
  if (typeof window === 'undefined') return 'local-workspace';
  const key = 'agentbi-device-id';
  const current = window.localStorage.getItem(key);
  if (current) return current;
  const generated = typeof crypto !== 'undefined' && crypto.randomUUID
    ? crypto.randomUUID().slice(0, 8)
    : Math.random().toString(36).slice(2, 10);
  window.localStorage.setItem(key, generated);
  return generated;
}

function sessionTitle(session) {
  return session.primary_agent || session.primary_label || `${session.project_name || session.project_id || 'Unknown project'} run`;
}

function sessionSubtitle(session) {
  const parts = [
    session.project_name || 'Unknown project',
    `${session.span_count || 0} spans`,
    `${(session.total_tokens || 0).toLocaleString()} tokens`,
  ];
  if (session.contains_instrumented_llm) {
    parts.push(`${session.llm_call_count} LLM call${session.llm_call_count === 1 ? '' : 's'}`);
  } else {
    parts.push('manual trace only');
  }
  return parts.join(' · ');
}

export default function Welcome() {
  const [projects, setProjects] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;

    async function load() {
      try {
        const [projectRes, sessionRes, overviewRes] = await Promise.all([
          getProjects(),
          getSessions({ limit: 20 }),
          getOverviewKpis(),
        ]);
        if (!active) return;
        setProjects(projectRes.projects || []);
        setSessions(
          (sessionRes.sessions || []).filter(
            (session) => session.project_name || session.span_count > 0,
          ),
        );
        setOverview(overviewRes);
        setError('');
      } catch (err) {
        if (!active) return;
        setError(err.response?.data?.detail || err.message || 'Failed to load workspace');
      } finally {
        if (active) setLoading(false);
      }
    }

    load();
    return () => {
      active = false;
    };
  }, []);

  const recentSessions = useMemo(() => sessions.slice(0, 6), [sessions]);
  const instrumentedProjects = useMemo(
    () => new Set(sessions.filter((session) => session.contains_instrumented_llm).map((session) => session.project_id)),
    [sessions],
  );

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950">
        <LoadingState label="Loading local workspace..." />
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-slate-950 p-6">
        <ErrorState title="Workspace unavailable" message={error} />
      </div>
    );
  }

  return (
    <div className="relative min-h-screen overflow-hidden bg-[radial-gradient(circle_at_top_left,_rgba(58,215,255,0.15),_transparent_28%),radial-gradient(circle_at_bottom_right,_rgba(16,185,129,0.12),_transparent_26%),linear-gradient(180deg,_#020617_0%,_#08111c_52%,_#0f172a_100%)] text-white">
      <div className="pointer-events-none absolute inset-0 bg-grid-pattern opacity-25" />

      <div className="relative mx-auto flex min-h-screen max-w-7xl flex-col px-6 py-8 lg:px-8">
        <header className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-cyan-400 text-slate-950 shadow-lg shadow-cyan-400/25">
              <Bot className="h-6 w-6" />
            </div>
            <div>
              <p className="eyebrow text-cyan-200/80">AgentBI</p>
              <h1 className="text-xl font-semibold">Local-first workspace</h1>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <Link className="secondary-button" to="/sessions">
              <Activity className="h-4 w-4" />
              Sessions
            </Link>
            <Link className="secondary-button" to="/projects">
              <FolderKanban className="h-4 w-4" />
              Projects
            </Link>
            <Link className="primary-button" to="/dashboard">
              Open console
            </Link>
          </div>
        </header>

        <main className="flex-1 py-8">
          <div className="grid gap-6 xl:grid-cols-[1.15fr_0.85fr]">
            <section className="space-y-6">
              <div className="panel overflow-hidden border-cyan-400/20 bg-gradient-to-br from-cyan-400/12 via-slate-950/70 to-slate-950/60">
                <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
                  <div>
                    <div className="inline-flex items-center gap-2 rounded-full border border-cyan-400/20 bg-cyan-400/10 px-4 py-2 text-xs font-semibold uppercase tracking-[0.24em] text-cyan-100">
                      <HardDrive className="h-3.5 w-3.5" />
                      Device-based local workspace
                    </div>
                    <h2 className="mt-6 text-4xl font-semibold tracking-tight text-white lg:text-5xl">
                      Start from this device, then open the projects that are already talking to AgentBI.
                    </h2>
                    <p className="mt-4 max-w-3xl text-base leading-7 text-slate-300">
                      No passwords, no cloud account, no mystery first screen. This workspace belongs to the current machine and shows the local projects, recent sessions, and next setup actions in one place.
                    </p>
                  </div>

                  <div className="min-w-[250px] rounded-[28px] border border-white/10 bg-slate-950/65 p-5">
                    <p className="eyebrow text-cyan-200/80">Workspace identity</p>
                    <p className="mt-3 text-lg font-semibold text-white">{getDeviceLabel()}</p>
                    <p className="mt-1 font-mono text-xs text-cyan-200">device/{getDeviceFingerprint()}</p>
                    <div className="mt-5 grid gap-3 sm:grid-cols-3 xl:grid-cols-1">
                      <div>
                        <p className="text-xs uppercase tracking-[0.22em] text-slate-500">Projects</p>
                        <p className="mt-1 text-2xl font-semibold text-white">{projects.length}</p>
                      </div>
                      <div>
                        <p className="text-xs uppercase tracking-[0.22em] text-slate-500">Sessions</p>
                        <p className="mt-1 text-2xl font-semibold text-white">{overview?.total_sessions || 0}</p>
                      </div>
                      <div>
                        <p className="text-xs uppercase tracking-[0.22em] text-slate-500">LLM tokens</p>
                        <p className="mt-1 text-2xl font-semibold text-white">{(overview?.total_tokens || 0).toLocaleString()}</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <div className="panel">
                <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                  <div>
                    <p className="eyebrow">Tracked projects</p>
                    <h3 className="mt-1 text-2xl font-semibold text-white">What is already here</h3>
                    <p className="mt-2 text-sm text-slate-400">
                      Open a project first. If you are new to the UI, this is the cleanest entry point.
                    </p>
                  </div>
                  <Link className="secondary-button" to="/projects">
                    View full registry
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </div>

                {projects.length === 0 ? (
                  <div className="mt-5">
                    <EmptyState
                      title="No tracked projects yet"
                      description="Register a package-based project or onboard an existing codebase to make this workspace useful."
                      action={
                        <Link className="primary-button" to="/install">
                          <Sparkles className="h-4 w-4" />
                          Set up package flow
                        </Link>
                      }
                    />
                  </div>
                ) : (
                  <div className="mt-5 grid gap-4 lg:grid-cols-2">
                    {projects.map((project) => (
                      <div key={project.project_id} className="rounded-[28px] border border-white/10 bg-white/5 p-5">
                        <div className="flex items-start justify-between gap-3">
                          <div>
                            <p className="text-lg font-semibold text-white">{project.name}</p>
                            <p className="mt-1 text-sm capitalize text-slate-400">
                              {project.framework || 'unknown'} / {project.llm_provider || 'unknown'}
                            </p>
                          </div>
                          <StatusBadge value={instrumentedProjects.has(project.project_id) ? 'running' : 'completed'} />
                        </div>
                        <p className="mt-4 truncate rounded-2xl border border-white/10 bg-slate-950/60 px-4 py-3 font-mono text-xs text-slate-400">
                          {project.path}
                        </p>
                        <div className="mt-4 flex flex-wrap gap-3">
                          <Link className="secondary-button" to={`/sessions?project=${project.project_id}`}>
                            Open sessions
                          </Link>
                          <Link className="secondary-button" to="/analytics">
                            Analytics
                          </Link>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="panel">
                <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                  <div>
                    <p className="eyebrow">Recent activity</p>
                    <h3 className="mt-1 text-2xl font-semibold text-white">Best sessions to open first</h3>
                    <p className="mt-2 text-sm text-slate-400">
                      Sessions with real LLM spans are the most informative. Manual traces are still useful for orchestration debugging.
                    </p>
                  </div>
                  <Link className="secondary-button" to="/sessions">
                    Trace explorer
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </div>

                {recentSessions.length === 0 ? (
                  <div className="mt-5">
                    <EmptyState title="No recent sessions" description="Run a traced app and your latest execution sessions will show up here." />
                  </div>
                ) : (
                  <div className="mt-5 space-y-3">
                    {recentSessions.map((session) => (
                      <Link
                        key={session.session_id}
                        to={`/sessions/${session.session_id}`}
                        className="flex items-start justify-between gap-4 rounded-[28px] border border-white/10 bg-white/5 p-5 transition hover:border-cyan-400/25 hover:bg-white/10"
                      >
                        <div>
                          <div className="flex flex-wrap items-center gap-3">
                            <p className="text-sm font-semibold text-white">{sessionTitle(session)}</p>
                            <StatusBadge value={session.status} />
                            {session.contains_instrumented_llm ? (
                              <span className="rounded-full border border-cyan-400/20 bg-cyan-400/10 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.22em] text-cyan-100">
                                LLM telemetry
                              </span>
                            ) : null}
                          </div>
                          <p className="mt-2 text-sm text-slate-400">{sessionSubtitle(session)}</p>
                          <p className="mt-2 font-mono text-xs text-slate-500">{session.session_id.slice(0, 12)}</p>
                        </div>
                        <ArrowRight className="mt-1 h-4 w-4 text-slate-500" />
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            </section>

            <aside className="space-y-6">
              <div className="panel border-cyan-400/20 bg-cyan-400/8">
                <p className="eyebrow text-cyan-200/80">Primary path</p>
                <h3 className="mt-2 text-2xl font-semibold text-white">Set up a project the easy way</h3>
                <p className="mt-3 text-sm leading-6 text-slate-300">
                  AgentBI is simplest when you start with the runtime-first path. Onboarding is still here, but it is the advanced option, not the first thing every user should click.
                </p>
                <pre className="mt-5 overflow-auto rounded-[28px] border border-white/10 bg-slate-950/75 p-5 font-mono text-xs leading-6 text-cyan-100">
                  {quickstartSnippet}
                </pre>
                <div className="mt-5 flex flex-wrap gap-3">
                  <Link className="primary-button" to="/install">
                    <Package className="h-4 w-4" />
                    Package setup
                  </Link>
                  <Link className="secondary-button" to="/dashboard">
                    Open dashboard
                  </Link>
                </div>
              </div>

              <div className="panel">
                <p className="eyebrow">What AgentBI tracks</p>
                <h3 className="mt-2 text-2xl font-semibold text-white">Three integration modes</h3>
                <div className="mt-5 space-y-3">
                  {modeCards.map((card) => (
                    <div key={card.title} className="rounded-[24px] border border-white/10 bg-white/5 p-4">
                      <div className="flex items-center gap-3">
                        <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-cyan-400/10 text-cyan-300">
                          <card.icon className="h-4 w-4" />
                        </div>
                        <p className="font-semibold text-white">{card.title}</p>
                      </div>
                      <p className="mt-3 text-sm leading-6 text-slate-400">{card.body}</p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="panel">
                <p className="eyebrow">Onboarding</p>
                <h3 className="mt-2 text-2xl font-semibold text-white">Need help with an existing repo?</h3>
                <p className="mt-3 text-sm leading-6 text-slate-400">
                  Use AI-assisted onboarding when you want AgentBI to inspect a codebase, infer its framework, and generate a connector preview. It is helpful, but still best-effort.
                </p>
                <div className="mt-5 flex flex-wrap gap-3">
                  <Link className="secondary-button" to="/onboard">
                    <Wand2 className="h-4 w-4" />
                    Start onboarding
                  </Link>
                </div>
              </div>

              <div className="panel">
                <p className="eyebrow">Tokens and cost</p>
                <h3 className="mt-2 text-2xl font-semibold text-white">Why some runs look richer than others</h3>
                <p className="mt-3 text-sm leading-6 text-slate-400">
                  Manual orchestration tracing gives you agent boundaries, tool flow, and execution structure. Token counts, model names, TTFT, and cost appear when the underlying LLM provider path is instrumented.
                </p>
                <div className="mt-4 rounded-[24px] border border-white/10 bg-slate-950/60 p-4 text-sm text-slate-300">
                  Current workspace totals: {(overview?.total_tokens || 0).toLocaleString()} tokens across {overview?.active_models || 0} active models.
                </div>
              </div>
            </aside>
          </div>
        </main>
      </div>
    </div>
  );
}
