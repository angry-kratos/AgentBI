import React from 'react';
import { Link } from 'react-router-dom';

export default function Overview() {
    return (
        <div className="bg-background-light dark:bg-background-dark text-slate-900 dark:text-slate-100 font-display">
            <div className="flex h-screen overflow-hidden">
                {/* Sidebar Navigation */}
                <aside className="w-64 flex-shrink-0 flex flex-col border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-background-dark">
                    <div className="p-6 flex items-center gap-3">
                        <div className="size-10 bg-primary rounded-lg flex items-center justify-center text-white">
                            <span className="material-symbols-outlined">smart_toy</span>
                        </div>
                        <div>
                            <h1 className="text-lg font-bold leading-tight">AgentOS</h1>
                            <p className="text-xs text-slate-500 dark:text-slate-400">Observability Platform</p>
                        </div>
                    </div>
                    <nav className="flex-1 px-4 space-y-2 mt-4">
                        <Link to="/" className="flex items-center gap-3 px-3 py-2.5 rounded-lg active-nav text-primary">
                            <span className="material-symbols-outlined">dashboard</span>
                            <span className="text-sm font-medium">Dashboard</span>
                        </Link>
                        <Link to="/sessions" className="flex items-center gap-3 px-3 py-2.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors">
                            <span className="material-symbols-outlined">history</span>
                            <span className="text-sm font-medium">Sessions</span>
                        </Link>
                        <Link to="/safety" className="flex items-center gap-3 px-3 py-2.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors">
                            <span className="material-symbols-outlined">shield</span>
                            <span className="text-sm font-medium">Safety</span>
                        </Link>
                        <Link to="/analytics" className="flex items-center gap-3 px-3 py-2.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors">
                            <span className="material-symbols-outlined">bar_chart</span>
                            <span className="text-sm font-medium">Analytics</span>
                        </Link>
                        <div className="pt-4 pb-2 text-[10px] font-bold uppercase tracking-wider text-slate-400 px-3">System</div>
                        <Link to="/settings" className="flex items-center gap-3 px-3 py-2.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors">
                            <span className="material-symbols-outlined">settings</span>
                            <span className="text-sm font-medium">Settings</span>
                        </Link>
                    </nav>
                    <div className="p-4 border-t border-slate-200 dark:border-slate-800">
                        <div className="flex items-center gap-3 p-2 bg-slate-50 dark:bg-slate-800/50 rounded-xl">
                            <div className="size-8 rounded-full bg-slate-300 dark:bg-slate-700 overflow-hidden">
                                <img className="w-full h-full object-cover" data-alt="User profile avatar placeholder" src="https://lh3.googleusercontent.com/aida-public/AB6AXuBSP2AvaeHg4f_RPB3Ze5bdnkd-c0ZbOyodqH8oCveVfZOwwdeQ38xyyV9vqoJjJAoorLybNBf_qTamFui5kdWfbIdS1vUwTNDl5W812MS3I0m5vmf117VcKY1HahWy60Mc5NO5rGjwzLj4vG0z6b6v19L4BOkuMghSN28bwSC7u84xaGTsuxLyY5f3ELvvC2V_6KbV-mZG5XC9DLnXRkUTJQhUx0NCZ75hEe0voNwSYAHvxuz1P8UaQLnvhCWYJ3fVwSCmsN2_LYU8" alt="Profile" />
                            </div>
                            <div className="flex-1 min-w-0">
                                <p className="text-sm font-semibold truncate">Alex Chen</p>
                                <p className="text-xs text-slate-500 truncate">Pro Account</p>
                            </div>
                        </div>
                    </div>
                </aside>

                {/* Main Content Area */}
                <main className="flex-1 flex flex-col min-w-0 overflow-hidden">
                    {/* Header */}
                    <header className="h-16 shrink-0 flex items-center justify-between px-8 border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-background-dark z-10">
                        <div className="flex items-center gap-6">
                            <h2 className="text-xl font-bold">System Overview</h2>
                            <div className="relative w-64">
                                <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-sm">search</span>
                                <input className="w-full bg-slate-100 dark:bg-slate-800 border-none rounded-lg pl-10 pr-4 py-1.5 text-sm focus:ring-2 focus:ring-primary outline-none" placeholder="Search sessions..." type="text" />
                            </div>
                        </div>
                        <div className="flex items-center gap-4">
                            <button className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 relative">
                                <span className="material-symbols-outlined">notifications</span>
                                <span className="absolute top-2 right-2 w-2 h-2 bg-red-500 rounded-full"></span>
                            </button>
                            <button className="bg-primary hover:bg-primary/90 text-white px-4 py-2 rounded-lg text-sm font-semibold flex items-center gap-2 transition-all">
                                <span className="material-symbols-outlined text-sm">download</span>
                                Export Report
                            </button>
                        </div>
                    </header>

                    {/* Dashboard Content */}
                    <div className="flex-1 overflow-y-auto p-8 space-y-8 bg-slate-50 dark:bg-background-dark/50">
                        {/* KPI Grid */}
                        <section className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-6">
                            <div className="bg-white dark:bg-background-dark border border-slate-200 dark:border-slate-800 p-5 rounded-xl">
                                <p className="text-slate-500 dark:text-slate-400 text-xs font-semibold uppercase tracking-wider mb-1">Total Sessions</p>
                                <div className="flex items-end justify-between">
                                    <h3 className="text-2xl font-bold">12,842</h3>
                                    <span className="text-emerald-500 text-xs font-bold flex items-center">+12% <span className="material-symbols-outlined text-sm ml-0.5">trending_up</span></span>
                                </div>
                            </div>
                            <div className="bg-white dark:bg-background-dark border border-slate-200 dark:border-slate-800 p-5 rounded-xl">
                                <p className="text-slate-500 dark:text-slate-400 text-xs font-semibold uppercase tracking-wider mb-1">Token Usage</p>
                                <div className="flex items-end justify-between">
                                    <h3 className="text-2xl font-bold">4.2M</h3>
                                    <span className="text-emerald-500 text-xs font-bold flex items-center">+5% <span className="material-symbols-outlined text-sm ml-0.5">trending_up</span></span>
                                </div>
                            </div>
                            <div className="bg-white dark:bg-background-dark border border-slate-200 dark:border-slate-800 p-5 rounded-xl">
                                <p className="text-slate-500 dark:text-slate-400 text-xs font-semibold uppercase tracking-wider mb-1">Estimated Cost</p>
                                <div className="flex items-end justify-between">
                                    <h3 className="text-2xl font-bold">$142.50</h3>
                                    <span className="text-rose-500 text-xs font-bold flex items-center">-2% <span className="material-symbols-outlined text-sm ml-0.5">trending_down</span></span>
                                </div>
                            </div>
                            <div className="bg-white dark:bg-background-dark border border-slate-200 dark:border-slate-800 p-5 rounded-xl">
                                <p className="text-slate-500 dark:text-slate-400 text-xs font-semibold uppercase tracking-wider mb-1">Avg Latency</p>
                                <div className="flex items-end justify-between">
                                    <h3 className="text-2xl font-bold">1.2s</h3>
                                    <span className="text-emerald-500 text-xs font-bold flex items-center">+0.1s <span className="material-symbols-outlined text-sm ml-0.5">speed</span></span>
                                </div>
                            </div>
                            <div className="bg-white dark:bg-background-dark border border-slate-200 dark:border-slate-800 p-5 rounded-xl">
                                <p className="text-slate-500 dark:text-slate-400 text-xs font-semibold uppercase tracking-wider mb-1">Anomalies</p>
                                <div className="flex items-end justify-between">
                                    <h3 className="text-2xl font-bold">3</h3>
                                    <span className="bg-rose-100 dark:bg-rose-900/30 text-rose-600 dark:text-rose-400 px-2 py-0.5 rounded text-[10px] font-bold uppercase">Critical</span>
                                </div>
                            </div>
                        </section>

                        <div className="grid grid-cols-1 xl:grid-cols-3 gap-8">
                            {/* Charts Column */}
                            <div className="xl:col-span-2 space-y-8">
                                {/* Time Series Graph */}
                                <div className="bg-white dark:bg-background-dark border border-slate-200 dark:border-slate-800 p-6 rounded-xl">
                                    <div className="flex items-center justify-between mb-6">
                                        <div>
                                            <h4 className="font-bold text-lg">Token & Session Trends</h4>
                                            <p className="text-sm text-slate-500 dark:text-slate-400">Peak activity at 245k tokens/hr</p>
                                        </div>
                                        <select className="bg-slate-100 dark:bg-slate-800 border-none rounded-lg text-xs font-semibold py-1 px-3 focus:ring-1 focus:ring-primary outline-none">
                                            <option>Last 24 Hours</option>
                                            <option>Last 7 Days</option>
                                        </select>
                                    </div>
                                    <div className="h-64 relative">
                                        <svg className="w-full h-full" fill="none" preserveAspectRatio="none" viewBox="0 0 478 150">
                                            <defs>
                                                <linearGradient id="gradient" x1="0" x2="0" y1="0" y2="1">
                                                    <stop offset="0%" stopColor="#13a4ec" stopOpacity="0.2"></stop>
                                                    <stop offset="100%" stopColor="#13a4ec" stopOpacity="0"></stop>
                                                </linearGradient>
                                            </defs>
                                            <path d="M0 109C18 109 18 21 36 21C54 21 54 41 72 41C90 41 90 93 108 93C127 93 127 33 145 33C163 33 163 101 181 101C199 101 199 61 217 61C236 61 236 45 254 45C272 45 272 121 290 121C308 121 308 149 326 149C344 149 344 1 363 1C381 1 381 81 399 81C417 81 417 129 435 129C453 129 453 25 472 25V150H0V109Z" fill="url(#gradient)"></path>
                                            <path d="M0 109C18 109 18 21 36 21C54 21 54 41 72 41C90 41 90 93 108 93C127 93 127 33 145 33C163 33 163 101 181 101C199 101 199 61 217 61C236 61 236 45 254 45C272 45 272 121 290 121C308 121 308 149 326 149C344 149 344 1 363 1C381 1 381 81 399 81C417 81 417 129 435 129C453 129 453 25 472 25" stroke="#13a4ec" strokeLinecap="round" strokeWidth="3"></path>
                                        </svg>
                                        <div className="flex justify-between mt-4 text-[10px] font-bold text-slate-400 uppercase tracking-widest">
                                            <span>00:00</span>
                                            <span>06:00</span>
                                            <span>12:00</span>
                                            <span>18:00</span>
                                            <span>23:59</span>
                                        </div>
                                    </div>
                                </div>

                                {/* Bar Chart */}
                                <div className="bg-white dark:bg-background-dark border border-slate-200 dark:border-slate-800 p-6 rounded-xl">
                                    <h4 className="font-bold text-lg mb-6">Agent Activity & Tool Usage</h4>
                                    <div className="grid grid-cols-7 gap-4 items-end h-48">
                                        <div className="flex flex-col items-center gap-2 group">
                                            <div className="w-full bg-primary/20 hover:bg-primary rounded-t-lg transition-all duration-300 h-[90%]"></div>
                                            <span className="text-[10px] font-bold text-slate-400 uppercase">Search</span>
                                        </div>
                                        <div className="flex flex-col items-center gap-2 group">
                                            <div className="w-full bg-primary/20 hover:bg-primary rounded-t-lg transition-all duration-300 h-[70%]"></div>
                                            <span className="text-[10px] font-bold text-slate-400 uppercase">Python</span>
                                        </div>
                                        <div className="flex flex-col items-center gap-2 group">
                                            <div className="w-full bg-primary/20 hover:bg-primary rounded-t-lg transition-all duration-300 h-[85%]"></div>
                                            <span className="text-[10px] font-bold text-slate-400 uppercase">DB</span>
                                        </div>
                                        <div className="flex flex-col items-center gap-2 group">
                                            <div className="w-full bg-primary/20 hover:bg-primary rounded-t-lg transition-all duration-300 h-[40%]"></div>
                                            <span className="text-[10px] font-bold text-slate-400 uppercase">Email</span>
                                        </div>
                                        <div className="flex flex-col items-center gap-2 group">
                                            <div className="w-full bg-primary/20 hover:bg-primary rounded-t-lg transition-all duration-300 h-[60%]"></div>
                                            <span className="text-[10px] font-bold text-slate-400 uppercase">Slack</span>
                                        </div>
                                        <div className="flex flex-col items-center gap-2 group">
                                            <div className="w-full bg-primary/20 hover:bg-primary rounded-t-lg transition-all duration-300 h-[30%]"></div>
                                            <span className="text-[10px] font-bold text-slate-400 uppercase">Browse</span>
                                        </div>
                                        <div className="flex flex-col items-center gap-2 group">
                                            <div className="w-full bg-primary/20 hover:bg-primary rounded-t-lg transition-all duration-300 h-[55%]"></div>
                                            <span className="text-[10px] font-bold text-slate-400 uppercase">Custom</span>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* Live Feed Sidebar */}
                            <div className="space-y-6">
                                <div className="bg-white dark:bg-background-dark border border-slate-200 dark:border-slate-800 rounded-xl flex flex-col h-full overflow-hidden">
                                    <div className="p-6 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
                                        <h4 className="font-bold text-lg flex items-center gap-2">
                                            Live Feed
                                            <span className="flex h-2 w-2 rounded-full bg-emerald-500 animate-pulse"></span>
                                        </h4>
                                        <button className="text-xs text-primary font-semibold hover:underline">View All</button>
                                    </div>
                                    <div className="flex-1 overflow-y-auto p-4 space-y-4">
                                        {/* Event Item */}
                                        <div className="flex gap-4 p-3 rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors border border-transparent hover:border-slate-100 dark:hover:border-slate-800">
                                            <div className="shrink-0 size-8 rounded-full bg-primary/10 flex items-center justify-center text-primary">
                                                <span className="material-symbols-outlined text-sm">search</span>
                                            </div>
                                            <div className="min-w-0">
                                                <p className="text-xs font-semibold">Web Search Tool Triggered</p>
                                                <p className="text-[10px] text-slate-500 line-clamp-2">Agent 'CustomerBot' initiated global market research...</p>
                                                <span className="text-[9px] text-slate-400 font-medium">2 mins ago • Session #8942</span>
                                            </div>
                                        </div>
                                        {/* Event Item (Warning) */}
                                        <div className="flex gap-4 p-3 rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors border border-transparent hover:border-slate-100 dark:hover:border-slate-800">
                                            <div className="shrink-0 size-8 rounded-full bg-amber-500/10 flex items-center justify-center text-amber-500">
                                                <span className="material-symbols-outlined text-sm">warning</span>
                                            </div>
                                            <div className="min-w-0">
                                                <p className="text-xs font-semibold">Prompt Injection Attempt</p>
                                                <p className="text-[10px] text-slate-500 line-clamp-2">Blocked suspicious sequence in session input...</p>
                                                <span className="text-[9px] text-slate-400 font-medium">8 mins ago • Session #9011</span>
                                            </div>
                                        </div>
                                        {/* Event Item */}
                                        <div className="flex gap-4 p-3 rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors border border-transparent hover:border-slate-100 dark:hover:border-slate-800">
                                            <div className="shrink-0 size-8 rounded-full bg-emerald-500/10 flex items-center justify-center text-emerald-500">
                                                <span className="material-symbols-outlined text-sm">check_circle</span>
                                            </div>
                                            <div className="min-w-0">
                                                <p className="text-xs font-semibold">Task Completed</p>
                                                <p className="text-[10px] text-slate-500 line-clamp-2">Financial report generation finalized for user 'Admin'</p>
                                                <span className="text-[9px] text-slate-400 font-medium">15 mins ago • Session #8832</span>
                                            </div>
                                        </div>
                                        {/* Event Item */}
                                        <div className="flex gap-4 p-3 rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors border border-transparent hover:border-slate-100 dark:hover:border-slate-800">
                                            <div className="shrink-0 size-8 rounded-full bg-primary/10 flex items-center justify-center text-primary">
                                                <span className="material-symbols-outlined text-sm">terminal</span>
                                            </div>
                                            <div className="min-w-0">
                                                <p className="text-xs font-semibold">Python REPL Output</p>
                                                <p className="text-[10px] text-slate-500 line-clamp-2">Script executed: data_cleaning_v2.py (0.8s runtime)</p>
                                                <span className="text-[9px] text-slate-400 font-medium">22 mins ago • Session #8901</span>
                                            </div>
                                        </div>
                                        {/* Event Item (Error) */}
                                        <div className="flex gap-4 p-3 rounded-lg hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors border border-transparent hover:border-slate-100 dark:hover:border-slate-800">
                                            <div className="shrink-0 size-8 rounded-full bg-rose-500/10 flex items-center justify-center text-rose-500">
                                                <span className="material-symbols-outlined text-sm">error</span>
                                            </div>
                                            <div className="min-w-0">
                                                <p className="text-xs font-semibold">API Rate Limit Hit</p>
                                                <p className="text-[10px] text-slate-500 line-clamp-2">Provider 'OpenAI' returned 429 Error code</p>
                                                <span className="text-[9px] text-slate-400 font-medium">45 mins ago • Global</span>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </main>
            </div>
        </div>
    );
}
