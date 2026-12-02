import logging
from collections.abc import Iterator
from contextlib import contextmanager

import cv2

logger = logging.getLogger(__name__)


@contextmanager
def open_camera(device: int = 0, fps: int = 15) -> Iterator[cv2.VideoCapture]:
    logger.debug("Opening camera device %d.", device)
    camera = cv2.VideoCapture(device, cv2.CAP_V4L2)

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
