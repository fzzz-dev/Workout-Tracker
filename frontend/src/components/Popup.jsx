import { formatDuration, getRankLabel, getMotivationalMessage } from '../utils/utils';

export default function Popup({ summary, onClose }) {
  if (!summary) return null;

  const { reps, duration, mode } = summary;

  return (
    <div className="popup-backdrop" role="dialog" aria-modal="true" aria-label="Session summary">
      <div className="popup">
        <button type="button" className="popup__close" onClick={onClose} aria-label="Close (Esc)">
          ✕
        </button>
        <p className="popup__eyebrow">Session Complete</p>
        <h2 className="popup__rank">{getRankLabel(reps)}</h2>

        <div className="popup__grid">
          <div>
            <span className="popup__stat-value">{reps}</span>
            <span className="popup__stat-label">Reps ({mode})</span>
          </div>
          <div>
            <span className="popup__stat-value">{formatDuration(duration)}</span>
            <span className="popup__stat-label">Duration</span>
          </div>
        </div>

        <p className="popup__message">{getMotivationalMessage(reps)}</p>

        <button type="button" className="action-btn action-btn--gold popup__done" onClick={onClose}>
          Done
        </button>
      </div>
    </div>
  );
}
