import json
import subprocess
from typing import Any


def _call_monitors_cmd() -> list[dict[str, Any]]:
    result = subprocess.run(
        ["hyprctl", "monitors", "-j"],
        capture_output=True,
        text=True,
        check=True,
    )

    return json.loads(result.stdout)


def get_monitors() -> list[str]:
    monitors = _call_monitors_cmd()

    return [monitor["name"] for monitor in monitors]


def get_focused_monitor() -> str | None:
    monitors = _call_monitors_cmd()
    return next((monitor["name"] for monitor in monitors if monitor["focused"]), None)


def focus_monitor(name: str) -> None:
    subprocess.run(
        ["hyprctl", "dispatch", f'hl.dsp.focus({{ monitor = "{name}" }})'],
        capture_output=True,
        text=True,
        check=True,
    )
