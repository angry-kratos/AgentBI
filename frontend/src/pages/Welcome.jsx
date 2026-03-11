import React from 'react';
import { Link } from 'react-router-dom';
import { Activity, ArrowRight, Bot, FolderKanban, Package, Radar, Sparkles, Wand2 } from 'lucide-react';

const featureCards = [
  {
    icon: Activity,
    title: 'Execution traceability',
    body: 'Observe step-level spans, tool calls, token growth, and cost pressure across every agent session.',
  },
  {
    icon: Bot,
    title: 'PyPI-first instrumentation',
    body: 'Import AgentBI directly into your app and keep instrumentation explicit, portable, and easy to mock.',
  },
  {
    icon: Radar,
    title: 'Deterministic diagnostics',
    body: 'Surface tool thrash loops, context bloat, latency spikes, and silent failures with ranked findings.',
  },
];

const installSnippet = `pip install agent-bi

import agentbi_connector

# Keep this import at the top of your app entry point.`;

export default function Welcome() {
  return (
    <div className="relative min-h-screen overflow-hidden bg-[radial-gradient(circle_at_top_left,_rgba(58,215,255,0.18),_transparent_28%),radial-gradient(circle_at_bottom_right,_rgba(37,99,235,0.12),_transparent_26%),linear-gradient(180deg,_#030712_0%,_#071018_45%,_#0d1721_100%)] text-white">
      <div className="pointer-events-none absolute inset-0 bg-grid-pattern opacity-35" />

      <div className="relative mx-auto flex min-h-screen max-w-7xl flex-col px-6 py-8 lg:px-8">
        <header className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-cyan-400 text-slate-950 shadow-lg shadow-cyan-400/25">
              <Bot className="h-6 w-6" />
            </div>
            <div>
              <p className="eyebrow text-cyan-200/80">AgentBI</p>
              <h1 className="text-xl font-semibold">Local multi-agent control plane</h1>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Link className="secondary-button" to="/projects">
              <FolderKanban className="h-4 w-4" />
              Projects
            </Link>
            <Link className="primary-button" to="/dashboard">
              Open console
            </Link>
          </div>
        </header>

        <main className="flex flex-1 items-center py-12">
          <div className="grid w-full gap-10 lg:grid-cols-[0.9fr_1.1fr] lg:items-start">
            <div className="pt-6">
              <div className="inline-flex items-center gap-2 rounded-full border border-cyan-400/20 bg-cyan-400/10 px-4 py-2 text-xs font-semibold uppercase tracking-[0.24em] text-cyan-100">
                <Sparkles className="h-3.5 w-3.5" />
                Agent observability for code-first and assisted flows
              </div>
              <h2 className="mt-8 max-w-4xl text-5xl font-semibold tracking-tight text-white lg:text-7xl">
                Build the missing control layer for your multi-agent BI stack.
              </h2>
              <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-300">
                Use AgentBI the vanilla way with a package import, or opt into AI-assisted codebase onboarding when you want connector generation from a local self-hosted LLM.
              </p>
            </div>

            <div className="space-y-4">
              <div className="panel relative overflow-hidden border-cyan-400/20 bg-gradient-to-br from-cyan-400/12 via-slate-950/70 to-slate-950/60">
                <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-cyan-400/75 to-transparent" />
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="eyebrow text-cyan-200/80">Primary path</p>
                    <h3 className="mt-2 flex items-center gap-2 text-2xl font-semibold text-white">
                      <Package className="h-5 w-5 text-cyan-300" />
                      Run via PyPI
                    </h3>
                    <p className="mt-3 max-w-xl text-sm leading-6 text-slate-300">
                      This is the default AgentBI workflow: install the package, import the connector at the top of your app, and track runtime behavior directly from code.
                    </p>
                  </div>
                  <span className="rounded-full border border-cyan-400/20 bg-cyan-400/10 px-3 py-1 text-xs font-semibold uppercase tracking-[0.24em] text-cyan-100">
                    Default
                  </span>
                </div>

                <pre className="mt-6 overflow-auto rounded-[28px] border border-white/10 bg-slate-950/75 p-5 font-mono text-xs leading-6 text-cyan-100">
                  {installSnippet}
                </pre>

                <div className="mt-6 flex flex-wrap gap-3">
                  <Link className="primary-button px-6 py-3 text-base" to="/install">
                    Set up package flow
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                  <Link className="secondary-button px-6 py-3 text-base" to="/projects">
                    View projects
                  </Link>
                </div>
              </div>

              <div className="panel border-white/10 bg-white/5">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="eyebrow">Optional path</p>
                    <h3 className="mt-2 flex items-center gap-2 text-xl font-semibold text-white">
                      <Wand2 className="h-5 w-5 text-slate-200" />
                      AI-assisted onboarding
                    </h3>
                    <p className="mt-3 text-sm leading-6 text-slate-400">
                      Point AgentBI at an existing repo, let the local model infer the framework, and generate a connector preview. Useful for onboarding legacy codebases, but not the default entry path.
                    </p>
                  </div>
                </div>

                <div className="mt-5 flex flex-wrap gap-3">
                  <Link className="secondary-button px-6 py-3 text-base" to="/onboard">
                    Start AI-assisted onboarding
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </main>

        <section className="grid gap-4 pb-8 md:grid-cols-3">
          {featureCards.map((card) => (
            <div key={card.title} className="rounded-[28px] border border-white/10 bg-white/5 p-6 backdrop-blur-sm">
              <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-cyan-400/10 text-cyan-300">
                <card.icon className="h-5 w-5" />
              </div>
              <h3 className="mt-5 text-xl font-semibold text-white">{card.title}</h3>
              <p className="mt-3 text-sm leading-6 text-slate-400">{card.body}</p>
            </div>
          ))}
        </section>
      </div>
    </div>
  );
}
