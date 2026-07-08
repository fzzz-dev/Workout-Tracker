export default function Header({ isConnected }) {
  return (
    <header className="header">
      <div className="header__brand">
        <span className="header__glyph">⯃</span>
        <div>
          <h1 className="header__title">ARISE</h1>
          <p className="header__subtitle">Workout Tracker</p>
        </div>
      </div>
      <div className={`header__status ${isConnected ? 'is-online' : 'is-offline'}`}>
        <span className="header__status-dot" />
        {isConnected ? 'System Online' : 'Connecting…'}
      </div>
    </header>
  );
}
