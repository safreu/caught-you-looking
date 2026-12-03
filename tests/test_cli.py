import argparse
import sys
from argparse import ArgumentTypeError
from pathlib import Path
from typing import Any
from unittest.mock import Mock

import pytest

from caught_you_looking.calibration import profiles as profiles_module
from caught_you_looking.cli import (
    config_overrides_from_args,
    parse_args,
    print_cameras,
    print_profiles,
)
from caught_you_looking.validation import (
    validate_camera,
    validate_duration,
    validate_dwell_time,
    validate_fps,
    validate_log_level,
    validate_profile_name,
    validate_socket_timeout,
    validate_window_size,
)
from caught_you_looking.vision import discovery as discovery_module
from caught_you_looking.vision.discovery import CameraDevice


@pytest.mark.parametrize(
    ("value", "expected"),
    [("0.1", 0.1), ("1", 1.0), ("2.0", 2.0), ("10", 10.0), ("100.5", 100.5)],
)
def test_valid_socket_timeout(value: str, expected: float) -> None:
    result = validate_socket_timeout(value)
    assert isinstance(result, float)
    assert result == pytest.approx(expected)


@pytest.mark.parametrize("value", ["0", "-1", "-0.5", "inf", "-inf", "nan"])
def test_invalid_socket_timeout(value: str) -> None:
    with pytest.raises(ArgumentTypeError):
        validate_socket_timeout(value)


@pytest.mark.parametrize("value", ["", "abc", "1.2.3"])
def test_non_numeric_socket_timeout(value: str) -> None:
    with pytest.raises(ValueError):
        validate_socket_timeout(value)


@pytest.mark.parametrize(
    "name",
    [
        "default",
        "home",
        "office",
        "HomeOffice",
        "home-office",
        "home_office",
        "profile123",
    ],
)
def test_valid_profile_name(name: str) -> None:
    assert validate_profile_name(name) == name


@pytest.mark.parametrize(
    "name",
    [
        "",
        ".",
        "..",
        "../home",
        "/home",
        "home/office",
        "home office",
        "home.json",
        "home@office",
    ],
)
def test_invalid_profile_name(name: str) -> None:
    with pytest.raises(ValueError):
        validate_profile_name(name)


@pytest.mark.parametrize(
    ("value", "expected"), [("0", 0), ("1", 1), ("2", 2), ("10", 10)]
)
def test_validate_camera_valid(value: str, expected: int) -> None:
    assert validate_camera(value) == expected


@pytest.mark.parametrize("value", ["-1", "-10"])
def test_validate_camera_negative(value: str) -> None:
    with pytest.raises(ArgumentTypeError):
        validate_camera(value)


@pytest.mark.parametrize("value", ["abc", "", "1.5"])
def test_validate_camera_invalid(value: str) -> None:
    with pytest.raises(ValueError):
        validate_camera(value)


@pytest.mark.parametrize(
    ("value", "expected"), [("1", 1), ("10", 10), ("15", 15), ("30", 30), ("60", 60)]
)
def test_validate_fps_valid(value: str, expected: int) -> None:
    assert validate_fps(value) == expected


@pytest.mark.parametrize("value", ["0", "-1", "-30"])
def test_validate_fps_nonpositive(value: str) -> None:
    with pytest.raises(ArgumentTypeError):
        validate_fps(value)


@pytest.mark.parametrize("value", ["abc", "", "15.5"])
def test_validate_fps_invalid(value: str) -> None:
    with pytest.raises(ValueError):
        validate_fps(value)


@pytest.mark.parametrize(
    ("value", "expected"), [("1", 1), ("5", 5), ("10", 10), ("100", 100)]
)
def test_validate_window_size_valid(value: str, expected: int) -> None:
    assert validate_window_size(value) == expected


@pytest.mark.parametrize("value", ["0", "-1", "-10"])
def test_validate_window_size_nonpositive(value: str) -> None:
    with pytest.raises(ArgumentTypeError):
        validate_window_size(value)


@pytest.mark.parametrize("value", ["abc", "", "1.5"])
def test_validate_window_size_invalid(value: str) -> None:
    with pytest.raises(ValueError):
        validate_window_size(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [("0", 0.0), ("0.1", 0.1), ("0.6", 0.6), ("1", 1.0), ("5.5", 5.5)],
)
def test_validate_dwell_time_valid(value: str, expected: float) -> None:
    assert validate_dwell_time(value) == pytest.approx(expected)


@pytest.mark.parametrize("value", ["-0.1", "-1", "nan", "inf", "-inf"])
def test_validate_dwell_time_invalid_range(value: str) -> None:
    with pytest.raises(ArgumentTypeError):
        validate_dwell_time(value)


@pytest.mark.parametrize("value", ["abc", "", "1.2.3"])
def test_validate_dwell_time_invalid(value: str) -> None:
    with pytest.raises(ValueError):
        validate_dwell_time(value)


@pytest.mark.parametrize(
    ("value", "expected"), [("0.1", 0.1), ("1", 1.0), ("2", 2.0), ("5.5", 5.5)]
)
def test_validate_duration_valid(value: str, expected: float) -> None:
    assert validate_duration(value) == pytest.approx(expected)


@pytest.mark.parametrize("value", ["0", "-0.1", "-1", "nan", "inf", "-inf"])
def test_validate_duration_invalid_range(value: str) -> None:
    with pytest.raises(ArgumentTypeError):
        validate_duration(value)


@pytest.mark.parametrize("value", ["abc", "", "1.2.3"])
def test_validate_duration_invalid(value: str) -> None:
    with pytest.raises(ValueError):
        validate_duration(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("DEBUG", "DEBUG"),
        ("debug", "DEBUG"),
        ("Info", "INFO"),
        ("warning", "WARNING"),
        ("ERROR", "ERROR"),
        ("critical", "CRITICAL"),
    ],
)
def test_validate_log_level_valid(value: str, expected: str) -> None:
    assert validate_log_level(value) == expected


@pytest.mark.parametrize("value", ["", "invalid", "TRACE", "10", " INFO "])
def test_validate_log_level_invalid(value: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        validate_log_level(value)


def test_config_overrides_from_args_empty() -> None:
    assert config_overrides_from_args(argparse.Namespace()) == {}


def test_config_overrides_from_args_valid_fields() -> None:
    args = argparse.Namespace(profile="home", fps=30, preview=True, window_size=10)
    assert config_overrides_from_args(args) == {
        "profile": "home",
        "fps": 30,
        "preview": True,
        "window_size": 10,
    }


def test_config_overrides_from_args_excludes_listing_flags() -> None:
    args = argparse.Namespace(fps=30, list_profiles=True, list_cameras=False)
    assert config_overrides_from_args(args) == {"fps": 30}


def test_config_overrides_from_args_excludes_unknown_fields() -> None:
    args = argparse.Namespace(fps=30, unknown="value")
    assert config_overrides_from_args(args) == {"fps": 30}


def test_config_overrides_from_args_preserves_falsy_values() -> None:
    args = argparse.Namespace(
        preview=False, dwell_time=0.0, camera=0, recalibrate=False
    )
    assert config_overrides_from_args(args) == {
        "preview": False,
        "dwell_time": 0.0,
        "camera": 0,
        "recalibrate": False,
    }


def test_parse_args_suppresses_persistent_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "argv", ["cyl"])
    args = parse_args()
    persistent_fields = {
        "profile",
        "fps",
        "duration",
        "window_size",
        "dwell_time",
        "socket_timeout",
        "preview",
        "log_level",
    }
    assert persistent_fields.isdisjoint(vars(args))


def test_parse_args_preserves_cli_only_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "argv", ["cyl"])
    args = parse_args()
    assert args.camera is None
    assert args.recalibrate is False
    assert args.list_profiles is False
    assert args.list_cameras is False


@pytest.mark.parametrize(
    ("arguments", "field", "expected"),
    [
        (["--profile", "home"], "profile", "home"),
        (["--fps", "30"], "fps", 30),
        (["--fps", "15"], "fps", 15),
        (["--duration", "3"], "duration", 3.0),
        (["--window-size", "10"], "window_size", 10),
        (["--dwell-time", "0"], "dwell_time", 0.0),
        (["--socket-timeout", "4"], "socket_timeout", 4.0),
        (["--preview"], "preview", True),
        (["--no-preview"], "preview", False),
        (["--log-level", "debug"], "log_level", "DEBUG"),
        (["--camera", "0"], "camera", 0),
        (["--recalibrate"], "recalibrate", True),
    ],
)
def test_parse_args_explicit_override(
    monkeypatch: pytest.MonkeyPatch, arguments: list[str], field: str, expected: Any
) -> None:
    monkeypatch.setattr(sys, "argv", ["cyl", *arguments])
    overrides = config_overrides_from_args(parse_args())
    assert field in overrides
    assert overrides[field] == expected


def test_parse_args_multiple_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "cyl",
            "--profile",
            "home",
            "--fps",
            "30",
            "--no-preview",
            "--log-level",
            "debug",
        ],
    )
    assert config_overrides_from_args(parse_args()) == {
        "profile": "home",
        "fps": 30,
        "preview": False,
        "log_level": "DEBUG",
        "camera": None,
        "recalibrate": False,
    }


def test_parse_args_no_persistent_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["cyl"])
    assert config_overrides_from_args(parse_args()) == {
        "camera": None,
        "recalibrate": False,
    }


# Profile listing


@pytest.mark.parametrize(
    ("profiles", "expected"),
    [
        ([], "No available profiles.\n"),
        (["default"], "default\n"),
        (["default", "home", "work"], "default\nhome\nwork\n"),
        (["work", "home"], "work\nhome\n"),
    ],
)
def test_print_profiles(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    profiles: list[str],
    expected: str,
) -> None:
    mock = Mock(return_value=profiles)
    monkeypatch.setattr(profiles_module, "list_profiles", mock)
    assert print_profiles() is None
    mock.assert_called_once_with()
    captured = capsys.readouterr()
    assert captured.out == expected
    assert captured.err == ""


def test_print_profiles_propagates_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        profiles_module,
        "list_profiles",
        Mock(side_effect=PermissionError("Permission denied")),
    )
    with pytest.raises(PermissionError, match="Permission denied"):
        print_profiles()
    assert capsys.readouterr().out == ""


# Camera listing


@pytest.fixture
def cameras() -> list[CameraDevice]:
    return [
        CameraDevice(0, "Integrated Camera", Path("/dev/video0"), "internal"),
        CameraDevice(4, "USB Camera", Path("/dev/video4"), "usb"),
    ]


@pytest.mark.parametrize(
    ("indices", "expected"),
    [
        ([], "No available cameras.\n"),
        ([0], "0: Integrated Camera (/dev/video0)\n"),
        ([0, 1], "0: Integrated Camera (/dev/video0)\n4: USB Camera (/dev/video4)\n"),
        ([1, 0], "4: USB Camera (/dev/video4)\n0: Integrated Camera (/dev/video0)\n"),
    ],
)
def test_print_cameras(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    cameras: list[CameraDevice],
    indices: list[int],
    expected: str,
) -> None:
    mock = Mock(return_value=[cameras[index] for index in indices])
    monkeypatch.setattr(discovery_module, "discover_cameras", mock)
    assert print_cameras() is None
    mock.assert_called_once_with()
    captured = capsys.readouterr()
    assert captured.out == expected
    assert captured.err == ""


def test_print_cameras_propagates_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        discovery_module,
        "discover_cameras",
        Mock(side_effect=RuntimeError("Discovery failed")),
    )
    with pytest.raises(RuntimeError, match="Discovery failed"):
        print_cameras()
    assert capsys.readouterr().out == ""


# Listing arguments


@pytest.mark.parametrize(
    ("flag", "profiles", "cameras"),
    [("--list-profiles", True, False), ("--list-cameras", False, True)],
)
def test_parse_args_listing_flags(
    monkeypatch: pytest.MonkeyPatch, flag: str, profiles: bool, cameras: bool
) -> None:
    monkeypatch.setattr(sys, "argv", ["cyl", flag])
    args = parse_args()
    assert args.list_profiles is profiles
    assert args.list_cameras is cameras
    assert config_overrides_from_args(args) == {"camera": None, "recalibrate": False}


def test_parse_args_rejects_combined_listing_flags(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["cyl", "--list-profiles", "--list-cameras"])
    with pytest.raises(SystemExit) as exc_info:
        parse_args()
    assert exc_info.value.code == 2
    error = capsys.readouterr().err
    assert "--list-profiles" in error
    assert "--list-cameras" in error
