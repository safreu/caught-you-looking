import socket
import time
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import MagicMock, Mock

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
    listener = HyprlandEventListener(socket_timeout=2.0)

    assert not listener.is_running()


def test_listener_start_and_stop(
    server: socket.socket,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)

    try:
        listener.start()

        assert listener.is_running()
    finally:
        listener.stop()

    assert not listener.is_running()


def test_listener_context_manager(
    server: socket.socket,
) -> None:
    with HyprlandEventListener(socket_timeout=2.0) as listener:
        assert listener.is_running()

    assert not listener.is_running()


def test_listener_cannot_start_twice(
    server: socket.socket,
) -> None:
    with (
        HyprlandEventListener(socket_timeout=2.0) as listener,
        pytest.raises(RuntimeError),
    ):
        listener.start()


def test_context_manager_stops_on_exception(
    server: socket.socket,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)

    with pytest.raises(ValueError, match="Test exception"), listener:
        raise ValueError("Test exception")

    assert not listener.is_running()


def test_receive_focus_event(
    server: socket.socket,
) -> None:
    with HyprlandEventListener(socket_timeout=2.0) as listener:
        connection, _ = server.accept()

        with connection:
            connection.sendall(b"focusedmon>>DP-1,1\n")

            assert wait_for_focus_event(listener) == "DP-1"

            listener.stop()


def test_receive_multiple_focus_events(
    server: socket.socket,
) -> None:
    with HyprlandEventListener(socket_timeout=2.0) as listener:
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
    with HyprlandEventListener(socket_timeout=2.0) as listener:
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
    with HyprlandEventListener(socket_timeout=2.0) as listener:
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
    with HyprlandEventListener(socket_timeout=2.0) as listener:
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
    listener = HyprlandEventListener(socket_timeout=2.0)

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
    with HyprlandEventListener(socket_timeout=2.0) as listener:
        assert listener.drain_focus_events() is None


def test_stop_joins_thread(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)

    thread = Mock()
    thread.is_alive.return_value = False

    monkeypatch.setattr(listener, "_thread", thread)

    listener.stop()

    thread.join.assert_called_once_with(
        timeout=listener._SHUTDOWN_TIMEOUT,
    )

    assert listener._stop_event.is_set()


def test_stop_raises_when_thread_remains_alive(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)

    thread = Mock()
    thread.is_alive.return_value = True

    monkeypatch.setattr(listener, "_thread", thread)

    with pytest.raises(TimeoutError, match="failed to stop"):
        listener.stop()

    assert listener._stop_event.is_set()


def test_context_manager_propagates_shutdown_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)

    monkeypatch.setattr(listener, "start", Mock())
    monkeypatch.setattr(
        listener,
        "stop",
        Mock(side_effect=TimeoutError("Shutdown failed")),
    )

    with pytest.raises(TimeoutError, match="Shutdown failed"), listener:
        pass


def test_context_manager_preserves_original_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)

    monkeypatch.setattr(listener, "start", Mock())
    monkeypatch.setattr(
        listener,
        "stop",
        Mock(side_effect=TimeoutError("Shutdown failed")),
    )

    with pytest.raises(ValueError, match="Tracking failed"), listener:
        raise ValueError("Tracking failed")


def test_startup_failure_signals_startup_event(
    socket_path: Path,
) -> None:
    listener = HyprlandEventListener(socket_timeout=0.1)

    with pytest.raises(FileNotFoundError):
        listener.start()

    assert listener._startup_event.is_set()
    assert not listener.is_running()


def test_startup_preserves_original_exception(
    socket_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    listener = HyprlandEventListener(socket_timeout=0.1)

    monkeypatch.setattr(
        listener,
        "stop",
        Mock(side_effect=TimeoutError("Shutdown failed")),
    )

    with pytest.raises(FileNotFoundError):
        listener.start()


def test_listener_cannot_restart_after_stop(
    server: socket.socket,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)

    listener.start()
    listener.stop()

    with pytest.raises(RuntimeError, match="already been started"):
        listener.start()


def test_stop_before_start() -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)

    listener.stop()

    assert not listener.is_running()
    assert not listener._stop_event.is_set()


def test_listener_can_start_after_stop_before_start(
    server: socket.socket,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)

    listener.stop()
    listener.start()

    try:
        with server.accept()[0]:
            assert listener.is_running()

            listener.stop()

            assert not listener.is_running()
    finally:
        listener.stop()


def test_listener_can_stop_multiple_times(
    server: socket.socket,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)
    listener.start()

    try:
        with server.accept()[0]:
            listener.stop()
            listener.stop()

            assert not listener.is_running()
    finally:
        listener.stop()


def test_listener_handles_thread_construction_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)

    thread_factory = Mock(side_effect=RuntimeError("Thread construction failed"))

    monkeypatch.setattr(listener_module, "Thread", thread_factory)

    with pytest.raises(RuntimeError, match="Thread construction failed"):
        listener.start()

    assert listener._thread is None
    assert not listener.is_running()
    assert not listener._stop_event.is_set()

    listener.stop()


def test_listener_handles_thread_start_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)

    thread = Mock()
    thread.start.side_effect = RuntimeError("Thread startup failed")

    monkeypatch.setattr(listener_module, "Thread", Mock(return_value=thread))

    with pytest.raises(RuntimeError, match="Thread startup failed"):
        listener.start()

    assert listener._thread is None
    assert not listener.is_running()
    assert not listener._stop_event.is_set()

    listener.stop()

    thread.join.assert_not_called()


def test_listener_can_retry_after_thread_start_failure(
    monkeypatch: pytest.MonkeyPatch,
    server: socket.socket,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)

    thread = Mock()
    thread.start.side_effect = RuntimeError("Thread startup failed")

    with monkeypatch.context() as patch:
        patch.setattr(listener_module, "Thread", Mock(return_value=thread))

        with pytest.raises(RuntimeError, match="Thread startup failed"):
            listener.start()

    listener.start()

    try:
        with server.accept()[0]:
            assert listener.is_running()

            listener.stop()

            assert not listener.is_running()
    finally:
        listener.stop()


# Startup timeout handling


@pytest.fixture
def stalled_startup(monkeypatch: pytest.MonkeyPatch) -> HyprlandEventListener:
    listener = HyprlandEventListener(socket_timeout=2.0)
    thread = Mock()
    thread.is_alive.return_value = False
    monkeypatch.setattr(listener_module, "Thread", Mock(return_value=thread))
    monkeypatch.setattr(listener._startup_event, "wait", Mock(return_value=False))
    return listener


def test_startup_timeout(stalled_startup: HyprlandEventListener) -> None:
    listener = stalled_startup
    with pytest.raises(TimeoutError, match="Couldn't connect"):
        listener.start()

    assert isinstance(listener._startup_event.wait, Mock)
    listener._startup_event.wait.assert_called_once_with(timeout=3.0)
    assert isinstance(listener._thread, Mock)
    listener._thread.join.assert_called_once_with(timeout=listener._SHUTDOWN_TIMEOUT)
    assert listener._stop_event.is_set()
    assert not listener.is_running()


def test_startup_timeout_prioritizes_queued_error(
    stalled_startup: HyprlandEventListener,
) -> None:
    listener = stalled_startup
    error = ConnectionError("Connection failed")
    listener._errors.put(error)

    with pytest.raises(ConnectionError) as exc_info:
        listener.start()

    assert exc_info.value is error
    assert listener._stop_event.is_set()


# Deterministic socket processing


@pytest.fixture
def mock_connection(
    monkeypatch: pytest.MonkeyPatch,
    socket_path: Path,
) -> Mock:
    connection = MagicMock()
    connection.__enter__.return_value = connection
    monkeypatch.setattr(listener_module.socket, "socket", Mock(return_value=connection))
    return connection


def test_listen_retries_receive_timeout_and_handles_shutdown(
    mock_connection: Mock,
    socket_path: Path,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)

    def receive(size: int) -> bytes:
        listener._stop_event.set()
        return b""

    # Use a finite sequence of actions, including a graceful EOF.
    actions = iter([TimeoutError(), b"focusedmon>>DP-1,1\n"])

    def next_receive(size: int) -> bytes:
        action = next(actions, None)
        if isinstance(action, Exception):
            raise action
        if action is None:
            return receive(size)
        return action

    mock_connection.recv.side_effect = next_receive
    listener._listen()

    mock_connection.connect.assert_called_once_with(str(socket_path))
    assert [entry.args for entry in mock_connection.settimeout.call_args_list] == [
        (2.0,),
        (0.5,),
    ]
    assert mock_connection.recv.call_count == 3
    assert listener.drain_focus_events() == "DP-1"
    listener.raise_if_failed()
    assert listener._startup_event.is_set()
    assert listener._stop_event.is_set()


def test_listen_handles_fragmented_and_batched_events(mock_connection: Mock) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)
    chunks = iter([b"focusedmon>>DP-", b"1,1\nworkspace>>2\nfocusedmon>>DP-2,2\n"])

    def receive(size: int) -> bytes:
        chunk = next(chunks, None)
        if chunk is None:
            listener._stop_event.set()
            return b""
        return chunk

    mock_connection.recv.side_effect = receive
    listener._listen()

    assert listener.drain_focus_events() == "DP-2"
    assert listener.drain_focus_events() is None
    listener.raise_if_failed()


def test_listen_propagates_receive_error(mock_connection: Mock) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)
    mock_connection.recv.side_effect = OSError("Receive failed")
    listener._listen()

    with pytest.raises(OSError, match="Receive failed"):
        listener.raise_if_failed()

    assert listener._stop_event.is_set()
    assert listener._startup_event.is_set()


def test_listen_propagates_invalid_utf8(mock_connection: Mock) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)
    mock_connection.recv.return_value = b"\xff\n"
    listener._listen()

    with pytest.raises(UnicodeDecodeError):
        listener.raise_if_failed()

    assert listener._stop_event.is_set()


# Queue and context manager behavior


def test_drain_focus_events_returns_latest() -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)
    for monitor in ["DP-1", "DP-2", "eDP-1"]:
        listener._events.put(monitor)

    assert listener.drain_focus_events() == "eDP-1"
    assert listener.drain_focus_events() is None


def test_raise_if_failed_consumes_error() -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)
    error = ConnectionError("Disconnected")
    listener._errors.put(error)

    with pytest.raises(ConnectionError) as exc_info:
        listener.raise_if_failed()

    assert exc_info.value is error
    listener.raise_if_failed()


def test_context_manager_propagates_queued_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)
    monkeypatch.setattr(listener, "start", Mock())
    stop = Mock()
    monkeypatch.setattr(listener, "stop", stop)

    with pytest.raises(ConnectionError, match="Disconnected"), listener:
        listener._errors.put(ConnectionError("Disconnected"))

    stop.assert_called_once()


def test_context_manager_prioritizes_body_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    listener = HyprlandEventListener(socket_timeout=2.0)
    monkeypatch.setattr(listener, "start", Mock())
    monkeypatch.setattr(listener, "stop", Mock())

    with pytest.raises(ValueError, match="Tracking failed"), listener:
        listener._errors.put(ConnectionError("Disconnected"))
        raise ValueError("Tracking failed")

    with pytest.raises(ConnectionError, match="Disconnected"):
        listener.raise_if_failed()


# Environment validation


@pytest.fixture
def hyprland_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_RUNTIME_DIR", "/run/user/1000")
    monkeypatch.setenv("HYPRLAND_INSTANCE_SIGNATURE", "test-instance")


def test_get_event_socket_path(hyprland_environment: None) -> None:
    assert listener_module.get_event_socket_path() == Path(
        "/run/user/1000/hypr/test-instance/.socket2.sock"
    )


@pytest.mark.parametrize("variable", ["XDG_RUNTIME_DIR", "HYPRLAND_INSTANCE_SIGNATURE"])
@pytest.mark.parametrize("value", [None, ""])
def test_get_event_socket_path_requires_environment(
    monkeypatch: pytest.MonkeyPatch,
    hyprland_environment: None,
    variable: str,
    value: str | None,
) -> None:
    if value is None:
        monkeypatch.delenv(variable)
    else:
        monkeypatch.setenv(variable, value)

    with pytest.raises(RuntimeError, match="Hyprland environment is not available"):
        listener_module.get_event_socket_path()


def test_get_event_socket_path_rejects_relative_runtime_directory(
    monkeypatch: pytest.MonkeyPatch,
    hyprland_environment: None,
) -> None:
    monkeypatch.setenv("XDG_RUNTIME_DIR", "relative/runtime")

    with pytest.raises(RuntimeError, match="Invalid XDG_RUNTIME_DIR"):
        listener_module.get_event_socket_path()
