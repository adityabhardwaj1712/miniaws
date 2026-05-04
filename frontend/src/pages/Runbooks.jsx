/**
 * pages/Runbooks.jsx — Runbook engine UI.
 */

import { useState, useEffect } from 'react';
import { Plus, Play, Trash2, BookOpen, Clock, AlertTriangle } from 'lucide-react';
import { runbooksAPI, scriptsAPI } from '../services/api';

export default function Runbooks() {
  const [runbooks, setRunbooks] = useState([]);
  const [scripts, setScripts] = useState([]);
  const [selected, setSelected] = useState(null);
  const [executions, setExecutions] = useState([]);
  const [stepLogs, setStepLogs] = useState([]);
  const [selectedExecution, setSelectedExecution] = useState(null);

  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: '', description: '', trigger_type: 'manual', steps: [] });

  const load = () => {
    runbooksAPI.list().then(r => setRunbooks(r.data)).catch(() => {});
    scriptsAPI.list().then(r => setScripts(r.data)).catch(() => {});
  };

  useEffect(() => { load(); }, []);

  useEffect(() => {
    if (selected) {
      runbooksAPI.listExecutions(selected.id).then(r => setExecutions(r.data)).catch(() => {});
    }
  }, [selected]);

  useEffect(() => {
    if (selectedExecution) {
      runbooksAPI.getStepLogs(selectedExecution.id).then(r => setStepLogs(r.data)).catch(() => {});
    } else {
      setStepLogs([]);
    }
  }, [selectedExecution]);

  const addStep = () => {
    setForm(prev => ({
      ...prev,
      steps: [...prev.steps, { order: prev.steps.length + 1, step_type: 'script', config: {} }]
    }));
  };

  const updateStepConfig = (idx, key, value) => {
    const newSteps = [...form.steps];
    newSteps[idx].config = { ...newSteps[idx].config, [key]: value };
    setForm({ ...form, steps: newSteps });
  };

  const createRunbook = async (e) => {
    e.preventDefault();
    await runbooksAPI.create(form);
    setShowForm(false);
    setForm({ name: '', description: '', trigger_type: 'manual', steps: [] });
    load();
  };

  const deleteRunbook = async (id) => {
    if (!confirm('Delete this runbook?')) return;
    await runbooksAPI.delete(id);
    if (selected?.id === id) { setSelected(null); setExecutions([]); setSelectedExecution(null); }
    load();
  };

  const execute = async (id) => {
    await runbooksAPI.execute(id);
    runbooksAPI.listExecutions(id).then(r => {
      setExecutions(r.data);
      setSelectedExecution(r.data[0]); // auto select latest
    });
  };

  const approveStep = async () => {
    await runbooksAPI.approveStep(selectedExecution.id);
    // Refresh
    runbooksAPI.listExecutions(selected.id).then(r => setExecutions(r.data));
    runbooksAPI.getStepLogs(selectedExecution.id).then(r => setStepLogs(r.data));
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Runbooks</h1>
          <p className="text-gray-500 text-sm mt-1">Automated remediation workflows</p>
        </div>
        <button onClick={() => setShowForm(!showForm)} className="btn-primary flex items-center gap-2"><Plus size={16} /> New Runbook</button>
      </div>

      {showForm && (
        <form onSubmit={createRunbook} className="card space-y-4 border-brand-500/30">
          <h3 className="text-sm font-semibold text-white">Create Runbook</h3>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Name</label>
              <input className="input" value={form.name} onChange={e => setForm({...form, name: e.target.value})} required />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Trigger</label>
              <select className="input" value={form.trigger_type} onChange={e => setForm({...form, trigger_type: e.target.value})}>
                <option value="manual">Manual</option>
                <option value="alert">Alert</option>
                <option value="schedule">Schedule</option>
              </select>
            </div>
          </div>
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Description</label>
            <input className="input" value={form.description} onChange={e => setForm({...form, description: e.target.value})} />
          </div>

          <div className="space-y-3 pt-4 border-t border-white/5">
            <div className="flex justify-between">
              <h4 className="text-sm text-gray-300">Steps</h4>
              <button type="button" onClick={addStep} className="btn-ghost text-xs py-1">+ Add Step</button>
            </div>
            
            {form.steps.map((step, idx) => (
              <div key={idx} className="bg-surface-900 p-4 rounded-xl flex gap-4 items-start">
                <span className="text-gray-500 font-mono mt-2">{step.order}.</span>
                <div className="flex-1 space-y-3">
                  <select className="input" value={step.step_type} onChange={e => {
                    const newSteps = [...form.steps];
                    newSteps[idx].step_type = e.target.value;
                    newSteps[idx].config = {};
                    setForm({ ...form, steps: newSteps });
                  }}>
                    <option value="script">Execute Script</option>
                    <option value="wait">Wait (Delay)</option>
                    <option value="condition">Condition</option>
                    <option value="approval">Require Approval</option>
                  </select>
                  
                  {step.step_type === 'script' && (
                    <div className="grid grid-cols-2 gap-3">
                      <select className="input text-sm" onChange={e => updateStepConfig(idx, 'script_id', parseInt(e.target.value))}>
                        <option value="">Select Script...</option>
                        {scripts.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
                      </select>
                      <input type="number" placeholder="Server ID" className="input text-sm" onChange={e => updateStepConfig(idx, 'server_id', parseInt(e.target.value))} />
                    </div>
                  )}
                  {step.step_type === 'wait' && (
                    <input type="number" placeholder="Seconds" className="input text-sm" onChange={e => updateStepConfig(idx, 'seconds', parseInt(e.target.value))} />
                  )}
                  {step.step_type === 'condition' && (
                    <input type="text" placeholder="e.g. cpu_pct > 80" className="input text-sm font-mono" onChange={e => updateStepConfig(idx, 'expression', e.target.value)} />
                  )}
                </div>
              </div>
            ))}
            {form.steps.length === 0 && <p className="text-xs text-gray-500 text-center py-2">No steps added yet.</p>}
          </div>

          <div className="flex gap-2 pt-4">
            <button type="button" onClick={() => setShowForm(false)} className="btn-ghost">Cancel</button>
            <button type="submit" className="btn-primary">Save Runbook</button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="col-span-1 space-y-4">
          <div className="card p-0 overflow-hidden divide-y divide-white/5">
            {runbooks.map(rb => (
              <div key={rb.id} onClick={() => { setSelected(rb); setSelectedExecution(null); }}
                className={`p-4 cursor-pointer transition-all ${selected?.id === rb.id ? 'bg-brand-600/15' : 'hover:bg-white/[0.02]'}`}>
                <div className="flex justify-between items-start">
                  <div className="flex items-center gap-2">
                    <BookOpen size={16} className="text-brand-400" />
                    <span className="font-medium text-white text-sm">{rb.name}</span>
                  </div>
                  <button onClick={(e) => { e.stopPropagation(); deleteRunbook(rb.id); }} className="text-gray-500 hover:text-red-400"><Trash2 size={14}/></button>
                </div>
                <p className="text-xs text-gray-500 mt-2 capitalize">{rb.trigger_type} trigger</p>
              </div>
            ))}
            {runbooks.length === 0 && <p className="text-gray-600 text-sm text-center py-6">No runbooks.</p>}
          </div>
        </div>

        {selected && (
          <div className="col-span-2 space-y-6">
            <div className="card flex justify-between items-center">
              <div>
                <h2 className="text-lg font-bold text-white">{selected.name}</h2>
                <p className="text-sm text-gray-500">{selected.description || 'No description'}</p>
              </div>
              <button onClick={() => execute(selected.id)} className="btn-primary py-1.5 px-4 text-sm flex items-center gap-2">
                <Play size={14} /> Execute Now
              </button>
            </div>

            <div className="grid grid-cols-2 gap-6">
              <div className="card p-0 overflow-hidden h-fit">
                <div className="bg-surface-850 p-3 border-b border-white/5">
                  <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Execution History</h3>
                </div>
                <div className="divide-y divide-white/5 max-h-96 overflow-y-auto">
                  {executions.map(exe => (
                    <div key={exe.id} onClick={() => setSelectedExecution(exe)}
                      className={`p-3 cursor-pointer text-sm flex justify-between items-center ${selectedExecution?.id === exe.id ? 'bg-brand-500/10' : 'hover:bg-white/[0.02]'}`}>
                      <div>
                        <span className={`badge-${exe.status === 'completed' ? 'up' : exe.status === 'failed' ? 'critical' : exe.status === 'awaiting_approval' ? 'warning' : 'unknown'}`}>{exe.status}</span>
                        <p className="text-xs text-gray-500 mt-1">{new Date(exe.started_at).toLocaleString()}</p>
                      </div>
                    </div>
                  ))}
                  {executions.length === 0 && <p className="text-xs text-gray-500 p-4 text-center">No executions yet.</p>}
                </div>
              </div>

              {selectedExecution && (
                <div className="card p-0 flex flex-col h-[500px]">
                  <div className="bg-surface-850 p-3 border-b border-white/5 flex justify-between items-center">
                    <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Logs</h3>
                    {selectedExecution.status === 'awaiting_approval' && (
                       <button onClick={approveStep} className="btn-primary py-1 px-3 text-xs bg-orange-600 hover:bg-orange-500 shadow-orange-600/30">Approve & Continue</button>
                    )}
                  </div>
                  <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-[#0d0d12] font-mono text-xs">
                    {stepLogs.map((log, i) => (
                      <div key={log.id}>
                        <div className="flex gap-2 text-gray-400 mb-1">
                          <span className={log.status === 'failed' ? 'text-red-400' : log.status === 'completed' ? 'text-emerald-400' : 'text-blue-400'}>
                            [{log.status.toUpperCase()}]
                          </span>
                          <span>Step {i+1}</span>
                        </div>
                        <pre className="text-gray-300 whitespace-pre-wrap pl-4 border-l-2 border-white/10">{log.output || 'No output'}</pre>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
