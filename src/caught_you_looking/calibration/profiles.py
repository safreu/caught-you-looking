import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import cv2
    from mediapipe.tasks.python.vision.face_landmarker import FaceLandmarker

    from caught_you_looking.vision.camera import CameraDevice

    from .calibration import MonitorCalibration
    from .profile import CalibrationProfile

from caught_you_looking.paths import get_calibration_path, get_calibrations_dir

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
    from .calibration import calibrate_monitors
    from .persistence import load_profile, save_profile
    from .profile import CalibrationProfile

    calibration_path = get_calibration_path(profile)
    logger.debug("Calibration path: %s", calibration_path)

    if recalibrate or not calibration_path.is_file():
        logger.info("Calibrating profile '%s'.", profile)
        calibrations = calibrate_monitors(monitors, camera, landmarker, duration)

        calibration_profile = CalibrationProfile(
            camera_identifier=device.identifier,
            camera_name=device.name,
            monitors=calibrations,
        )

        save_profile(calibration_path, calibration_profile)
        logger.info("Calibration complete. Profile '%s' saved.", profile)

        return calibration_profile

    calibration_profile = load_profile(calibration_path)

    if not camera_matches(device, calibration_profile):
        raise RuntimeError(
            f"Selected camera '{device.name}' does not match "
            f"calibrated camera '{calibration_profile.camera_name}'. "
            "Select another camera or profile, or use --recalibrate."
        )

    if not calibration_matches(monitors, calibration_profile.monitors):
        raise RuntimeError(
            f"Connected monitors do not match profile `{profile}`. "
            "Select another profile or use `--recalibrate`."
        )

    logger.info("Loaded calibration profile '%s'.", profile)
    return calibration_profile


def list_profiles() -> list[str]:
    directory = get_calibrations_dir()

    return sorted(path.stem for path in directory.glob("*.json") if path.is_file())


def calibration_matches(
    monitors: list[str], calibrations: list[MonitorCalibration]
) -> bool:
    calibrated = {calibration.name for calibration in calibrations}
    connected = set(monitors)
    return calibrated == connected


def camera_matches(device: CameraDevice, profile: CalibrationProfile) -> bool:
    return device.identifier == profile.camera_identifier
