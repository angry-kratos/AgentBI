import { NavLink } from 'react-router-dom';
import { Bot, LayoutDashboard, History, Shield, BarChart3, Settings } from 'lucide-react';

export default function Sidebar() {
    const getNavClass = ({ isActive }) =>
        `flex items-center gap-3 px-3 py-2.5 rounded-lg transition-colors ${isActive
            ? 'active-nav text-primary'
            : 'hover:bg-slate-100 dark:hover:bg-slate-800'
        }`;

    return (
        <aside className="w-64 flex-shrink-0 flex flex-col border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-background-dark">
            <div className="p-6 flex items-center gap-3">
                <div className="size-10 bg-primary rounded-lg flex items-center justify-center text-white">
                    <Bot size={24} />
                </div>
                <div>
                    <h1 className="text-lg font-bold leading-tight">AgentOS</h1>
                    <p className="text-xs text-slate-500 dark:text-slate-400">Observability Platform</p>
                </div>
            </div>

            <nav className="flex-1 px-4 space-y-2 mt-4">
                <NavLink to="/" className={getNavClass} end>
                    <LayoutDashboard size={20} />
                    <span className="text-sm font-medium">Dashboard</span>
                </NavLink>
                <NavLink to="/sessions" className={getNavClass}>
                    <History size={20} />
                    <span className="text-sm font-medium">Sessions</span>
                </NavLink>
                <NavLink to="/safety" className={getNavClass}>
                    <Shield size={20} />
                    <span className="text-sm font-medium">Safety</span>
                </NavLink>
                <NavLink to="/analytics" className={getNavClass}>
                    <BarChart3 size={20} />
                    <span className="text-sm font-medium">Analytics</span>
                </NavLink>

                <div className="pt-4 pb-2 text-[10px] font-bold uppercase tracking-wider text-slate-400 px-3">
                    System
                </div>

                <NavLink to="/settings" className={getNavClass}>
                    <Settings size={20} />
                    <span className="text-sm font-medium">Settings</span>
                </NavLink>
            </nav>

            <div className="p-4 border-t border-slate-200 dark:border-slate-800">
                <div className="flex items-center gap-3 p-2 bg-slate-50 dark:bg-slate-800/50 rounded-xl cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors">
                    <div className="size-8 rounded-full bg-slate-300 dark:bg-slate-700 overflow-hidden">
                        <img
                            className="w-full h-full object-cover"
                            alt="User profile"
                            src="https://lh3.googleusercontent.com/aida-public/AB6AXuBSP2AvaeHg4f_RPB3Ze5bdnkd-c0ZbOyodqH8oCveVfZOwwdeQ38xyyV9vqoJjJAoorLybNBf_qTamFui5kdWfbIdS1vUwTNDl5W812MS3I0m5vmf117VcKY1HahWy60Mc5NO5rGjwzLj4vG0z6b6v19L4BOkuMghSN28bwSC7u84xaGTsuxLyY5f3ELvvC2V_6KbV-mZG5XC9DLnXRkUTJQhUx0NCZ75hEe0voNwSYAHvxuz1P8UaQLnvhCWYJ3fVwSCmsN2_LYU8"
                        />
                    </div>
                    <div className="flex-1 min-w-0">
                        <p className="text-sm font-semibold truncate">Alex Chen</p>
                        <p className="text-xs text-slate-500 truncate">Pro Account</p>
                    </div>
                </div>
            </div>
        </aside>
    );
}
