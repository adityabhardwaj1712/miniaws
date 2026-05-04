/**
 * pages/ApiKeys.jsx — API key management with generate, copy, and revoke.
 */

import { useState, useEffect } from 'react';
import { Plus, Copy, Trash2, Key } from 'lucide-react';
import { apiKeysAPI } from '../services/api';

export default function ApiKeys() {
  const [keys, setKeys] = useState([]);
  const [newKey, setNewKey] = useState(null);
  const [name, setName] = useState('');
  const [showForm, setShowForm] = useState(false);

  const load = () => apiKeysAPI.list().then(r => setKeys(r.data)).catch(() => {});

  useEffect(() => { load(); }, []);

  const createKey = async (e) => {
    e.preventDefault();
    const { data } = await apiKeysAPI.create({ name: name || 'default' });
    setNewKey(data.api_key);
    setName('');
    setShowForm(false);
    load();
  };

  const deleteKey = async (id) => {
    if (!confirm('Revoke this API key? This cannot be undone.')) return;
    await apiKeysAPI.delete(id);
    load();
  };

  const copyKey = (key) => {
    navigator.clipboard.writeText(key);
    alert('API key copied to clipboard!');
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">API Keys</h1>
          <p className="text-gray-500 text-sm mt-1">Manage programmatic access keys</p>
        </div>
        <button onClick={() => setShowForm(!showForm)} className="btn-primary flex items-center gap-2"><Plus size={16} /> Generate Key</button>
      </div>

      {/* New key display */}
      {newKey && (
        <div className="card border-brand-500/30 bg-brand-600/10">
          <div className="flex items-center gap-2 mb-2">
            <Key size={16} className="text-brand-400" />
            <span className="text-sm font-semibold text-brand-300">New API Key Created</span>
          </div>
          <p className="text-xs text-amber-400 mb-2">⚠ Copy this key now. It will not be shown again.</p>
          <div className="flex gap-2">
            <code className="flex-1 bg-surface-900 rounded-xl px-4 py-2 text-xs font-mono text-gray-300 break-all">{newKey}</code>
            <button onClick={() => copyKey(newKey)} className="btn-ghost py-1 px-3"><Copy size={14} /></button>
          </div>
          <button onClick={() => setNewKey(null)} className="text-xs text-gray-500 mt-2 hover:text-white">Dismiss</button>
        </div>
      )}

      {/* Create Form */}
      {showForm && (
        <form onSubmit={createKey} className="card space-y-4">
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Key Name</label>
            <input className="input max-w-sm" value={name} onChange={e => setName(e.target.value)} placeholder="e.g. production-agent" />
          </div>
          <div className="flex gap-2">
            <button type="button" onClick={() => setShowForm(false)} className="btn-ghost">Cancel</button>
            <button type="submit" className="btn-primary">Generate</button>
          </div>
        </form>
      )}

      {/* Key List */}
      <div className="card overflow-hidden p-0">
        <table className="w-full">
          <thead>
            <tr className="border-b border-white/5">
              <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Name</th>
              <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Created</th>
              <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Last Used</th>
              <th className="text-right px-6 py-3 text-xs text-gray-500 uppercase font-medium">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {keys.map(k => (
              <tr key={k.id} className="hover:bg-white/[0.02]">
                <td className="px-6 py-4 text-sm font-medium text-white flex items-center gap-2">
                  <Key size={14} className="text-brand-400" /> {k.name}
                </td>
                <td className="px-6 py-4 text-xs text-gray-500">{new Date(k.created_at).toLocaleDateString()}</td>
                <td className="px-6 py-4 text-xs text-gray-500">{k.last_used ? new Date(k.last_used).toLocaleString() : 'Never'}</td>
                <td className="px-6 py-4 text-right">
                  <button onClick={() => deleteKey(k.id)} className="btn-ghost py-1 px-3 text-xs text-red-400 hover:text-red-300">
                    <Trash2 size={13} /> Revoke
                  </button>
                </td>
              </tr>
            ))}
            {keys.length === 0 && <tr><td colSpan={4} className="px-6 py-12 text-center text-gray-600">No API keys generated yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
