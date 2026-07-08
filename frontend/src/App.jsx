import { useEffect, useState, useCallback } from 'react';
import Header from './components/Header';
import Footer from './components/Footer';
import Controls from './components/Controls';
import VideoCard from './components/VideoCard';
import Popup from './components/Popup';
import HotkeyGuide from './components/HotkeyGuide';
import { useWorkout } from './hooks/useWorkout';
import { getMotivationalMessage } from './utils/utils';
import './App.css';

const MODE_KEYS = { p: 'pushup', s: 'squat', l: 'pullup' };

export default function App() {
  const {
    isConnected,
    isActive,
    image,
    reps,
    stage,
    mode,
    duration,
    toggleSession,
    changeMode,
    resetSession,
    finishSession,
  } = useWorkout();

  const [summary, setSummary] = useState(null);
  const [hotkeysOpen, setHotkeysOpen] = useState(false);

  const handleFinish = useCallback(() => {
    const snapshot = finishSession();
    setSummary(snapshot);
  }, [finishSession]);

  const handleCloseSummary = useCallback(() => setSummary(null), []);

  useEffect(() => {
    function onKeyDown(e) {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;

      const key = e.key.toLowerCase();

      if (key === 'escape') {
        if (summary) setSummary(null);
        else if (hotkeysOpen) setHotkeysOpen(false);
        return;
      }

      if (key === '?') {
        setHotkeysOpen((v) => !v);
        return;
      }

      if (summary || hotkeysOpen) return; // don't act on other keys while a modal is open

      if (key === ' ') {
        e.preventDefault();
        toggleSession();
      } else if (key === 'r') {
        resetSession();
      } else if (MODE_KEYS[key]) {
        changeMode(MODE_KEYS[key]);
      }
    }

    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [summary, hotkeysOpen, toggleSession, resetSession, changeMode]);

  return (
    <div className="app">
      <div className="app__glow app__glow--tl" />
      <div className="app__glow app__glow--br" />

      <Header isConnected={isConnected} />

      <main className="app__main">
        <VideoCard
          image={image}
          mode={mode}
          reps={reps}
          stage={stage}
          duration={duration}
          isConnected={isConnected}
          isActive={isActive}
        />

        <Controls
          mode={mode}
          isActive={isActive}
          isConnected={isConnected}
          onChangeMode={changeMode}
          onToggleSession={toggleSession}
          onReset={resetSession}
          onFinish={handleFinish}
        />

        {isActive && (
          <p className="app__motivation" aria-live="polite">
            {getMotivationalMessage(reps)}
          </p>
        )}
      </main>

      <Footer />

      <Popup summary={summary} onClose={handleCloseSummary} />
      <HotkeyGuide isOpen={hotkeysOpen} onClose={() => setHotkeysOpen(false)} />
    </div>
  );
}
