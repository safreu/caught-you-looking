import time

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import RunningMode
from mediapipe.tasks.python.vision.face_landmarker import (
    FaceLandmarker,
    FaceLandmarkerOptions,
)

from caught_you_looking.headpose import HeadPose
from caught_you_looking.models import ensure_model


def create_landmarker():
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


def collect_samples(
    camera: cv2.VideoCapture, landmarker: FaceLandmarker, duration: float = 2.0
) -> list[HeadPose]:
    headposes: list[HeadPose] = []
    start = time.monotonic()

    while time.monotonic() - start < duration:
        sucess, bgr_frame = camera.read()

        if not sucess:
            break

        pose = detect_head_pose(bgr_frame, landmarker)

        if pose is not None:
            headposes.append(pose)

    return headposes


def detect_head_pose(frame: np.ndarray, landmarker: FaceLandmarker) -> HeadPose | None:
    mp_image = to_mediapipe_image(frame)

    timestamp_ms = time.monotonic_ns() // 1000000

    result = landmarker.detect_for_video(mp_image, timestamp_ms)

    if result.facial_transformation_matrixes:
        matrix = result.facial_transformation_matrixes[0]

        return HeadPose.from_matrix(matrix)
    else:
        return None
