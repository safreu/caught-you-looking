from math import isfinite


def require_non_empty_string(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"'{field}' must be a string.")

    if not value.strip():
        raise ValueError(f"'{field}' must not be empty.")

    return value


def require_finite_number(value: object, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"'{field}' must be a number.")

    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(f"'{field}' must be a finite number.") from exc

    if not isfinite(number):
        raise ValueError(f"'{field}' must be a finite number.")

    return number
