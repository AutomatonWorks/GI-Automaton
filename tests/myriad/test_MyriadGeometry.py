import pytest

from automaton_commons.worker.Region import Region
from gi_automaton.myriad_melodies.detection.Geometry import REF_LANES_X, ComputeGeometry

OWNER_UWQHD_LANES = (998, 1287, 1575, 1864, 2153, 2441)
OWNER_UWQHD_HIT = 1227
OWNER_TOLERANCE_PX = 1.5


def test_UwqhdMatchesOwnerCalibratedProfile():
    geometry = ComputeGeometry(Region(0, 0, 3440, 1440))
    for actual, expected in zip(geometry.lanesX, OWNER_UWQHD_LANES):
        assert abs(actual - expected) <= OWNER_TOLERANCE_PX
    assert abs(geometry.hitY - OWNER_UWQHD_HIT) <= OWNER_TOLERANCE_PX


def test_FullHdGivesReferenceValuesExactly():
    geometry = ComputeGeometry(Region(0, 0, 1920, 1080))
    assert geometry.scale == 1.0
    assert geometry.lanesX == REF_LANES_X
    assert (geometry.hitY, geometry.topY) == (920, 60)
    assert (geometry.bandTopY, geometry.bandBottomY) == (400, 640)
    assert (geometry.patchHalfWidth, geometry.runMergeGap) == (2, 6)
    assert (geometry.holdEndGap, geometry.zoneMargin) == (110, 10)


def test_ClientOriginShiftsEverything():
    base = ComputeGeometry(Region(0, 0, 1920, 1080))
    moved = ComputeGeometry(Region(2560, 120, 1920, 1080))
    assert moved.lanesX == tuple(x + 2560 for x in base.lanesX)
    assert moved.hitY == base.hitY + 120
    assert moved.CaptureRegion().left == base.CaptureRegion().left + 2560
    assert moved.CaptureRegion().top == base.CaptureRegion().top + 120


def test_SixteenByTenLetterboxesVertically():
    geometry = ComputeGeometry(Region(0, 0, 1920, 1200))
    assert geometry.scale == 1.0
    assert geometry.lanesX == REF_LANES_X
    assert geometry.hitY == pytest.approx(980)
    assert geometry.bandTopY == pytest.approx(460)
    assert geometry.topY == pytest.approx(120)


def test_SizesScaleWithTheUi():
    geometry = ComputeGeometry(Region(0, 0, 3840, 2160))
    assert geometry.scale == 2.0
    assert (geometry.patchHalfWidth, geometry.runMergeGap) == (4, 12)
    assert (geometry.holdEndGap, geometry.zoneMargin) == (220, 20)


def test_TheGrabbedRegionCoversTheBandAndEveryLane():
    geometry = ComputeGeometry(Region(0, 0, 3440, 1440))
    band = geometry.CaptureRegion()
    assert (band.top, band.top + band.height) == (round(geometry.bandTopY), round(geometry.bandBottomY) + 1)
    assert band.left < min(geometry.lanesX)
    assert band.left + band.width > max(geometry.lanesX)


def test_BandSitsBetweenTheCountdownAndTheHitBurstAt3440x1440():
    geometry = ComputeGeometry(Region(0, 0, 3440, 1440))
    assert (round(geometry.bandTopY), round(geometry.bandBottomY)) == (533, 853)
