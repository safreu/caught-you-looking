from collections.abc import Iterator
from contextlib import contextmanager

import cv2


@contextmanager
def open_camera(device: int = 0) -> Iterator[cv2.VideoCapture]:
    camera = cv2.VideoCapture(device)
    try:
        if not camera.isOpened():
            raise RuntimeError("Could not open camera")

        yield camera
    finally:
        camera.release()
        cv2.destroyAllWindows()
