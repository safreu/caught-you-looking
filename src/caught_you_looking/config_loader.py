import logging
import tomllib
from argparse import ArgumentTypeError
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from caught_you_looking.config import AppConfig
from caught_you_looking.validation import (
    validate_duration,
    validate_dwell_time,
    validate_fps,
    validate_log_level,
    validate_profile_name,
    validate_socket_timeout,
    validate_window_size,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ConfigField:
    name: str
    validator: Callable[[Any], Any]


CONFIG_FIELDS: dict[str, ConfigField] = {
    "profile": ConfigField(
        name="profile",
        validator=lambda value: validate_profile_name(require_type(value, str)),
    ),
    "camera.fps": ConfigField(
        name="fps",
        validator=lambda value: validate_fps(str(require_type(value, int))),
    ),
    "camera.preview": ConfigField(
        name="preview",
        validator=lambda value: require_type(value, bool),
    ),
    "tracking.window_size": ConfigField(
        name="window_size",
        validator=lambda value: validate_window_size(str(require_type(value, int))),
    ),
    "tracking.dwell_time": ConfigField(
        name="dwell_time",
        validator=lambda value: validate_dwell_time(str(require_number(value))),
    ),
    "calibration.duration": ConfigField(
        name="duration",
        validator=lambda value: validate_duration(str(require_number(value))),
    ),
    "hyprland.socket_timeout": ConfigField(
        name="socket_timeout",
        validator=lambda value: validate_socket_timeout(str(require_number(value))),
    ),
    "logging.level": ConfigField(
        name="log_level",
        validator=lambda value: validate_log_level(require_type(value, str)),
    ),
}

CONFIG_SECTIONS = {key.rsplit(".", 1)[0] for key in CONFIG_FIELDS if "." in key}


def load_toml(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as file:
            return tomllib.load(file)

    except FileNotFoundError:
        logger.debug("No configuration file found at '%s'.", path)
        return {}


def require_type[T](value: Any, expected: type[T]) -> T:
    if type(value) is not expected:
        raise ValueError(
            f"Expected type {expected.__name__}, got {type(value).__name__}."
        )

    return value


def require_number(value: Any) -> float:
    if type(value) not in (int, float):
        raise ValueError(f"Expected a number, got {type(value).__name__}.")

    try:
        return float(value)
    except OverflowError as exc:
        raise ValueError("Number is outside the representable float range.") from exc


def flatten_config(
    data: dict[str, Any],
    prefix: str = "",
) -> dict[str, Any]:
    flattened: dict[str, Any] = {}

    for key, value in data.items():
        full_key = f"{prefix}.{key}" if prefix else key

        if "." in key:
            raise ValueError(f"Invalid configuration key '{full_key}'.")

        if isinstance(value, dict):
            if full_key not in CONFIG_SECTIONS:
                raise ValueError(f"Unknown configuration section '{full_key}'.")
            flattened.update(flatten_config(value, full_key))
        else:
            flattened[full_key] = value

    return flattened


def map_config(data: dict[str, Any]) -> dict[str, Any]:
    flattened = flatten_config(data)
    mapped: dict[str, Any] = {}

    for key, value in flattened.items():
        if key not in CONFIG_FIELDS:
            raise ValueError(f"Unknown configuration setting '{key}'.")

        field = CONFIG_FIELDS[key]

        try:
            mapped[field.name] = field.validator(value)
        except (ArgumentTypeError, ValueError) as exc:
            raise ValueError(f"Invalid configuration setting '{key}': {exc}") from exc

    return mapped


def resolve_config(path: Path, cli_overrides: dict[str, Any]) -> AppConfig:
    toml_data = load_toml(path)
    toml_overrides = map_config(toml_data)

    merged = toml_overrides | cli_overrides

    return AppConfig(**merged)
