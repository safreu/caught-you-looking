import pytest

from caught_you_looking.hyprland.events import (
    parse_focused_monitor_event,
)


@pytest.mark.parametrize(
    ("event", "expected"),
    [
        ("focusedmon>>DP-1,1", "DP-1"),
        ("focusedmon>>HDMI-A-1,2", "HDMI-A-1"),
        ("focusedmon>>eDP-1,3", "eDP-1"),
        ("focusedmon>>HEADLESS-1,4", "HEADLESS-1"),
        ("focusedmon>>DP-1,name:work", "DP-1"),
    ],
)
def test_parse_valid_focus_event(
    event: str,
    expected: str,
) -> None:
    assert parse_focused_monitor_event(event) == expected


@pytest.mark.parametrize(
    "event",
    [
        "",
        "invalid",
        "focusedmon",
        "focusedmon>>",
        "focusedmon>>DP-1",
        "focusedmon>>,1",
        "focusedmon>DP-1,1",
    ],
)
def test_parse_malformed_focus_event(event: str) -> None:
    assert parse_focused_monitor_event(event) is None


@pytest.mark.parametrize(
    "event",
    [
        "workspace>>1",
        "activewindow>>kitty,Terminal",
        "monitoradded>>DP-1",
        "monitorremoved>>DP-1",
        "focusedmonv2>>DP-1,1",
    ],
)
def test_parse_unrelated_event(event: str) -> None:
    assert parse_focused_monitor_event(event) is None
