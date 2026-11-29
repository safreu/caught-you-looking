import os
from pathlib import Path


def get_data_dir() -> Path:
    fallback = Path.home() / ".local" / "share"
    xdg = os.environ.get("XDG_DATA_HOME")

    if xdg and Path(xdg).is_absolute():
        return Path(xdg) / "cyl"

    return fallback / "cyl"


def get_calibrations_dir() -> Path:
    return get_data_dir() / "calibrations"


def get_model_dir() -> Path:
    return get_data_dir() / "models"


def get_calibration_path(profile: str = "default") -> Path:
    return get_calibrations_dir() / f"{profile}.json"


def get_model_path() -> Path:
    return get_model_dir() / "face_landmarker.task"
