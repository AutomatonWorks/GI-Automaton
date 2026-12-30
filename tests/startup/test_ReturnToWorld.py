import pytest

from gi_automaton.miliastra.Miliastra import Miliastra
from gi_automaton.suites import LauncherSuites as module
from gi_automaton.ui_navigation.Stygian import Stygian


@pytest.mark.parametrize(("place", "expected"), [
    (Miliastra.PAIMON_ICON, ["back", "miliastra"]), (Stygian.IN_ARENA, ["back", "arena"]), (None, ["back"])])
def test_ARunThatStartsWhereEscDoesNotLeaveLeavesItFirst(monkeypatch, place, expected):
    done = []
    monkeypatch.setattr(module, "BackToScreen", lambda *_args: done.append("back"))
    monkeypatch.setattr(module, "IsInScreen", lambda screen, _delay: screen is place)
    monkeypatch.setattr(Miliastra, "LeaveMiliastra", lambda: done.append("miliastra"))
    monkeypatch.setattr(Stygian, "LeaveArena", lambda: done.append("arena"))
    module.LauncherSuites.ReturnToWorld()
    assert done == expected
