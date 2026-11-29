"""FastAPI application entry point with CORS, static uploads, and background SLA watcher."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.api.routes import auth, issues, users
from src.core.database import UPLOADS_DIR, init_db
from src.services.issue_service import IssueService


async def _sla_escalation_watcher() -> None:
    """Background loop checking overdue issues every 5 seconds off the event loop."""
    service = IssueService()
    while True:
        try:
            await asyncio.to_thread(service.check_and_escalate_overdue_issues)
        except Exception:
            pass
        await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    watcher_task = asyncio.create_task(_sla_escalation_watcher())
    try:
        yield
    finally:
        watcher_task.cancel()
        try:
            await watcher_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Smart Campus Connect - RBAC Issue Resolution API",
    description="Role-Based Access Control (RBAC) Campus Issue Tracker with Priority SLA Auto-Escalation & Student Verification",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(issues.router)


@app.get("/")
def root():
    return {
        "name": "Smart Campus Connect RBAC Clone",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
