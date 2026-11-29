from queue import Queue
from threading import Event, Thread

from caught_you_looking.camera import open_camera
from caught_you_looking.cli import parse_args
from caught_you_looking.detection import create_landmarker
from caught_you_looking.hyprland import get_focused_monitor, get_monitors, listen_events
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

    events: Queue[str] = Queue()
    errors: Queue[Exception] = Queue()

    stop_event = Event()

    listener = Thread(target=listen_events, args=(events, stop_event, errors))

    listener.start()
    try:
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

            tracker.sync_focus(get_focused_monitor())

            run_tracking(camera, landmarker, tracker, events, stop_event, args.preview)
    finally:
        stop_event.set()
        listener.join()

    if not errors.empty():
        raise errors.get_nowait()


if __name__ == "__main__":
    main()
