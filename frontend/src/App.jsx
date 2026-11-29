import React, { useEffect, useMemo, useState } from "react";
import { api, clearStoredAuth, getStoredToken, getStoredUser, setStoredAuth } from "./api";
import AdminPanel from "./components/AdminPanel";
import AuthPage from "./components/AuthPage";
import IssueCard from "./components/IssueCard";
import IssueDetailModal from "./components/IssueDetailModal";
import Navbar from "./components/Navbar";
import ReportIssueModal from "./components/ReportIssueModal";

import { ROLE_LEVEL } from "./utils";

const BASE_FILTERS = [
  { key: "ALL", label: "All" },
  { key: "MY_LEVEL", label: "Assigned to My Level", authorityOnly: true },
  { key: "ACTIVE", label: "Active / Escalated" },
  { key: "RESOLVED", label: "Awaiting Student Verify" },
  { key: "REOPENED", label: "Reopened" },
  { key: "CLOSED", label: "Closed" },
];

export default function App() {
  const [user, setUser] = useState(() => getStoredUser());
  const [activeTab, setActiveTab] = useState("issues");
  const [issues, setIssues] = useState([]);
  const [stats, setStats] = useState(null);
  const [scope, setScope] = useState("role");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [searchQuery, setSearchQuery] = useState("");
  const [showReportModal, setShowReportModal] = useState(false);
  const [selectedIssueId, setSelectedIssueId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [nowMs, setNowMs] = useState(() => Date.now());

  async function refreshData(currentScope = scope, { silent = false } = {}) {
    if (!getStoredToken()) return;
    if (!silent) {
      setLoading(true);
      setError("");
    }
    try {
      const [issueList, statData] = await Promise.all([
        api.listIssues(currentScope),
        api.getStats(),
      ]);
      setIssues(issueList);
      setStats(statData);
    } catch (err) {
      if (err.message.toLowerCase().includes("token") || err.message.toLowerCase().includes("auth")) {
        handleLogout();
      } else if (!silent) {
        setError(err.message);
      }
    } finally {
      if (!silent) {
        setLoading(false);
      }
    }
  }

  // Validate session on boot
  useEffect(() => {
    if (getStoredToken()) {
      api.getMe()
        .then((me) => {
          setUser(me);
          refreshData("role");
        })
        .catch(() => handleLogout());
    }
  }, []);

  // Live 1-second timer for SLA countdowns & visibility-aware silent auto-sync
  useEffect(() => {
    if (!user) return undefined;
    const tick = setInterval(() => setNowMs(Date.now()), 1000);
    const sync = setInterval(() => {
      if (document.visibilityState === "visible") {
        refreshData(scope, { silent: true });
      }
    }, 10000);
    const onVisible = () => {
      if (document.visibilityState === "visible") {
        refreshData(scope, { silent: true });
      }
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      clearInterval(tick);
      clearInterval(sync);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [user, scope]);

  function handleAuthSuccess(token, loggedInUser) {
    setStoredAuth(token, loggedInUser);
    setUser(loggedInUser);
    setActiveTab("issues");
    setScope("role");
    setStatusFilter("ALL");
    refreshData("role");
  }

  function handleLogout() {
    clearStoredAuth();
    setUser(null);
    setIssues([]);
    setStats(null);
    setSelectedIssueId(null);
    setStatusFilter("ALL");
    setSearchQuery("");
  }

  const visibleFilters = useMemo(() => {
    const isAuthority = user && ROLE_LEVEL[user.role] >= 1;
    return BASE_FILTERS.filter((f) => !f.authorityOnly || isAuthority);
  }, [user]);

  const filteredIssues = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const userLevel = user ? ROLE_LEVEL[user.role] || 0 : 0;
    return issues.filter((i) => {
      if (statusFilter === "MY_LEVEL") {
        const active = ["OPEN", "IN_PROGRESS", "REOPENED"].includes(i.status);
        if (!active || i.authority_level !== userLevel) return false;
      } else if (statusFilter === "ACTIVE" && !["OPEN", "IN_PROGRESS", "REOPENED"].includes(i.status)) {
        return false;
      } else if (
        statusFilter !== "ALL" &&
        statusFilter !== "ACTIVE" &&
        statusFilter !== "MY_LEVEL" &&
        i.status !== statusFilter
      ) {
        return false;
      }
      if (!q) return true;
      return (
        i.id.toLowerCase().includes(q) ||
        i.title.toLowerCase().includes(q) ||
        i.location.toLowerCase().includes(q) ||
        i.category.toLowerCase().includes(q)
      );
    });
  }, [issues, statusFilter, searchQuery, user]);

  if (!user) {
    return <AuthPage onAuthSuccess={handleAuthSuccess} />;
  }

  return (
    <>
      <Navbar
        user={user}
        activeTab={activeTab}
        onTabChange={setActiveTab}
        onLogout={handleLogout}
      />

      <main className="container">
        {activeTab === "rbac" && user.role === "ADMIN" ? (
          <>
            <div className="header-bar">
              <div>
                <h2>RBAC Access &amp; Authority Management</h2>
                <p>Manage Student, Staff (Level 1), HOD (Level 2), and Admin (Level 3) permissions.</p>
              </div>
            </div>
            <AdminPanel />
          </>
        ) : (
          <>
            <div className="header-bar">
              <div>
                <h2>
                  {user.role === "STUDENT"
                    ? "Student Campus Issue Portal"
                    : `${user.role} Authority Resolution Queue`}
                </h2>
                <p>
                  {user.role === "STUDENT"
                    ? "Upload issue photos, track SLA timers, and verify solved issues or reopen history."
                    : "Resolve active issues before the priority SLA expires and redirects to higher authority."}
                </p>
              </div>

              <div className="header-actions">
                {user.role === "STUDENT" && (
                  <>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => {
                        const next = scope === "role" ? "campus" : "role";
                        setScope(next);
                        refreshData(next);
                      }}
                    >
                      {scope === "role" ? "View All Campus Issues" : "View My Reported Issues"}
                    </button>
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={() => setShowReportModal(true)}
                    >
                      + Report New Issue
                    </button>
                  </>
                )}
                <button type="button" className="btn btn-secondary" onClick={() => refreshData(scope)}>
                  Refresh &amp; Check SLA
                </button>
              </div>
            </div>

            {stats && (
              <section className="stats-grid">
                <div className="stat-card">
                  <span>Visible Issues</span>
                  <strong>{stats.total}</strong>
                </div>
                <div className="stat-card">
                  <span>Active / In Progress</span>
                  <strong>{stats.open}</strong>
                </div>
                <div className="stat-card">
                  <span>Awaiting Verification</span>
                  <strong>{stats.awaiting_verification}</strong>
                </div>
                <div className="stat-card">
                  <span>Escalated by SLA</span>
                  <strong>{stats.escalated}</strong>
                </div>
                <div className="stat-card">
                  <span>Reopened by Student</span>
                  <strong>{stats.reopened}</strong>
                </div>
                <div className="stat-card">
                  <span>Verified Closed</span>
                  <strong>{stats.closed}</strong>
                </div>
              </section>
            )}

            <div className="toolbar">
              <div className="filter-pills">
                {visibleFilters.map((f) => (
                  <button
                    key={f.key}
                    type="button"
                    className={`pill-btn ${statusFilter === f.key ? "active" : ""}`}
                    onClick={() => setStatusFilter(f.key)}
                  >
                    {f.label}
                  </button>
                ))}
              </div>
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search ID, title, location..."
                style={{ maxWidth: 260 }}
              />
            </div>

            {error && <div className="alert-error" style={{ marginBottom: 16 }}>{error}</div>}

            {loading && issues.length === 0 ? (
              <p>Loading campus issues...</p>
            ) : filteredIssues.length === 0 ? (
              <div className="panel-box" style={{ background: "var(--surface)", textAlign: "center", padding: 36 }}>
                <strong>No issues match this filter.</strong>
                <p style={{ margin: 0, color: "var(--text-muted)", fontSize: 13 }}>
                  {user.role === "STUDENT"
                    ? "Click '+ Report New Issue' to submit a campus issue with photo evidence."
                    : "All caught up in this queue."}
                </p>
              </div>
            ) : (
              <section className="issues-grid">
                {filteredIssues.map((issue) => (
                  <IssueCard
                    key={issue.id}
                    issue={issue}
                    currentUser={user}
                    nowMs={nowMs}
                    onSelect={setSelectedIssueId}
                  />
                ))}
              </section>
            )}
          </>
        )}
      </main>

      {showReportModal && (
        <ReportIssueModal
          onClose={() => setShowReportModal(false)}
          onCreated={(created) => {
            setShowReportModal(false);
            refreshData(scope);
            setSelectedIssueId(created.id);
          }}
        />
      )}

      {selectedIssueId && (
        <IssueDetailModal
          issueId={selectedIssueId}
          currentUser={user}
          nowMs={nowMs}
          onClose={() => setSelectedIssueId(null)}
          onUpdated={() => refreshData(scope)}
        />
      )}
    </>
  );
}
