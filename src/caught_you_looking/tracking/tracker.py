import time
from collections import deque
from math import isfinite
from typing import TYPE_CHECKING

from caught_you_looking.vision.headpose import HeadPose

from .selection import find_closest_monitor

if TYPE_CHECKING:
    from caught_you_looking.calibration.calibration import MonitorCalibration


class MonitorTracker:
    def __init__(
        self,
        calibrations: list[MonitorCalibration],
        window_size: int = 5,
        dwell_time: float = 0.3,
    ) -> None:
        if not calibrations:
            raise ValueError("At least one calibrations is required")

        if window_size <= 0:
            raise ValueError("Window size must be positive")

        if dwell_time < 0 or not isfinite(dwell_time):
            raise ValueError("Dwell time must be finite and non-negativ")

        self.calibrations = calibrations
        self.current_monitor: str | None = None
        self.candidate_monitor: str | None = None
        self.candidate_since = 0.0
        self.dwell_time = dwell_time
        self.samples: deque[HeadPose] = deque(maxlen=window_size)

    def update(self, pose: HeadPose | None) -> str | None:
        if pose is None:
            self.samples.clear()
            self._reset_candidates()
            return None

        self.samples.append(pose)

        avg_over_samples = HeadPose.average_pose(self.samples)
        closest = find_closest_monitor(avg_over_samples, self.calibrations).name

        if closest == self.current_monitor:
            self._reset_candidates()
            return None

        now = time.monotonic()

        if closest != self.candidate_monitor:
            self.candidate_monitor = closest
            self.candidate_since = now
            return None

        if now - self.candidate_since < self.dwell_time:
            return None

        self.current_monitor = closest
        self._reset_candidates()

        return self.current_monitor

    def _reset_candidates(self) -> None:
        self.candidate_monitor = None
        self.candidate_since = 0.0

    def sync_focus(self, monitor: str | None) -> None:
        if self.current_monitor == monitor:
            return

        self.current_monitor = monitor
        self._reset_candidates()
