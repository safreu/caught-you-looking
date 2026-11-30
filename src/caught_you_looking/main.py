from argparse import Namespace

from caught_you_looking.cli import parse_args


def main() -> None:
    args = parse_args()

    if args.list_profiles:
        print_profiles()
        return

    run(args)


def run(args: Namespace) -> None:
    from caught_you_looking.calibration.profiles import resolve_calibrations
    from caught_you_looking.hyprland.commands import get_focused_monitor, get_monitors
    from caught_you_looking.hyprland.listener import HyprlandEventListener
    from caught_you_looking.tracking.runtime import run_tracking
    from caught_you_looking.tracking.tracker import MonitorTracker
    from caught_you_looking.vision.camera import open_camera
    from caught_you_looking.vision.detection import create_landmarker

    with (
        open_camera() as camera,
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

            run_tracking(camera, landmarker, tracker, listener, args.preview)


def print_profiles() -> None:
    from caught_you_looking.calibration.profiles import list_profiles

    profiles = list_profiles()

    if not profiles:
        print("No available profiles.")
    else:
        print(*profiles, sep="\n")


if __name__ == "__main__":
    main()
