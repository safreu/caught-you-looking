from typing import TYPE_CHECKING

from .discovery import find_camera_by_identifier, resolve_camera

if TYPE_CHECKING:
    from caught_you_looking.calibration.types import CalibrationProfile

    from .discovery import CameraDevice


def select_camera(
    cameras: list[CameraDevice],
    index: int | None,
    profile: CalibrationProfile | None,
) -> CameraDevice:
    if not cameras:
        raise RuntimeError("No available cameras found")

    if index is not None:
        return resolve_camera(cameras, index)

    if profile is not None:
        camera = find_camera_by_identifier(cameras, profile.camera_identifier)

        if camera is None:
            raise RuntimeError(
                f"Calibrated camera '{profile.camera_name}' is not available. "
                "Connect the camera or select another camera using "
                "--camera and --recalibrate."
            )

        return camera

    return cameras[0]
