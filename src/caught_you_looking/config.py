from dataclasses import dataclass

DEFAULT_PROFILE = "default"
DEFAULT_CAMERA = None
DEFAULT_RECALIBRATE = False
DEFAULT_DURATION = 2.0
DEFAULT_FPS = 15
DEFAULT_WINDOW_SIZE = 5
DEFAULT_DWELL_TIME = 0.3
DEFAULT_SOCKET_TIMEOUT = 2.0
DEFAULT_PREVIEW = False
DEFAULT_LOG_LEVEL = "INFO"


@dataclass(frozen=True)
class AppConfig:
    profile: str = DEFAULT_PROFILE
    camera: int | None = DEFAULT_CAMERA
    recalibrate: bool = DEFAULT_RECALIBRATE
    duration: float = DEFAULT_DURATION
    fps: int = DEFAULT_FPS
    window_size: int = DEFAULT_WINDOW_SIZE
    dwell_time: float = DEFAULT_DWELL_TIME
    socket_timeout: float = DEFAULT_SOCKET_TIMEOUT
    preview: bool = DEFAULT_PREVIEW
    log_level: str = DEFAULT_LOG_LEVEL
