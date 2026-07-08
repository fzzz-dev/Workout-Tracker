import os
os.environ["EVENTLET_NO_GREENDNS"] = "yes"

import eventlet
eventlet.monkey_patch()

import base64
import threading
import time
from queue import Queue, Full, Empty

import cv2
import eventlet
eventlet.monkey_patch()

from flask import Flask, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO

from exercise_detector import DETECTORS

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.config["SECRET_KEY"] = "workout-tracker-neon-secret"
CORS(app, resources={r"/*": {"origins": "*"}})
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

CAMERA_WIDTH = 480  
CAMERA_HEIGHT = 360
CAMERA_FPS = 20
JPEG_QUALITY = 35  # 0-100, ~50% quality keeps payloads small

frame_queue = Queue(maxsize=2)


class WorkoutSession:
    """Holds the mutable state for the single active camera/session."""

    def __init__(self):
        self.lock = threading.Lock()
        self.mode = "pushup"
        self.detector = DETECTORS[self.mode]()
        self.running = False
        self.cap = None
        self.thread = None

    def set_mode(self, mode):
        if mode not in DETECTORS:
            return False
        with self.lock:
            if self.detector:
                self.detector.close()
            self.mode = mode
            self.detector = DETECTORS[mode]()
        return True

    def reset(self):
        with self.lock:
            self.detector.reset()

    def start(self):
        with self.lock:
            if self.running:
                return
            self.cap = cv2.VideoCapture(0)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
            self.cap.set(cv2.CAP_PROP_FPS, CAMERA_FPS)
            self.running = True
            self.thread = threading.Thread(target=self._capture_loop, daemon=True)
            self.thread.start()

    def stop(self):
        with self.lock:
            self.running = False
            if self.cap is not None:
                self.cap.release()
                self.cap = None

    def _capture_loop(self):
        frame_interval = 1.0 / CAMERA_FPS
        while self.running:
            start = time.time()
            if self.cap is None or not self.cap.isOpened():
                break

            ok, frame = self.cap.read()
            if not ok:
                time.sleep(frame_interval)
                continue

            frame = cv2.flip(frame, 1)  # mirror for a natural "selfie" view

            with self.lock:
                result = self.detector.process(frame)

            ok, buffer = cv2.imencode(
                ".jpg", result["frame"], [int(cv2.IMWRITE_JPEG_QUALITY), JPEG_QUALITY]
            )
            if not ok:
                continue

            payload = {
                "image": "data:image/jpeg;base64," + base64.b64encode(buffer).decode("utf-8"),
                "reps": result["reps"],
                "stage": result["stage"],
                "angle": result["angle"],
                "mode": self.mode,
                "keypoints": result["keypoints"],
            }

            try:
                frame_queue.put_nowait(payload)
            except Full:
                try:
                    frame_queue.get_nowait()
                except Empty:
                    pass
                try:
                    frame_queue.put_nowait(payload)
                except Full:
                    pass

            elapsed = time.time() - start
            remaining = frame_interval - elapsed
            if remaining > 0:
                time.sleep(remaining)


session = WorkoutSession()


def broadcaster():
    """Background loop: drain frame_queue and emit to all clients."""
    while True:
        try:
            payload = frame_queue.get(timeout=1.0)
        except Empty:
            socketio.sleep(0.05)
            continue
        socketio.emit("frame", payload)
        socketio.sleep(0.001)


# ---------------------------------------------------------------------------
# REST routes
# ---------------------------------------------------------------------------

@app.route("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/api/stats")
def stats():
    with session.lock:
        return jsonify(session.detector.export_session())


# ---------------------------------------------------------------------------
# WebSocket events
# ---------------------------------------------------------------------------

@socketio.on("connect")
def on_connect():
    socketio.emit("connected", {"mode": session.mode})


@socketio.on("disconnect")
def on_disconnect():
    pass  # camera keeps running for other clients / next reconnect


@socketio.on("start")
def on_start(data=None):
    session.start()
    socketio.emit("started", {"mode": session.mode})


@socketio.on("stop")
def on_stop(data=None):
    session.stop()
    socketio.emit("stopped", {})


@socketio.on("mode")
def on_mode(data):
    mode = (data or {}).get("mode")
    if session.set_mode(mode):
        socketio.emit("mode_changed", {"mode": mode})


@socketio.on("reset")
def on_reset(data=None):
    session.reset()
    socketio.emit("reset_done", {})


if __name__ == "__main__":
    socketio.start_background_task(broadcaster)
    socketio.run(app, host="0.0.0.0", port=5000)
