export function formatCountdown(slaDeadlineIso, nowMs) {
  const diffSec = Math.max(0, Math.floor((new Date(slaDeadlineIso).getTime() - nowMs) / 1000));
  const hrs = Math.floor(diffSec / 3600);
  const mins = Math.floor((diffSec % 3600) / 60);
  const secs = diffSec % 60;
  if (hrs > 0) return `${hrs}h ${mins}m ${secs}s`;
  if (mins > 0) return `${mins}m ${secs}s`;
  return `${secs}s`;
}

export function formatTimestamp(iso) {
  if (!iso) return "-";
  return new Date(iso).toLocaleString();
}

export const AUTHORITY_STEPS = [
  { level: 1, label: "L1: STAFF" },
  { level: 2, label: "L2: HOD" },
  { level: 3, label: "L3: ADMIN" },
];

export const ROLE_LEVEL = {
  STUDENT: 0,
  STAFF: 1,
  HOD: 2,
  ADMIN: 3,
};
