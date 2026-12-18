"""MediaPipe HandLandmarker wrapper."""
from __future__ import annotations

import os

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.core.base_options import BaseOptions

MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "models", "hand_landmarker.task")

# Landmark indices (MediaPipe hand model)
WRIST = 0
INDEX_MCP = 5
MIDDLE_MCP = 9
PINKY_MCP = 17
MIDDLE_TIP = 12
INDEX_TIP = 8
PINKY_TIP = 20
THUMB_TIP = 4


class HandTracker:
    def __init__(self, model_path: str = MODEL_PATH, max_hands: int = 2,
                 min_confidence: float = 0.5):
        if not os.path.exists(model_path):
            raise FileNotFoundError(
                f"Hand landmarker model not found at {model_path}. "
                "Download it into models/ (see README).")
        options = vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=model_path),
            running_mode=vision.RunningMode.IMAGE,
            num_hands=max_hands,
            min_hand_detection_confidence=min_confidence,
            min_hand_presence_confidence=min_confidence,
            min_tracking_confidence=min_confidence,
        )
        self._landmarker = vision.HandLandmarker.create_from_options(options)

    def detect(self, frame_bgr: np.ndarray) -> list[dict]:
        """Return list of {'label': str, 'landmarks': (21,3) float32} in normalized coords."""
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect(mp_image)
        hands = []
        if result.hand_landmarks:
            for i, lm in enumerate(result.hand_landmarks):
                label = "Unknown"
                if result.handedness and i < len(result.handedness):
                    label = result.handedness[i][0].category_name
                pts = np.asarray([[p.x, p.y, p.z] for p in lm], dtype=np.float32)
                hands.append({"label": label, "landmarks": pts})
        return hands

    def close(self) -> None:
        self._landmarker.close()
