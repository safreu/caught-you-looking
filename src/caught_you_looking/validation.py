import re
from argparse import ArgumentTypeError
from math import isfinite

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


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
        raise ArgumentTypeError("FPS must be positive")

    return fps


def validate_camera(value: str) -> int:
    camera = int(value)

    if camera < 0:
        raise ArgumentTypeError("Camera index must be non-negative")

    return camera


def validate_window_size(value: str) -> int:
    window_size = int(value)

    if window_size <= 0:
        raise ArgumentTypeError("Window size must be positive")

    return window_size


def validate_dwell_time(value: str) -> float:
    dwell_time = float(value)

    if dwell_time < 0 or not isfinite(dwell_time):
        raise ArgumentTypeError("Dwell time must be non-negative and finite")

    return dwell_time


def validate_duration(value: str) -> float:
    duration = float(value)

    if duration <= 0 or not isfinite(duration):
        raise ArgumentTypeError("Duration must be positive and finite")

    return duration


def validate_log_level(value: str) -> str:
    log_level = value.upper()

    if log_level not in LOG_LEVELS:
        raise ArgumentTypeError(f"Log level must be one of: {', '.join(LOG_LEVELS)}.")

    return log_level
