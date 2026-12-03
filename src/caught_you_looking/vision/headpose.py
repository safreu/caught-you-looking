from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from math import hypot
from statistics import mean
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np


@dataclass
class HeadPose:
    pitch: float
    yaw: float
    roll: float

    @classmethod
    def from_matrix(cls, matrix: np.ndarray) -> HeadPose:
        from scipy.spatial.transform import Rotation

        rotation = Rotation.from_matrix(matrix[:3, :3])
        pitch, yaw, roll = rotation.as_euler("xyz", degrees=True)

        return cls(float(pitch), float(yaw), float(roll))

    @classmethod
    def average_pose(cls, samples: Sequence[HeadPose]) -> HeadPose:
        if not samples:
            raise ValueError("cannot average empty head pose samples")

        return cls(
            pitch=mean(pose.pitch for pose in samples),
            yaw=mean(pose.yaw for pose in samples),
            roll=mean(pose.roll for pose in samples),
        )

    def __str__(self) -> str:
        return f"Pitch: {self.pitch:.1f}°, Yaw: {self.yaw:.1f}°, Roll: {self.roll:.1f}°"

    def distance_to(self, other: HeadPose) -> float:
        delta_pitch = self.pitch - other.pitch
        delta_yaw = self.yaw - other.yaw

        return hypot(delta_pitch, delta_yaw)
