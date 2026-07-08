import { formatDuration } from '../utils/utils';

export default function VideoCard({ image, mode, reps, stage, duration, isConnected, isActive }) {
  const stageClass =
    stage === 'UP' ? 'stage--up' : stage === 'DOWN' ? 'stage--down' : 'stage--init';

  return (
    <div className="video-card">
      <div className="video-card__frame">
        {image ? (
          <img className="video-card__img" src={image} alt="Live workout feed with pose skeleton overlay" />
        ) : (
          <div className="video-card__placeholder">
            <span className="video-card__placeholder-ring" />
            <p>{isConnected ? (isActive ? 'Waiting for video…' : 'Press Start to begin') : 'Connecting…'}</p>
          </div>
        )}

        <div className="video-card__overlay">
          <div className="video-card__pill">{mode}</div>
          <div className="video-card__pill video-card__pill--timer">{formatDuration(duration)}</div>
        </div>

        <div className="video-card__stats">
          <div className="video-card__reps">{reps}</div>
          <div className={`video-card__stage ${stageClass}`}>{stage}</div>
        </div>
      </div>
    </div>
  );
}
