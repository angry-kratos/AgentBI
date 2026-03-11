import React, { Suspense, lazy } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { LoadingState } from './components/ui';

const Layout = lazy(() => import('./components/Layout'));
const Welcome = lazy(() => import('./pages/Welcome'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Projects = lazy(() => import('./pages/Projects'));
const Sessions = lazy(() => import('./pages/Sessions'));
const SessionDetail = lazy(() => import('./pages/SessionDetail'));
const Diagnostics = lazy(() => import('./pages/Diagnostics'));
const Analytics = lazy(() => import('./pages/Analytics'));
const Safety = lazy(() => import('./pages/Safety'));
const Settings = lazy(() => import('./pages/Settings'));
const Onboard = lazy(() => import('./pages/Onboard'));
const PackageSetup = lazy(() => import('./pages/PackageSetup'));

export default function App() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-slate-950"><LoadingState label="Loading console..." /></div>}>
      <Routes>
        <Route path="/" element={<Welcome />} />
        <Route element={<Layout />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/projects" element={<Projects />} />
          <Route path="/sessions" element={<Sessions />} />
          <Route path="/sessions/:sessionId" element={<SessionDetail />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/diagnostics" element={<Diagnostics />} />
          <Route path="/safety" element={<Safety />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/install" element={<PackageSetup />} />
          <Route path="/onboard" element={<Onboard />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Route>
      </Routes>
    </Suspense>
  );
}
