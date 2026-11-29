"""Pydantic schemas for RBAC authentication, users, issues, and history."""

import re
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator

from src.domain.models import Priority, Role

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class StudentRegisterRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=6)
    full_name: str = Field(..., min_length=2)
    department: str = Field(..., min_length=2)
    student_id: str = Field(..., min_length=2)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        val = v.strip().lower()
        if not EMAIL_RE.match(val):
            raise ValueError("Invalid email address")
        return val


class AdminCreateUserRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=6)
    full_name: str = Field(..., min_length=2)
    role: Role
    department: str = Field(..., min_length=2)
    campus_id: str = Field(..., min_length=2)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        val = v.strip().lower()
        if not EMAIL_RE.match(val):
            raise ValueError("Invalid email address")
        return val


class LoginRequest(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    department: str
    student_or_staff_id: str
    is_active: bool
    created_at: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


class UpdateUserRBACRequest(BaseModel):
    role: Optional[Role] = None
    is_active: Optional[bool] = None


class AuthorityActionRequest(BaseModel):
    action: str = Field(..., pattern="^(START_WORK|RESOLVE)$")
    comment: str = ""


class StudentVerifyRequest(BaseModel):
    verified: bool
    comment: str = ""


class IssueHistoryItem(BaseModel):
    id: int
    issue_id: str
    actor_id: str
    actor_name: str
    actor_role: str
    action: str
    from_status: Optional[str] = None
    to_status: Optional[str] = None
    from_authority: Optional[int] = None
    to_authority: Optional[int] = None
    comment: str
    created_at: str


class IssueResponse(BaseModel):
    id: str
    title: str
    description: str
    category: str
    location: str
    priority: str
    sla_minutes: int
    status: str
    authority_level: int
    assigned_role: str
    image_url: Optional[str] = None
    resolution_note: Optional[str] = None
    reporter_id: str
    reporter_name: str
    reporter_email: str
    reporter_campus_id: str
    assigned_to_id: Optional[str] = None
    assigned_to_name: Optional[str] = None
    reopen_count: int
    escalation_count: int
    sla_breached_top: bool
    seconds_remaining: int
    created_at: str
    updated_at: str
    sla_deadline: str
    resolved_at: Optional[str] = None
    closed_at: Optional[str] = None


class IssueDetailResponse(IssueResponse):
    history: List[IssueHistoryItem] = []


class DashboardStatsResponse(BaseModel):
    total: int
    open: int
    awaiting_verification: int
    escalated: int
    reopened: int
    closed: int


class SLAPolicyResponse(BaseModel):
    priority: Priority
    sla_minutes: int
    label: str
