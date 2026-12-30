import pytest

from gi_automaton.miliastra.Miliastra import Miliastra
from gi_automaton.suites import LauncherSuites as module


@pytest.mark.parametrize(("inMiliastra", "expected"), [(True, ["back", "leave"]), (False, ["back"])])
def test_ARunThatStartsInMiliastraLeavesItFirst(monkeypatch, inMiliastra, expected):
    done = []
    monkeypatch.setattr(module, "BackToScreen", lambda *_args: done.append("back"))
    monkeypatch.setattr(module, "IsInScreen", lambda screen, _delay: (screen is Miliastra.PAIMON_ICON) and inMiliastra)
    monkeypatch.setattr(Miliastra, "LeaveMiliastra", lambda: done.append("leave"))
    module.LauncherSuites.ReturnToWorld()
    assert done == expected
