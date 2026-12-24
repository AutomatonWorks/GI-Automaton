import pytest

from gi_automaton.login.AccountCheck import AccountCheck
from gi_automaton.types.LaunchOption import LaunchOption


def test_AccountLaunchesAreOfferedForEveryModeThatLogsIn():
    assert AccountCheck.Adapter().modes == (LaunchOption.LAUNCH_LOGIN, LaunchOption.DAILIES,
                                            LaunchOption.DAILIES_MILIASTRA)


@pytest.mark.parametrize(("size", "corners"), [
    ((2560, 1080), ([2203, 1053], [2418, 1078])),
    ((1920, 1080), ([1653, 1053], [1868, 1078])),
    ((3440, 1440), ([2964, 1404], [3250, 1437])),
    ((2560, 1440), ([2204, 1404], [2490, 1437])),
])
def test_TheUidSitsFurtherFromTheEdgeOnUltrawide(monkeypatch, size, corners):
    for module in ("types.PixelDef", "screen.capture.LibScreen", "screen.resolution.ResolutionProfiles"):
        monkeypatch.setattr(f"automaton_commons.{module}.GetGameClientSize", lambda: list(size))
    area = AccountCheck.UID_AREA.Require()
    assert (list(area.GetTopLeftCoords()), list(area.GetBottomRightCoords())) == corners
