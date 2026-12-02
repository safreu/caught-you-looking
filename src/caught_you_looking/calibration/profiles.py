import logging
from typing import TYPE_CHECKING

from caught_you_looking.paths import (
    get_calibration_path,
    get_calibrations_dir,
)

from .persistence import load_profile, save_profile
from .types import CalibrationProfile

if TYPE_CHECKING:
    import cv2
    from mediapipe.tasks.python.vision.face_landmarker import FaceLandmarker

    from caught_you_looking.vision.discovery import CameraDevice

    from .types import MonitorCalibration

logger = logging.getLogger(__name__)


def resolve_profile(
    profile: str,
    monitors: list[str],
    device: CameraDevice,
    camera: cv2.VideoCapture,
    landmarker: FaceLandmarker,
    *,
    recalibrate: bool = False,
    duration: float = 2.0,
) -> CalibrationProfile:
    existing = None if recalibrate else load_existing_profile(profile)

    if existing is None:
        return create_profile(
            profile,
            monitors,
            device,
            camera,
            landmarker,
            duration,
        )

    validate_profile(profile, existing, device, monitors)

    logger.info("Loaded calibration profile '%s'.", profile)
    return existing


def list_profiles() -> list[str]:
    directory = get_calibrations_dir()

    return sorted(path.stem for path in directory.glob("*.json") if path.is_file())


def monitors_match(monitors: list[str], calibrations: list[MonitorCalibration]) -> bool:
    calibrated = {calibration.name for calibration in calibrations}
    connected = set(monitors)
    return calibrated == connected


def camera_matches(device: CameraDevice, profile: CalibrationProfile) -> bool:
    return device.identifier == profile.camera_identifier


def load_existing_profile(
    name: str,
    *,
    recalibrate: bool = False,
) -> CalibrationProfile | None:
    path = get_calibration_path(name)

    logger.debug("Calibration path: %s", path)

    if not path.is_file():
        return None

    try:
        return load_profile(path)
    except ValueError, KeyError, TypeError, RuntimeError:
        if not recalibrate:
            raise

        logger.warning(
            "Existing profile '%s' could not be loaded. Creating a new calibration.",
            name,
        )

        return None


def create_profile(
    name: str,
    monitors: list[str],
    device: CameraDevice,
    camera: cv2.VideoCapture,
    landmarker: FaceLandmarker,
    duration: float = 2.0,
) -> CalibrationProfile:
    from .calibration import calibrate_monitors

    logger.info("Calibrating profile: '%s'.", name)

    calibrations = calibrate_monitors(monitors, camera, landmarker, duration)

    profile = CalibrationProfile(
        camera_identifier=device.identifier,
        camera_name=device.name,
        monitors=calibrations,
    )

    save_profile(get_calibration_path(name), profile)

    logger.info("Calibration complete. Profile '%s' saved.", name)

    return profile


def validate_profile(
    name: str,
    profile: CalibrationProfile,
    device: CameraDevice,
    monitors: list[str],
) -> None:
    if not camera_matches(device, profile):
        raise RuntimeError(
            f"Selected camera '{device.name}' does not match "
            f"calibrated camera '{profile.camera_name}'. "
            "Select another camera or profile, or use --recalibrate."
        )

    if not monitors_match(monitors, profile.monitors):
        raise RuntimeError(
            f"Connected monitors do not match profile '{name}'. "
            "Select another profile or use --recalibrate."
        )
