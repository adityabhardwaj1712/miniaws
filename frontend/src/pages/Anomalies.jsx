/**
 * pages/Anomalies.jsx — View AI-detected anomalies.
 */

import { useState, useEffect } from 'react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceArea } from 'recharts';
import { CheckCircle, ActivitySquare } from 'lucide-react';
import { anomaliesAPI, serversAPI } from '../services/api';

export default function Anomalies() {
  const [anomalies, setAnomalies] = useState([]);
  const [summary, setSummary] = useState(null);
  const [servers, setServers] = useState([]);
  const [selectedServer, setSelectedServer] = useState('');
  const [severity, setSeverity] = useState('');

  const load = () => {
    anomaliesAPI.summary().then(r => setSummary(r.data)).catch(() => {});
    serversAPI.list().then(r => {
      setServers(r.data);
      if (r.data.length > 0 && !selectedServer) setSelectedServer(r.data[0].id);
    }).catch(() => {});
  };

  useEffect(() => { load(); }, []);

  useEffect(() => {
    if (!selectedServer) return;
    anomaliesAPI.list(selectedServer, { severity: severity || undefined }).then(r => {
      setAnomalies(r.data.map(a => ({
        ...a,
        time: new Date(a.timestamp).toLocaleTimeString('en', { hour: '2-digit', minute: '2-digit' })
      })));
    }).catch(() => setAnomalies([]));
  }, [selectedServer, severity]);

  const resolveAnomaly = async (id) => {
    await anomaliesAPI.resolve(id);
    load();
    if (selectedServer) {
      anomaliesAPI.list(selectedServer, { severity: severity || undefined }).then(r => {
        setAnomalies(r.data.map(a => ({
          ...a,
          time: new Date(a.timestamp).toLocaleTimeString('en', { hour: '2-digit', minute: '2-digit' })
        })));
      });
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">AI Anomalies</h1>
        <p className="text-gray-500 text-sm mt-1">Machine-learning detected metric anomalies</p>
      </div>

      {summary && (
        <div className="grid grid-cols-5 gap-4">
          <div className="card text-center p-4">
            <p className="text-2xl font-bold text-white">{summary.total}</p>
            <p className="text-xs text-gray-500 uppercase">Total</p>
          </div>
          <div className="card text-center p-4 border-b-2 border-b-red-500">
            <p className="text-2xl font-bold text-red-500">{summary.critical}</p>
            <p className="text-xs text-gray-500 uppercase">Critical</p>
          </div>
          <div className="card text-center p-4 border-b-2 border-b-orange-500">
            <p className="text-2xl font-bold text-orange-500">{summary.high}</p>
            <p className="text-xs text-gray-500 uppercase">High</p>
          </div>
          <div className="card text-center p-4 border-b-2 border-b-yellow-500">
            <p className="text-2xl font-bold text-yellow-500">{summary.medium}</p>
            <p className="text-xs text-gray-500 uppercase">Medium</p>
          </div>
          <div className="card text-center p-4 border-b-2 border-b-blue-500">
            <p className="text-2xl font-bold text-blue-500">{summary.low}</p>
            <p className="text-xs text-gray-500 uppercase">Low</p>
          </div>
        </div>
      )}

      <div className="flex gap-4">
        <select className="input max-w-xs" value={selectedServer} onChange={e => setSelectedServer(e.target.value)}>
          <option value="">Select server...</option>
          {servers.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
        </select>
        <select className="input max-w-xs" value={severity} onChange={e => setSeverity(e.target.value)}>
          <option value="">All Severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
      </div>

      <div className="card overflow-hidden p-0">
        <table className="w-full">
          <thead>
            <tr className="border-b border-white/5">
              <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Time</th>
              <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Metric</th>
              <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Severity</th>
              <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Actual</th>
              <th className="text-left px-6 py-3 text-xs text-gray-500 uppercase font-medium">Expected</th>
              <th className="text-right px-6 py-3 text-xs text-gray-500 uppercase font-medium">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {anomalies.map(a => (
              <tr key={a.id} className="hover:bg-white/[0.02]">
                <td className="px-6 py-4 text-sm text-gray-300">{a.time}</td>
                <td className="px-6 py-4 text-sm text-gray-300 capitalize">{a.metric}</td>
                <td className="px-6 py-4"><span className={`badge-${a.severity}`}>{a.severity}</span></td>
                <td className="px-6 py-4 text-sm text-red-400 font-bold">{a.value.toFixed(1)}</td>
                <td className="px-6 py-4 text-sm text-gray-400">{a.lower_bound.toFixed(1)} - {a.upper_bound.toFixed(1)}</td>
                <td className="px-6 py-4 text-right">
                  {!a.is_resolved ? (
                    <button onClick={() => resolveAnomaly(a.id)} className="btn-ghost py-1 px-3 text-xs text-emerald-400">
                      <CheckCircle size={13} className="inline mr-1" /> Resolve
                    </button>
                  ) : (
                    <span className="text-xs text-gray-500">Resolved</span>
                  )}
                </td>
              </tr>
            ))}
            {anomalies.length === 0 && <tr><td colSpan={6} className="px-6 py-12 text-center text-gray-600">No anomalies found.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
