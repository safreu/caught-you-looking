import logging
from typing import TYPE_CHECKING

import cv2

from caught_you_looking.hyprland.commands import focus_monitor
from caught_you_looking.vision.detection import detect_head_pose

if TYPE_CHECKING:
    from mediapipe.tasks.python.vision.face_landmarker import FaceLandmarker

    from caught_you_looking.hyprland.listener import HyprlandEventListener

    from .tracker import MonitorTracker

logger = logging.getLogger(__name__)


def run_tracking(
    camera: cv2.VideoCapture,
    landmarker: FaceLandmarker,
    tracker: MonitorTracker,
    listener: HyprlandEventListener,
    preview: bool = False,
) -> None:
    try:
        while listener.is_running():
            success, bgr_frame = camera.read()

            if not success:
                raise RuntimeError("Failed to read frame from camera")

            if preview:
                cv2.imshow("HeadFocus", bgr_frame)

            pose = detect_head_pose(bgr_frame, landmarker)

            monitor = listener.drain_focus_events()

            if monitor is not None:
                tracker.sync_focus(monitor)
                logger.debug("Synchronized monitor focus to '%s'.", monitor)

            selected = tracker.update(pose)

            if selected is not None:
                focus_monitor(selected)
                logger.debug("Switched focus to monitor '%s'.", selected)

            if preview and cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        if preview:
            cv2.destroyAllWindows()
