"""Authentication routes: student registration, login, and current profile."""

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.schemas import AuthResponse, LoginRequest, StudentRegisterRequest, UserResponse
from src.core.security import get_current_user
from src.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
auth_service = AuthService()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_student(payload: StudentRegisterRequest):
    """Self-registration always provisions a STUDENT role (RBAC least-privilege)."""
    try:
        return auth_service.register_student(
            email=payload.email,
            password=payload.password,
            full_name=payload.full_name,
            department=payload.department,
            student_id=payload.student_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest):
    """Authenticate and return JWT Bearer token + RBAC user profile."""
    try:
        return auth_service.login(payload.email, payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.get("/me", response_model=UserResponse)
def get_me(current_user: dict = Depends(get_current_user)):
    """Return the authenticated user's profile and active role."""
    with_created = auth_service.user_repo.find_by_id(current_user["id"])
    return auth_service._sanitize_user(with_created)
