import { useCallback, useEffect, useRef, useState } from 'react';
import { io } from 'socket.io-client';

const SOCKET_URL = 'http://localhost:5000';

/**
 * Owns the Socket.IO connection to the backend and exposes live workout
 * state (frame image, rep count, stage, mode, connection status, timer)
 * plus control methods.
 */
export function useWorkout() {
  const [isConnected, setIsConnected] = useState(false);
  const [image, setImage] = useState(null);
  const [keypoints, setKeypoints] = useState([]);
  const [reps, setReps] = useState(0);
  const [stage, setStage] = useState('INIT');
  const [angle, setAngle] = useState(null);
  const [mode, setMode] = useState('pushup');
  const [isActive, setIsActive] = useState(false);
  const [duration, setDuration] = useState(0);

  const socketRef = useRef(null);
  const timerRef = useRef(null);

  const stopTimer = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  const startTimer = useCallback(() => {
    stopTimer();
    timerRef.current = setInterval(() => {
      setDuration((d) => d + 1);
    }, 1000);
  }, [stopTimer]);

  useEffect(() => {
    const socket = io(SOCKET_URL, {
      transports: ['websocket', 'polling'],
      reconnectionDelay: 500,
      reconnectionDelayMax: 2000,
    });
    socketRef.current = socket;

    socket.on('connect', () => setIsConnected(true));
    socket.on('disconnect', () => {
      setIsConnected(false);
      setIsActive(false);
      stopTimer();
    });

    socket.on('connected', (data) => {
      if (data?.mode) setMode(data.mode);
    });

    socket.on('frame', (data) => {
      setImage(data.image);
      setReps(data.reps);
      setStage(data.stage);
      setAngle(data.angle);
      setMode(data.mode);
      setKeypoints(data.keypoints || []);
    });

    socket.on('started', (data) => {
      setIsActive(true);
      if (data?.mode) setMode(data.mode);
      startTimer();
    });

    socket.on('stopped', () => {
      setIsActive(false);
      stopTimer();
    });

    socket.on('mode_changed', (data) => {
      if (data?.mode) setMode(data.mode);
      setReps(0);
      setStage('INIT');
    });

    socket.on('reset_done', () => {
      setReps(0);
      setStage('INIT');
      setDuration(0);
    });

    return () => {
      stopTimer();
      socket.disconnect();
      socketRef.current = null;
    };
  }, [startTimer, stopTimer]);

  const startSession = useCallback(() => {
    socketRef.current?.emit('start');
  }, []);

  const stopSession = useCallback(() => {
    socketRef.current?.emit('stop');
  }, []);

  const changeMode = useCallback((newMode) => {
    socketRef.current?.emit('mode', { mode: newMode });
  }, []);

  const resetSession = useCallback(() => {
    socketRef.current?.emit('reset');
  }, []);

  const finishSession = useCallback(() => {
    stopSession();
    return { reps, duration, mode };
    // Consumers (e.g. Popup) read the returned snapshot for the summary.
  }, [stopSession, reps, duration, mode]);

  const toggleSession = useCallback(() => {
    if (isActive) {
      stopSession();
    } else {
      startSession();
    }
  }, [isActive, startSession, stopSession]);

  return {
    isConnected,
    isActive,
    image,
    keypoints,
    reps,
    stage,
    angle,
    mode,
    duration,
    startSession,
    stopSession,
    toggleSession,
    changeMode,
    resetSession,
    finishSession,
  };
}
