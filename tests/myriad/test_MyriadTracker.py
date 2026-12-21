import itertools
import math

import pytest
from MyriadFakes import BIG_RADIUS, GEOMETRY, NORMAL_RADIUS, SEE_THROUGH_BODY_RGB, SMALL_RADIUS, FakeNote, MakeFrame

from gi_automaton.myriad_melodies.detection.Detector import TAP_RGB, NoteKind
from gi_automaton.myriad_melodies.detection.EdgeTrack import Edge
from gi_automaton.myriad_melodies.detection.Tracker import NoteTracker

FRAME_S = 0.01
GAME_FRAME_S = 1 / 30


def _Tracker():
    logs: list[tuple[str, str]] = []
    return NoteTracker(6, lambda level, text: logs.append((level, text))), logs


def _Play(tracker, notes, start: float, end: float, extra=lambda at: [], scene=lambda at: at):
    # scene maps the grab instant to the instant the game drew, for repeated game frames.
    arrivals = []
    at = start
    while at < end:
        drawn = scene(at)
        spans = [span for note in notes for span in note.Spans(drawn)] + extra(drawn)
        arrivals += tracker.Update(MakeFrame(spans, capturedAt=at))
        at += FRAME_S
    return arrivals


def _BandCrossing(note: FakeNote) -> tuple[float, float]:
    # From the disc's edge above the band to well after its edge left it.
    enter = note.hitAt - ((GEOMETRY.hitY - (GEOMETRY.bandTopY - note.radius - 5)) / note.speed)
    leave = note.hitAt - ((GEOMETRY.hitY - (GEOMETRY.bandBottomY + note.radius + 20)) / note.speed)
    return enter, leave


def _TailGone(note: FakeNote) -> float:
    return _BandCrossing(note)[1] + (note.holdLength / note.speed)


def _Edges(arrivals, edge: Edge) -> list:
    return [arrival for arrival in arrivals if arrival.edge is edge]


def test_ANoteCrossingTheBandArrivesOnceWithItsEdgeTrack():
    tracker, _ = _Tracker()
    note = FakeNote(2, hitAt=1.0, speed=800.0)
    start, end = _BandCrossing(note)
    [arrival] = _Play(tracker, [note], start, end)
    assert (arrival.lane, arrival.kind, arrival.edge, arrival.moved) == (2, NoteKind.TAP, Edge.LEADING, True)
    assert len(arrival.samples) >= 25
    for at, edge in arrival.samples:
        assert abs(edge - (note.Spans(at)[0][2] - 1)) <= 1
    assert all(abs(length - (2 * note.radius)) <= 1 for length in arrival.lengths)


def test_TwoNotesInOneLaneArriveSeparately():
    tracker, _ = _Tracker()
    first = FakeNote(0, hitAt=1.0, speed=1000.0)
    second = FakeNote(0, hitAt=1.13, speed=1000.0)
    start, _ = _BandCrossing(first)
    _, end = _BandCrossing(second)
    arrivals = _Play(tracker, [first, second], start, end)
    assert [arrival.lane for arrival in arrivals] == [0, 0]
    assert arrivals[0].samples[-1][0] < arrivals[1].samples[-1][0]
    assert all(len(arrival.samples) >= 15 for arrival in arrivals)


def _GameFrame(at: float) -> float:
    return math.floor(at / GAME_FRAME_S) * GAME_FRAME_S


@pytest.mark.parametrize(("speed", "leastSamples"), [(660.0, 8), (2000.0, 3)])
def test_RepeatedGameFramesNeitherLoseNorDoubleANote(speed, leastSamples):
    tracker, _ = _Tracker()
    notes = [FakeNote(1, hitAt=1.0, speed=speed), FakeNote(4, hitAt=1.05, speed=speed, holdLength=300)]
    start, _ = _BandCrossing(notes[0])
    arrivals = _Play(tracker, notes, start, _TailGone(notes[1]) + (2 * GAME_FRAME_S), scene=_GameFrame)
    assert [(arrival.lane, arrival.edge) for arrival in arrivals if arrival.lane == 1] == [(1, Edge.LEADING)]
    assert [arrival.edge for arrival in arrivals if arrival.lane == 4] == [Edge.LEADING, Edge.TRAILING]
    for arrival in arrivals:
        assert len(arrival.samples) >= leastSamples
        # Only the first grab of each game frame is kept.
        times = [at for at, _ in arrival.samples]
        assert all((later - earlier) > (GAME_FRAME_S / 2) for earlier, later in itertools.pairwise(times))


def test_ANoteAlreadyInsideTheBandWhenTrackingStartsIsKept():
    tracker, _ = _Tracker()
    note = FakeNote(4, hitAt=1.0, speed=800.0)
    middle = note.hitAt - ((GEOMETRY.hitY - ((GEOMETRY.bandTopY + GEOMETRY.bandBottomY) / 2)) / note.speed)
    _, end = _BandCrossing(note)
    assert len(_Play(tracker, [note], middle, end)) == 1


def test_ColourAppearingInTheMiddleOfTheBandIsNotANote():
    tracker, _ = _Tracker()
    note = FakeNote(1, hitAt=1.0, speed=800.0)
    start, end = _BandCrossing(note)
    middle = GEOMETRY.bandTopY + 120

    def Flash(at: float) -> list:
        return [(3, middle, middle + 60, TAP_RGB)] if (at > (start + 0.1)) else []

    arrivals = _Play(tracker, [note], start, end, Flash)
    assert [arrival.lane for arrival in arrivals] == [1]


def test_ANoteLostInsideTheBandSaysWhere():
    tracker, logs = _Tracker()
    note = FakeNote(2, hitAt=1.0, speed=800.0)
    start, end = _BandCrossing(note)
    vanish = (start + end) / 2
    [arrival] = _Play(tracker, [note], start, vanish) + _Play(tracker, [], vanish, end)
    assert arrival.lane == 2
    assert any("lane 3 tap: edge lost inside the band" in text for _, text in logs)


def test_AFrozenNoteOnlyKeepsSamplesFromWhenItMoves():
    tracker, _ = _Tracker()
    moving = FakeNote(3, hitAt=1.5, speed=800.0)
    frozenUntil = 0.8
    frozenSpans = moving.Spans(frozenUntil)

    def Countdown(at: float) -> list:
        return frozenSpans if (at < frozenUntil) else []

    arrivals = _Play(tracker, [], 0.3, frozenUntil, Countdown)
    arrivals += _Play(tracker, [moving], frozenUntil, moving.hitAt)
    [arrival] = arrivals
    assert arrival.samples[0][0] >= frozenUntil
    assert arrival.frames > len(arrival.samples)


@pytest.mark.parametrize("radius", [BIG_RADIUS, NORMAL_RADIUS, SMALL_RADIUS])
@pytest.mark.parametrize("shape", [{"bodyGap": (80, 160)}, {"ringGap": 0}], ids=["fragmented", "solid"])
def test_AHoldGivesItsHeadAndThenTheTopOfItsTail(radius, shape):
    tracker, logs = _Tracker()
    hold = FakeNote(1, hitAt=1.0, speed=800.0, radius=radius, holdLength=300, **shape)
    start, _ = _BandCrossing(hold)
    arrivals = _Play(tracker, [hold], start, _TailGone(hold))
    [head] = _Edges(arrivals, Edge.LEADING)
    [end] = _Edges(arrivals, Edge.TRAILING)
    assert (head.kind, end.kind, end.lane) == (NoteKind.HOLD, NoteKind.HOLD, 1)
    assert (head.holdId is not None) and (end.holdId == head.holdId)
    assert end.endGap > GEOMETRY.holdEndGap
    assert len(end.samples) >= 10
    for at, top in end.samples:
        assert abs(top - (hold.Spans(at)[1][1])) <= 1
    assert not any(level == "WARNING" for level, _ in logs)


# Background showing through splits the body; its widest hole in the 3440x1440 dump was ~34 on this canvas.
@pytest.mark.parametrize("shape", [{}, {"bodyGap": (300, 340)}], ids=["whole", "holed"])
def test_ASeeThroughBodyKeepsTheHoldOpenUntilItsTail(shape):
    tracker, logs = _Tracker()
    hold = FakeNote(2, hitAt=1.0, speed=660.0, holdLength=1000, bodyRgb=SEE_THROUGH_BODY_RGB, **shape)
    start, _ = _BandCrossing(hold)
    arrivals = _Play(tracker, [hold], start, _TailGone(hold))
    [head] = _Edges(arrivals, Edge.LEADING)
    [end] = _Edges(arrivals, Edge.TRAILING)
    assert end.holdId == head.holdId
    for at, top in end.samples:
        assert abs(top - (hold.Spans(at)[1][1])) <= 1
    assert not any(level == "WARNING" for level, _ in logs)


def test_PurpleEnteringWhileAHoldIsOpenIsItsBody():
    tracker, logs = _Tracker()
    hold = FakeNote(1, hitAt=1.0, speed=800.0, holdLength=200, bodyGap=(80, 130))
    start, _ = _BandCrossing(hold)
    arrivals = _Play(tracker, [hold], start, _TailGone(hold))
    assert len(_Edges(arrivals, Edge.LEADING)) == 1
    assert any("taken as the open hold's body/tail" in text for _, text in logs)


def _SecondHoldAfter(first: FakeNote, clearPx: float, length: float) -> FakeNote:
    # Its head's bottom clear_px above the first tail's top.
    distance = first.holdLength + (2 * first.radius) + clearPx
    return FakeNote(first.lane, first.hitAt + (distance / first.speed), first.speed, holdLength=length)


def test_TwoHoldsInOneLaneFartherApartThanTheEndGapAreTwoHolds():
    tracker, _ = _Tracker()
    first = FakeNote(4, hitAt=1.0, speed=800.0, holdLength=200)
    second = _SecondHoldAfter(first, GEOMETRY.holdEndGap + 30, 150)
    start, _ = _BandCrossing(first)
    arrivals = _Play(tracker, [first, second], start, _TailGone(second))
    heads = _Edges(arrivals, Edge.LEADING)
    ends = _Edges(arrivals, Edge.TRAILING)
    assert len(heads) == len(ends) == 2
    assert [arrival.holdId for arrival in heads] == [arrival.holdId for arrival in ends]
    assert heads[0].holdId != heads[1].holdId


def test_TwoHoldsCloserThanTheEndGapReadAsOne():
    tracker, _ = _Tracker()
    first = FakeNote(4, hitAt=1.0, speed=800.0, holdLength=200)
    second = _SecondHoldAfter(first, GEOMETRY.holdEndGap - 30, 150)
    start, _ = _BandCrossing(first)
    arrivals = _Play(tracker, [first, second], start, _TailGone(second))
    assert len(_Edges(arrivals, Edge.LEADING)) == 1
    [end] = _Edges(arrivals, Edge.TRAILING)
    assert abs(end.samples[-1][1] - second.Spans(end.samples[-1][0])[1][1]) <= 1


def test_AHoldWhosePurpleGoesBeforeItsEndIsSeenWarns():
    tracker, logs = _Tracker()
    hold = FakeNote(0, hitAt=1.0, speed=800.0, holdLength=2000)
    start, leave = _BandCrossing(hold)
    arrivals = _Play(tracker, [hold], start, leave) + _Play(tracker, [], leave, leave + 0.1)
    assert _Edges(arrivals, Edge.TRAILING) == []
    assert ("WARNING", "lane 1: hold end not seen; its release is left to the timeout") in logs


def test_OnAFirstFrameAHoldHeadIsTheNoteAndThePurpleAboveItIsNot():
    tracker, _ = _Tracker()
    hold = FakeNote(3, hitAt=1.0, speed=800.0, holdLength=180, bodyGap=(80, 110))
    bandMiddle = (GEOMETRY.bandTopY + GEOMETRY.bandBottomY) / 2
    headMidBand = hold.hitAt - ((GEOMETRY.hitY - bandMiddle) / hold.speed)
    tailOnly = FakeNote(1, hitAt=hold.hitAt - 0.25, speed=800.0, holdLength=400)
    arrivals = _Play(tracker, [hold, tailOnly], headMidBand, hold.hitAt)
    assert [(arrival.lane, arrival.kind) for arrival in _Edges(arrivals, Edge.LEADING)] == [(3, NoteKind.HOLD)]
