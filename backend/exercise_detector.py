"""
exercise_detector.py

Pose-based exercise detection using MediaPipe.

Contains:
    - BaseExerciseDetector: shared pose pipeline, angle math, rep/stage
      state machine, HUD drawing, session export.
    - PushupDetector, SquatDetector, PullupDetector: exercise-specific
      landmark selections and thresholds.

Theme: "Solo Leveling" neon HUD colors (BGR, since OpenCV draws in BGR).
"""

import time
import math
from collections import deque

import cv2
import numpy as np
import mediapipe as mp


# ---------------------------------------------------------------------------
# Solo Leveling neon palette (BGR for cv2.*, since OpenCV expects BGR order)
# ---------------------------------------------------------------------------
COLOR_CYAN = (204, 255, 0)      # #00ffcc primary glow
COLOR_ORANGE = (0, 102, 255)    # #ff6600 secondary glow
COLOR_GOLD = (0, 204, 255)      # #ffcc00 accent
COLOR_WHITE = (255, 255, 255)
COLOR_GREEN = (102, 204, 0)     # #00cc66 success
COLOR_RED = (68, 68, 255)       # #ff4444 danger
COLOR_BG = (26, 26, 15)         # #0f0f1a-ish panel background (BGR)

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils


def calculate_angle(a, b, c):
    """
    Calculate the angle (in degrees) at point b, formed by points a-b-c.

    a, b, c: iterable of (x, y) in normalized or pixel coordinates.
    Returns a float in the range [0, 180].
    """
    a = np.array(a, dtype=np.float64)
    b = np.array(b, dtype=np.float64)
    c = np.array(c, dtype=np.float64)

    ba = a - b
    bc = c - b

    denom = (np.linalg.norm(ba) * np.linalg.norm(bc))
    if denom == 0:
        return 0.0

    cosine_angle = np.dot(ba, bc) / denom
    cosine_angle = np.clip(cosine_angle, -1.0, 1.0)
    angle = np.degrees(np.arccos(cosine_angle))
    return float(angle)


class BaseExerciseDetector:
    """
    Shared pipeline for a single exercise type:
        1. Run MediaPipe Pose on a BGR frame.
        2. Extract the joint triplets this exercise cares about.
        3. Compute left/right angles, smooth them with a short history.
        4. Run a stage (UP/DOWN) state machine with stability-frame and
           minimum-rep-time debouncing to count reps.
        5. Draw a HUD overlay (skeleton + neon panel) on the frame.
    """

    # Number of consecutive frames a stage must persist before it "sticks"
    STABILITY_FRAMES = 2
    # Minimum seconds between two counted reps (prevents double counting)
    MIN_REP_TIME = 1.0
    # How many recent angle samples to keep for smoothing
    ANGLE_HISTORY_LEN = 8

    # Subclasses must set these
    UP_THRESHOLD = None
    DOWN_THRESHOLD = None
    EXERCISE_NAME = "generic"

    def __init__(self):
        self.pose = mp_pose.Pose(
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
            model_complexity=0,
        )

        self.angle_history = deque(maxlen=self.ANGLE_HISTORY_LEN)

        self.stage = "INIT"          # "UP" | "DOWN" | "INIT"
        self._pending_stage = None
        self._pending_count = 0

        self.reps = 0
        self.last_rep_time = 0.0
        self.session_start = time.time()
        self.rep_timestamps = []

    # -- landmark helpers ---------------------------------------------------

    def _get_landmark_xy(self, landmarks, idx, w, h):
        lm = landmarks[idx]
        return [lm.x * w, lm.y * h]

    def get_angle(self, landmarks, w, h):
        """
        Subclasses override this to return (left_angle, right_angle)
        using whichever three landmarks define their exercise.
        """
        raise NotImplementedError

    def get_connections(self):
        """
        Subclasses override this to return the list of MediaPipe
        PoseLandmark indices relevant to the HUD skeleton drawing.
        """
        raise NotImplementedError

    # -- smoothing + stage state machine ------------------------------------

    def _smoothed_angle(self, raw_angle):
        self.angle_history.append(raw_angle)
        return float(np.mean(self.angle_history))

    def _update_stage_and_reps(self, angle):
        """
        Debounced UP/DOWN state machine.

        A candidate stage flip must persist for STABILITY_FRAMES
        consecutive frames before it is committed. A rep is counted on
        the DOWN -> UP transition, respecting MIN_REP_TIME.
        """
        if angle >= self.UP_THRESHOLD:
            candidate = "UP"
        elif angle <= self.DOWN_THRESHOLD:
            candidate = "DOWN"
        else:
            candidate = None  # in the "dead zone" between thresholds

        if candidate is None:
            self._pending_stage = None
            self._pending_count = 0
            return

        if candidate == self._pending_stage:
            self._pending_count += 1
        else:
            self._pending_stage = candidate
            self._pending_count = 1

        if self._pending_count < self.STABILITY_FRAMES:
            return  # not stable yet

        if candidate == self.stage:
            return  # no change

        previous_stage = self.stage
        self.stage = candidate

        # Count a rep on completing a DOWN -> UP cycle
        if previous_stage == "DOWN" and candidate == "UP":
            now = time.time()
            if now - self.last_rep_time >= self.MIN_REP_TIME:
                self.reps += 1
                self.last_rep_time = now
                self.rep_timestamps.append(round(now - self.session_start, 2))

    # -- main per-frame entry point ------------------------------------------

    def process(self, frame):
        """
        Run pose detection + rep counting on a single BGR frame.

        Returns a dict: {frame, reps, stage, keypoints, angle}
        `frame` has the HUD drawn on it. `keypoints` is a flat list of
        {x, y, visibility} for the 33 MediaPipe landmarks, or [] if no
        pose was detected.
        """
        h, w = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self.pose.process(rgb)
        rgb.flags.writeable = True

        keypoints = []
        angle_value = None

        if results.pose_landmarks:
            landmarks = results.pose_landmarks.landmark
            keypoints = [
                {"x": lm.x, "y": lm.y, "visibility": lm.visibility}
                for lm in landmarks
            ]

            try:
                left_angle, right_angle = self.get_angle(landmarks, w, h)
                raw_angle = (left_angle + right_angle) / 2.0
                angle_value = self._smoothed_angle(raw_angle)
                self._update_stage_and_reps(angle_value)
            except (IndexError, TypeError):
                angle_value = None

            self._draw_skeleton(frame, landmarks, w, h)

        self._draw_hud(frame, angle_value)

        return {
            "frame": frame,
            "reps": self.reps,
            "stage": self.stage,
            "keypoints": keypoints,
            "angle": round(angle_value, 1) if angle_value is not None else None,
        }

    # -- drawing --------------------------------------------------------------

    def _draw_skeleton(self, frame, landmarks, w, h):
        connections = self.get_connections()
        for a_idx, b_idx in connections:
            a = self._get_landmark_xy(landmarks, a_idx, w, h)
            b = self._get_landmark_xy(landmarks, b_idx, w, h)
            cv2.line(frame, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])),
                      COLOR_CYAN, 2, cv2.LINE_AA)

        joint_ids = {idx for pair in connections for idx in pair}
        for idx in joint_ids:
            p = self._get_landmark_xy(landmarks, idx, w, h)
            cv2.circle(frame, (int(p[0]), int(p[1])), 5, COLOR_GOLD, -1, cv2.LINE_AA)
            cv2.circle(frame, (int(p[0]), int(p[1])), 7, COLOR_ORANGE, 1, cv2.LINE_AA)

    def _draw_hud(self, frame, angle_value):
        h, w = frame.shape[:2]

        # translucent panel background, top-left
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (230, 110), COLOR_BG, -1)
        cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)

        stage_color = COLOR_GREEN if self.stage == "UP" else (
            COLOR_ORANGE if self.stage == "DOWN" else COLOR_WHITE
        )

        cv2.putText(frame, self.EXERCISE_NAME.upper(), (14, 26),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, COLOR_CYAN, 2, cv2.LINE_AA)
        cv2.putText(frame, f"REPS: {self.reps}", (14, 54),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, COLOR_GOLD, 2, cv2.LINE_AA)
        cv2.putText(frame, f"STAGE: {self.stage}", (14, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, stage_color, 2, cv2.LINE_AA)

        if angle_value is not None:
            cv2.putText(frame, f"ANGLE: {angle_value:.1f}", (14, 102),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLOR_WHITE, 1, cv2.LINE_AA)

    # -- session management -----------------------------------------------

    def reset(self):
        self.reps = 0
        self.stage = "INIT"
        self._pending_stage = None
        self._pending_count = 0
        self.angle_history.clear()
        self.last_rep_time = 0.0
        self.session_start = time.time()
        self.rep_timestamps = []

    def export_session(self):
        duration = round(time.time() - self.session_start, 1)
        return {
            "exercise": self.EXERCISE_NAME,
            "reps": self.reps,
            "duration_seconds": duration,
            "rep_timestamps": self.rep_timestamps,
        }

    def close(self):
        self.pose.close()


class PushupDetector(BaseExerciseDetector):
    EXERCISE_NAME = "pushup"
    UP_THRESHOLD = 165
    DOWN_THRESHOLD = 95

    L_SHOULDER, L_ELBOW, L_WRIST = (
        mp_pose.PoseLandmark.LEFT_SHOULDER.value,
        mp_pose.PoseLandmark.LEFT_ELBOW.value,
        mp_pose.PoseLandmark.LEFT_WRIST.value,
    )
    R_SHOULDER, R_ELBOW, R_WRIST = (
        mp_pose.PoseLandmark.RIGHT_SHOULDER.value,
        mp_pose.PoseLandmark.RIGHT_ELBOW.value,
        mp_pose.PoseLandmark.RIGHT_WRIST.value,
    )

    def get_angle(self, landmarks, w, h):
        left = calculate_angle(
            self._get_landmark_xy(landmarks, self.L_SHOULDER, w, h),
            self._get_landmark_xy(landmarks, self.L_ELBOW, w, h),
            self._get_landmark_xy(landmarks, self.L_WRIST, w, h),
        )
        right = calculate_angle(
            self._get_landmark_xy(landmarks, self.R_SHOULDER, w, h),
            self._get_landmark_xy(landmarks, self.R_ELBOW, w, h),
            self._get_landmark_xy(landmarks, self.R_WRIST, w, h),
        )
        return left, right

    def get_connections(self):
        return [
            (self.L_SHOULDER, self.L_ELBOW), (self.L_ELBOW, self.L_WRIST),
            (self.R_SHOULDER, self.R_ELBOW), (self.R_ELBOW, self.R_WRIST),
            (self.L_SHOULDER, self.R_SHOULDER),
        ]


class SquatDetector(BaseExerciseDetector):
    EXERCISE_NAME = "squat"
    UP_THRESHOLD = 160
    DOWN_THRESHOLD = 100

    L_HIP, L_KNEE, L_ANKLE = (
        mp_pose.PoseLandmark.LEFT_HIP.value,
        mp_pose.PoseLandmark.LEFT_KNEE.value,
        mp_pose.PoseLandmark.LEFT_ANKLE.value,
    )
    R_HIP, R_KNEE, R_ANKLE = (
        mp_pose.PoseLandmark.RIGHT_HIP.value,
        mp_pose.PoseLandmark.RIGHT_KNEE.value,
        mp_pose.PoseLandmark.RIGHT_ANKLE.value,
    )

    def get_angle(self, landmarks, w, h):
        left = calculate_angle(
            self._get_landmark_xy(landmarks, self.L_HIP, w, h),
            self._get_landmark_xy(landmarks, self.L_KNEE, w, h),
            self._get_landmark_xy(landmarks, self.L_ANKLE, w, h),
        )
        right = calculate_angle(
            self._get_landmark_xy(landmarks, self.R_HIP, w, h),
            self._get_landmark_xy(landmarks, self.R_KNEE, w, h),
            self._get_landmark_xy(landmarks, self.R_ANKLE, w, h),
        )
        return left, right

    def get_connections(self):
        return [
            (self.L_HIP, self.L_KNEE), (self.L_KNEE, self.L_ANKLE),
            (self.R_HIP, self.R_KNEE), (self.R_KNEE, self.R_ANKLE),
            (self.L_HIP, self.R_HIP),
        ]


class PullupDetector(BaseExerciseDetector):
    EXERCISE_NAME = "pullup"
    # Pullups flip the usual sense: arms bent (small angle) = UP position
    UP_THRESHOLD = 55
    DOWN_THRESHOLD = 145

    L_SHOULDER, L_ELBOW, L_WRIST = (
        mp_pose.PoseLandmark.LEFT_SHOULDER.value,
        mp_pose.PoseLandmark.LEFT_ELBOW.value,
        mp_pose.PoseLandmark.LEFT_WRIST.value,
    )
    R_SHOULDER, R_ELBOW, R_WRIST = (
        mp_pose.PoseLandmark.RIGHT_SHOULDER.value,
        mp_pose.PoseLandmark.RIGHT_ELBOW.value,
        mp_pose.PoseLandmark.RIGHT_WRIST.value,
    )

    def get_angle(self, landmarks, w, h):
        left = calculate_angle(
            self._get_landmark_xy(landmarks, self.L_SHOULDER, w, h),
            self._get_landmark_xy(landmarks, self.L_ELBOW, w, h),
            self._get_landmark_xy(landmarks, self.L_WRIST, w, h),
        )
        right = calculate_angle(
            self._get_landmark_xy(landmarks, self.R_SHOULDER, w, h),
            self._get_landmark_xy(landmarks, self.R_ELBOW, w, h),
            self._get_landmark_xy(landmarks, self.R_WRIST, w, h),
        )
        return left, right

    def get_connections(self):
        return [
            (self.L_SHOULDER, self.L_ELBOW), (self.L_ELBOW, self.L_WRIST),
            (self.R_SHOULDER, self.R_ELBOW), (self.R_ELBOW, self.R_WRIST),
            (self.L_SHOULDER, self.R_SHOULDER),
        ]

    def _update_stage_and_reps(self, angle):
        """
        Pullup thresholds are inverted relative to the base class
        (UP_THRESHOLD < DOWN_THRESHOLD), so flip the comparison logic
        while reusing the same stability/debounce mechanics.
        """
        if angle <= self.UP_THRESHOLD:
            candidate = "UP"
        elif angle >= self.DOWN_THRESHOLD:
            candidate = "DOWN"
        else:
            candidate = None

        if candidate is None:
            self._pending_stage = None
            self._pending_count = 0
            return

        if candidate == self._pending_stage:
            self._pending_count += 1
        else:
            self._pending_stage = candidate
            self._pending_count = 1

        if self._pending_count < self.STABILITY_FRAMES:
            return

        if candidate == self.stage:
            return

        previous_stage = self.stage
        self.stage = candidate

        if previous_stage == "DOWN" and candidate == "UP":
            now = time.time()
            if now - self.last_rep_time >= self.MIN_REP_TIME:
                self.reps += 1
                self.last_rep_time = now
                self.rep_timestamps.append(round(now - self.session_start, 2))


DETECTORS = {
    "pushup": PushupDetector,
    "squat": SquatDetector,
    "pullup": PullupDetector,
}
