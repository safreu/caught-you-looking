import logging
from dataclasses import dataclass
from pathlib import Path

import cv2
from cv2_enumerate_cameras import enumerate_cameras

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CameraDevice:
    index: int
    name: str
    path: Path
    identifier: str


def resolve_camera_identifier(path: Path) -> str:
    directories = [
        Path("/dev/v4l/by-id"),
        Path("/dev/v4l/by-path"),
    ]

    for directory in directories:
        if not directory.is_dir():
            continue

        for entry in sorted(directory.iterdir()):
            if entry.is_symlink() and entry.resolve() == path.resolve():
                return str(entry)

    logger.warning("No persistent identifier found for camera '%s'.", path)

    return str(path)


def discover_cameras() -> list[CameraDevice]:
    devices: list[CameraDevice] = []
    for camera in enumerate_cameras(cv2.CAP_V4L2):
        if camera.path is None:
            continue

        path = Path(camera.path)

        device = CameraDevice(
            index=camera.index,
            name=camera.name,
            path=path,
            identifier=resolve_camera_identifier(path),
        )

        devices.append(device)

    return sorted(devices, key=lambda device: device.index)


def resolve_camera(cameras: list[CameraDevice], index: int) -> CameraDevice:
    camera = next(
        (camera for camera in cameras if camera.index == index),
        None,
    )

    if camera is None:
        raise RuntimeError(
            f"Camera with index {index} not found. "
            "Use --list-cameras to view available cameras."
        )

    return camera


def find_camera_by_identifier(
    cameras: list[CameraDevice], identifier: str
) -> CameraDevice | None:
    return next((camera for camera in cameras if camera.identifier == identifier), None)
