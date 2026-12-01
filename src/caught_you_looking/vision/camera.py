import logging
from collections.abc import Iterator
from contextlib import contextmanager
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


def resolve_camera(index: int) -> CameraDevice:
    cameras = discover_cameras()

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


@contextmanager
def open_camera(device: int = 0, fps: int = 15) -> Iterator[cv2.VideoCapture]:
    logger.debug("Opening camera device %d.", device)
    camera = cv2.VideoCapture(device)

    try:
        if not camera.isOpened():
            raise RuntimeError("Could not open camera")

        configure_fps(camera, fps)

        logger.debug("Camera device %d opened successfully.", device)

        yield camera
    finally:
        camera.release()
        logger.debug("Released camera device %d.", device)


def configure_fps(camera: cv2.VideoCapture, fps: int) -> None:
    success = camera.set(cv2.CAP_PROP_FPS, fps)
    actual_fps = camera.get(cv2.CAP_PROP_FPS)

    if not success or abs(actual_fps - fps) > 0.5:
        logger.warning(
            "Could not configure requested %d FPS. Camera reports %.2f FPS.",
            fps,
            actual_fps,
        )
    else:
        logger.debug("Camera configured to %.2f FPS", actual_fps)
