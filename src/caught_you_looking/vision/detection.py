import time
from typing import TYPE_CHECKING

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import RunningMode
from mediapipe.tasks.python.vision.face_landmarker import (
    FaceLandmarker,
    FaceLandmarkerOptions,
)

from .headpose import HeadPose
from .models import ensure_model

if TYPE_CHECKING:
    import numpy as np


def create_landmarker() -> FaceLandmarker:
    model_path = ensure_model()

    options = FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model_path)),
        running_mode=RunningMode.VIDEO,
        num_faces=1,
        output_facial_transformation_matrixes=True,
    )

    return FaceLandmarker.create_from_options(options)


def to_mediapipe_image(frame: np.ndarray) -> mp.Image:
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    return mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)


def detect_head_pose(frame: np.ndarray, landmarker: FaceLandmarker) -> HeadPose | None:
    mp_image = to_mediapipe_image(frame)

    timestamp_ms = time.monotonic_ns() // 1000000

    result = landmarker.detect_for_video(mp_image, timestamp_ms)

    if result.facial_transformation_matrixes:
        matrix = result.facial_transformation_matrixes[0]

        return HeadPose.from_matrix(matrix)
    else:
        return None
