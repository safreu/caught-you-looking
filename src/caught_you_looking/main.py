import logging
from argparse import Namespace

from caught_you_looking.cli import parse_args
from caught_you_looking.vision.camera import resolve_camera

logger = logging.getLogger(__name__)


# TODO: Look into gaze tracking as sometimes just head position is not enough
def main() -> int:

    args = parse_args()
    configure_logging(args.log_level)

    try:
        if args.list_profiles:
            print_profiles()
            return 0

        if args.list_cameras:
            print_cameras()
            return 0

        run(args)

    except KeyboardInterrupt:
        logger.info("Tracking interrupted by user.")
        return 0

    except Exception as e:
        logger.error("%s", e)
        logger.debug("Exception details:", exc_info=True)
        return 1

    return 0


def run(args: Namespace) -> None:
    from caught_you_looking.calibration.profiles import resolve_calibrations
    from caught_you_looking.hyprland.commands import get_focused_monitor, get_monitors
    from caught_you_looking.hyprland.listener import HyprlandEventListener
    from caught_you_looking.tracking.runtime import run_tracking
    from caught_you_looking.tracking.tracker import MonitorTracker
    from caught_you_looking.vision.camera import open_camera
    from caught_you_looking.vision.detection import create_landmarker

    device = resolve_camera(args.camera)
    logger.info("Using camera '%s' (%s).", device.name, device.path)
    logger.debug("Camera identifier: %s", device.identifier)

    with (
        open_camera(device.index, args.fps) as camera,
        create_landmarker() as landmarker,
    ):
        monitors = get_monitors()

        calibrations = resolve_calibrations(
            args.profile,
            monitors,
            camera,
            landmarker,
            recalibrate=args.recalibrate,
            duration=args.duration,
        )

        tracker = MonitorTracker(calibrations, args.window_size, args.dwell_time)

        with HyprlandEventListener(socket_timeout=args.socket_timeout) as listener:
            tracker.sync_focus(get_focused_monitor())

            logger.info("Tracking started. Press Ctrl+C to stop.")
            logger.debug(
                "Tracking configuration: fps=%d, window_size=%d, dwell_time=%.2fs",
                args.fps,
                args.window_size,
                args.dwell_time,
            )
            run_tracking(camera, landmarker, tracker, listener, args.preview)
            logger.info("Tracking stopped.")


def print_profiles() -> None:
    from caught_you_looking.calibration.profiles import list_profiles

    profiles = list_profiles()

    if not profiles:
        print("No available profiles.")
    else:
        print(*profiles, sep="\n")


def print_cameras() -> None:
    from caught_you_looking.vision.camera import discover_cameras

    cameras = discover_cameras()

    if not cameras:
        print("No available cameras.")
        return

    for camera in cameras:
        print(f"{camera.index}: {camera.name} ({camera.path})")


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


if __name__ == "__main__":
    raise SystemExit(main())
