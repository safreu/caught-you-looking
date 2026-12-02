import json
from pathlib import Path
from unittest.mock import Mock

import pytest

import caught_you_looking.calibration.profiles as profiles_module
from caught_you_looking.calibration.persistence import save_profile
from caught_you_looking.calibration.profiles import load_existing_profile
from caught_you_looking.calibration.types import CalibrationProfile, MonitorCalibration
from caught_you_looking.vision.discovery import CameraDevice
from caught_you_looking.vision.headpose import HeadPose


@pytest.fixture
def profile_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Path:
    path = tmp_path / "default.json"

    monkeypatch.setattr(
        profiles_module,
        "get_calibration_path",
        lambda name: path,
    )

    return path


@pytest.fixture
def profile() -> CalibrationProfile:
    return CalibrationProfile(
        camera_identifier="test-camera",
        camera_name="Test Camera",
        monitors=[],
    )


@pytest.fixture
def calibrations() -> list[MonitorCalibration]:
    return [
        MonitorCalibration(
            name="DP-1",
            pose=HeadPose(pitch=10.0, yaw=20.0, roll=0.0),
        ),
        MonitorCalibration(
            name="HDMI-A-1",
            pose=HeadPose(pitch=-10.0, yaw=-20.0, roll=0.0),
        ),
    ]


def test_camera_matches(profile: CalibrationProfile) -> None:
    device = CameraDevice(
        index=0,
        name="Test Camera",
        path=Path("/dev/video0"),
        identifier="test-camera",
    )

    assert profiles_module.camera_matches(device, profile)


def test_camera_identifier_mismatch(
    profile: CalibrationProfile,
) -> None:
    device = CameraDevice(
        index=0,
        name="Test Camera",
        path=Path("/dev/video0"),
        identifier="different-camera",
    )

    assert not profiles_module.camera_matches(device, profile)


def test_camera_matches_after_index_change(
    profile: CalibrationProfile,
) -> None:
    device = CameraDevice(
        index=4,
        name="Test Camera",
        path=Path("/dev/video4"),
        identifier="test-camera",
    )

    assert profiles_module.camera_matches(device, profile)


def test_camera_matches_after_name_change(
    profile: CalibrationProfile,
) -> None:
    device = CameraDevice(
        index=0,
        name="Renamed Camera",
        path=Path("/dev/video0"),
        identifier="test-camera",
    )

    assert profiles_module.camera_matches(device, profile)


@pytest.mark.parametrize(
    ("monitors", "expected"),
    [
        (["DP-1", "HDMI-A-1"], True),
        (["HDMI-A-1", "DP-1"], True),
        (["DP-1"], False),
        (["DP-1", "HDMI-A-1", "DP-2"], False),
        (["DP-2", "HDMI-A-2"], False),
        ([], False),
    ],
)
def test_monitors_match(
    calibrations: list[MonitorCalibration],
    monitors: list[str],
    expected: bool,
) -> None:
    assert profiles_module.monitors_match(monitors, calibrations) == expected


def test_monitors_matches_empty() -> None:
    assert profiles_module.monitors_match([], [])


def test_load_missing_profile(profile_path: Path) -> None:
    assert load_existing_profile("default", recalibrate=False) is None


def test_load_existing_profile(profile_path: Path) -> None:
    profile = CalibrationProfile(
        camera_identifier="test-camera",
        camera_name="Test Camera",
        monitors=[
            MonitorCalibration(
                name="DP-1",
                pose=HeadPose(pitch=10.0, yaw=20.0, roll=0.0),
            ),
        ],
    )

    save_profile(profile_path, profile)

    assert load_existing_profile("default", recalibrate=False) == profile


def test_load_existing_profile_during_recalibration(
    profile_path: Path,
) -> None:
    profile = CalibrationProfile(
        camera_identifier="test-camera",
        camera_name="Test Camera",
        monitors=[
            MonitorCalibration(
                name="DP-1",
                pose=HeadPose(pitch=10.0, yaw=20.0, roll=0.0),
            ),
        ],
    )

    save_profile(profile_path, profile)

    assert load_existing_profile("default", recalibrate=True) == profile


def test_load_corrupted_profile(profile_path: Path) -> None:
    profile_path.write_text("invalid json", encoding="utf-8")

    with pytest.raises(ValueError):
        load_existing_profile("default", recalibrate=False)


def test_recalibrate_corrupted_profile(
    profile_path: Path,
) -> None:
    profile_path.write_text("invalid json", encoding="utf-8")

    assert load_existing_profile("default", recalibrate=True) is None


def test_recalibrate_legacy_profile(
    profile_path: Path,
) -> None:
    profile_path.write_text(
        '{"monitors": []}',
        encoding="utf-8",
    )

    assert load_existing_profile("default", recalibrate=True) is None


def test_recalibration_does_not_ignore_permission_errors(
    profile_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    profile_path.touch()

    monkeypatch.setattr(
        profiles_module,
        "load_profile",
        Mock(side_effect=PermissionError("Permission denied")),
    )

    with pytest.raises(PermissionError):
        load_existing_profile("default", recalibrate=True)


@pytest.mark.parametrize(
    ("monitors", "expected_error"),
    [
        ([], ValueError),
        (None, TypeError),
        ([{}], KeyError),
        (
            [
                {
                    "name": "",
                    "pose": {
                        "pitch": 10.0,
                        "yaw": 20.0,
                        "roll": 0.0,
                    },
                },
            ],
            ValueError,
        ),
        (
            [
                {
                    "name": "DP-1",
                    "pose": {
                        "pitch": True,
                        "yaw": 20.0,
                        "roll": 0.0,
                    },
                },
            ],
            TypeError,
        ),
    ],
)
@pytest.mark.parametrize("recalibrate", [False, True])
def test_load_existing_invalid_profile(
    profile_path: Path,
    monitors: object,
    expected_error: type[Exception],
    recalibrate: bool,
) -> None:
    data = {
        "camera_identifier": "test-camera",
        "camera_name": "Test Camera",
        "monitors": monitors,
    }

    profile_path.write_text(
        json.dumps(data),
        encoding="utf-8",
    )

    if recalibrate:
        assert load_existing_profile("default", recalibrate=True) is None
    else:
        with pytest.raises(expected_error):
            load_existing_profile("default", recalibrate=False)


def test_recalibration_preserves_invalid_profile(
    profile_path: Path,
) -> None:
    data = {
        "camera_identifier": "test-camera",
        "camera_name": "Test Camera",
        "monitors": [],
    }

    original_content = json.dumps(data)

    profile_path.write_text(
        original_content,
        encoding="utf-8",
    )

    assert load_existing_profile("default", recalibrate=True) is None

    assert profile_path.read_text(encoding="utf-8") == original_content


@pytest.mark.parametrize("recalibrate", [False, True])
def test_load_existing_profile_rejects_directory(
    profile_path: Path,
    recalibrate: bool,
) -> None:
    profile_path.mkdir()

    with pytest.raises(IsADirectoryError):
        load_existing_profile("default", recalibrate=recalibrate)


@pytest.mark.parametrize(
    "error_type",
    [
        PermissionError,
        NotADirectoryError,
        OSError,
    ],
)
@pytest.mark.parametrize("recalibrate", [False, True])
def test_load_existing_profile_propagates_filesystem_errors(
    monkeypatch: pytest.MonkeyPatch,
    profile_path: Path,
    error_type: type[OSError],
    recalibrate: bool,
) -> None:
    def fail_load(path: Path) -> CalibrationProfile:
        raise error_type("Filesystem error")

    monkeypatch.setattr(
        profiles_module,
        "load_profile",
        fail_load,
    )

    with pytest.raises(error_type, match="Filesystem error"):
        load_existing_profile("default", recalibrate=recalibrate)


def test_load_missing_profile_during_recalibration(
    profile_path: Path,
) -> None:
    assert load_existing_profile("default", recalibrate=True) is None

    assert not profile_path.exists()
