import logging
from pathlib import Path
from stat import S_ISREG
from tempfile import NamedTemporaryFile
from urllib.request import urlretrieve

from caught_you_looking.paths import get_model_path

logger = logging.getLogger(__name__)

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_landmarker/face_landmarker/float16/1/face_landmarker.task"
)


def download_model(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    temp_path: Path | None = None

    logger.info("Downloading face landmarker model...")
    logger.debug("Model download URL: %s", MODEL_URL)

    try:
        with NamedTemporaryFile(
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as file:
            temp_path = Path(file.name)

        urlretrieve(MODEL_URL, temp_path)
        temp_path.replace(path)

    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)

    logger.info("Model download complete.")


def ensure_model() -> Path:
    path = get_model_path()

    try:
        mode = path.stat().st_mode

    except FileNotFoundError:
        download_model(path)
        return path

    if not S_ISREG(mode):
        raise RuntimeError(f"Model path '{path}' is not a regular file.")

    return path
