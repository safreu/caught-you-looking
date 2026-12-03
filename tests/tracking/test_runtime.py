from dataclasses import dataclass
from unittest.mock import Mock

import numpy as np
import pytest

from caught_you_looking.tracking import runtime as runtime_module
from caught_you_looking.tracking.runtime import run_tracking
from caught_you_looking.vision.headpose import HeadPose


@dataclass
class RuntimeMocks:
    camera: Mock
    landmarker: Mock
    tracker: Mock
    listener: Mock
    detect_head_pose: Mock
    focus_monitor: Mock
    imshow: Mock
    wait_key: Mock
    destroy_all_windows: Mock


@pytest.fixture
def frame() -> np.ndarray:
    return np.zeros((480, 640, 3), dtype=np.uint8)


@pytest.fixture
def pose() -> HeadPose:
    return HeadPose(pitch=10.0, yaw=20.0, roll=0.0)


@pytest.fixture
def mocks(
    monkeypatch: pytest.MonkeyPatch,
    frame: np.ndarray,
    pose: HeadPose,
) -> RuntimeMocks:
    camera = Mock()
    camera.read.return_value = (True, frame)

    landmarker = Mock()

    tracker = Mock()
    tracker.update.return_value = None

    listener = Mock()
    listener.is_running.side_effect = [True, False]
    listener.drain_focus_events.return_value = None

    detect = Mock(return_value=pose)
    focus = Mock()

    imshow = Mock()
    wait_key = Mock(return_value=-1)
    destroy_all_windows = Mock()

    monkeypatch.setattr(runtime_module, "detect_head_pose", detect)
    monkeypatch.setattr(runtime_module, "focus_monitor", focus)
    monkeypatch.setattr(runtime_module.cv2, "imshow", imshow)
    monkeypatch.setattr(runtime_module.cv2, "waitKey", wait_key)
    monkeypatch.setattr(
        runtime_module.cv2,
        "destroyAllWindows",
        destroy_all_windows,
    )

    return RuntimeMocks(
        camera=camera,
        landmarker=landmarker,
        tracker=tracker,
        listener=listener,
        detect_head_pose=detect,
        focus_monitor=focus,
        imshow=imshow,
        wait_key=wait_key,
        destroy_all_windows=destroy_all_windows,
    )


def run_with_mocks(
    mocks: RuntimeMocks,
    *,
    preview: bool = False,
) -> None:
    run_tracking(
        camera=mocks.camera,
        landmarker=mocks.landmarker,
        tracker=mocks.tracker,
        listener=mocks.listener,
        preview=preview,
    )


def test_run_tracking_processes_camera_frame(
    mocks: RuntimeMocks,
    frame: np.ndarray,
    pose: HeadPose,
) -> None:
    run_with_mocks(mocks)

    mocks.camera.read.assert_called_once_with()
    mocks.detect_head_pose.assert_called_once_with(frame, mocks.landmarker)
    mocks.tracker.update.assert_called_once_with(pose)


def test_run_tracking_passes_missing_pose_to_tracker(
    mocks: RuntimeMocks,
) -> None:
    mocks.detect_head_pose.return_value = None

    run_with_mocks(mocks)

    mocks.tracker.update.assert_called_once_with(None)


def test_run_tracking_focuses_selected_monitor(
    mocks: RuntimeMocks,
) -> None:
    mocks.tracker.update.return_value = "DP-1"

    run_with_mocks(mocks)

    mocks.focus_monitor.assert_called_once_with("DP-1")


def test_run_tracking_does_not_focus_without_selection(
    mocks: RuntimeMocks,
) -> None:
    run_with_mocks(mocks)

    mocks.focus_monitor.assert_not_called()


def test_run_tracking_processes_multiple_frames(
    mocks: RuntimeMocks,
) -> None:
    mocks.listener.is_running.side_effect = [
        True,
        True,
        True,
        False,
    ]

    run_with_mocks(mocks)

    assert mocks.camera.read.call_count == 3
    assert mocks.detect_head_pose.call_count == 3
    assert mocks.tracker.update.call_count == 3
    assert mocks.listener.drain_focus_events.call_count == 3


def test_run_tracking_does_not_read_when_listener_stopped(
    mocks: RuntimeMocks,
) -> None:
    mocks.listener.is_running.side_effect = None
    mocks.listener.is_running.return_value = False

    run_with_mocks(mocks)

    mocks.camera.read.assert_not_called()
    mocks.detect_head_pose.assert_not_called()
    mocks.tracker.update.assert_not_called()
    mocks.focus_monitor.assert_not_called()


def test_run_tracking_synchronizes_external_focus(
    mocks: RuntimeMocks,
) -> None:
    mocks.listener.drain_focus_events.return_value = "HDMI-A-1"

    run_with_mocks(mocks)

    mocks.tracker.sync_focus.assert_called_once_with("HDMI-A-1")


def test_run_tracking_does_not_sync_without_focus_event(
    mocks: RuntimeMocks,
) -> None:
    run_with_mocks(mocks)

    mocks.tracker.sync_focus.assert_not_called()


def test_run_tracking_synchronizes_focus_before_update(
    mocks: RuntimeMocks,
    pose: HeadPose,
) -> None:
    mocks.listener.drain_focus_events.return_value = "DP-1"

    run_with_mocks(mocks)

    from unittest.mock import call

    assert mocks.tracker.mock_calls == [
        call.sync_focus("DP-1"),
        call.update(pose),
    ]


def test_run_tracking_displays_preview(
    mocks: RuntimeMocks,
    frame: np.ndarray,
) -> None:
    run_with_mocks(mocks, preview=True)

    mocks.imshow.assert_called_once_with("HeadFocus", frame)
    mocks.wait_key.assert_called_once_with(1)
    mocks.destroy_all_windows.assert_called_once_with()


def test_run_tracking_does_not_use_gui_in_headless_mode(
    mocks: RuntimeMocks,
) -> None:
    run_with_mocks(mocks, preview=False)

    mocks.imshow.assert_not_called()
    mocks.wait_key.assert_not_called()
    mocks.destroy_all_windows.assert_not_called()


def test_run_tracking_quits_on_q(
    mocks: RuntimeMocks,
) -> None:
    mocks.listener.is_running.side_effect = None
    mocks.listener.is_running.return_value = True
    mocks.wait_key.return_value = ord("q")

    run_with_mocks(mocks, preview=True)

    mocks.camera.read.assert_called_once_with()
    mocks.listener.is_running.assert_called_once_with()
    mocks.destroy_all_windows.assert_called_once_with()


@pytest.mark.parametrize("key", [-1, ord("a"), ord("Q")])
def test_run_tracking_continues_on_other_keys(
    mocks: RuntimeMocks,
    key: int,
) -> None:
    mocks.listener.is_running.side_effect = [
        True,
        True,
        False,
    ]
    mocks.wait_key.return_value = key

    run_with_mocks(mocks, preview=True)

    assert mocks.camera.read.call_count == 2
    assert mocks.wait_key.call_count == 2
    mocks.destroy_all_windows.assert_called_once_with()


@pytest.mark.parametrize("preview", [False, True])
def test_run_tracking_handles_camera_read_failure(
    mocks: RuntimeMocks,
    preview: bool,
) -> None:
    mocks.camera.read.return_value = (False, None)

    with pytest.raises(
        RuntimeError,
        match="Failed to read frame from camera",
    ):
        run_with_mocks(mocks, preview=preview)

    mocks.detect_head_pose.assert_not_called()
    mocks.tracker.update.assert_not_called()
    mocks.focus_monitor.assert_not_called()
    mocks.imshow.assert_not_called()

    if preview:
        mocks.destroy_all_windows.assert_called_once_with()
    else:
        mocks.destroy_all_windows.assert_not_called()


@pytest.mark.parametrize("preview", [False, True])
def test_run_tracking_handles_detection_failure(
    mocks: RuntimeMocks,
    preview: bool,
) -> None:
    mocks.detect_head_pose.side_effect = RuntimeError("Detection failed")

    with pytest.raises(RuntimeError, match="Detection failed"):
        run_with_mocks(mocks, preview=preview)

    mocks.tracker.update.assert_not_called()
    mocks.focus_monitor.assert_not_called()

    if preview:
        mocks.destroy_all_windows.assert_called_once_with()
    else:
        mocks.destroy_all_windows.assert_not_called()


def test_run_tracking_cleans_up_after_focus_failure(
    mocks: RuntimeMocks,
) -> None:
    mocks.tracker.update.return_value = "DP-1"
    mocks.focus_monitor.side_effect = RuntimeError("Focus command failed")

    with pytest.raises(RuntimeError, match="Focus command failed"):
        run_with_mocks(mocks, preview=True)

    mocks.destroy_all_windows.assert_called_once_with()


def test_run_tracking_cleans_up_after_listener_failure(
    mocks: RuntimeMocks,
) -> None:
    mocks.listener.drain_focus_events.side_effect = RuntimeError("Listener failed")

    with pytest.raises(RuntimeError, match="Listener failed"):
        run_with_mocks(mocks, preview=True)

    mocks.tracker.update.assert_not_called()
    mocks.destroy_all_windows.assert_called_once_with()


def test_run_tracking_cleans_up_after_keyboard_interrupt(
    mocks: RuntimeMocks,
) -> None:
    mocks.camera.read.side_effect = KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        run_with_mocks(mocks, preview=True)

    mocks.destroy_all_windows.assert_called_once_with()
