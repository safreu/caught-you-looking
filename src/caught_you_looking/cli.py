import argparse

from caught_you_looking.calibration import validate_profile_name


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="Cyl (Caught you looking)",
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
        help="Requiered window size",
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

    return parser.parse_args()
