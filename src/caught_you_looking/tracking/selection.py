from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from caught_you_looking.calibration.types import MonitorCalibration
    from caught_you_looking.vision.headpose import HeadPose


def find_closest_monitor(
    current_pose: HeadPose, calibrations: list[MonitorCalibration]
) -> MonitorCalibration:
    if not calibrations:
        raise ValueError("Cannot get minimum without calibrations")

    return min(
        calibrations, key=lambda calibration: current_pose.distance_to(calibration.pose)
    )
