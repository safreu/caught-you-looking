from unittest.mock import Mock, call

import pytest

import caught_you_looking.calibration.calibration as calibration_module
from caught_you_looking.calibration.calibration import (
    _collect_samples,
    calibrate_monitor,
    calibrate_monitors,
)
from caught_you_looking.calibration.types import MonitorCalibration
from caught_you_looking.vision.headpose import HeadPose


@pytest.fixture
def camera() -> Mock:
    return Mock()


@pytest.fixture
def landmarker() -> Mock:
    return Mock()


@pytest.fixture(autouse=True)
def mock_input(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mock = Mock(return_value="")

    monkeypatch.setattr("builtins.input", mock)

    return mock


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mock = Mock()

    monkeypatch.setattr(calibration_module, "time", mock)

    return mock.monotonic


@pytest.fixture
def detect_mock(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mock = Mock()

    monkeypatch.setattr(
        calibration_module,
        "detect_head_pose",
        mock,
    )

    return mock


# Single monitor calibration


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
    clock: Mock,
) -> None:
    clock.side_effect = [100.0, 100.0]

    camera.read.return_value = (False, None)

    with pytest.raises(RuntimeError, match="Failed to read frame"):
        calibrate_monitor("DP-1", camera, landmarker, 2.0)


def test_calibrate_monitor_prompts_for_correct_monitor(
    camera: Mock,
    landmarker: Mock,
    mock_input: Mock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        calibration_module,
        "_collect_samples",
        Mock(return_value=[HeadPose(10.0, 20.0, 0.0)]),
    )

    calibrate_monitor("HDMI-A-1", camera, landmarker, 2.0)

    mock_input.assert_called_once()

    prompt = mock_input.call_args.args[0]

    assert "HDMI-A-1" in prompt
    assert "press Enter" in prompt


def test_calibrate_monitor_forwards_collection_arguments(
    camera: Mock,
    landmarker: Mock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    collect_mock = Mock(return_value=[HeadPose(10.0, 20.0, 0.0)])

    monkeypatch.setattr(
        calibration_module,
        "_collect_samples",
        collect_mock,
    )

    calibrate_monitor("DP-1", camera, landmarker, 3.5)

    collect_mock.assert_called_once_with(
        camera,
        landmarker,
        3.5,
    )


def test_calibrate_monitor_prompts_before_collecting_samples(
    camera: Mock,
    landmarker: Mock,
    mock_input: Mock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    collect_mock = Mock(return_value=[HeadPose(10.0, 20.0, 0.0)])

    monkeypatch.setattr(
        calibration_module,
        "_collect_samples",
        collect_mock,
    )

    operations = Mock()
    operations.attach_mock(mock_input, "input")
    operations.attach_mock(collect_mock, "collect")

    calibrate_monitor("DP-1", camera, landmarker, 2.0)

    assert operations.mock_calls == [
        call.input("Look at the center of your monitor DP-1 and press Enter"),
        call.collect(camera, landmarker, 2.0),
    ]


def test_calibrate_monitor_with_single_sample(
    camera: Mock,
    landmarker: Mock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pose = HeadPose(10.0, 20.0, 5.0)

    monkeypatch.setattr(
        calibration_module,
        "_collect_samples",
        Mock(return_value=[pose]),
    )

    result = calibrate_monitor("DP-1", camera, landmarker, 2.0)

    assert result == MonitorCalibration("DP-1", pose)


def test_calibrate_monitor_averages_all_pose_components(
    camera: Mock,
    landmarker: Mock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    poses = [
        HeadPose(-10.0, 20.0, 5.0),
        HeadPose(0.0, 40.0, 10.0),
        HeadPose(10.0, 60.0, 15.0),
    ]

    monkeypatch.setattr(
        calibration_module,
        "_collect_samples",
        Mock(return_value=poses),
    )

    result = calibrate_monitor("DP-1", camera, landmarker, 2.0)

    assert result.pose == HeadPose(0.0, 40.0, 10.0)


def test_calibrate_monitor_error_contains_monitor_name(
    camera: Mock,
    landmarker: Mock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        calibration_module,
        "_collect_samples",
        Mock(return_value=[]),
    )

    with pytest.raises(RuntimeError) as exc_info:
        calibrate_monitor("HDMI-A-1", camera, landmarker, 2.0)

    assert "HDMI-A-1" in str(exc_info.value)


@pytest.mark.parametrize(
    "error_type",
    [KeyboardInterrupt, EOFError],
)
def test_calibrate_monitor_does_not_collect_after_input_failure(
    camera: Mock,
    landmarker: Mock,
    mock_input: Mock,
    monkeypatch: pytest.MonkeyPatch,
    error_type: type[BaseException],
) -> None:
    mock_input.side_effect = error_type

    collect_mock = Mock()

    monkeypatch.setattr(
        calibration_module,
        "_collect_samples",
        collect_mock,
    )

    with pytest.raises(error_type):
        calibrate_monitor("DP-1", camera, landmarker, 2.0)

    collect_mock.assert_not_called()


# Sample collection


def test_collect_samples(
    camera: Mock,
    landmarker: Mock,
    clock: Mock,
    detect_mock: Mock,
) -> None:
    frames = [Mock(), Mock(), Mock()]

    poses = [
        HeadPose(10.0, 20.0, 0.0),
        HeadPose(15.0, 25.0, 0.0),
        HeadPose(20.0, 30.0, 0.0),
    ]

    clock.side_effect = [
        100.0,
        100.0,
        100.5,
        101.0,
        102.0,
    ]

    camera.read.side_effect = [(True, frame) for frame in frames]

    detect_mock.side_effect = poses

    result = _collect_samples(camera, landmarker, duration=2.0)

    assert result == poses
    assert camera.read.call_count == 3

    assert detect_mock.call_args_list == [call(frame, landmarker) for frame in frames]


def test_collect_samples_ignores_missing_head_poses(
    camera: Mock,
    landmarker: Mock,
    clock: Mock,
    detect_mock: Mock,
) -> None:
    pose1 = HeadPose(10.0, 20.0, 0.0)
    pose2 = HeadPose(20.0, 30.0, 0.0)

    clock.side_effect = [
        100.0,
        100.0,
        100.5,
        101.0,
        101.5,
        102.0,
    ]

    camera.read.return_value = (True, Mock())

    detect_mock.side_effect = [
        pose1,
        None,
        pose2,
        None,
    ]

    result = _collect_samples(camera, landmarker, duration=2.0)

    assert result == [pose1, pose2]
    assert camera.read.call_count == 4
    assert detect_mock.call_count == 4


def test_collect_samples_without_detected_faces(
    camera: Mock,
    landmarker: Mock,
    clock: Mock,
    detect_mock: Mock,
) -> None:
    clock.side_effect = [
        100.0,
        100.0,
        100.5,
        101.0,
        102.0,
    ]

    camera.read.return_value = (True, Mock())
    detect_mock.return_value = None

    result = _collect_samples(camera, landmarker, duration=2.0)

    assert result == []
    assert camera.read.call_count == 3
    assert detect_mock.call_count == 3


def test_collect_samples_stops_at_duration_boundary(
    camera: Mock,
    landmarker: Mock,
    clock: Mock,
    detect_mock: Mock,
) -> None:
    pose = HeadPose(10.0, 20.0, 0.0)

    clock.side_effect = [
        100.0,
        100.0,
        101.5,
        102.0,
    ]

    camera.read.return_value = (True, Mock())
    detect_mock.return_value = pose

    result = _collect_samples(camera, landmarker, duration=2.0)

    assert result == [pose, pose]
    assert camera.read.call_count == 2
    assert detect_mock.call_count == 2


def test_collect_samples_stops_after_duration_exceeded(
    camera: Mock,
    landmarker: Mock,
    clock: Mock,
    detect_mock: Mock,
) -> None:
    pose = HeadPose(10.0, 20.0, 0.0)

    clock.side_effect = [
        100.0,
        100.0,
        103.0,
    ]

    camera.read.return_value = (True, Mock())
    detect_mock.return_value = pose

    result = _collect_samples(camera, landmarker, duration=2.0)

    assert result == [pose]
    camera.read.assert_called_once()
    detect_mock.assert_called_once()


def test_collect_samples_duration_elapsed_before_first_frame(
    camera: Mock,
    landmarker: Mock,
    clock: Mock,
    detect_mock: Mock,
) -> None:
    clock.side_effect = [100.0, 102.0]

    result = _collect_samples(camera, landmarker, duration=2.0)

    assert result == []
    camera.read.assert_not_called()
    detect_mock.assert_not_called()


def test_collect_samples_with_zero_duration(
    camera: Mock,
    landmarker: Mock,
    clock: Mock,
    detect_mock: Mock,
) -> None:
    clock.side_effect = [100.0, 100.0]

    result = _collect_samples(camera, landmarker, duration=0.0)

    assert result == []
    camera.read.assert_not_called()
    detect_mock.assert_not_called()


def test_collect_samples_camera_failure(
    camera: Mock,
    landmarker: Mock,
    clock: Mock,
    detect_mock: Mock,
) -> None:
    clock.side_effect = [100.0, 100.0]

    camera.read.return_value = (False, None)

    with pytest.raises(
        RuntimeError,
        match="Failed to read frame during calibration",
    ):
        _collect_samples(camera, landmarker, duration=2.0)

    camera.read.assert_called_once()
    detect_mock.assert_not_called()


def test_collect_samples_camera_failure_after_valid_sample(
    camera: Mock,
    landmarker: Mock,
    clock: Mock,
    detect_mock: Mock,
) -> None:
    clock.side_effect = [
        100.0,
        100.0,
        100.5,
    ]

    camera.read.side_effect = [
        (True, Mock()),
        (False, None),
    ]

    detect_mock.return_value = HeadPose(10.0, 20.0, 0.0)

    with pytest.raises(
        RuntimeError,
        match="Failed to read frame during calibration",
    ):
        _collect_samples(camera, landmarker, duration=2.0)

    assert camera.read.call_count == 2
    detect_mock.assert_called_once()


def test_collect_samples_propagates_detection_failure(
    camera: Mock,
    landmarker: Mock,
    clock: Mock,
    detect_mock: Mock,
) -> None:
    clock.side_effect = [100.0, 100.0]

    camera.read.return_value = (True, Mock())

    detect_mock.side_effect = RuntimeError("Detection failed")

    with pytest.raises(RuntimeError, match="Detection failed"):
        _collect_samples(camera, landmarker, duration=2.0)

    camera.read.assert_called_once()
    detect_mock.assert_called_once()


# Multiple monitor calibration


@pytest.fixture
def calibrate_mock(
    monkeypatch: pytest.MonkeyPatch,
) -> Mock:
    mock = Mock()

    monkeypatch.setattr(
        calibration_module,
        "calibrate_monitor",
        mock,
    )

    return mock


def test_calibrate_monitors(
    camera: Mock,
    landmarker: Mock,
    calibrate_mock: Mock,
) -> None:
    monitors = ["DP-1", "HDMI-A-1", "eDP-1"]

    calibrations = [
        MonitorCalibration(
            "DP-1",
            HeadPose(10.0, 20.0, 0.0),
        ),
        MonitorCalibration(
            "HDMI-A-1",
            HeadPose(-10.0, -20.0, 0.0),
        ),
        MonitorCalibration(
            "eDP-1",
            HeadPose(0.0, 0.0, 0.0),
        ),
    ]

    calibrate_mock.side_effect = calibrations

    result = calibrate_monitors(
        monitors,
        camera,
        landmarker,
        duration=3.0,
    )

    assert result == calibrations

    assert calibrate_mock.call_args_list == [
        call(name, camera, landmarker, 3.0) for name in monitors
    ]


def test_calibrate_monitors_with_single_monitor(
    camera: Mock,
    landmarker: Mock,
    calibrate_mock: Mock,
) -> None:
    calibration = MonitorCalibration(
        "DP-1",
        HeadPose(10.0, 20.0, 0.0),
    )

    calibrate_mock.return_value = calibration

    result = calibrate_monitors(
        ["DP-1"],
        camera,
        landmarker,
        duration=2.0,
    )

    assert result == [calibration]

    calibrate_mock.assert_called_once_with(
        "DP-1",
        camera,
        landmarker,
        2.0,
    )


def test_calibrate_monitors_with_empty_list(
    camera: Mock,
    landmarker: Mock,
    calibrate_mock: Mock,
) -> None:
    result = calibrate_monitors(
        [],
        camera,
        landmarker,
        duration=2.0,
    )

    assert result == []
    calibrate_mock.assert_not_called()


def test_calibrate_monitors_stops_after_first_failure(
    camera: Mock,
    landmarker: Mock,
    calibrate_mock: Mock,
) -> None:
    calibrate_mock.side_effect = RuntimeError("Calibration failed")

    with pytest.raises(RuntimeError, match="Calibration failed"):
        calibrate_monitors(
            ["DP-1", "HDMI-A-1", "eDP-1"],
            camera,
            landmarker,
            duration=2.0,
        )

    calibrate_mock.assert_called_once_with(
        "DP-1",
        camera,
        landmarker,
        2.0,
    )


def test_calibrate_monitors_stops_after_later_failure(
    camera: Mock,
    landmarker: Mock,
    calibrate_mock: Mock,
) -> None:
    calibration = MonitorCalibration(
        "DP-1",
        HeadPose(10.0, 20.0, 0.0),
    )

    calibrate_mock.side_effect = [
        calibration,
        RuntimeError("Calibration failed"),
    ]

    with pytest.raises(RuntimeError, match="Calibration failed"):
        calibrate_monitors(
            ["DP-1", "HDMI-A-1", "eDP-1"],
            camera,
            landmarker,
            duration=2.0,
        )

    assert calibrate_mock.call_args_list == [
        call("DP-1", camera, landmarker, 2.0),
        call("HDMI-A-1", camera, landmarker, 2.0),
    ]


def test_calibrate_monitors_propagates_keyboard_interrupt(
    camera: Mock,
    landmarker: Mock,
    calibrate_mock: Mock,
) -> None:
    calibrate_mock.side_effect = KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        calibrate_monitors(
            ["DP-1", "HDMI-A-1"],
            camera,
            landmarker,
            duration=2.0,
        )

    calibrate_mock.assert_called_once_with(
        "DP-1",
        camera,
        landmarker,
        2.0,
    )
