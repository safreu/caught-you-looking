from __future__ import annotations

import logging

import cv2
from mediapipe.tasks.python.vision.face_landmarker import (
    FaceLandmarker,
)

from caught_you_looking.calibration.types import MonitorCalibration
from caught_you_looking.vision.detection import collect_samples
from caught_you_looking.vision.headpose import HeadPose

logger = logging.getLogger(__name__)


def calibrate_monitor(
    name: str,
    camera: cv2.VideoCapture,
    landmarker: FaceLandmarker,
    duration: float = 2.0,
) -> MonitorCalibration:
    input(f"Look at the center of your monitor {name} and press Enter")

    poses = collect_samples(camera, landmarker, duration)
    logger.debug(
        "Collected %d samples for monitor '%s'.",
        len(poses),
        name,
    )

    pose = HeadPose.average_pose(poses)
    logger.debug("Calibrated monitor '%s': %s", name, pose)

    return MonitorCalibration(name, pose)


def find_closest_monitor(
    current_pose: HeadPose, calibrations: list[MonitorCalibration]
) -> MonitorCalibration:
    if not calibrations:
        raise ValueError("Cannot get minimum without calibrations")

    return min(
        calibrations, key=lambda calibration: current_pose.distance_to(calibration.pose)
    )


def calibrate_monitors(
    monitors: list[str],
    camera: cv2.VideoCapture,
    landmarker: FaceLandmarker,
    duration: float = 2.0,
) -> list[MonitorCalibration]:
    return [calibrate_monitor(name, camera, landmarker, duration) for name in monitors]
