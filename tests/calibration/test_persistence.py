import json
from pathlib import Path
from typing import Any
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


def test_load_profile_rejects_empty_monitors(tmp_path: Path) -> None:
    path = tmp_path / "default.json"

    profile = CalibrationProfile(
        camera_identifier="test-camera",
        camera_name="Test Camera",
        monitors=[],
    )

    save_profile(path, profile)

    with pytest.raises(
        ValueError, match="At least one monitor calibration is required"
    ):
        load_profile(path)


def test_save_profile_overwrites_existing_file(
    tmp_path: Path, profile: CalibrationProfile
) -> None:
    path = tmp_path / "default.json"

    save_profile(path, profile)

    updated_profile = CalibrationProfile(
        camera_identifier="another-camera",
        camera_name="Another Camera",
        monitors=profile.monitors,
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


@pytest.fixture
def profile_data() -> dict[str, Any]:
    return {
        "camera_identifier": "test-camera",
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
        ],
    }


@pytest.mark.parametrize("data", [None, [], "profile", 42, True])
def test_load_profile_rejects_invalid_root(tmp_path: Path, data: object) -> None:
    path = tmp_path / "default.json"
    path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(TypeError, match="Calibration profile"):
        load_profile(path)


@pytest.mark.parametrize("value", [None, {}, "DP-1", 42, True])
def test_load_profile_rejects_invalid_monitors_type(
    tmp_path: Path,
    profile_data: dict[str, Any],
    value: object,
) -> None:
    path = tmp_path / "default.json"
    profile_data["monitors"] = value
    path.write_text(json.dumps(profile_data), encoding="utf-8")

    with pytest.raises(TypeError, match="monitors"):
        load_profile(path)


@pytest.mark.parametrize("field", ["camera_identifier", "camera_name"])
@pytest.mark.parametrize("value", [None, 42, True, [], {}])
def test_load_profile_rejects_invalid_camera_field_type(
    tmp_path: Path,
    profile_data: dict[str, Any],
    field: str,
    value: object,
) -> None:
    path = tmp_path / "default.json"
    profile_data[field] = value
    path.write_text(json.dumps(profile_data), encoding="utf-8")

    with pytest.raises(TypeError, match=field):
        load_profile(path)


@pytest.mark.parametrize("field", ["camera_identifier", "camera_name"])
@pytest.mark.parametrize("value", ["", " ", "\t"])
def test_load_profile_rejects_empty_camera_field(
    tmp_path: Path,
    profile_data: dict[str, Any],
    field: str,
    value: str,
) -> None:
    path = tmp_path / "default.json"
    profile_data[field] = value
    path.write_text(json.dumps(profile_data), encoding="utf-8")

    with pytest.raises(ValueError, match=field):
        load_profile(path)


@pytest.mark.parametrize("value", [None, [], "DP-1", 42, True])
def test_load_profile_rejects_invalid_monitor_type(
    tmp_path: Path,
    profile_data: dict[str, Any],
    value: object,
) -> None:
    path = tmp_path / "default.json"
    profile_data["monitors"] = [value]
    path.write_text(json.dumps(profile_data), encoding="utf-8")

    with pytest.raises(TypeError, match="Monitor calibration"):
        load_profile(path)


@pytest.mark.parametrize("value", [None, 42, True, [], {}])
def test_load_profile_rejects_invalid_monitor_name_type(
    tmp_path: Path,
    profile_data: dict[str, Any],
    value: object,
) -> None:
    path = tmp_path / "default.json"
    profile_data["monitors"][0]["name"] = value
    path.write_text(json.dumps(profile_data), encoding="utf-8")

    with pytest.raises(TypeError, match="monitor.name"):
        load_profile(path)


@pytest.mark.parametrize("value", ["", " ", "\t"])
def test_load_profile_rejects_empty_monitor_name(
    tmp_path: Path,
    profile_data: dict[str, Any],
    value: str,
) -> None:
    path = tmp_path / "default.json"
    profile_data["monitors"][0]["name"] = value
    path.write_text(json.dumps(profile_data), encoding="utf-8")

    with pytest.raises(ValueError, match="monitor.name"):
        load_profile(path)


def test_load_profile_rejects_duplicate_monitor_names(
    tmp_path: Path,
    profile_data: dict[str, Any],
) -> None:
    path = tmp_path / "default.json"

    profile_data["monitors"].append(
        {
            "name": "DP-1",
            "pose": {
                "pitch": -10.0,
                "yaw": -20.0,
                "roll": 5.0,
            },
        }
    )

    path.write_text(json.dumps(profile_data), encoding="utf-8")

    with pytest.raises(ValueError, match="Monitor names must be unique"):
        load_profile(path)


@pytest.mark.parametrize("value", [None, [], "pose", 42, True])
def test_load_profile_rejects_invalid_pose_type(
    tmp_path: Path,
    profile_data: dict[str, Any],
    value: object,
) -> None:
    path = tmp_path / "default.json"
    profile_data["monitors"][0]["pose"] = value
    path.write_text(json.dumps(profile_data), encoding="utf-8")

    with pytest.raises(TypeError, match="Head pose"):
        load_profile(path)


@pytest.mark.parametrize("field", ["pitch", "yaw", "roll"])
@pytest.mark.parametrize("value", [None, "10.0", True, False, [], {}])
def test_load_profile_rejects_invalid_angle_type(
    tmp_path: Path,
    profile_data: dict[str, Any],
    field: str,
    value: object,
) -> None:
    path = tmp_path / "default.json"
    profile_data["monitors"][0]["pose"][field] = value
    path.write_text(json.dumps(profile_data), encoding="utf-8")

    with pytest.raises(TypeError, match=field):
        load_profile(path)


@pytest.mark.parametrize("field", ["pitch", "yaw", "roll"])
@pytest.mark.parametrize(
    "value",
    [float("nan"), float("inf"), float("-inf"), 10**400],
)
def test_load_profile_rejects_invalid_angle_value(
    tmp_path: Path,
    profile_data: dict[str, Any],
    field: str,
    value: float,
) -> None:
    path = tmp_path / "default.json"
    profile_data["monitors"][0]["pose"][field] = value
    path.write_text(json.dumps(profile_data), encoding="utf-8")

    with pytest.raises(ValueError, match=field):
        load_profile(path)


@pytest.mark.parametrize("field", ["name", "pose"])
def test_load_profile_rejects_missing_monitor_field(
    tmp_path: Path,
    profile_data: dict[str, Any],
    field: str,
) -> None:
    path = tmp_path / "default.json"
    del profile_data["monitors"][0][field]
    path.write_text(json.dumps(profile_data), encoding="utf-8")

    with pytest.raises(KeyError, match=field):
        load_profile(path)


@pytest.mark.parametrize("field", ["pitch", "yaw", "roll"])
def test_load_profile_rejects_missing_angle(
    tmp_path: Path,
    profile_data: dict[str, Any],
    field: str,
) -> None:
    path = tmp_path / "default.json"
    del profile_data["monitors"][0]["pose"][field]
    path.write_text(json.dumps(profile_data), encoding="utf-8")

    with pytest.raises(KeyError, match=field):
        load_profile(path)


def test_load_profile_accepts_integer_angles(
    tmp_path: Path,
    profile_data: dict[str, Any],
) -> None:
    path = tmp_path / "default.json"

    profile_data["monitors"][0]["pose"] = {
        "pitch": 10,
        "yaw": -20,
        "roll": 0,
    }

    path.write_text(json.dumps(profile_data), encoding="utf-8")

    profile = load_profile(path)
    pose = profile.monitors[0].pose

    assert pose == HeadPose(pitch=10.0, yaw=-20.0, roll=0.0)
    assert isinstance(pose.pitch, float)
    assert isinstance(pose.yaw, float)
    assert isinstance(pose.roll, float)


def test_load_profile_preserves_strings(
    tmp_path: Path,
    profile_data: dict[str, Any],
) -> None:
    path = tmp_path / "default.json"

    profile_data["camera_name"] = " Test Camera "
    profile_data["monitors"][0]["name"] = " DP-1 "

    path.write_text(json.dumps(profile_data), encoding="utf-8")

    profile = load_profile(path)

    assert profile.camera_name == " Test Camera "
    assert profile.monitors[0].name == " DP-1 "
