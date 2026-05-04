/**
 * pages/Scripts.jsx — Script editor with execution terminal view.
 */

import { useState, useEffect } from 'react';
import { Plus, Play, Trash2 } from 'lucide-react';
import { scriptsAPI, serversAPI } from '../services/api';

export default function Scripts() {
  const [scripts, setScripts] = useState([]);
  const [servers, setServers] = useState([]);
  const [selected, setSelected] = useState(null);
  const [output, setOutput] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [execServer, setExecServer] = useState('');
  const [running, setRunning] = useState(false);
  const [form, setForm] = useState({ name: '', content: '#!/bin/bash\necho "Hello World"', language: 'bash' });

  const load = () => {
    scriptsAPI.list().then(r => setScripts(r.data)).catch(() => {});
    serversAPI.list().then(r => setServers(r.data)).catch(() => {});
  };

  useEffect(() => { load(); }, []);

  const createScript = async (e) => {
    e.preventDefault();
    await scriptsAPI.create(form);
    setForm({ name: '', content: '#!/bin/bash\necho "Hello World"', language: 'bash' });
    setShowForm(false);
    load();
  };

  const executeScript = async (scriptId) => {
    if (!execServer) return alert('Select a server first');
    setRunning(true);
    setOutput(null);
    try {
      const { data } = await scriptsAPI.execute(scriptId, { server_id: +execServer });
      setOutput(data);
    } catch (err) {
      setOutput({ error: err.response?.data?.detail || 'Execution failed', exit_code: -1 });
    }
    setRunning(false);
  };

  const deleteScript = async (id) => {
    if (!confirm('Delete this script?')) return;
    await scriptsAPI.delete(id);
    if (selected?.id === id) setSelected(null);
    load();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Scripts</h1>
          <p className="text-gray-500 text-sm mt-1">Manage and execute automation scripts</p>
        </div>
        <button onClick={() => setShowForm(!showForm)} className="btn-primary flex items-center gap-2"><Plus size={16} /> New Script</button>
      </div>

      {/* Create Form */}
      {showForm && (
        <form onSubmit={createScript} className="card space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Name</label>
              <input className="input" value={form.name} onChange={e => setForm({...form, name: e.target.value})} required />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Language</label>
              <select className="input" value={form.language} onChange={e => setForm({...form, language: e.target.value})}>
                <option value="bash">Bash</option>
                <option value="python">Python</option>
              </select>
            </div>
          </div>
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Script Content</label>
            <textarea className="input font-mono text-sm h-40" value={form.content} onChange={e => setForm({...form, content: e.target.value})} required />
          </div>
          <div className="flex gap-2">
            <button type="button" onClick={() => setShowForm(false)} className="btn-ghost">Cancel</button>
            <button type="submit" className="btn-primary">Save Script</button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Script List */}
        <div className="card space-y-2 p-4">
          <h3 className="text-sm font-semibold text-gray-300 mb-3">Your Scripts</h3>
          {scripts.map(s => (
            <div key={s.id} onClick={() => { setSelected(s); setOutput(null); }}
              className={`flex items-center justify-between p-3 rounded-xl cursor-pointer transition-all ${selected?.id === s.id ? 'bg-brand-600/15 border border-brand-500/20' : 'bg-surface-900/50 hover:bg-white/5 border border-transparent'}`}>
              <div>
                <p className="text-sm font-medium text-white">{s.name}</p>
                <p className="text-xs text-gray-500 capitalize">{s.language}</p>
              </div>
              <button onClick={(e) => { e.stopPropagation(); deleteScript(s.id); }} className="text-gray-600 hover:text-red-400">
                <Trash2 size={14} />
              </button>
            </div>
          ))}
          {scripts.length === 0 && <p className="text-gray-600 text-sm text-center py-6">No scripts created yet.</p>}
        </div>

        {/* Script Detail + Execution */}
        <div className="space-y-4">
          {selected ? (
            <>
              <div className="card">
                <h3 className="text-sm font-semibold text-gray-300 mb-2">{selected.name}</h3>
                <pre className="bg-surface-900 rounded-xl p-4 text-xs text-gray-300 font-mono overflow-x-auto max-h-48">{selected.content}</pre>
              </div>
              <div className="card space-y-3">
                <h3 className="text-sm font-semibold text-gray-300">Execute</h3>
                <div className="flex gap-2">
                  <select className="input flex-1" value={execServer} onChange={e => setExecServer(e.target.value)}>
                    <option value="">Select server...</option>
                    {servers.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
                  </select>
                  <button onClick={() => executeScript(selected.id)} disabled={running} className="btn-primary flex items-center gap-2">
                    <Play size={14} /> {running ? 'Running...' : 'Run'}
                  </button>
                </div>
              </div>
              {output && (
                <div className="card">
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="text-sm font-semibold text-gray-300">Output</h3>
                    <span className={output.exit_code === 0 ? 'badge-up' : 'badge-down'}>Exit: {output.exit_code}</span>
                  </div>
                  <pre className="bg-black rounded-xl p-4 text-xs text-green-400 font-mono overflow-x-auto max-h-64 whitespace-pre-wrap">{output.output || output.error || 'No output'}</pre>
                </div>
              )}
            </>
          ) : (
            <div className="card"><p className="text-gray-600 text-sm text-center py-12">Select a script to view and execute.</p></div>
          )}
        </div>
      </div>
    </div>
  );
}
