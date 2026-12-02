from dataclasses import dataclass, replace
from pathlib import Path
from unittest.mock import MagicMock, Mock, call

import pytest

from caught_you_looking import application as application_module
from caught_you_looking.application import run
from caught_you_looking.calibration.types import (
    CalibrationProfile,
    MonitorCalibration,
)
from caught_you_looking.config import AppConfig
from caught_you_looking.vision.discovery import CameraDevice
from caught_you_looking.vision.headpose import HeadPose


@dataclass
class ApplicationMocks:
    load_existing_profile: Mock
    discover_cameras: Mock
    select_camera: Mock
    get_monitors: Mock
    validate_profile: Mock
    open_camera: Mock
    create_landmarker: Mock
    create_profile: Mock
    monitor_tracker: Mock
    event_listener: Mock
    get_focused_monitor: Mock
    run_tracking: Mock

    camera_context: MagicMock
    landmarker_context: MagicMock
    listener_context: MagicMock

    camera: Mock
    landmarker: Mock
    tracker: Mock
    listener: Mock


@pytest.fixture
def device() -> CameraDevice:
    return CameraDevice(
        index=2,
        name="Test Camera",
        path=Path("/dev/video2"),
        identifier="/dev/v4l/by-id/test-camera",
    )


@pytest.fixture
def profile(device: CameraDevice) -> CalibrationProfile:
    return CalibrationProfile(
        camera_identifier=device.identifier,
        camera_name=device.name,
        monitors=[
            MonitorCalibration(
                name="DP-1",
                pose=HeadPose(pitch=10.0, yaw=20.0, roll=0.0),
            ),
            MonitorCalibration(
                name="HDMI-A-1",
                pose=HeadPose(pitch=-10.0, yaw=-20.0, roll=0.0),
            ),
        ],
    )


@pytest.fixture
def config() -> AppConfig:
    return AppConfig(
        profile="test",
        camera=2,
        recalibrate=False,
        duration=3.0,
        fps=30,
        window_size=7,
        dwell_time=0.5,
        socket_timeout=4.0,
        preview=True,
        log_level="DEBUG",
    )


@pytest.fixture
def mocks(
    monkeypatch: pytest.MonkeyPatch,
    device: CameraDevice,
    profile: CalibrationProfile,
) -> ApplicationMocks:
    camera = Mock()
    landmarker = Mock()
    tracker = Mock()
    listener = Mock()

    camera_context = MagicMock()
    camera_context.__enter__.return_value = camera
    camera_context.__exit__.return_value = False

    landmarker_context = MagicMock()
    landmarker_context.__enter__.return_value = landmarker
    landmarker_context.__exit__.return_value = False

    listener_context = MagicMock()
    listener_context.__enter__.return_value = listener
    listener_context.__exit__.return_value = False

    dependencies = {
        "load_existing_profile": Mock(return_value=profile),
        "discover_cameras": Mock(return_value=[device]),
        "select_camera": Mock(return_value=device),
        "get_monitors": Mock(return_value=["DP-1", "HDMI-A-1"]),
        "validate_profile": Mock(),
        "open_camera": Mock(return_value=camera_context),
        "create_landmarker": Mock(return_value=landmarker_context),
        "create_profile": Mock(return_value=profile),
        "MonitorTracker": Mock(return_value=tracker),
        "HyprlandEventListener": Mock(return_value=listener_context),
        "get_focused_monitor": Mock(return_value="DP-1"),
        "run_tracking": Mock(),
    }

    for name, dependency in dependencies.items():
        monkeypatch.setattr(application_module, name, dependency)

    return ApplicationMocks(
        load_existing_profile=dependencies["load_existing_profile"],
        discover_cameras=dependencies["discover_cameras"],
        select_camera=dependencies["select_camera"],
        get_monitors=dependencies["get_monitors"],
        validate_profile=dependencies["validate_profile"],
        open_camera=dependencies["open_camera"],
        create_landmarker=dependencies["create_landmarker"],
        create_profile=dependencies["create_profile"],
        monitor_tracker=dependencies["MonitorTracker"],
        event_listener=dependencies["HyprlandEventListener"],
        get_focused_monitor=dependencies["get_focused_monitor"],
        run_tracking=dependencies["run_tracking"],
        camera_context=camera_context,
        landmarker_context=landmarker_context,
        listener_context=listener_context,
        camera=camera,
        landmarker=landmarker,
        tracker=tracker,
        listener=listener,
    )


def test_run_loads_existing_profile(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    run(config)

    mocks.load_existing_profile.assert_called_once_with(
        config.profile,
        recalibrate=False,
    )


def test_run_discovers_and_selects_camera(
    mocks: ApplicationMocks,
    config: AppConfig,
    device: CameraDevice,
    profile: CalibrationProfile,
) -> None:
    run(config)

    mocks.discover_cameras.assert_called_once_with()
    mocks.select_camera.assert_called_once_with(
        [device],
        config.camera,
        profile,
    )


def test_run_validates_existing_profile(
    mocks: ApplicationMocks,
    config: AppConfig,
    device: CameraDevice,
    profile: CalibrationProfile,
) -> None:
    run(config)

    mocks.get_monitors.assert_called_once_with()
    mocks.validate_profile.assert_called_once_with(
        config.profile,
        profile,
        device,
        ["DP-1", "HDMI-A-1"],
    )


def test_run_does_not_recalibrate_valid_profile(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    run(config)

    mocks.create_profile.assert_not_called()


def test_run_uses_existing_monitor_calibrations(
    mocks: ApplicationMocks,
    config: AppConfig,
    profile: CalibrationProfile,
) -> None:
    run(config)

    mocks.monitor_tracker.assert_called_once_with(
        profile.monitors,
        config.window_size,
        config.dwell_time,
    )


def test_run_creates_missing_profile(
    mocks: ApplicationMocks,
    config: AppConfig,
    device: CameraDevice,
) -> None:
    mocks.load_existing_profile.return_value = None

    run(config)

    mocks.validate_profile.assert_not_called()

    mocks.create_profile.assert_called_once_with(
        config.profile,
        ["DP-1", "HDMI-A-1"],
        device,
        mocks.camera,
        mocks.landmarker,
        duration=config.duration,
    )


def test_run_selects_camera_without_existing_profile(
    mocks: ApplicationMocks,
    config: AppConfig,
    device: CameraDevice,
) -> None:
    mocks.load_existing_profile.return_value = None

    run(config)

    mocks.select_camera.assert_called_once_with(
        [device],
        config.camera,
        None,
    )


def test_run_recalibrates_existing_profile(
    mocks: ApplicationMocks,
    config: AppConfig,
    device: CameraDevice,
) -> None:
    config = replace(config, recalibrate=True)

    run(config)

    mocks.load_existing_profile.assert_called_once_with(
        config.profile,
        recalibrate=True,
    )

    mocks.validate_profile.assert_not_called()

    mocks.create_profile.assert_called_once_with(
        config.profile,
        ["DP-1", "HDMI-A-1"],
        device,
        mocks.camera,
        mocks.landmarker,
        duration=config.duration,
    )


def test_run_preserves_camera_selection_during_recalibration(
    mocks: ApplicationMocks,
    config: AppConfig,
    device: CameraDevice,
    profile: CalibrationProfile,
) -> None:
    config = replace(config, camera=None, recalibrate=True)

    run(config)

    mocks.select_camera.assert_called_once_with(
        [device],
        None,
        profile,
    )


def test_run_uses_new_monitor_calibrations(
    mocks: ApplicationMocks,
    config: AppConfig,
    profile: CalibrationProfile,
) -> None:
    config = replace(config, recalibrate=True)

    new_profile = replace(
        profile,
        monitors=[
            MonitorCalibration(
                name="DP-1",
                pose=HeadPose(
                    pitch=30.0,
                    yaw=40.0,
                    roll=5.0,
                ),
            ),
        ],
    )

    mocks.create_profile.return_value = new_profile

    run(config)

    mocks.monitor_tracker.assert_called_once_with(
        new_profile.monitors,
        config.window_size,
        config.dwell_time,
    )


def test_run_opens_selected_camera_with_configured_fps(
    mocks: ApplicationMocks,
    config: AppConfig,
    device: CameraDevice,
) -> None:
    run(config)

    mocks.open_camera.assert_called_once_with(
        device.index,
        config.fps,
    )


def test_run_creates_landmarker(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    run(config)

    mocks.create_landmarker.assert_called_once_with()


def test_run_configures_event_listener(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    run(config)

    mocks.event_listener.assert_called_once_with(
        socket_timeout=config.socket_timeout,
    )


@pytest.mark.parametrize("preview", [False, True])
def test_run_passes_dependencies_to_tracking(
    mocks: ApplicationMocks,
    config: AppConfig,
    preview: bool,
) -> None:
    config = replace(config, preview=preview)

    run(config)

    mocks.run_tracking.assert_called_once_with(
        mocks.camera,
        mocks.landmarker,
        mocks.tracker,
        mocks.listener,
        preview,
    )


def test_run_synchronizes_initial_monitor_focus(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    run(config)

    mocks.get_focused_monitor.assert_called_once_with()
    mocks.tracker.sync_focus.assert_called_once_with("DP-1")


def test_run_synchronizes_focus_before_tracking(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    operations = Mock()

    operations.attach_mock(
        mocks.tracker.sync_focus,
        "sync_focus",
    )
    operations.attach_mock(
        mocks.run_tracking,
        "run_tracking",
    )

    run(config)

    assert operations.mock_calls == [
        call.sync_focus("DP-1"),
        call.run_tracking(
            mocks.camera,
            mocks.landmarker,
            mocks.tracker,
            mocks.listener,
            config.preview,
        ),
    ]


@pytest.mark.parametrize(
    "dependency",
    [
        "load_existing_profile",
        "discover_cameras",
        "select_camera",
        "get_monitors",
        "validate_profile",
    ],
)
def test_run_does_not_open_resources_after_initialization_failure(
    mocks: ApplicationMocks,
    config: AppConfig,
    dependency: str,
) -> None:
    failing_dependency = getattr(mocks, dependency)
    failing_dependency.side_effect = RuntimeError("Initialization failed")

    with pytest.raises(RuntimeError, match="Initialization failed"):
        run(config)

    mocks.open_camera.assert_not_called()
    mocks.create_landmarker.assert_not_called()
    mocks.create_profile.assert_not_called()
    mocks.monitor_tracker.assert_not_called()
    mocks.event_listener.assert_not_called()
    mocks.run_tracking.assert_not_called()


def test_run_validates_profile_before_opening_camera(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    operations = Mock()

    operations.attach_mock(
        mocks.validate_profile,
        "validate_profile",
    )
    operations.attach_mock(
        mocks.open_camera,
        "open_camera",
    )

    run(config)

    assert [operation[0] for operation in operations.mock_calls] == [
        "validate_profile",
        "open_camera",
    ]


def test_run_enters_all_resource_contexts(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    run(config)

    mocks.camera_context.__enter__.assert_called_once_with()
    mocks.landmarker_context.__enter__.assert_called_once_with()
    mocks.listener_context.__enter__.assert_called_once_with()


def test_run_exits_all_resource_contexts(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    run(config)

    mocks.listener_context.__exit__.assert_called_once_with(None, None, None)
    mocks.landmarker_context.__exit__.assert_called_once_with(None, None, None)
    mocks.camera_context.__exit__.assert_called_once_with(None, None, None)


def test_run_releases_resources_in_reverse_order(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    operations = Mock()

    operations.attach_mock(mocks.camera_context.__enter__, "open_camera")
    operations.attach_mock(mocks.landmarker_context.__enter__, "open_landmarker")
    operations.attach_mock(mocks.listener_context.__enter__, "start_listener")
    operations.attach_mock(mocks.run_tracking, "run_tracking")
    operations.attach_mock(mocks.listener_context.__exit__, "stop_listener")
    operations.attach_mock(mocks.landmarker_context.__exit__, "close_landmarker")
    operations.attach_mock(mocks.camera_context.__exit__, "close_camera")

    run(config)

    assert [operation[0] for operation in operations.mock_calls] == [
        "open_camera",
        "open_landmarker",
        "start_listener",
        "run_tracking",
        "stop_listener",
        "close_landmarker",
        "close_camera",
    ]


def test_run_handles_camera_open_failure(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    mocks.camera_context.__enter__.side_effect = RuntimeError("Camera failed")

    with pytest.raises(RuntimeError, match="Camera failed"):
        run(config)

    mocks.camera_context.__exit__.assert_not_called()
    mocks.create_landmarker.assert_not_called()
    mocks.event_listener.assert_not_called()
    mocks.run_tracking.assert_not_called()


def test_run_releases_camera_after_landmarker_failure(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    mocks.landmarker_context.__enter__.side_effect = RuntimeError("Landmarker failed")

    with pytest.raises(RuntimeError, match="Landmarker failed"):
        run(config)

    mocks.camera_context.__exit__.assert_called_once()
    mocks.landmarker_context.__exit__.assert_not_called()
    mocks.event_listener.assert_not_called()
    mocks.run_tracking.assert_not_called()


def test_run_releases_resources_after_calibration_failure(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    mocks.load_existing_profile.return_value = None
    mocks.create_profile.side_effect = RuntimeError("Calibration failed")

    with pytest.raises(RuntimeError, match="Calibration failed"):
        run(config)

    mocks.landmarker_context.__exit__.assert_called_once()
    mocks.camera_context.__exit__.assert_called_once()
    mocks.monitor_tracker.assert_not_called()
    mocks.event_listener.assert_not_called()
    mocks.run_tracking.assert_not_called()


def test_run_releases_resources_after_tracker_failure(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    mocks.monitor_tracker.side_effect = RuntimeError("Tracker initialization failed")

    with pytest.raises(RuntimeError, match="Tracker initialization failed"):
        run(config)

    mocks.landmarker_context.__exit__.assert_called_once()
    mocks.camera_context.__exit__.assert_called_once()
    mocks.event_listener.assert_not_called()
    mocks.run_tracking.assert_not_called()


def test_run_releases_resources_after_listener_startup_failure(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    mocks.listener_context.__enter__.side_effect = RuntimeError(
        "Listener startup failed"
    )

    with pytest.raises(RuntimeError, match="Listener startup failed"):
        run(config)

    mocks.listener_context.__exit__.assert_not_called()
    mocks.landmarker_context.__exit__.assert_called_once()
    mocks.camera_context.__exit__.assert_called_once()
    mocks.get_focused_monitor.assert_not_called()
    mocks.run_tracking.assert_not_called()


def test_run_releases_resources_after_focus_lookup_failure(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    mocks.get_focused_monitor.side_effect = RuntimeError("Focus lookup failed")

    with pytest.raises(RuntimeError, match="Focus lookup failed"):
        run(config)

    mocks.listener_context.__exit__.assert_called_once()
    mocks.landmarker_context.__exit__.assert_called_once()
    mocks.camera_context.__exit__.assert_called_once()
    mocks.run_tracking.assert_not_called()


def test_run_releases_resources_after_tracking_failure(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    error = RuntimeError("Tracking failed")
    mocks.run_tracking.side_effect = error

    with pytest.raises(RuntimeError, match="Tracking failed"):
        run(config)

    for context in (
        mocks.listener_context,
        mocks.landmarker_context,
        mocks.camera_context,
    ):
        context.__exit__.assert_called_once()

        exception_type, exception, _ = context.__exit__.call_args.args

        assert exception_type is RuntimeError
        assert exception is error


def test_run_releases_resources_after_keyboard_interrupt(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    mocks.run_tracking.side_effect = KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        run(config)

    mocks.listener_context.__exit__.assert_called_once()
    mocks.landmarker_context.__exit__.assert_called_once()
    mocks.camera_context.__exit__.assert_called_once()


def test_run_releases_remaining_resources_after_listener_shutdown_failure(
    mocks: ApplicationMocks,
    config: AppConfig,
) -> None:
    mocks.listener_context.__exit__.side_effect = TimeoutError(
        "Listener shutdown failed"
    )

    with pytest.raises(TimeoutError, match="Listener shutdown failed"):
        run(config)

    mocks.landmarker_context.__exit__.assert_called_once()
    mocks.camera_context.__exit__.assert_called_once()
