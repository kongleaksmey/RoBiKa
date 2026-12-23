import React, { useEffect, useState } from 'react';
import { FileSpreadsheet, CheckCircle, XCircle } from 'lucide-react';

export default function AuditLogView({ backendUrl }) {
  const [reports, setReports] = useState([]);

  useEffect(() => {
    fetch(`${backendUrl}/api/v1/reports`)
      .then((response) => response.ok ? response.json() : [])
      .then(setReports)
      .catch(() => setReports([]));
  }, [backendUrl]);

  const logs = reports.map((report) => ({
    id: report.id,
    uuid: report.id,
    field: Object.keys(report.data || {}).join(', ') || '—',
    old: '—',
    new: JSON.stringify(report.data || {}),
    user: report.employee || '—',
    status: report.status,
    time: report.created_at || '—',
  }));

  return (
    <div className="bg-[#111827] border border-[rgba(148,163,184,0.14)] rounded-xl p-6 shadow-sm space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-lg font-bold text-white flex items-center space-x-2">
            <FileSpreadsheet className="w-5 h-5 text-purple-400" />
            <span>Controlled Bidirectional Sync Audit Logs</span>
          </h2>
          <p className="text-slate-400 text-xs mt-1">
            Tracks direct edits made in Google Sheets via Apps Script webhooks (`report_change_logs`).
          </p>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-slate-800 text-slate-400 text-[11px] uppercase tracking-wider font-semibold">
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4">Report UUID</th>
              <th className="py-3 px-4">Field</th>
              <th className="py-3 px-4">Old Value</th>
              <th className="py-3 px-4">New Value</th>
              <th className="py-3 px-4">Editor</th>
              <th className="py-3 px-4">Time</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800 text-xs">
            {logs.map((log) => (
              <tr key={log.id} className="hover:bg-slate-800/40 transition-colors">
                <td className="py-3 px-4">
                  {log.status === 'SUCCESS' ? (
                    <span className="inline-flex items-center space-x-1 text-green-400 font-medium bg-green-500/10 px-2 py-0.5 rounded-md border border-green-500/20">
                      <CheckCircle className="w-3.5 h-3.5" />
                      <span>SUCCESS</span>
                    </span>
                  ) : (
                    <span className="inline-flex items-center space-x-1 text-red-400 font-medium bg-red-500/10 px-2 py-0.5 rounded-md border border-red-500/20" title="Protected field edit rejected">
                      <XCircle className="w-3.5 h-3.5" />
                      <span>REJECTED</span>
                    </span>
                  )}
                </td>
                <td className="py-3 px-4 font-mono text-slate-300 text-[11px]">{log.uuid}</td>
                <td className="py-3 px-4 font-semibold text-white">{log.field}</td>
                <td className="py-3 px-4 text-slate-400 line-through">{log.old}</td>
                <td className="py-3 px-4 text-green-400 font-medium">{log.new}</td>
                <td className="py-3 px-4 text-slate-300">{log.user}</td>
                <td className="py-3 px-4 text-slate-400 text-[11px]">{log.time}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
