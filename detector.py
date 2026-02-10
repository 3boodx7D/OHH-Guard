"""
Drowsiness Detector
Uses MediaPipe FaceLandmarker (Tasks API) to compute Eye Aspect Ratio (EAR).
Auto-downloads the face landmark model on first run.
"""

import os
import sys
import urllib.request

import numpy as np
import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision


def _resource_path(relative):
    """Get path to resource — works for dev and PyInstaller exe."""
    if getattr(sys, '_MEIPASS', None):
        return os.path.join(sys._MEIPASS, relative)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative)


# Model download config
_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_landmarker/face_landmarker/float16/latest/face_landmarker.task"
)
_MODEL_PATH = _resource_path("face_landmarker.task")


class DrowsinessDetector:
    """Detects drowsiness by computing Eye Aspect Ratio (EAR)."""

    # Eye landmark indices (same 468-point topology as legacy Face Mesh)
    LEFT_EYE = [362, 385, 387, 263, 373, 380]
    RIGHT_EYE = [33, 160, 158, 133, 153, 144]

    # Detection thresholds
    EAR_THRESHOLD = 0.22          # Below this = eye closed
    CONSECUTIVE_FRAMES = 15       # ~0.5s at 30fps before triggering alert

    def __init__(self):
        # Download model if not present
        if not os.path.exists(_MODEL_PATH):
            print("[+] Downloading face landmark model (first run only)...")
            urllib.request.urlretrieve(_MODEL_URL, _MODEL_PATH)
            print("[+] Model downloaded successfully")

        base_options = mp_python.BaseOptions(model_asset_path=_MODEL_PATH)
        options = vision.FaceLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.IMAGE,
            num_faces=1,
        )
        self.landmarker = vision.FaceLandmarker.create_from_options(options)

        self.closed_frames = 0
        self.is_drowsy = False
        self.current_ear = 0.0
        self.face_detected = False

    def _eye_aspect_ratio(self, landmarks, eye_indices, w, h):
        """
        Compute Eye Aspect Ratio (EAR) for one eye.

        EAR = (|p2-p6| + |p3-p5|) / (2 * |p1-p4|)
        """
        points = []
        for idx in eye_indices:
            lm = landmarks[idx]
            points.append(np.array([lm.x * w, lm.y * h]))

        vertical_1 = np.linalg.norm(points[1] - points[5])
        vertical_2 = np.linalg.norm(points[2] - points[4])
        horizontal = np.linalg.norm(points[0] - points[3])

        if horizontal == 0:
            return 0.0

        return (vertical_1 + vertical_2) / (2.0 * horizontal)

    def process_frame(self, frame):
        """
        Process a video frame and determine drowsiness.

        Args:
            frame: BGR image from OpenCV

        Returns:
            dict with is_drowsy, ear, face_detected, closed_frames, landmarks
        """
        h, w, _ = frame.shape
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Convert to MediaPipe Image
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        result = self.landmarker.detect(mp_image)

        self.face_detected = False
        landmarks_list = None

        if result.face_landmarks and len(result.face_landmarks) > 0:
            self.face_detected = True
            face_landmarks = result.face_landmarks[0]  # First face
            landmarks_list = face_landmarks

            # Compute EAR for both eyes
            left_ear = self._eye_aspect_ratio(landmarks_list, self.LEFT_EYE, w, h)
            right_ear = self._eye_aspect_ratio(landmarks_list, self.RIGHT_EYE, w, h)
            self.current_ear = (left_ear + right_ear) / 2.0

            # Eye closed?
            if self.current_ear < self.EAR_THRESHOLD:
                self.closed_frames += 1
            else:
                self.closed_frames = 0
                self.is_drowsy = False

            # Sustained closure?
            if self.closed_frames >= self.CONSECUTIVE_FRAMES:
                self.is_drowsy = True
        else:
            # No face — reset
            self.closed_frames = 0
            self.is_drowsy = False
            self.current_ear = 0.0

        return {
            "is_drowsy": self.is_drowsy,
            "ear": self.current_ear,
            "face_detected": self.face_detected,
            "closed_frames": self.closed_frames,
            "landmarks": landmarks_list,
        }

    def reset(self):
        """Reset all state."""
        self.closed_frames = 0
        self.is_drowsy = False
        self.current_ear = 0.0
        self.face_detected = False

    def release(self):
        """Release resources."""
        self.landmarker.close()
