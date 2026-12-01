import time
from collections import deque

from caught_you_looking.calibration.calibration import (
    MonitorCalibration,
    find_closest_monitor,
)
from caught_you_looking.vision.headpose import HeadPose


class MonitorTracker:
    def __init__(
        self,
        calibrations: list[MonitorCalibration],
        window_size: int = 5,
        dwell_time: float = 0.6,
    ) -> None:
        if not calibrations:
            raise ValueError("At least one calibrations is required")

        # TODO: Move the validation of `window_size` and `dwell_time` into validate as their are from arguments passed via cli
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
