/**
 * pages/Teams.jsx — Team RBAC management.
 */

import { useState, useEffect } from 'react';
import { Plus, Users, UserPlus, Server as ServerIcon, ShieldAlert } from 'lucide-react';
import { teamsAPI, serversAPI } from '../services/api';

export default function Teams() {
  const [teams, setTeams] = useState([]);
  const [selectedTeam, setSelectedTeam] = useState(null);
  const [members, setMembers] = useState([]);
  const [availableServers, setAvailableServers] = useState([]);
  
  const [showTeamForm, setShowTeamForm] = useState(false);
  const [teamForm, setTeamForm] = useState({ name: '', slug: '' });

  const [showInvite, setShowInvite] = useState(false);
  const [inviteForm, setInviteForm] = useState({ email: '', role: 'member' });

  const loadTeams = () => teamsAPI.list().then(r => setTeams(r.data)).catch(() => {});

  useEffect(() => { loadTeams(); }, []);

  useEffect(() => {
    if (selectedTeam) {
      teamsAPI.listMembers(selectedTeam.id).then(r => setMembers(r.data)).catch(() => {});
      serversAPI.list().then(r => setAvailableServers(r.data)).catch(() => {});
    }
  }, [selectedTeam]);

  const createTeam = async (e) => {
    e.preventDefault();
    await teamsAPI.create(teamForm);
    setTeamForm({ name: '', slug: '' });
    setShowTeamForm(false);
    loadTeams();
  };

  const inviteMember = async (e) => {
    e.preventDefault();
    await teamsAPI.inviteMember(selectedTeam.id, inviteForm);
    setInviteForm({ email: '', role: 'member' });
    setShowInvite(false);
    teamsAPI.listMembers(selectedTeam.id).then(r => setMembers(r.data));
  };

  const removeMember = async (userId) => {
    if (!confirm("Remove this member?")) return;
    await teamsAPI.removeMember(selectedTeam.id, userId);
    teamsAPI.listMembers(selectedTeam.id).then(r => setMembers(r.data));
  };

  const updateRole = async (userId, role) => {
    await teamsAPI.updateRole(selectedTeam.id, userId, { role });
    teamsAPI.listMembers(selectedTeam.id).then(r => setMembers(r.data));
  };

  const addServer = async (serverId) => {
    await teamsAPI.addServer(selectedTeam.id, serverId);
    alert('Server added to team');
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Teams</h1>
          <p className="text-gray-500 text-sm mt-1">Manage organizations and RBAC</p>
        </div>
        <button onClick={() => setShowTeamForm(true)} className="btn-primary flex items-center gap-2"><Plus size={16} /> New Team</button>
      </div>

      {showTeamForm && (
        <form onSubmit={createTeam} className="card space-y-4">
          <h3 className="text-sm font-semibold text-white">Create Team</h3>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Team Name</label>
              <input className="input" value={teamForm.name} onChange={e => setTeamForm({...teamForm, name: e.target.value})} required />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Slug (URL friendly)</label>
              <input className="input" value={teamForm.slug} onChange={e => setTeamForm({...teamForm, slug: e.target.value})} pattern="[a-z0-9-]+" required />
            </div>
          </div>
          <div className="flex gap-2">
            <button type="button" onClick={() => setShowTeamForm(false)} className="btn-ghost">Cancel</button>
            <button type="submit" className="btn-primary">Create</button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="card space-y-2 p-4 col-span-1">
          <h3 className="text-sm font-semibold text-gray-300 mb-3">Your Teams</h3>
          {teams.map(t => (
            <div key={t.id} onClick={() => setSelectedTeam(t)}
              className={`flex items-center p-3 rounded-xl cursor-pointer transition-all ${selectedTeam?.id === t.id ? 'bg-brand-600/15 border border-brand-500/20' : 'bg-surface-900/50 hover:bg-white/5 border border-transparent'}`}>
              <Users size={16} className="mr-3 text-brand-400" />
              <div className="flex-1">
                <p className="text-sm font-medium text-white">{t.name}</p>
                <p className="text-xs text-gray-500">/{t.slug}</p>
              </div>
            </div>
          ))}
          {teams.length === 0 && <p className="text-gray-600 text-sm text-center py-6">No teams found.</p>}
        </div>

        {selectedTeam && (
          <div className="col-span-2 space-y-6">
            <div className="card space-y-4">
              <div className="flex justify-between items-center">
                <h3 className="text-sm font-semibold text-gray-300">Members</h3>
                <button onClick={() => setShowInvite(true)} className="btn-ghost text-xs py-1"><UserPlus size={14} className="inline mr-1"/> Invite</button>
              </div>

              {showInvite && (
                <form onSubmit={inviteMember} className="bg-surface-900 p-4 rounded-xl space-y-3">
                  <div className="flex gap-3">
                    <input type="email" placeholder="Email" className="input flex-1" value={inviteForm.email} onChange={e => setInviteForm({...inviteForm, email: e.target.value})} required />
                    <select className="input w-32" value={inviteForm.role} onChange={e => setInviteForm({...inviteForm, role: e.target.value})}>
                      <option value="admin">Admin</option>
                      <option value="member">Member</option>
                      <option value="viewer">Viewer</option>
                    </select>
                  </div>
                  <div className="flex justify-end gap-2">
                    <button type="button" onClick={() => setShowInvite(false)} className="btn-ghost text-xs">Cancel</button>
                    <button type="submit" className="btn-primary py-1.5 text-xs">Send Invite</button>
                  </div>
                </form>
              )}

              <div className="divide-y divide-white/5">
                {members.map(m => (
                  <div key={m.id} className="py-3 flex justify-between items-center">
                    <div>
                      <p className="text-sm text-white">{m.email}</p>
                      <span className={`text-[10px] px-2 py-0.5 rounded-full ${m.role === 'owner' ? 'bg-purple-500/20 text-purple-400' : 'bg-brand-500/20 text-brand-400'} uppercase`}>{m.role}</span>
                    </div>
                    {m.role !== 'owner' && (
                      <div className="flex gap-2">
                        <select className="bg-surface-900 border border-white/10 rounded text-xs px-2 py-1 text-gray-300 outline-none" value={m.role} onChange={(e) => updateRole(m.user_id, e.target.value)}>
                          <option value="admin">Admin</option>
                          <option value="member">Member</option>
                          <option value="viewer">Viewer</option>
                        </select>
                        <button onClick={() => removeMember(m.user_id)} className="text-xs text-red-400 hover:text-red-300">Remove</button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div className="card space-y-4">
               <div className="flex justify-between items-center">
                <h3 className="text-sm font-semibold text-gray-300">Assign Servers</h3>
              </div>
              <div className="flex gap-3">
                <select id="serverSelect" className="input flex-1">
                  <option value="">Select server to assign...</option>
                  {availableServers.map(s => <option key={s.id} value={s.id}>{s.name} ({s.ip})</option>)}
                </select>
                <button onClick={() => {
                  const sId = document.getElementById('serverSelect').value;
                  if(sId) addServer(sId);
                }} className="btn-ghost"><ServerIcon size={16} className="inline mr-2"/>Assign</button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
