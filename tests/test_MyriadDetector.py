from MyriadFakes import GEOMETRY, SEE_THROUGH_BODY_RGB, MakeFrame

from gi_automaton.myriad_melodies.Detector import (
    HOLD_RGB,
    TAP_RGB,
    BandRuns,
    NoteKind,
    PurpleRuns,
)

BAND_TOP = round(GEOMETRY.bandTopY)
BAND_BOTTOM = round(GEOMETRY.bandBottomY)


def test_ADiscInsideTheBandGivesItsRowsAndLeadingEdge():
    frame = MakeFrame([(1, 450, 545, TAP_RGB), (4, 500, 560, HOLD_RGB)])
    [tap] = BandRuns(frame, 1)
    assert (tap.kind, tap.top, tap.bottom, tap.length) == (NoteKind.TAP, 450, 544, 95)
    assert not (tap.fromTop or tap.toBottom)
    assert BandRuns(frame, 4)[0].kind is NoteKind.HOLD
    assert BandRuns(frame, 0) == []


def test_RunsCutByTheBandEdgesSaySo():
    frame = MakeFrame([(2, BAND_TOP - 40, BAND_TOP + 30, TAP_RGB),
                        (3, BAND_BOTTOM - 30, BAND_BOTTOM + 40, HOLD_RGB)])
    entering = BandRuns(frame, 2)[0]
    assert entering.fromTop and (entering.top == BAND_TOP) and (entering.bottom == BAND_TOP + 29)
    leaving = BandRuns(frame, 3)[0]
    assert leaving.toBottom and (leaving.bottom == BAND_BOTTOM)


def test_SmallGapsMergeAndTwoCloseTapsStayApart():
    gap = GEOMETRY.runMergeGap
    frame = MakeFrame([(0, 420, 470, TAP_RGB), (0, 470 + gap, 520, TAP_RGB),
                        (5, 420, 470, TAP_RGB), (5, 494, 560, TAP_RGB)])
    assert [(run.top, run.bottom) for run in BandRuns(frame, 0)] == [(420, 519)]
    assert [(run.top, run.bottom) for run in BandRuns(frame, 5)] == [(420, 469), (494, 559)]


def test_ColourWithinToleranceStillCounts():
    nearTap = (TAP_RGB[0] - 20, TAP_RGB[1] + 20, TAP_RGB[2] - 20)
    frame = MakeFrame([(3, 450, 500, nearTap)])
    assert BandRuns(frame, 3)[0].kind is NoteKind.TAP


def test_ColourOutsideTheBandIsNotRead():
    frame = MakeFrame([(2, GEOMETRY.hitY - 150, GEOMETRY.hitY + 10, TAP_RGB),
                        (2, GEOMETRY.topY, BAND_TOP - 1, TAP_RGB)])
    assert BandRuns(frame, 2) == []


def test_ASeeThroughBodyIsPurpleButNotANote():
    frame = MakeFrame([(2, 420, 600, SEE_THROUGH_BODY_RGB), (2, 600, 640, HOLD_RGB), (4, 450, 500, TAP_RGB)])
    assert [(run.top, run.bottom) for run in BandRuns(frame, 2)] == [(600, 639)]
    assert [(run.kind, run.top, run.bottom) for run in PurpleRuns(frame, 2)] == [(NoteKind.HOLD, 420, 639)]
    assert PurpleRuns(frame, 4) == []
