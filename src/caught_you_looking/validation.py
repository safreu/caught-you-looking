import re
from argparse import ArgumentTypeError
from math import isfinite


def validate_profile_name(name: str) -> str:
    match = re.fullmatch(r"[a-zA-Z0-9_-]+", name)
    if match:
        return match.group()
    else:
        raise ValueError("Profile name is invalid")


def validate_socket_timeout(value: str) -> float:
    socket_timeout = float(value)

    if socket_timeout <= 0 or not isfinite(socket_timeout):
        raise ArgumentTypeError("Socket timeout must be positive and finite")

    return socket_timeout


def validate_fps(value: str) -> int:
    fps = int(value)

    if fps <= 0:
        raise ArgumentTypeError("Fps must be positive")

    return fps


def validate_camera(value: str) -> int:
    camera = int(value)

    if camera < 0:
        raise ArgumentTypeError("Camera index must be positive")

    return camera
