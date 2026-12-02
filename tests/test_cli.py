import argparse
import sys
from argparse import ArgumentTypeError
from typing import Any

import pytest

from caught_you_looking.cli import (
    config_overrides_from_args,
    parse_args,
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


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("0.1", 0.1),
        ("1", 1.0),
        ("2.0", 2.0),
        ("10", 10.0),
        ("100.5", 100.5),
    ],
)
def test_valid_socket_timeout(
    value: str,
    expected: float,
) -> None:
    result = validate_socket_timeout(value)

    assert isinstance(result, float)
    assert result == pytest.approx(expected)


@pytest.mark.parametrize(
    "value",
    [
        "0",
        "-1",
        "-0.5",
        "inf",
        "-inf",
        "nan",
    ],
)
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
    ("value", "expected"),
    [
        ("0", 0),
        ("1", 1),
        ("2", 2),
        ("10", 10),
    ],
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
    ("value", "expected"),
    [
        ("1", 1),
        ("10", 10),
        ("15", 15),
        ("30", 30),
        ("60", 60),
    ],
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
    ("value", "expected"),
    [
        ("1", 1),
        ("5", 5),
        ("10", 10),
        ("100", 100),
    ],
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
    [
        ("0", 0.0),
        ("0.1", 0.1),
        ("0.6", 0.6),
        ("1", 1.0),
        ("5.5", 5.5),
    ],
)
def test_validate_dwell_time_valid(value: str, expected: float) -> None:
    assert validate_dwell_time(value) == pytest.approx(expected)


@pytest.mark.parametrize(
    "value",
    ["-0.1", "-1", "nan", "inf", "-inf"],
)
def test_validate_dwell_time_invalid_range(value: str) -> None:
    with pytest.raises(ArgumentTypeError):
        validate_dwell_time(value)


@pytest.mark.parametrize("value", ["abc", "", "1.2.3"])
def test_validate_dwell_time_invalid(value: str) -> None:
    with pytest.raises(ValueError):
        validate_dwell_time(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("0.1", 0.1),
        ("1", 1.0),
        ("2", 2.0),
        ("5.5", 5.5),
    ],
)
def test_validate_duration_valid(value: str, expected: float) -> None:
    assert validate_duration(value) == pytest.approx(expected)


@pytest.mark.parametrize(
    "value",
    ["0", "-0.1", "-1", "nan", "inf", "-inf"],
)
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
def test_validate_log_level_valid(
    value: str,
    expected: str,
) -> None:
    assert validate_log_level(value) == expected


@pytest.mark.parametrize(
    "value",
    ["", "invalid", "TRACE", "10", " INFO "],
)
def test_validate_log_level_invalid(value: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        validate_log_level(value)


def test_config_overrides_from_args_empty() -> None:
    args = argparse.Namespace()

    assert config_overrides_from_args(args) == {}


def test_config_overrides_from_args_valid_fields() -> None:
    args = argparse.Namespace(
        profile="home",
        fps=30,
        preview=True,
        window_size=10,
    )

    assert config_overrides_from_args(args) == {
        "profile": "home",
        "fps": 30,
        "preview": True,
        "window_size": 10,
    }


def test_config_overrides_from_args_excludes_listing_flags() -> None:
    args = argparse.Namespace(
        fps=30,
        list_profiles=True,
        list_cameras=False,
    )

    assert config_overrides_from_args(args) == {
        "fps": 30,
    }


def test_config_overrides_from_args_excludes_unknown_fields() -> None:
    args = argparse.Namespace(
        fps=30,
        unknown="value",
    )

    assert config_overrides_from_args(args) == {
        "fps": 30,
    }


def test_config_overrides_from_args_preserves_falsy_values() -> None:
    args = argparse.Namespace(
        preview=False,
        dwell_time=0.0,
        camera=0,
        recalibrate=False,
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
    monkeypatch: pytest.MonkeyPatch,
    arguments: list[str],
    field: str,
    expected: Any,
) -> None:
    monkeypatch.setattr(sys, "argv", ["cyl", *arguments])

    args = parse_args()
    overrides = config_overrides_from_args(args)

    assert field in overrides
    assert overrides[field] == expected


def test_parse_args_multiple_overrides(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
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

    args = parse_args()

    assert config_overrides_from_args(args) == {
        "profile": "home",
        "fps": 30,
        "preview": False,
        "log_level": "DEBUG",
        "camera": None,
        "recalibrate": False,
    }


def test_parse_args_no_persistent_overrides(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "argv", ["cyl"])

    args = parse_args()

    assert config_overrides_from_args(args) == {
        "camera": None,
        "recalibrate": False,
    }
