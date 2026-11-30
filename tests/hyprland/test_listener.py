import socket
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from caught_you_looking.hyprland import listener as listener_module
from caught_you_looking.hyprland.listener import HyprlandEventListener


@pytest.fixture
def socket_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Path:
    path = tmp_path / "events.sock"

    monkeypatch.setattr(
        listener_module,
        "get_event_socket_path",
        lambda: path,
    )

    return path


@pytest.fixture
def server(socket_path: Path) -> Iterator[socket.socket]:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
        server.bind(str(socket_path))
        server.listen(1)
        server.settimeout(2.0)

        yield server


def wait_for_focus_event(
    listener: HyprlandEventListener,
    timeout: float = 2.0,
) -> str:
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        listener.raise_if_failed()

        monitor = listener.drain_focus_events()

        if monitor is not None:
            return monitor

        time.sleep(0.01)

    raise TimeoutError("No focus event received")


def test_listener_initially_not_running() -> None:
    listener = HyprlandEventListener()

    assert not listener.is_running()


def test_listener_start_and_stop(
    server: socket.socket,
) -> None:
    listener = HyprlandEventListener()

    try:
        listener.start()

        assert listener.is_running()
    finally:
        listener.stop()

    assert not listener.is_running()


def test_listener_context_manager(
    server: socket.socket,
) -> None:
    with HyprlandEventListener() as listener:
        assert listener.is_running()

    assert not listener.is_running()


def test_listener_cannot_start_twice(
    server: socket.socket,
) -> None:
    with HyprlandEventListener() as listener, pytest.raises(RuntimeError):
        listener.start()


def test_context_manager_stops_on_exception(
    server: socket.socket,
) -> None:
    listener = HyprlandEventListener()

    with pytest.raises(ValueError, match="Test exception"), listener:
        raise ValueError("Test exception")

    assert not listener.is_running()


def test_receive_focus_event(
    server: socket.socket,
) -> None:
    with HyprlandEventListener() as listener:
        connection, _ = server.accept()

        with connection:
            connection.sendall(b"focusedmon>>DP-1,1\n")

            assert wait_for_focus_event(listener) == "DP-1"

            listener.stop()


def test_receive_multiple_focus_events(
    server: socket.socket,
) -> None:
    with HyprlandEventListener() as listener:
        connection, _ = server.accept()

        with connection:
            connection.sendall(b"focusedmon>>DP-1,1\n")

            assert wait_for_focus_event(listener) == "DP-1"

            connection.sendall(b"focusedmon>>DP-2,2\n")

            assert wait_for_focus_event(listener) == "DP-2"

            listener.stop()


def test_ignore_unrelated_events(
    server: socket.socket,
) -> None:
    with HyprlandEventListener() as listener:
        connection, _ = server.accept()

        with connection:
            connection.sendall(
                b"workspace>>1\nactivewindow>>kitty,Terminal\nfocusedmon>>DP-1,1\n"
            )

            assert wait_for_focus_event(listener) == "DP-1"

            listener.stop()


def test_receive_fragmented_event(
    server: socket.socket,
) -> None:
    with HyprlandEventListener() as listener:
        connection, _ = server.accept()

        with connection:
            connection.sendall(b"focusedmon>>")
            connection.sendall(b"DP-1,")
            connection.sendall(b"1\n")

            assert wait_for_focus_event(listener) == "DP-1"

            listener.stop()


def test_receive_incomplete_event(
    server: socket.socket,
) -> None:
    with HyprlandEventListener() as listener:
        connection, _ = server.accept()

        with connection:
            connection.sendall(b"focusedmon>>DP-1,1")

            with pytest.raises(TimeoutError):
                wait_for_focus_event(listener, timeout=0.1)

            connection.sendall(b"\n")

            assert wait_for_focus_event(listener) == "DP-1"

            listener.stop()


def test_connection_to_missing_socket(
    socket_path: Path,
) -> None:
    listener = HyprlandEventListener(socket_timeout=0.1)

    with pytest.raises(FileNotFoundError):
        listener.start()

    assert not listener.is_running()


def test_unexpected_disconnection(
    server: socket.socket,
) -> None:
    listener = HyprlandEventListener()

    listener.start()

    try:
        connection, _ = server.accept()
        connection.close()

        deadline = time.monotonic() + 2.0

        while listener.is_running():
            if time.monotonic() >= deadline:
                pytest.fail("Listener did not detect disconnection")

            time.sleep(0.01)

        with pytest.raises(ConnectionError):
            listener.raise_if_failed()
    finally:
        listener.stop()


def test_empty_event_queue(
    server: socket.socket,
) -> None:
    with HyprlandEventListener() as listener:
        assert listener.drain_focus_events() is None
