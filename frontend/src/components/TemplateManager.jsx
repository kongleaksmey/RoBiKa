import React, { useEffect, useState } from 'react';
import { Plus, Trash2, Layers, Check, RefreshCw, GripVertical } from 'lucide-react';

export default function TemplateManager({ backendUrl }) {
  const [fields, setFields] = useState([]);
  const [chatId, setChatId] = useState(import.meta.env.VITE_TELEGRAM_CHAT_ID || '');

  const [newKey, setNewKey] = useState('');
  const [newLabel, setNewLabel] = useState('');
  const [newType, setNewType] = useState('decimal');
  const [isRequired, setIsRequired] = useState(true);
  const [synced, setSynced] = useState(false);

  useEffect(() => {
    if (!chatId) return;
    fetch(`${backendUrl}/api/v1/groups/${chatId}/template`)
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
  }, [backendUrl, chatId]);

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
        ...(import.meta.env.VITE_ADMIN_API_KEY ? { 'X-Admin-Key': import.meta.env.VITE_ADMIN_API_KEY } : {}),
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
      setSynced(true);
      setTimeout(() => setSynced(false), 3000);
    }
  };

  return (
    <div className="space-y-6">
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
        <div className="flex items-center gap-2">
          <input
            value={chatId}
            onChange={(event) => setChatId(event.target.value)}
            placeholder="Telegram chat ID"
            className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-xs"
          />
        <button
          onClick={handleSyncSchema}
          className="whitespace-nowrap px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold rounded-lg transition-all shadow-sm flex items-center space-x-1.5"
        >
          {synced ? <Check className="w-3.5 h-3.5 text-green-300" /> : <RefreshCw className="w-3.5 h-3.5" />}
          <span>{synced ? 'Synced to Google Sheets!' : 'Sync Sheet Headers'}</span>
        </button>
        </div>
      </div>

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
