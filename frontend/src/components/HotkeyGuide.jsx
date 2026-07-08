const HOTKEYS = [
  { key: 'P', desc: 'Pushup mode' },
  { key: 'S', desc: 'Squat mode' },
  { key: 'L', desc: 'Pullup mode' },
  { key: 'R', desc: 'Reset session' },
  { key: 'Space', desc: 'Stop / Start' },
  { key: 'Esc', desc: 'Close popup' },
  { key: '?', desc: 'Toggle this guide' },
];

export default function HotkeyGuide({ isOpen, onClose }) {
  if (!isOpen) return null;

  return (
    <div className="popup-backdrop" role="dialog" aria-modal="true" aria-label="Keyboard shortcuts">
      <div className="popup popup--hotkeys">
        <button type="button" className="popup__close" onClick={onClose} aria-label="Close (Esc)">
          ✕
        </button>
        <p className="popup__eyebrow">Hotkeys</p>
        <h2 className="popup__rank popup__rank--sm">Command Console</h2>
        <ul className="hotkey-list">
          {HOTKEYS.map((h) => (
            <li key={h.key} className="hotkey-list__item">
              <kbd>{h.key}</kbd>
              <span>{h.desc}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
