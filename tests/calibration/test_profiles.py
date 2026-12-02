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
    assert load_existing_profile("default") is None


def test_load_existing_profile(profile_path: Path) -> None:
    profile = CalibrationProfile(
        camera_identifier="test-camera",
        camera_name="Test Camera",
        monitors=[],
    )

    save_profile(profile_path, profile)

    assert load_existing_profile("default") == profile


def test_load_existing_profile_during_recalibration(
    profile_path: Path,
) -> None:
    profile = CalibrationProfile(
        camera_identifier="test-camera",
        camera_name="Test Camera",
        monitors=[],
    )

    save_profile(profile_path, profile)

    assert load_existing_profile("default", recalibrate=True) == profile


def test_load_corrupted_profile(profile_path: Path) -> None:
    profile_path.write_text("invalid json", encoding="utf-8")

    with pytest.raises(ValueError):
        load_existing_profile("default")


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
