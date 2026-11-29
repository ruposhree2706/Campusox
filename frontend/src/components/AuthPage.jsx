import React, { useState } from "react";
import { api } from "../api";

const DEMO_ACCOUNTS = [
  { role: "STUDENT", label: "Student", email: "student@campus.edu", desc: "Report & Verify Issues" },
  { role: "STAFF", label: "Staff (Level 1)", email: "staff@campus.edu", desc: "First-Line Resolution" },
  { role: "HOD", label: "HOD (Level 2)", email: "hod@campus.edu", desc: "Escalated Authority" },
  { role: "ADMIN", label: "Admin (Level 3)", email: "admin@campus.edu", desc: "Top Authority & RBAC" },
];

export default function AuthPage({ onAuthSuccess }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("student@campus.edu");
  const [password, setPassword] = useState("password123");
  const [fullName, setFullName] = useState("");
  const [department, setDepartment] = useState("Computer Science");
  const [studentId, setStudentId] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleLogin(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const data = await api.login(email, password);
      onAuthSuccess(data.access_token, data.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleRegister(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await api.registerStudent({
        email,
        password,
        full_name: fullName,
        department,
        student_id: studentId,
      });
      const data = await api.login(email, password);
      onAuthSuccess(data.access_token, data.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function quickLogin(demoEmail) {
    setError("");
    setLoading(true);
    try {
      const data = await api.login(demoEmail, "password123");
      onAuthSuccess(data.access_token, data.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-card">
        <div className="auth-info">
          <div>
            <h2>Smart Campus Connect</h2>
            <p>
              Role-Based Access Control (RBAC) Campus Issue Resolution &amp; Automatic SLA Escalation Platform.
            </p>
            <ul className="flow-list">
              <li>1. Student uploads issue photo, description &amp; priority time limit.</li>
              <li>2. Level 1 Staff acts before SLA expires, or issue auto-escalates to Level 2 HOD &rarr; Level 3 Admin.</li>
              <li>3. Student verifies if the issue is truly solved or reopens the full history.</li>
            </ul>
          </div>

          <div className="demo-box">
            <h4>One-Click Demo RBAC Login (Password: password123)</h4>
            <div className="demo-grid">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.role}
                  type="button"
                  className="demo-btn"
                  disabled={loading}
                  onClick={() => {
                    setEmail(acc.email);
                    setPassword("password123");
                    quickLogin(acc.email);
                  }}
                >
                  <strong>{acc.label}</strong>
                  <span>{acc.email}</span>
                  <small style={{ display: "block", fontSize: 10, color: "#93c5fd", marginTop: 2 }}>
                    {acc.desc}
                  </small>
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="auth-form-pane">
          <div className="tabs">
            <button
              type="button"
              className={`tab-btn ${mode === "login" ? "active" : ""}`}
              onClick={() => {
                setMode("login");
                if (!email) setEmail("student@campus.edu");
                if (!password) setPassword("password123");
                setError("");
              }}
            >
              Sign In
            </button>
            <button
              type="button"
              className={`tab-btn ${mode === "register" ? "active" : ""}`}
              onClick={() => {
                setMode("register");
                setEmail("");
                setPassword("");
                setError("");
              }}
            >
              Student Register
            </button>
          </div>

          {error && <div className="alert-error" style={{ marginBottom: 14 }}>{error}</div>}

          {mode === "login" ? (
            <form className="form-grid" onSubmit={handleLogin}>
              <p style={{ margin: 0, fontSize: 13, color: "var(--text-muted)" }}>
                Sign in with your <strong>Student</strong>, <strong>Staff (L1)</strong>, <strong>HOD (L2)</strong>, or <strong>Admin (L3)</strong> credentials, or click any demo role on the left.
              </p>
              <label className="field">
                Campus Email
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="student@campus.edu"
                />
              </label>
              <label className="field">
                Password
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter password"
                />
              </label>
              <button type="submit" className="btn btn-primary" disabled={loading}>
                {loading ? "Signing in..." : "Sign In to Campus Portal"}
              </button>
            </form>
          ) : (
            <form className="form-grid" onSubmit={handleRegister}>
              <label className="field">
                Full Name
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="e.g. Riya Patel"
                />
              </label>
              <div className="form-row-2">
                <label className="field">
                  Student ID
                  <input
                    type="text"
                    required
                    value={studentId}
                    onChange={(e) => setStudentId(e.target.value)}
                    placeholder="STU-2026-104"
                  />
                </label>
                <label className="field">
                  Department
                  <input
                    type="text"
                    required
                    value={department}
                    onChange={(e) => setDepartment(e.target.value)}
                  />
                </label>
              </div>
              <label className="field">
                Campus Email
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="riya@campus.edu"
                />
              </label>
              <label className="field">
                Password (min 6 chars)
                <input
                  type="password"
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </label>
              <button type="submit" className="btn btn-primary" disabled={loading}>
                {loading ? "Creating Account..." : "Register as Student"}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
