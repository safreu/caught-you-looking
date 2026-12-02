from pathlib import Path

import pytest

from caught_you_looking.calibration.types import CalibrationProfile
from caught_you_looking.vision.discovery import CameraDevice
from caught_you_looking.vision.selection import select_camera


@pytest.fixture
def cameras() -> list[CameraDevice]:
    return [
        CameraDevice(
            index=0,
            name="Integrated Camera",
            path=Path("/dev/video0"),
            identifier="/dev/v4l/by-id/integrated",
        ),
        CameraDevice(
            index=2,
            name="External Camera",
            path=Path("/dev/video2"),
            identifier="/dev/v4l/by-id/external",
        ),
    ]


@pytest.fixture
def profile() -> CalibrationProfile:
    return CalibrationProfile(
        camera_identifier="/dev/v4l/by-id/external",
        camera_name="External Camera",
        monitors=[],
    )


def test_select_camera_without_available_devices() -> None:
    with pytest.raises(RuntimeError, match="No available cameras"):
        select_camera([], None, None)


def test_select_first_available_camera(
    cameras: list[CameraDevice],
) -> None:
    assert select_camera(cameras, None, None) == cameras[0]


def test_select_explicit_camera(
    cameras: list[CameraDevice],
) -> None:
    assert select_camera(cameras, 2, None) == cameras[1]


def test_select_invalid_explicit_camera(
    cameras: list[CameraDevice],
) -> None:
    with pytest.raises(RuntimeError, match="--list-cameras"):
        select_camera(cameras, 999, None)


def test_select_calibrated_camera(
    cameras: list[CameraDevice],
    profile: CalibrationProfile,
) -> None:
    assert select_camera(cameras, None, profile) == cameras[1]


def test_explicit_camera_overrides_profile(
    cameras: list[CameraDevice],
    profile: CalibrationProfile,
) -> None:
    assert select_camera(cameras, 0, profile) == cameras[0]


def test_calibrated_camera_is_unavailable(
    cameras: list[CameraDevice],
    profile: CalibrationProfile,
) -> None:
    with pytest.raises(RuntimeError, match="is not available"):
        select_camera([cameras[0]], None, profile)


def test_explicit_camera_when_calibrated_camera_is_unavailable(
    cameras: list[CameraDevice],
    profile: CalibrationProfile,
) -> None:
    assert select_camera([cameras[0]], 0, profile) == cameras[0]


def test_select_camera_after_device_index_changes(
    profile: CalibrationProfile,
) -> None:
    camera = CameraDevice(
        index=6,
        name="External Camera",
        path=Path("/dev/video6"),
        identifier=profile.camera_identifier,
    )

    assert select_camera([camera], None, profile) == camera


def test_select_first_camera_without_index_zero(
    cameras: list[CameraDevice],
) -> None:
    assert select_camera([cameras[1]], None, None) == cameras[1]
