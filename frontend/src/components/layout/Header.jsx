import { Search, Bell, Download } from 'lucide-react';

export default function Header() {
    return (
        <header className="h-16 flex items-center justify-between px-8 border-b border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-background-dark/80 backdrop-blur-md z-10 sticky top-0">
            <div className="flex items-center gap-6">
                <h2 className="text-xl font-bold">System Overview</h2>
                <div className="relative w-64 group">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-sm" size={16} />
                    <input
                        className="w-full bg-slate-100 dark:bg-slate-800/50 border border-transparent rounded-lg pl-10 pr-4 py-1.5 text-sm transition-all focus:bg-white dark:focus:bg-slate-800 focus:border-primary focus:ring-2 focus:ring-primary/20 outline-none"
                        placeholder="Search sessions..."
                        type="text"
                    />
                </div>
            </div>

            <div className="flex items-center gap-4">
                <button className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 relative transition-colors">
                    <Bell size={20} />
                    <span className="absolute top-2 right-2 w-2 h-2 bg-red-500 rounded-full animate-pulse"></span>
                </button>
                <button className="bg-primary hover:bg-primary/90 hover:scale-105 active:scale-95 text-white px-4 py-2 rounded-lg text-sm font-semibold flex items-center gap-2 transition-all shadow-sm shadow-primary/20">
                    <Download size={16} />
                    Export Report
                </button>
            </div>
        </header>
    );
}
