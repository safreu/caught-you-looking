import tomllib
from pathlib import Path

import pytest

from caught_you_looking.config import AppConfig
from caught_you_looking.config_loader import (
    flatten_config,
    load_toml,
    map_config,
    resolve_config,
)


def test_load_toml_missing_file(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"

    assert load_toml(path) == {}
    assert not path.exists()


def test_load_toml_empty_file(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.touch()

    assert load_toml(path) == {}


def test_load_toml_valid_file(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text(
        """
profile = "home"

[camera]
fps = 30
preview = true

[tracking]
window_size = 5
dwell_time = 0.3
""",
        encoding="utf-8",
    )

    assert load_toml(path) == {
        "profile": "home",
        "camera": {
            "fps": 30,
            "preview": True,
        },
        "tracking": {
            "window_size": 5,
            "dwell_time": 0.3,
        },
    }


def test_load_toml_invalid_file(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text("[camera", encoding="utf-8")

    with pytest.raises(tomllib.TOMLDecodeError):
        load_toml(path)


def test_load_toml_permission_error(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    path = tmp_path / "config.toml"

    def deny_access(*args, **kwargs):
        raise PermissionError("Permission denied")

    monkeypatch.setattr(Path, "open", deny_access)

    with pytest.raises(PermissionError):
        load_toml(path)


def test_load_toml_directory_instead_of_file(
    tmp_path: Path,
) -> None:
    path = tmp_path / "config.toml"
    path.mkdir()

    with pytest.raises(IsADirectoryError):
        load_toml(path)


def test_flatten_config_empty() -> None:
    assert flatten_config({}) == {}


def test_flatten_config_top_level_setting() -> None:
    assert flatten_config({"profile": "home"}) == {
        "profile": "home",
    }


def test_flatten_config_nested_settings() -> None:
    data = {
        "camera": {
            "fps": 30,
            "preview": True,
        },
        "tracking": {
            "window_size": 5,
            "dwell_time": 0.3,
        },
    }

    assert flatten_config(data) == {
        "camera.fps": 30,
        "camera.preview": True,
        "tracking.window_size": 5,
        "tracking.dwell_time": 0.3,
    }


def test_flatten_config_mixed_settings() -> None:
    data = {
        "profile": "home",
        "camera": {
            "fps": 30,
        },
    }

    assert flatten_config(data) == {
        "profile": "home",
        "camera.fps": 30,
    }


def test_flatten_config_empty_known_section() -> None:
    assert flatten_config({"camera": {}}) == {}


def test_flatten_config_unknown_section() -> None:
    with pytest.raises(
        ValueError,
        match="Unknown configuration section 'unknown'",
    ):
        flatten_config({"unknown": {"value": 1}})


def test_flatten_config_empty_unknown_section() -> None:
    with pytest.raises(
        ValueError,
        match="Unknown configuration section 'unknown'",
    ):
        flatten_config({"unknown": {}})


def test_flatten_config_unknown_nested_section() -> None:
    with pytest.raises(
        ValueError,
        match=r"Unknown configuration section 'camera\.unknown'",
    ):
        flatten_config({"camera": {"unknown": {}}})


def test_flatten_config_setting_as_section() -> None:
    with pytest.raises(
        ValueError,
        match="Unknown configuration section 'profile'",
    ):
        flatten_config({"profile": {}})


def test_flatten_config_literal_dotted_key() -> None:
    with pytest.raises(
        ValueError,
        match=r"Invalid configuration key 'camera\.fps'",
    ):
        flatten_config({"camera.fps": 30})


def test_flatten_config_nested_literal_dotted_key() -> None:
    with pytest.raises(
        ValueError,
        match=r"Invalid configuration key 'camera\.foo\.bar'",
    ):
        flatten_config({"camera": {"foo.bar": 30}})


def test_flatten_config_conflicting_dotted_key() -> None:
    data = {
        "camera": {"fps": 15},
        "camera.fps": 30,
    }

    with pytest.raises(
        ValueError,
        match=r"Invalid configuration key 'camera\.fps'",
    ):
        flatten_config(data)


def test_map_config_empty() -> None:
    assert map_config({}) == {}


def test_map_config_all_settings() -> None:
    data = {
        "profile": "home",
        "camera": {
            "fps": 30,
            "preview": True,
        },
        "tracking": {
            "window_size": 10,
            "dwell_time": 0.5,
        },
        "calibration": {
            "duration": 3.0,
        },
        "hyprland": {
            "socket_timeout": 4.0,
        },
        "logging": {
            "level": "DEBUG",
        },
    }

    assert map_config(data) == {
        "profile": "home",
        "fps": 30,
        "preview": True,
        "window_size": 10,
        "dwell_time": 0.5,
        "duration": 3.0,
        "socket_timeout": 4.0,
        "log_level": "DEBUG",
    }


def test_map_config_partial_configuration() -> None:
    assert map_config({"camera": {"fps": 30}}) == {
        "fps": 30,
    }


def test_map_config_normalizes_log_level() -> None:
    assert map_config({"logging": {"level": "debug"}}) == {
        "log_level": "DEBUG",
    }


def test_map_config_accepts_integer_numbers() -> None:
    result = map_config(
        {
            "tracking": {"dwell_time": 0},
            "calibration": {"duration": 2},
            "hyprland": {"socket_timeout": 3},
        }
    )

    assert result == {
        "dwell_time": 0.0,
        "duration": 2.0,
        "socket_timeout": 3.0,
    }

    assert all(type(value) is float for value in result.values())


@pytest.mark.parametrize(
    ("data", "key"),
    [
        ({"unknown": 1}, "unknown"),
        ({"camera": {"unknown": 1}}, "camera.unknown"),
        ({"camera": 0}, "camera"),
        ({"recalibrate": True}, "recalibrate"),
        ({"camera": {"index": 0}}, "camera.index"),
        ({"fps": 30}, "fps"),
        ({"log_level": "DEBUG"}, "log_level"),
    ],
)
def test_map_config_unknown_setting(data, key) -> None:
    with pytest.raises(ValueError) as exc_info:
        map_config(data)

    assert f"Unknown configuration setting '{key}'" in str(exc_info.value)


@pytest.mark.parametrize(
    ("data", "key"),
    [
        ({"profile": 123}, "profile"),
        ({"profile": True}, "profile"),
        ({"camera": {"fps": "30"}}, "camera.fps"),
        ({"camera": {"fps": 30.0}}, "camera.fps"),
        ({"camera": {"fps": True}}, "camera.fps"),
        ({"camera": {"preview": "true"}}, "camera.preview"),
        ({"camera": {"preview": 1}}, "camera.preview"),
        (
            {"tracking": {"window_size": 5.0}},
            "tracking.window_size",
        ),
        (
            {"tracking": {"window_size": True}},
            "tracking.window_size",
        ),
        (
            {"tracking": {"dwell_time": "0.3"}},
            "tracking.dwell_time",
        ),
        (
            {"tracking": {"dwell_time": False}},
            "tracking.dwell_time",
        ),
        (
            {"calibration": {"duration": "2"}},
            "calibration.duration",
        ),
        (
            {"calibration": {"duration": True}},
            "calibration.duration",
        ),
        (
            {"hyprland": {"socket_timeout": "2"}},
            "hyprland.socket_timeout",
        ),
        (
            {"hyprland": {"socket_timeout": False}},
            "hyprland.socket_timeout",
        ),
        ({"logging": {"level": 10}}, "logging.level"),
    ],
)
def test_map_config_invalid_type(data, key) -> None:
    with pytest.raises(ValueError) as exc_info:
        map_config(data)

    assert f"Invalid configuration setting '{key}'" in str(exc_info.value)


@pytest.mark.parametrize(
    ("data", "key"),
    [
        ({"profile": ""}, "profile"),
        ({"profile": "../home"}, "profile"),
        ({"profile": "my profile"}, "profile"),
        ({"camera": {"fps": 0}}, "camera.fps"),
        ({"camera": {"fps": -1}}, "camera.fps"),
        (
            {"tracking": {"window_size": 0}},
            "tracking.window_size",
        ),
        (
            {"tracking": {"window_size": -1}},
            "tracking.window_size",
        ),
        (
            {"tracking": {"dwell_time": -0.1}},
            "tracking.dwell_time",
        ),
        (
            {"tracking": {"dwell_time": float("nan")}},
            "tracking.dwell_time",
        ),
        (
            {"tracking": {"dwell_time": float("inf")}},
            "tracking.dwell_time",
        ),
        (
            {"calibration": {"duration": 0}},
            "calibration.duration",
        ),
        (
            {"calibration": {"duration": -1}},
            "calibration.duration",
        ),
        (
            {"calibration": {"duration": float("nan")}},
            "calibration.duration",
        ),
        (
            {"calibration": {"duration": float("inf")}},
            "calibration.duration",
        ),
        (
            {"hyprland": {"socket_timeout": 0}},
            "hyprland.socket_timeout",
        ),
        (
            {"hyprland": {"socket_timeout": -1}},
            "hyprland.socket_timeout",
        ),
        (
            {"hyprland": {"socket_timeout": float("nan")}},
            "hyprland.socket_timeout",
        ),
        (
            {"hyprland": {"socket_timeout": float("inf")}},
            "hyprland.socket_timeout",
        ),
        ({"logging": {"level": "invalid"}}, "logging.level"),
        ({"logging": {"level": ""}}, "logging.level"),
    ],
)
def test_map_config_invalid_value(data, key) -> None:
    with pytest.raises(ValueError) as exc_info:
        map_config(data)

    assert f"Invalid configuration setting '{key}'" in str(exc_info.value)


def test_resolve_config_missing_file(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"

    assert resolve_config(path, {}) == AppConfig()


def test_resolve_config_empty_file(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.touch()

    assert resolve_config(path, {}) == AppConfig()


def test_resolve_config_toml_overrides(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text(
        """
profile = "home"

[camera]
fps = 30
preview = true
""",
        encoding="utf-8",
    )

    assert resolve_config(path, {}) == AppConfig(
        profile="home",
        fps=30,
        preview=True,
    )


def test_resolve_config_cli_overrides(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"

    overrides = {
        "profile": "work",
        "fps": 30,
        "camera": 2,
        "recalibrate": True,
    }

    assert resolve_config(path, overrides) == AppConfig(
        profile="work",
        fps=30,
        camera=2,
        recalibrate=True,
    )


def test_resolve_config_cli_overrides_toml(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text(
        """
profile = "home"

[camera]
fps = 30
preview = true

[tracking]
window_size = 10
""",
        encoding="utf-8",
    )

    overrides = {
        "profile": "work",
        "fps": 60,
        "preview": False,
    }

    assert resolve_config(path, overrides) == AppConfig(
        profile="work",
        fps=60,
        preview=False,
        window_size=10,
    )


def test_resolve_config_combines_distinct_overrides(
    tmp_path: Path,
) -> None:
    path = tmp_path / "config.toml"
    path.write_text(
        """
[camera]
fps = 30

[logging]
level = "DEBUG"
""",
        encoding="utf-8",
    )

    overrides = {
        "window_size": 10,
        "dwell_time": 0.5,
    }

    assert resolve_config(path, overrides) == AppConfig(
        fps=30,
        log_level="DEBUG",
        window_size=10,
        dwell_time=0.5,
    )


def test_resolve_config_explicit_default_overrides_toml(
    tmp_path: Path,
) -> None:
    path = tmp_path / "config.toml"
    path.write_text(
        "[camera]\nfps = 30\n",
        encoding="utf-8",
    )

    default_fps = AppConfig().fps

    assert resolve_config(path, {"fps": default_fps}).fps == default_fps


def test_resolve_config_false_overrides_true(
    tmp_path: Path,
) -> None:
    path = tmp_path / "config.toml"
    path.write_text(
        "[camera]\npreview = true\n",
        encoding="utf-8",
    )

    assert resolve_config(path, {"preview": False}).preview is False


def test_resolve_config_zero_overrides_nonzero(
    tmp_path: Path,
) -> None:
    path = tmp_path / "config.toml"
    path.write_text(
        "[tracking]\ndwell_time = 0.5\n",
        encoding="utf-8",
    )

    assert resolve_config(path, {"dwell_time": 0.0}).dwell_time == 0.0


def test_resolve_config_invalid_toml(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text("[camera", encoding="utf-8")

    with pytest.raises(tomllib.TOMLDecodeError):
        resolve_config(path, {})


def test_resolve_config_invalid_setting(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text(
        "[camera]\nfps = -1\n",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match=r"Invalid configuration setting 'camera\.fps'",
    ):
        resolve_config(path, {})


def test_resolve_config_cli_does_not_hide_invalid_toml(
    tmp_path: Path,
) -> None:
    path = tmp_path / "config.toml"
    path.write_text(
        "[camera]\nfps = -1\n",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match=r"Invalid configuration setting 'camera\.fps'",
    ):
        resolve_config(path, {"fps": 30})


def test_resolve_config_does_not_modify_file(
    tmp_path: Path,
) -> None:
    path = tmp_path / "config.toml"
    content = "# My configuration\n[camera]\nfps = 30\n"

    path.write_text(content, encoding="utf-8")

    resolve_config(path, {"fps": 60})

    assert path.read_text(encoding="utf-8") == content


@pytest.mark.parametrize(
    ("section", "setting"),
    [
        ("tracking", "dwell_time"),
        ("calibration", "duration"),
        ("hyprland", "socket_timeout"),
    ],
)
@pytest.mark.parametrize("value", [10**400, -(10**400)])
def test_map_config_rejects_numeric_overflow(
    section: str,
    setting: str,
    value: int,
) -> None:
    data = {
        section: {
            setting: value,
        },
    }

    with pytest.raises(ValueError) as exc_info:
        map_config(data)

    message = str(exc_info.value)

    assert f"Invalid configuration setting '{section}.{setting}'" in message
    assert "Number is outside the representable float range." in message


def test_resolve_config_rejects_numeric_overflow(
    tmp_path: Path,
) -> None:
    path = tmp_path / "config.toml"

    path.write_text(
        f"[tracking]\ndwell_time = {10**400}\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError) as exc_info:
        resolve_config(path, {})

    message = str(exc_info.value)

    assert "Invalid configuration setting 'tracking.dwell_time'" in message
    assert "Number is outside the representable float range." in message
