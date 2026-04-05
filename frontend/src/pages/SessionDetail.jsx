import React, { useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, ArrowRightLeft, Braces, Info, PlayCircle, Sparkles, TriangleAlert } from 'lucide-react';
import {
  getSessionDetail,
  getSessionDiagnosis,
  getSessionEvents,
  getSessionSpans,
  triggerDiagnosis,
} from '../services/api';
import { Card, EmptyState, ErrorState, LoadingState, PageIntro, StatusBadge } from '../components/ui';

function formatTime(ts) {
  if (!ts) return 'No timestamp';
  return new Date(ts).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

function spanLabel(span) {
  return span.attributes?.['agent.name'] || span.attributes?.agent_name || span.attributes?.function || span.attributes?.['gen_ai.request.model'] || span.attributes?.model || span.span_type;
}

export default function SessionDetail() {
  const { sessionId } = useParams();
  const [session, setSession] = useState(null);
  const [spans, setSpans] = useState([]);
  const [events, setEvents] = useState([]);
  const [diagnosis, setDiagnosis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [activeSpanId, setActiveSpanId] = useState(null);
  const [diagnosing, setDiagnosing] = useState(false);

  useEffect(() => {
    let active = true;

    async function load() {
      try {
        const [sessionRes, spansRes, eventsRes, diagnosisRes] = await Promise.all([
          getSessionDetail(sessionId),
          getSessionSpans(sessionId),
          getSessionEvents(sessionId),
          getSessionDiagnosis(sessionId),
        ]);
        if (!active) return;
        setSession(sessionRes);
        setSpans(spansRes.spans || []);
        setEvents(eventsRes.events || []);
        setDiagnosis(diagnosisRes);
        setActiveSpanId((spansRes.spans || [])[0]?.span_id || null);
      } catch (err) {
        if (!active) return;
        setError(err.response?.data?.detail || err.message || 'Failed to load session');
      } finally {
        if (active) setLoading(false);
      }
    }

    load();
    return () => {
      active = false;
    };
  }, [sessionId]);

  const activeSpan = useMemo(
    () => spans.find((span) => span.span_id === activeSpanId) || spans[0] || null,
    [activeSpanId, spans],
  );

  const flaggedSpanIds = useMemo(
    () => new Set((diagnosis?.findings || []).flatMap((finding) => finding.nodes || [])),
    [diagnosis],
  );

  async function handleDiagnose() {
    setDiagnosing(true);
    try {
      await triggerDiagnosis(sessionId);
      const refreshed = await getSessionDiagnosis(sessionId);
      setDiagnosis(refreshed);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Diagnosis failed');
    } finally {
      setDiagnosing(false);
    }
  }

  if (loading) return <LoadingState label="Loading session trace..." />;
  if (error) return <ErrorState message={error} />;
  if (!session) return <EmptyState title="Session not found" description="The requested session could not be loaded." />;

  return (
    <div className="space-y-6">
      <PageIntro
        eyebrow="Session Detail"
        title={session.primary_agent || session.primary_label || `Trace ${sessionId.slice(0, 12)}`}
        description={`${session.project_name || session.project_id || 'Unknown project'} · ${session.span_count || 0} spans · ${(session.total_tokens || 0).toLocaleString()} total tokens · $${(session.total_cost || 0).toFixed(4)} cost`}
        actions={
          <>
            <Link className="secondary-button" to="/sessions">
              <ArrowLeft className="h-4 w-4" />
              Back to sessions
            </Link>
            <button className="primary-button" disabled={diagnosing} onClick={handleDiagnose}>
              <Sparkles className={`h-4 w-4 ${diagnosing ? 'animate-spin' : ''}`} />
              {diagnosing ? 'Running diagnosis' : 'Run diagnosis'}
            </button>
          </>
        }
      />

      {!session.contains_instrumented_llm ? (
        <Card className="border-amber-400/20 bg-amber-500/10">
          <div className="flex items-start gap-3">
            <Info className="mt-0.5 h-5 w-5 text-amber-300" />
            <div>
              <p className="text-sm font-semibold text-white">This session contains orchestration traces, not LLM usage metrics</p>
              <p className="mt-1 text-sm text-slate-300">
                AgentBI captured the agent and operation boundaries here, but no instrumented LLM spans were emitted, so TTFT, token, and model fields stay empty.
              </p>
            </div>
          </div>
        </Card>
      ) : null}

      <div className="grid gap-4 md:grid-cols-4">
        <Card><p className="eyebrow">Status</p><div className="mt-4"><StatusBadge value={session.status} /></div></Card>
        <Card><p className="eyebrow">Health</p><p className="mt-4 text-3xl font-semibold text-white">{session.health_score != null ? `${session.health_score}%` : 'Pending'}</p></Card>
        <Card>
          <p className="eyebrow">Project</p>
          <p className="mt-4 truncate text-sm font-semibold text-white">{session.project_name || 'Unknown project'}</p>
          <p className="mt-1 truncate font-mono text-xs text-cyan-300">{session.project_id || 'unknown'}</p>
        </Card>
        <Card><p className="eyebrow">Window</p><p className="mt-4 text-sm text-slate-300">{formatTime(session.start_time)}</p></Card>
      </div>

      {diagnosis?.findings?.length ? (
        <Card className="border-rose-400/15 bg-rose-500/5">
          <div className="mb-4 flex items-center gap-3">
            <TriangleAlert className="h-5 w-5 text-rose-300" />
            <div>
              <p className="eyebrow text-rose-200/80">Diagnosis findings</p>
              <h2 className="text-lg font-semibold text-white">Detected anomalies</h2>
            </div>
          </div>
          <div className="grid gap-3 lg:grid-cols-2">
            {diagnosis.findings.map((finding, index) => (
              <div key={`${finding.detector}-${index}`} className="rounded-3xl border border-white/10 bg-black/20 p-4">
                <div className="flex items-center justify-between gap-3">
                  <p className="font-semibold text-white">{finding.detector?.replace(/_/g, ' ')}</p>
                  <StatusBadge value={finding.severity?.toLowerCase()} />
                </div>
                <p className="mt-2 text-sm text-slate-300">{finding.description}</p>
                <p className="mt-2 text-xs text-slate-500">Nodes: {(finding.nodes || []).join(', ') || 'n/a'}</p>
              </div>
            ))}
          </div>
        </Card>
      ) : null}

      <div className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">
        <Card>
          <div className="mb-5 flex items-center justify-between">
            <div>
              <p className="eyebrow">Execution trace</p>
              <h2 className="mt-1 text-xl font-semibold text-white">Span waterfall</h2>
            </div>
            <span className="text-sm text-slate-500">{spans.length} spans</span>
          </div>
          {spans.length === 0 ? (
            <EmptyState title="No spans recorded" description="This session does not have any ingested trace spans yet." />
          ) : (
            <div className="space-y-3">
              {spans.map((span, index) => (
                <button
                  key={span.span_id}
                  onClick={() => setActiveSpanId(span.span_id)}
                  className={`w-full rounded-3xl border p-4 text-left transition ${
                    activeSpanId === span.span_id
                      ? 'border-cyan-400/30 bg-cyan-400/10'
                      : flaggedSpanIds.has(span.span_id)
                        ? 'border-rose-400/30 bg-rose-500/10 hover:border-rose-300/40 hover:bg-rose-500/10'
                      : 'border-white/10 bg-white/5 hover:border-white/20 hover:bg-white/10'
                  }`}
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="flex items-center gap-3">
                        <span className="rounded-full bg-white/10 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-[0.22em] text-slate-400">
                          {index + 1}
                        </span>
                        <p className="text-sm font-semibold text-white">{spanLabel(span)}</p>
                      </div>
                      <div className="mt-2 flex flex-wrap gap-3 text-xs text-slate-400">
                        <span>{span.span_type}</span>
                        <span>{formatTime(span.start_time)}</span>
                        <span>{span.duration_ms ? `${span.duration_ms}ms` : 'No duration'}</span>
                        <span>{span.total_tokens ? `${span.total_tokens} tokens` : 'No tokens'}</span>
                        {span.attributes?.['gen_ai.streaming.time_to_first_token'] != null ? (
                          <span>{Math.round(span.attributes['gen_ai.streaming.time_to_first_token'])}ms TTFT</span>
                        ) : null}
                        {span.attributes?.['gen_ai.streaming.chunk_count'] ? (
                          <span>{span.attributes['gen_ai.streaming.chunk_count']} chunks</span>
                        ) : null}
                      </div>
                    </div>
                    <div className="text-right text-xs text-slate-500">
                      {span.cost_usd ? `$${span.cost_usd.toFixed(5)}` : '$0.00000'}
                      {flaggedSpanIds.has(span.span_id) ? <p className="mt-2 text-rose-300">Flagged</p> : null}
                    </div>
                  </div>
                </button>
              ))}
            </div>
          )}
        </Card>

        <div className="space-y-6">
          <Card>
            <div className="mb-5 flex items-center gap-3">
              <PlayCircle className="h-5 w-5 text-cyan-300" />
              <div>
                <p className="eyebrow">Focused span</p>
                <h2 className="text-xl font-semibold text-white">Span payload</h2>
              </div>
            </div>
            {activeSpan ? (
              <div className="space-y-4">
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
                    <p className="eyebrow">Type</p>
                    <p className="mt-2 text-sm font-semibold text-white">{activeSpan.span_type}</p>
                  </div>
                  <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
                    <p className="eyebrow">Tokens</p>
                    <p className="mt-2 text-sm font-semibold text-white">{activeSpan.total_tokens || 0}</p>
                  </div>
                  <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
                    <p className="eyebrow">TTFT</p>
                    <p className="mt-2 text-sm font-semibold text-white">
                      {activeSpan.attributes?.['gen_ai.streaming.time_to_first_token'] != null
                        ? `${Math.round(activeSpan.attributes['gen_ai.streaming.time_to_first_token'])}ms`
                        : 'n/a'}
                    </p>
                  </div>
                  <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
                    <p className="eyebrow">Streaming</p>
                    <p className="mt-2 text-sm font-semibold text-white">
                      {activeSpan.attributes?.['gen_ai.streaming.chunk_count']
                        ? `${activeSpan.attributes['gen_ai.streaming.chunk_count']} chunks`
                        : 'non-stream'}
                    </p>
                  </div>
                </div>
                <div className="rounded-3xl border border-white/10 bg-slate-950/60 p-4">
                  <div className="mb-3 flex items-center gap-2 text-slate-400">
                    <Braces className="h-4 w-4" />
                    <span className="text-xs uppercase tracking-[0.22em]">Attributes</span>
                  </div>
                  <pre className="max-h-96 overflow-auto whitespace-pre-wrap break-words font-mono text-xs text-cyan-100">
                    {JSON.stringify(activeSpan.attributes || {}, null, 2)}
                  </pre>
                </div>
              </div>
            ) : (
              <EmptyState title="Select a span" description="Choose a span from the waterfall to inspect its payload." />
            )}
          </Card>

          <Card>
            <div className="mb-5 flex items-center gap-3">
              <ArrowRightLeft className="h-5 w-5 text-cyan-300" />
              <div>
                <p className="eyebrow">Event log</p>
                <h2 className="text-xl font-semibold text-white">Chronological events</h2>
              </div>
            </div>
            {events.length === 0 ? (
              <EmptyState title="No raw events" description="This trace only contains aggregate spans right now." />
            ) : (
              <div className="space-y-3">
                {events.slice(0, 12).map((event) => (
                  <div key={event.event_id} className="rounded-3xl border border-white/10 bg-white/5 p-4">
                    <div className="flex items-center justify-between gap-3">
                      <p className="text-sm font-semibold text-white">{event.event_type}</p>
                      <p className="text-xs text-slate-500">{formatTime(event.timestamp)}</p>
                    </div>
                    <pre className="mt-3 max-h-40 overflow-auto whitespace-pre-wrap break-words font-mono text-xs text-slate-300">
                      {JSON.stringify(event.data || {}, null, 2)}
                    </pre>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}
