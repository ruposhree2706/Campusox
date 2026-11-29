"""SQLite database setup, schema creation, and demo seed data."""

import hashlib
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "campus_connect.db"
UPLOADS_DIR = BASE_DIR / "uploads"


def get_connection() -> sqlite3.Connection:
    """Return a SQLite connection configured with WAL mode, Row factory, and foreign keys."""
    conn = sqlite3.connect(str(DB_PATH), timeout=10.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _hash_seed_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"{salt}${dk.hex()}"


def _ensure_sample_images() -> None:
    """Create lightweight SVG sample photos in uploads/ for seeded issues."""
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    samples = {
        "sample_projector.svg": (
            '<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360">'
            '<rect width="640" height="360" fill="#1e293b"/>'
            '<rect x="170" y="95" width="300" height="140" rx="14" fill="#334155" stroke="#64748b" stroke-width="4"/>'
            '<circle cx="245" cy="165" r="38" fill="#0f172a" stroke="#38bdf8" stroke-width="5"/>'
            '<circle cx="245" cy="165" r="16" fill="#ef4444"/>'
            '<rect x="315" y="135" width="120" height="18" rx="4" fill="#475569"/>'
            '<rect x="315" y="165" width="90" height="12" rx="4" fill="#475569"/>'
            '<text x="320" y="290" text-anchor="middle" fill="#f8fafc" font-family="Arial, sans-serif" font-size="20" font-weight="bold">Lab 304 Projector - No HDMI Signal</text>'
            '<text x="320" y="320" text-anchor="middle" fill="#94a3b8" font-family="Arial, sans-serif" font-size="14">Uploaded Student Evidence Photo</text>'
            '</svg>'
        ),
        "sample_water_leak.svg": (
            '<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360">'
            '<rect width="640" height="360" fill="#0f172a"/>'
            '<rect x="80" y="70" width="480" height="28" rx="6" fill="#64748b"/>'
            '<rect x="290" y="98" width="60" height="40" fill="#475569"/>'
            '<path d="M320 145 C300 185 292 205 320 225 C348 205 340 185 320 145 Z" fill="#38bdf8"/>'
            '<ellipse cx="320" cy="260" rx="120" ry="18" fill="#0284c7" opacity="0.65"/>'
            '<text x="320" y="310" text-anchor="middle" fill="#f8fafc" font-family="Arial, sans-serif" font-size="20" font-weight="bold">Hostel Block B - Water Pipe Leakage</text>'
            '<text x="320" y="336" text-anchor="middle" fill="#94a3b8" font-family="Arial, sans-serif" font-size="14">Uploaded Student Evidence Photo</text>'
            '</svg>'
        ),
        "sample_wifi.svg": (
            '<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360">'
            '<rect width="640" height="360" fill="#172554"/>'
            '<path d="M210 155 Q320 75 430 155" fill="none" stroke="#f59e0b" stroke-width="10" stroke-linecap="round"/>'
            '<path d="M250 185 Q320 130 390 185" fill="none" stroke="#f59e0b" stroke-width="10" stroke-linecap="round"/>'
            '<circle cx="320" cy="215" r="14" fill="#ef4444"/>'
            '<line x1="250" y1="115" x2="390" y2="235" stroke="#ef4444" stroke-width="10" stroke-linecap="round"/>'
            '<text x="320" y="295" text-anchor="middle" fill="#f8fafc" font-family="Arial, sans-serif" font-size="20" font-weight="bold">Library 2nd Floor - Wi-Fi Router Down</text>'
            '<text x="320" y="325" text-anchor="middle" fill="#94a3b8" font-family="Arial, sans-serif" font-size="14">Uploaded Student Evidence Photo</text>'
            '</svg>'
        ),
    }
    for name, content in samples.items():
        path = UPLOADS_DIR / name
        if not path.exists():
            path.write_text(content, encoding="utf-8")


def init_db() -> None:
    """Create tables if missing and seed initial RBAC users + sample issues."""
    _ensure_sample_images()
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('STUDENT', 'STAFF', 'HOD', 'ADMIN')),
                department TEXT NOT NULL,
                student_or_staff_id TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS issues (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                location TEXT NOT NULL,
                priority TEXT NOT NULL CHECK(priority IN ('CRITICAL', 'HIGH', 'MEDIUM', 'LOW')),
                sla_minutes INTEGER NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('OPEN', 'IN_PROGRESS', 'RESOLVED', 'REOPENED', 'CLOSED')),
                authority_level INTEGER NOT NULL DEFAULT 1,
                assigned_role TEXT NOT NULL CHECK(assigned_role IN ('STAFF', 'HOD', 'ADMIN')),
                image_url TEXT,
                resolution_note TEXT,
                reporter_id TEXT NOT NULL,
                assigned_to_id TEXT,
                reopen_count INTEGER NOT NULL DEFAULT 0,
                escalation_count INTEGER NOT NULL DEFAULT 0,
                sla_breached_top INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                sla_deadline TEXT NOT NULL,
                resolved_at TEXT,
                closed_at TEXT,
                FOREIGN KEY (reporter_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS issue_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                issue_id TEXT NOT NULL,
                actor_id TEXT NOT NULL,
                actor_name TEXT NOT NULL,
                actor_role TEXT NOT NULL,
                action TEXT NOT NULL,
                from_status TEXT,
                to_status TEXT,
                from_authority INTEGER,
                to_authority INTEGER,
                comment TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (issue_id) REFERENCES issues(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_issues_status_deadline ON issues(status, sla_deadline);
            CREATE INDEX IF NOT EXISTS idx_issues_reporter ON issues(reporter_id);
            CREATE INDEX IF NOT EXISTS idx_issues_authority ON issues(authority_level, assigned_to_id);
            CREATE INDEX IF NOT EXISTS idx_history_issue_created ON issue_history(issue_id, created_at);
            """
        )
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")

        user_count = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()["cnt"]
        if user_count == 0:
            now = datetime.now(timezone.utc)
            now_iso = now.isoformat()
            pw_hash = _hash_seed_password("password123")

            seed_users = [
                ("usr_student_1", "student@campus.edu", pw_hash, "Aarav Sharma", "STUDENT", "Computer Science", "STU-2026-001", 1, now_iso),
                ("usr_staff_1", "staff@campus.edu", pw_hash, "Priya Nair", "STAFF", "Campus Maintenance", "STF-101", 1, now_iso),
                ("usr_hod_1", "hod@campus.edu", pw_hash, "Dr. Vikram Mehta", "HOD", "Facility & Engineering", "HOD-201", 1, now_iso),
                ("usr_admin_1", "admin@campus.edu", pw_hash, "Dean Meera Rao", "ADMIN", "Campus Administration", "ADM-001", 1, now_iso),
            ]
            conn.executemany(
                """
                INSERT INTO users (id, email, password_hash, full_name, role, department, student_or_staff_id, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                seed_users,
            )

            # Sample Issue 1: Critical Open at Level 1 (STAFF)
            iss1_created = (now - timedelta(minutes=25)).isoformat()
            iss1_deadline = (now + timedelta(minutes=95)).isoformat()
            # Sample Issue 2: Resolved by STAFF -> waiting for Student verification
            iss2_created = (now - timedelta(hours=3)).isoformat()
            iss2_deadline = (now + timedelta(hours=3)).isoformat()
            iss2_resolved = (now - timedelta(minutes=12)).isoformat()
            # Sample Issue 3: Escalated from Level 1 STAFF to Level 2 HOD
            iss3_created = (now - timedelta(hours=5)).isoformat()
            iss3_deadline = (now + timedelta(hours=4)).isoformat()

            seed_issues = [
                (
                    "ISS-1001",
                    "Main Water Pipe Leak Near Hostel Corridor",
                    "Water is leaking continuously from the ceiling joint outside Room B-204, making the corridor slippery and hazardous.",
                    "Plumbing & Water",
                    "Hostel Block B - 2nd Floor",
                    "CRITICAL",
                    120,
                    "OPEN",
                    1,
                    "STAFF",
                    "/uploads/sample_water_leak.svg",
                    None,
                    "usr_student_1",
                    "usr_staff_1",
                    0,
                    0,
                    0,
                    iss1_created,
                    iss1_created,
                    iss1_deadline,
                    None,
                    None,
                ),
                (
                    "ISS-1002",
                    "Lab 304 Smart Projector Showing No Signal",
                    "Projector turns on but refuses HDMI and USB-C input during afternoon lectures.",
                    "IT & Classroom Tech",
                    "Academic Block - Lab 304",
                    "HIGH",
                    360,
                    "RESOLVED",
                    1,
                    "STAFF",
                    "/uploads/sample_projector.svg",
                    "Replaced faulty HDMI wall coupler and tested display output with laptop.",
                    "usr_student_1",
                    "usr_staff_1",
                    0,
                    0,
                    0,
                    iss2_created,
                    iss2_resolved,
                    iss2_deadline,
                    iss2_resolved,
                    None,
                ),
                (
                    "ISS-1003",
                    "Central Library 2nd Floor Wi-Fi Access Point Offline",
                    "Students cannot connect to campus Wi-Fi in the silent study wing; router LED is blinking red.",
                    "Network & Wi-Fi",
                    "Central Library - 2nd Floor",
                    "HIGH",
                    360,
                    "IN_PROGRESS",
                    2,
                    "HOD",
                    "/uploads/sample_wifi.svg",
                    None,
                    "usr_student_1",
                    "usr_hod_1",
                    0,
                    1,
                    0,
                    iss3_created,
                    (now - timedelta(minutes=40)).isoformat(),
                    iss3_deadline,
                    None,
                    None,
                ),
            ]
            conn.executemany(
                """
                INSERT INTO issues (
                    id, title, description, category, location, priority, sla_minutes, status,
                    authority_level, assigned_role, image_url, resolution_note, reporter_id,
                    assigned_to_id, reopen_count, escalation_count, sla_breached_top,
                    created_at, updated_at, sla_deadline, resolved_at, closed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                seed_issues,
            )

            seed_history = [
                ("ISS-1001", "usr_student_1", "Aarav Sharma", "STUDENT", "CREATED", None, "OPEN", None, 1, "Issue reported with photo evidence. Assigned to Level 1 (STAFF) with 120m SLA.", iss1_created),
                ("ISS-1002", "usr_student_1", "Aarav Sharma", "STUDENT", "CREATED", None, "OPEN", None, 1, "Issue reported with photo evidence. Assigned to Level 1 (STAFF) with 360m SLA.", iss2_created),
                ("ISS-1002", "usr_staff_1", "Priya Nair", "STAFF", "STATUS_UPDATED", "OPEN", "IN_PROGRESS", 1, 1, "Inspecting projector cabling in Lab 304.", (now - timedelta(hours=2)).isoformat()),
                ("ISS-1002", "usr_staff_1", "Priya Nair", "STAFF", "RESOLVED", "IN_PROGRESS", "RESOLVED", 1, 1, "Replaced faulty HDMI wall coupler and tested display output with laptop.", iss2_resolved),
                ("ISS-1003", "usr_student_1", "Aarav Sharma", "STUDENT", "CREATED", None, "OPEN", None, 1, "Issue reported with photo evidence. Assigned to Level 1 (STAFF) with 360m SLA.", iss3_created),
                ("ISS-1003", "SYSTEM", "SLA Escalation Engine", "ADMIN", "ESCALATED", "OPEN", "OPEN", 1, 2, "SLA time limit expired at Level 1 (STAFF). Auto-redirected to Level 2 Higher Authority (HOD).", (now - timedelta(minutes=45)).isoformat()),
                ("ISS-1003", "usr_hod_1", "Dr. Vikram Mehta", "HOD", "STATUS_UPDATED", "OPEN", "IN_PROGRESS", 2, 2, "Escalated ticket picked up by Facility Head; coordinating network switch replacement.", (now - timedelta(minutes=40)).isoformat()),
            ]
            conn.executemany(
                """
                INSERT INTO issue_history (
                    issue_id, actor_id, actor_name, actor_role, action,
                    from_status, to_status, from_authority, to_authority, comment, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                seed_history,
            )
            conn.commit()
