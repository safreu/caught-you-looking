from dataclasses import dataclass

from .calibration import MonitorCalibration


@dataclass
class CalibrationProfile:
    camera_identifier: str
    camera_name: str
    monitors: list[MonitorCalibration]
