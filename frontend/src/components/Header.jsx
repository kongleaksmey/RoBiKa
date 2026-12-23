import React from 'react';
import { LayoutDashboard, Layers, FileSpreadsheet } from 'lucide-react';

export default function Header({ activeTab, setActiveTab }) {
  const tabs = [
    { id: 'dashboard', label: 'Dashboard & KPIs', icon: LayoutDashboard },
    { id: 'templates', label: 'Template Manager', icon: Layers },
    { id: 'audit', label: 'Audit & Change Logs', icon: FileSpreadsheet },
  ];

  return (
    <header className="bg-[#111827] border-b border-[rgba(148,163,184,0.14)] sticky top-0 z-50 h-[56px] flex items-center">
      <div className="max-w-6xl mx-auto px-6 w-full flex justify-between items-center">
        <div className="flex items-center space-x-3">
          <div className="bg-blue-600/20 text-blue-400 p-1.5 rounded-lg font-bold flex items-center justify-center border border-blue-500/30">
            🤖
          </div>
          <div className="flex items-center space-x-2">
            <span className="text-base font-bold text-white tracking-wide">RoBiKa</span>
            <span className="text-[11px] bg-slate-800 text-slate-300 px-2 py-0.5 rounded-md border border-slate-700 font-medium">
              Telegram Mini App & Admin
            </span>
          </div>
        </div>

        {/* Segmented Pill Switcher */}
        <nav className="flex space-x-1 bg-slate-900 p-1 rounded-xl border border-[rgba(148,163,184,0.14)]">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center space-x-2 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-all duration-200 ${
                  isActive
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-slate-400 hover:text-white hover:bg-slate-800/60'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
