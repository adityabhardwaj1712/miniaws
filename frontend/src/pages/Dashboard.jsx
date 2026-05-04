/**
 * pages/Dashboard.jsx — Overview dashboard with stats cards, metric chart, and alert feed.
 */

import { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { Server, AlertTriangle, Cpu, Activity } from 'lucide-react';
import { dashboardAPI, metricsAPI, alertsAPI, serversAPI } from '../services/api';

function StatCard({ icon: Icon, label, value, color, sub }) {
  const colorMap = {
    indigo: 'from-brand-500 to-brand-700 shadow-brand-500/25',
    emerald: 'from-emerald-500 to-emerald-700 shadow-emerald-500/25',
    red: 'from-red-500 to-red-700 shadow-red-500/25',
    amber: 'from-amber-500 to-amber-700 shadow-amber-500/25',
  };
  return (
    <div className="card flex items-center gap-4">
      <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${colorMap[color]} flex items-center justify-center shadow-lg`}>
        <Icon size={22} className="text-white" />
      </div>
      <div>
        <p className="text-2xl font-bold text-white">{value}</p>
        <p className="text-xs text-gray-500 uppercase tracking-wide">{label}</p>
        {sub && <p className="text-[11px] text-gray-600 mt-0.5">{sub}</p>}
      </div>
    </div>
  );
}

export default function Dashboard() {
  const [stats, setStats] = useState({ total_servers: 0, servers_up: 0, servers_down: 0, active_alerts: 0, avg_cpu: 0 });
  const [metrics, setMetrics] = useState([]);
  const [alerts, setAlerts] = useState([]);

  useEffect(() => {
    dashboardAPI.summary().then(r => setStats(r.data)).catch(() => {});
    alertsAPI.list().then(r => setAlerts(r.data.slice(0, 5))).catch(() => {});

    // Try to load metrics from first server
    serversAPI.list().then(r => {
      if (r.data.length > 0) {
        metricsAPI.get(r.data[0].id).then(m => {
          setMetrics(m.data.reverse().map(p => ({
            time: new Date(p.timestamp).toLocaleTimeString('en', { hour: '2-digit', minute: '2-digit' }),
            cpu: p.cpu_pct,
            ram: p.ram_pct,
            disk: p.disk_pct,
          })));
        }).catch(() => {});
      }
    }).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <p className="text-gray-500 text-sm mt-1">Real-time infrastructure overview</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard icon={Server} label="Total Servers" value={stats.total_servers} color="indigo" sub={`${stats.servers_up} up`} />
        <StatCard icon={Activity} label="Servers Up" value={stats.servers_up} color="emerald" />
        <StatCard icon={Server} label="Servers Down" value={stats.servers_down} color="red" />
        <StatCard icon={AlertTriangle} label="Active Alerts" value={stats.active_alerts} color="amber" />
      </div>

      {/* Avg CPU */}
      <div className="card">
        <div className="flex items-center gap-2 mb-1">
          <Cpu size={16} className="text-brand-400" />
          <span className="text-sm font-medium text-gray-300">Average CPU</span>
        </div>
        <p className="text-3xl font-bold text-white">{stats.avg_cpu}%</p>
      </div>

      {/* Chart */}
      <div className="card">
        <h2 className="text-sm font-semibold text-gray-300 mb-4">Metrics (Last Hour)</h2>
        {metrics.length > 0 ? (
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={metrics}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2d2a3e" />
              <XAxis dataKey="time" stroke="#6b7280" tick={{ fontSize: 11 }} />
              <YAxis stroke="#6b7280" tick={{ fontSize: 11 }} domain={[0, 100]} />
              <Tooltip contentStyle={{ backgroundColor: '#1e1b2e', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '12px', fontSize: 12 }} />
              <Line type="monotone" dataKey="cpu" stroke="#6366f1" strokeWidth={2} dot={false} name="CPU %" />
              <Line type="monotone" dataKey="ram" stroke="#10b981" strokeWidth={2} dot={false} name="RAM %" />
              <Line type="monotone" dataKey="disk" stroke="#f59e0b" strokeWidth={2} dot={false} name="Disk %" />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-48 flex items-center justify-center text-gray-600 text-sm">No metric data yet. Deploy an agent to start collecting.</div>
        )}
      </div>

      {/* Recent Alerts */}
      <div className="card">
        <h2 className="text-sm font-semibold text-gray-300 mb-4">Recent Alerts</h2>
        {alerts.length > 0 ? (
          <div className="space-y-2">
            {alerts.map(a => (
              <div key={a.id} className="flex items-center justify-between py-2 px-3 rounded-xl bg-surface-900/50">
                <div className="flex items-center gap-3">
                  <span className={a.status === 'open' ? 'badge-critical' : 'badge-up'}>{a.status}</span>
                  <span className="text-sm text-gray-300">Server #{a.server_id}</span>
                </div>
                <span className="text-xs text-gray-500">{new Date(a.triggered_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-gray-600 text-sm">No alerts triggered.</p>
        )}
      </div>
    </div>
  );
}
