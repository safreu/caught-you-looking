from typing import cast
from unittest.mock import Mock

import pytest

import caught_you_looking.vision.camera as camera_module
from caught_you_looking.vision.camera import open_camera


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
    with open_camera(device=0, fps=15) as camera:
        assert camera is capture
        capture.release.assert_not_called()

    capture.release.assert_called_once()


def test_open_camera_uses_selected_device(capture: Mock) -> None:
    with open_camera(device=2, fps=15):
        constructor = cast(Mock, camera_module.cv2.VideoCapture)
        constructor.assert_called_once_with(2, camera_module.cv2.CAP_V4L2)


def test_open_camera_configures_fps(capture: Mock) -> None:
    with open_camera(device=0, fps=15):
        capture.set.assert_called_once_with(
            camera_module.cv2.CAP_PROP_FPS,
            15,
        )


def test_open_camera_failed(capture: Mock) -> None:
    capture.isOpened.return_value = False

    with (
        pytest.raises(RuntimeError, match="Could not open camera"),
        open_camera(device=0, fps=15),
    ):
        pytest.fail("Camera should not have opened")

    capture.release.assert_called_once()
    capture.set.assert_not_called()


def test_open_camera_releases_on_exception(capture: Mock) -> None:
    with pytest.raises(ValueError, match="Test error"), open_camera(device=0, fps=15):
        raise ValueError("Test error")

    capture.release.assert_called_once()


def test_open_camera_releases_on_configuration_failure(
    capture: Mock,
) -> None:
    capture.set.side_effect = RuntimeError("Configuration failed")

    with (
        pytest.raises(RuntimeError, match="Configuration failed"),
        open_camera(device=0, fps=15),
    ):
        pytest.fail("Camera configuration should have failed")

    capture.release.assert_called_once()
