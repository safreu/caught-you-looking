import logging
from pathlib import Path
from urllib.request import urlretrieve

from caught_you_looking.paths import get_model_path

logger = logging.getLogger(__name__)

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_landmarker/face_landmarker/float16/1/face_landmarker.task"
)


def download_model(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    temp_path = path.with_suffix(path.suffix + ".tmp")

    logger.info("Downloading face landmarker model...")
    logger.debug("Model download URL: %s", MODEL_URL)
    try:
        urlretrieve(MODEL_URL, temp_path)
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)

    logger.info("Model download complete.")


def ensure_model() -> Path:
    path = get_model_path()

    if not path.is_file():
        download_model(path)

    return path
