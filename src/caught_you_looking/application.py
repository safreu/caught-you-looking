import logging
from typing import TYPE_CHECKING

from caught_you_looking.calibration.profiles import (
    create_profile,
    load_existing_profile,
    validate_profile,
)
from caught_you_looking.config import AppConfig
from caught_you_looking.hyprland.commands import get_focused_monitor, get_monitors
from caught_you_looking.hyprland.listener import HyprlandEventListener
from caught_you_looking.tracking.runtime import run_tracking
from caught_you_looking.tracking.tracker import MonitorTracker
from caught_you_looking.vision.camera import open_camera
from caught_you_looking.vision.detection import create_landmarker
from caught_you_looking.vision.discovery import discover_cameras
from caught_you_looking.vision.selection import select_camera

if TYPE_CHECKING:
    from .config import AppConfig

logger = logging.getLogger(__name__)


def run(config: AppConfig) -> None:
    existing = load_existing_profile(config.profile, recalibrate=config.recalibrate)

    cameras = discover_cameras()
    device = select_camera(cameras, config.camera, existing)
    monitors = get_monitors()

    if existing is not None and not config.recalibrate:
        validate_profile(config.profile, existing, device, monitors)

    logger.info("Using camera '%s' (%s).", device.name, device.path)
    logger.debug("Camera identifier: %s", device.identifier)

    with (
        open_camera(device.index, config.fps) as camera,
        create_landmarker() as landmarker,
    ):
        if existing is None or config.recalibrate:
            profile = create_profile(
                config.profile,
                monitors,
                device,
                camera,
                landmarker,
                duration=config.duration,
            )
        else:
            profile = existing
            logger.info("Loaded calibration profile '%s'.", config.profile)

        tracker = MonitorTracker(
            profile.monitors, config.window_size, config.dwell_time
        )

        with HyprlandEventListener(socket_timeout=config.socket_timeout) as listener:
            tracker.sync_focus(get_focused_monitor())

            logger.info("Tracking started. Press Ctrl+C to stop.")
            logger.debug(
                "Tracking configuration: fps=%d, window_size=%d, dwell_time=%.2fs",
                config.fps,
                config.window_size,
                config.dwell_time,
            )
            run_tracking(camera, landmarker, tracker, listener, config.preview)
            logger.info("Tracking stopped.")
