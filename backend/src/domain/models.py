"""Domain models and enumerations."""

from enum import Enum


class Role(str, Enum):
    STUDENT = "STUDENT"
    STAFF = "STAFF"      # Level 1 Authority (Maintenance / Warden / Lab Staff)
    HOD = "HOD"          # Level 2 Higher Authority (Department / Facility Head)
    ADMIN = "ADMIN"      # Level 3 Top Authority (Dean / Campus Admin)


class Priority(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class IssueStatus(str, Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"      # Marked solved by authority; awaiting student verification
    REOPENED = "REOPENED"      # Rejected by student; history preserved for re-action
    CLOSED = "CLOSED"          # Verified solved by student


# Priority -> default SLA resolution window in minutes
PRIORITY_SLA_MINUTES = {
    Priority.CRITICAL: 120,   # 2 hours
    Priority.HIGH: 360,       # 6 hours
    Priority.MEDIUM: 1440,    # 24 hours
    Priority.LOW: 2880,       # 48 hours
}

# Authority level -> responsible RBAC role
AUTHORITY_LEVEL_ROLE = {
    1: Role.STAFF,
    2: Role.HOD,
    3: Role.ADMIN,
}

ROLE_AUTHORITY_LEVEL = {
    Role.STAFF: 1,
    Role.HOD: 2,
    Role.ADMIN: 3,
}
