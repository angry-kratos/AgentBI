import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { ArrowRight, Bot, Info, Sparkles, TimerReset, TriangleAlert, Waves } from 'lucide-react';
import {
  getAgentScorecards,
  getOverviewKpis,
  getProjects,
  getSafetyAnomalies,
  getSessions,
  getStats,
  getTTFTAnalytics,
} from '../services/api';
import { Card, EmptyState, LoadingState, PageIntro, StatCard, StatusBadge } from '../components/ui';

function formatCompactNumber(value) {
  return new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 }).format(value || 0);
}

function sessionHeadline(session) {
  return session.primary_agent || session.primary_label || session.project_name || session.project_id || session.session_id.slice(0, 8);
}

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [overview, setOverview] = useState(null);
  const [ttft, setTtft] = useState(null);
  const [agentScorecards, setAgentScorecards] = useState([]);
  const [projects, setProjects] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [anomalies, setAnomalies] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function load() {
      try {
        const [statsRes, overviewRes, ttftRes, agentsRes, projectsRes, sessionsRes, anomalyRes] = await Promise.all([
          getStats(),
          getOverviewKpis(),
          getTTFTAnalytics(),
          getAgentScorecards(),
          getProjects(),
          getSessions({ limit: 8 }),
          getSafetyAnomalies(),
        ]);
        if (!active) return;
        setStats(statsRes);
        setOverview(overviewRes);
        setTtft(ttftRes);
        setAgentScorecards(agentsRes.agents || []);
        setProjects(projectsRes.projects || []);
        setSessions(sessionsRes.sessions || []);
        setAnomalies(anomalyRes.anomalies || []);
      } finally {
        if (active) setLoading(false);
      }
    }

    load();
    const interval = setInterval(load, 15000);
    return () => {
      active = false;
      clearInterval(interval);
    };
  }, []);

  const topSpanTypes = useMemo(() => {
    if (!stats?.span_type_distribution) return [];
    return Object.entries(stats.span_type_distribution)
      .map(([name, count]) => ({ name: name.replace(/_/g, ' '), count }))
      .sort((a, b) => b.count - a.count)
      .slice(0, 5);
  }, [stats]);

  const visibleSessions = useMemo(
    () => sessions.filter((session) => session.span_count > 0 || session.project_name),
    [sessions],
  );

  const instrumentationExplainer = useMemo(() => {
    if ((overview?.total_tokens || 0) > 0 || (overview?.active_models || 0) > 0) return null;
    return 'This run is currently showing manual and orchestration telemetry only. Token, model, and cost charts populate when AgentBI captures instrumented LLM calls.';
  }, [overview]);

  if (loading) return <LoadingState label="Loading overview..." />;
  if (!stats || !overview || !ttft) {
    return <EmptyState title="No telemetry yet" description="Register a project and run it through the package flow to populate the BI surface." />;
  }

  return (
    <div className="space-y-6">
      <PageIntro
        eyebrow="Overview"
        title="Agent BI command center"
        description="Start with Latest sessions, then open one trace. Analytics becomes more useful once model calls and token usage are being captured."
        actions={
          <>
            <Link className="secondary-button" to="/analytics">
              <Waves className="h-4 w-4" />
              TTFT analytics
            </Link>
            <Link className="primary-button" to="/install">
              <Sparkles className="h-4 w-4" />
              Set up package
            </Link>
          </>
        }
      />

      {instrumentationExplainer ? (
        <Card className="border-amber-400/20 bg-amber-500/10">
          <div className="flex items-start gap-3">
            <Info className="mt-0.5 h-5 w-5 text-amber-300" />
            <div>
              <p className="text-sm font-semibold text-white">Why are tokens and cost still zero?</p>
              <p className="mt-1 text-sm text-slate-300">{instrumentationExplainer}</p>
            </div>
          </div>
        </Card>
      ) : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-6">
        <StatCard label="Tracked Sessions" value={overview.total_sessions.toLocaleString()} hint={`${overview.total_projects} projects`} tone="accent" />
        <StatCard label="Token Volume" value={formatCompactNumber(overview.total_tokens)} hint="Rollup-backed usage" />
        <StatCard label="Estimated Cost" value={`$${(overview.total_cost || 0).toFixed(2)}`} hint="Session KPI totals" />
        <StatCard label="Average TTFT" value={overview.avg_ttft_ms != null ? `${overview.avg_ttft_ms.toFixed(0)}ms` : 'n/a'} hint="Streaming first token latency" />
        <StatCard label="Anomaly Rate" value={`${overview.anomaly_rate.toFixed(1)}%`} hint={`${anomalies.length} recent findings`} />
        <StatCard label="Active Models" value={overview.active_models.toLocaleString()} hint={`${overview.active_agents} active agents`} />
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.5fr_1fr]">
        <Card>
          <div className="mb-5 flex items-center justify-between">
            <div>
              <p className="eyebrow">Latency</p>
              <h2 className="mt-1 text-xl font-semibold text-white">TTFT distribution</h2>
            </div>
            <span className="rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs text-slate-400">
              Best {ttft.summary.best_ttft_ms != null ? `${Math.round(ttft.summary.best_ttft_ms)}ms` : 'n/a'}
            </span>
          </div>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={ttft.distribution}>
                <defs>
                  <linearGradient id="ttftFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#f59e0b" stopOpacity={0.35} />
                    <stop offset="100%" stopColor="#f59e0b" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="rgba(148,163,184,0.1)" vertical={false} />
                <XAxis dataKey="time" tick={{ fill: '#64748b', fontSize: 11 }} tickLine={false} axisLine={false} />
                <YAxis tick={{ fill: '#64748b', fontSize: 11 }} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={{ background: '#020617', border: '1px solid rgba(148,163,184,0.15)', borderRadius: '18px' }} />
                <Area type="monotone" dataKey="avg_ttft_ms" stroke="#f59e0b" strokeWidth={2.5} fill="url(#ttftFill)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="flex flex-col">
          <div className="mb-5 flex items-center justify-between">
            <div>
              <p className="eyebrow">Now</p>
              <h2 className="mt-1 text-xl font-semibold text-white">Recent anomalies</h2>
            </div>
            <Link className="text-sm text-cyan-300 transition hover:text-cyan-200" to="/safety">
              Open center
            </Link>
          </div>
          <div className="space-y-3">
            {anomalies.length === 0 ? (
              <div className="rounded-3xl border border-emerald-500/15 bg-emerald-500/5 p-5 text-sm text-emerald-200">
                No active anomaly findings. Detector-hit storage is clean.
              </div>
            ) : (
              anomalies.slice(0, 4).map((item, index) => (
                <div key={`${item.session_id}-${index}`} className="rounded-3xl border border-white/10 bg-white/5 p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-start gap-3">
                      <div className="mt-0.5 rounded-2xl bg-rose-500/12 p-2 text-rose-300">
                        <TriangleAlert className="h-4 w-4" />
                      </div>
                      <div>
                        <p className="text-sm font-semibold text-white">{item.detector?.replace(/_/g, ' ')}</p>
                        <p className="mt-1 text-sm text-slate-400">{item.description}</p>
                      </div>
                    </div>
                    <StatusBadge value={item.severity?.toLowerCase()} />
                  </div>
                </div>
              ))
            )}
          </div>
        </Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.1fr_1fr]">
        <Card>
          <div className="mb-5 flex items-center justify-between">
            <div>
              <p className="eyebrow">Agents</p>
              <h2 className="mt-1 text-xl font-semibold text-white">Scorecards</h2>
            </div>
            <Link className="text-sm text-cyan-300 transition hover:text-cyan-200" to="/analytics">
              Deep analytics
            </Link>
          </div>
          {agentScorecards.length === 0 ? (
            <EmptyState title="No agent KPIs" description="Run a traced workflow to populate scorecards." />
          ) : (
            <div className="space-y-3">
              {agentScorecards.slice(0, 5).map((agent) => (
                <div key={agent.agent_name} className="rounded-3xl border border-white/10 bg-white/5 p-4">
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="font-semibold text-white">{agent.agent_name}</p>
                      <p className="mt-1 text-sm text-slate-400">
                        {agent.runs} runs, {(agent.total_tokens || 0).toLocaleString()} tokens, ${(agent.total_cost || 0).toFixed(4)}
                      </p>
                    </div>
                    <div className="text-right text-xs text-slate-400">
                      <p>{agent.avg_latency_ms != null ? `${Math.round(agent.avg_latency_ms)}ms avg` : 'latency n/a'}</p>
                      <p>{agent.avg_ttft_ms != null ? `${Math.round(agent.avg_ttft_ms)}ms TTFT` : 'TTFT n/a'}</p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card>
          <div className="mb-5 flex items-center justify-between">
            <div>
              <p className="eyebrow">Execution mix</p>
              <h2 className="mt-1 text-xl font-semibold text-white">Span shape</h2>
            </div>
            <span className="text-sm text-slate-500">{stats.total_spans.toLocaleString()} total spans</span>
          </div>
          {topSpanTypes.length === 0 ? (
            <EmptyState title="No span data" description="Run a traced session to see the execution mix." />
          ) : (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={topSpanTypes}>
                  <CartesianGrid stroke="rgba(148,163,184,0.1)" vertical={false} />
                  <XAxis dataKey="name" tick={{ fill: '#64748b', fontSize: 11 }} tickLine={false} axisLine={false} />
                  <YAxis tick={{ fill: '#64748b', fontSize: 11 }} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={{ background: '#020617', border: '1px solid rgba(148,163,184,0.15)', borderRadius: '18px' }} />
                  <Bar dataKey="count" radius={[10, 10, 0, 0]} fill="#38bdf8" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <Card>
          <div className="mb-5 flex items-center justify-between">
            <div>
              <p className="eyebrow">Feed</p>
              <h2 className="mt-1 text-xl font-semibold text-white">Latest sessions</h2>
            </div>
            <Link className="text-sm text-cyan-300 transition hover:text-cyan-200" to="/sessions">
              View all
            </Link>
          </div>
          <div className="space-y-3">
            {visibleSessions.length === 0 ? (
              <EmptyState title="No sessions yet" description="Once an onboarded project runs, each execution will appear here." />
            ) : (
              visibleSessions.map((session) => (
                <Link
                  key={session.session_id}
                  to={`/sessions/${session.session_id}`}
                  className="flex items-center justify-between rounded-3xl border border-white/10 bg-white/5 p-4 transition hover:border-cyan-400/25 hover:bg-white/10"
                >
                  <div>
                    <div className="flex items-center gap-3">
                      <p className="text-sm font-semibold text-white">{sessionHeadline(session)}</p>
                      <StatusBadge value={session.status} />
                    </div>
                    <p className="mt-2 text-sm text-slate-400">
                      {session.project_name || session.project_id || 'Unknown project'} · {session.span_count || 0} spans · {(session.total_tokens || 0).toLocaleString()} tokens · ${(session.total_cost || 0).toFixed(4)}
                    </p>
                    <p className="mt-1 font-mono text-xs text-slate-500">{session.session_id.slice(0, 12)}</p>
                  </div>
                  <ArrowRight className="h-4 w-4 text-slate-500" />
                </Link>
              ))
            )}
          </div>
        </Card>

        <Card>
          <div className="mb-5 flex items-center justify-between">
            <div>
              <p className="eyebrow">Projects</p>
              <h2 className="mt-1 text-xl font-semibold text-white">Tracked codebases</h2>
            </div>
            <Link className="text-sm text-cyan-300 transition hover:text-cyan-200" to="/projects">
              Registry
            </Link>
          </div>
          <div className="space-y-3">
            {projects.length === 0 ? (
              <EmptyState title="No tracked projects" description="Register a project or onboard an existing codebase." />
            ) : (
              projects.slice(0, 4).map((project) => (
                <div key={project.project_id} className="rounded-3xl border border-white/10 bg-white/5 p-4">
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="font-semibold text-white">{project.name}</p>
                      <p className="mt-1 text-sm capitalize text-slate-400">{project.framework || 'unknown'} / {project.llm_provider || 'unknown'}</p>
                    </div>
                    <Bot className="h-5 w-5 text-cyan-300" />
                  </div>
                  <p className="mt-3 truncate font-mono text-xs text-slate-500">{project.connector_path || project.path}</p>
                </div>
              ))
            )}
          </div>
          <div className="mt-5 rounded-3xl border border-white/10 bg-white/5 p-4">
            <div className="flex items-center gap-3">
              <TimerReset className="h-5 w-5 text-cyan-300" />
              <div>
                <p className="text-sm font-semibold text-white">Average session duration</p>
                <p className="text-sm text-slate-400">
                  {overview.avg_session_duration_ms ? `${Math.round(overview.avg_session_duration_ms / 1000)}s from rollups` : 'n/a'}
                </p>
              </div>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}
