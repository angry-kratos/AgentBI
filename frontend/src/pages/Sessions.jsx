import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowRight, Filter, Search } from 'lucide-react';
import { getSessions } from '../services/api';
import { Card, EmptyState, ErrorState, LoadingState, PageIntro, StatusBadge } from '../components/ui';

function formatDate(ts) {
  if (!ts) return 'No timestamp';
  return new Date(ts).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}

export default function Sessions() {
  const [searchParams] = useSearchParams();
  const projectFilter = searchParams.get('project');
  const [status, setStatus] = useState('all');
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;

    async function load() {
      setLoading(true);
      try {
        const params = { limit: 150 };
        if (status !== 'all') params.status = status;
        if (projectFilter) params.project_id = projectFilter;
        const data = await getSessions(params);
        if (!active) return;
        setSessions(data.sessions || []);
        setError('');
      } catch (err) {
        if (!active) return;
        setError(err.response?.data?.detail || err.message || 'Failed to load sessions');
      } finally {
        if (active) setLoading(false);
      }
    }

    load();
    return () => {
      active = false;
    };
  }, [status, projectFilter]);

  if (loading) return <LoadingState label="Loading sessions..." />;
  if (error) return <ErrorState message={error} />;

  return (
    <div className="space-y-6">
      <PageIntro
        eyebrow="Sessions"
        title="Trace explorer"
        description="Inspect session health, spend, token volume, and drill into individual traces."
      />

      <Card className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex items-center gap-3 text-sm text-slate-400">
          <Search className="h-4 w-4 text-cyan-300" />
          <span>{sessions.length} sessions visible</span>
          {projectFilter ? <span className="rounded-full border border-cyan-400/20 bg-cyan-400/10 px-3 py-1 text-cyan-200">Project filter active</span> : null}
        </div>
        <div className="flex flex-wrap gap-2">
          {['all', 'running', 'completed', 'failed'].map((value) => (
            <button
              key={value}
              onClick={() => setStatus(value)}
              className={status === value ? 'primary-button' : 'secondary-button'}
            >
              <Filter className="h-4 w-4" />
              {value}
            </button>
          ))}
        </div>
      </Card>

      {sessions.length === 0 ? (
        <EmptyState title="No sessions found" description="Run an onboarded system to populate execution sessions." />
      ) : (
        <Card className="overflow-hidden p-0">
          <div className="overflow-x-auto">
            <table className="min-w-full text-left">
              <thead className="border-b border-white/10 bg-white/5 text-xs uppercase tracking-[0.22em] text-slate-500">
                <tr>
                  <th className="px-6 py-4 font-semibold">Session</th>
                  <th className="px-6 py-4 font-semibold">Status</th>
                  <th className="px-6 py-4 font-semibold">Started</th>
                  <th className="px-6 py-4 font-semibold">Project</th>
                  <th className="px-6 py-4 font-semibold">Tokens</th>
                  <th className="px-6 py-4 font-semibold">Cost</th>
                  <th className="px-6 py-4 font-semibold">Health</th>
                  <th className="px-6 py-4" />
                </tr>
              </thead>
              <tbody>
                {sessions.map((session) => (
                  <tr key={session.session_id} className="border-b border-white/10 text-sm text-slate-300 transition hover:bg-white/5">
                    <td className="px-6 py-4 font-mono text-cyan-300">{session.session_id.slice(0, 12)}</td>
                    <td className="px-6 py-4"><StatusBadge value={session.status} /></td>
                    <td className="px-6 py-4 text-slate-400">{formatDate(session.start_time)}</td>
                    <td className="px-6 py-4 font-mono text-xs text-slate-500">{session.project_id || 'unknown'}</td>
                    <td className="px-6 py-4">{(session.total_tokens || 0).toLocaleString()}</td>
                    <td className="px-6 py-4">${(session.total_cost || 0).toFixed(4)}</td>
                    <td className="px-6 py-4">{session.health_score != null ? `${session.health_score}%` : 'Pending'}</td>
                    <td className="px-6 py-4 text-right">
                      <Link className="inline-flex items-center gap-2 text-cyan-300 transition hover:text-cyan-200" to={`/sessions/${session.session_id}`}>
                        Open
                        <ArrowRight className="h-4 w-4" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
