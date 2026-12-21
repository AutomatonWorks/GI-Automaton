import time

import pytest
from MyriadFakes import (
    BIG_RADIUS,
    GEOMETRY,
    NORMAL_RADIUS,
    SEE_THROUGH_BODY_RGB,
    SMALL_RADIUS,
    FakeCapture,
    FakeKeys,
    FakeNote,
    MakeOptions,
    WaitFor,
)

from gi_automaton.myriad_melodies import Misses
from gi_automaton.myriad_melodies.Bot import RhythmBot
from gi_automaton.myriad_melodies.detection.Detector import TAP_RGB

# How far ahead of its hit a new note is put, so it starts above the band at any test speed.
LEAD_S = 0.75
# Frames arrive every 8 ms and nothing here can fake the clock, so on time means within under four frames;
# the 40 ms hit-offset test still tells early from late.
ON_TIME_S = 0.03


@pytest.fixture
def rig(request):
    overrides = getattr(request, "param", {})
    keys = FakeKeys()
    capture = FakeCapture()
    errors: list[BaseException] = []
    logs: list[tuple[str, str]] = []
    bot = RhythmBot(MakeOptions(**overrides), GEOMETRY, keys, capture,
                    lambda level, text: logs.append((level, text)), errors.append)
    bot.Start()
    yield bot, keys, capture, logs
    bot.Stop()
    assert errors == []


def _Note(lane: int, leadS: float = LEAD_S, speed: float = 1000.0, **fields) -> FakeNote:
    hitAt = time.perf_counter() + leadS
    return FakeNote(lane, hitAt, speed, **fields)


def _StartsAboveBand(note: FakeNote, at: float) -> bool:
    return note.Spans(at)[0][2] < GEOMETRY.bandTopY


def _AssertPressedOnTime(keys: FakeKeys, notes: list[FakeNote], offsetS: float = 0.0) -> None:
    assert WaitFor(lambda: len(keys.downTimes) >= len(notes), timeout=3.0)
    time.sleep(0.1)
    assert len(keys.downTimes) == len(notes)
    for note in notes:
        presses = [at for lane, at in keys.downTimes if lane == note.lane]
        assert any(abs(at - (note.hitAt + offsetS)) <= ON_TIME_S for at in presses), (note, presses)


def _AssertReleasedOnTime(keys: FakeKeys, holds: list[FakeNote]) -> None:
    tailTimes = [hold.hitAt + (hold.holdLength / hold.speed) for hold in holds]
    assert WaitFor(lambda: len(keys.upTimes) >= len(holds), timeout=max(tailTimes) - time.perf_counter() + 1.0)
    for hold, tailAt in zip(holds, tailTimes):
        releases = [at for lane, at in keys.upTimes if lane == hold.lane]
        assert any(abs(at - tailAt) <= ON_TIME_S for at in releases), (hold, tailAt, releases)


def test_ClosedGateSendsNothing(rig):
    _, keys, capture, _ = rig
    capture.notes = [_Note(0, leadS=0.3)]
    time.sleep(0.5)
    assert keys.events == []
    assert not capture.active


def test_ATapCrossingTheBandIsPressedOnceOnTime(rig):
    bot, keys, capture, _ = rig
    note = _Note(3)
    assert _StartsAboveBand(note, time.perf_counter())
    capture.notes = [note]
    bot.SetGate(True)
    _AssertPressedOnTime(keys, [note])
    assert WaitFor(lambda: ("up", 3) in keys.events)
    assert bot.hitter.Counts() == (1, 0)


def test_TwoCloseNotesInOneLaneAreBothPressed(rig):
    bot, keys, capture, _ = rig
    first = _Note(1)
    second = FakeNote(1, first.hitAt + 0.13, 1000.0)
    capture.notes = [first, second]
    bot.SetGate(True)
    _AssertPressedOnTime(keys, [first, second])


def test_AChordPressesEveryLane(rig):
    bot, keys, capture, _ = rig
    left = _Note(0)
    right = FakeNote(5, left.hitAt, 1000.0)
    middle = FakeNote(2, left.hitAt, 1000.0)
    capture.notes = [left, middle, right]
    bot.SetGate(True)
    _AssertPressedOnTime(keys, [left, middle, right])


# The dim stretch splits the body, so the upper part and the tail reach the band as separate runs.
@pytest.mark.parametrize(
    "shape",
    [{"bodyGap": (120, 220)}, {"ringGap": 0}, {"bodyRgb": SEE_THROUGH_BODY_RGB}],
    ids=["fragmented", "solid", "see-through"],
)
@pytest.mark.parametrize("radius", [BIG_RADIUS, NORMAL_RADIUS, SMALL_RADIUS])
def test_AHoldIsPressedAtItsHeadAndReleasedAtItsTail(rig, shape, radius):
    bot, keys, capture, logs = rig
    hold = _Note(2, holdLength=400, radius=radius, **shape)
    capture.notes = [hold]
    bot.SetGate(True)
    _AssertPressedOnTime(keys, [hold])
    _AssertReleasedOnTime(keys, [hold])
    assert keys.events.count(("down", 2)) == 1
    assert bot.hitter.Counts() == (0, 1)
    assert WaitFor(lambda: any(text.endswith("(planned)") for _, text in logs))


def test_TwoHoldsInOneLaneAreBothHeldAndReleased(rig):
    bot, keys, capture, _ = rig
    first = _Note(1, holdLength=250)
    clearPx = GEOMETRY.holdEndGap + 40
    afterS = (first.holdLength + (2 * first.radius) + clearPx) / first.speed
    second = FakeNote(1, first.hitAt + afterS, first.speed, holdLength=200)
    capture.notes = [first, second]
    bot.SetGate(True)
    _AssertPressedOnTime(keys, [first, second])
    _AssertReleasedOnTime(keys, [first, second])
    assert bot.hitter.Counts() == (0, 2)


def test_BurstColourBelowTheBandAndStillColourInItTriggerNothing(rig):
    bot, keys, capture, _ = rig
    burst = (1, GEOMETRY.hitY - 180, GEOMETRY.hitY + 60, TAP_RGB)
    stillInBand = (4, GEOMETRY.bandTopY + 50, GEOMETRY.bandTopY + 120, TAP_RGB)
    capture.still = [burst, stillInBand]
    bot.SetGate(True)
    time.sleep(0.4)
    capture.still = []
    time.sleep(0.1)
    assert keys.events == []


def test_SpeedChangesBetweenNotesAreFollowed(rig):
    bot, keys, capture, _ = rig
    slow = _Note(0, speed=500.0, leadS=1.3)
    fast = FakeNote(0, slow.hitAt + 0.3, 1800.0)
    faster = FakeNote(3, slow.hitAt + 0.5, 2500.0)
    capture.notes = [slow, fast, faster]
    bot.SetGate(True)
    _AssertPressedOnTime(keys, [slow, fast, faster])


@pytest.mark.parametrize("radius", [BIG_RADIUS, NORMAL_RADIUS, SMALL_RADIUS])
def test_EveryDiscSizeLandsOnTime(rig, radius):
    bot, keys, capture, _ = rig
    first = _Note(2, radius=radius)
    second = FakeNote(4, first.hitAt + 0.2, 1400.0, radius=radius)
    capture.notes = [first, second]
    bot.SetGate(True)
    _AssertPressedOnTime(keys, [first, second])


@pytest.mark.parametrize("rig", [{"hitOffsetMs": 40}], indirect=True)
def test_HitOffsetPressesLater(rig):
    bot, keys, capture, _ = rig
    note = _Note(5)
    capture.notes = [note]
    bot.SetGate(True)
    _AssertPressedOnTime(keys, [note], offsetS=0.04)


def test_ClosingTheGateDropsPendingHits(rig):
    bot, keys, capture, logs = rig
    note = _Note(2, speed=500.0, leadS=1.4)
    capture.notes = [note]
    bot.SetGate(True)
    assert WaitFor(lambda: any(text.startswith("lane 3 tap:") for _, text in logs), timeout=2.0)
    assert time.perf_counter() < note.hitAt - 0.1
    bot.SetGate(False)
    time.sleep(max(0.0, note.hitAt - time.perf_counter()) + 0.1)
    assert keys.events == []


def test_ClosingTheGateReleasesARunningHold(rig):
    bot, keys, capture, _ = rig
    capture.notes = [_Note(4, holdLength=3000)]
    bot.SetGate(True)
    assert WaitFor(lambda: keys.Held() == {4})
    bot.SetGate(False)
    assert keys.Held() == set()
    assert keys.events[-1] == ("up", 4)


@pytest.mark.parametrize("rig", [{"holdTimeoutMs": 100}], indirect=True)
def test_HoldGivesUpAtTheTimeout(rig):
    bot, keys, capture, _ = rig
    capture.notes = [_Note(5, holdLength=3000)]
    bot.SetGate(True)
    assert WaitFor(lambda: keys.Held() == {5})
    started = time.perf_counter()
    assert WaitFor(lambda: keys.Held() == set(), timeout=1.0)
    assert time.perf_counter() - started < 0.5


def test_NoFocusMeansNoKeys(rig):
    bot, keys, capture, _ = rig
    keys.focused = False
    capture.notes = [_Note(0), _Note(1, holdLength=300)]
    bot.SetGate(True)
    time.sleep(LEAD_S + 0.2)
    assert keys.events == []


def test_StopReleasesEverything(rig):
    bot, keys, capture, _ = rig
    capture.notes = [_Note(3, holdLength=3000)]
    bot.SetGate(True)
    assert WaitFor(lambda: keys.Held() == {3})
    bot.Stop()
    assert keys.Held() == set()


@pytest.mark.parametrize("rig", [{"misses": 1}], indirect=True)
def test_APlannedMissLeavesThatNoteAndItsReleaseAlone(rig, monkeypatch):
    # No notes played before the miss, so the first note is the one left alone.
    monkeypatch.setattr(Misses, "MIN_NOTES_BETWEEN", 0)
    monkeypatch.setattr(Misses, "MAX_NOTES_BETWEEN", 0)
    bot, keys, capture, logs = rig
    hold = _Note(2, holdLength=300)
    tap = _Note(4, leadS=LEAD_S + 0.4)
    capture.notes = [hold, tap]
    bot.SetGate(True)
    _AssertPressedOnTime(keys, [tap])
    time.sleep(0.3)
    assert ("down", 2) not in keys.events
    assert ("up", 2) not in keys.events
    assert bot.hitter.Counts() == (1, 0)
    assert any(text == "lane 3 hold: missed on purpose" for _, text in logs)
