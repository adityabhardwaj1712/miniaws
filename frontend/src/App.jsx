/**
 * App.jsx — Root component with routing and navigation.
 */

import { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, NavLink, Navigate, useNavigate } from 'react-router-dom';
import { Server, BarChart3, Bell, Terminal, Key, LayoutDashboard, LogOut, ActivitySquare, Users, BookOpen, Shield, Lock } from 'lucide-react';
import Dashboard from './pages/Dashboard';
import Servers from './pages/Servers';
import Metrics from './pages/Metrics';
import Alerts from './pages/Alerts';
import Scripts from './pages/Scripts';
import ApiKeys from './pages/ApiKeys';
import Login from './pages/Login';
import Anomalies from './pages/Anomalies';
import Teams from './pages/Teams';
import Runbooks from './pages/Runbooks';
import Vault from './pages/Vault';
import AuditLogs from './pages/AuditLogs';

const NAV_ITEMS = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/servers', icon: Server, label: 'Servers' },
  { to: '/metrics', icon: BarChart3, label: 'Metrics' },
  { to: '/alerts', icon: Bell, label: 'Alerts' },
  { to: '/anomalies', icon: ActivitySquare, label: 'Anomalies' },
  { to: '/scripts', icon: Terminal, label: 'Scripts' },
  { to: '/runbooks', icon: BookOpen, label: 'Runbooks' },
  { to: '/teams', icon: Users, label: 'Teams' },
  { to: '/vault', icon: Lock, label: 'Vault' },
  { to: '/apikeys', icon: Key, label: 'API Keys' },
  { to: '/audit-logs', icon: Shield, label: 'Audit Logs' },
];

function Sidebar() {
  const navigate = useNavigate();
  const handleLogout = () => {
    localStorage.removeItem('token');
    navigate('/login');
  };

  return (
    <aside className="fixed left-0 top-0 h-screen w-64 bg-surface-850 border-r border-white/5 flex flex-col z-50">
      {/* Logo */}
      <div className="p-6 border-b border-white/5">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-brand-500 to-purple-600 flex items-center justify-center shadow-lg shadow-brand-500/30">
            <Server size={18} className="text-white" />
          </div>
          <div>
            <h1 className="text-sm font-bold text-white tracking-tight">MiniCloud</h1>
            <p className="text-[10px] text-gray-500 uppercase tracking-widest">Platform</p>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 p-4 space-y-1">
        {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 ${
                isActive
                  ? 'bg-brand-600/15 text-brand-400 shadow-sm'
                  : 'text-gray-400 hover:text-gray-200 hover:bg-white/5'
              }`
            }
          >
            <Icon size={18} />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Logout */}
      <div className="p-4 border-t border-white/5">
        <button onClick={handleLogout} className="flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-medium text-gray-400 hover:text-red-400 hover:bg-red-500/10 transition-all w-full">
          <LogOut size={18} />
          Logout
        </button>
      </div>
    </aside>
  );
}

function ProtectedLayout() {
  const token = localStorage.getItem('token');
  if (!token) return <Navigate to="/login" replace />;

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <main className="flex-1 ml-64 p-8">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/servers" element={<Servers />} />
          <Route path="/metrics" element={<Metrics />} />
          <Route path="/alerts" element={<Alerts />} />
          <Route path="/anomalies" element={<Anomalies />} />
          <Route path="/scripts" element={<Scripts />} />
          <Route path="/runbooks" element={<Runbooks />} />
          <Route path="/teams" element={<Teams />} />
          <Route path="/vault" element={<Vault />} />
          <Route path="/apikeys" element={<ApiKeys />} />
          <Route path="/audit-logs" element={<AuditLogs />} />
        </Routes>
      </main>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/*" element={<ProtectedLayout />} />
      </Routes>
    </BrowserRouter>
  );
}
