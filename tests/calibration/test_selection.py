import pytest

from caught_you_looking.calibration.calibration import MonitorCalibration
from caught_you_looking.tracking.selection import find_closest_monitor
from caught_you_looking.vision.headpose import HeadPose


@pytest.fixture
def calibrations() -> list[MonitorCalibration]:
    return [
        MonitorCalibration("DP-1", HeadPose(0.0, 40.0, 0.0)),
        MonitorCalibration("DP-2", HeadPose(0.0, 0.0, 0.0)),
        MonitorCalibration("DP-3", HeadPose(0.0, -40.0, 0.0)),
    ]


@pytest.mark.parametrize(
    ("pose", "expected"),
    [
        (HeadPose(0.0, 40.0, 0.0), "DP-1"),
        (HeadPose(0.0, 0.0, 0.0), "DP-2"),
        (HeadPose(0.0, -40.0, 0.0), "DP-3"),
        (HeadPose(5.0, 35.0, 10.0), "DP-1"),
        (HeadPose(-5.0, 5.0, 10.0), "DP-2"),
        (HeadPose(5.0, -35.0, 10.0), "DP-3"),
    ],
)
def test_find_closest_monitor(
    calibrations: list[MonitorCalibration],
    pose: HeadPose,
    expected: str,
) -> None:
    result = find_closest_monitor(pose, calibrations)

    assert result.name == expected


def test_find_closest_monitor_empty_calibrations() -> None:
    with pytest.raises(ValueError):
        find_closest_monitor(HeadPose(0.0, 0.0, 0.0), [])


def test_find_closest_monitor_single_calibration() -> None:
    calibration = MonitorCalibration(
        "DP-1",
        HeadPose(0.0, 40.0, 0.0),
    )

    result = find_closest_monitor(
        HeadPose(0.0, -40.0, 0.0),
        [calibration],
    )

    assert result == calibration
