"""Campus Issue Resolution, SLA Escalation, and Student Verification Service."""

import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from src.domain.models import (
    AUTHORITY_LEVEL_ROLE,
    PRIORITY_SLA_MINUTES,
    ROLE_AUTHORITY_LEVEL,
    IssueStatus,
    Priority,
    Role,
)
from src.repositories.issue_repository import SQLiteIssueRepository
from src.repositories.user_repository import SQLiteUserRepository


class IssueService:
    """Coordinates RBAC issue reporting, SLA escalation, authority action, and student verification."""

    _escalation_lock = threading.Lock()
    _last_escalation_check: float = 0.0
    _escalation_ttl_seconds: float = 2.0

    def __init__(self) -> None:
        self.issue_repo = SQLiteIssueRepository()
        self.user_repo = SQLiteUserRepository()

    def create_issue(
        self,
        title: str,
        description: str,
        category: str,
        location: str,
        priority: Priority,
        reporter: Dict[str, Any],
        image_url: Optional[str] = None,
        custom_sla_minutes: Optional[int] = None,
    ) -> Dict[str, Any]:
        sla_minutes = custom_sla_minutes if custom_sla_minutes else PRIORITY_SLA_MINUTES[priority]
        now = datetime.now(timezone.utc)
        deadline = now + timedelta(minutes=sla_minutes)

        staff_assignee = self.user_repo.find_first_active_by_role(Role.STAFF.value)
        issue_id = f"ISS-{uuid.uuid4().hex[:6].upper()}"

        issue = {
            "id": issue_id,
            "title": title.strip(),
            "description": description.strip(),
            "category": category.strip(),
            "location": location.strip(),
            "priority": priority.value,
            "sla_minutes": sla_minutes,
            "status": IssueStatus.OPEN.value,
            "authority_level": 1,
            "assigned_role": Role.STAFF.value,
            "image_url": image_url,
            "resolution_note": None,
            "reporter_id": reporter["id"],
            "assigned_to_id": staff_assignee["id"] if staff_assignee else None,
            "reopen_count": 0,
            "escalation_count": 0,
            "sla_breached_top": 0,
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
            "sla_deadline": deadline.isoformat(),
            "resolved_at": None,
            "closed_at": None,
        }
        saved = self.issue_repo.save(issue)
        self.issue_repo.add_history(
            {
                "issue_id": issue_id,
                "actor_id": reporter["id"],
                "actor_name": reporter["full_name"],
                "actor_role": reporter["role"],
                "action": "CREATED",
                "from_status": None,
                "to_status": IssueStatus.OPEN.value,
                "from_authority": None,
                "to_authority": 1,
                "comment": f"Issue reported ({priority.value} priority, {sla_minutes}m SLA). Assigned to Level 1 (STAFF).",
                "created_at": now.isoformat(),
            }
        )
        return self._enrich_issue(saved)

    def check_and_escalate_overdue_issues(self, force: bool = False) -> List[str]:
        """Atomically escalate overdue active issues inside one lock-guarded transaction."""
        now_monotonic = time.monotonic()
        if not force and (now_monotonic - IssueService._last_escalation_check) < IssueService._escalation_ttl_seconds:
            return []

        with IssueService._escalation_lock:
            now_monotonic = time.monotonic()
            if not force and (now_monotonic - IssueService._last_escalation_check) < IssueService._escalation_ttl_seconds:
                return []

            now = datetime.now(timezone.utc)
            now_iso = now.isoformat()
            overdue_issues = self.issue_repo.find_overdue_for_escalation(now_iso)
            if not overdue_issues:
                IssueService._last_escalation_check = now_monotonic
                return []

            assignee_cache: Dict[str, Optional[str]] = {}
            issue_updates: List[tuple] = []
            history_entries: List[tuple] = []
            escalated_ids: List[str] = []

            for issue in overdue_issues:
                current_level = issue["authority_level"]
                if current_level < 3:
                    next_level = current_level + 1
                    next_role = AUTHORITY_LEVEL_ROLE[next_level].value
                    if next_role not in assignee_cache:
                        assignee = self.user_repo.find_first_active_by_role(next_role)
                        assignee_cache[next_role] = assignee["id"] if assignee else None

                    new_deadline = (now + timedelta(minutes=issue["sla_minutes"])).isoformat()
                    issue_updates.append(
                        (
                            next_level,
                            next_role,
                            assignee_cache[next_role],
                            issue["escalation_count"] + 1,
                            issue["sla_breached_top"],
                            now_iso,
                            new_deadline,
                            issue["id"],
                        )
                    )
                    prev_role = AUTHORITY_LEVEL_ROLE[current_level].value
                    history_entries.append(
                        (
                            issue["id"],
                            "SYSTEM",
                            "SLA Escalation Engine",
                            "ADMIN",
                            "ESCALATED",
                            issue["status"],
                            issue["status"],
                            current_level,
                            next_level,
                            (
                                f"Priority time limit ({issue['sla_minutes']}m) expired at Level {current_level} ({prev_role}). "
                                f"Auto-redirected to Level {next_level} Higher Authority ({next_role})."
                            ),
                            now_iso,
                        )
                    )
                    escalated_ids.append(issue["id"])
                elif not issue["sla_breached_top"]:
                    issue_updates.append(
                        (
                            3,
                            issue["assigned_role"],
                            issue["assigned_to_id"],
                            issue["escalation_count"],
                            1,
                            now_iso,
                            issue["sla_deadline"],
                            issue["id"],
                        )
                    )
                    history_entries.append(
                        (
                            issue["id"],
                            "SYSTEM",
                            "SLA Escalation Engine",
                            "ADMIN",
                            "TOP_SLA_BREACHED",
                            issue["status"],
                            issue["status"],
                            3,
                            3,
                            "SLA time limit exceeded at Top Authority (Level 3 ADMIN). Marked urgent overdue.",
                            now_iso,
                        )
                    )
                    escalated_ids.append(issue["id"])

            self.issue_repo.apply_escalations_batch(issue_updates, history_entries)
            IssueService._last_escalation_check = time.monotonic()
            return escalated_ids

    def simulate_sla_expiry(self, issue_id: str, actor: Dict[str, Any]) -> Dict[str, Any]:
        """Demo/Admin helper: expire an issue's SLA immediately to trigger escalation flow."""
        issue = self.issue_repo.find_by_id(issue_id)
        if not issue:
            raise ValueError("Issue not found")
        if issue["status"] not in (IssueStatus.OPEN.value, IssueStatus.IN_PROGRESS.value, IssueStatus.REOPENED.value):
            raise ValueError("Only active issues (OPEN, IN_PROGRESS, REOPENED) can escalate")

        past = (datetime.now(timezone.utc) - timedelta(seconds=5)).isoformat()
        issue["sla_deadline"] = past
        self.issue_repo.save(issue)
        self.check_and_escalate_overdue_issues(force=True)
        return self.get_issue_detail(issue_id, actor, skip_escalation=True)

    def list_issues(self, user: Dict[str, Any], scope: str = "role") -> List[Dict[str, Any]]:
        """List issues according to RBAC visibility rules after updating escalations."""
        self.check_and_escalate_overdue_issues()
        all_issues = self.issue_repo.find_all()
        role = user["role"]

        if role == Role.ADMIN.value:
            visible = all_issues
        elif role == Role.HOD.value:
            # HOD sees Level 2+ escalated queue plus Level 1 oversight
            visible = all_issues
        elif role == Role.STAFF.value:
            # Level 1 Staff sees Level 1 queue or tickets they worked on
            visible = [
                iss for iss in all_issues
                if iss["authority_level"] == 1 or iss["assigned_to_id"] == user["id"]
            ]
        else:
            # STUDENT: own issues by default, or campus feed when requested
            if scope == "campus":
                visible = all_issues
            else:
                visible = [iss for iss in all_issues if iss["reporter_id"] == user["id"]]

        return [self._enrich_issue(iss) for iss in visible]

    def get_issue_detail(
        self,
        issue_id: str,
        user: Dict[str, Any],
        skip_escalation: bool = False,
    ) -> Dict[str, Any]:
        if not skip_escalation:
            self.check_and_escalate_overdue_issues()
        issue = self.issue_repo.find_by_id(issue_id)
        if not issue:
            raise ValueError("Issue not found")

        if user["role"] == Role.STAFF.value and issue["authority_level"] > 1 and issue["assigned_to_id"] != user["id"]:
            raise PermissionError("This issue has been escalated above Level 1 (STAFF)")

        enriched = self._enrich_issue(issue)
        enriched["history"] = self.issue_repo.get_history(issue_id)
        return enriched

    def perform_authority_action(
        self,
        issue_id: str,
        action: str,
        comment: str,
        actor: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Allow STAFF / HOD / ADMIN to start work or resolve an issue within their authority level."""
        self.check_and_escalate_overdue_issues()
        issue = self.issue_repo.find_by_id(issue_id)
        if not issue:
            raise ValueError("Issue not found")

        actor_role = Role(actor["role"])
        if actor_role not in ROLE_AUTHORITY_LEVEL:
            raise PermissionError("Students cannot perform authority resolution actions")

        actor_level = ROLE_AUTHORITY_LEVEL[actor_role]
        if actor_level < issue["authority_level"]:
            raise PermissionError(
                f"Issue has escalated to Level {issue['authority_level']} ({issue['assigned_role']}). "
                f"Only {issue['assigned_role']} or higher can act on it."
            )

        if issue["status"] in (IssueStatus.RESOLVED.value, IssueStatus.CLOSED.value):
            raise ValueError(f"Cannot modify an issue in {issue['status']} state")

        now = datetime.now(timezone.utc).isoformat()
        prev_status = issue["status"]

        if action == "START_WORK":
            issue["status"] = IssueStatus.IN_PROGRESS.value
            issue["assigned_to_id"] = actor["id"]
            issue["updated_at"] = now
            self.issue_repo.save(issue)
            self.issue_repo.add_history(
                {
                    "issue_id": issue_id,
                    "actor_id": actor["id"],
                    "actor_name": actor["full_name"],
                    "actor_role": actor["role"],
                    "action": "STATUS_UPDATED",
                    "from_status": prev_status,
                    "to_status": IssueStatus.IN_PROGRESS.value,
                    "from_authority": issue["authority_level"],
                    "to_authority": issue["authority_level"],
                    "comment": comment.strip() or f"Action started by {actor['role']} ({actor['full_name']}).",
                    "created_at": now,
                }
            )
        elif action == "RESOLVE":
            if not comment or not comment.strip():
                raise ValueError("Please provide a resolution note explaining what was fixed")
            issue["status"] = IssueStatus.RESOLVED.value
            issue["resolution_note"] = comment.strip()
            issue["assigned_to_id"] = actor["id"]
            issue["resolved_at"] = now
            issue["updated_at"] = now
            self.issue_repo.save(issue)
            self.issue_repo.add_history(
                {
                    "issue_id": issue_id,
                    "actor_id": actor["id"],
                    "actor_name": actor["full_name"],
                    "actor_role": actor["role"],
                    "action": "RESOLVED",
                    "from_status": prev_status,
                    "to_status": IssueStatus.RESOLVED.value,
                    "from_authority": issue["authority_level"],
                    "to_authority": issue["authority_level"],
                    "comment": f"Marked solved: {comment.strip()}. Waiting for student verification.",
                    "created_at": now,
                }
            )
        else:
            raise ValueError("Invalid authority action. Use START_WORK or RESOLVE.")

        return self.get_issue_detail(issue_id, actor)

    def verify_resolution(
        self,
        issue_id: str,
        verified: bool,
        comment: str,
        student: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Student verifies whether a RESOLVED issue is genuinely solved or reopens its history."""
        issue = self.issue_repo.find_by_id(issue_id)
        if not issue:
            raise ValueError("Issue not found")
        if issue["reporter_id"] != student["id"]:
            raise PermissionError("Only the reporting student can verify whether this issue is solved")
        if issue["status"] != IssueStatus.RESOLVED.value:
            raise ValueError("Only issues marked RESOLVED by an authority can be verified")

        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()

        if verified:
            issue["status"] = IssueStatus.CLOSED.value
            issue["closed_at"] = now_iso
            issue["updated_at"] = now_iso
            self.issue_repo.save(issue)
            self.issue_repo.add_history(
                {
                    "issue_id": issue_id,
                    "actor_id": student["id"],
                    "actor_name": student["full_name"],
                    "actor_role": student["role"],
                    "action": "VERIFIED_CLOSED",
                    "from_status": IssueStatus.RESOLVED.value,
                    "to_status": IssueStatus.CLOSED.value,
                    "from_authority": issue["authority_level"],
                    "to_authority": issue["authority_level"],
                    "comment": comment.strip() or "Student verified the issue is completely solved. Ticket closed.",
                    "created_at": now_iso,
                }
            )
        else:
            if not comment or not comment.strip():
                raise ValueError("Please explain why the issue is not yet solved before reopening")
            new_deadline = now + timedelta(minutes=issue["sla_minutes"])
            issue["status"] = IssueStatus.REOPENED.value
            issue["reopen_count"] = issue["reopen_count"] + 1
            issue["resolved_at"] = None
            issue["sla_breached_top"] = 0
            issue["sla_deadline"] = new_deadline.isoformat()
            issue["updated_at"] = now_iso
            self.issue_repo.save(issue)
            self.issue_repo.add_history(
                {
                    "issue_id": issue_id,
                    "actor_id": student["id"],
                    "actor_name": student["full_name"],
                    "actor_role": student["role"],
                    "action": "REOPENED",
                    "from_status": IssueStatus.RESOLVED.value,
                    "to_status": IssueStatus.REOPENED.value,
                    "from_authority": issue["authority_level"],
                    "to_authority": issue["authority_level"],
                    "comment": (
                        f"Student rejected resolution (Reopen #{issue['reopen_count']}): {comment.strip()}. "
                        f"Issue reopened with full history for Level {issue['authority_level']} ({issue['assigned_role']}) action."
                    ),
                    "created_at": now_iso,
                }
            )

        return self.get_issue_detail(issue_id, student)

    def get_dashboard_stats(self, user: Dict[str, Any]) -> Dict[str, Any]:
        self.check_and_escalate_overdue_issues()
        return self.issue_repo.get_stats_summary(user["role"], user["id"])

    @staticmethod
    def _enrich_issue(issue: Dict[str, Any]) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        deadline = datetime.fromisoformat(issue["sla_deadline"])
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        seconds_remaining = max(0, int((deadline - now).total_seconds()))
        return {
            **issue,
            "sla_breached_top": bool(issue["sla_breached_top"]),
            "seconds_remaining": seconds_remaining,
        }
