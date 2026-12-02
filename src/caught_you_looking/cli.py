import argparse

from caught_you_looking.validation import (
    validate_camera,
    validate_duration,
    validate_dwell_time,
    validate_fps,
    validate_profile_name,
    validate_socket_timeout,
    validate_window_size,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="cyl",
        description="Automatically focuses monitors based on head orientation",
    )

    listing_group = parser.add_mutually_exclusive_group()

    parser.add_argument(
        "--recalibrate", action="store_true", help="Force monitor recalibration"
    )

    parser.add_argument(
        "--dwell-time",
        type=validate_dwell_time,
        default=0.3,
        help="Required dwell time in seconds",
    )

    parser.add_argument(
        "--duration",
        type=validate_duration,
        default=2.0,
        help="Required time for monitor calibration",
    )

    parser.add_argument(
        "--window-size",
        type=validate_window_size,
        default=5,
        help="Number of head pose samples used for smoothing",
    )

    parser.add_argument(
        "--profile",
        type=validate_profile_name,
        default="default",
        help="Calibration profile to use",
    )

    listing_group.add_argument(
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
        default=None,
        help="Camera device index",
    )

    listing_group.add_argument(
        "--list-cameras",
        action="store_true",
        help="List available camera devices",
    )

    return parser.parse_args()


def print_profiles() -> None:
    from caught_you_looking.calibration.profiles import list_profiles

    profiles = list_profiles()

    if not profiles:
        print("No available profiles.")
    else:
        print(*profiles, sep="\n")


def print_cameras() -> None:
    from caught_you_looking.vision.discovery import discover_cameras

    cameras = discover_cameras()

    if not cameras:
        print("No available cameras.")
        return

    for camera in cameras:
        print(f"{camera.index}: {camera.name} ({camera.path})")
