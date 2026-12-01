from pathlib import Path

import pytest

from caught_you_looking.calibration.profile import CalibrationProfile
from caught_you_looking.calibration.profiles import camera_matches
from caught_you_looking.vision.camera import CameraDevice


@pytest.fixture
def profile() -> CalibrationProfile:
    return CalibrationProfile(
        camera_identifier="test-camera",
        camera_name="Test Camera",
        monitors=[],
    )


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
