import cv2
from mediapipe.tasks.python.vision.face_landmarker import FaceLandmarker

from caught_you_looking.hyprland.commands import focus_monitor
from caught_you_looking.hyprland.listener import HyprlandEventListener
from caught_you_looking.vision.detection import detect_head_pose

from .tracker import MonitorTracker


def run_tracking(
    camera: cv2.VideoCapture,
    landmarker: FaceLandmarker,
    tracker: MonitorTracker,
    listener: HyprlandEventListener,
    preview: bool = False,
) -> None:
    try:
        while listener.is_running():
            sucess, bgr_frame = camera.read()

            if not sucess:
                break

            if preview:
                cv2.imshow("HeadFocus", bgr_frame)

            pose = detect_head_pose(bgr_frame, landmarker)

            monitor = listener.drain_focus_events()

            if monitor is not None:
                tracker.sync_focus(monitor)

            selected = tracker.update(pose)

            if selected is not None:
                focus_monitor(selected)
                print(f"Selected monitor: {selected}")

            if preview and cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cv2.destroyAllWindows()
