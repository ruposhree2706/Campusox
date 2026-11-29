import React, { useEffect, useState } from "react";
import { api } from "../api";

const ROLES = ["STUDENT", "STAFF", "HOD", "ADMIN"];

export default function AdminPanel() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("password123");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState("STAFF");
  const [department, setDepartment] = useState("Campus Maintenance");
  const [campusId, setCampusId] = useState("");
  const [creating, setCreating] = useState(false);

  async function loadUsers() {
    setLoading(true);
    setError("");
    try {
      setUsers(await api.listUsers());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadUsers();
  }, []);

  async function handleCreate(e) {
    e.preventDefault();
    setError("");
    setCreating(true);
    try {
      await api.createUserByAdmin({
        email,
        password,
        full_name: fullName,
        role,
        department,
        campus_id: campusId,
      });
      setEmail("");
      setFullName("");
      setCampusId("");
      await loadUsers();
    } catch (err) {
      setError(err.message);
    } finally {
      setCreating(false);
    }
  }

  async function handleRoleChange(userId, newRole) {
    setError("");
    try {
      await api.updateUserRBAC(userId, { role: newRole });
      await loadUsers();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleToggleActive(user) {
    setError("");
    try {
      await api.updateUserRBAC(user.id, { is_active: !user.is_active });
      await loadUsers();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div className="panel-box" style={{ background: "var(--surface)" }}>
        <h3 style={{ margin: 0 }}>Provision New RBAC User (Admin Only)</h3>
        {error && <div className="alert-error">{error}</div>}
        <form className="form-grid" onSubmit={handleCreate}>
          <div className="form-row-2">
            <label className="field">
              Full Name
              <input required type="text" value={fullName} onChange={(e) => setFullName(e.target.value)} />
            </label>
            <label className="field">
              Campus Email
              <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
            </label>
          </div>
          <div className="form-row-2">
            <label className="field">
              RBAC Role
              <select value={role} onChange={(e) => setRole(e.target.value)}>
                {ROLES.map((r) => (
                  <option key={r} value={r}>{r}</option>
                ))}
              </select>
            </label>
            <label className="field">
              Department
              <input required type="text" value={department} onChange={(e) => setDepartment(e.target.value)} />
            </label>
          </div>
          <div className="form-row-2">
            <label className="field">
              Staff / Student ID
              <input required type="text" value={campusId} onChange={(e) => setCampusId(e.target.value)} placeholder="e.g. STF-102" />
            </label>
            <label className="field">
              Initial Password
              <input required minLength={6} type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
            </label>
          </div>
          <div>
            <button type="submit" className="btn btn-primary" disabled={creating}>
              {creating ? "Creating..." : "Create RBAC Account"}
            </button>
          </div>
        </form>
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Email</th>
              <th>Campus ID</th>
              <th>Department</th>
              <th>RBAC Role</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={7}>Loading users...</td></tr>
            ) : (
              users.map((u) => (
                <tr key={u.id}>
                  <td><strong>{u.full_name}</strong></td>
                  <td>{u.email}</td>
                  <td>{u.student_or_staff_id}</td>
                  <td>{u.department}</td>
                  <td>
                    <select
                      value={u.role}
                      onChange={(e) => handleRoleChange(u.id, e.target.value)}
                      style={{ width: "auto", padding: "4px 8px" }}
                    >
                      {ROLES.map((r) => (
                        <option key={r} value={r}>{r}</option>
                      ))}
                    </select>
                  </td>
                  <td>
                    <span className={`badge ${u.is_active ? "status-CLOSED" : "status-REOPENED"}`}>
                      {u.is_active ? "ACTIVE" : "DISABLED"}
                    </span>
                  </td>
                  <td>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => handleToggleActive(u)}
                    >
                      {u.is_active ? "Deactivate" : "Activate"}
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
