import React, { useEffect, useState } from 'react';
import { RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer, Tooltip } from 'recharts';
import { Activity, ShieldCheck, DollarSign, Clock, AlertTriangle, RefreshCw, Loader2 } from 'lucide-react';
import { getDiagnosticsHealth } from '../services/api';

export default function Diagnostics() {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);

    const fetchHealth = async () => {
        setLoading(true);
        try {
            const d = await getDiagnosticsHealth();
            setData(d);
        } catch (e) {
            console.error("Diagnostics fetch failed", e);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => { fetchHealth(); }, []);

    if (loading || !data) {
        return (
            <div className="flex items-center justify-center h-64 text-[#829AB1]">
                <Loader2 size={24} className="animate-spin mr-2" /> Loading diagnostics...
            </div>
        );
    }

    const healthColor = data.health_score >= 80 ? '#10B981' : data.health_score >= 50 ? '#F59E0B' : '#EF4444';

    return (
        <div className="flex flex-col gap-6 w-full max-w-[1400px] mx-auto">
            <div className="flex justify-between items-center">
                <div>
                    <h2 className="text-2xl font-bold text-white">System Health Overview</h2>
                    <p className="text-sm text-[#829AB1] mt-1">Comprehensive view of platform reliability, cost efficiency, and safety metrics.</p>
                </div>
                <button onClick={fetchHealth} className="flex items-center gap-2 bg-[#131E24] border border-[#1C2D37] text-[#829AB1] hover:text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors hover:border-[#13A4EC]/50">
                    <RefreshCw size={16} />
                    Re-run Diagnostics
                </button>
            </div>

            {/* Overall Health */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="border rounded-xl p-6 flex flex-col items-center justify-center" style={{ borderColor: healthColor + '33' }}>
                    <p className="text-xs font-bold text-[#829AB1] uppercase tracking-wider mb-3">Overall Health</p>
                    <div className="relative w-32 h-32 mb-3">
                        <svg className="w-full h-full" viewBox="0 0 120 120">
                            <circle cx="60" cy="60" r="52" fill="none" stroke="#1C2D37" strokeWidth="8" />
                            <circle cx="60" cy="60" r="52" fill="none" stroke={healthColor} strokeWidth="8"
                                strokeDasharray={`${(data.health_score / 100) * 327} 327`}
                                strokeLinecap="round" transform="rotate(-90 60 60)" />
                        </svg>
                        <div className="absolute inset-0 flex items-center justify-center">
                            <span className="text-3xl font-black text-white">{data.health_score}%</span>
                        </div>
                    </div>
                    <p className="text-sm" style={{ color: healthColor }}>
                        {data.health_score >= 80 ? 'Healthy' : data.health_score >= 50 ? 'Needs Attention' : 'Critical'}
                    </p>
                </div>

                {/* Radar Chart */}
                <div className="col-span-2 border border-[#1C2D37] rounded-xl p-6">
                    <h3 className="text-lg font-bold text-white mb-4">Five Pillars Analysis</h3>
                    <div className="h-[280px]">
                        <ResponsiveContainer>
                            <RadarChart data={data.radar}>
                                <PolarGrid stroke="#1C2D37" />
                                <PolarAngleAxis dataKey="subject" tick={{ fill: '#829AB1', fontSize: 11 }} />
                                <PolarRadiusAxis angle={90} domain={[0, 100]} tick={false} axisLine={false} />
                                <Radar name="Score" dataKey="value" stroke="#13A4EC" fill="#13A4EC" fillOpacity={0.15} strokeWidth={2} dot={{ r: 4, fill: '#13A4EC' }} />
                                <Tooltip contentStyle={{ backgroundColor: '#131E24', borderColor: '#1C2D37', borderRadius: '8px', color: '#fff' }} />
                            </RadarChart>
                        </ResponsiveContainer>
                    </div>
                </div>
            </div>

            {/* Metrics Grid */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="border border-[#1C2D37] rounded-xl p-4 hover:bg-[#131E24]/50 transition-colors">
                    <div className="flex items-center gap-2 mb-2">
                        <Activity size={14} className="text-[#10B981]" />
                        <span className="text-xs font-bold text-[#4A6B80] uppercase">Reliability</span>
                    </div>
                    <p className="text-2xl font-bold text-white">{data.reliability_index}%</p>
                </div>
                <div className="border border-[#1C2D37] rounded-xl p-4 hover:bg-[#131E24]/50 transition-colors">
                    <div className="flex items-center gap-2 mb-2">
                        <DollarSign size={14} className="text-[#13A4EC]" />
                        <span className="text-xs font-bold text-[#4A6B80] uppercase">Cost/1K Tokens</span>
                    </div>
                    <p className="text-2xl font-bold text-white">${data.cost_per_1k_tokens}</p>
                </div>
                <div className="border border-[#1C2D37] rounded-xl p-4 hover:bg-[#131E24]/50 transition-colors">
                    <div className="flex items-center gap-2 mb-2">
                        <Clock size={14} className="text-[#F59E0B]" />
                        <span className="text-xs font-bold text-[#4A6B80] uppercase">Avg Latency</span>
                    </div>
                    <p className="text-2xl font-bold text-white">{data.avg_latency_ms}ms</p>
                </div>
                <div className="border border-[#1C2D37] rounded-xl p-4 hover:bg-[#131E24]/50 transition-colors">
                    <div className="flex items-center gap-2 mb-2">
                        <ShieldCheck size={14} className="text-[#EF4444]" />
                        <span className="text-xs font-bold text-[#4A6B80] uppercase">Safety Violations</span>
                    </div>
                    <p className="text-2xl font-bold text-white">{data.safety_violations}</p>
                </div>
            </div>

            {/* RCA + Node Failures */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* RCA Summary */}
                <div className="border border-[#1C2D37] rounded-xl p-6">
                    <h3 className="text-lg font-bold text-white mb-4">Root Cause Analysis</h3>
                    {data.rca_summary ? (
                        <div className="bg-[#0E161B] border border-[#1C2D37] rounded-lg p-4">
                            <p className="text-sm text-[#829AB1] leading-relaxed">{data.rca_summary}</p>
                        </div>
                    ) : (
                        <div className="flex items-center justify-center h-24 text-[#4A6B80]">
                            <ShieldCheck size={20} className="mr-2" />
                            No issues detected. System is healthy.
                        </div>
                    )}
                </div>

                {/* Node Failures */}
                <div className="border border-[#1C2D37] rounded-xl p-6">
                    <h3 className="text-lg font-bold text-white mb-4">Recurring Node Failures</h3>
                    {data.node_failures?.length > 0 ? (
                        <div className="flex flex-col gap-3">
                            {data.node_failures.map((nf, i) => (
                                <div key={i} className="flex items-center justify-between bg-[#0E161B] border border-[#1C2D37] rounded-lg px-4 py-3">
                                    <div className="flex items-center gap-3">
                                        <AlertTriangle size={14} className={nf.severity === 'CRITICAL' ? 'text-[#EF4444]' : 'text-[#F59E0B]'} />
                                        <div>
                                            <p className="text-sm font-medium text-white">{nf.name.replace(/_/g, ' ')}</p>
                                            <p className="text-xs text-[#4A6B80] truncate max-w-[250px]">{nf.description}</p>
                                        </div>
                                    </div>
                                    <span className="text-sm font-bold text-[#829AB1] bg-[#131E24] px-3 py-1 rounded-full">{nf.hits}x</span>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <div className="flex items-center justify-center h-24 text-[#4A6B80]">
                            <ShieldCheck size={20} className="mr-2" />
                            No recurring failures detected.
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
