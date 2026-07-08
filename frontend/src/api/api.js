const API_BASE = 'http://localhost:5000';

/**
 * Fetch current session stats (reps, duration, timestamps) from the backend.
 * @returns {Promise<{exercise: string, reps: number, duration_seconds: number, rep_timestamps: number[]}>}
 */
export async function fetchStats() {
  const res = await fetch(`${API_BASE}/api/stats`);
  if (!res.ok) {
    throw new Error(`Failed to fetch stats: ${res.status}`);
  }
  return res.json();
}

/**
 * Basic liveness check against the backend.
 * @returns {Promise<boolean>}
 */
export async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE}/api/health`);
    return res.ok;
  } catch {
    return false;
  }
}
