from caught_you_looking.camera import open_camera
from caught_you_looking.cli import parse_args
from caught_you_looking.detection import create_landmarker
from caught_you_looking.hyprland import get_monitors
from caught_you_looking.profiles import list_profiles, resolve_calibrations
from caught_you_looking.tracking import MonitorTracker, run_tracking


def main():
    args = parse_args()

    if args.list_profiles:
        profiles = list_profiles()

        if not profiles:
            print("No available profiles.")
        else:
            print(*profiles, sep="\n")

        return

    with open_camera() as camera, create_landmarker() as landmarker:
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

        run_tracking(camera, landmarker, tracker, args.preview)


if __name__ == "__main__":
    main()
