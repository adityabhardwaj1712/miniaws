/**
 * pages/Alerts.jsx — Alert history and rule builder.
 */

import { useState, useEffect } from 'react';
import { Plus, Check, Trash2 } from 'lucide-react';
import { alertsAPI, serversAPI } from '../services/api';

export default function Alerts() {
  const [alerts, setAlerts] = useState([]);
  const [rules, setRules] = useState([]);
  const [servers, setServers] = useState([]);
  const [tab, setTab] = useState('history');
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ server_id: '', metric: 'cpu', operator: 'gt', threshold: 80, severity: 'warning', notify_email: '' });

  const load = () => {
    alertsAPI.list().then(r => setAlerts(r.data)).catch(() => {});
    alertsAPI.listRules().then(r => setRules(r.data)).catch(() => {});
    serversAPI.list().then(r => setServers(r.data)).catch(() => {});
  };

  useEffect(() => { load(); }, []);

  const createRule = async (e) => {
    e.preventDefault();
    await alertsAPI.createRule({ ...form, server_id: +form.server_id, threshold: +form.threshold });
    setShowForm(false);
    load();
  };

  const resolveAlert = async (id) => {
    await alertsAPI.resolve(id);
    load();
  };

  const deleteRule = async (id) => {
    await alertsAPI.deleteRule(id);
    load();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Alerts</h1>
          <p className="text-gray-500 text-sm mt-1">Monitor thresholds and incidents</p>
        </div>
        <button onClick={() => { setTab('rules'); setShowForm(true); }} className="btn-primary flex items-center gap-2"><Plus size={16} /> New Rule</button>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 bg-surface-800 rounded-xl p-1 w-fit">
        {['history', 'rules'].map(t => (
          <button key={t} onClick={() => setTab(t)} className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${tab === t ? 'bg-brand-600 text-white' : 'text-gray-400 hover:text-white'}`}>
            {t === 'history' ? 'Alert History' : 'Alert Rules'}
          </button>
        ))}
      </div>

      {tab === 'history' && (
        <div className="card overflow-hidden p-0">
          <table className="w-full">
            <thead>
              <tr className="border-b border-white/5">
                <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Status</th>
                <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Server</th>
                <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Value</th>
                <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Triggered</th>
                <th className="text-right px-6 py-3 text-xs text-gray-500 uppercase font-medium">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {alerts.map(a => (
                <tr key={a.id} className="hover:bg-white/[0.02]">
                  <td className="px-6 py-3"><span className={a.status === 'open' ? 'badge-critical' : 'badge-up'}>{a.status}</span></td>
                  <td className="px-6 py-3 text-sm text-gray-300">Server #{a.server_id}</td>
                  <td className="px-6 py-3 text-sm text-gray-400">{a.value.toFixed(1)}%</td>
                  <td className="px-6 py-3 text-xs text-gray-500">{new Date(a.triggered_at).toLocaleString()}</td>
                  <td className="px-6 py-3 text-right">
                    {a.status === 'open' && (
                      <button onClick={() => resolveAlert(a.id)} className="btn-ghost py-1 px-3 text-xs text-emerald-400"><Check size={13} /> Resolve</button>
                    )}
                  </td>
                </tr>
              ))}
              {alerts.length === 0 && <tr><td colSpan={5} className="px-6 py-12 text-center text-gray-600">No alerts.</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'rules' && (
        <div className="space-y-4">
          {/* Rule Form */}
          {showForm && (
            <form onSubmit={createRule} className="card space-y-4">
              <h3 className="text-sm font-semibold text-white">Create Alert Rule</h3>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Server</label>
                  <select className="input" value={form.server_id} onChange={e => setForm({...form, server_id: e.target.value})} required>
                    <option value="">Select...</option>
                    {servers.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
                  </select>
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Metric</label>
                  <select className="input" value={form.metric} onChange={e => setForm({...form, metric: e.target.value})}>
                    <option value="cpu">CPU</option>
                    <option value="ram">RAM</option>
                    <option value="disk">Disk</option>
                  </select>
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Operator</label>
                  <select className="input" value={form.operator} onChange={e => setForm({...form, operator: e.target.value})}>
                    <option value="gt">Greater Than</option>
                    <option value="lt">Less Than</option>
                  </select>
                </div>
                <div>
                  <label className="text-xs text-gray-400 mb-1 block">Threshold (%)</label>
                  <input type="number" className="input" value={form.threshold} onChange={e => setForm({...form, threshold: e.target.value})} min={0} max={100} />
                </div>
              </div>
              <div className="flex gap-2">
                <button type="button" onClick={() => setShowForm(false)} className="btn-ghost">Cancel</button>
                <button type="submit" className="btn-primary">Create Rule</button>
              </div>
            </form>
          )}

          {/* Rules list */}
          <div className="card overflow-hidden p-0">
            <table className="w-full">
              <thead>
                <tr className="border-b border-white/5">
                  <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Server</th>
                  <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Condition</th>
                  <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Severity</th>
                  <th className="text-right px-6 py-3 text-xs text-gray-500 uppercase font-medium">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {rules.map(r => (
                  <tr key={r.id} className="hover:bg-white/[0.02]">
                    <td className="px-6 py-3 text-sm text-gray-300">Server #{r.server_id}</td>
                    <td className="px-6 py-3 text-sm text-gray-400">{r.metric.toUpperCase()} {r.operator === 'gt' ? '>' : '<'} {r.threshold}%</td>
                    <td className="px-6 py-3"><span className={`badge-${r.severity}`}>{r.severity}</span></td>
                    <td className="px-6 py-3 text-right">
                      <button onClick={() => deleteRule(r.id)} className="btn-ghost py-1 px-3 text-xs text-red-400"><Trash2 size={13} /></button>
                    </td>
                  </tr>
                ))}
                {rules.length === 0 && <tr><td colSpan={4} className="px-6 py-12 text-center text-gray-600">No rules configured.</td></tr>}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
