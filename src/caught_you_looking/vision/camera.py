from collections.abc import Iterator
from contextlib import contextmanager

import cv2


@contextmanager
def open_camera(device: int = 0, fps: int = 15) -> Iterator[cv2.VideoCapture]:
    camera = cv2.VideoCapture(device)
    configure_fps(camera, fps)

    try:
        if not camera.isOpened():
            raise RuntimeError("Could not open camera")

        yield camera
    finally:
        camera.release()
        cv2.destroyAllWindows()


def configure_fps(camera: cv2.VideoCapture, fps: int) -> None:
    success = camera.set(cv2.CAP_PROP_FPS, fps)
    actual_fps = camera.get(cv2.CAP_PROP_FPS)

    if not success or abs(actual_fps - fps) > 0.5:
        print(
            f"Warning: Could not configure requested {fps} FPS. "
            f"Camera reports {actual_fps:.2f} FPS."
        )
