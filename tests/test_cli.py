from argparse import ArgumentTypeError

import pytest

from caught_you_looking.calibration.profiles import (
    validate_profile_name,
)
from caught_you_looking.cli import validate_socket_timeout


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
