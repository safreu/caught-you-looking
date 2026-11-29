import json
from dataclasses import asdict
from pathlib import Path

from caught_you_looking.calibration import MonitorCalibration
from caught_you_looking.headpose import HeadPose


def save_calibrations(path: Path, calibrations: list[MonitorCalibration]) -> None:
    data = {"monitors": [asdict(calibration) for calibration in calibrations]}

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def load_calibrations(path: Path) -> list[MonitorCalibration]:
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return [
        MonitorCalibration(
            name=calibration["name"],
            pose=HeadPose(**calibration["pose"]),
        )
        for calibration in data["monitors"]
    ]
