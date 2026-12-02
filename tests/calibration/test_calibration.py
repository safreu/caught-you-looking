from unittest.mock import Mock

import pytest

import caught_you_looking.calibration.calibration as calibration_module
from caught_you_looking.calibration.calibration import calibrate_monitor
from caught_you_looking.vision.headpose import HeadPose


@pytest.fixture
def camera() -> Mock:
    return Mock()


@pytest.fixture
def landmarker() -> Mock:
    return Mock()


@pytest.fixture(autouse=True)
def mock_input(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("builtins.input", lambda _: "")


def test_calibrate_monitor(
    camera: Mock,
    landmarker: Mock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    poses = [
        HeadPose(10.0, 20.0, 0.0),
        HeadPose(20.0, 40.0, 0.0),
    ]

    monkeypatch.setattr(
        calibration_module,
        "_collect_samples",
        Mock(return_value=poses),
    )

    calibration = calibrate_monitor("DP-1", camera, landmarker, duration=2.0)

    assert calibration.name == "DP-1"
    assert calibration.pose == HeadPose(15.0, 30.0, 0.0)


def test_calibrate_monitor_without_detected_face(
    camera: Mock,
    landmarker: Mock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        calibration_module,
        "_collect_samples",
        Mock(return_value=[]),
    )

    with pytest.raises(RuntimeError, match="No head poses detected"):
        calibrate_monitor("DP-1", camera, landmarker, duration=2.0)


def test_calibrate_monitor_camera_failure(
    camera: Mock,
    landmarker: Mock,
) -> None:
    camera.read.return_value = (False, None)

    with pytest.raises(RuntimeError, match="Failed to read frame"):
        calibrate_monitor("DP-1", camera, landmarker, duration=2.0)
