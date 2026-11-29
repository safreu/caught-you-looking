import time
from collections import deque
from queue import Queue
from threading import Event

import cv2
from mediapipe.tasks.python.vision.face_landmarker import FaceLandmarker

from caught_you_looking.calibration import MonitorCalibration, find_closest_monitor
from caught_you_looking.detection import detect_head_pose
from caught_you_looking.headpose import HeadPose
from caught_you_looking.hyprland import drain_focus_events, focus_monitor


class MonitorTracker:
    def __init__(
        self,
        calibrations: list[MonitorCalibration],
        window_size: int = 5,
        dwell_time: float = 0.6,
    ) -> None:
        if not calibrations:
            raise ValueError("At least one calibrations is required")

        if window_size < 1:
            raise ValueError("Window size must be positive")

        if dwell_time < 0:
            raise ValueError("Dwell time must not be negative")

        self.calibrations = calibrations
        self.current_monitor: str | None = None
        self.candidate_monitor: str | None = None
        self.candidate_since = 0.0
        self.dwell_time = dwell_time
        self.samples: deque[HeadPose] = deque(maxlen=window_size)

    def update(self, pose: HeadPose | None) -> str | None:
        if pose is not None:
            self.samples.append(pose)

            avg_over_samples = HeadPose.average_pose(self.samples)

            closest = find_closest_monitor(avg_over_samples, self.calibrations)

            if closest.name == self.current_monitor:
                self._reset_candidates()

                return None

            elif closest.name != self.candidate_monitor:
                self.candidate_monitor = closest.name
                self.candidate_since = time.monotonic()

                return None

            elif time.monotonic() - self.candidate_since >= self.dwell_time:
                self.current_monitor = self.candidate_monitor
                self._reset_candidates()

                return self.current_monitor

        else:
            self.samples.clear()
            self._reset_candidates()

        return None

    def _reset_candidates(self) -> None:
        self.candidate_monitor = None
        self.candidate_since = 0.0

    def sync_focus(self, monitor: str | None) -> None:
        if self.current_monitor == monitor:
            return

        self.current_monitor = monitor
        self._reset_candidates()


def run_tracking(
    camera: cv2.VideoCapture,
    landmarker: FaceLandmarker,
    tracker: MonitorTracker,
    events: Queue[str],
    stop_event: Event,
    preview: bool = False,
) -> None:
    try:
        while not stop_event.is_set():
            sucess, bgr_frame = camera.read()

            if not sucess:
                break

            if preview:
                cv2.imshow("HeadFocus", bgr_frame)

            pose = detect_head_pose(bgr_frame, landmarker)

            monitor = drain_focus_events(events)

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
