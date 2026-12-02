import logging
import time
from typing import TYPE_CHECKING

from caught_you_looking.vision.detection import detect_head_pose
from caught_you_looking.vision.headpose import HeadPose

from .types import MonitorCalibration

if TYPE_CHECKING:
    import cv2
    from mediapipe.tasks.python.vision.face_landmarker import FaceLandmarker

logger = logging.getLogger(__name__)


def calibrate_monitor(
    name: str,
    camera: cv2.VideoCapture,
    landmarker: FaceLandmarker,
    duration: float = 2.0,
) -> MonitorCalibration:
    input(f"Look at the center of your monitor {name} and press Enter")

    poses = _collect_samples(camera, landmarker, duration)

    if not poses:
        raise RuntimeError(
            f"No head poses detected during calibration of monitor '{name}'. "
            "Ensure your face is visible to the camera and try again."
        )

    logger.debug(
        "Collected %d samples for monitor '%s'.",
        len(poses),
        name,
    )

    pose = HeadPose.average_pose(poses)
    logger.debug("Calibrated monitor '%s': %s", name, pose)

    return MonitorCalibration(name, pose)


def calibrate_monitors(
    monitors: list[str],
    camera: cv2.VideoCapture,
    landmarker: FaceLandmarker,
    duration: float = 2.0,
) -> list[MonitorCalibration]:
    return [calibrate_monitor(name, camera, landmarker, duration) for name in monitors]


def _collect_samples(
    camera: cv2.VideoCapture, landmarker: FaceLandmarker, duration: float
) -> list[HeadPose]:
    headposes: list[HeadPose] = []
    start = time.monotonic()

    while time.monotonic() - start < duration:
        success, bgr_frame = camera.read()

        if not success:
            raise RuntimeError("Failed to read frame during calibration")

        pose = detect_head_pose(bgr_frame, landmarker)

        if pose is not None:
            headposes.append(pose)

    return headposes
