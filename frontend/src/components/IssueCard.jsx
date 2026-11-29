import React from "react";
import { assetUrl } from "../api";
import { AUTHORITY_STEPS, ROLE_LEVEL, formatCountdown } from "../utils";

export default function IssueCard({ issue, currentUser, nowMs, onSelect }) {
  const isActive = ["OPEN", "IN_PROGRESS", "REOPENED"].includes(issue.status);
  const remainingSec = Math.max(0, Math.floor((new Date(issue.sla_deadline).getTime() - nowMs) / 1000));
  const isUrgent = isActive && remainingSec <= 1800;
  const userLevel = ROLE_LEVEL[currentUser.role] || 0;
  const needsStudentVerify =
    currentUser.role === "STUDENT" &&
    issue.reporter_id === currentUser.id &&
    issue.status === "RESOLVED";
  const actionableByAuthority =
    isActive && userLevel >= 1 && userLevel >= issue.authority_level;

  return (
    <article className="issue-card" onClick={() => onSelect(issue.id)}>
      {issue.image_url ? (
        <img src={assetUrl(issue.image_url)} alt={issue.title} className="issue-thumb" />
      ) : (
        <div className="issue-thumb-placeholder">No photo attached</div>
      )}

      <div className="issue-body">
        <div className="badge-row">
          <span className="badge" style={{ background: "#f1f5f9", color: "#334155" }}>{issue.id}</span>
          <span className={`badge priority-${issue.priority}`}>{issue.priority}</span>
          <span className={`badge status-${issue.status}`}>{issue.status.replace("_", " ")}</span>
          {issue.escalation_count > 0 && (
            <span className="badge role-HOD">Escalated &times;{issue.escalation_count}</span>
          )}
          {issue.reopen_count > 0 && (
            <span className="badge status-REOPENED">Reopened &times;{issue.reopen_count}</span>
          )}
        </div>

        <h3 className="issue-title">{issue.title}</h3>
        <p className="issue-desc">{issue.description}</p>

        <div className="issue-meta">
          <span><strong>Location:</strong> {issue.location}</span>
          <span><strong>Category:</strong> {issue.category}</span>
          <span><strong>Reporter:</strong> {issue.reporter_name} ({issue.reporter_campus_id})</span>
          <span><strong>Assigned:</strong> {issue.assigned_to_name || issue.assigned_role} (Level {issue.authority_level})</span>
        </div>

        {needsStudentVerify && (
          <div className="verify-alert">
            Action Required: Authority marked this solved. Click to verify or reopen!
          </div>
        )}

        {actionableByAuthority && (
          <div className="action-hint">
            {issue.authority_level === userLevel
              ? `Assigned to your level (${currentUser.role}) — Click to resolve`
              : `Can intervene as ${currentUser.role} — Click to act`}
          </div>
        )}

        {isActive && (
          <div className={`sla-bar ${isUrgent ? "urgent" : ""}`}>
            <span>SLA Time Left ({issue.assigned_role})</span>
            <span>{formatCountdown(issue.sla_deadline, nowMs)}</span>
          </div>
        )}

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
      </div>
    </article>
  );
}
