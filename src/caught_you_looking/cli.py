import argparse

from caught_you_looking.validation import (
    validate_camera,
    validate_fps,
    validate_profile_name,
    validate_socket_timeout,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="cyl",
        description="Automatically focuses monitors based on head orientation",
    )

    parser.add_argument(
        "--recalibrate", action="store_true", help="Force monitor recalibration"
    )

    parser.add_argument(
        "--dwell-time", type=float, default=0.6, help="Required dwell time in seconds"
    )

    parser.add_argument(
        "--duration",
        type=float,
        default=2.0,
        help="Required time for monitor calibration",
    )

    parser.add_argument(
        "--window-size",
        type=int,
        default=5,
        help="Number of head pose samples used for smoothing",
    )

    parser.add_argument(
        "--profile",
        type=validate_profile_name,
        default="default",
        help="Calibration profile to use",
    )

    parser.add_argument(
        "--list-profiles",
        action="store_true",
        help="List available calibration profiles",
    )

    parser.add_argument(
        "--preview",
        action="store_true",
        help="Opens a preview window displaying the captured video",
    )

    parser.add_argument(
        "--socket-timeout",
        type=validate_socket_timeout,
        default=2.0,
        help="Hyprland socket connection timeout in seconds",
    )

    parser.add_argument(
        "--fps",
        type=validate_fps,
        default=15,
        help="Target camera frame rate",
    )

    parser.add_argument(
        "--log-level",
        type=str.upper,
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default="INFO",
        help="Minimum logging level",
    )

    parser.add_argument(
        "--camera",
        type=validate_camera,
        default=0,
        help="Camera device index",
    )

    parser.add_argument(
        "--list-cameras",
        action="store_true",
        help="List available camera devices",
    )

    # TODO: Camera should be configurabel, so a validation is needed and probably a list_camera() to check which one to select

    return parser.parse_args()
