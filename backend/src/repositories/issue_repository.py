"""SQLite Issue and Issue History Repository."""

from typing import Any, Dict, List, Optional

from src.core.database import get_connection
from src.repositories.base import Repository


class SQLiteIssueRepository(Repository[Dict[str, Any], str]):
    """Data access layer for campus issues and audit history."""

    def save(self, entity: Dict[str, Any]) -> Dict[str, Any]:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO issues (
                    id, title, description, category, location, priority, sla_minutes,
                    status, authority_level, assigned_role, image_url, resolution_note,
                    reporter_id, assigned_to_id, reopen_count, escalation_count,
                    sla_breached_top, created_at, updated_at, sla_deadline, resolved_at, closed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status = excluded.status,
                    authority_level = excluded.authority_level,
                    assigned_role = excluded.assigned_role,
                    resolution_note = excluded.resolution_note,
                    assigned_to_id = excluded.assigned_to_id,
                    reopen_count = excluded.reopen_count,
                    escalation_count = excluded.escalation_count,
                    sla_breached_top = excluded.sla_breached_top,
                    updated_at = excluded.updated_at,
                    sla_deadline = excluded.sla_deadline,
                    resolved_at = excluded.resolved_at,
                    closed_at = excluded.closed_at
                """,
                (
                    entity["id"],
                    entity["title"],
                    entity["description"],
                    entity["category"],
                    entity["location"],
                    entity["priority"],
                    entity["sla_minutes"],
                    entity["status"],
                    entity["authority_level"],
                    entity["assigned_role"],
                    entity.get("image_url"),
                    entity.get("resolution_note"),
                    entity["reporter_id"],
                    entity.get("assigned_to_id"),
                    entity.get("reopen_count", 0),
                    entity.get("escalation_count", 0),
                    entity.get("sla_breached_top", 0),
                    entity["created_at"],
                    entity["updated_at"],
                    entity["sla_deadline"],
                    entity.get("resolved_at"),
                    entity.get("closed_at"),
                ),
            )
            conn.commit()
        return self.find_by_id(entity["id"])

    def find_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT i.*,
                       u_rep.full_name AS reporter_name,
                       u_rep.email AS reporter_email,
                       u_rep.student_or_staff_id AS reporter_campus_id,
                       u_asg.full_name AS assigned_to_name
                FROM issues i
                JOIN users u_rep ON u_rep.id = i.reporter_id
                LEFT JOIN users u_asg ON u_asg.id = i.assigned_to_id
                WHERE i.id = ?
                """,
                (entity_id,),
            ).fetchone()
        return dict(row) if row else None

    def find_all(self) -> List[Dict[str, Any]]:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT i.*,
                       u_rep.full_name AS reporter_name,
                       u_rep.email AS reporter_email,
                       u_rep.student_or_staff_id AS reporter_campus_id,
                       u_asg.full_name AS assigned_to_name
                FROM issues i
                JOIN users u_rep ON u_rep.id = i.reporter_id
                LEFT JOIN users u_asg ON u_asg.id = i.assigned_to_id
                ORDER BY
                    CASE i.priority
                        WHEN 'CRITICAL' THEN 1
                        WHEN 'HIGH' THEN 2
                        WHEN 'MEDIUM' THEN 3
                        ELSE 4
                    END,
                    i.created_at DESC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def find_overdue_for_escalation(self, now_iso: str) -> List[Dict[str, Any]]:
        """Return only active issues whose SLA deadline has elapsed and need escalation/breach flagging."""
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM issues
                WHERE status IN ('OPEN', 'IN_PROGRESS', 'REOPENED')
                  AND sla_deadline <= ?
                  AND (authority_level < 3 OR sla_breached_top = 0)
                """,
                (now_iso,),
            ).fetchall()
        return [dict(r) for r in rows]

    def apply_escalations_batch(
        self,
        issue_updates: List[tuple],
        history_entries: List[tuple],
    ) -> None:
        """Persist all SLA escalations and history logs in a single atomic transaction."""
        if not issue_updates:
            return
        with get_connection() as conn:
            conn.executemany(
                """
                UPDATE issues
                SET authority_level = ?,
                    assigned_role = ?,
                    assigned_to_id = ?,
                    escalation_count = ?,
                    sla_breached_top = ?,
                    updated_at = ?,
                    sla_deadline = ?
                WHERE id = ?
                """,
                issue_updates,
            )
            conn.executemany(
                """
                INSERT INTO issue_history (
                    issue_id, actor_id, actor_name, actor_role, action,
                    from_status, to_status, from_authority, to_authority, comment, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                history_entries,
            )
            conn.commit()

    def get_stats_summary(self, role: str, user_id: str) -> Dict[str, int]:
        """Compute RBAC-scoped dashboard metrics in a single SQL aggregation query."""
        where_clause = ""
        params: tuple = ()
        if role == "STUDENT":
            where_clause = "WHERE reporter_id = ?"
            params = (user_id,)
        elif role == "STAFF":
            where_clause = "WHERE authority_level = 1 OR assigned_to_id = ?"
            params = (user_id,)

        with get_connection() as conn:
            row = conn.execute(
                f"""
                SELECT
                    COUNT(*) AS total,
                    COALESCE(SUM(CASE WHEN status IN ('OPEN', 'IN_PROGRESS', 'REOPENED') THEN 1 ELSE 0 END), 0) AS open,
                    COALESCE(SUM(CASE WHEN status = 'RESOLVED' THEN 1 ELSE 0 END), 0) AS awaiting_verification,
                    COALESCE(SUM(CASE WHEN escalation_count > 0 THEN 1 ELSE 0 END), 0) AS escalated,
                    COALESCE(SUM(CASE WHEN reopen_count > 0 THEN 1 ELSE 0 END), 0) AS reopened,
                    COALESCE(SUM(CASE WHEN status = 'CLOSED' THEN 1 ELSE 0 END), 0) AS closed
                FROM issues
                {where_clause}
                """,
                params,
            ).fetchone()
        return {k: int(row[k]) for k in row.keys()}

    def add_history(self, entry: Dict[str, Any]) -> None:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO issue_history (
                    issue_id, actor_id, actor_name, actor_role, action,
                    from_status, to_status, from_authority, to_authority, comment, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry["issue_id"],
                    entry["actor_id"],
                    entry["actor_name"],
                    entry["actor_role"],
                    entry["action"],
                    entry.get("from_status"),
                    entry.get("to_status"),
                    entry.get("from_authority"),
                    entry.get("to_authority"),
                    entry["comment"],
                    entry["created_at"],
                ),
            )
            conn.commit()

    def get_history(self, issue_id: str) -> List[Dict[str, Any]]:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM issue_history
                WHERE issue_id = ?
                ORDER BY created_at ASC, id ASC
                """,
                (issue_id,),
            ).fetchall()
        return [dict(r) for r in rows]
