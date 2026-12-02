const API_BASE = '/api';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data?.detail?.reason || data?.detail || `HTTP ${res.status}`);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const api = {
  health: () => request('/health'),
  getPublicKey: () => request('/victim/public-key'),
  configureVictim: (mode, n) =>
    request('/victim/config', {
      method: 'POST',
      body: JSON.stringify({ mode, n }),
    }),
  loginVictim: (username) =>
    request('/victim/login', {
      method: 'POST',
      body: JSON.stringify({ username }),
    }),
  adminTransfer: (token, amount = 1000000, recipient = 'OFFSHORE-VAULT-09') =>
    request('/victim/admin-transfer', {
      method: 'POST',
      body: JSON.stringify({ token, amount, recipient }),
    }),
  runQuantumAttack: (payload) =>
    request('/quantum/attack', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  compareNoise: (payload) =>
    request('/quantum/compare-noise', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getScalability: (bits) => request(`/scalability?bits=${bits}`),
};
