import React from 'react';
import { AlertTriangle, Loader2 } from 'lucide-react';
import { cx } from '../lib/cx';

export function Card({ className = '', children }) {
  return <section className={cx('panel', className)}>{children}</section>;
}

export function PageIntro({ eyebrow, title, description, actions }) {
  return (
    <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
      <div className="max-w-3xl">
        {eyebrow ? <p className="eyebrow">{eyebrow}</p> : null}
        <h1 className="text-3xl font-semibold tracking-tight text-white">{title}</h1>
        {description ? <p className="mt-2 text-sm text-slate-400">{description}</p> : null}
      </div>
      {actions ? <div className="flex flex-wrap gap-3">{actions}</div> : null}
    </div>
  );
}

export function StatCard({ label, value, hint, tone = 'default' }) {
  return (
    <Card className={cx('overflow-hidden', tone === 'accent' && 'ring-1 ring-cyan-400/25')}>
      <p className="text-xs font-semibold uppercase tracking-[0.24em] text-slate-500">{label}</p>
      <div className="mt-4 flex items-end justify-between gap-3">
        <p className="text-3xl font-semibold text-white">{value}</p>
        {hint ? <p className="text-xs text-slate-400">{hint}</p> : null}
      </div>
    </Card>
  );
}

export function StatusBadge({ value }) {
  const normalized = (value || 'unknown').toLowerCase();
  const tone =
    normalized === 'completed'
      ? 'bg-emerald-500/10 text-emerald-300 ring-emerald-500/25'
      : normalized === 'running'
        ? 'bg-cyan-500/10 text-cyan-300 ring-cyan-500/25'
        : normalized === 'failed'
          ? 'bg-rose-500/10 text-rose-300 ring-rose-500/25'
          : 'bg-slate-500/10 text-slate-300 ring-slate-500/25';

  return (
    <span className={cx('inline-flex rounded-full px-2.5 py-1 text-xs font-semibold uppercase ring-1', tone)}>
      {normalized}
    </span>
  );
}

export function LoadingState({ label = 'Loading data...' }) {
  return (
    <div className="flex h-64 items-center justify-center gap-3 text-slate-400">
      <Loader2 className="h-5 w-5 animate-spin" />
      <span>{label}</span>
    </div>
  );
}

export function ErrorState({ title = 'Something went wrong', message, action }) {
  return (
    <Card className="flex min-h-48 flex-col items-center justify-center gap-3 text-center">
      <AlertTriangle className="h-8 w-8 text-amber-300" />
      <div>
        <p className="text-lg font-semibold text-white">{title}</p>
        {message ? <p className="mt-1 text-sm text-slate-400">{message}</p> : null}
      </div>
      {action}
    </Card>
  );
}

export function EmptyState({ title, description, action }) {
  return (
    <Card className="flex min-h-56 flex-col items-center justify-center text-center">
      <p className="text-lg font-semibold text-white">{title}</p>
      <p className="mt-2 max-w-md text-sm text-slate-400">{description}</p>
      {action ? <div className="mt-5">{action}</div> : null}
    </Card>
  );
}
