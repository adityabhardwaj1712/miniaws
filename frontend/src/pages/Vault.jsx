/**
 * pages/Vault.jsx — Secrets management.
 */

import { useState, useEffect } from 'react';
import { Plus, Lock, Key, Trash2, Eye } from 'lucide-react';
import { vaultAPI } from '../services/api';

export default function Vault() {
  const [vaults, setVaults] = useState([]);
  const [selectedVault, setSelectedVault] = useState(null);
  const [secrets, setSecrets] = useState([]);
  const [showSecretValue, setShowSecretValue] = useState({});

  const [showVaultForm, setShowVaultForm] = useState(false);
  const [vaultName, setVaultName] = useState('');

  const [showSecretForm, setShowSecretForm] = useState(false);
  const [secretForm, setSecretForm] = useState({ key: '', value: '' });

  const loadVaults = () => vaultAPI.list().then(r => setVaults(r.data)).catch(() => {});

  useEffect(() => { loadVaults(); }, []);

  useEffect(() => {
    if (selectedVault) {
      vaultAPI.listSecrets(selectedVault.id).then(r => setSecrets(r.data)).catch(() => {});
    }
  }, [selectedVault]);

  const createVault = async (e) => {
    e.preventDefault();
    await vaultAPI.create({ name: vaultName });
    setVaultName('');
    setShowVaultForm(false);
    loadVaults();
  };

  const createSecret = async (e) => {
    e.preventDefault();
    await vaultAPI.createSecret(selectedVault.id, secretForm);
    setSecretForm({ key: '', value: '' });
    setShowSecretForm(false);
    vaultAPI.listSecrets(selectedVault.id).then(r => setSecrets(r.data));
  };

  const revealSecret = async (secretId) => {
    if (showSecretValue[secretId]) {
      setShowSecretValue({ ...showSecretValue, [secretId]: null });
      return;
    }
    try {
      const { data } = await vaultAPI.getSecretValue(secretId);
      setShowSecretValue({ ...showSecretValue, [secretId]: data.value });
    } catch (e) {
      alert("Error revealing secret");
    }
  };

  const deleteSecret = async (secretId) => {
    if (!confirm('Delete this secret?')) return;
    await vaultAPI.deleteSecret(secretId);
    vaultAPI.listSecrets(selectedVault.id).then(r => setSecrets(r.data));
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Secrets Vault</h1>
          <p className="text-gray-500 text-sm mt-1">Manage encrypted variables for scripts</p>
        </div>
        <button onClick={() => setShowVaultForm(true)} className="btn-primary flex items-center gap-2"><Plus size={16} /> New Vault</button>
      </div>

      {showVaultForm && (
        <form onSubmit={createVault} className="card flex gap-4 max-w-lg">
          <input className="input flex-1" placeholder="Vault Name" value={vaultName} onChange={e => setVaultName(e.target.value)} required />
          <button type="button" onClick={() => setShowVaultForm(false)} className="btn-ghost">Cancel</button>
          <button type="submit" className="btn-primary">Create</button>
        </form>
      )}

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="col-span-1 space-y-2">
          {vaults.map(v => (
            <div key={v.id} onClick={() => { setSelectedVault(v); setShowSecretValue({}); }}
              className={`p-4 rounded-xl cursor-pointer flex items-center gap-3 transition-all ${selectedVault?.id === v.id ? 'bg-brand-600/20 border border-brand-500/30' : 'bg-surface-800 border border-transparent hover:bg-surface-800/80'}`}>
              <Lock size={18} className="text-brand-400" />
              <span className="text-sm font-medium text-white">{v.name}</span>
            </div>
          ))}
          {vaults.length === 0 && <p className="text-gray-600 text-sm py-4">No vaults created.</p>}
        </div>

        {selectedVault && (
          <div className="col-span-3 space-y-4">
            <div className="card">
              <div className="flex justify-between items-center mb-6">
                <h2 className="text-lg font-bold text-white">{selectedVault.name} Secrets</h2>
                <button onClick={() => setShowSecretForm(true)} className="btn-ghost text-sm py-1.5"><Plus size={14} className="inline mr-1"/> Add Secret</button>
              </div>

              {showSecretForm && (
                <form onSubmit={createSecret} className="bg-surface-900 p-4 rounded-xl space-y-4 mb-6 border border-white/5">
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="text-xs text-gray-400 block mb-1">Key Name (e.g. DB_PASSWORD)</label>
                      <input className="input" value={secretForm.key} onChange={e => setSecretForm({...secretForm, key: e.target.value})} required />
                    </div>
                    <div>
                      <label className="text-xs text-gray-400 block mb-1">Secret Value</label>
                      <input type="password" className="input" value={secretForm.value} onChange={e => setSecretForm({...secretForm, value: e.target.value})} required />
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <button type="button" onClick={() => setShowSecretForm(false)} className="btn-ghost text-xs">Cancel</button>
                    <button type="submit" className="btn-primary text-xs py-1.5">Save Secret</button>
                  </div>
                </form>
              )}

              <div className="divide-y divide-white/5">
                {secrets.map(s => (
                  <div key={s.id} className="py-4 flex items-center justify-between group">
                    <div className="flex items-center gap-3">
                      <Key size={16} className="text-gray-500" />
                      <div>
                        <p className="text-sm font-mono text-white">{s.key}</p>
                        <p className="text-xs text-gray-500">v{s.version} • Ref: <code className="text-brand-400">&#123;&#123;secret:{s.key}&#125;&#125;</code></p>
                      </div>
                    </div>
                    <div className="flex items-center gap-4">
                      {showSecretValue[s.id] ? (
                        <code className="bg-black px-3 py-1 rounded text-xs text-emerald-400 font-mono select-all">{showSecretValue[s.id]}</code>
                      ) : (
                        <span className="text-xs text-gray-600 font-mono tracking-widest">••••••••</span>
                      )}
                      <div className="flex gap-1">
                        <button onClick={() => revealSecret(s.id)} className="btn-ghost p-2" title="Reveal (Audited)"><Eye size={14} /></button>
                        <button onClick={() => deleteSecret(s.id)} className="btn-ghost p-2 text-red-400 hover:text-red-300"><Trash2 size={14} /></button>
                      </div>
                    </div>
                  </div>
                ))}
                {secrets.length === 0 && <p className="text-gray-500 text-sm text-center py-8">No secrets in this vault.</p>}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
