"""The EXP farm ends at the weekly limit or at the level cap, where the EXP ring and text stay full."""

from types import SimpleNamespace

import pytest

from automaton_commons.utils.diagnostics.Logger import Logger
from gi_automaton.miliastra import Miliastra as MiliastraModule

Miliastra = MiliastraModule.Miliastra
Level = Miliastra.WonderlandLevel


class _Shows:
    def __init__(self, *results):
        self.results = list(results)

    def Wait(self, *args):
        return self.results.pop(0) if (len(self.results) > 1) else self.results[0]


@pytest.fixture
def screen(monkeypatch):
    state = {"exp": "", "reads": 0, "locks": [], "now": 0}

    def scan(*args):
        state["reads"] += 1
        return SimpleNamespace(text=state["exp"])

    def sleep(ms):
        state["now"] += ms

    area = SimpleNamespace(GetTopLeftCoords=lambda: [0, 0], GetBottomRightCoords=lambda: [10, 10])
    monkeypatch.setattr(Logger, "Log", lambda *args, **kwargs: None)
    monkeypatch.setattr(MiliastraModule.StatusOverlay, "Step", lambda text: None)
    monkeypatch.setattr(MiliastraModule.Locale, "Get", lambda key: key)
    monkeypatch.setattr(MiliastraModule.LibOCR, "Scan", scan)
    monkeypatch.setattr(MiliastraModule, "Sleep", sleep)
    monkeypatch.setattr(MiliastraModule, "TickCount", lambda: state["now"])
    monkeypatch.setattr(MiliastraModule, "IsInScreen", lambda *args: False)
    monkeypatch.setattr(MiliastraModule, "BackToScreen", lambda *args: True)
    monkeypatch.setattr(MiliastraModule.Lock, "UpdateLock", state["locks"].append)
    monkeypatch.setattr(Level, "STAR", _Shows(True))
    monkeypatch.setattr(Level, "INTERFACE_PREVIEW", _Shows(True))
    monkeypatch.setattr(Level, "WEEKLY_LIMIT", _Shows(False))
    monkeypatch.setattr(Level, "RING_END_EMPTY", _Shows(False))
    monkeypatch.setattr(Level, "EXP_AREA", SimpleNamespace(Get=lambda: area))
    monkeypatch.setattr(Miliastra, "levelCapped", False)
    return state


def test_AFullRingWithFullExpEndsTheFarmForTheWeek(screen):
    screen["exp"] = "1000/1000"
    assert Miliastra.IsExpFarmOver() is True
    assert Miliastra.levelCapped is True
    assert screen["locks"] == [MiliastraModule.Lock.MILIASTRA_WEEKLY_EXP]


def test_AnUnfinishedRingKeepsFarmingWithoutReadingTheText(screen, monkeypatch):
    monkeypatch.setattr(Level, "RING_END_EMPTY", _Shows(True))
    screen["exp"] = "1000/1000"
    assert Miliastra.IsExpFarmOver() is False
    assert screen["reads"] == 0
    assert screen["locks"] == []


@pytest.mark.parametrize("text", ["975/1000", "9751000", ""])
def test_AnAlmostFullRingNeedsTheTextToAgree(screen, text):
    screen["exp"] = text
    assert Miliastra.IsExpFarmOver() is False
    assert screen["locks"] == []


def test_TheRingGetsTimeToFillUp(screen, monkeypatch):
    monkeypatch.setattr(Level, "RING_END_EMPTY", _Shows(True, True, False))
    screen["exp"] = "1000/1000"
    assert Miliastra.IsExpFarmOver() is True


def test_TheWeeklyLimitIsNotTheLevelCap(screen, monkeypatch):
    monkeypatch.setattr(Level, "INTERFACE_PREVIEW", _Shows(False))
    monkeypatch.setattr(Level, "WEEKLY_LIMIT", _Shows(True))
    assert Miliastra.IsExpFarmOver() is True
    assert Miliastra.levelCapped is False
    assert screen["locks"] == [MiliastraModule.Lock.MILIASTRA_WEEKLY_EXP]
