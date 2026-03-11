import React, { useState } from 'react';
import { Settings as SettingsIcon, Database, Cpu, Globe, Save, RotateCcw } from 'lucide-react';
import { Card, PageIntro } from '../components/ui';

const defaultConfig = {
    ollama_url: 'http://localhost:11434',
    ollama_model: 'qwen3.5:4b',
    api_url: 'http://localhost:8000',
    db_path: './agentbi.db',
    retention_days: 30,
    auto_diagnose: true,
};

function InputField({ label, icon, value, onChange, placeholder }) {
    const IconComponent = icon;

    return (
        <div className="flex flex-col gap-2">
            <label className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#4A6B80]">
                <IconComponent size={14} /> {label}
            </label>
            <input
                type="text"
                value={value}
                onChange={e => onChange(e.target.value)}
                placeholder={placeholder}
                className="bg-[#0E161B] border border-[#1C2D37] text-white text-sm rounded-lg px-4 py-3 focus:outline-none focus:border-[#13A4EC]/50 focus:ring-1 focus:ring-[#13A4EC]/50 transition-all placeholder:text-[#4A6B80]"
            />
        </div>
    );
}

export default function Settings() {
    const [config, setConfig] = useState(() => {
        const saved = localStorage.getItem('agentbi_settings');
        return saved ? JSON.parse(saved) : defaultConfig;
    });

    const handleSave = () => {
        localStorage.setItem('agentbi_settings', JSON.stringify(config));
        alert('Settings saved!');
    };

    const handleReset = () => {
        setConfig(defaultConfig);
        localStorage.setItem('agentbi_settings', JSON.stringify(defaultConfig));
    };

    return (
        <div className="mx-auto flex w-full max-w-4xl flex-col gap-6">
            <PageIntro
                eyebrow="Settings"
                title="Runtime configuration"
                description="Local preferences for the LLM endpoint, dashboard API, and retention policies."
            />

            {/* LLM Configuration */}
            <Card>
                <h3 className="mb-4 flex items-center gap-2 text-lg font-bold text-white">
                    <Cpu size={18} className="text-[#13A4EC]" /> LLM Configuration
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <InputField label="Ollama URL" icon={Globe} value={config.ollama_url}
                        onChange={v => setConfig({ ...config, ollama_url: v })} placeholder="http://localhost:11434" />
                    <InputField label="Model Name" icon={Cpu} value={config.ollama_model}
                        onChange={v => setConfig({ ...config, ollama_model: v })} placeholder="qwen3.5:4b" />
                </div>
            </Card>

            {/* Platform Configuration */}
            <Card>
                <h3 className="mb-4 flex items-center gap-2 text-lg font-bold text-white">
                    <Database size={18} className="text-[#10B981]" /> Platform Configuration
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <InputField label="API URL" icon={Globe} value={config.api_url}
                        onChange={v => setConfig({ ...config, api_url: v })} placeholder="http://localhost:8000" />
                    <InputField label="Database Path" icon={Database} value={config.db_path}
                        onChange={v => setConfig({ ...config, db_path: v })} placeholder="./agentbi.db" />
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
                    <div className="flex flex-col gap-2">
                        <label className="text-xs font-bold text-[#4A6B80] uppercase tracking-wider">Data Retention (days)</label>
                        <input type="number" value={config.retention_days} onChange={e => setConfig({ ...config, retention_days: parseInt(e.target.value) || 30 })}
                            className="bg-[#0E161B] border border-[#1C2D37] text-white text-sm rounded-lg px-4 py-3 focus:outline-none focus:border-[#13A4EC]/50 w-full" />
                    </div>
                    <div className="flex flex-col gap-2">
                        <label className="text-xs font-bold text-[#4A6B80] uppercase tracking-wider">Auto Diagnose Sessions</label>
                        <button onClick={() => setConfig({ ...config, auto_diagnose: !config.auto_diagnose })}
                            className={`h-12 rounded-lg text-sm font-semibold transition-colors ${config.auto_diagnose ? 'bg-[#10B981]/10 text-[#10B981] border border-[#10B981]/20' : 'bg-[#131E24] text-[#829AB1] border border-[#1C2D37]'}`}>
                            {config.auto_diagnose ? 'Enabled' : 'Disabled'}
                        </button>
                    </div>
                </div>
            </Card>

            {/* System Info */}
            <Card>
                <h3 className="mb-4 flex items-center gap-2 text-lg font-bold text-white">
                    <SettingsIcon size={18} className="text-[#829AB1]" /> System Info
                </h3>
                <div className="grid grid-cols-2 gap-4">
                    <div className="bg-[#0E161B] border border-[#1C2D37] rounded-lg p-3">
                        <p className="text-xs text-[#4A6B80]">Version</p>
                        <p className="text-sm text-white font-medium">v2.0.0-beta</p>
                    </div>
                    <div className="bg-[#0E161B] border border-[#1C2D37] rounded-lg p-3">
                        <p className="text-xs text-[#4A6B80]">Database</p>
                        <p className="text-sm text-white font-medium">SQLite</p>
                    </div>
                </div>
            </Card>

            {/* Action Buttons */}
            <div className="flex gap-3 justify-end">
                <button onClick={handleReset}
                    className="flex items-center gap-2 bg-[#131E24] border border-[#1C2D37] text-[#829AB1] hover:text-white px-5 py-2.5 rounded-lg text-sm font-semibold transition-colors">
                    <RotateCcw size={16} /> Reset Defaults
                </button>
                <button onClick={handleSave}
                    className="flex items-center gap-2 bg-[#13A4EC] hover:bg-[#1089C5] text-white px-5 py-2.5 rounded-lg text-sm font-semibold transition-colors shadow-lg shadow-[#13A4EC]/20">
                    <Save size={16} /> Save Settings
                </button>
            </div>
        </div>
    );
}
