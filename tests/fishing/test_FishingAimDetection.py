import numpy as np

from gi_automaton.fishing.aim.AimLanding import LANDING_X, FindLanding
from gi_automaton.fishing.aim.AimTracks import CONFIRM_HITS, UpdateTracks

WIDTH, HEIGHT = 860, 360
WATER_BGR = (140, 90, 30)
WHITE = (255, 255, 255)


def _Frame() -> np.ndarray:
    frame = np.zeros((HEIGHT, WIDTH, 3), np.uint8)
    frame[:] = WATER_BGR
    return frame


def test_LandingIsTheBottomOfTheArcFallingIntoTheRing():
    frame = _Frame()
    column = int(LANDING_X * WIDTH)
    frame[60:110, column - 1:column + 2] = WHITE
    # A white fin further down the same column is detached from the arc
    frame[200:204, column - 3:column + 3] = WHITE
    landing = FindLanding(frame)
    assert landing is not None
    assert landing[1] == 109


def test_NoArcNoLanding():
    assert FindLanding(_Frame()) is None


def test_AStillBlobIsNeverAFish():
    tracks = []
    nextId = 1
    for _ in range(3 * CONFIRM_HITS):
        nextId = UpdateTracks(tracks, [(300.0, 150.0, 60)], nextId, (0.0, 0.0))
    assert tracks and (not any(track.confirmed for track in tracks))


def test_ASwimmingBlobBecomesAFishWithALeadAheadOfIt():
    tracks = []
    nextId = 1
    for step in range(3 * CONFIRM_HITS):
        nextId = UpdateTracks(tracks, [(300.0 + (2.0 * step), 150.0, 60)], nextId, (0.0, 0.0))
    assert tracks[0].confirmed
    lead = tracks[0].LeadPoint()
    assert lead[0] > tracks[0].x


def test_AFishThatStopsKeepsItsLeadAheadOfIt():
    tracks = []
    nextId = 1
    for step in range(3 * CONFIRM_HITS):
        nextId = UpdateTracks(tracks, [(300.0 + (2.0 * step), 150.0, 60)], nextId, (0.0, 0.0))
    stoppedAt = 300.0 + (2.0 * ((3 * CONFIRM_HITS) - 1))
    for _ in range(3 * CONFIRM_HITS):
        nextId = UpdateTracks(tracks, [(stoppedAt, 150.0, 60)], nextId, (0.0, 0.0))
    assert tracks[0].LeadPoint()[0] > (stoppedAt + 10)


def test_CameraMotionAloneDoesNotMakeAFish():
    tracks = []
    nextId = 1
    for step in range(3 * CONFIRM_HITS):
        # The camera turns 2 px a frame and the rock moves with it on screen
        nextId = UpdateTracks(tracks, [(300.0 + (2.0 * (step + 1)), 150.0, 60)], nextId, (2.0, 0.0))
    assert not any(track.confirmed for track in tracks)
