import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from caught_you_looking.vision.headpose import HeadPose

# Distance calculation


def test_distance_to_identical_pose() -> None:
    pose = HeadPose(10.0, 20.0, 30.0)

    assert pose.distance_to(pose) == 0.0


def test_distance_to_different_pose() -> None:
    first = HeadPose(0.0, 0.0, 0.0)
    second = HeadPose(3.0, 4.0, 0.0)

    assert first.distance_to(second) == pytest.approx(5.0)


def test_distance_is_symmetric() -> None:
    first = HeadPose(10.0, 20.0, 30.0)
    second = HeadPose(-5.0, 15.0, 0.0)

    assert first.distance_to(second) == pytest.approx(second.distance_to(first))


def test_distance_ignores_roll() -> None:
    first = HeadPose(10.0, 20.0, 0.0)
    second = HeadPose(10.0, 20.0, 90.0)

    assert first.distance_to(second) == 0.0


# Pose averaging


def test_average_single_pose() -> None:
    pose = HeadPose(10.0, 20.0, 30.0)

    assert HeadPose.average_pose([pose]) == pose


def test_average_multiple_poses() -> None:
    poses = [
        HeadPose(10.0, 20.0, 30.0),
        HeadPose(20.0, 30.0, 40.0),
        HeadPose(30.0, 40.0, 50.0),
    ]

    result = HeadPose.average_pose(poses)

    assert result.pitch == pytest.approx(20.0)
    assert result.yaw == pytest.approx(30.0)
    assert result.roll == pytest.approx(40.0)


def test_average_negative_angles() -> None:
    poses = [
        HeadPose(-10.0, -20.0, -30.0),
        HeadPose(10.0, 20.0, 30.0),
    ]

    assert HeadPose.average_pose(poses) == HeadPose(0.0, 0.0, 0.0)


def test_average_empty_poses() -> None:
    with pytest.raises(ValueError):
        HeadPose.average_pose([])


# Matrix conversion


def test_from_identity_matrix() -> None:
    matrix = np.eye(4)

    pose = HeadPose.from_matrix(matrix)

    assert pose.pitch == pytest.approx(0.0)
    assert pose.yaw == pytest.approx(0.0)
    assert pose.roll == pytest.approx(0.0)


@pytest.mark.parametrize(
    ("pitch", "yaw", "roll"),
    [
        (30.0, 0.0, 0.0),
        (0.0, 30.0, 0.0),
        (0.0, 0.0, 30.0),
        (10.0, 20.0, 30.0),
        (-10.0, -20.0, -30.0),
    ],
)
def test_from_rotation_matrix(
    pitch: float,
    yaw: float,
    roll: float,
) -> None:
    matrix = np.eye(4)

    matrix[:3, :3] = Rotation.from_euler(
        "xyz",
        [pitch, yaw, roll],
        degrees=True,
    ).as_matrix()

    pose = HeadPose.from_matrix(matrix)

    assert pose.pitch == pytest.approx(pitch)
    assert pose.yaw == pytest.approx(yaw)
    assert pose.roll == pytest.approx(roll)


def test_from_matrix_ignores_translation() -> None:
    matrix = np.eye(4)
    matrix[:3, 3] = [100.0, 200.0, 300.0]

    pose = HeadPose.from_matrix(matrix)

    assert pose.pitch == pytest.approx(0.0)
    assert pose.yaw == pytest.approx(0.0)
    assert pose.roll == pytest.approx(0.0)
