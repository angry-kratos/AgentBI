import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Bot, FolderTree, PlugZap, Sparkles } from 'lucide-react';
import { getProjects, getSessions } from '../services/api';
import { Card, EmptyState, ErrorState, LoadingState, PageIntro, StatusBadge } from '../components/ui';

function summarizeAgents(project) {
  const count = Array.isArray(project.agents) ? project.agents.length : 0;
  return count === 1 ? '1 agent discovered' : `${count} agents discovered`;
}

function integrationLabel(project) {
  if (project.framework === 'pypi_sdk') return 'Package SDK';
  return project.connector_path || 'Not generated';
}

export default function Projects() {
  const [projects, setProjects] = useState([]);
  const [sessionsByProject, setSessionsByProject] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;

    async function load() {
      try {
        const [projectRes, sessionRes] = await Promise.all([getProjects(), getSessions({ limit: 200 })]);
        if (!active) return;

        const grouped = (sessionRes.sessions || []).reduce((acc, session) => {
          if (!session.project_id) return acc;
          acc[session.project_id] = (acc[session.project_id] || 0) + 1;
          return acc;
        }, {});

        setProjects(projectRes.projects || []);
        setSessionsByProject(grouped);
      } catch (err) {
        if (!active) return;
        setError(err.response?.data?.detail || err.message || 'Failed to load projects');
      } finally {
        if (active) setLoading(false);
      }
    }

    load();
    return () => {
      active = false;
    };
  }, []);

  if (loading) return <LoadingState label="Loading projects..." />;
  if (error) return <ErrorState message={error} />;

  return (
    <div className="space-y-6">
      <PageIntro
        eyebrow="Projects"
        title="Tracked systems"
        description="Each tracked codebase keeps its package or onboarding metadata, runtime history, and execution context in one place."
        actions={
          <Link className="primary-button" to="/install">
            <Sparkles className="h-4 w-4" />
            Register project
          </Link>
        }
      />

      {projects.length === 0 ? (
        <EmptyState
          title="No tracked projects yet"
          description="Register a project for package-based tracing, or use AI-assisted onboarding to generate a connector for an existing codebase."
          action={
            <Link className="primary-button" to="/install">
              <Sparkles className="h-4 w-4" />
              Open package setup
            </Link>
          }
        />
      ) : (
        <div className="grid gap-4 xl:grid-cols-2">
          {projects.map((project) => (
            <Card key={project.project_id} className="relative overflow-hidden">
              <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-cyan-400/70 to-transparent" />
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="eyebrow">Framework</p>
                  <h2 className="mt-1 text-xl font-semibold text-white">{project.name}</h2>
                  <p className="mt-2 text-sm capitalize text-slate-400">
                    {project.framework || 'unknown'} via {project.llm_provider || 'unknown'}
                  </p>
                </div>
                <StatusBadge value={sessionsByProject[project.project_id] ? 'running' : 'completed'} />
              </div>

              <div className="mt-6 grid gap-3 sm:grid-cols-3">
                <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
                  <div className="flex items-center gap-2 text-slate-400">
                    <Bot className="h-4 w-4" />
                    <span className="text-xs uppercase tracking-[0.22em]">Agents</span>
                  </div>
                  <p className="mt-3 text-lg font-semibold text-white">{summarizeAgents(project)}</p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
                  <div className="flex items-center gap-2 text-slate-400">
                    <FolderTree className="h-4 w-4" />
                    <span className="text-xs uppercase tracking-[0.22em]">Sessions</span>
                  </div>
                  <p className="mt-3 text-lg font-semibold text-white">{sessionsByProject[project.project_id] || 0}</p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
                  <div className="flex items-center gap-2 text-slate-400">
                    <PlugZap className="h-4 w-4" />
                    <span className="text-xs uppercase tracking-[0.22em]">Integration</span>
                  </div>
                  <p className="mt-3 truncate text-sm text-cyan-300">{integrationLabel(project)}</p>
                </div>
              </div>

              <p className="mt-6 truncate rounded-2xl border border-white/10 bg-slate-950/50 px-4 py-3 font-mono text-xs text-slate-400">
                {project.path}
              </p>

              <div className="mt-6 flex items-center justify-between">
                <p className="text-xs text-slate-500">
                  Added {new Date(project.created_at).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}
                </p>
                <Link className="inline-flex items-center gap-2 text-sm font-medium text-cyan-300 transition hover:text-cyan-200" to={`/sessions?project=${project.project_id}`}>
                  View sessions
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
