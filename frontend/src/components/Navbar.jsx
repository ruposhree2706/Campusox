import React from "react";

const ROLE_LABELS = {
  STUDENT: "Student",
  STAFF: "Level 1 Authority (Staff)",
  HOD: "Level 2 Higher Authority (HOD)",
  ADMIN: "Level 3 Top Authority (Admin)",
};

export default function Navbar({ user, activeTab, onTabChange, onLogout }) {
  return (
    <header className="navbar">
      <div className="navbar-inner">
        <div className="brand">
          <div className="brand-mark">SC</div>
          <div>
            <h1>Smart Campus Connect</h1>
            <span>RBAC Issue Tracker &amp; SLA Escalation</span>
          </div>
        </div>

        <div className="nav-user">
          {user.role === "ADMIN" && (
            <div style={{ display: "flex", gap: 6 }}>
              <button
                type="button"
                className={`btn btn-sm ${activeTab === "issues" ? "btn-primary" : "btn-secondary"}`}
                onClick={() => onTabChange("issues")}
              >
                Issues Queue
              </button>
              <button
                type="button"
                className={`btn btn-sm ${activeTab === "rbac" ? "btn-primary" : "btn-secondary"}`}
                onClick={() => onTabChange("rbac")}
              >
                RBAC Users
              </button>
            </div>
          )}

          <span className={`badge role-${user.role}`}>{ROLE_LABELS[user.role] || user.role}</span>

          <div className="user-meta">
            <strong>{user.full_name}</strong>
            <small>{user.department} &bull; {user.student_or_staff_id}</small>
          </div>

          <button type="button" className="btn btn-secondary btn-sm" onClick={onLogout}>
            Logout
          </button>
        </div>
      </div>
    </header>
  );
}
