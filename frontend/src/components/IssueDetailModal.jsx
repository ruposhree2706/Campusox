import React, { useEffect, useState } from "react";
import { api, assetUrl } from "../api";
import { AUTHORITY_STEPS, ROLE_LEVEL, formatCountdown, formatTimestamp } from "../utils";

export default function IssueDetailModal({ issueId, currentUser, nowMs, onClose, onUpdated }) {
  const [issue, setIssue] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionComment, setActionComment] = useState("");
  const [verifyComment, setVerifyComment] = useState("");
  const [busy, setBusy] = useState(false);

  async function loadDetail({ silent = false } = {}) {
    if (!silent) {
      setLoading(true);
      setError("");
    }
    try {
      const data = await api.getIssueDetail(issueId);
      setIssue(data);
    } catch (err) {
      if (!silent) setError(err.message);
    } finally {
      if (!silent) setLoading(false);
    }
  }

  useEffect(() => {
    loadDetail();
    const sync = setInterval(() => {
      if (document.visibilityState === "visible") {
        loadDetail({ silent: true });
      }
    }, 10000);
    return () => clearInterval(sync);
  }, [issueId]);

  async function handleAuthorityAction(action) {
    setError("");
    setBusy(true);
    try {
      const updated = await api.performAction(issue.id, action, actionComment);
      setIssue(updated);
      setActionComment("");
      onUpdated();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleVerify(verified) {
    setError("");
    setBusy(true);
    try {
      const updated = await api.verifyIssue(issue.id, verified, verifyComment);
      setIssue(updated);
      setVerifyComment("");
      onUpdated();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleSimulateTimeout() {
    setError("");
    setBusy(true);
    try {
      const updated = await api.simulateTimeout(issue.id);
      setIssue(updated);
      onUpdated();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const userLevel = ROLE_LEVEL[currentUser.role] || 0;
  const isActive = issue && ["OPEN", "IN_PROGRESS", "REOPENED"].includes(issue.status);
  const canAuthorityAct = issue && isActive && userLevel >= issue.authority_level && userLevel >= 1;
  const isEscalatedAboveUser = issue && isActive && userLevel >= 1 && userLevel < issue.authority_level;
  const canStudentVerify =
    issue &&
    currentUser.role === "STUDENT" &&
    issue.reporter_id === currentUser.id &&
    issue.status === "RESOLVED";

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h3>{issue ? `${issue.id} — ${issue.title}` : "Issue Details"}</h3>
          </div>
          <button type="button" className="close-btn" onClick={onClose}>&times;</button>
        </div>

        <div className="modal-body">
          {error && <div className="alert-error">{error}</div>}
          {loading && <p>Loading issue details and history...</p>}

          {issue && !loading && (
            <>
              <div className="badge-row">
                <span className={`badge priority-${issue.priority}`}>{issue.priority} ({issue.sla_minutes}m SLA)</span>
                <span className={`badge status-${issue.status}`}>{issue.status.replace("_", " ")}</span>
                <span className={`badge role-${issue.assigned_role}`}>
                  Current Authority: Level {issue.authority_level} ({issue.assigned_role})
                </span>
                {issue.reopen_count > 0 && (
                  <span className="badge status-REOPENED">Reopened {issue.reopen_count}x</span>
                )}
              </div>

              {issue.image_url && (
                <img src={assetUrl(issue.image_url)} alt={issue.title} className="detail-photo" />
              )}

              <div className="panel-box">
                <div>
                  <strong>Description</strong>
                  <p style={{ margin: "6px 0 0", fontSize: 14 }}>{issue.description}</p>
                </div>
                <div className="form-row-2" style={{ fontSize: 13 }}>
                  <div><strong>Location:</strong> {issue.location}</div>
                  <div><strong>Category:</strong> {issue.category}</div>
                  <div><strong>Reported By:</strong> {issue.reporter_name} ({issue.reporter_campus_id})</div>
                  <div><strong>Assigned To:</strong> {issue.assigned_to_name || issue.assigned_role}</div>
                  <div><strong>Created:</strong> {formatTimestamp(issue.created_at)}</div>
                  <div>
                    <strong>SLA Countdown:</strong>{" "}
                    {isActive ? formatCountdown(issue.sla_deadline, nowMs) : "Paused / Completed"}
                  </div>
                </div>
                {issue.resolution_note && (
                  <div style={{ paddingTop: 6, borderTop: "1px solid var(--border)", fontSize: 13 }}>
                    <strong>Latest Authority Resolution Note:</strong> {issue.resolution_note}
                  </div>
                )}
              </div>

              <div className="authority-stepper">
                {AUTHORITY_STEPS.map((step) => {
                  let cls = "step-chip";
                  if (issue.authority_level === step.level) cls += " active";
                  else if (issue.authority_level > step.level) cls += " passed";
                  return (
                    <div key={step.level} className={cls}>
                      {step.label}
                    </div>
                  );
                })}
              </div>

              {/* Student Verification Box */}
              {canStudentVerify && (
                <div className="panel-box verify">
                  <strong>Student Verification Required</strong>
                  <p style={{ margin: 0, fontSize: 13 }}>
                    The assigned authority marked this issue as <strong>RESOLVED</strong>. Verify whether the problem is genuinely solved on campus. If not, reopen it to send it back with full history!
                  </p>
                  <textarea
                    rows={2}
                    value={verifyComment}
                    onChange={(e) => setVerifyComment(e.target.value)}
                    placeholder="Add confirmation note or explain why the issue is NOT solved (required to reopen)..."
                  />
                  <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                    <button
                      type="button"
                      className="btn btn-success"
                      disabled={busy}
                      onClick={() => handleVerify(true)}
                    >
                      Confirm Really Solved (Close Issue)
                    </button>
                    <button
                      type="button"
                      className="btn btn-danger"
                      disabled={busy}
                      onClick={() => handleVerify(false)}
                    >
                      Not Solved — Reopen History
                    </button>
                  </div>
                </div>
              )}

              {/* Authority Lock Notice */}
              {isEscalatedAboveUser && (
                <div className="panel-box locked">
                  <strong>RBAC Escalation Lock:</strong> This issue exceeded the SLA window and has escalated to{" "}
                  <strong>Level {issue.authority_level} ({issue.assigned_role})</strong>. Only {issue.assigned_role} or higher can act on it.
                </div>
              )}

              {/* Authority Action Box */}
              {canAuthorityAct && (
                <div className="panel-box">
                  <strong>Authority Action ({currentUser.role})</strong>
                  <textarea
                    rows={2}
                    value={actionComment}
                    onChange={(e) => setActionComment(e.target.value)}
                    placeholder="Describe action taken or resolution details (required when marking solved)..."
                  />
                  <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                    {issue.status !== "IN_PROGRESS" && (
                      <button
                        type="button"
                        className="btn btn-warning"
                        disabled={busy}
                        onClick={() => handleAuthorityAction("START_WORK")}
                      >
                        Mark In Progress
                      </button>
                    )}
                    <button
                      type="button"
                      className="btn btn-primary"
                      disabled={busy}
                      onClick={() => handleAuthorityAction("RESOLVE")}
                    >
                      Mark Solved (Send for Student Verification)
                    </button>
                  </div>
                </div>
              )}

              {/* Admin SLA Simulation Button */}
              {currentUser.role === "ADMIN" && isActive && (
                <div style={{ display: "flex", justifyContent: "flex-end" }}>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    disabled={busy}
                    onClick={handleSimulateTimeout}
                  >
                    Simulate SLA Timeout (Trigger Auto-Escalation)
                  </button>
                </div>
              )}

              {/* Full Issue History */}
              <div>
                <h4 style={{ margin: "0 0 12px" }}>Issue History &amp; Escalation Audit Trail</h4>
                <div className="timeline">
                  {(issue.history || []).map((entry) => (
                    <div key={entry.id} className="timeline-item">
                      <div className="timeline-head">
                        <span>
                          <strong>{entry.action}</strong> &bull; {entry.actor_name}{" "}
                          <span className={`badge role-${entry.actor_role}`}>{entry.actor_role}</span>
                        </span>
                        <span style={{ color: "var(--text-muted)" }}>{formatTimestamp(entry.created_at)}</span>
                      </div>
                      <p>{entry.comment}</p>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
