import React from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  Bot,
  FolderKanban,
  LayoutDashboard,
  Search,
  Settings,
  ShieldAlert,
  Sparkles,
  Workflow,
} from 'lucide-react';
import { cx } from '../lib/cx';

const navItems = [
  { label: 'Overview', path: '/dashboard', icon: LayoutDashboard },
  { label: 'Projects', path: '/projects', icon: FolderKanban },
  { label: 'Sessions', path: '/sessions', icon: Workflow },
  { label: 'Analytics', path: '/analytics', icon: BarChart3 },
  { label: 'Diagnostics', path: '/diagnostics', icon: Activity },
  { label: 'Safety', path: '/safety', icon: ShieldAlert },
];

function titleForPath(pathname) {
  if (pathname.startsWith('/sessions/')) return 'Session trace explorer';
  if (pathname.startsWith('/projects')) return 'Project registry';
  if (pathname.startsWith('/sessions')) return 'Session explorer';
  if (pathname.startsWith('/analytics')) return 'Cost and usage analytics';
  if (pathname.startsWith('/diagnostics')) return 'System diagnostics';
  if (pathname.startsWith('/safety')) return 'Safety command center';
  if (pathname.startsWith('/settings')) return 'System settings';
  if (pathname.startsWith('/install')) return 'Package setup';
  if (pathname.startsWith('/onboard')) return 'Onboarding wizard';
  return 'Multi-agent observability';
}

export default function Layout() {
  const location = useLocation();

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top_left,_rgba(22,163,255,0.12),_transparent_32%),linear-gradient(180deg,_#071018_0%,_#0b141c_45%,_#0f1722_100%)] text-white">
      <div className="pointer-events-none fixed inset-0 bg-grid-pattern opacity-40" />
      <div className="relative flex min-h-screen">
        <aside className="hidden w-72 shrink-0 flex-col border-r border-white/10 bg-slate-950/60 px-6 py-8 backdrop-blur xl:flex">
          <div className="rounded-3xl border border-cyan-400/20 bg-gradient-to-br from-cyan-400/10 to-transparent p-5">
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-cyan-400 text-slate-950 shadow-lg shadow-cyan-400/25">
                <Bot className="h-6 w-6" />
              </div>
              <div>
                <p className="eyebrow text-cyan-200/80">AgentBI</p>
                <h1 className="text-xl font-semibold">Production control plane</h1>
              </div>
            </div>
            <p className="mt-4 text-sm leading-6 text-slate-400">
              Trace agents, generated connectors, tool calls, latency, cost, and anomalies from one local platform.
            </p>
          </div>

          <nav className="mt-8 space-y-2">
            {navItems.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) =>
                  cx(
                    'flex items-center gap-3 rounded-2xl px-4 py-3 text-sm font-medium transition',
                    isActive
                      ? 'bg-cyan-400/10 text-cyan-200 ring-1 ring-cyan-400/20'
                      : 'text-slate-400 hover:bg-white/5 hover:text-white',
                  )
                }
              >
                <item.icon className="h-4 w-4" />
                <span>{item.label}</span>
              </NavLink>
            ))}
          </nav>

          <div className="mt-auto space-y-4">
            <NavLink
              to="/onboard"
              className="flex items-center justify-center gap-2 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm font-medium text-slate-200 transition hover:bg-white/10"
            >
              <Sparkles className="h-4 w-4" />
              AI-assisted onboarding
            </NavLink>
            <NavLink
              to="/settings"
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-2xl px-4 py-3 text-sm font-medium transition ${
                  isActive ? 'bg-white/10 text-white' : 'text-slate-400 hover:bg-white/5 hover:text-white'
                }`
              }
            >
              <Settings className="h-4 w-4" />
              Settings
            </NavLink>
          </div>
        </aside>

        <main className="relative flex min-h-screen flex-1 flex-col">
          <header className="sticky top-0 z-20 border-b border-white/10 bg-slate-950/50 backdrop-blur">
            <div className="mx-auto flex w-full max-w-7xl items-center justify-between gap-4 px-5 py-5 lg:px-8">
              <div>
                <p className="eyebrow">AgentBI Console</p>
                <h2 className="text-xl font-semibold text-white">{titleForPath(location.pathname)}</h2>
              </div>
              <div className="flex items-center gap-3">
                <div className="hidden items-center gap-2 rounded-2xl border border-white/10 bg-white/5 px-4 py-2 text-slate-400 md:flex">
                  <Search className="h-4 w-4" />
                  <span className="text-sm">Live local deployment</span>
                </div>
                <NavLink to="/onboard" className="secondary-button">
                  <Sparkles className="h-4 w-4" />
                  AI onboarding
                </NavLink>
              </div>
            </div>
          </header>

          <div className="mx-auto flex w-full max-w-7xl flex-1 flex-col px-5 py-8 lg:px-8">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
