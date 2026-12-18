import React, { useState } from 'react';
import Header from './components/Header';
import KPIGrid from './components/KPIGrid';
import TemplateManager from './components/TemplateManager';
import AuditLogView from './components/AuditLogView';

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans">
      <Header activeTab={activeTab} setActiveTab={setActiveTab} />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {activeTab === 'dashboard' && (
          <div className="space-y-6">
            <KPIGrid />
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="card">
                <h3 className="text-lg font-semibold text-white mb-2">Google Sheets Cloud Sync</h3>
                <p className="text-slate-400 text-sm mb-4">
                  Real-time synchronization status with group workbook spreadsheets.
                </p>
                <div className="bg-slate-900 p-4 rounded-xl border border-slate-700 space-y-3">
                  <div className="flex justify-between items-center text-sm">
                    <span className="text-slate-300">Target Workbook:</span>
                    <a href="https://docs.google.com/spreadsheets" target="_blank" rel="noreferrer" className="text-blue-400 hover:underline flex items-center space-x-1">
                      <span>Open Google Sheet ↗</span>
                    </a>
                  </div>
                  <div className="flex justify-between items-center text-sm">
                    <span className="text-slate-300">Sync Status:</span>
                    <span className="text-green-400 font-semibold bg-green-500/10 px-2.5 py-0.5 rounded-full border border-green-500/20">Active & Idempotent</span>
                  </div>
                  <div className="flex justify-between items-center text-sm">
                    <span className="text-slate-300">Last Header Sync:</span>
                    <span className="text-slate-400 font-mono text-xs">Today, 08:30 AM</span>
                  </div>
                </div>
              </div>

              <div className="card">
                <h3 className="text-lg font-semibold text-white mb-2">Telegram Bot & Wizard Status</h3>
                <p className="text-slate-400 text-sm mb-4">
                  Active state machine and webhook receiver status.
                </p>
                <div className="bg-slate-900 p-4 rounded-xl border border-slate-700 space-y-3">
                  <div className="flex justify-between items-center text-sm">
                    <span className="text-slate-300">Webhook Endpoint:</span>
                    <span className="text-green-400 font-mono text-xs">/api/v1/webhook/telegram</span>
                  </div>
                  <div className="flex justify-between items-center text-sm">
                    <span className="text-slate-300">Active Commands:</span>
                    <span className="text-slate-200 font-mono text-xs">/new, /today, /update</span>
                  </div>
                  <div className="flex justify-between items-center text-sm">
                    <span className="text-slate-300">Validation Engine:</span>
                    <span className="text-blue-400 font-semibold">4-Tier Strict Enforcement</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'templates' && <TemplateManager />}
        {activeTab === 'audit' && <AuditLogView />}
      </main>

      <footer className="bg-slate-900 border-t border-slate-800 py-4 text-center text-xs text-slate-500">
        RoBiKa Data Pipeline & Telegram Reporting System • Powered by FastAPI & React
      </footer>
    </div>
  );
}
