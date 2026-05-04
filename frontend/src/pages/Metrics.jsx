/**
 * pages/Metrics.jsx — Per-server time-series metric charts.
 */

import { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { serversAPI, metricsAPI } from '../services/api';

export default function Metrics() {
  const [servers, setServers] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [data, setData] = useState([]);

  useEffect(() => {
    serversAPI.list().then(r => {
      setServers(r.data);
      if (r.data.length > 0) setSelectedId(r.data[0].id);
    }).catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    metricsAPI.get(selectedId).then(r => {
      setData(r.data.reverse().map(m => ({
        time: new Date(m.timestamp).toLocaleTimeString('en', { hour: '2-digit', minute: '2-digit' }),
        cpu: m.cpu_pct,
        ram: m.ram_pct,
        disk: m.disk_pct,
        load: m.load_avg,
      })));
    }).catch(() => setData([]));
  }, [selectedId]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Metrics</h1>
        <p className="text-gray-500 text-sm mt-1">Server performance time-series</p>
      </div>

      {/* Server Selector */}
      <div className="card">
        <label className="text-sm text-gray-400 mb-2 block">Select Server</label>
        <select className="input max-w-xs" value={selectedId || ''} onChange={e => setSelectedId(+e.target.value)}>
          {servers.map(s => (
            <option key={s.id} value={s.id}>{s.name} ({s.ip})</option>
          ))}
        </select>
      </div>

      {/* Charts */}
      {data.length > 0 ? (
        <>
          <div className="card">
            <h2 className="text-sm font-semibold text-gray-300 mb-4">CPU & RAM Usage</h2>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={data}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2d2a3e" />
                <XAxis dataKey="time" stroke="#6b7280" tick={{ fontSize: 11 }} />
                <YAxis stroke="#6b7280" tick={{ fontSize: 11 }} domain={[0, 100]} />
                <Tooltip contentStyle={{ backgroundColor: '#1e1b2e', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '12px' }} />
                <Legend />
                <Line type="monotone" dataKey="cpu" stroke="#6366f1" strokeWidth={2} dot={false} name="CPU %" />
                <Line type="monotone" dataKey="ram" stroke="#10b981" strokeWidth={2} dot={false} name="RAM %" />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div className="card">
            <h2 className="text-sm font-semibold text-gray-300 mb-4">Disk Usage</h2>
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={data}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2d2a3e" />
                <XAxis dataKey="time" stroke="#6b7280" tick={{ fontSize: 11 }} />
                <YAxis stroke="#6b7280" tick={{ fontSize: 11 }} domain={[0, 100]} />
                <Tooltip contentStyle={{ backgroundColor: '#1e1b2e', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '12px' }} />
                <Line type="monotone" dataKey="disk" stroke="#f59e0b" strokeWidth={2} dot={false} name="Disk %" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </>
      ) : (
        <div className="card"><p className="text-gray-600 text-sm text-center py-12">No metrics data available. Deploy an agent to start collecting.</p></div>
      )}
    </div>
  );
}
