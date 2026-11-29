import json
import subprocess


def get_monitors() -> list[str]:
    result = subprocess.run(
        ["hyprctl", "monitors", "-j"],
        capture_output=True,
        text=True,
        check=True,
    )

    monitors = json.loads(result.stdout)

    return [monitor["name"] for monitor in monitors]


def focus_monitor(name: str) -> None:
    subprocess.run(
        ["hyprctl", "dispatch", f'hl.dsp.focus({{ monitor = "{name}" }})'],
        check=True,
    )
