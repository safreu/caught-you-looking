from pathlib import Path
from types import SimpleNamespace
from typing import cast
from unittest.mock import Mock

import pytest

import caught_you_looking.vision.camera as camera_module
from caught_you_looking.vision.camera import (
    CameraDevice,
    discover_cameras,
    open_camera,
    resolve_camera,
    resolve_camera_identifier,
)


@pytest.fixture
def device_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    by_id = tmp_path / "by-id"
    by_path = tmp_path / "by-path"

    by_id.mkdir()
    by_path.mkdir()

    device = tmp_path / "video0"
    device.touch()

    def mock_path(value: str) -> Path:
        if value == "/dev/v4l/by-id":
            return by_id
        if value == "/dev/v4l/by-path":
            return by_path

        return Path(value)

    monkeypatch.setattr(camera_module, "Path", mock_path)

    return SimpleNamespace(
        by_id=by_id,
        by_path=by_path,
        device=device,
    )


def test_resolve_identifier_by_id(device_paths: SimpleNamespace) -> None:
    identifier = device_paths.by_id / "test-camera"
    identifier.symlink_to(device_paths.device)

    assert resolve_camera_identifier(device_paths.device) == str(identifier)


def test_resolve_identifier_by_path(device_paths: SimpleNamespace) -> None:
    identifier = device_paths.by_path / "test-camera"
    identifier.symlink_to(device_paths.device)

    assert resolve_camera_identifier(device_paths.device) == str(identifier)


def test_identifier_prefers_by_id(device_paths: SimpleNamespace) -> None:
    by_id = device_paths.by_id / "test-camera"
    by_path = device_paths.by_path / "test-camera"

    by_id.symlink_to(device_paths.device)
    by_path.symlink_to(device_paths.device)

    assert resolve_camera_identifier(device_paths.device) == str(by_id)


def test_identifier_ignores_unrelated_symlink(
    device_paths: SimpleNamespace,
) -> None:
    other_device = device_paths.device.parent / "video1"
    other_device.touch()

    unrelated = device_paths.by_id / "unrelated-camera"
    unrelated.symlink_to(other_device)

    assert resolve_camera_identifier(device_paths.device) == str(device_paths.device)


def test_identifier_ignores_regular_files(
    device_paths: SimpleNamespace,
) -> None:
    (device_paths.by_id / "regular-file").touch()

    assert resolve_camera_identifier(device_paths.device) == str(device_paths.device)


def test_identifier_fallback(
    device_paths: SimpleNamespace,
    caplog: pytest.LogCaptureFixture,
) -> None:
    assert resolve_camera_identifier(device_paths.device) == str(device_paths.device)

    assert "No persistent identifier found" in caplog.text


def test_identifier_missing_directories(
    device_paths: SimpleNamespace,
) -> None:
    device_paths.by_id.rmdir()
    device_paths.by_path.rmdir()

    assert resolve_camera_identifier(device_paths.device) == str(device_paths.device)


def test_discover_cameras_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        camera_module,
        "enumerate_cameras",
        lambda backend: [],
    )

    assert discover_cameras() == []


def test_discover_cameras(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cameras = [
        SimpleNamespace(
            index=0,
            name="Integrated Camera",
            path="/dev/video0",
        ),
        SimpleNamespace(
            index=2,
            name="External Camera",
            path="/dev/video2",
        ),
    ]

    enumerate_mock = Mock(return_value=cameras)

    monkeypatch.setattr(camera_module, "enumerate_cameras", enumerate_mock)
    monkeypatch.setattr(
        camera_module,
        "resolve_camera_identifier",
        lambda path: f"identifier-{path.name}",
    )

    assert discover_cameras() == [
        CameraDevice(
            index=0,
            name="Integrated Camera",
            path=Path("/dev/video0"),
            identifier="identifier-video0",
        ),
        CameraDevice(
            index=2,
            name="External Camera",
            path=Path("/dev/video2"),
            identifier="identifier-video2",
        ),
    ]

    enumerate_mock.assert_called_once_with(camera_module.cv2.CAP_V4L2)


def test_discover_cameras_sorted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cameras = [
        SimpleNamespace(index=4, name="Camera 4", path="/dev/video4"),
        SimpleNamespace(index=0, name="Camera 0", path="/dev/video0"),
        SimpleNamespace(index=2, name="Camera 2", path="/dev/video2"),
    ]

    monkeypatch.setattr(camera_module, "enumerate_cameras", lambda backend: cameras)
    monkeypatch.setattr(camera_module, "resolve_camera_identifier", str)

    assert [camera.index for camera in discover_cameras()] == [0, 2, 4]


def test_discover_cameras_skips_missing_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cameras = [
        SimpleNamespace(index=0, name="Invalid Camera", path=None),
        SimpleNamespace(index=2, name="Valid Camera", path="/dev/video2"),
    ]

    monkeypatch.setattr(camera_module, "enumerate_cameras", lambda backend: cameras)
    monkeypatch.setattr(camera_module, "resolve_camera_identifier", str)

    devices = discover_cameras()

    assert len(devices) == 1
    assert devices[0].index == 2


@pytest.fixture
def available_cameras(
    monkeypatch: pytest.MonkeyPatch,
) -> list[CameraDevice]:
    cameras = [
        CameraDevice(
            index=0,
            name="Integrated Camera",
            path=Path("/dev/video0"),
            identifier="integrated-camera",
        ),
        CameraDevice(
            index=2,
            name="External Camera",
            path=Path("/dev/video2"),
            identifier="external-camera",
        ),
    ]

    monkeypatch.setattr(camera_module, "discover_cameras", lambda: cameras)

    return cameras


def test_resolve_first_camera(
    available_cameras: list[CameraDevice],
) -> None:
    assert resolve_camera(0) == available_cameras[0]


def test_resolve_second_camera(
    available_cameras: list[CameraDevice],
) -> None:
    assert resolve_camera(2) == available_cameras[1]


def test_resolve_unavailable_camera(
    available_cameras: list[CameraDevice],
) -> None:
    with pytest.raises(RuntimeError, match="--list-cameras"):
        resolve_camera(999)


def test_resolve_camera_without_available_devices(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(camera_module, "discover_cameras", list)

    with pytest.raises(RuntimeError, match="--list-cameras"):
        resolve_camera(0)


@pytest.fixture
def capture(
    monkeypatch: pytest.MonkeyPatch,
) -> Mock:
    camera = Mock()
    camera.isOpened.return_value = True
    camera.set.return_value = True
    camera.get.return_value = 15.0

    monkeypatch.setattr(
        camera_module.cv2,
        "VideoCapture",
        Mock(return_value=camera),
    )

    return camera


def test_open_camera(capture: Mock) -> None:
    with open_camera(0, 15) as camera:
        assert camera is capture
        capture.release.assert_not_called()

    capture.release.assert_called_once()


def test_open_camera_uses_selected_device(capture: Mock) -> None:
    with open_camera(2):
        constructor = cast(Mock, camera_module.cv2.VideoCapture)
        constructor.assert_called_once_with(2)


def test_open_camera_configures_fps(capture: Mock) -> None:
    with open_camera(0, 15):
        capture.set.assert_called_once_with(camera_module.cv2.CAP_PROP_FPS, 15)


def test_open_camera_failed(capture: Mock) -> None:
    capture.isOpened.return_value = False

    with pytest.raises(RuntimeError, match="Could not open camera"), open_camera():
        pytest.fail("Camera should not have opened")

    capture.release.assert_called_once()
    capture.set.assert_not_called()


def test_open_camera_releases_on_exception(capture: Mock) -> None:
    with pytest.raises(ValueError, match="Test error"), open_camera():
        raise ValueError("Test error")

    capture.release.assert_called_once()


def test_open_camera_releases_on_configuration_failure(
    capture: Mock,
) -> None:
    capture.set.side_effect = RuntimeError("Configuration failed")

    with pytest.raises(RuntimeError, match="Configuration failed"), open_camera():
        pytest.fail("Camera configuration should have failed")

    capture.release.assert_called_once()
