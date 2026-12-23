import React, { useState } from 'react';
import { LayoutDashboard, Layers, FileSpreadsheet } from 'lucide-react';

export default function BottomNav({ activeTab, setActiveTab }) {
  const tabs = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'templates', label: 'Templates', icon: Layers },
    { id: 'audit', label: 'Audit Logs', icon: FileSpreadsheet },
  ];

  return (
    <nav className="fixed bottom-0 left-0 right-0 bg-[#111827] border-t border-[rgba(148,163,184,0.14)] z-50 px-4 py-2 flex justify-around items-center sm:hidden shadow-2xl">
      {tabs.map((tab) => {
        const Icon = tab.icon;
        const isActive = activeTab === tab.id;
        return (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex flex-col items-center space-y-1 py-1 px-3 rounded-xl transition-all ${
              isActive ? 'text-blue-400 bg-blue-500/10' : 'text-slate-400 hover:text-white'
            }`}
          >
            <Icon className="w-5 h-5" />
            <span className="text-[10px] font-medium">{tab.label}</span>
          </button>
        );
      })}
    </nav>
  );
}
