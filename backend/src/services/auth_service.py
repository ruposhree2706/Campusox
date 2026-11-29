"""Authentication and RBAC user management service."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src.core.security import create_access_token, hash_password, verify_password
from src.domain.models import Role
from src.repositories.user_repository import SQLiteUserRepository


class AuthService:
    """Handles registration, login, and Admin RBAC user management."""

    def __init__(self) -> None:
        self.user_repo = SQLiteUserRepository()

    def register_student(
        self,
        email: str,
        password: str,
        full_name: str,
        department: str,
        student_id: str,
    ) -> Dict[str, Any]:
        if self.user_repo.find_by_email(email):
            raise ValueError("An account with this email already exists")
        if len(password) < 6:
            raise ValueError("Password must be at least 6 characters long")

        user = {
            "id": f"usr_{uuid.uuid4().hex[:10]}",
            "email": email.strip().lower(),
            "password_hash": hash_password(password),
            "full_name": full_name.strip(),
            "role": Role.STUDENT.value,
            "department": department.strip(),
            "student_or_staff_id": student_id.strip(),
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        created = self.user_repo.save(user)
        return self._sanitize_user(created)

    def create_user_by_admin(
        self,
        email: str,
        password: str,
        full_name: str,
        role: Role,
        department: str,
        campus_id: str,
    ) -> Dict[str, Any]:
        if self.user_repo.find_by_email(email):
            raise ValueError("An account with this email already exists")
        if len(password) < 6:
            raise ValueError("Password must be at least 6 characters long")

        user = {
            "id": f"usr_{uuid.uuid4().hex[:10]}",
            "email": email.strip().lower(),
            "password_hash": hash_password(password),
            "full_name": full_name.strip(),
            "role": role.value,
            "department": department.strip(),
            "student_or_staff_id": campus_id.strip(),
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        created = self.user_repo.save(user)
        return self._sanitize_user(created)

    def login(self, email: str, password: str) -> Dict[str, Any]:
        user = self.user_repo.find_by_email(email.strip().lower())
        if not user or not verify_password(password, user["password_hash"]):
            raise ValueError("Invalid email or password")
        if not user["is_active"]:
            raise PermissionError("Account is deactivated. Contact Campus Admin.")

        token = create_access_token(
            {
                "sub": user["id"],
                "email": user["email"],
                "role": user["role"],
                "name": user["full_name"],
            }
        )
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": self._sanitize_user(user),
        }

    def list_users(self) -> List[Dict[str, Any]]:
        return [self._sanitize_user(u) for u in self.user_repo.find_all()]

    def update_user_rbac(
        self,
        user_id: str,
        role: Optional[Role] = None,
        is_active: Optional[bool] = None,
    ) -> Dict[str, Any]:
        updated = self.user_repo.update_role_and_status(
            user_id,
            role=role.value if role else None,
            is_active=is_active,
        )
        if not updated:
            raise ValueError("User not found")
        return self._sanitize_user(updated)

    @staticmethod
    def _sanitize_user(user: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": user["id"],
            "email": user["email"],
            "full_name": user["full_name"],
            "role": user["role"],
            "department": user["department"],
            "student_or_staff_id": user["student_or_staff_id"],
            "is_active": bool(user["is_active"]),
            "created_at": user["created_at"],
        }
