import React, { useEffect, useState } from 'react';
import { MessageSquare, CheckCircle2, AlertTriangle, Send } from 'lucide-react';

export default function KPIGrid({ backendUrl }) {
  const [summary, setSummary] = useState(null);

  useEffect(() => {
    fetch(`${backendUrl}/api/v1/dashboard`)
      .then((response) => response.ok ? response.json() : null)
      .then(setSummary)
      .catch(() => setSummary(null));
  }, [backendUrl]);

  const stats = [
    { label: 'Messages Received', value: summary ? summary.total_reports : '—', change: 'Stored reports', icon: MessageSquare, color: 'text-blue-400', bg: 'bg-blue-500/10' },
    { label: 'Valid Reports', value: summary ? summary.total_reports : '—', change: 'Database records', icon: CheckCircle2, color: 'text-green-400', bg: 'bg-green-500/10' },
    { label: 'Validation Errors', value: '—', change: 'Validation queue', icon: AlertTriangle, color: 'text-amber-400', bg: 'bg-amber-500/10' },
    { label: 'Pending / Exported', value: summary ? `${summary.pending_reports} / ${summary.exported_reports}` : '—', change: 'Google Sheets sync', icon: Send, color: 'text-purple-400', bg: 'bg-purple-500/10' },
  ];

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
      {stats.map((stat, idx) => {
        const Icon = stat.icon;
        return (
          <div key={idx} className="bg-[#111827] border border-[rgba(148,163,184,0.14)] rounded-xl p-4 sm:p-5 flex flex-col justify-between hover:border-slate-600 transition-all shadow-sm">
            <div className="flex items-start justify-between mb-3">
              <span className="text-[11px] font-semibold tracking-wider text-slate-400 uppercase">{stat.label}</span>
              <div className={`p-2 rounded-lg ${stat.bg} ${stat.color}`}>
                <Icon className="w-4 h-4" />
              </div>
            </div>
            <div>
              <div className="text-2xl sm:text-3xl font-bold text-white tracking-tight tabular-nums mb-1">{stat.value}</div>
              <div className="text-[11px] font-medium text-slate-400">{stat.change}</div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
