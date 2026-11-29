"""RBAC User Management routes (ADMIN only)."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.schemas import AdminCreateUserRequest, UpdateUserRBACRequest, UserResponse
from src.core.security import require_roles
from src.domain.models import Role
from src.services.auth_service import AuthService

router = APIRouter(prefix="/api/users", tags=["RBAC User Management"])
auth_service = AuthService()


@router.get("/", response_model=List[UserResponse])
def list_users(_admin: dict = Depends(require_roles(Role.ADMIN))):
    """List all campus users and their assigned RBAC roles (Admin only)."""
    return auth_service.list_users()


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: AdminCreateUserRequest,
    _admin: dict = Depends(require_roles(Role.ADMIN)),
):
    """Create a user with any RBAC role: STUDENT, STAFF, HOD, or ADMIN (Admin only)."""
    try:
        return auth_service.create_user_by_admin(
            email=payload.email,
            password=payload.password,
            full_name=payload.full_name,
            role=payload.role,
            department=payload.department,
            campus_id=payload.campus_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.patch("/{user_id}/rbac", response_model=UserResponse)
def update_user_rbac(
    user_id: str,
    payload: UpdateUserRBACRequest,
    admin: dict = Depends(require_roles(Role.ADMIN)),
):
    """Update a user's RBAC role or active state (Admin only)."""
    if user_id == admin["id"] and payload.is_active is False:
        raise HTTPException(status_code=400, detail="Admin cannot deactivate their own active account")
    try:
        return auth_service.update_user_rbac(user_id, role=payload.role, is_active=payload.is_active)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
