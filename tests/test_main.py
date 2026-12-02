import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from caught_you_looking import application, cli
from caught_you_looking import main as main_module
from caught_you_looking.config import AppConfig


@pytest.fixture
def config_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Path:
    path = tmp_path / "config.toml"

    monkeypatch.setattr(
        main_module,
        "get_config_path",
        lambda: path,
    )

    return path


@pytest.fixture
def run_mock(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mock = Mock()
    monkeypatch.setattr(application, "run", mock)
    return mock


@pytest.fixture
def logging_mock(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mock = Mock()
    monkeypatch.setattr(main_module, "configure_logging", mock)
    return mock


def test_main_uses_default_configuration(
    monkeypatch: pytest.MonkeyPatch,
    config_path: Path,
    run_mock: Mock,
    logging_mock: Mock,
) -> None:
    monkeypatch.setattr(sys, "argv", ["cyl"])

    assert main_module.main() == 0

    run_mock.assert_called_once_with(AppConfig())
    logging_mock.assert_called_once_with(AppConfig().log_level)


def test_main_uses_toml_configuration(
    monkeypatch: pytest.MonkeyPatch,
    config_path: Path,
    run_mock: Mock,
    logging_mock: Mock,
) -> None:
    config_path.write_text(
        """
profile = "home"

[camera]
fps = 30

[logging]
level = "DEBUG"
""",
        encoding="utf-8",
    )

    monkeypatch.setattr(sys, "argv", ["cyl"])

    assert main_module.main() == 0

    run_mock.assert_called_once_with(
        AppConfig(
            profile="home",
            fps=30,
            log_level="DEBUG",
        )
    )
    logging_mock.assert_called_once_with("DEBUG")


def test_main_cli_overrides_toml(
    monkeypatch: pytest.MonkeyPatch,
    config_path: Path,
    run_mock: Mock,
    logging_mock: Mock,
) -> None:
    config_path.write_text(
        """
profile = "home"

[camera]
fps = 30
preview = true

[logging]
level = "DEBUG"
""",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "cyl",
            "--fps",
            "60",
            "--no-preview",
            "--log-level",
            "warning",
        ],
    )

    assert main_module.main() == 0

    run_mock.assert_called_once_with(
        AppConfig(
            profile="home",
            fps=60,
            preview=False,
            log_level="WARNING",
        )
    )
    logging_mock.assert_called_once_with("WARNING")


@pytest.mark.parametrize(
    "content",
    [
        "[camera",
        "[camera]\nfps = -1",
        "[unknown]\nvalue = 1",
        '[logging]\nlevel = "invalid"',
    ],
)
def test_main_invalid_configuration(
    monkeypatch: pytest.MonkeyPatch,
    config_path: Path,
    run_mock: Mock,
    logging_mock: Mock,
    caplog: pytest.LogCaptureFixture,
    content: str,
) -> None:
    config_path.write_text(content, encoding="utf-8")

    monkeypatch.setattr(sys, "argv", ["cyl"])

    assert main_module.main() == 1

    run_mock.assert_not_called()
    logging_mock.assert_called_once_with(AppConfig().log_level)

    assert "Failed to load configuration" in caplog.text


@pytest.mark.parametrize(
    ("argument", "function"),
    [
        ("--list-profiles", "print_profiles"),
        ("--list-cameras", "print_cameras"),
    ],
)
def test_main_listing_ignores_invalid_configuration(
    monkeypatch: pytest.MonkeyPatch,
    config_path: Path,
    run_mock: Mock,
    logging_mock: Mock,
    argument: str,
    function: str,
) -> None:
    config_path.write_text("[invalid", encoding="utf-8")

    listing_mock = Mock()
    monkeypatch.setattr(cli, function, listing_mock)

    resolve_mock = Mock()
    monkeypatch.setattr(main_module, "resolve_config", resolve_mock)

    monkeypatch.setattr(sys, "argv", ["cyl", argument])

    assert main_module.main() == 0

    listing_mock.assert_called_once_with()
    resolve_mock.assert_not_called()
    run_mock.assert_not_called()
    logging_mock.assert_called_once_with(AppConfig().log_level)


def test_main_listing_uses_cli_log_level(
    monkeypatch: pytest.MonkeyPatch,
    run_mock: Mock,
    logging_mock: Mock,
) -> None:
    listing_mock = Mock()
    monkeypatch.setattr(cli, "print_profiles", listing_mock)

    monkeypatch.setattr(
        sys,
        "argv",
        ["cyl", "--list-profiles", "--log-level", "debug"],
    )

    assert main_module.main() == 0

    listing_mock.assert_called_once_with()
    logging_mock.assert_called_once_with("DEBUG")
    run_mock.assert_not_called()


def test_main_listing_failure(
    monkeypatch: pytest.MonkeyPatch,
    run_mock: Mock,
    logging_mock: Mock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    listing_mock = Mock(side_effect=RuntimeError("Camera discovery failed"))

    monkeypatch.setattr(cli, "print_cameras", listing_mock)
    monkeypatch.setattr(sys, "argv", ["cyl", "--list-cameras"])

    assert main_module.main() == 1

    run_mock.assert_not_called()
    assert "Camera discovery failed" in caplog.text


def test_main_application_failure(
    monkeypatch: pytest.MonkeyPatch,
    config_path: Path,
    run_mock: Mock,
    logging_mock: Mock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    run_mock.side_effect = RuntimeError("Tracking failed")

    monkeypatch.setattr(sys, "argv", ["cyl"])

    assert main_module.main() == 1
    assert "Tracking failed" in caplog.text


def test_main_keyboard_interrupt(
    monkeypatch: pytest.MonkeyPatch,
    config_path: Path,
    run_mock: Mock,
    logging_mock: Mock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    run_mock.side_effect = KeyboardInterrupt

    monkeypatch.setattr(sys, "argv", ["cyl"])
    caplog.set_level("INFO")

    assert main_module.main() == 0
    assert "Interrupted by user" in caplog.text
