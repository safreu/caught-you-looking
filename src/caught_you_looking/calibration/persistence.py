import json
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile

from caught_you_looking.vision.headpose import HeadPose

from .types import CalibrationProfile, MonitorCalibration
from .validation import require_finite_number, require_non_empty_string


def save_profile(path: Path, profile: CalibrationProfile) -> None:
    data = asdict(profile)
    path.parent.mkdir(parents=True, exist_ok=True)

    temp_path: Path | None = None

    try:
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as file:
            temp_path = Path(file.name)
            json.dump(data, file, indent=4)

        temp_path.replace(path)

    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def load_profile(path: Path) -> CalibrationProfile:
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return _deserialize_profile(data)


def _deserialize_head_pose(data: object) -> HeadPose:
    if not isinstance(data, dict):
        raise TypeError("Head pose must be an object.")

    return HeadPose(
        pitch=require_finite_number(data["pitch"], "pitch"),
        yaw=require_finite_number(data["yaw"], "yaw"),
        roll=require_finite_number(data["roll"], "roll"),
    )


def _deserialize_monitor_calibration(data: object) -> MonitorCalibration:
    if not isinstance(data, dict):
        raise TypeError("Monitor calibration must be an object.")

    return MonitorCalibration(
        name=require_non_empty_string(data["name"], "monitor.name"),
        pose=_deserialize_head_pose(data["pose"]),
    )


def _deserialize_profile(data: object) -> CalibrationProfile:
    if not isinstance(data, dict):
        raise TypeError("Calibration profile must be an object.")

    # Legacy compatibility with v0.1.0
    if "camera_identifier" not in data or "camera_name" not in data:
        raise RuntimeError(
            "Calibration profile does not contain camera information. "
            "Use --recalibrate to update the profile."
        )

    camera_identifier = require_non_empty_string(
        data["camera_identifier"], "camera_identifier"
    )

    camera_name = require_non_empty_string(data["camera_name"], "camera_name")

    raw_monitors = data["monitors"]

    if not isinstance(raw_monitors, list):
        raise TypeError("'monitors' must be a list.")

    if not raw_monitors:
        raise ValueError("At least one monitor calibration is required.")

    monitors = [_deserialize_monitor_calibration(monitor) for monitor in raw_monitors]

    names = {monitor.name for monitor in monitors}

    if len(names) != len(monitors):
        raise ValueError("Monitor names must be unique.")

    return CalibrationProfile(
        camera_identifier=camera_identifier,
        camera_name=camera_name,
        monitors=monitors,
    )
