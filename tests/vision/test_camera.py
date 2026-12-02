import logging
from typing import cast
from unittest.mock import Mock, call

import pytest

import caught_you_looking.vision.camera as camera_module
from caught_you_looking.vision.camera import (
    configure_fps,
    open_camera,
)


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


# Camera lifecycle


def test_open_camera(capture: Mock) -> None:
    with open_camera(device=0, fps=15) as camera:
        assert camera is capture
        capture.release.assert_not_called()

    capture.release.assert_called_once()


def test_open_camera_uses_selected_device(capture: Mock) -> None:
    with open_camera(device=2, fps=15):
        constructor = cast(Mock, camera_module.cv2.VideoCapture)
        constructor.assert_called_once_with(
            2,
            camera_module.cv2.CAP_V4L2,
        )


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


def test_open_camera_releases_on_exception(
    capture: Mock,
) -> None:
    with (
        pytest.raises(ValueError, match="Test error"),
        open_camera(device=0, fps=15),
    ):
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


def test_open_camera_releases_on_fps_read_failure(
    capture: Mock,
) -> None:
    capture.get.side_effect = RuntimeError("FPS read failed")

    with (
        pytest.raises(RuntimeError, match="FPS read failed"),
        open_camera(device=0, fps=15),
    ):
        pytest.fail("Camera configuration should have failed")

    capture.release.assert_called_once()


@pytest.mark.parametrize(
    ("success", "actual_fps"),
    [
        (False, 15.0),
        (False, 30.0),
        (True, 30.0),
    ],
)
def test_open_camera_continues_after_fps_warning(
    capture: Mock,
    caplog: pytest.LogCaptureFixture,
    success: bool,
    actual_fps: float,
) -> None:
    capture.set.return_value = success
    capture.get.return_value = actual_fps

    with open_camera(device=0, fps=15) as camera:
        assert camera is capture
        capture.release.assert_not_called()

    capture.release.assert_called_once()

    assert "Could not configure requested 15 FPS" in caplog.text


# FPS configuration


@pytest.mark.parametrize("fps", [1, 10, 15, 30, 60])
def test_configure_fps_uses_requested_value(
    capture: Mock,
    fps: int,
) -> None:
    capture.get.return_value = float(fps)

    configure_fps(capture, fps)

    capture.set.assert_called_once_with(
        camera_module.cv2.CAP_PROP_FPS,
        fps,
    )

    capture.get.assert_called_once_with(
        camera_module.cv2.CAP_PROP_FPS,
    )


def test_configure_fps_reads_value_after_setting(
    capture: Mock,
) -> None:
    configure_fps(capture, 15)

    assert capture.mock_calls == [
        call.set(camera_module.cv2.CAP_PROP_FPS, 15),
        call.get(camera_module.cv2.CAP_PROP_FPS),
    ]


def test_configure_fps_logs_success(
    capture: Mock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(
        logging.DEBUG,
        logger=camera_module.__name__,
    ):
        configure_fps(capture, 15)

    assert "Camera configured to 15.00 FPS" in caplog.text

    assert not any(record.levelno >= logging.WARNING for record in caplog.records)


@pytest.mark.parametrize(
    "actual_fps",
    [
        14.5,
        14.75,
        15.0,
        15.25,
        15.5,
    ],
)
def test_configure_fps_accepts_values_within_tolerance(
    capture: Mock,
    caplog: pytest.LogCaptureFixture,
    actual_fps: float,
) -> None:
    capture.get.return_value = actual_fps

    with caplog.at_level(
        logging.DEBUG,
        logger=camera_module.__name__,
    ):
        configure_fps(capture, 15)

    assert f"Camera configured to {actual_fps:.2f} FPS" in caplog.text

    assert not any(record.levelno >= logging.WARNING for record in caplog.records)


@pytest.mark.parametrize(
    "actual_fps",
    [
        0.0,
        10.0,
        14.49,
        15.51,
        30.0,
    ],
)
def test_configure_fps_warns_outside_tolerance(
    capture: Mock,
    caplog: pytest.LogCaptureFixture,
    actual_fps: float,
) -> None:
    capture.get.return_value = actual_fps

    with caplog.at_level(
        logging.DEBUG,
        logger=camera_module.__name__,
    ):
        configure_fps(capture, 15)

    assert (
        f"Could not configure requested 15 FPS. "
        f"Camera reports {actual_fps:.2f} FPS." in caplog.text
    )

    assert any(record.levelno == logging.WARNING for record in caplog.records)

    assert "Camera configured to" not in caplog.text


@pytest.mark.parametrize(
    "actual_fps",
    [
        0.0,
        14.5,
        15.0,
        15.5,
        30.0,
    ],
)
def test_configure_fps_warns_when_setting_fails(
    capture: Mock,
    caplog: pytest.LogCaptureFixture,
    actual_fps: float,
) -> None:
    capture.set.return_value = False
    capture.get.return_value = actual_fps

    configure_fps(capture, 15)

    capture.get.assert_called_once_with(
        camera_module.cv2.CAP_PROP_FPS,
    )

    assert (
        f"Could not configure requested 15 FPS. "
        f"Camera reports {actual_fps:.2f} FPS." in caplog.text
    )

    assert any(record.levelno == logging.WARNING for record in caplog.records)


def test_configure_fps_propagates_set_exception(
    capture: Mock,
) -> None:
    capture.set.side_effect = RuntimeError("Setting FPS failed")

    with pytest.raises(RuntimeError, match="Setting FPS failed"):
        configure_fps(capture, 15)

    capture.get.assert_not_called()


def test_configure_fps_propagates_get_exception(
    capture: Mock,
) -> None:
    capture.get.side_effect = RuntimeError("Reading FPS failed")

    with pytest.raises(RuntimeError, match="Reading FPS failed"):
        configure_fps(capture, 15)

    capture.set.assert_called_once_with(
        camera_module.cv2.CAP_PROP_FPS,
        15,
    )
