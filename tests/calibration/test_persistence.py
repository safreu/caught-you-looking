import json
from pathlib import Path

import pytest

from caught_you_looking.calibration.calibration import MonitorCalibration
from caught_you_looking.calibration.persistence import (
    load_calibrations,
    save_calibrations,
)
from caught_you_looking.vision.headpose import HeadPose


@pytest.fixture
def calibrations() -> list[MonitorCalibration]:
    return [
        MonitorCalibration("DP-1", HeadPose(10.0, 40.0, 5.0)),
        MonitorCalibration("DP-2", HeadPose(-5.0, 0.0, -2.0)),
        MonitorCalibration("DP-3", HeadPose(15.0, -40.0, 3.0)),
    ]


def test_save_calibrations(
    tmp_path: Path,
    calibrations: list[MonitorCalibration],
) -> None:
    path = tmp_path / "default.json"

    save_calibrations(path, calibrations)

    assert path.is_file()


def test_save_creates_parent_directories(
    tmp_path: Path,
    calibrations: list[MonitorCalibration],
) -> None:
    path = tmp_path / "nested" / "calibrations" / "default.json"

    save_calibrations(path, calibrations)

    assert path.is_file()


def test_save_json_structure(tmp_path: Path) -> None:
    path = tmp_path / "default.json"

    calibrations = [
        MonitorCalibration("DP-1", HeadPose(10.0, 20.0, 30.0)),
    ]

    save_calibrations(path, calibrations)

    data = json.loads(path.read_text(encoding="utf-8"))

    assert data == {
        "monitors": [
            {
                "name": "DP-1",
                "pose": {
                    "pitch": 10.0,
                    "yaw": 20.0,
                    "roll": 30.0,
                },
            },
        ],
    }


def test_calibration_roundtrip(
    tmp_path: Path,
    calibrations: list[MonitorCalibration],
) -> None:
    path = tmp_path / "default.json"

    save_calibrations(path, calibrations)
    loaded = load_calibrations(path)

    assert loaded == calibrations


def test_empty_calibration_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "default.json"

    save_calibrations(path, [])

    assert load_calibrations(path) == []


def test_save_overwrites_existing_calibration(
    tmp_path: Path,
    calibrations: list[MonitorCalibration],
) -> None:
    path = tmp_path / "default.json"

    save_calibrations(path, calibrations)

    replacement = [
        MonitorCalibration("HDMI-A-1", HeadPose(0.0, 0.0, 0.0)),
    ]

    save_calibrations(path, replacement)

    assert load_calibrations(path) == replacement


def test_load_nonexistent_file(tmp_path: Path) -> None:
    path = tmp_path / "nonexistent.json"

    with pytest.raises(FileNotFoundError):
        load_calibrations(path)


def test_load_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "invalid.json"
    path.write_text("invalid json", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        load_calibrations(path)


def test_load_missing_monitors(tmp_path: Path) -> None:
    path = tmp_path / "invalid.json"
    path.write_text("{}", encoding="utf-8")

    with pytest.raises(KeyError):
        load_calibrations(path)
