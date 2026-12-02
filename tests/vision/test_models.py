from pathlib import Path
from unittest.mock import Mock

import pytest

import caught_you_looking.vision.models as models_module
from caught_you_looking.vision.models import download_model, ensure_model


@pytest.fixture
def model_path(tmp_path: Path) -> Path:
    return tmp_path / "models" / "face_landmarker.task"


@pytest.fixture
def download(monkeypatch: pytest.MonkeyPatch) -> Mock:
    def fake_download(url: str, path: Path) -> None:
        path.write_bytes(b"model content")

    mock = Mock(side_effect=fake_download)

    monkeypatch.setattr(models_module, "urlretrieve", mock)

    return mock


def test_download_model(
    model_path: Path,
    download: Mock,
) -> None:
    download_model(model_path)

    assert model_path.is_file()
    assert model_path.read_bytes() == b"model content"

    download.assert_called_once()


def test_download_model_creates_parent_directories(
    model_path: Path,
    download: Mock,
) -> None:
    assert not model_path.parent.exists()

    download_model(model_path)

    assert model_path.parent.is_dir()


def test_download_model_removes_temporary_file(
    model_path: Path,
    download: Mock,
) -> None:
    download_model(model_path)

    assert list(model_path.parent.iterdir()) == [model_path]


def test_download_model_uses_correct_url(
    model_path: Path,
    download: Mock,
) -> None:
    download_model(model_path)

    url, temp_path = download.call_args.args

    assert url == models_module.MODEL_URL
    assert temp_path.parent == model_path.parent
    assert temp_path != model_path


@pytest.fixture
def failed_download(monkeypatch: pytest.MonkeyPatch) -> Mock:
    def fake_download(url: str, path: Path) -> None:
        path.write_bytes(b"incomplete model")
        raise OSError("Download failed")

    mock = Mock(side_effect=fake_download)

    monkeypatch.setattr(models_module, "urlretrieve", mock)

    return mock


def test_download_model_cleans_up_after_failure(
    model_path: Path,
    failed_download: Mock,
) -> None:
    with pytest.raises(OSError, match="Download failed"):
        download_model(model_path)

    assert not model_path.exists()
    assert list(model_path.parent.iterdir()) == []


def test_download_model_preserves_existing_model_on_failure(
    model_path: Path,
    failed_download: Mock,
) -> None:
    model_path.parent.mkdir(parents=True)
    model_path.write_bytes(b"existing model")

    with pytest.raises(OSError, match="Download failed"):
        download_model(model_path)

    assert model_path.read_bytes() == b"existing model"
    assert list(model_path.parent.iterdir()) == [model_path]


def test_ensure_model_downloads_missing_model(
    model_path: Path,
    download: Mock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        models_module,
        "get_model_path",
        lambda: model_path,
    )

    result = ensure_model()

    assert result == model_path
    assert model_path.is_file()

    download.assert_called_once()


def test_ensure_model_reuses_existing_model(
    model_path: Path,
    download: Mock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    model_path.parent.mkdir(parents=True)
    model_path.write_bytes(b"existing model")

    monkeypatch.setattr(
        models_module,
        "get_model_path",
        lambda: model_path,
    )

    result = ensure_model()

    assert result == model_path
    assert model_path.read_bytes() == b"existing model"

    download.assert_not_called()
