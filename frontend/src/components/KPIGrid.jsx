import React from 'react';
import { MessageSquare, CheckCircle2, AlertTriangle, Send } from 'lucide-react';

export default function KPIGrid() {
  const stats = [
    { label: 'Messages Received', value: '42', change: '+12% today', icon: MessageSquare, color: 'text-blue-400', bg: 'bg-blue-500/10' },
    { label: 'Valid Reports', value: '36', change: '85.7% compliance', icon: CheckCircle2, color: 'text-green-400', bg: 'bg-green-500/10' },
    { label: 'Validation Errors', value: '4', change: 'Resolved via bot prompt', icon: AlertTriangle, color: 'text-amber-400', bg: 'bg-amber-500/10' },
    { label: 'Pending / Exported', value: '36 / 36', change: 'Google Sheets Live Sync', icon: Send, color: 'text-purple-400', bg: 'bg-purple-500/10' },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
      {stats.map((stat, idx) => {
        const Icon = stat.icon;
        return (
          <div key={idx} className="card bg-slate-800/80 backdrop-blur border border-slate-700/80 hover:border-slate-600 transition-all">
            <div className="flex items-center justify-between mb-4">
              <span className="text-slate-400 text-sm font-medium">{stat.label}</span>
              <div className={`p-3 rounded-xl ${stat.bg} ${stat.color}`}>
                <Icon className="w-5 h-5" />
              </div>
            </div>
            <div className="text-3xl font-bold text-white mb-1">{stat.value}</div>
            <div className="text-xs text-slate-400 font-medium">{stat.change}</div>
          </div>
        );
      })}
    </div>
  );
}
