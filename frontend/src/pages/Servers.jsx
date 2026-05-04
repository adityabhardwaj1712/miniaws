/**
 * pages/Servers.jsx — Server list with add modal and ping.
 */

import { useState, useEffect } from 'react';
import { Plus, RefreshCw, Trash2, Wifi } from 'lucide-react';
import { serversAPI } from '../services/api';

export default function Servers() {
  const [servers, setServers] = useState([]);
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({ name: '', ip: '', port: 22, connection_type: 'agent' });
  const [pinging, setPinging] = useState(null);

  const load = () => serversAPI.list().then(r => setServers(r.data)).catch(() => {});

  useEffect(() => { load(); }, []);

  const addServer = async (e) => {
    e.preventDefault();
    await serversAPI.create(form);
    setForm({ name: '', ip: '', port: 22, connection_type: 'agent' });
    setShowModal(false);
    load();
  };

  const pingServer = async (id) => {
    setPinging(id);
    try {
      const { data } = await serversAPI.ping(id);
      setServers(prev => prev.map(s => s.id === id ? { ...s, status: data.status } : s));
    } catch {}
    setPinging(null);
  };

  const deleteServer = async (id) => {
    if (!confirm('Delete this server?')) return;
    await serversAPI.delete(id);
    load();
  };

  const statusBadge = (s) => {
    if (s === 'up') return <span className="badge-up">● Up</span>;
    if (s === 'down') return <span className="badge-down">● Down</span>;
    return <span className="badge-unknown">● Unknown</span>;
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Servers</h1>
          <p className="text-gray-500 text-sm mt-1">Manage monitored infrastructure</p>
        </div>
        <div className="flex gap-2">
          <button onClick={load} className="btn-ghost flex items-center gap-2"><RefreshCw size={16} /> Refresh</button>
          <button onClick={() => setShowModal(true)} className="btn-primary flex items-center gap-2"><Plus size={16} /> Add Server</button>
        </div>
      </div>

      {/* Table */}
      <div className="card overflow-hidden p-0">
        <table className="w-full">
          <thead>
            <tr className="border-b border-white/5">
              <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase tracking-wider font-medium">Name</th>
              <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase tracking-wider font-medium">IP Address</th>
              <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase tracking-wider font-medium">Type</th>
              <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase tracking-wider font-medium">Status</th>
              <th className="text-right px-6 py-3 text-xs text-gray-500 uppercase tracking-wider font-medium">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {servers.map(s => (
              <tr key={s.id} className="hover:bg-white/[0.02] transition-colors">
                <td className="px-6 py-4 text-sm font-medium text-white">{s.name}</td>
                <td className="px-6 py-4 text-sm text-gray-400 font-mono">{s.ip}:{s.port}</td>
                <td className="px-6 py-4 text-sm text-gray-400 capitalize">{s.connection_type}</td>
                <td className="px-6 py-4">{statusBadge(s.status)}</td>
                <td className="px-6 py-4 text-right space-x-2">
                  <button onClick={() => pingServer(s.id)} disabled={pinging === s.id} className="btn-ghost py-1 px-3 text-xs">
                    <Wifi size={13} className={pinging === s.id ? 'animate-pulse' : ''} />
                  </button>
                  <button onClick={() => deleteServer(s.id)} className="btn-ghost py-1 px-3 text-xs text-red-400 hover:text-red-300">
                    <Trash2 size={13} />
                  </button>
                </td>
              </tr>
            ))}
            {servers.length === 0 && (
              <tr><td colSpan={5} className="px-6 py-12 text-center text-gray-600">No servers added yet.</td></tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50" onClick={() => setShowModal(false)}>
          <form onClick={e => e.stopPropagation()} onSubmit={addServer} className="card w-full max-w-md space-y-4">
            <h2 className="text-lg font-semibold text-white">Add Server</h2>
            <div>
              <label className="text-sm text-gray-400 mb-1 block">Server Name</label>
              <input className="input" value={form.name} onChange={e => setForm({...form, name: e.target.value})} required />
            </div>
            <div className="grid grid-cols-3 gap-3">
              <div className="col-span-2">
                <label className="text-sm text-gray-400 mb-1 block">IP Address</label>
                <input className="input" value={form.ip} onChange={e => setForm({...form, ip: e.target.value})} required />
              </div>
              <div>
                <label className="text-sm text-gray-400 mb-1 block">Port</label>
                <input type="number" className="input" value={form.port} onChange={e => setForm({...form, port: +e.target.value})} />
              </div>
            </div>
            <div>
              <label className="text-sm text-gray-400 mb-1 block">Connection Type</label>
              <select className="input" value={form.connection_type} onChange={e => setForm({...form, connection_type: e.target.value})}>
                <option value="agent">Agent</option>
                <option value="ssh">SSH</option>
              </select>
            </div>
            <div className="flex gap-2 pt-2">
              <button type="button" onClick={() => setShowModal(false)} className="btn-ghost flex-1">Cancel</button>
              <button type="submit" className="btn-primary flex-1">Add Server</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
