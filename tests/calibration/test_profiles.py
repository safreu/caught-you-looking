import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

import caught_you_looking.calibration.calibration as calibration_module
import caught_you_looking.calibration.profiles as profiles_module
from caught_you_looking.calibration.persistence import (
    load_profile,
    save_profile,
)
from caught_you_looking.calibration.profiles import load_existing_profile
from caught_you_looking.calibration.types import (
    CalibrationProfile,
    MonitorCalibration,
)
from caught_you_looking.vision.discovery import CameraDevice
from caught_you_looking.vision.headpose import HeadPose


@pytest.fixture
def profile_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Path:
    path = tmp_path / "default.json"

    monkeypatch.setattr(
        profiles_module,
        "get_calibration_path",
        lambda name: path,
    )

    return path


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


@pytest.fixture
def valid_profile(
    calibrations: list[MonitorCalibration],
) -> CalibrationProfile:
    return CalibrationProfile(
        camera_identifier="test-camera",
        camera_name="Test Camera",
        monitors=calibrations,
    )


@pytest.fixture
def device() -> CameraDevice:
    return CameraDevice(
        index=0,
        name="Test Camera",
        path=Path("/dev/video0"),
        identifier="test-camera",
    )


@pytest.fixture
def profiles_dir(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Path:
    directory = tmp_path / "calibrations"

    monkeypatch.setattr(
        profiles_module,
        "get_calibrations_dir",
        lambda: directory,
    )

    return directory


@pytest.fixture
def calibrate_mock(
    monkeypatch: pytest.MonkeyPatch,
    calibrations: list[MonitorCalibration],
) -> Mock:
    mock = Mock(return_value=calibrations)

    monkeypatch.setattr(
        calibration_module,
        "calibrate_monitors",
        mock,
    )

    return mock


# Camera matching


def test_camera_matches(profile: CalibrationProfile) -> None:
    device = CameraDevice(
        index=0,
        name="Test Camera",
        path=Path("/dev/video0"),
        identifier="test-camera",
    )

    assert profiles_module.camera_matches(device, profile)


def test_camera_identifier_mismatch(
    profile: CalibrationProfile,
) -> None:
    device = CameraDevice(
        index=0,
        name="Test Camera",
        path=Path("/dev/video0"),
        identifier="different-camera",
    )

    assert not profiles_module.camera_matches(device, profile)


def test_camera_matches_after_index_change(
    profile: CalibrationProfile,
) -> None:
    device = CameraDevice(
        index=4,
        name="Test Camera",
        path=Path("/dev/video4"),
        identifier="test-camera",
    )

    assert profiles_module.camera_matches(device, profile)


def test_camera_matches_after_name_change(
    profile: CalibrationProfile,
) -> None:
    device = CameraDevice(
        index=0,
        name="Renamed Camera",
        path=Path("/dev/video0"),
        identifier="test-camera",
    )

    assert profiles_module.camera_matches(device, profile)


# Monitor matching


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
    assert profiles_module.monitors_match(monitors, calibrations) == expected


def test_monitors_matches_empty() -> None:
    assert profiles_module.monitors_match([], [])


# Profile loading


def test_load_missing_profile(profile_path: Path) -> None:
    assert load_existing_profile("default", recalibrate=False) is None


def test_load_existing_profile(profile_path: Path) -> None:
    profile = CalibrationProfile(
        camera_identifier="test-camera",
        camera_name="Test Camera",
        monitors=[
            MonitorCalibration(
                name="DP-1",
                pose=HeadPose(pitch=10.0, yaw=20.0, roll=0.0),
            ),
        ],
    )

    save_profile(profile_path, profile)

    assert load_existing_profile("default", recalibrate=False) == profile


def test_load_existing_profile_during_recalibration(
    profile_path: Path,
) -> None:
    profile = CalibrationProfile(
        camera_identifier="test-camera",
        camera_name="Test Camera",
        monitors=[
            MonitorCalibration(
                name="DP-1",
                pose=HeadPose(pitch=10.0, yaw=20.0, roll=0.0),
            ),
        ],
    )

    save_profile(profile_path, profile)

    assert load_existing_profile("default", recalibrate=True) == profile


def test_load_corrupted_profile(profile_path: Path) -> None:
    profile_path.write_text("invalid json", encoding="utf-8")

    with pytest.raises(ValueError):
        load_existing_profile("default", recalibrate=False)


def test_recalibrate_corrupted_profile(
    profile_path: Path,
) -> None:
    profile_path.write_text("invalid json", encoding="utf-8")

    assert load_existing_profile("default", recalibrate=True) is None


def test_recalibrate_legacy_profile(
    profile_path: Path,
) -> None:
    profile_path.write_text(
        '{"monitors": []}',
        encoding="utf-8",
    )

    assert load_existing_profile("default", recalibrate=True) is None


def test_recalibration_does_not_ignore_permission_errors(
    profile_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    profile_path.touch()

    monkeypatch.setattr(
        profiles_module,
        "load_profile",
        Mock(side_effect=PermissionError("Permission denied")),
    )

    with pytest.raises(PermissionError):
        load_existing_profile("default", recalibrate=True)


@pytest.mark.parametrize(
    ("monitors", "expected_error"),
    [
        ([], ValueError),
        (None, TypeError),
        ([{}], KeyError),
        (
            [
                {
                    "name": "",
                    "pose": {
                        "pitch": 10.0,
                        "yaw": 20.0,
                        "roll": 0.0,
                    },
                },
            ],
            ValueError,
        ),
        (
            [
                {
                    "name": "DP-1",
                    "pose": {
                        "pitch": True,
                        "yaw": 20.0,
                        "roll": 0.0,
                    },
                },
            ],
            TypeError,
        ),
    ],
)
@pytest.mark.parametrize("recalibrate", [False, True])
def test_load_existing_invalid_profile(
    profile_path: Path,
    monitors: object,
    expected_error: type[Exception],
    recalibrate: bool,
) -> None:
    data = {
        "camera_identifier": "test-camera",
        "camera_name": "Test Camera",
        "monitors": monitors,
    }

    profile_path.write_text(
        json.dumps(data),
        encoding="utf-8",
    )

    if recalibrate:
        assert load_existing_profile("default", recalibrate=True) is None
    else:
        with pytest.raises(expected_error):
            load_existing_profile("default", recalibrate=False)


def test_recalibration_preserves_invalid_profile(
    profile_path: Path,
) -> None:
    data = {
        "camera_identifier": "test-camera",
        "camera_name": "Test Camera",
        "monitors": [],
    }

    original_content = json.dumps(data)

    profile_path.write_text(
        original_content,
        encoding="utf-8",
    )

    assert load_existing_profile("default", recalibrate=True) is None

    assert profile_path.read_text(encoding="utf-8") == original_content


@pytest.mark.parametrize("recalibrate", [False, True])
def test_load_existing_profile_rejects_directory(
    profile_path: Path,
    recalibrate: bool,
) -> None:
    profile_path.mkdir()

    with pytest.raises(IsADirectoryError):
        load_existing_profile("default", recalibrate=recalibrate)


@pytest.mark.parametrize(
    "error_type",
    [
        PermissionError,
        NotADirectoryError,
        OSError,
    ],
)
@pytest.mark.parametrize("recalibrate", [False, True])
def test_load_existing_profile_propagates_filesystem_errors(
    monkeypatch: pytest.MonkeyPatch,
    profile_path: Path,
    error_type: type[OSError],
    recalibrate: bool,
) -> None:
    def fail_load(path: Path) -> CalibrationProfile:
        raise error_type("Filesystem error")

    monkeypatch.setattr(
        profiles_module,
        "load_profile",
        fail_load,
    )

    with pytest.raises(error_type, match="Filesystem error"):
        load_existing_profile("default", recalibrate=recalibrate)


def test_load_missing_profile_during_recalibration(
    profile_path: Path,
) -> None:
    assert load_existing_profile("default", recalibrate=True) is None

    assert not profile_path.exists()


# Profile listing


def test_list_profiles_missing_directory(
    profiles_dir: Path,
) -> None:
    assert profiles_module.list_profiles() == []
    assert not profiles_dir.exists()


def test_list_profiles_empty_directory(
    profiles_dir: Path,
) -> None:
    profiles_dir.mkdir()

    assert profiles_module.list_profiles() == []


def test_list_profiles_returns_sorted_names(
    profiles_dir: Path,
) -> None:
    profiles_dir.mkdir()

    for name in ["work", "default", "home"]:
        (profiles_dir / f"{name}.json").touch()

    assert profiles_module.list_profiles() == [
        "default",
        "home",
        "work",
    ]


def test_list_profiles_ignores_non_json_files(
    profiles_dir: Path,
) -> None:
    profiles_dir.mkdir()

    (profiles_dir / "default.json").touch()
    (profiles_dir / "notes.txt").touch()
    (profiles_dir / "config.toml").touch()
    (profiles_dir / "backup.json.tmp").touch()

    assert profiles_module.list_profiles() == ["default"]


def test_list_profiles_ignores_directories(
    profiles_dir: Path,
) -> None:
    profiles_dir.mkdir()

    (profiles_dir / "default.json").touch()
    (profiles_dir / "directory.json").mkdir()

    assert profiles_module.list_profiles() == ["default"]


def test_list_profiles_does_not_search_recursively(
    profiles_dir: Path,
) -> None:
    profiles_dir.mkdir()

    nested = profiles_dir / "nested"
    nested.mkdir()

    (profiles_dir / "default.json").touch()
    (nested / "hidden.json").touch()

    assert profiles_module.list_profiles() == ["default"]


def test_list_profiles_does_not_validate_content(
    profiles_dir: Path,
) -> None:
    profiles_dir.mkdir()

    (profiles_dir / "corrupted.json").write_text(
        "invalid json",
        encoding="utf-8",
    )

    assert profiles_module.list_profiles() == ["corrupted"]


# Profile creation


def test_create_profile(
    profile_path: Path,
    device: CameraDevice,
    calibrations: list[MonitorCalibration],
    calibrate_mock: Mock,
) -> None:
    camera = Mock()
    landmarker = Mock()
    monitors = ["DP-1", "HDMI-A-1"]

    result = profiles_module.create_profile(
        name="default",
        monitors=monitors,
        device=device,
        camera=camera,
        landmarker=landmarker,
        duration=3.0,
    )

    calibrate_mock.assert_called_once_with(
        monitors,
        camera,
        landmarker,
        3.0,
    )

    assert result == CalibrationProfile(
        camera_identifier=device.identifier,
        camera_name=device.name,
        monitors=calibrations,
    )

    assert profile_path.is_file()
    assert load_profile(profile_path) == result


def test_create_profile_resolves_requested_name(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    device: CameraDevice,
    calibrate_mock: Mock,
) -> None:
    path = tmp_path / "work.json"
    path_mock = Mock(return_value=path)

    monkeypatch.setattr(
        profiles_module,
        "get_calibration_path",
        path_mock,
    )

    result = profiles_module.create_profile(
        name="work",
        monitors=["DP-1", "HDMI-A-1"],
        device=device,
        camera=Mock(),
        landmarker=Mock(),
        duration=2.0,
    )

    path_mock.assert_called_once_with("work")

    assert load_profile(path) == result


def test_create_profile_replaces_existing_profile(
    profile_path: Path,
    device: CameraDevice,
    valid_profile: CalibrationProfile,
    calibrate_mock: Mock,
) -> None:
    old_profile = replace(
        valid_profile,
        camera_identifier="old-camera",
        camera_name="Old Camera",
    )

    save_profile(profile_path, old_profile)

    result = profiles_module.create_profile(
        name="default",
        monitors=["DP-1", "HDMI-A-1"],
        device=device,
        camera=Mock(),
        landmarker=Mock(),
        duration=2.0,
    )

    assert result != old_profile
    assert load_profile(profile_path) == result
    assert result.camera_identifier == device.identifier
    assert result.camera_name == device.name


def test_create_profile_does_not_save_failed_calibration(
    profile_path: Path,
    device: CameraDevice,
    calibrate_mock: Mock,
) -> None:
    calibrate_mock.side_effect = RuntimeError("Calibration failed")

    with pytest.raises(RuntimeError, match="Calibration failed"):
        profiles_module.create_profile(
            name="default",
            monitors=["DP-1", "HDMI-A-1"],
            device=device,
            camera=Mock(),
            landmarker=Mock(),
            duration=2.0,
        )

    assert not profile_path.exists()


def test_create_profile_preserves_existing_profile_on_failure(
    profile_path: Path,
    device: CameraDevice,
    valid_profile: CalibrationProfile,
    calibrate_mock: Mock,
) -> None:
    save_profile(profile_path, valid_profile)

    original_content = profile_path.read_bytes()

    calibrate_mock.side_effect = RuntimeError("Calibration failed")

    with pytest.raises(RuntimeError, match="Calibration failed"):
        profiles_module.create_profile(
            name="default",
            monitors=["DP-1", "HDMI-A-1"],
            device=device,
            camera=Mock(),
            landmarker=Mock(),
            duration=2.0,
        )

    assert profile_path.read_bytes() == original_content


def test_create_profile_propagates_persistence_error(
    monkeypatch: pytest.MonkeyPatch,
    profile_path: Path,
    device: CameraDevice,
    calibrate_mock: Mock,
) -> None:
    save_mock = Mock(side_effect=PermissionError("Permission denied"))

    monkeypatch.setattr(
        profiles_module,
        "save_profile",
        save_mock,
    )

    with pytest.raises(PermissionError, match="Permission denied"):
        profiles_module.create_profile(
            name="default",
            monitors=["DP-1", "HDMI-A-1"],
            device=device,
            camera=Mock(),
            landmarker=Mock(),
            duration=2.0,
        )

    calibrate_mock.assert_called_once()
    save_mock.assert_called_once()

    assert not profile_path.exists()


# Profile validation


@pytest.mark.parametrize(
    "monitors",
    [
        ["DP-1", "HDMI-A-1"],
        ["HDMI-A-1", "DP-1"],
    ],
)
def test_validate_profile_accepts_compatible_profile(
    valid_profile: CalibrationProfile,
    device: CameraDevice,
    monitors: list[str],
) -> None:
    result = profiles_module.validate_profile(
        name="default",
        profile=valid_profile,
        device=device,
        monitors=monitors,
    )

    assert result is None


def test_validate_profile_accepts_changed_camera_index(
    valid_profile: CalibrationProfile,
    device: CameraDevice,
) -> None:
    changed_device = replace(
        device,
        index=4,
        path=Path("/dev/video4"),
    )

    profiles_module.validate_profile(
        name="default",
        profile=valid_profile,
        device=changed_device,
        monitors=["DP-1", "HDMI-A-1"],
    )


def test_validate_profile_rejects_different_camera(
    valid_profile: CalibrationProfile,
    device: CameraDevice,
) -> None:
    different_device = replace(
        device,
        identifier="different-camera",
        name="Different Camera",
    )

    with pytest.raises(RuntimeError) as exc_info:
        profiles_module.validate_profile(
            name="default",
            profile=valid_profile,
            device=different_device,
            monitors=["DP-1", "HDMI-A-1"],
        )

    message = str(exc_info.value)

    assert "Different Camera" in message
    assert "Test Camera" in message
    assert "--recalibrate" in message


@pytest.mark.parametrize(
    "monitors",
    [
        [],
        ["DP-1"],
        ["DP-1", "HDMI-A-1", "DP-2"],
        ["DP-2", "HDMI-A-2"],
    ],
)
def test_validate_profile_rejects_different_monitors(
    valid_profile: CalibrationProfile,
    device: CameraDevice,
    monitors: list[str],
) -> None:
    with pytest.raises(RuntimeError) as exc_info:
        profiles_module.validate_profile(
            name="work",
            profile=valid_profile,
            device=device,
            monitors=monitors,
        )

    message = str(exc_info.value)

    assert "Connected monitors do not match profile 'work'" in message
    assert "--recalibrate" in message


def test_validate_profile_reports_camera_mismatch_first(
    valid_profile: CalibrationProfile,
    device: CameraDevice,
) -> None:
    different_device = replace(
        device,
        identifier="different-camera",
    )

    with pytest.raises(
        RuntimeError,
        match="Selected camera",
    ):
        profiles_module.validate_profile(
            name="default",
            profile=valid_profile,
            device=different_device,
            monitors=[],
        )
