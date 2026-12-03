import json
import subprocess
from typing import Any
from unittest.mock import Mock

import pytest

from caught_you_looking.hyprland import commands as commands_module
from caught_you_looking.hyprland.commands import (
    _call_monitors_cmd,
    focus_monitor,
    get_focused_monitor,
    get_monitors,
)


@pytest.fixture
def monitors() -> list[dict[str, Any]]:
    return [
        {
            "id": 0,
            "name": "DP-1",
            "focused": False,
        },
        {
            "id": 1,
            "name": "HDMI-A-1",
            "focused": True,
        },
        {
            "id": 2,
            "name": "eDP-1",
            "focused": False,
        },
    ]


@pytest.fixture
def subprocess_run(
    monkeypatch: pytest.MonkeyPatch,
    monitors: list[dict[str, Any]],
) -> Mock:
    run = Mock(
        return_value=subprocess.CompletedProcess(
            args=["hyprctl", "monitors", "-j"],
            returncode=0,
            stdout=json.dumps(monitors),
            stderr="",
        )
    )

    monkeypatch.setattr(
        commands_module.subprocess,
        "run",
        run,
    )

    return run


def test_call_monitors_cmd_uses_correct_arguments(
    subprocess_run: Mock,
) -> None:
    _call_monitors_cmd()

    subprocess_run.assert_called_once_with(
        ["hyprctl", "monitors", "-j"],
        capture_output=True,
        text=True,
        check=True,
    )


def test_call_monitors_cmd_deserializes_json(
    subprocess_run: Mock,
    monitors: list[dict[str, Any]],
) -> None:
    assert _call_monitors_cmd() == monitors


def test_call_monitors_cmd_returns_empty_list(
    subprocess_run: Mock,
) -> None:
    subprocess_run.return_value.stdout = "[]"

    assert _call_monitors_cmd() == []


@pytest.mark.parametrize(
    "output",
    ["", "invalid json", "[", "Internal error"],
)
def test_call_monitors_cmd_rejects_invalid_json(
    subprocess_run: Mock,
    output: str,
) -> None:
    subprocess_run.return_value.stdout = output

    with pytest.raises(json.JSONDecodeError):
        _call_monitors_cmd()


def test_call_monitors_cmd_propagates_command_failure(
    subprocess_run: Mock,
) -> None:
    subprocess_run.side_effect = subprocess.CalledProcessError(
        returncode=1,
        cmd=["hyprctl", "monitors", "-j"],
        stderr="Failed to connect to Hyprland",
    )

    with pytest.raises(subprocess.CalledProcessError):
        _call_monitors_cmd()


def test_call_monitors_cmd_propagates_missing_executable(
    subprocess_run: Mock,
) -> None:
    subprocess_run.side_effect = FileNotFoundError("hyprctl not found")

    with pytest.raises(FileNotFoundError):
        _call_monitors_cmd()


def test_get_monitors_returns_monitor_names(
    subprocess_run: Mock,
) -> None:
    assert get_monitors() == [
        "DP-1",
        "HDMI-A-1",
        "eDP-1",
    ]


def test_get_monitors_returns_empty_list(
    subprocess_run: Mock,
) -> None:
    subprocess_run.return_value.stdout = "[]"

    assert get_monitors() == []


def test_get_monitors_returns_single_monitor(
    subprocess_run: Mock,
) -> None:
    subprocess_run.return_value.stdout = json.dumps(
        [{"name": "eDP-1", "focused": True}]
    )

    assert get_monitors() == ["eDP-1"]


def test_get_monitors_preserves_monitor_order(
    subprocess_run: Mock,
) -> None:
    subprocess_run.return_value.stdout = json.dumps(
        [
            {"name": "HDMI-A-1"},
            {"name": "eDP-1"},
            {"name": "DP-1"},
        ]
    )

    assert get_monitors() == [
        "HDMI-A-1",
        "eDP-1",
        "DP-1",
    ]


def test_get_monitors_propagates_missing_name(
    subprocess_run: Mock,
) -> None:
    subprocess_run.return_value.stdout = json.dumps([{"focused": True}])

    with pytest.raises(KeyError, match="name"):
        get_monitors()


@pytest.mark.parametrize("focused_index", [0, 1, 2])
def test_get_focused_monitor_returns_focused_name(
    subprocess_run: Mock,
    monitors: list[dict[str, Any]],
    focused_index: int,
) -> None:
    for index, monitor in enumerate(monitors):
        monitor["focused"] = index == focused_index

    subprocess_run.return_value.stdout = json.dumps(monitors)

    assert get_focused_monitor() == monitors[focused_index]["name"]


def test_get_focused_monitor_returns_none_without_focus(
    subprocess_run: Mock,
    monitors: list[dict[str, Any]],
) -> None:
    for monitor in monitors:
        monitor["focused"] = False

    subprocess_run.return_value.stdout = json.dumps(monitors)

    assert get_focused_monitor() is None


def test_get_focused_monitor_returns_none_without_monitors(
    subprocess_run: Mock,
) -> None:
    subprocess_run.return_value.stdout = "[]"

    assert get_focused_monitor() is None


def test_get_focused_monitor_returns_first_focused_monitor(
    subprocess_run: Mock,
    monitors: list[dict[str, Any]],
) -> None:
    for monitor in monitors:
        monitor["focused"] = True

    subprocess_run.return_value.stdout = json.dumps(monitors)

    assert get_focused_monitor() == monitors[0]["name"]


def test_get_focused_monitor_propagates_missing_focus_field(
    subprocess_run: Mock,
) -> None:
    subprocess_run.return_value.stdout = json.dumps([{"name": "DP-1"}])

    with pytest.raises(KeyError, match="focused"):
        get_focused_monitor()


@pytest.mark.parametrize(
    ("name", "expected_dispatch"),
    [
        ("DP-1", 'hl.dsp.focus({ monitor = "DP-1" })'),
        ("HDMI-A-1", 'hl.dsp.focus({ monitor = "HDMI-A-1" })'),
        ("eDP-1", 'hl.dsp.focus({ monitor = "eDP-1" })'),
        ("HEADLESS-1", 'hl.dsp.focus({ monitor = "HEADLESS-1" })'),
    ],
)
def test_focus_monitor_uses_correct_dispatch_command(
    subprocess_run: Mock,
    name: str,
    expected_dispatch: str,
) -> None:
    focus_monitor(name)

    subprocess_run.assert_called_once_with(
        ["hyprctl", "dispatch", expected_dispatch],
        capture_output=True,
        text=True,
        check=True,
    )


def test_focus_monitor_returns_none(
    subprocess_run: Mock,
) -> None:
    assert focus_monitor("DP-1") is None


def test_focus_monitor_propagates_command_failure(
    subprocess_run: Mock,
) -> None:
    subprocess_run.side_effect = subprocess.CalledProcessError(
        returncode=1,
        cmd=[
            "hyprctl",
            "dispatch",
            'hl.dsp.focus({ monitor = "DP-1" })',
        ],
        stderr="Monitor not found",
    )

    with pytest.raises(subprocess.CalledProcessError):
        focus_monitor("DP-1")


def test_focus_monitor_propagates_missing_executable(
    subprocess_run: Mock,
) -> None:
    subprocess_run.side_effect = FileNotFoundError("hyprctl not found")

    with pytest.raises(FileNotFoundError):
        focus_monitor("DP-1")
