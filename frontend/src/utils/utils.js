/**
 * Convert a whole number of seconds into an MM:SS string.
 * @param {number} seconds
 * @returns {string}
 */
export function formatDuration(seconds) {
  const safeSeconds = Math.max(0, Math.floor(seconds || 0));
  const mins = Math.floor(safeSeconds / 60);
  const secs = safeSeconds % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

/**
 * Rank thresholds, loosely modeled on a "hunter rank" progression.
 * D: 0-9, C: 10-24, B: 25-49, A: 50+
 * @param {number} reps
 * @returns {'D'|'C'|'B'|'A'}
 */
export function getRank(reps) {
  if (reps >= 50) return 'A';
  if (reps >= 25) return 'B';
  if (reps >= 10) return 'C';
  return 'D';
}

/**
 * A coarse intensity label driven off rep count, used for motivational copy.
 * @param {number} reps
 * @returns {'warming-up'|'building'|'strong'|'beast-mode'}
 */
export function calculateIntensity(reps) {
  if (reps >= 40) return 'beast-mode';
  if (reps >= 20) return 'strong';
  if (reps >= 8) return 'building';
  return 'warming-up';
}

const RANK_LABELS = {
  D: 'E-Rank Hunter',
  C: 'C-Rank Hunter',
  B: 'B-Rank Hunter',
  A: 'S-Rank Hunter',
};

export function getRankLabel(reps) {
  return RANK_LABELS[getRank(reps)];
}

const MOTIVATIONAL_MESSAGES = {
  'warming-up': "Arise. The grind has only begun.",
  building: 'Momentum is building — keep pushing.',
  strong: "You're leveling up in real time.",
  'beast-mode': 'Monarch-level effort. Unreal.',
};

export function getMotivationalMessage(reps) {
  return MOTIVATIONAL_MESSAGES[calculateIntensity(reps)];
}
