const MODES = [
  { id: 'pushup', label: 'Pushup', key: 'P' },
  { id: 'squat', label: 'Squat', key: 'S' },
  { id: 'pullup', label: 'Pullup', key: 'L' },
];

export default function Controls({
  mode,
  isActive,
  isConnected,
  onChangeMode,
  onToggleSession,
  onReset,
  onFinish,
}) {
  return (
    <div className="controls">
      <div className="controls__modes" role="group" aria-label="Exercise mode">
        {MODES.map((m) => (
          <button
            key={m.id}
            type="button"
            className={`mode-btn ${mode === m.id ? 'is-active' : ''}`}
            onClick={() => onChangeMode(m.id)}
            aria-pressed={mode === m.id}
          >
            {m.label}
            <span className="mode-btn__key">{m.key}</span>
          </button>
        ))}
      </div>

      <div className="controls__actions">
        <button
          type="button"
          className={`action-btn ${isActive ? 'action-btn--stop' : 'action-btn--start'}`}
          onClick={onToggleSession}
          disabled={!isConnected}
        >
          {isActive ? 'Stop' : 'Start'} <span className="mode-btn__key">Space</span>
        </button>
        <button type="button" className="action-btn action-btn--ghost" onClick={onReset}>
          Reset <span className="mode-btn__key">R</span>
        </button>
        <button
          type="button"
          className="action-btn action-btn--gold"
          onClick={onFinish}
          disabled={!isActive}
        >
          Finish Session
        </button>
      </div>
    </div>
  );
}
