from pathlib import Path

import pytest

from caught_you_looking.calibration.profiles import camera_matches, monitors_matches
from caught_you_looking.calibration.types import CalibrationProfile, MonitorCalibration
from caught_you_looking.vision.discovery import CameraDevice
from caught_you_looking.vision.headpose import HeadPose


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

    assert camera_matches(device, profile)


def test_camera_identifier_mismatch(
    profile: CalibrationProfile,
) -> None:
    device = CameraDevice(
        index=0,
        name="Test Camera",
        path=Path("/dev/video0"),
        identifier="different-camera",
    )

    assert not camera_matches(device, profile)


def test_camera_matches_after_index_change(
    profile: CalibrationProfile,
) -> None:
    device = CameraDevice(
        index=4,
        name="Test Camera",
        path=Path("/dev/video4"),
        identifier="test-camera",
    )

    assert camera_matches(device, profile)


def test_camera_matches_after_name_change(
    profile: CalibrationProfile,
) -> None:
    device = CameraDevice(
        index=0,
        name="Renamed Camera",
        path=Path("/dev/video0"),
        identifier="test-camera",
    )

    assert camera_matches(device, profile)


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
    assert monitors_matches(monitors, calibrations) == expected


def test_monitors_matches_empty() -> None:
    assert monitors_matches([], [])
