from argparse import ArgumentTypeError

import pytest

from caught_you_looking.validation import (
    validate_camera,
    validate_duration,
    validate_dwell_time,
    validate_fps,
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
