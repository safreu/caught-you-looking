import logging
import os
import socket
from pathlib import Path
from queue import Empty, Queue
from threading import Event, Thread
from types import TracebackType
from typing import Self

from .events import parse_focused_monitor_event

logger = logging.getLogger(__name__)


class HyprlandEventListener:
    """Listen for Hyprland events in a background thread.

    The listener is single-use once its background thread has
    successfully started. A stopped listener cannot be restarted.

    Calling stop() before start() or multiple times is safe.
    Thread construction or startup failures allow another
    startup attempt.

    Lifecycle methods must be called sequentially by the
    controlling thread.
    """

    _SHUTDOWN_TIMEOUT = 3.0

    def __init__(self, socket_timeout: float) -> None:
        self._events: Queue[str] = Queue()
        self._errors: Queue[Exception] = Queue()

        self._stop_event = Event()
        self._startup_event = Event()

        self._thread: Thread | None = None

        self._socket_timeout: float = socket_timeout

    def __enter__(self) -> Self:
        self.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        try:
            self.stop()
        except TimeoutError:
            if exc_type is None:
                raise

            logger.exception("Failed to stop listener during exception handling.")

        if exc_type is None:
            self.raise_if_failed()

    def _listen(self) -> None:
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
                connection.settimeout(self._socket_timeout)

                socket_path = str(get_event_socket_path())
                logger.debug("Connecting to Hyprland event socket: %s", socket_path)

                connection.connect(socket_path)

                connection.settimeout(0.5)

                logger.debug("Connected to Hyprland event socket.")
                self._startup_event.set()

                buffer = b""

                while not self._stop_event.is_set():
                    try:
                        data = connection.recv(4096)
                    except TimeoutError:
                        continue

                    if not data:
                        if not self._stop_event.is_set():
                            raise ConnectionError("Hyprland event socket disconnected")
                        break

                    buffer += data

                    while b"\n" in buffer:
                        line, _, buffer = buffer.partition(b"\n")

                        monitor = parse_focused_monitor_event(line.decode("utf-8"))

                        if monitor is not None:
                            logger.debug("Received monitor focus event: %s", monitor)
                            self._events.put(monitor)

        except Exception as e:  # noqa: BLE001
            self._errors.put(e)
        finally:
            self._stop_event.set()
            self._startup_event.set()

    def drain_focus_events(self) -> str | None:
        monitor = None
        try:
            while True:
                monitor = self._events.get_nowait()
        except Empty:
            return monitor

    def start(self) -> None:
        """Start the listener and wait for the socket connection."""

        if self._thread is not None:
            raise RuntimeError("Event listener has already been started")

        thread = Thread(
            target=self._listen, name="hyprland-event-listener", daemon=True
        )
        thread.start()
        self._thread = thread

        try:
            if not self._startup_event.wait(timeout=self._socket_timeout + 1.0):
                self.raise_if_failed()

                raise TimeoutError("Couldn't connect to the Hyprland socket in time")

            self.raise_if_failed()

            logger.debug("Hyprland event listener started.")

        except BaseException:
            try:
                self.stop()
            except TimeoutError:
                logger.exception("Failed to stop listener after startup failure.")

            raise

    def stop(self) -> None:
        """Request shutdown and wait for the background thread to terminate."""

        if self._thread is None:
            return

        self._stop_event.set()

        self._thread.join(timeout=self._SHUTDOWN_TIMEOUT)

        if self._thread.is_alive():
            raise TimeoutError("Hyprland event listener failed to stop in time")

        logger.debug("Hyprland event listener stopped.")

    def raise_if_failed(self) -> None:
        try:
            error = self._errors.get_nowait()
        except Empty:
            return

        raise error

    def is_running(self) -> bool:
        return (
            self._thread is not None
            and self._thread.is_alive()
            and not self._stop_event.is_set()
        )


def get_event_socket_path() -> Path:
    xdg_runtime = os.environ.get("XDG_RUNTIME_DIR")
    hyprland_instance = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")

    if not xdg_runtime or not hyprland_instance:
        raise RuntimeError("Hyprland environment is not available")

    if not Path(xdg_runtime).is_absolute():
        raise RuntimeError("Invalid XDG_RUNTIME_DIR")

    return Path(xdg_runtime) / "hypr" / hyprland_instance / ".socket2.sock"
