from dataclasses import dataclass

import pytest

from caught_you_looking.calibration.calibration import MonitorCalibration
from caught_you_looking.tracking import tracker as tracker_module
from caught_you_looking.tracking.tracker import MonitorTracker
from caught_you_looking.vision.headpose import HeadPose

LEFT = HeadPose(0.0, 40.0, 0.0)
CENTER = HeadPose(0.0, 0.0, 0.0)
RIGHT = HeadPose(0.0, -40.0, 0.0)


@dataclass
class FakeClock:
    now: float = 100.0

    def monotonic(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> FakeClock:
    clock = FakeClock()

    monkeypatch.setattr(
        tracker_module.time,
        "monotonic",
        clock.monotonic,
    )

    return clock


@pytest.fixture
def calibrations() -> list[MonitorCalibration]:
    return [
        MonitorCalibration("LEFT", LEFT),
        MonitorCalibration("CENTER", CENTER),
        MonitorCalibration("RIGHT", RIGHT),
    ]


@pytest.fixture
def tracker(
    calibrations: list[MonitorCalibration],
    clock: FakeClock,
) -> MonitorTracker:
    return MonitorTracker(
        calibrations,
        window_size=1,
        dwell_time=0.6,
    )


# Initialization


def test_empty_calibrations() -> None:
    with pytest.raises(ValueError):
        MonitorTracker(calibrations=[], window_size=5, dwell_time=0.3)


@pytest.mark.parametrize("window_size", [0, -1, -10])
def test_invalid_window_size(
    calibrations: list[MonitorCalibration],
    window_size: int,
) -> None:
    with pytest.raises(ValueError):
        MonitorTracker(calibrations, window_size=window_size, dwell_time=0.3)


@pytest.mark.parametrize(
    "dwell_time", [-0.1, -1.0, float("nan"), float("inf"), float("-inf")]
)
def test_invalid_dwell_time(
    calibrations: list[MonitorCalibration],
    dwell_time: float,
) -> None:
    with pytest.raises(ValueError):
        MonitorTracker(calibrations, window_size=5, dwell_time=dwell_time)


# Dwell time


def test_first_sample_does_not_switch(
    tracker: MonitorTracker,
) -> None:
    assert tracker.update(LEFT) is None


def test_switch_before_dwell_time(
    tracker: MonitorTracker,
    clock: FakeClock,
) -> None:
    tracker.update(LEFT)
    clock.advance(0.3)

    assert tracker.update(LEFT) is None


def test_switch_after_dwell_time(
    tracker: MonitorTracker,
    clock: FakeClock,
) -> None:
    tracker.update(LEFT)
    clock.advance(0.7)

    assert tracker.update(LEFT) == "LEFT"


def test_no_repeated_focus_request(
    tracker: MonitorTracker,
    clock: FakeClock,
) -> None:
    tracker.update(LEFT)
    clock.advance(0.7)

    assert tracker.update(LEFT) == "LEFT"

    clock.advance(1.0)

    assert tracker.update(LEFT) is None


def test_switch_between_monitors(
    tracker: MonitorTracker,
    clock: FakeClock,
) -> None:
    tracker.sync_focus("LEFT")

    assert tracker.update(RIGHT) is None

    clock.advance(0.7)

    assert tracker.update(RIGHT) == "RIGHT"


# Candidate handling


def test_candidate_change_resets_dwell_time(
    tracker: MonitorTracker,
    clock: FakeClock,
) -> None:
    tracker.update(LEFT)
    clock.advance(0.4)

    tracker.update(RIGHT)
    clock.advance(0.3)

    assert tracker.update(RIGHT) is None

    clock.advance(0.4)

    assert tracker.update(RIGHT) == "RIGHT"


def test_return_to_current_monitor_resets_candidate(
    tracker: MonitorTracker,
    clock: FakeClock,
) -> None:
    tracker.sync_focus("CENTER")

    tracker.update(LEFT)
    clock.advance(0.4)

    assert tracker.update(CENTER) is None

    clock.advance(0.4)

    assert tracker.update(LEFT) is None

    clock.advance(0.7)

    assert tracker.update(LEFT) == "LEFT"


# Missing head poses


def test_missing_pose(
    tracker: MonitorTracker,
) -> None:
    assert tracker.update(None) is None


def test_missing_pose_resets_candidate(
    tracker: MonitorTracker,
    clock: FakeClock,
) -> None:
    tracker.update(LEFT)
    clock.advance(0.4)

    tracker.update(None)
    clock.advance(0.4)

    assert tracker.update(LEFT) is None

    clock.advance(0.7)

    assert tracker.update(LEFT) == "LEFT"


# Manual focus synchronization


def test_sync_focus_prevents_repeated_focus(
    tracker: MonitorTracker,
    clock: FakeClock,
) -> None:
    tracker.sync_focus("LEFT")

    assert tracker.update(LEFT) is None

    clock.advance(1.0)

    assert tracker.update(LEFT) is None


def test_manual_focus_change(
    tracker: MonitorTracker,
    clock: FakeClock,
) -> None:
    tracker.sync_focus("LEFT")
    tracker.sync_focus("RIGHT")

    assert tracker.update(LEFT) is None

    clock.advance(0.7)

    assert tracker.update(LEFT) == "LEFT"


def test_sync_focus_resets_candidate(
    tracker: MonitorTracker,
    clock: FakeClock,
) -> None:
    tracker.sync_focus("CENTER")

    tracker.update(LEFT)
    clock.advance(0.4)

    tracker.sync_focus("RIGHT")
    clock.advance(0.4)

    assert tracker.update(LEFT) is None

    clock.advance(0.7)

    assert tracker.update(LEFT) == "LEFT"


def test_sync_same_focus_preserves_candidate(
    tracker: MonitorTracker,
    clock: FakeClock,
) -> None:
    tracker.sync_focus("CENTER")

    tracker.update(LEFT)
    clock.advance(0.4)

    tracker.sync_focus("CENTER")
    clock.advance(0.3)

    assert tracker.update(LEFT) == "LEFT"


# Smoothing


def test_single_outlier_does_not_switch(
    calibrations: list[MonitorCalibration],
    clock: FakeClock,
) -> None:
    tracker = MonitorTracker(
        calibrations,
        window_size=5,
        dwell_time=0.6,
    )

    tracker.sync_focus("CENTER")

    for _ in range(5):
        tracker.update(CENTER)

    assert tracker.update(LEFT) is None

    clock.advance(1.0)

    assert tracker.update(CENTER) is None


def test_sustained_pose_change_switches_monitor(
    calibrations: list[MonitorCalibration],
    clock: FakeClock,
) -> None:
    tracker = MonitorTracker(
        calibrations,
        window_size=5,
        dwell_time=0.6,
    )

    tracker.sync_focus("CENTER")

    for _ in range(5):
        tracker.update(CENTER)

    for _ in range(5):
        assert tracker.update(LEFT) is None

    clock.advance(0.7)

    assert tracker.update(LEFT) == "LEFT"


def test_missing_pose_clears_sample_window(
    calibrations: list[MonitorCalibration],
    clock: FakeClock,
) -> None:
    tracker = MonitorTracker(
        calibrations,
        window_size=5,
        dwell_time=0.6,
    )

    tracker.sync_focus("CENTER")

    for _ in range(5):
        tracker.update(CENTER)

    tracker.update(None)

    assert tracker.update(LEFT) is None

    clock.advance(0.7)

    assert tracker.update(LEFT) == "LEFT"


def test_zero_dwell_time_selects_monitor_immediately() -> None:
    pose = HeadPose(pitch=0.0, yaw=0.0, roll=0.0)

    tracker = MonitorTracker(
        calibrations=[
            MonitorCalibration(name="DP-1", pose=pose),
        ],
        window_size=1,
        dwell_time=0.0,
    )

    assert tracker.update(pose) == "DP-1"


def test_zero_dwell_time_switches_monitors_immediately() -> None:
    left = HeadPose(pitch=0.0, yaw=30.0, roll=0.0)
    right = HeadPose(pitch=0.0, yaw=-30.0, roll=0.0)

    tracker = MonitorTracker(
        calibrations=[
            MonitorCalibration(name="DP-1", pose=left),
            MonitorCalibration(name="DP-2", pose=right),
        ],
        window_size=1,
        dwell_time=0.0,
    )

    assert tracker.update(left) == "DP-1"
    assert tracker.update(right) == "DP-2"
    assert tracker.update(left) == "DP-1"


def test_zero_dwell_time_does_not_repeat_selection() -> None:
    pose = HeadPose(pitch=0.0, yaw=0.0, roll=0.0)

    tracker = MonitorTracker(
        calibrations=[
            MonitorCalibration(name="DP-1", pose=pose),
        ],
        window_size=1,
        dwell_time=0.0,
    )

    assert tracker.update(pose) == "DP-1"
    assert tracker.update(pose) is None
    assert tracker.update(pose) is None


def test_zero_dwell_time_respects_synchronized_focus() -> None:
    left = HeadPose(pitch=0.0, yaw=30.0, roll=0.0)
    right = HeadPose(pitch=0.0, yaw=-30.0, roll=0.0)

    tracker = MonitorTracker(
        calibrations=[
            MonitorCalibration(name="DP-1", pose=left),
            MonitorCalibration(name="DP-2", pose=right),
        ],
        window_size=1,
        dwell_time=0.0,
    )

    tracker.sync_focus("DP-1")

    assert tracker.update(left) is None
    assert tracker.update(right) == "DP-2"

    tracker.sync_focus("DP-1")

    assert tracker.update(right) == "DP-2"
