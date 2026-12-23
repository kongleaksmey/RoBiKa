import React, { useState, useEffect } from 'react';
import Header from './components/Header';
import BottomNav from './components/BottomNav';
import KPIGrid from './components/KPIGrid';
import TemplateManager from './components/TemplateManager';
import AuditLogView from './components/AuditLogView';
import { ShieldCheck, Copy, Check, ExternalLink, RefreshCw } from 'lucide-react';
import logo from './components/RoBiKa_Logo.jpg';

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [apiStatus, setApiStatus] = useState('online');
  const [backendUrl, setBackendUrl] = useState(import.meta.env.VITE_API_URL || 'https://robika.up.railway.app');
  const [copiedWebhook, setCopiedWebhook] = useState(false);
  const [copiedCommands, setCopiedCommands] = useState(false);

  const webhookUrl = `${backendUrl}/api/v1/webhook/telegram`;
  const botCommands = '/new, /today, /update';

  const copyToClipboard = (text, type) => {
    navigator.clipboard.writeText(text);
    if (type === 'webhook') {
      setCopiedWebhook(true);
      setTimeout(() => setCopiedWebhook(false), 2000);
    } else {
      setCopiedCommands(true);
      setTimeout(() => setCopiedCommands(false), 2000);
    }
  };

  return (
    <div className="min-h-screen bg-[#0b0f17] text-slate-100 flex flex-col font-sans pb-24 sm:pb-8">
      {/* Top Header */}
      <div className="hidden sm:block">
        <Header activeTab={activeTab} setActiveTab={setActiveTab} />
      </div>

      {/* Mobile Top Bar */}
      <div className="sm:hidden bg-[#111827] border-b border-[rgba(148,163,184,0.14)] px-4 py-3 flex justify-between items-center sticky top-0 z-40 shadow-sm">
        <div className="flex items-center space-x-2.5">
          <img src={logo} alt="RoBiKa Logo" className="w-7 h-7 rounded-lg object-cover border border-slate-700" />
          <span className="font-bold text-sm text-white tracking-wide">RoBiKa Automation</span>
        </div>
        <div className="flex items-center space-x-1.5 bg-slate-900 px-2.5 py-1 rounded-full border border-slate-800">
          <span className={`w-2 h-2 rounded-full ${apiStatus === 'online' ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`} />
          <span className="text-[11px] text-slate-300 capitalize">{apiStatus}</span>
        </div>
      </div>

      {/* Main Container */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-6 space-y-6">
        {/* Compact Dismissible Inline Pill for Status */}
        <div className="flex flex-wrap items-center justify-between gap-3 bg-[#111827] border border-[rgba(148,163,184,0.14)] px-4 py-2.5 rounded-xl text-xs">
          <div className="flex items-center space-x-2.5">
            <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold tracking-wide ${apiStatus === 'online' ? 'bg-green-500/10 text-green-400 border border-green-500/20' : 'bg-amber-500/10 text-amber-400 border border-amber-500/25'}`}>
              {apiStatus === 'online' ? 'Online' : 'Demo Mode'}
            </span>
            <span className="text-slate-300 font-mono text-[11px] truncate max-w-[200px] sm:max-w-md" title={backendUrl}>
              {backendUrl}
            </span>
          </div>
          <div className="flex items-center space-x-2">
            <button
              onClick={() => {
                setApiStatus('checking');
                fetch(`${backendUrl}/`)
                  .then((res) => res.json())
                  .then((data) => setApiStatus(data.status === 'active' ? 'online' : 'offline'))
                  .catch(() => setApiStatus('offline'));
              }}
              className="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg transition-colors flex items-center space-x-1"
            >
              <RefreshCw className="w-3 h-3" />
              <span>Retry</span>
            </button>
          </div>
        </div>

        {activeTab === 'dashboard' && (
          <div className="space-y-6">
            <KPIGrid backendUrl={backendUrl} />

            {/* 2-Column Inspector Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Google Sheets Sync Card */}
              <div className="bg-[#111827] border border-[rgba(148,163,184,0.14)] rounded-xl p-5 shadow-sm flex flex-col justify-between">
                <div>
                  <div className="flex justify-between items-center mb-4">
                    <h3 className="text-sm font-bold text-white uppercase tracking-wider">Google Sheets Cloud Sync</h3>
                    <a
                      href="https://docs.google.com/spreadsheets"
                      target="_blank"
                      rel="noreferrer"
                      className="px-3 py-1 bg-slate-800 hover:bg-slate-700 text-blue-400 hover:text-blue-300 text-xs font-medium rounded-lg transition-colors flex items-center space-x-1"
                    >
                      <span>Open Sheet</span>
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  </div>
                  <div className="space-y-3 text-xs">
                    <div className="flex justify-between items-center py-1.5 border-b border-slate-800">
                      <span className="text-slate-400 font-medium">Sync Status</span>
                      <span className="text-green-400 font-semibold bg-green-500/10 px-2.5 py-0.5 rounded-md border border-green-500/20">
                        Active & Idempotent
                      </span>
                    </div>
                    <div className="flex justify-between items-center py-1.5 border-b border-slate-800">
                      <span className="text-slate-400 font-medium">Last Synced</span>
                      <span className="text-slate-200 font-mono">Today, 08:30 AM</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Telegram Bot & Wizard Status Card */}
              <div className="bg-[#111827] border border-[rgba(148,163,184,0.14)] rounded-xl p-5 shadow-sm flex flex-col justify-between">
                <div>
                  <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-4">Telegram Bot & Wizard Status</h3>
                  <div className="space-y-3 text-xs">
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between py-1.5 border-b border-slate-800 gap-2">
                      <span className="text-slate-400 font-medium">Webhook URL</span>
                      <div className="flex items-center space-x-1.5">
                        <code className="bg-slate-900 text-blue-300 font-mono px-2 py-1 rounded text-[11px] truncate max-w-[160px] sm:max-w-[200px]" title={webhookUrl}>
                          {webhookUrl}
                        </code>
                        <button
                          onClick={() => copyToClipboard(webhookUrl, 'webhook')}
                          className="p-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded transition-colors"
                          title="Copy Webhook URL"
                        >
                          {copiedWebhook ? <Check className="w-3.5 h-3.5 text-green-400" /> : <Copy className="w-3.5 h-3.5" />}
                        </button>
                      </div>
                    </div>
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between py-1.5 border-b border-slate-800 gap-2">
                      <span className="text-slate-400 font-medium">Active Commands</span>
                      <div className="flex items-center space-x-1.5">
                        <code className="bg-slate-900 text-slate-200 font-mono px-2 py-1 rounded text-[11px]">
                          {botCommands}
                        </code>
                        <button
                          onClick={() => copyToClipboard(botCommands, 'commands')}
                          className="p-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded transition-colors"
                          title="Copy Commands"
                        >
                          {copiedCommands ? <Check className="w-3.5 h-3.5 text-green-400" /> : <Copy className="w-3.5 h-3.5" />}
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'templates' && <TemplateManager backendUrl={backendUrl} />}
        {activeTab === 'audit' && <AuditLogView backendUrl={backendUrl} />}
      </main>

      {/* Mobile Bottom Navigation (Always Stuck to Bottom) */}
      <BottomNav activeTab={activeTab} setActiveTab={setActiveTab} />

      {/* Footer */}
      <footer className="hidden sm:block border-t border-[rgba(148,163,184,0.14)] py-6 text-center text-xs text-slate-500">
        RoBiKa Data Pipeline & Telegram Mini App • FastAPI & React
      </footer>
    </div>
  );
}
