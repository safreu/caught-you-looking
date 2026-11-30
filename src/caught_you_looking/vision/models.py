from pathlib import Path
from urllib.request import urlretrieve

from caught_you_looking.paths import get_model_path

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_landmarker/face_landmarker/float16/1/face_landmarker.task"
)


def download_model(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    temp_path = path.with_suffix(path.suffix + ".tmp")

    try:
        urlretrieve(MODEL_URL, temp_path)
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)


def ensure_model() -> Path:
    path = get_model_path()

    if not path.is_file():
        download_model(path)

    return path
