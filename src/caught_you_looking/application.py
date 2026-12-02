import logging
from typing import TYPE_CHECKING

from caught_you_looking.calibration.profiles import resolve_profile
from caught_you_looking.hyprland.commands import get_focused_monitor, get_monitors
from caught_you_looking.hyprland.listener import HyprlandEventListener
from caught_you_looking.tracking.runtime import run_tracking
from caught_you_looking.tracking.tracker import MonitorTracker
from caught_you_looking.vision.camera import open_camera
from caught_you_looking.vision.detection import create_landmarker
from caught_you_looking.vision.discovery import resolve_camera

if TYPE_CHECKING:
    from argparse import Namespace

logger = logging.getLogger(__name__)


def run(args: Namespace) -> None:
    device = resolve_camera(args.camera)
    logger.info("Using camera '%s' (%s).", device.name, device.path)
    logger.debug("Camera identifier: %s", device.identifier)

    with (
        open_camera(device.index, args.fps) as camera,
        create_landmarker() as landmarker,
    ):
        monitors = get_monitors()

        profile = resolve_profile(
            args.profile,
            monitors,
            device,
            camera,
            landmarker,
            recalibrate=args.recalibrate,
            duration=args.duration,
        )

        tracker = MonitorTracker(profile.monitors, args.window_size, args.dwell_time)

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
