import React from 'react';
import { FileSpreadsheet, CheckCircle, XCircle } from 'lucide-react';

export default function AuditLogView() {
  const logs = [
    { id: '1', uuid: 'abc-101...', field: 'sales', old: '200.00', new: '250.00', user: 'admin@sme.com', source: 'GOOGLE_SHEETS', status: 'SUCCESS', time: '10:15 AM' },
    { id: '2', uuid: 'abc-102...', field: 'report_date', old: '2026-12-16', new: '2026-12-17', user: 'admin@sme.com', source: 'GOOGLE_SHEETS', status: 'REJECTED', time: '09:42 AM' },
    { id: '3', uuid: 'abc-105...', field: 'expenses', old: '30.00', new: '40.00', user: 'manager@sme.com', source: 'GOOGLE_SHEETS', status: 'SUCCESS', time: 'Yesterday' },
  ];

  return (
    <div className="card space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center space-x-2">
            <FileSpreadsheet className="w-5 h-5 text-purple-400" />
            <span>Controlled Bidirectional Sync Audit Logs</span>
          </h2>
          <p className="text-slate-400 text-sm mt-1">
            Tracks direct edits made in Google Sheets via Apps Script webhooks (`report_change_logs`).
          </p>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-slate-700 text-slate-400 text-xs uppercase tracking-wider">
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4">Report UUID</th>
              <th className="py-3 px-4">Field</th>
              <th className="py-3 px-4">Old Value</th>
              <th className="py-3 px-4">New Value</th>
              <th className="py-3 px-4">Editor</th>
              <th className="py-3 px-4">Time</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700 text-sm">
            {logs.map((log) => (
              <tr key={log.id} className="hover:bg-slate-700/30 transition-colors">
                <td className="py-3 px-4">
                  {log.status === 'SUCCESS' ? (
                    <span className="flex items-center space-x-1 text-green-400 font-medium">
                      <CheckCircle className="w-4 h-4" />
                      <span>SUCCESS</span>
                    </span>
                  ) : (
                    <span className="flex items-center space-x-1 text-red-400 font-medium" title="Protected field edit rejected">
                      <XCircle className="w-4 h-4" />
                      <span>REJECTED</span>
                    </span>
                  )}
                </td>
                <td className="py-3 px-4 font-mono text-slate-300 text-xs">{log.uuid}</td>
                <td className="py-3 px-4 font-semibold text-white">{log.field}</td>
                <td className="py-3 px-4 text-slate-400 line-through">{log.old}</td>
                <td className="py-3 px-4 text-green-400 font-medium">{log.new}</td>
                <td className="py-3 px-4 text-slate-300">{log.user}</td>
                <td className="py-3 px-4 text-slate-400 text-xs">{log.time}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
