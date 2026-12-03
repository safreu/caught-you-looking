from pathlib import Path

import pytest

from caught_you_looking.paths import (
    get_calibration_path,
    get_calibrations_dir,
    get_config_dir,
    get_config_path,
    get_data_dir,
    get_model_dir,
    get_model_path,
)


def test_get_config_dir_uses_xdg_config_home(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))

    assert get_config_dir() == tmp_path / "cyl"


def test_get_config_dir_uses_default_when_unset(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))

    assert get_config_dir() == tmp_path / ".config" / "cyl"


def test_get_config_dir_uses_default_when_empty(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", "")
    monkeypatch.setenv("HOME", str(tmp_path))

    assert get_config_dir() == tmp_path / ".config" / "cyl"


def test_get_config_dir_rejects_relative_xdg_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", "relative/config")
    monkeypatch.setenv("HOME", str(tmp_path))

    assert get_config_dir() == tmp_path / ".config" / "cyl"


def test_get_config_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))

    assert get_config_path() == tmp_path / "cyl" / "config.toml"


def test_get_config_dir_does_not_create_directory(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))

    config_dir = get_config_dir()

    assert not config_dir.exists()


def test_get_data_dir_uses_xdg_data_home(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    assert get_data_dir() == tmp_path / "cyl"


def test_get_data_dir_uses_default_when_unset(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))

    assert get_data_dir() == tmp_path / ".local" / "share" / "cyl"


def test_get_data_dir_uses_default_when_empty(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", "")
    monkeypatch.setenv("HOME", str(tmp_path))

    assert get_data_dir() == tmp_path / ".local" / "share" / "cyl"


def test_get_data_dir_rejects_relative_xdg_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", "relative/data")
    monkeypatch.setenv("HOME", str(tmp_path))

    assert get_data_dir() == tmp_path / ".local" / "share" / "cyl"


def test_get_calibrations_dir(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    assert get_calibrations_dir() == (tmp_path / "cyl" / "calibrations")


@pytest.mark.parametrize(
    "profile",
    ["default", "home", "work", "dual-monitor", "test_profile"],
)
def test_get_calibration_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    profile: str,
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    assert get_calibration_path(profile) == (
        tmp_path / "cyl" / "calibrations" / f"{profile}.json"
    )


def test_get_model_dir(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    assert get_model_dir() == tmp_path / "cyl" / "models"


def test_get_model_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    assert get_model_path() == (tmp_path / "cyl" / "models" / "face_landmarker.task")


def test_data_path_getters_do_not_create_directories(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    data_dir = get_data_dir()
    calibrations_dir = get_calibrations_dir()
    calibration_path = get_calibration_path("default")
    model_dir = get_model_dir()
    model_path = get_model_path()

    assert not data_dir.exists()
    assert not calibrations_dir.exists()
    assert not calibration_path.exists()
    assert not model_dir.exists()
    assert not model_path.exists()


def test_get_config_path_does_not_create_files(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))

    config_path = get_config_path()

    assert not config_path.exists()
    assert not config_path.parent.exists()


def test_config_and_data_directories_are_independent(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    config_home = tmp_path / "config"
    data_home = tmp_path / "data"

    monkeypatch.setenv("XDG_CONFIG_HOME", str(config_home))
    monkeypatch.setenv("XDG_DATA_HOME", str(data_home))

    assert get_config_dir() == config_home / "cyl"
    assert get_data_dir() == data_home / "cyl"


def test_data_dir_does_not_use_xdg_config_home(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "custom-config"))
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)

    assert get_data_dir() == tmp_path / ".local" / "share" / "cyl"


def test_config_dir_does_not_use_xdg_data_home(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "custom-data"))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)

    assert get_config_dir() == tmp_path / ".config" / "cyl"
