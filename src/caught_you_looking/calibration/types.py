from dataclasses import dataclass

from caught_you_looking.vision.headpose import HeadPose


@dataclass
class MonitorCalibration:
    name: str
    pose: HeadPose

    def __str__(self) -> str:
        return f"Name: {self.name}, Pose: {self.pose}"


@dataclass
class CalibrationProfile:
    camera_identifier: str
    camera_name: str
    monitors: list[MonitorCalibration]
