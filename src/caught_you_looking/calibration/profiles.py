from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import cv2
    from mediapipe.tasks.python.vision.face_landmarker import (
        FaceLandmarker,
    )

    from .calibration import MonitorCalibration

from caught_you_looking.paths import get_calibration_path, get_calibrations_dir


def resolve_calibrations(
    profile: str,
    monitors: list[str],
    camera: cv2.VideoCapture,
    landmarker: FaceLandmarker,
    *,
    recalibrate: bool = False,
    duration: float = 2.0,
) -> list[MonitorCalibration]:
    from .calibration import calibrate_monitors
    from .persistence import load_calibrations, save_calibrations

    calibration_path = get_calibration_path(profile)

    if recalibrate or not calibration_path.is_file():
        calibrations = calibrate_monitors(monitors, camera, landmarker, duration)

        save_calibrations(calibration_path, calibrations)

        return calibrations

    calibrations = load_calibrations(calibration_path)

    if not calibration_matches(monitors, calibrations):
        raise RuntimeError(
            f"Connected monitors do not match profile `{profile}`. "
            "Select another profile or use `--recalibrate`."
        )

    return calibrations


def list_profiles() -> list[str]:
    directory = get_calibrations_dir()

    return sorted(path.stem for path in directory.glob("*.json") if path.is_file())


def calibration_matches(
    monitors: list[str], calibrations: list[MonitorCalibration]
) -> bool:
    calibrated = {calibration.name for calibration in calibrations}
    connected = set(monitors)
    return calibrated == connected
