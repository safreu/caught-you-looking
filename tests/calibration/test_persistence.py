import json
from pathlib import Path
from unittest.mock import Mock

import pytest

import caught_you_looking.calibration.persistence as persistence_module
from caught_you_looking.calibration.persistence import load_profile, save_profile
from caught_you_looking.calibration.types import CalibrationProfile, MonitorCalibration
from caught_you_looking.vision.headpose import HeadPose


@pytest.fixture
def profile() -> CalibrationProfile:
    return CalibrationProfile(
        camera_identifier="/dev/v4l/by-id/test-camera",
        camera_name="Test Camera",
        monitors=[
            MonitorCalibration(
                name="DP-1",
                pose=HeadPose(pitch=10.0, yaw=20.0, roll=0.0),
            ),
            MonitorCalibration(
                name="HDMI-A-1",
                pose=HeadPose(pitch=-10.0, yaw=-20.0, roll=5.0),
            ),
        ],
    )


def test_save_profile_creates_file(tmp_path: Path, profile: CalibrationProfile) -> None:
    path = tmp_path / "default.json"

    save_profile(path, profile)

    assert path.is_file()


def test_save_profile_creates_parent_directories(
    tmp_path: Path, profile: CalibrationProfile
) -> None:
    path = tmp_path / "nested" / "calibrations" / "default.json"

    save_profile(path, profile)

    assert path.is_file()


def test_save_profile_json_structure(
    tmp_path: Path, profile: CalibrationProfile
) -> None:
    path = tmp_path / "default.json"

    save_profile(path, profile)

    data = json.loads(path.read_text(encoding="utf-8"))

    assert data == {
        "camera_identifier": "/dev/v4l/by-id/test-camera",
        "camera_name": "Test Camera",
        "monitors": [
            {
                "name": "DP-1",
                "pose": {
                    "pitch": 10.0,
                    "yaw": 20.0,
                    "roll": 0.0,
                },
            },
            {
                "name": "HDMI-A-1",
                "pose": {
                    "pitch": -10.0,
                    "yaw": -20.0,
                    "roll": 5.0,
                },
            },
        ],
    }


def test_profile_roundtrip(tmp_path: Path, profile: CalibrationProfile) -> None:
    path = tmp_path / "default.json"

    save_profile(path, profile)

    assert load_profile(path) == profile


def test_profile_with_empty_monitors(tmp_path: Path) -> None:
    path = tmp_path / "default.json"

    profile = CalibrationProfile(
        camera_identifier="test-camera",
        camera_name="Test Camera",
        monitors=[],
    )

    save_profile(path, profile)

    assert load_profile(path) == profile


def test_save_profile_overwrites_existing_file(
    tmp_path: Path, profile: CalibrationProfile
) -> None:
    path = tmp_path / "default.json"

    save_profile(path, profile)

    updated_profile = CalibrationProfile(
        camera_identifier="another-camera",
        camera_name="Another Camera",
        monitors=[],
    )

    save_profile(path, updated_profile)

    assert load_profile(path) == updated_profile


def test_load_nonexistent_profile(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_profile(tmp_path / "missing.json")


def test_load_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "default.json"
    path.write_text("invalid json", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        load_profile(path)


def test_load_profile_without_monitors(tmp_path: Path) -> None:
    path = tmp_path / "default.json"

    path.write_text(
        json.dumps(
            {
                "camera_identifier": "test-camera",
                "camera_name": "Test Camera",
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(KeyError):
        load_profile(path)


def test_load_legacy_profile(tmp_path: Path) -> None:
    path = tmp_path / "default.json"

    path.write_text(
        json.dumps(
            {
                "monitors": [
                    {
                        "name": "DP-1",
                        "pose": {
                            "pitch": 10.0,
                            "yaw": 20.0,
                            "roll": 0.0,
                        },
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(RuntimeError, match="--recalibrate"):
        load_profile(path)


@pytest.mark.parametrize(
    "missing_field",
    ["camera_identifier", "camera_name"],
)
def test_load_profile_with_missing_camera_information(
    tmp_path: Path, missing_field: str
) -> None:
    path = tmp_path / "default.json"

    data = {
        "camera_identifier": "test-camera",
        "camera_name": "Test Camera",
        "monitors": [],
    }

    del data[missing_field]

    path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(RuntimeError, match="--recalibrate"):
        load_profile(path)


def test_save_profile_removes_temporary_file(
    tmp_path: Path,
    profile: CalibrationProfile,
) -> None:
    path = tmp_path / "profile.json"

    save_profile(path, profile)

    assert list(tmp_path.iterdir()) == [path]


def test_save_profile_preserves_existing_file_on_failure(
    tmp_path: Path,
    profile: CalibrationProfile,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "profile.json"

    save_profile(path, profile)
    original_content = path.read_bytes()

    monkeypatch.setattr(
        persistence_module.json,
        "dump",
        Mock(side_effect=OSError("Write failed")),
    )

    with pytest.raises(OSError, match="Write failed"):
        save_profile(path, profile)

    assert path.read_bytes() == original_content
    assert list(tmp_path.iterdir()) == [path]


def test_save_profile_cleans_up_after_failed_write(
    tmp_path: Path,
    profile: CalibrationProfile,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "profile.json"

    monkeypatch.setattr(
        persistence_module.json,
        "dump",
        Mock(side_effect=OSError("Write failed")),
    )

    with pytest.raises(OSError, match="Write failed"):
        save_profile(path, profile)

    assert not path.exists()
    assert list(tmp_path.iterdir()) == []
