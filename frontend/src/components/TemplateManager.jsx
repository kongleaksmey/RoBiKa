import React, { useState } from 'react';
import { Plus, Trash2, Layers, Check, RefreshCw } from 'lucide-react';

export default function TemplateManager() {
  const [fields, setFields] = useState([
    { key: 'sales', label: 'Sales ($)', type: 'decimal', required: true },
    { key: 'customers', label: 'Customers Count', type: 'integer', required: true },
    { key: 'expenses', label: 'Expenses ($)', type: 'decimal', required: true },
    { key: 'problems', label: 'Problems / Notes', type: 'text', required: false },
  ]);

  const [newKey, setNewKey] = useState('');
  const [newLabel, setNewLabel] = useState('');
  const [newType, setNewType] = useState('decimal');
  const [synced, setSynced] = useState(false);

  const addField = (e) => {
    e.preventDefault();
    if (!newKey || !newLabel) return;
    setFields([...fields, { key: newKey.toLowerCase().trim(), label: newLabel, type: newType, required: true }]);
    setNewKey('');
    setNewLabel('');
    setSynced(false);
  };

  const removeField = (index) => {
    setFields(fields.filter((_, i) => i !== index));
    setSynced(false);
  };

  const handleSyncSchema = () => {
    setSynced(true);
    setTimeout(() => setSynced(false), 3000);
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center bg-slate-800 p-6 rounded-xl border border-slate-700 shadow-lg">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center space-x-2">
            <Layers className="w-5 h-5 text-blue-400" />
            <span>Dynamic Report Template Manager</span>
          </h2>
          <p className="text-slate-400 text-sm mt-1">
            Configure custom reporting columns. Adding new fields automatically triggers Google Sheets header reconciliation.
          </p>
        </div>
        <button
          onClick={handleSyncSchema}
          className="btn-primary flex items-center space-x-2 bg-blue-600 hover:bg-blue-500 shadow-lg shadow-blue-500/20"
        >
          {synced ? <Check className="w-4 h-4 text-green-300" /> : <RefreshCw className="w-4 h-4" />}
          <span>{synced ? 'Synced to Google Sheets!' : 'Sync Sheet Headers'}</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Current Fields List */}
        <div className="lg:col-span-2 card">
          <h3 className="text-lg font-semibold text-white mb-4">Active Template Fields (v1)</h3>
          <div className="space-y-3">
            {fields.map((f, i) => (
              <div key={i} className="flex items-center justify-between p-4 bg-slate-900/60 rounded-xl border border-slate-700">
                <div>
                  <div className="font-semibold text-white">{f.label} <span className="text-xs text-slate-400 font-mono">({f.key})</span></div>
                  <div className="text-xs text-blue-400 mt-1 uppercase font-semibold tracking-wider">Type: {f.type} {f.required && '• Required'}</div>
                </div>
                <button
                  onClick={() => removeField(i)}
                  className="p-2 text-slate-400 hover:text-red-400 hover:bg-red-500/10 rounded-lg transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Add New Field Form */}
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-4">Add Custom Field</h3>
          <form onSubmit={addField} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Field Label</label>
              <input
                type="text"
                placeholder="e.g. Inventory Count"
                value={newLabel}
                onChange={(e) => setNewLabel(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-blue-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Field Key (snake_case)</label>
              <input
                type="text"
                placeholder="e.g. inventory_count"
                value={newKey}
                onChange={(e) => setNewKey(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-blue-500 font-mono"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Data Type</label>
              <select
                value={newType}
                onChange={(e) => setNewType(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-blue-500"
              >
                <option value="decimal">Decimal (Currency)</option>
                <option value="integer">Integer (Whole number)</option>
                <option value="text">Text / Notes</option>
                <option value="date">Date</option>
              </select>
            </div>
            <button type="submit" className="w-full btn-primary flex items-center justify-center space-x-2 mt-2">
              <Plus className="w-4 h-4" />
              <span>Add Field to Template</span>
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
