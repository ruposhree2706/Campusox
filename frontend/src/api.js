const API_BASE = import.meta.env.VITE_API_BASE || "";

export function getStoredToken() {
  return localStorage.getItem("scc_token");
}

export function setStoredAuth(token, user) {
  localStorage.setItem("scc_token", token);
  localStorage.setItem("scc_user", JSON.stringify(user));
}

export function clearStoredAuth() {
  localStorage.removeItem("scc_token");
  localStorage.removeItem("scc_user");
}

export function getStoredUser() {
  const raw = localStorage.getItem("scc_user");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export function assetUrl(path) {
  if (!path) return "";
  if (path.startsWith("http")) return path;
  return `${API_BASE}${path}`;
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });
  } catch {
    throw new Error("Cannot reach FastAPI backend (http://127.0.0.1:8000). Make sure backend run.py is running.");
  }

  if (res.status === 204) return null;

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status >= 502 && !data.detail) {
      throw new Error("Backend server is unreachable on port 8000. Start it with '.venv\\Scripts\\python.exe run.py'.");
    }
    throw new Error(data.detail || data.message || `Request failed (${res.status})`);
  }
  return data;
}

export const api = {
  login: (email, password) =>
    request("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  registerStudent: (payload) =>
    request("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getMe: () => request("/api/auth/me"),

  getStats: () => request("/api/issues/stats"),

  listIssues: (scope = "role") => request(`/api/issues/?scope=${encodeURIComponent(scope)}`),

  getIssueDetail: (issueId) => request(`/api/issues/${issueId}`),

  createIssue: (formData) =>
    request("/api/issues/", {
      method: "POST",
      body: formData,
    }),

  performAction: (issueId, action, comment) =>
    request(`/api/issues/${issueId}/action`, {
      method: "PATCH",
      body: JSON.stringify({ action, comment }),
    }),

  verifyIssue: (issueId, verified, comment) =>
    request(`/api/issues/${issueId}/verify`, {
      method: "POST",
      body: JSON.stringify({ verified, comment }),
    }),

  simulateTimeout: (issueId) =>
    request(`/api/issues/${issueId}/simulate-timeout`, {
      method: "POST",
    }),

  listUsers: () => request("/api/users/"),

  createUserByAdmin: (payload) =>
    request("/api/users/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateUserRBAC: (userId, payload) =>
    request(`/api/users/${userId}/rbac`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
};
