"""SQLite User Repository."""

from typing import Any, Dict, List, Optional

from src.core.database import get_connection
from src.repositories.base import Repository


class SQLiteUserRepository(Repository[Dict[str, Any], str]):
    """Data access layer for RBAC user records."""

    def save(self, entity: Dict[str, Any]) -> Dict[str, Any]:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO users (
                    id, email, password_hash, full_name, role, department,
                    student_or_staff_id, is_active, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    full_name = excluded.full_name,
                    role = excluded.role,
                    department = excluded.department,
                    is_active = excluded.is_active
                """,
                (
                    entity["id"],
                    entity["email"],
                    entity["password_hash"],
                    entity["full_name"],
                    entity["role"],
                    entity["department"],
                    entity["student_or_staff_id"],
                    1 if entity.get("is_active", True) else 0,
                    entity["created_at"],
                ),
            )
            conn.commit()
        return self.find_by_id(entity["id"])

    def find_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (entity_id,)).fetchone()
        return dict(row) if row else None

    def find_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM users WHERE lower(email) = lower(?)", (email,)).fetchone()
        return dict(row) if row else None

    def find_all(self) -> List[Dict[str, Any]]:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, email, full_name, role, department, student_or_staff_id, is_active, created_at
                FROM users
                ORDER BY created_at ASC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def find_first_active_by_role(self, role: str) -> Optional[Dict[str, Any]]:
        """Return the active user in the given role with the fewest active assigned issues."""
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT u.*
                FROM users u
                LEFT JOIN issues i
                    ON i.assigned_to_id = u.id
                   AND i.status IN ('OPEN', 'IN_PROGRESS', 'REOPENED')
                WHERE u.role = ? AND u.is_active = 1
                GROUP BY u.id
                ORDER BY COUNT(i.id) ASC, u.created_at ASC
                LIMIT 1
                """,
                (role,),
            ).fetchone()
        return dict(row) if row else None

    def update_role_and_status(self, user_id: str, role: Optional[str] = None, is_active: Optional[bool] = None) -> Optional[Dict[str, Any]]:
        with get_connection() as conn:
            existing = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            if not existing:
                return None
            new_role = role if role is not None else existing["role"]
            new_active = (1 if is_active else 0) if is_active is not None else existing["is_active"]
            conn.execute(
                "UPDATE users SET role = ?, is_active = ? WHERE id = ?",
                (new_role, new_active, user_id),
            )
            conn.commit()
        return self.find_by_id(user_id)
