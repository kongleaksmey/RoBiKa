import React, { useEffect, useState } from 'react';
import { Plus, Trash2, Layers, Check, RefreshCw, GripVertical } from 'lucide-react';

export default function TemplateManager({ backendUrl }) {
  const [fields, setFields] = useState([]);
  const [companies, setCompanies] = useState([]);
  const [companyId, setCompanyId] = useState('');
  const [groups, setGroups] = useState([]);
  const [chatId, setChatId] = useState('');
  const [sheet, setSheet] = useState(null);

  const [newKey, setNewKey] = useState('');
  const [newLabel, setNewLabel] = useState('');
  const [newType, setNewType] = useState('decimal');
  const [isRequired, setIsRequired] = useState(true);
  const [synced, setSynced] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');
  const [admin, setAdmin] = useState(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [companyName, setCompanyName] = useState('');
  const [adminEmail, setAdminEmail] = useState('');
  const [spreadsheetId, setSpreadsheetId] = useState('');
  const [spreadsheetUrl, setSpreadsheetUrl] = useState('');
  const [connectionStatus, setConnectionStatus] = useState('');

  const telegramInitData = window.Telegram?.WebApp?.initData || '';

  useEffect(() => {
    if (!telegramInitData) {
      setAuthChecked(true);
      return;
    }
    fetch(`${backendUrl}/api/v1/admin/me`, {
      headers: { 'X-Telegram-Init-Data': telegramInitData },
    })
      .then((response) => response.ok ? response.json() : null)
      .then((profile) => setAdmin(profile))
      .catch(() => setAdmin(null))
      .finally(() => setAuthChecked(true));
  }, [backendUrl, telegramInitData]);

  useEffect(() => {
    if (!telegramInitData) return;
    fetch(`${backendUrl}/api/v1/companies`, {
      headers: { 'X-Telegram-Init-Data': telegramInitData },
    })
      .then((response) => response.ok ? response.json() : [])
      .then((items) => {
        setCompanies(items);
        if (items.length && !companyId) setCompanyId(String(items[0].id));
      })
      .catch(() => setCompanies([]));
  }, [backendUrl, telegramInitData]);

  useEffect(() => {
    if (!companyId) {
      setGroups([]);
      setChatId('');
      return;
    }
    fetch(`${backendUrl}/api/v1/groups?company_id=${encodeURIComponent(companyId)}`, {
      headers: { 'X-Telegram-Init-Data': telegramInitData },
    })
      .then((response) => response.ok ? response.json() : [])
      .then((items) => {
        setGroups(items);
        setChatId(items.length ? String(items[0].chat_id) : '');
      })
      .catch(() => setGroups([]));
  }, [backendUrl, companyId, telegramInitData]);

  useEffect(() => {
    if (!chatId) return;
    const selected = groups.find((group) => String(group.chat_id) === String(chatId));
    setSheet(selected || null);
    if (!chatId) return;
    fetch(`${backendUrl}/api/v1/groups/${chatId}/template`, {
      headers: { 'X-Telegram-Init-Data': telegramInitData },
    })
      .then((response) => response.ok ? response.json() : null)
      .then((template) => {
        if (!template) return;
        setFields((template.fields || []).map((field) => ({
          key: field.field_key,
          label: field.field_label,
          type: (field.data_type || 'text').toUpperCase(),
          required: field.is_required,
        })));
      })
      .catch(() => {});
  }, [backendUrl, chatId, groups]);

  const ensureSheet = async () => {
    const response = await fetch(`${backendUrl}/api/v1/groups/${chatId}/ensure-sheet`, {
      method: 'POST',
      headers: {
        ...(telegramInitData ? { 'X-Telegram-Init-Data': telegramInitData } : {}),
      },
    });
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      setStatusMessage(body.detail || 'Could not access spreadsheet.');
      return;
    }
    const created = await response.json();
    setConnectionStatus(`Connected: ${created.title}`);
    setStatusMessage('');
    setSheet((current) => ({ ...(current || {}), spreadsheet_id: created.spreadsheet_id, sheet_url: created.sheet_url }));
  };

  const testSpreadsheet = async () => {
    if (!spreadsheetId.trim()) {
      setConnectionStatus('Spreadsheet ID is required.');
      return;
    }
    const response = await fetch(`${backendUrl}/api/v1/spreadsheets/test`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(telegramInitData ? { 'X-Telegram-Init-Data': telegramInitData } : {}),
      },
      body: JSON.stringify({ spreadsheet_id: spreadsheetId.trim() }),
    });
    const body = await response.json().catch(() => ({}));
    setConnectionStatus(response.ok ? `Connected: ${body.title}` : (body.detail || 'Connection failed.'));
  };

  const registerCompany = async (event) => {
    event.preventDefault();
    if (!companyName.trim() || !adminEmail.trim() || !spreadsheetId.trim()) {
      setStatusMessage('Company name, admin email, and Spreadsheet ID are required.');
      return;
    }
    const response = await fetch(`${backendUrl}/api/v1/companies`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(telegramInitData ? { 'X-Telegram-Init-Data': telegramInitData } : {}),
      },
      body: JSON.stringify({
        name: companyName.trim(),
        admin_email: adminEmail.trim(),
        spreadsheet_id: spreadsheetId.trim(),
        spreadsheet_url: spreadsheetUrl.trim() || undefined,
      }),
    });
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      setStatusMessage(body.detail || 'Could not register company.');
      return;
    }
    setStatusMessage('Company spreadsheet configuration saved.');
  };

  const addField = (e) => {
    e.preventDefault();
    if (!newKey || !newLabel) return;
    setFields([...fields, { key: newKey.toLowerCase().trim(), label: newLabel, type: newType.toUpperCase(), required: isRequired }]);
    setNewKey('');
    setNewLabel('');
    setIsRequired(true);
    setSynced(false);
  };

  const removeField = (index) => {
    setFields(fields.filter((_, i) => i !== index));
    setSynced(false);
  };

  const handleSyncSchema = async () => {
    if (!chatId) return;
    const response = await fetch(`${backendUrl}/api/v1/groups/${chatId}/template`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        ...(telegramInitData ? { 'X-Telegram-Init-Data': telegramInitData } : {}),
      },
      body: JSON.stringify({
        name: 'Daily Report',
        fields: fields.map((field) => ({
          field_key: field.key,
          field_label: field.label,
          data_type: field.type.toLowerCase(),
          is_required: field.required,
        })),
      }),
    });
    if (response.ok) {
      const result = await response.json().catch(() => ({}));
      if (result.sheet_header_sync === false) {
        setStatusMessage('Template saved, but Google Sheet headers could not be synced. Check the attached workbook and Railway Google credentials.');
        return;
      }
      setStatusMessage('');
      setSynced(true);
      setTimeout(() => setSynced(false), 3000);
    } else {
      const body = await response.json().catch(() => ({}));
      setStatusMessage(body.detail || 'Could not save template or sync headers.');
    }
  };

  if (!authChecked) {
    return (
      <div className="rounded-lg border border-slate-700 bg-slate-900 px-4 py-3 text-xs text-slate-300">
        Checking Telegram admin login…
      </div>
    );
  }

  if (!telegramInitData || !admin) {
    return (
      <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
        {!telegramInitData
          ? 'Open this Mini App from Telegram to register your account automatically.'
          : 'Telegram login could not be verified. Close and reopen the Mini App from Telegram.'}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <form onSubmit={registerCompany} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-[1fr_1fr_1fr_1fr_auto] gap-2 bg-[#111827] border border-[rgba(148,163,184,0.14)] p-4 rounded-xl">
        <input
          value={companyName}
          onChange={(event) => setCompanyName(event.target.value)}
          placeholder="Company name"
          className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-xs"
        />
        <input
          type="email"
          value={adminEmail}
          onChange={(event) => setAdminEmail(event.target.value)}
          placeholder="Super Admin Google email"
          className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-xs"
        />
        <input
          value={spreadsheetId}
          onChange={(event) => setSpreadsheetId(event.target.value)}
          placeholder="Google Spreadsheet ID"
          className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-xs"
        />
        <input
          value={spreadsheetUrl}
          onChange={(event) => setSpreadsheetUrl(event.target.value)}
          placeholder="Google Spreadsheet URL (optional)"
          className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-xs"
        />
        <div className="flex gap-2">
          <button type="button" onClick={testSpreadsheet} className="px-3 py-2 bg-slate-700 hover:bg-slate-600 text-white text-xs font-semibold rounded-lg">
            Test Connection
          </button>
          <button type="submit" className="px-3 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold rounded-lg">
            Save
          </button>
        </div>
        {connectionStatus && <div className="sm:col-span-2 lg:col-span-5 text-xs text-slate-300">{connectionStatus}</div>}
      </form>
      {/* Compact Page Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center bg-[#111827] border border-[rgba(148,163,184,0.14)] p-5 rounded-xl shadow-sm gap-4">
        <div>
          <div className="flex items-center space-x-2.5">
            <h2 className="text-base font-bold text-white flex items-center space-x-2">
              <Layers className="w-4 h-4 text-blue-400" />
              <span>Dynamic Report Template Manager</span>
            </h2>
            <span className="text-[10px] bg-blue-500/10 text-blue-400 px-2 py-0.5 rounded border border-blue-500/20 font-mono font-semibold">v1</span>
          </div>
          <p className="text-slate-400 text-xs mt-1">
            Configure custom reporting columns. Adding new fields automatically triggers Google Sheets header reconciliation.
          </p>
        </div>
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
          <select
            value={companyId}
            onChange={(event) => setCompanyId(event.target.value)}
            className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-xs min-w-52"
          >
            {!companies.length && <option value="">No companies found</option>}
            {companies.map((company) => (
              <option key={company.id} value={company.id}>
                {company.name}
              </option>
            ))}
          </select>
          <select
            value={chatId}
            onChange={(event) => setChatId(event.target.value)}
            className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-xs min-w-52"
          >
            {!groups.length && <option value="">No added groups found</option>}
            {groups.map((group) => (
              <option key={group.chat_id} value={group.chat_id}>
                {group.group_name} ({group.chat_id})
              </option>
            ))}
          </select>
        <button
          onClick={handleSyncSchema}
          className="whitespace-nowrap px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold rounded-lg transition-all shadow-sm flex items-center space-x-1.5"
        >
          {synced ? <Check className="w-3.5 h-3.5 text-green-300" /> : <RefreshCw className="w-3.5 h-3.5" />}
          <span>{synced ? 'Synced to Google Sheets!' : 'Sync Sheet Headers'}</span>
        </button>
        </div>
      </div>

      {chatId && (
        <div className="bg-[#111827] border border-[rgba(148,163,184,0.14)] p-4 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <div className="text-xs font-semibold text-white">Google Sheet</div>
            <div className="text-[11px] text-slate-400 mt-1">
              {sheet?.sheet_url ? 'Attached to this group.' : 'No spreadsheet attached yet.'}
            </div>
          </div>
          {sheet?.sheet_url ? (
            <a href={sheet.sheet_url} target="_blank" rel="noreferrer" className="px-3 py-2 bg-slate-800 hover:bg-slate-700 text-xs text-blue-300 rounded-lg">
              Open group spreadsheet
            </a>
          ) : (
            <button onClick={ensureSheet} className="px-3 py-2 bg-blue-600 hover:bg-blue-500 text-xs text-white rounded-lg">
              Test company spreadsheet
            </button>
          )}
        </div>
      )}

      {statusMessage && (
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-xs text-red-300">
          {statusMessage}
        </div>
      )}

      {/* 2-Column Workbench Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Active Template Fields Table (7 Cols) */}
        <div className="lg:col-span-7 bg-[#111827] border border-[rgba(148,163,184,0.14)] rounded-xl p-5 shadow-sm space-y-4">
          <div className="flex justify-between items-center border-b border-slate-800 pb-3">
            <h3 className="text-xs font-bold text-white uppercase tracking-wider">Active Template Fields</h3>
            <span className="text-xs text-slate-400 font-mono">{fields.length} columns defined</span>
          </div>

          <div className="space-y-2.5">
            {fields.map((f, i) => (
              <div key={i} className="flex items-center justify-between p-3 bg-slate-900/60 rounded-lg border border-slate-800 hover:border-slate-700 transition-colors">
                <div className="flex items-center space-x-3">
                  <GripVertical className="w-4 h-4 text-slate-600 cursor-grab" />
                  <div>
                    <div className="font-semibold text-white text-xs">{f.label}</div>
                    <code className="text-[11px] text-blue-400 font-mono">{f.key}</code>
                  </div>
                </div>
                <div className="flex items-center space-x-2.5">
                  <span className="text-[10px] bg-slate-800 text-slate-300 px-2 py-0.5 rounded border border-slate-700 font-semibold uppercase">
                    {f.type}
                  </span>
                  <span className={`text-[10px] px-2 py-0.5 rounded font-semibold ${f.required ? 'bg-purple-500/10 text-purple-400 border border-purple-500/20' : 'bg-slate-800 text-slate-400'}`}>
                    {f.required ? 'Required' : 'Optional'}
                  </span>
                  <button
                    onClick={() => removeField(i)}
                    className="p-1.5 text-slate-500 hover:text-red-400 hover:bg-red-500/10 rounded-md transition-colors"
                    title="Remove field"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right Column: Sticky "Add Custom Field" Card (5 Cols) */}
        <div className="lg:col-span-5">
          <div className="bg-[#111827] border border-[rgba(148,163,184,0.14)] rounded-xl p-5 shadow-sm sticky top-20 space-y-4">
            <h3 className="text-xs font-bold text-white uppercase tracking-wider border-b border-slate-800 pb-3">Add Custom Field</h3>
            <form onSubmit={addField} className="space-y-3.5">
              <div>
                <label className="block text-[11px] font-medium text-slate-300 mb-1">Field Label</label>
                <input
                  type="text"
                  placeholder="e.g. Inventory Count"
                  value={newLabel}
                  onChange={(e) => setNewLabel(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-xs focus:outline-none focus:border-blue-500"
                />
              </div>
              <div>
                <label className="block text-[11px] font-medium text-slate-300 mb-1">Field Key (snake_case)</label>
                <input
                  type="text"
                  placeholder="e.g. inventory_count"
                  value={newKey}
                  onChange={(e) => setNewKey(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-xs focus:outline-none focus:border-blue-500 font-mono"
                />
              </div>
              <div>
                <label className="block text-[11px] font-medium text-slate-300 mb-1">Data Type</label>
                <select
                  value={newType}
                  onChange={(e) => setNewType(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-xs focus:outline-none focus:border-blue-500"
                >
                  <option value="decimal">Decimal (Currency)</option>
                  <option value="integer">Integer (Whole number)</option>
                  <option value="text">Text / Notes</option>
                  <option value="date">Date</option>
                </select>
              </div>
              <div className="flex items-center justify-between pt-1">
                <span className="text-xs font-medium text-slate-300">Required field</span>
                <input
                  type="checkbox"
                  checked={isRequired}
                  onChange={(e) => setIsRequired(e.target.checked)}
                  className="w-4 h-4 rounded bg-slate-900 border-slate-700 text-blue-600 focus:ring-blue-500"
                />
              </div>
              <button type="submit" className="w-full py-2 bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold rounded-lg transition-all shadow-sm flex items-center justify-center space-x-1.5 mt-2">
                <Plus className="w-3.5 h-3.5" />
                <span>Add Field to Template</span>
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
