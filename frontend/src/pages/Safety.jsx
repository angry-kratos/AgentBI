import React, { useEffect, useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { AlertTriangle, ShieldX, ShieldCheck, Loader2 } from 'lucide-react';
import { getSafetyAnomalies } from '../services/api';

export default function Safety() {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(false);
    const [filter, setFilter] = useState(null);

    useEffect(() => {
        let active = true;
        getSafetyAnomalies(filter)
            .then(d => {
                if (active) setData(d);
            })
            .catch(e => console.error("Safety fetch failed", e))
            .finally(() => {
                if (active) setLoading(false);
            });

        return () => {
            active = false;
        };
    }, [filter]);

    const severityColors = {
        CRITICAL: { bg: 'bg-[#EF4444]/10', text: 'text-[#EF4444]', border: 'border-[#EF4444]/20' },
        WARNING: { bg: 'bg-[#F59E0B]/10', text: 'text-[#F59E0B]', border: 'border-[#F59E0B]/20' },
        INFO: { bg: 'bg-[#13A4EC]/10', text: 'text-[#13A4EC]', border: 'border-[#13A4EC]/20' },
    };

    if (loading || !data) {
        return (
            <div className="flex items-center justify-center h-64 text-[#829AB1]">
                <Loader2 size={24} className="animate-spin mr-2" /> Loading safety data...
            </div>
        );
    }

    // Transform distribution for bar chart
    const distributionData = Object.entries(data.distribution || {}).map(([name, count]) => ({
        name: name.replace(/_/g, ' '),
        count,
    }));

    return (
        <div className="flex flex-col gap-6 w-full max-w-[1400px] mx-auto">
            {/* Header */}
            <div className="flex justify-between items-center">
                <div>
                    <h2 className="text-2xl font-bold text-white">Diagnostics Center</h2>
                    <p className="text-sm text-[#829AB1] mt-1">Security monitoring and anomaly tracking for AI agent operations.</p>
                </div>
                <div className="flex gap-2">
                    {[null, 'CRITICAL', 'WARNING'].map(f => (
                        <button key={f || 'all'} onClick={() => setFilter(f)}
                            className={`px-4 py-2 rounded-lg text-sm font-semibold transition-colors ${filter === f ? 'bg-[#13A4EC] text-white' : 'bg-[#131E24] text-[#829AB1] border border-[#1C2D37] hover:text-white'}`}>
                            {f || 'All'}
                        </button>
                    ))}
                </div>
            </div>

            {/* KPI Row */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="bg-transparent border border-[#EF4444]/20 rounded-xl p-5 flex flex-col justify-between h-28">
                    <div className="flex items-center gap-2">
                        <ShieldX size={16} className="text-[#EF4444]" />
                        <p className="text-xs font-bold text-[#829AB1] uppercase">Critical Alerts</p>
                    </div>
                    <h3 className="text-3xl font-black text-[#EF4444]">{data.critical_count}</h3>
                </div>
                <div className="bg-transparent border border-[#F59E0B]/20 rounded-xl p-5 flex flex-col justify-between h-28">
                    <div className="flex items-center gap-2">
                        <AlertTriangle size={16} className="text-[#F59E0B]" />
                        <p className="text-xs font-bold text-[#829AB1] uppercase">Warnings</p>
                    </div>
                    <h3 className="text-3xl font-black text-[#F59E0B]">{data.warning_count}</h3>
                </div>
                <div className="bg-transparent border border-[#1C2D37] rounded-xl p-5 flex flex-col justify-between h-28">
                    <div className="flex items-center gap-2">
                        <ShieldCheck size={16} className="text-[#829AB1]" />
                        <p className="text-xs font-bold text-[#829AB1] uppercase">Total Anomalies</p>
                    </div>
                    <h3 className="text-3xl font-black text-white">{data.total_anomalies}</h3>
                </div>
            </div>

            {/* Distribution Chart */}
            {distributionData.length > 0 && (
                <div className="border border-[#1C2D37] rounded-xl p-6 hover:border-[#2A4352] transition-colors">
                    <h3 className="text-lg font-bold text-white mb-6">Anomaly Distribution</h3>
                    <div className="h-[200px]">
                        <ResponsiveContainer>
                            <BarChart data={distributionData} layout="vertical" margin={{ top: 5, right: 30, left: 100, bottom: 5 }}>
                                <XAxis type="number" tick={{ fill: '#4A6B80', fontSize: 11 }} axisLine={false} tickLine={false} />
                                <YAxis type="category" dataKey="name" tick={{ fill: '#829AB1', fontSize: 12 }} axisLine={false} tickLine={false} width={100} />
                                <Tooltip contentStyle={{ backgroundColor: '#131E24', borderColor: '#1C2D37', borderRadius: '8px', color: '#fff' }} />
                                <Bar dataKey="count" fill="#EF4444" radius={[0, 4, 4, 0]} maxBarSize={30} />
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </div>
            )}

            {/* Anomaly Table */}
            <div className="border border-[#1C2D37] rounded-xl overflow-hidden">
                <div className="px-6 py-4 border-b border-[#1C2D37] bg-[#131E24]/50">
                    <h3 className="text-lg font-bold text-white">Recent Anomalies</h3>
                </div>
                {data.anomalies.length === 0 ? (
                    <div className="flex flex-col items-center justify-center h-32 text-[#829AB1]">
                        <ShieldCheck size={24} className="mb-2 text-[#10B981]" />
                        <p className="text-sm">No anomalies detected. All systems operating normally.</p>
                    </div>
                ) : (
                    <table className="w-full">
                        <thead>
                            <tr className="border-b border-[#1C2D37]/50">
                                <th className="text-left px-6 py-3 text-xs font-bold text-[#4A6B80] uppercase">Detector</th>
                                <th className="text-left px-6 py-3 text-xs font-bold text-[#4A6B80] uppercase">Severity</th>
                                <th className="text-left px-6 py-3 text-xs font-bold text-[#4A6B80] uppercase">Description</th>
                                <th className="text-left px-6 py-3 text-xs font-bold text-[#4A6B80] uppercase">Session</th>
                                <th className="text-left px-6 py-3 text-xs font-bold text-[#4A6B80] uppercase">Detected</th>
                            </tr>
                        </thead>
                        <tbody>
                            {data.anomalies.map((a, i) => {
                                const sc = severityColors[a.severity?.toUpperCase()] || severityColors.INFO;
                                return (
                                    <tr key={i} className="border-b border-[#1C2D37]/30 hover:bg-[#131E24]/30 transition-colors">
                                        <td className="px-6 py-4 text-sm font-medium text-white">{a.detector?.replace(/_/g, ' ')}</td>
                                        <td className="px-6 py-4">
                                            <span className={`inline-flex px-2.5 py-1 rounded-full text-xs font-bold ${sc.bg} ${sc.text} border ${sc.border}`}>
                                                {a.severity}
                                            </span>
                                        </td>
                                        <td className="px-6 py-4 text-sm text-[#829AB1] max-w-xs truncate">{a.description}</td>
                                        <td className="px-6 py-4">
                                            <code className="text-xs text-[#13A4EC] font-mono">{a.session_id?.slice(0, 8)}...</code>
                                        </td>
                                        <td className="px-6 py-4 text-xs text-[#4A6B80]">
                                            {a.detected_at ? new Date(a.detected_at).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—'}
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                )}
            </div>
        </div>
    );
}
