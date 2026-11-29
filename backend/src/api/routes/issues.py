"""Campus Issue routes: reporting with photo upload, SLA escalation, authority action, and verification."""

import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status

from src.api.schemas import (
    AuthorityActionRequest,
    DashboardStatsResponse,
    IssueDetailResponse,
    IssueResponse,
    SLAPolicyResponse,
    StudentVerifyRequest,
)
from src.core.database import UPLOADS_DIR
from src.core.security import get_current_user, require_roles
from src.domain.models import PRIORITY_SLA_MINUTES, Priority, Role
from src.services.issue_service import IssueService

router = APIRouter(prefix="/api/issues", tags=["Campus Issues"])
issue_service = IssueService()

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg"}


@router.get("/sla-policies", response_model=List[SLAPolicyResponse])
def get_sla_policies():
    """Return priority-to-time-limit (SLA) policy mapping."""
    labels = {
        Priority.CRITICAL: "2 Hours (Urgent Safety / Outage)",
        Priority.HIGH: "6 Hours (Major Facility Disruption)",
        Priority.MEDIUM: "24 Hours (Standard Maintenance)",
        Priority.LOW: "48 Hours (Minor Request)",
    }
    return [
        SLAPolicyResponse(priority=p, sla_minutes=mins, label=labels[p])
        for p, mins in PRIORITY_SLA_MINUTES.items()
    ]


@router.get("/stats", response_model=DashboardStatsResponse)
def get_stats(current_user: dict = Depends(get_current_user)):
    """Get role-scoped summary metrics."""
    return issue_service.get_dashboard_stats(current_user)


@router.get("/", response_model=List[IssueResponse])
def list_issues(
    scope: str = Query(default="role", pattern="^(role|campus)$"),
    current_user: dict = Depends(get_current_user),
):
    """List issues filtered by the caller's RBAC role (automatically runs SLA check)."""
    return issue_service.list_issues(current_user, scope=scope)


@router.post("/", response_model=IssueDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_issue(
    title: str = Form(..., min_length=3),
    description: str = Form(..., min_length=5),
    category: str = Form(...),
    location: str = Form(...),
    priority: Priority = Form(...),
    custom_sla_minutes: Optional[int] = Form(default=None),
    image: Optional[UploadFile] = File(default=None),
    current_user: dict = Depends(require_roles(Role.STUDENT)),
):
    """Student reports a campus issue with photo evidence and priority SLA timer."""
    if custom_sla_minutes is not None and (custom_sla_minutes < 1 or custom_sla_minutes > 10080):
        raise HTTPException(status_code=400, detail="custom_sla_minutes must be between 1 and 10080")

    image_url: Optional[str] = None
    if image and image.filename:
        ext = Path(image.filename).suffix.lower()
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported image format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_IMAGE_EXTENSIONS))}",
            )
        UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
        filename = f"issue_{uuid.uuid4().hex[:12]}{ext}"
        dest = UPLOADS_DIR / filename
        max_bytes = 5 * 1024 * 1024
        total_bytes = 0
        try:
            with dest.open("wb") as buffer:
                while chunk := await image.read(64 * 1024):
                    total_bytes += len(chunk)
                    if total_bytes > max_bytes:
                        raise HTTPException(status_code=400, detail="Image size exceeds 5 MB limit")
                    buffer.write(chunk)
        except HTTPException:
            dest.unlink(missing_ok=True)
            raise
        image_url = f"/uploads/{filename}"

    created = issue_service.create_issue(
        title=title,
        description=description,
        category=category,
        location=location,
        priority=priority,
        reporter=current_user,
        image_url=image_url,
        custom_sla_minutes=custom_sla_minutes,
    )
    return issue_service.get_issue_detail(created["id"], current_user, skip_escalation=True)


@router.get("/{issue_id}", response_model=IssueDetailResponse)
def get_issue_detail(issue_id: str, current_user: dict = Depends(get_current_user)):
    """Fetch issue details and complete chronological history."""
    try:
        return issue_service.get_issue_detail(issue_id, current_user)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.patch("/{issue_id}/action", response_model=IssueDetailResponse)
def perform_authority_action(
    issue_id: str,
    payload: AuthorityActionRequest,
    current_user: dict = Depends(require_roles(Role.STAFF, Role.HOD, Role.ADMIN)),
):
    """Authority (STAFF / HOD / ADMIN) starts work or marks an issue solved."""
    try:
        return issue_service.perform_authority_action(
            issue_id=issue_id,
            action=payload.action,
            comment=payload.comment,
            actor=current_user,
        )
    except ValueError as exc:
        code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=code, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.post("/{issue_id}/verify", response_model=IssueDetailResponse)
def verify_issue_resolution(
    issue_id: str,
    payload: StudentVerifyRequest,
    current_user: dict = Depends(require_roles(Role.STUDENT)),
):
    """Reporting student verifies if the issue is truly solved or reopens its history."""
    try:
        return issue_service.verify_resolution(
            issue_id=issue_id,
            verified=payload.verified,
            comment=payload.comment,
            student=current_user,
        )
    except ValueError as exc:
        code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=code, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.post("/{issue_id}/simulate-timeout", response_model=IssueDetailResponse)
def simulate_sla_timeout(
    issue_id: str,
    current_user: dict = Depends(require_roles(Role.ADMIN)),
):
    """Admin demo action: immediately expire SLA deadline to trigger automatic escalation."""
    try:
        return issue_service.simulate_sla_expiry(issue_id, current_user)
    except ValueError as exc:
        code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=code, detail=str(exc))


@router.post("/check-escalations")
def trigger_escalation_check(
    _current_user: dict = Depends(require_roles(Role.STAFF, Role.HOD, Role.ADMIN)),
):
    """Manually trigger the SLA escalation sweep."""
    escalated = issue_service.check_and_escalate_overdue_issues(force=True)
    return {"escalated_count": len(escalated), "escalated_issue_ids": escalated}
