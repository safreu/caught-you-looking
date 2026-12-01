import json
from dataclasses import asdict
from pathlib import Path

from caught_you_looking.calibration.profile import CalibrationProfile
from caught_you_looking.vision.headpose import HeadPose

from .calibration import MonitorCalibration


def save_profile(path: Path, profile: CalibrationProfile) -> None:
    data = asdict(profile)

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def load_profile(path: Path) -> CalibrationProfile:
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    monitors = [
        MonitorCalibration(
            name=calibration["name"],
            pose=HeadPose(**calibration["pose"]),
        )
        for calibration in data["monitors"]
    ]

    # Legacy Check, as 0.1.0 used a different format
    if "camera_identifier" not in data or "camera_name" not in data:
        raise RuntimeError(
            "Calibration profile does not contain camera information. "
            "Use --recalibrate to update the profile."
        )

    return CalibrationProfile(
        camera_identifier=data["camera_identifier"],
        camera_name=data["camera_name"],
        monitors=monitors,
    )
