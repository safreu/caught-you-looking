from pathlib import Path
from unittest.mock import Mock

import mediapipe as mp
import numpy as np
import pytest
from mediapipe.tasks.python.vision import RunningMode

from caught_you_looking.vision import detection as detection_module
from caught_you_looking.vision.detection import (
    create_landmarker,
    detect_head_pose,
    to_mediapipe_image,
)
from caught_you_looking.vision.headpose import HeadPose


@pytest.fixture
def frame() -> np.ndarray:
    return np.zeros((480, 640, 3), dtype=np.uint8)


@pytest.fixture
def landmarker() -> Mock:
    return Mock()


@pytest.fixture
def model_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Path:
    path = tmp_path / "face_landmarker.task"

    monkeypatch.setattr(detection_module, "ensure_model", Mock(return_value=path))

    return path


def test_create_landmarker_configures_options(
    monkeypatch: pytest.MonkeyPatch,
    model_path: Path,
    landmarker: Mock,
) -> None:
    create = Mock(return_value=landmarker)

    monkeypatch.setattr(
        detection_module.FaceLandmarker,
        "create_from_options",
        create,
    )

    result = create_landmarker()

    assert result is landmarker

    create.assert_called_once()

    options = create.call_args.args[0]

    assert options.base_options.model_asset_path == str(model_path)
    assert options.running_mode == RunningMode.VIDEO
    assert options.num_faces == 1
    assert options.output_facial_transformation_matrixes is True


def test_create_landmarker_propagates_model_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ensure = Mock(side_effect=RuntimeError("Model unavailable"))
    create = Mock()

    monkeypatch.setattr(detection_module, "ensure_model", ensure)
    monkeypatch.setattr(
        detection_module.FaceLandmarker,
        "create_from_options",
        create,
    )

    with pytest.raises(RuntimeError, match="Model unavailable"):
        create_landmarker()

    ensure.assert_called_once_with()
    create.assert_not_called()


def test_create_landmarker_propagates_initialization_failure(
    monkeypatch: pytest.MonkeyPatch,
    model_path: Path,
) -> None:
    create = Mock(side_effect=RuntimeError("Landmarker initialization failed"))

    monkeypatch.setattr(
        detection_module.FaceLandmarker,
        "create_from_options",
        create,
    )

    with pytest.raises(RuntimeError, match="Landmarker initialization failed"):
        create_landmarker()


def test_to_mediapipe_image_converts_bgr_to_rgb() -> None:
    frame = np.array(
        [
            [
                [255, 0, 0],
                [0, 255, 0],
                [0, 0, 255],
            ],
        ],
        dtype=np.uint8,
    )

    expected = np.array(
        [
            [
                [0, 0, 255],
                [0, 255, 0],
                [255, 0, 0],
            ],
        ],
        dtype=np.uint8,
    )

    image = to_mediapipe_image(frame)

    assert isinstance(image, mp.Image)
    assert image.image_format == mp.ImageFormat.SRGB

    np.testing.assert_array_equal(
        image.numpy_view(),
        expected,
    )


def test_to_mediapipe_image_preserves_dimensions(
    frame: np.ndarray,
) -> None:
    image = to_mediapipe_image(frame)

    assert image.width == 640
    assert image.height == 480
    assert image.numpy_view().shape == frame.shape


def test_to_mediapipe_image_preserves_original_frame() -> None:
    frame = np.array(
        [[[10, 20, 30]]],
        dtype=np.uint8,
    )

    original = frame.copy()

    to_mediapipe_image(frame)

    np.testing.assert_array_equal(frame, original)


def test_detect_head_pose_passes_mediapipe_image(
    frame: np.ndarray,
    landmarker: Mock,
) -> None:
    landmarker.detect_for_video.return_value = Mock(facial_transformation_matrixes=[])

    detect_head_pose(frame, landmarker)

    landmarker.detect_for_video.assert_called_once()

    image, _ = landmarker.detect_for_video.call_args.args

    assert isinstance(image, mp.Image)
    assert image.image_format == mp.ImageFormat.SRGB


def test_detect_head_pose_uses_monotonic_timestamp(
    monkeypatch: pytest.MonkeyPatch,
    frame: np.ndarray,
    landmarker: Mock,
) -> None:
    monkeypatch.setattr(
        detection_module.time,
        "monotonic_ns",
        lambda: 1_234_567_890,
    )

    landmarker.detect_for_video.return_value = Mock(facial_transformation_matrixes=[])

    detect_head_pose(frame, landmarker)

    _, timestamp = landmarker.detect_for_video.call_args.args

    assert timestamp == 1234
    assert isinstance(timestamp, int)


def test_detect_head_pose_returns_none_without_face(
    frame: np.ndarray,
    landmarker: Mock,
) -> None:
    landmarker.detect_for_video.return_value = Mock(facial_transformation_matrixes=[])

    assert detect_head_pose(frame, landmarker) is None


def test_detect_head_pose_converts_transformation_matrix(
    frame: np.ndarray,
    landmarker: Mock,
) -> None:
    matrix = np.eye(4)

    landmarker.detect_for_video.return_value = Mock(
        facial_transformation_matrixes=[matrix]
    )

    pose = detect_head_pose(frame, landmarker)

    assert pose is not None
    assert pose.pitch == pytest.approx(0.0)
    assert pose.yaw == pytest.approx(0.0)
    assert pose.roll == pytest.approx(0.0)


def test_detect_head_pose_uses_first_transformation_matrix(
    monkeypatch: pytest.MonkeyPatch,
    frame: np.ndarray,
    landmarker: Mock,
) -> None:
    first = np.eye(4)
    second = np.eye(4)
    second[0, 3] = 10.0

    expected = HeadPose(
        pitch=10.0,
        yaw=20.0,
        roll=5.0,
    )

    from_matrix = Mock(return_value=expected)

    monkeypatch.setattr(
        detection_module.HeadPose,
        "from_matrix",
        from_matrix,
    )

    landmarker.detect_for_video.return_value = Mock(
        facial_transformation_matrixes=[first, second]
    )

    result = detect_head_pose(frame, landmarker)

    assert result is expected

    from_matrix.assert_called_once()

    matrix = from_matrix.call_args.args[0]

    assert matrix is first


def test_detect_head_pose_propagates_inference_failure(
    frame: np.ndarray,
    landmarker: Mock,
) -> None:
    landmarker.detect_for_video.side_effect = RuntimeError("Inference failed")

    with pytest.raises(RuntimeError, match="Inference failed"):
        detect_head_pose(frame, landmarker)


def test_detect_head_pose_propagates_conversion_failure(
    monkeypatch: pytest.MonkeyPatch,
    frame: np.ndarray,
    landmarker: Mock,
) -> None:
    convert = Mock(side_effect=RuntimeError("Image conversion failed"))

    monkeypatch.setattr(
        detection_module,
        "to_mediapipe_image",
        convert,
    )

    with pytest.raises(RuntimeError, match="Image conversion failed"):
        detect_head_pose(frame, landmarker)

    landmarker.detect_for_video.assert_not_called()


def test_detect_head_pose_propagates_matrix_conversion_failure(
    monkeypatch: pytest.MonkeyPatch,
    frame: np.ndarray,
    landmarker: Mock,
) -> None:
    landmarker.detect_for_video.return_value = Mock(
        facial_transformation_matrixes=[np.eye(4)]
    )

    from_matrix = Mock(side_effect=ValueError("Invalid transformation matrix"))

    monkeypatch.setattr(
        detection_module.HeadPose,
        "from_matrix",
        from_matrix,
    )

    with pytest.raises(ValueError, match="Invalid transformation matrix"):
        detect_head_pose(frame, landmarker)
