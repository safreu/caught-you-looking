import os
from pathlib import Path


def get_data_dir() -> Path:
    fallback = Path.home() / ".local" / "share"
    xdg_data = os.environ.get("XDG_DATA_HOME")

    if xdg_data and Path(xdg_data).is_absolute():
        return Path(xdg_data) / "cyl"

    return fallback / "cyl"


def get_calibrations_dir() -> Path:
    return get_data_dir() / "calibrations"


def get_model_dir() -> Path:
    return get_data_dir() / "models"


def get_calibration_path(profile: str) -> Path:
    return get_calibrations_dir() / f"{profile}.json"


def get_model_path() -> Path:
    return get_model_dir() / "face_landmarker.task"


def get_config_dir() -> Path:
    xdg_config = os.environ.get("XDG_CONFIG_HOME")

    if xdg_config and Path(xdg_config).is_absolute():
        return Path(xdg_config) / "cyl"

    return Path.home() / ".config" / "cyl"


def get_config_path() -> Path:
    return get_config_dir() / "config.toml"
