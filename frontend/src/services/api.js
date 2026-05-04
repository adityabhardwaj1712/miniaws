/**
 * services/api.js — Axios API client with JWT/API key interceptors.
 */

import axios from 'axios';

const api = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
});

// Attach token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle 401 — redirect to login
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && window.location.pathname !== '/login') {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);

// ── Auth ──
export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  me: () => api.get('/auth/me'),
};

// ── Servers ──
export const serversAPI = {
  list: () => api.get('/servers'),
  create: (data) => api.post('/servers', data),
  get: (id) => api.get(`/servers/${id}`),
  update: (id, data) => api.put(`/servers/${id}`, data),
  delete: (id) => api.delete(`/servers/${id}`),
  ping: (id) => api.post(`/servers/${id}/ping`),
};

// ── Metrics ──
export const metricsAPI = {
  get: (serverId, params) => api.get(`/metrics/${serverId}`, { params }),
  ingest: (data) => api.post('/metrics/ingest', data),
};

// ── Alerts ──
export const alertsAPI = {
  list: () => api.get('/alerts'),
  resolve: (id) => api.post(`/alerts/${id}/resolve`),
  listRules: () => api.get('/alerts/rules'),
  createRule: (data) => api.post('/alerts/rules', data),
  updateRule: (id, data) => api.put(`/alerts/rules/${id}`, data),
  deleteRule: (id) => api.delete(`/alerts/rules/${id}`),
};

// ── Scripts ──
export const scriptsAPI = {
  list: () => api.get('/scripts'),
  create: (data) => api.post('/scripts', data),
  get: (id) => api.get(`/scripts/${id}`),
  update: (id, data) => api.put(`/scripts/${id}`, data),
  delete: (id) => api.delete(`/scripts/${id}`),
  execute: (id, data) => api.post(`/scripts/${id}/execute`, data),
};

// ── API Keys ──
export const apiKeysAPI = {
  list: () => api.get('/apikeys'),
  create: (data) => api.post('/apikeys', data),
  delete: (id) => api.delete(`/apikeys/${id}`),
};

// ── Scaling ──
export const scalingAPI = {
  events: () => api.get('/scaling/events'),
  evaluate: (data) => api.post('/scaling/evaluate', data),
};

// ── Dashboard ──
export const dashboardAPI = {
  summary: () => api.get('/dashboard/summary'),
};

// ── Anomalies ──
export const anomaliesAPI = {
  list: (serverId, params) => api.get(`/anomalies/${serverId}`, { params }),
  summary: () => api.get('/anomalies/summary/all'),
  resolve: (id) => api.post(`/anomalies/${id}/resolve`),
};

// ── Teams ──
export const teamsAPI = {
  list: () => api.get('/teams'),
  create: (data) => api.post('/teams', data),
  get: (id) => api.get(`/teams/${id}`),
  update: (id, data) => api.put(`/teams/${id}`, data),
  listMembers: (id) => api.get(`/teams/${id}/members`),
  inviteMember: (id, data) => api.post(`/teams/${id}/members`, data),
  removeMember: (teamId, userId) => api.delete(`/teams/${teamId}/members/${userId}`),
  updateRole: (teamId, userId, data) => api.put(`/teams/${teamId}/members/${userId}/role`, data),
  addServer: (teamId, serverId) => api.post(`/teams/${teamId}/servers/${serverId}`),
  removeServer: (teamId, serverId) => api.delete(`/teams/${teamId}/servers/${serverId}`),
};

// ── Runbooks ──
export const runbooksAPI = {
  list: () => api.get('/runbooks'),
  create: (data) => api.post('/runbooks', data),
  get: (id) => api.get(`/runbooks/${id}`),
  delete: (id) => api.delete(`/runbooks/${id}`),
  execute: (id) => api.post(`/runbooks/${id}/execute`),
  listExecutions: (id) => api.get(`/runbooks/${id}/executions`),
  getStepLogs: (executionId) => api.get(`/runbooks/executions/${executionId}/steps`),
  approveStep: (executionId) => api.post(`/runbooks/executions/${executionId}/approve-step`),
};

// ── Vault ──
export const vaultAPI = {
  list: () => api.get('/vault'),
  create: (data) => api.post('/vault', data),
  delete: (id) => api.delete(`/vault/${id}`),
  listSecrets: (id) => api.get(`/vault/${id}/secrets`),
  createSecret: (id, data) => api.post(`/vault/${id}/secrets`, data),
  getSecretValue: (secretId) => api.get(`/vault/secrets/${secretId}/value`),
  updateSecret: (secretId, data) => api.put(`/vault/secrets/${secretId}`, data),
  deleteSecret: (secretId) => api.delete(`/vault/secrets/${secretId}`),
};

// ── Audit ──
export const auditAPI = {
  list: (params) => api.get('/audit-logs', { params }),
};

export default api;
