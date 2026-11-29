# Smart Campus Connect — RBAC Campus Issue & Escalation Clone

An RBAC (Role-Based Access Control) clone and evolution of **Smart Campus Connect**, focused on smooth, end-to-end **Campus Issue Reporting, Priority SLA Auto-Escalation, and Student Verification**.

## Required Tech Stack

- **Backend:** Python 3.11+ / 3.13+, FastAPI, Uvicorn, Pydantic, `python-multipart`
- **Database & Storage:** SQLite (`backend/campus_connect.db`, auto-initialized) + Local image storage (`backend/uploads/`)
- **Auth & RBAC:** PBKDF2-HMAC-SHA256 password hashing + HS256 JWT Bearer tokens + FastAPI `require_roles(...)` guards
- **Frontend:** React.js 18, Vite, HTML5, CSS3, JavaScript (ES Modules)

## RBAC Roles & Workflow

| Role | Authority Level | Permissions |
|---|---|---|
| `STUDENT` | Reporter & Verifier | Report campus issues with photo evidence, description & priority SLA; verify `RESOLVED` issues (`Confirm Closed` or `Reopen History`) |
| `STAFF` | Level 1 Authority | View Level 1 issues, start work (`IN_PROGRESS`), and mark `RESOLVED` with resolution notes before SLA expires |
| `HOD` | Level 2 Higher Authority | Receives issues auto-escalated when `STAFF` misses the SLA time limit; can take action & resolve |
| `ADMIN` | Level 3 Top Authority | Receives issues auto-escalated from `HOD`; full oversight, RBAC user/role provisioning, and SLA timeout simulation |

### Smooth Issue Lifecycle

1. **Report (`OPEN`)**: Student uploads a photo, description, location, category, and priority (`CRITICAL` 2h, `HIGH` 6h, `MEDIUM` 24h, `LOW` 48h — or a custom SLA in minutes for quick demos).
2. **Auto-Escalation (`L1 STAFF -> L2 HOD -> L3 ADMIN`)**: A background watcher (and on-read sweep) checks SLA deadlines. If unresolved within the time limit, the issue automatically redirects to the next higher authority and logs the escalation in `issue_history`. Lower-level authorities are locked out via RBAC once escalated.
3. **Authority Resolution (`RESOLVED`)**: The active authority marks the issue solved with a resolution note.
4. **Student Verification (`CLOSED` or `REOPENED`)**: The reporting student verifies whether the problem is actually fixed:
   - **Confirmed Solved** &rarr; `CLOSED`
   - **Not Solved** &rarr; `REOPENED` with the complete previous history preserved and a fresh SLA timer for re-action.

## Demo Accounts (Seeded Automatically)

All demo accounts use password **`password123`** (or click the 1-click Demo buttons on the login screen):

| Role | Authority Level | Email ID | Password | Campus ID |
|---|---|---|---|---|
| `STUDENT` | Reporter & Verifier | `student@campus.edu` | `password123` | `STU-2026-001` |
| `STAFF` | Level 1 Authority | `staff@campus.edu` | `password123` | `STF-101` |
| `HOD` | Level 2 Higher Authority | `hod@campus.edu` | `password123` | `HOD-201` |
| `ADMIN` | Level 3 Top Authority | `admin@campus.edu` | `password123` | `ADM-001` |

## Running Locally

### Option 1: Two Terminals (Recommended)

```powershell
# Terminal 1 — Backend (FastAPI)
cd c:\Users\param\Downloads\Campusox\backend
.\.venv\Scripts\python.exe run.py

# Terminal 2 — Frontend (React + Vite)
cd c:\Users\param\Downloads\Campusox\frontend
npm.cmd run dev
```

### Option 2: Unified Launcher

```powershell
powershell -ExecutionPolicy Bypass -File c:\Users\param\Downloads\Campusox\start-dev.ps1
```

- Frontend runs at `http://localhost:5173` (proxies `/api` and `/uploads` to `http://127.0.0.1:8000`).
- API & Swagger docs run at `http://127.0.0.1:8000/docs`.
