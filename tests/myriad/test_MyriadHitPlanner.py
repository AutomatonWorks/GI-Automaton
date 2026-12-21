import pytest
from MyriadFakes import GEOMETRY

from gi_automaton.myriad_melodies.detection.Detector import NoteKind
from gi_automaton.myriad_melodies.detection.EdgeTrack import Arrival, Edge
from gi_automaton.myriad_melodies.HitPlanner import REF_DEFAULT_RADIUS, FitLine, HitPlanner


def _Planner(offsetS: float = 0.0):
    logs: list[tuple[str, str]] = []
    return HitPlanner(offsetS, lambda level, text: logs.append((level, text))), logs


def _Arrival(speed: float, count: int, kind=NoteKind.TAP, lengths=(), lane=0, firstEdge=500.0,
             edge=Edge.LEADING, holdId=None, start=0.0) -> Arrival:
    samples = tuple((start + (0.01 * index), firstEdge + (speed * 0.01 * index)) for index in range(count))
    endGap = 150.0 if (edge is Edge.TRAILING) else None
    return Arrival(lane, kind, edge, samples, tuple(lengths), True, count, holdId, endGap)


def _Short(samples, frames: int, moved: bool = True) -> Arrival:
    return Arrival(1, NoteKind.TAP, Edge.LEADING, samples, (), moved, frames, None, None)


def test_FitLineReadsTheSpeedAndHowStraightItWas():
    straight = FitLine(((0.0, 100.0), (0.1, 180.0), (0.2, 260.0)))
    assert straight.speed == pytest.approx(800.0)
    assert straight.residual == pytest.approx(0.0, abs=1e-9)
    bent = FitLine(((0.0, 100.0), (0.1, 170.0), (0.2, 260.0)))
    assert bent.residual > 1.0


def test_DueIsWhenTheDiscCentreReachesTheHitLine():
    planner, _ = _Planner(offsetS=0.02)
    arrival = _Arrival(800.0, 10, lengths=(90, 90, 91))
    due = planner.Plan(arrival, GEOMETRY, now=0.1)
    lastAt, lastEdge = arrival.samples[-1]
    assert (lastAt, lastEdge) == pytest.approx((0.09, 572.0))
    assert GEOMETRY.hitY == 920.0
    # centre at 572 + 45 px (radius), 393 px from the line at 800 px/s = 0.49125 s, plus the 20 ms offset
    assert due == pytest.approx(0.60125, abs=1e-3)


def test_BeforeAnyDiscIsMeasuredTheDefaultRadiusIsUsed():
    planner, logs = _Planner()
    arrival = _Arrival(800.0, 10, kind=NoteKind.HOLD)
    due = planner.Plan(arrival, GEOMETRY, now=0.1)
    lastAt, lastEdge = arrival.samples[-1]
    assert due == pytest.approx(lastAt + (((GEOMETRY.hitY + REF_DEFAULT_RADIUS) - lastEdge) / 800.0), abs=1e-3)
    assert any(("INFO" == level) and ("default" in text) for level, text in logs)


def test_ANoteWithFewSamplesUsesTheSongSpeed():
    planner, _ = _Planner()
    for _ in range(3):
        planner.Plan(_Arrival(600.0, 12), GEOMETRY, now=0.1)
    short = _Short(((0.0, 600.0), (0.01, 609.0)), 2)
    due = planner.Plan(short, GEOMETRY, now=0.0)
    edgeAtLast = 609.0 - ((609.0 - 600.0 - 6.0) / 2)
    assert due == pytest.approx(0.01 + (((GEOMETRY.hitY + REF_DEFAULT_RADIUS) - edgeAtLast) / 600.0), abs=1e-3)


def test_TheFirstNotesUseTheirOwnFit():
    planner, _ = _Planner()
    short = _Short(((0.0, 600.0), (0.01, 609.0)), 2)
    due = planner.Plan(short, GEOMETRY, now=0.0)
    assert due == pytest.approx(0.01 + (((GEOMETRY.hitY + REF_DEFAULT_RADIUS) - 609.0) / 900.0), abs=1e-3)


def test_ColourThatNeverMovedOrWasSeenOnceIsNotPressed():
    planner, logs = _Planner()
    still = _Short(((0.0, 500.0),), 40, moved=False)
    once = _Short(((0.0, 500.0),), 1, moved=False)
    standing = _Arrival(0.0, 10)
    assert planner.Plan(still, GEOMETRY, now=0.0) is None
    assert planner.Plan(once, GEOMETRY, now=0.0) is None
    assert planner.Plan(standing, GEOMETRY, now=0.0) is None
    assert any(("WARNING" == level) and ("one frame" in text) for level, text in logs)


def test_SongSpeedIsReportedWhenKnownAndWhenItMoves():
    planner, logs = _Planner()
    for speed in (600.0, 610.0, 590.0, 605.0):
        planner.Plan(_Arrival(speed, 12, lengths=(90,)), GEOMETRY, now=0.0)
    firstReport = "song speed 600 px/s, disc radius tap 45.0 px, hold 45.0 px"
    assert [text for level, text in logs if level == "INFO"] == [firstReport]
    for _ in range(9):
        planner.Plan(_Arrival(700.0, 12, lengths=(90,)), GEOMETRY, now=0.0)
    reports = [text for level, text in logs if level == "INFO"]
    assert 2 <= len(reports) <= 3
    assert reports[-1] == "song speed 700 px/s, disc radius tap 45.0 px, hold 45.0 px"


def test_EveryNoteLogsItsPlan():
    planner, logs = _Planner()
    planner.Plan(_Arrival(800.0, 10, lane=3, lengths=(90,)), GEOMETRY, now=0.0)
    [line] = [text for level, text in logs if level == "VERBOSE"]
    assert line.startswith("lane 4 tap: 10 samples, fit 800 px/s residual 0.00 px, using 800 px/s (own fit), edge y ")
    assert "lead " in line


def test_HoldsUseTheirOwnDiscSizeOnceMeasuredAndTheTapsUntilThen():
    planner, _ = _Planner()
    planner.Plan(_Arrival(800.0, 10, lengths=(90,)), GEOMETRY, now=0.0)
    firstHold = _Arrival(800.0, 10, kind=NoteKind.HOLD)
    assert planner.Plan(firstHold, GEOMETRY, now=0.0) == pytest.approx(0.58125, abs=1e-3)
    measuredHold = _Arrival(800.0, 10, kind=NoteKind.HOLD, lengths=(100,))
    assert planner.Plan(measuredHold, GEOMETRY, now=0.0) == pytest.approx(0.5875, abs=1e-3)


def _PressedHold(planner, holdId: int = 7) -> float:
    return planner.Plan(_Arrival(800.0, 10, kind=NoteKind.HOLD, lengths=(100,), lane=2, holdId=holdId),
                        GEOMETRY, now=0.0)


def test_AHoldEndIsReleasedWhenTheTailCentreReachesTheHitLine():
    planner, logs = _Planner(offsetS=0.02)
    pressed = _PressedHold(planner)
    end = _Arrival(800.0, 10, kind=NoteKind.HOLD, lane=2, edge=Edge.TRAILING, holdId=7, start=0.3)
    due = planner.Plan(end, GEOMETRY, now=0.4)
    lastAt, lastEdge = end.samples[-1]
    assert (lastAt, lastEdge) == pytest.approx((0.39, 572.0))
    # tail centre 50 px (radius) above its edge: 298 px from the line at 800 px/s = 0.3725 s, plus the 20 ms offset
    assert due == pytest.approx(0.7825, abs=1e-3)
    [line] = [text for level, text in logs if (level == "VERBOSE") and ("hold end" in text)]
    assert line.startswith("lane 3 hold end: 10 samples, fit 800 px/s residual 0.00 px, using 800 px/s (own fit), ")
    assert f"clear gap 150 px, edge y {lastEdge:.0f}, hold {(due - pressed) * 1000:.0f} ms, release lead " in line


def test_TheEndOfAHoldThatWasNeverPressedIsIgnored():
    planner, _ = _Planner()
    end = _Arrival(800.0, 10, kind=NoteKind.HOLD, edge=Edge.TRAILING, holdId=3)
    assert planner.Plan(end, GEOMETRY, now=0.0) is None
    _PressedHold(planner, holdId=3)
    assert planner.Plan(end, GEOMETRY, now=0.0) is not None
    assert planner.Plan(end, GEOMETRY, now=0.0) is None


def test_AReleasePlannedAfterItsTimeWarns():
    planner, logs = _Planner()
    _PressedHold(planner)
    end = _Arrival(800.0, 10, kind=NoteKind.HOLD, lane=2, edge=Edge.TRAILING, holdId=7, start=0.3)
    planner.Plan(end, GEOMETRY, now=5.0)
    assert any((level == "WARNING") and text.startswith("lane 3 hold end: release planned ") for level, text in logs)
