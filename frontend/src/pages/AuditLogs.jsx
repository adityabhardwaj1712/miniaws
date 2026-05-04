/**
 * pages/AuditLogs.jsx — Immutable audit log viewer.
 */

import { useState, useEffect } from 'react';
import { ShieldCheck, Filter } from 'lucide-react';
import { auditAPI } from '../services/api';

export default function AuditLogs() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [filters, setFilters] = useState({ resource_type: '', action: '' });

  const load = () => {
    setLoading(true);
    auditAPI.list({ ...filters, limit: 100 })
      .then(r => {
        setLogs(r.data);
        setError(null);
      })
      .catch(e => setError(e.response?.data?.detail || "Admin access required"))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, [filters]);

  const getActionColor = (action) => {
    switch(action) {
      case 'create': return 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20';
      case 'delete': return 'text-red-400 bg-red-500/10 border-red-500/20';
      case 'update': return 'text-blue-400 bg-blue-500/10 border-blue-500/20';
      default: return 'text-gray-400 bg-gray-500/10 border-gray-500/20';
    }
  };

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center h-[60vh]">
        <ShieldCheck size={48} className="text-red-500 mb-4" />
        <h2 className="text-xl font-bold text-white mb-2">Access Denied</h2>
        <p className="text-gray-400">{error}</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Audit Logs</h1>
          <p className="text-gray-500 text-sm mt-1">Immutable record of all mutating actions</p>
        </div>
        <div className="flex gap-3 bg-surface-800 p-2 rounded-xl border border-white/5">
          <Filter size={16} className="text-gray-500 ml-2 mt-2" />
          <select className="bg-transparent text-sm text-gray-300 outline-none pr-4" value={filters.action} onChange={e => setFilters({...filters, action: e.target.value})}>
            <option value="">All Actions</option>
            <option value="create">Create</option>
            <option value="update">Update</option>
            <option value="delete">Delete</option>
          </select>
          <div className="w-px h-6 bg-white/10 mt-1"></div>
          <select className="bg-transparent text-sm text-gray-300 outline-none pr-2" value={filters.resource_type} onChange={e => setFilters({...filters, resource_type: e.target.value})}>
            <option value="">All Resources</option>
            <option value="servers">Servers</option>
            <option value="teams">Teams</option>
            <option value="runbooks">Runbooks</option>
            <option value="secrets">Secrets</option>
          </select>
        </div>
      </div>

      <div className="card overflow-hidden p-0">
        <table className="w-full">
          <thead>
            <tr className="border-b border-white/5 bg-surface-900/50">
              <th className="text-left px-6 py-4 text-xs font-semibold text-gray-400 uppercase tracking-wider">Timestamp</th>
              <th className="text-left px-6 py-4 text-xs font-semibold text-gray-400 uppercase tracking-wider">User ID</th>
              <th className="text-left px-6 py-4 text-xs font-semibold text-gray-400 uppercase tracking-wider">Action</th>
              <th className="text-left px-6 py-4 text-xs font-semibold text-gray-400 uppercase tracking-wider">Resource</th>
              <th className="text-left px-6 py-4 text-xs font-semibold text-gray-400 uppercase tracking-wider">IP Address</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {logs.map(log => (
              <tr key={log.id} className="hover:bg-white/[0.02] transition-colors">
                <td className="px-6 py-3 text-xs text-gray-400 font-mono">{new Date(log.timestamp).toLocaleString()}</td>
                <td className="px-6 py-3 text-sm text-gray-300">{log.user_id || 'System'}</td>
                <td className="px-6 py-3">
                  <span className={`px-2.5 py-0.5 rounded-full border text-[10px] font-bold uppercase tracking-wider ${getActionColor(log.action)}`}>
                    {log.action}
                  </span>
                </td>
                <td className="px-6 py-3">
                  <span className="text-sm text-gray-300 font-medium capitalize">{log.resource_type}</span>
                  {log.resource_id && <span className="text-xs text-gray-500 ml-2">#{log.resource_id}</span>}
                </td>
                <td className="px-6 py-3 text-xs text-gray-500 font-mono">{log.ip_address || '-'}</td>
              </tr>
            ))}
            {logs.length === 0 && !loading && <tr><td colSpan={5} className="px-6 py-12 text-center text-gray-500">No audit logs match filters.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
