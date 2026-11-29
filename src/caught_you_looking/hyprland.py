import json
import os
import socket
import subprocess
from pathlib import Path
from queue import Empty, Queue
from threading import Event
from typing import Any


def _call_monitors_cmd() -> list[dict[str, Any]]:
    result = subprocess.run(
        ["hyprctl", "monitors", "-j"],
        capture_output=True,
        text=True,
        check=True,
    )

    return json.loads(result.stdout)


def get_event_socket_path() -> Path:
    xdg_runtime = os.environ.get("XDG_RUNTIME_DIR")
    hyprland_instance = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")

    if not xdg_runtime or not hyprland_instance:
        raise RuntimeError("Hyprland environment is not available")

    if not Path(xdg_runtime).is_absolute():
        raise RuntimeError("Invalid XDG_RUNTIME_DIR")

    return Path(xdg_runtime) / "hypr" / hyprland_instance / ".socket2.sock"


def get_monitors() -> list[str]:
    monitors = _call_monitors_cmd()

    return [monitor["name"] for monitor in monitors]


def focus_monitor(name: str) -> None:
    subprocess.run(
        ["hyprctl", "dispatch", f'hl.dsp.focus({{ monitor = "{name}" }})'],
        check=True,
    )


def get_focused_monitor() -> str | None:
    monitors = _call_monitors_cmd()
    return next((monitor["name"] for monitor in monitors if monitor["focused"]), None)


def listen_events(
    events: Queue[str], stop_event: Event, errors: Queue[Exception]
) -> None:
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.connect(str(get_event_socket_path()))
            connection.settimeout(0.5)

            buffer = b""
            while not stop_event.is_set():
                try:
                    data = connection.recv(4096)
                except TimeoutError:
                    continue

                if not data:
                    if not stop_event.is_set():
                        raise ConnectionError("Hyprland event socket disconnected")
                    break

                buffer += data
                while b"\n" in buffer:
                    line, _, buffer = buffer.partition(b"\n")

                    monitor = parse_focused_monitor_event(line.decode("utf-8"))

                    if monitor is not None:
                        events.put(monitor)
    except Exception as e:  # noqa: BLE001
        errors.put(e)
    finally:
        stop_event.set()


def parse_focused_monitor_event(event: str) -> str | None:
    event_name, separator, remaining = event.partition(">>")

    if not separator or event_name != "focusedmon":
        return None

    monitor_name, separator, _ = remaining.partition(",")

    if not separator or not monitor_name:
        return None

    return monitor_name


def drain_focus_events(events: Queue[str]) -> str | None:
    monitor = None
    try:
        while True:
            monitor = events.get_nowait()
    except Empty:
        return monitor
