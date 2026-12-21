import pytest

from automaton_commons.worker.Region import Region
from gi_automaton.fishing.App import BuildLayout, ExitCode, LayoutRefused
from gi_automaton.fishing.Detector import Markers
from gi_automaton.fishing.Geometry import ENABLED_RESOLUTIONS, UPSTREAM_RESOLUTIONS, ComputeGeometry
from gi_automaton.fishing.Reel import NextTickWait, ReelController


def test_ReelHoldsLeftOfTheTargetAndReleasesRightOfIt():
    controller = ReelController()
    assert controller.Decide(Markers(left=100, right=200, cur=120)) is True
    controller.Reset()
    assert controller.Decide(Markers(left=100, right=200, cur=160)) is False


def test_ReelPredictsOneTickAhead():
    controller = ReelController()
    controller.Decide(Markers(left=100, right=200, cur=120))
    # The cursor moved +15: next tick it is predicted at 150, past 140.
    assert controller.Decide(Markers(left=100, right=200, cur=135)) is False


def test_ReelTargetDropsToAFifthWhenABoundIsMissing():
    controller = ReelController()
    controller.Decide(Markers(left=100, right=200, cur=150))
    # Right bound missed: its stale prediction 200 stays, the target is 100 + 0.2 * 100 = 120.
    assert controller.Decide(Markers(left=100, right=None, cur=115)) is True
    assert controller.Decide(Markers(left=100, right=None, cur=125)) is False


def test_ReelReportsWhenEveryNeedleIsGone():
    controller = ReelController()
    assert controller.Decide(Markers()) is None


def test_ReelReleasesUntilItHasSeenEveryNeedle():
    controller = ReelController()
    assert controller.Decide(Markers(left=100, cur=110)) is False


def test_ReelForgetsThePreviousFish():
    controller = ReelController()
    controller.Decide(Markers(left=500, right=600, cur=900))
    controller.Reset()
    assert controller.Decide(Markers(left=100, right=200, cur=120)) is True


def test_TickWaitFollowsUpstream():
    assert NextTickWait(0.020) == pytest.approx(0.050)
    assert NextTickWait(0.065) == pytest.approx(0.010)


def test_BarAreaIsCentredAndHoldsTheUwqhdBar():
    # Bar measured on fishing-reel-bar.png (2000x837 = 3440x1440 x0.5814): x 815-1185, y ~87.
    geometry = ComputeGeometry(Region(0, 0, 3440, 1440))
    bar = geometry.BarRect()
    assert (bar.left + bar.right) // 2 == 1720
    assert bar.left < round(815 / 0.5814) and bar.right > round(1185 / 0.5814)
    assert bar.top < round(87 / 0.5814) < bar.bottom


def test_BarAreaMatchesUpstreamAt169():
    geometry = ComputeGeometry(Region(0, 0, 1920, 1080))
    bar = geometry.BarRect()
    # Upstream: 595..1300 from the left edge; ours is a few pixels wider each side but as wide to within a pixel or two.
    assert abs(bar.left - 595) <= 15 and abs(bar.right - 1300) <= 15
    assert abs((bar.right - bar.left) - (1300 - 595)) <= 5


def test_IconAreaSitsInTheBottomRightCorner():
    geometry = ComputeGeometry(Region(100, 50, 2560, 1440))
    icon = geometry.IconRect()
    assert (icon.right, icon.bottom) == (2560, 1440)
    area = geometry.Area(icon).CaptureRegion()
    assert (area.left, area.top) == (100 + icon.left, 50 + icon.top)


@pytest.mark.parametrize("resolution", sorted(ENABLED_RESOLUTIONS))
def test_EnabledResolutionsGetALayout(resolution):
    layout = BuildLayout(Region(0, 0, *resolution))
    assert layout.geometry.client.width == resolution[0]


@pytest.mark.parametrize("resolution", sorted(set(UPSTREAM_RESOLUTIONS) - ENABLED_RESOLUTIONS))
def test_GatedResolutionsAreRefused(resolution):
    with pytest.raises(LayoutRefused) as refused:
        BuildLayout(Region(0, 0, *resolution))
    assert refused.value.code == ExitCode.UNSUPPORTED_RESOLUTION
    assert "gated" in str(refused.value)


def test_UnknownResolutionIsRefused():
    with pytest.raises(LayoutRefused) as refused:
        BuildLayout(Region(0, 0, 1366, 768))
    assert refused.value.code == ExitCode.UNSUPPORTED_RESOLUTION
