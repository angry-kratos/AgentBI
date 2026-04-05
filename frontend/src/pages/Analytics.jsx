import React, { useEffect, useState } from 'react';
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Info, Loader2, TimerReset, Wallet } from 'lucide-react';
import { getAgentScorecards, getAnalytics, getModelScorecards, getSessions, getTTFTAnalytics } from '../services/api';
import { Card, EmptyState, PageIntro } from '../components/ui';

export default function Analytics() {
  const [scope, setScope] = useState('global');
  const [selectedSession, setSelectedSession] = useState(null);
  const [sessions, setSessions] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [ttft, setTtft] = useState(null);
  const [agents, setAgents] = useState([]);
  const [models, setModels] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getSessions({ limit: 50 }).then((d) => setSessions(d.sessions || [])).catch(() => {});
  }, []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    Promise.all([
      getAnalytics(scope, selectedSession),
      getTTFTAnalytics(),
      getAgentScorecards(),
      getModelScorecards(),
    ])
      .then(([analyticsRes, ttftRes, agentsRes, modelsRes]) => {
        if (!active) return;
        setAnalytics(analyticsRes);
        setTtft(ttftRes);
        setAgents(agentsRes.agents || []);
        setModels(modelsRes.models || []);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [scope, selectedSession]);

  if (loading || !analytics || !ttft) {
    return (
      <div className="flex items-center justify-center h-64 text-slate-400">
        <Loader2 size={24} className="animate-spin mr-2" /> Loading analytics...
      </div>
    );
  }

  const lacksModelTelemetry = models.length === 0 && analytics.total_tokens === 0;

  return (
    <div className="space-y-6">
      <PageIntro
        eyebrow="Analytics"
        title="Latency, cost, and agent scorecards"
        description="This page is most useful once AgentBI is capturing LLM spans. For manual-only runs, focus on the agent scorecards and session explorer first."
      />

      {lacksModelTelemetry ? (
        <Card className="border-amber-400/20 bg-amber-500/10">
          <div className="flex items-start gap-3">
            <Info className="mt-0.5 h-5 w-5 text-amber-300" />
            <div>
              <p className="text-sm font-semibold text-white">No model telemetry captured yet</p>
              <p className="mt-1 text-sm text-slate-300">
                The current banking-system run is mostly manual orchestration tracing, so token, model, TTFT, and spend views stay sparse until instrumented LLM calls are present.
              </p>
            </div>
          </div>
        </Card>
      ) : null}

      <Card className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex gap-2">
          <button
            onClick={() => { setScope('global'); setSelectedSession(null); }}
            className={scope === 'global' ? 'primary-button' : 'secondary-button'}
          >
            Global analytics
          </button>
          <button
            onClick={() => setScope('session')}
            className={scope === 'session' ? 'primary-button' : 'secondary-button'}
          >
            Session analytics
          </button>
        </div>
        {scope === 'session' ? (
          <select
            value={selectedSession || ''}
            onChange={(e) => setSelectedSession(e.target.value || null)}
            className="rounded-2xl border border-white/10 bg-slate-950/70 px-4 py-2 text-sm text-white"
          >
            <option value="">All Sessions</option>
            {sessions.map((session) => (
              <option key={session.session_id} value={session.session_id}>
                {session.session_id.slice(0, 8)} - {session.status}
              </option>
            ))}
          </select>
        ) : null}
      </Card>

      <div className="grid gap-4 md:grid-cols-4">
        <Card><p className="eyebrow">Total Cost</p><p className="mt-4 text-3xl font-semibold text-white">${analytics.total_cost.toFixed(2)}</p></Card>
        <Card><p className="eyebrow">Active Agents</p><p className="mt-4 text-3xl font-semibold text-white">{analytics.active_agents}</p></Card>
        <Card><p className="eyebrow">Total Tokens</p><p className="mt-4 text-3xl font-semibold text-white">{analytics.total_tokens.toLocaleString()}</p></Card>
        <Card><p className="eyebrow">Average TTFT</p><p className="mt-4 text-3xl font-semibold text-white">{ttft.summary.avg_ttft_ms != null ? `${Math.round(ttft.summary.avg_ttft_ms)}ms` : 'n/a'}</p></Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <Card>
          <div className="mb-5 flex items-center justify-between">
            <div>
              <p className="eyebrow">TTFT</p>
              <h2 className="mt-1 text-xl font-semibold text-white">Distribution</h2>
            </div>
            <div className="text-right text-xs text-slate-400">
              <p>Best {ttft.summary.best_ttft_ms != null ? `${Math.round(ttft.summary.best_ttft_ms)}ms` : 'n/a'}</p>
              <p>Worst {ttft.summary.worst_ttft_ms != null ? `${Math.round(ttft.summary.worst_ttft_ms)}ms` : 'n/a'}</p>
            </div>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={ttft.distribution}>
                <CartesianGrid stroke="rgba(148,163,184,0.1)" vertical={false} />
                <XAxis dataKey="time" tick={{ fill: '#64748b', fontSize: 11 }} tickLine={false} axisLine={false} />
                <YAxis tick={{ fill: '#64748b', fontSize: 11 }} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={{ background: '#020617', border: '1px solid rgba(148,163,184,0.15)', borderRadius: '18px' }} />
                <Area type="monotone" dataKey="avg_ttft_ms" stroke="#f59e0b" strokeWidth={2.5} fill="rgba(245, 158, 11, 0.18)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <div className="mb-5 flex items-center justify-between">
            <div>
              <p className="eyebrow">Models</p>
              <h2 className="mt-1 text-xl font-semibold text-white">Streaming leaderboard</h2>
            </div>
            <TimerReset className="h-5 w-5 text-cyan-300" />
          </div>
          <div className="space-y-3">
            {ttft.leaderboard.length === 0 ? (
              <EmptyState title="No TTFT data" description="Streaming traces will populate the leaderboard." />
            ) : (
              ttft.leaderboard.slice(0, 6).map((entry) => (
                <div key={`${entry.provider}-${entry.model}`} className="rounded-3xl border border-white/10 bg-white/5 p-4">
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="font-semibold text-white">{entry.model}</p>
                      <p className="mt-1 text-sm text-slate-400">{entry.provider} · {entry.llm_calls} calls</p>
                    </div>
                    <div className="text-right text-xs text-slate-400">
                      <p>{entry.avg_ttft_ms ? `${Math.round(entry.avg_ttft_ms)}ms TTFT` : 'TTFT n/a'}</p>
                      <p>{entry.avg_generation_ms ? `${Math.round(entry.avg_generation_ms)}ms gen` : 'gen n/a'}</p>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <Card>
          <div className="mb-5 flex items-center justify-between">
            <div>
              <p className="eyebrow">Agents</p>
              <h2 className="mt-1 text-xl font-semibold text-white">Scorecards</h2>
            </div>
            <Wallet className="h-5 w-5 text-cyan-300" />
          </div>
          {agents.length === 0 ? (
            <EmptyState title="No agent KPI rows" description="Run traced agents to populate scorecards." />
          ) : (
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={agents.slice(0, 8)} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
                  <CartesianGrid stroke="rgba(148,163,184,0.1)" vertical={false} />
                  <XAxis dataKey="agent_name" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} angle={-20} textAnchor="end" height={50} />
                  <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ background: '#020617', border: '1px solid rgba(148,163,184,0.15)', borderRadius: '18px' }} />
                  <Bar dataKey="runs" radius={[10, 10, 0, 0]} fill="#38bdf8" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card>
          <div className="mb-5 flex items-center justify-between">
            <div>
              <p className="eyebrow">Spend</p>
              <h2 className="mt-1 text-xl font-semibold text-white">Model cost profile</h2>
            </div>
            <Wallet className="h-5 w-5 text-cyan-300" />
          </div>
          {models.length === 0 ? (
            <EmptyState title="No model KPI rows" description="Run LLM calls to populate model comparisons." />
          ) : (
            <div className="space-y-3">
              {models.slice(0, 6).map((model) => (
                <div key={`${model.provider}-${model.model_name}`} className="rounded-3xl border border-white/10 bg-white/5 p-4">
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="font-semibold text-white">{model.model_name}</p>
                      <p className="mt-1 text-sm text-slate-400">{model.provider} · {model.llm_calls} calls · {(model.total_tokens || 0).toLocaleString()} tokens</p>
                    </div>
                    <div className="text-right text-xs text-slate-400">
                      <p>${(model.total_cost || 0).toFixed(4)}</p>
                      <p>{model.avg_ttft_ms ? `${Math.round(model.avg_ttft_ms)}ms TTFT` : 'TTFT n/a'}</p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
