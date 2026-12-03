import pytest

from caught_you_looking.calibration.validation import (
    require_finite_number,
    require_non_empty_string,
)


@pytest.mark.parametrize(
    "value",
    [
        "DP-1",
        "Test Camera",
        "/dev/v4l/by-id/test-camera",
        "  Test Camera  ",
        "äöü",
    ],
)
def test_require_non_empty_string_accepts_valid_strings(
    value: str,
) -> None:
    assert require_non_empty_string(value, "field") == value


@pytest.mark.parametrize(
    "value",
    [
        "",
        " ",
        "\t",
        "\n",
        " \t\n ",
    ],
)
def test_require_non_empty_string_rejects_empty_strings(
    value: str,
) -> None:
    with pytest.raises(ValueError, match="field"):
        require_non_empty_string(value, "field")


@pytest.mark.parametrize(
    "value",
    [
        None,
        42,
        1.5,
        True,
        [],
        {},
    ],
)
def test_require_non_empty_string_rejects_invalid_types(
    value: object,
) -> None:
    with pytest.raises(TypeError, match="field"):
        require_non_empty_string(value, "field")


@pytest.mark.parametrize(
    "value",
    [
        0,
        42,
        -42,
        0.0,
        12.5,
        -12.5,
        1e100,
        -1e100,
    ],
)
def test_require_finite_number_accepts_valid_numbers(
    value: float,
) -> None:
    result = require_finite_number(value, "field")

    assert result == float(value)
    assert isinstance(result, float)


@pytest.mark.parametrize(
    "value",
    [
        True,
        False,
        None,
        "42",
        "12.5",
        [],
        {},
    ],
)
def test_require_finite_number_rejects_invalid_types(
    value: object,
) -> None:
    with pytest.raises(TypeError, match="field"):
        require_finite_number(value, "field")


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_require_finite_number_rejects_non_finite_numbers(
    value: float,
) -> None:
    with pytest.raises(ValueError, match="field"):
        require_finite_number(value, "field")


@pytest.mark.parametrize("value", [10**400, -(10**400)])
def test_require_finite_number_rejects_overflow(
    value: int,
) -> None:
    with pytest.raises(ValueError, match="field"):
        require_finite_number(value, "field")
